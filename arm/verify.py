"""Independent MuJoCo checks for kinematics and actuator response."""
import math
from pathlib import Path
import mujoco
import numpy as np
import spec

m = mujoco.MjModel.from_xml_path(str(Path(__file__).with_name("arm.xml")))
assert m.nu == 2 and m.njnt == 2
d = mujoco.MjData(m)
d.qpos[:] = [0.3, -0.5]
mujoco.mj_forward(m, d)
tip = d.site("tip").xpos.copy()
length = spec.LENGTH_MM / 1000
expected = [length * (math.sin(.3) + math.sin(-.2)), 0, (spec.BASE_HEIGHT_MM + spec.SHOULDER_CLEARANCE_MM) / 1000 + length * (math.cos(.3) + math.cos(-.2))]
err = float(np.linalg.norm(tip - expected))
def check_fk(measured, reference):
    assert np.linalg.norm(measured - reference) < 1e-8, (measured, reference)

check_fk(tip, expected)
d.ctrl[:] = [-0.5, 0.4]
for _ in range(2500):
    mujoco.mj_step(m, d)
assert np.all(np.isfinite(d.qpos)) and np.linalg.norm(d.qpos) > .1
print("time", d.time, "q", d.qpos, "actuator_force", d.actuator_force, "FK_error_m", err)
assert np.linalg.norm(d.qpos - d.ctrl) < .12
# The opposite axis is an intentionally wrong FK prediction.
bad = [length * (-math.sin(.3) - math.sin(-.2)), 0, expected[2]]
try:
    check_fk(tip, bad)
except AssertionError:
    pass
else:
    raise AssertionError("negative control unexpectedly accepted")
print("negative axis control rejected")
