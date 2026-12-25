"""Shared MuJoCo position-control session for hwc.serve.app."""
from __future__ import annotations

import importlib.util
import json
import math
import sys
import threading
import time
from pathlib import Path

import mujoco as mj
from hwc import wire
from hwc.mj import Scene
from hwc.project import load_project
from hwc.serve.gate import Gate
from hwc.serve.inbox import Inbox, refusal


class Session:
    def __init__(self, root: Path, emit):
        self.root = Path(root).resolve()
        self.project = load_project(self.root)
        self.robot = json.loads(self.project.robot_json.read_text())
        self.scene = Scene(self.project)
        self.pm, self.pd = self.scene.model, self.scene.data
        self.mapping = None
        physics = self.root / "physics.xml"
        if physics.exists() and physics.resolve() != self.project.scenes["default"].resolve():
            self.pm = mj.MjModel.from_xml_path(str(physics))
            self.pd = mj.MjData(self.pm)
            mapping_file = self.root / "mapping.py"
            if not mapping_file.exists():
                raise ValueError(f"{physics}: requires mapping.py to map physical state to viewer")
            if str(self.root) not in sys.path:
                sys.path.insert(0, str(self.root))
            spec = importlib.util.spec_from_file_location("hwc_physics_mapping", mapping_file)
            self.mapping = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.mapping)
        self.controls = []
        self.joints = []
        for i in range(self.pm.nu):
            if self.pm.actuator_trntype[i] != mj.mjtTrn.mjTRN_JOINT:
                raise ValueError(f"actuator {i} requires a joint transmission")
            gear = self.pm.actuator_gear[i]
            gain = self.pm.actuator_gainprm[i, 0]
            bias = self.pm.actuator_biasprm[i]
            if (abs(gear[0] - 1) > 1e-9 or any(abs(x) > 1e-9 for x in gear[1:])
                    or int(self.pm.actuator_gaintype[i]) != int(mj.mjtGain.mjGAIN_FIXED)
                    or int(self.pm.actuator_biastype[i]) != int(mj.mjtBias.mjBIAS_AFFINE)
                    or gain <= 0 or abs(bias[1] + gain) > 1e-8):
                raise ValueError(f"actuator {i} must be a unit-gear position actuator")
            j = int(self.pm.actuator_trnid[i, 0])
            kind = int(self.pm.jnt_type[j])
            if kind not in (int(mj.mjtJoint.mjJNT_HINGE), int(mj.mjtJoint.mjJNT_SLIDE)):
                raise ValueError(f"actuator {i} requires hinge or slide joint")
            scale = 1000.0 if kind == int(mj.mjtJoint.mjJNT_SLIDE) else 1.0
            if self.pm.actuator_ctrllimited[i]:
                lo, hi = self.pm.actuator_ctrlrange[i]
            elif self.pm.jnt_limited[j]:
                lo, hi = self.pm.jnt_range[j]
            else:
                raise ValueError(f"actuator {i} requires explicit ctrlrange or joint range")
            joint = self.pm.joint(j).name
            if joint not in self.scene.names or any(c["joint"] == joint for c in self.controls):
                raise ValueError(f"expected a unique driven viewer joint, got {joint!r}")
            if self.scene.joint_types[self.scene.names.index(joint)] != ("slide" if scale == 1000 else "hinge"):
                raise ValueError(f"viewer and physical joint types disagree for {joint!r}")
            self.controls.append({"joint": joint, "name": mj.mj_id2name(self.pm, mj.mjtObj.mjOBJ_ACTUATOR, i) or f"actuator_{i}",
                                  "min": float(lo * scale), "max": float(hi * scale),
                                  "unit": "mm" if scale == 1000 else "rad"})
            self.joints.append((int(self.pm.jnt_qposadr[j]), scale))
        if not self.controls:
            raise ValueError("model has no actuators")
        self.mode = (self.project.modes or ["simulate"])[0]
        self.power, self.k = "on", 1.0
        self.gate, self.inbox = Gate(watched=False), Inbox()
        self._out, self._stop = emit, threading.Event()
        self.thread = threading.Thread(target=self._run, name="mujoco-session", daemon=True)
        self.still = None
        self.fatal = False
        self._sync()
        self.home = self._here()
        self.target = self.home.copy()

    def _here(self):
        """The targets that ask each driven joint to stay where it is."""
        return [max(c["min"], min(c["max"], float(self.pd.qpos[a] * scale)))
                for c, (a, scale) in zip(self.controls, self.joints, strict=True)]

    def _sync(self):
        mj.mj_forward(self.pm, self.pd)
        if self.mapping:
            self.mapping.transfer(self.pm, self.pd, self.scene.model, self.scene.data)
            self.scene.data.time = self.pd.time

    def hello(self, to=None):
        msg = wire.hello(self.robot, rate=self.project.rate, mode=self.mode, modes=[self.mode],
                         scene="default", power=self.power, paused=self.gate.paused, k=self.k)
        msg["controls"] = self.controls
        return msg if to is None else msg | {"to": to}

    def _frame(self):
        self._sync()
        return self.scene.frame(time.monotonic(), t=float(self.pd.time), mode=self.mode,
                                paused=self.gate.paused, k=self.k, power=self.power,
                                actual=[float(self.pd.qpos[a] * scale) for a, scale in self.joints],
                                target=list(self.target))

    def command(self, msg, page):
        if not isinstance(msg, dict) or not isinstance(msg.get("type"), str):
            self._out(refusal(msg, "command must have a type", page))
            return False
        if msg["type"] == "pause":
            if not isinstance(msg.get("on"), bool):
                self._out(refusal(msg, "pause.on must be boolean", page))
                return False
            self.gate.pause(msg["on"])
            return True
        for p, m, why in self.inbox.put(page, msg):
            self._out(refusal(m, why, p))
        self.gate.poke()
        return True

    def _apply(self, page, msg):
        try:
            kind = msg["type"]
            if kind == "targets":
                if problems := wire.check_targets(msg, self.robot):
                    raise ValueError(problems[0].message)
                values = msg["q"]
                if isinstance(values, list):
                    values = dict(zip(self.scene.names, values, strict=True))
                if not values.keys() <= {c["joint"] for c in self.controls}:
                    raise ValueError("only driven joints accept targets")
                q = [values.get(c["joint"], v) for c, v in zip(self.controls, self.target, strict=True)]
                for v, c in zip(q, self.controls, strict=True):
                    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not c["min"] <= v <= c["max"]:
                        raise ValueError(f"{c['name']} target must be {c['min']}..{c['max']} {c['unit']}")
                if self.power != "on":
                    raise ValueError("enable power before commanding targets")
                self.target = list(q)
            elif kind == "reset":
                if self.mapping:
                    mj.mj_resetData(self.pm, self.pd)
                else:
                    self.scene.reset()
                self._sync()
                self.target = self.home.copy()
            elif kind == "timescale":
                value = float(msg["k"])
                if not math.isfinite(value) or not .01 <= value <= 4:
                    raise ValueError("timescale must be between 0.01 and 4")
                self.k = value
            elif kind == "power":
                power = {"enable": "on", "clear": "on", "stop": "stopped", "release": "off"}[msg["action"]]
                if power == "stopped" and self.power == "off":
                    return
                # Stop holds with the actuators on: only Release may let a machine that carries its own weight go.
                if power != self.power and power != "off":
                    self.target = self._here()
                self.power = power
                bit = int(mj.mjtDisableBit.mjDSBL_ACTUATION)
                if power == "off":
                    self.pm.opt.disableflags |= bit
                else:
                    self.pm.opt.disableflags &= ~bit
            elif kind == "mode" and msg.get("mode") == self.mode:
                pass
            else:
                raise ValueError(f"unsupported command {kind}")
        except (ValueError, KeyError, TypeError) as e:
            self._out(refusal(msg, str(e), page))

    def start(self):
        self.thread.start()

    def stop(self):
        self._stop.set()
        self.gate.close()
        if self.thread.is_alive():
            self.thread.join()

    def _run(self):
        try:
            dt = 1 / self.project.rate["frame_hz"]
            remainder = 0.0
            while not self._stop.is_set():
                version = self.gate.version
                while not self.inbox.empty():
                    self._apply(*self.inbox.get())
                if not self.gate.open:
                    if self.gate.paused:
                        self.still = self._frame()
                        self._out(self.still)
                    self.gate.wait(version)
                    self.still = None
                    continue
                self.pd.ctrl[:] = [v / scale for v, (_, scale) in zip(self.target, self.joints, strict=True)]
                remainder += dt * self.k / self.pm.opt.timestep
                steps = int(remainder)
                remainder -= steps
                if steps:
                    mj.mj_step(self.pm, self.pd, nstep=steps)
                self._out(self._frame())
                time.sleep(dt)
        except Exception as e:
            self.fatal = True
            self._out({"type": "error", "message": str(e), "fatal": True})
