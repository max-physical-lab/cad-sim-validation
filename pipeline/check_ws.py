"""Check hwc.serve hello, live targets, pause, reset, a Stop that holds and actuator release."""
import asyncio
import sys
from aiohttp import ClientSession


async def kind(ws, wanted, timeout=10):
    while True:
        msg = await asyncio.wait_for(ws.receive_json(), timeout)
        if msg.get("type") == "refused":
            raise AssertionError(msg)
        if msg.get("type") == wanted:
            return msg


async def main(url):
    async with ClientSession() as client:
        async with client.ws_connect(url) as ws:
            hello = await kind(ws, "hello")
            controls = hello["controls"]
            assert controls and all(c["min"] < c["max"] for c in controls)
            before = await kind(ws, "frame")
            await ws.send_json({"type": "targets", "q": {controls[0]["joint"]: controls[0]["max"] + 1}})
            while (await ws.receive_json()).get("type") != "refused":
                pass
            await ws.send_json({"type": "timescale", "k": .5})
            while (await kind(ws, "frame"))["k"] != .5:
                pass
            target = [c["min"] + .7 * (c["max"] - c["min"]) for c in controls]
            await ws.send_json({"type": "targets", "q": {c["joint"]: v for c,v in zip(controls,target,strict=True)}})
            for _ in range(200):
                frame = await kind(ws, "frame")
                if frame.get("target") == target and max(abs(a-b) for a,b in zip(frame["actual"], before["actual"])) > .01:
                    break
            else:
                raise AssertionError("actuators did not respond")
            await ws.send_json({"type": "pause", "on": True})
            while not (frame := await kind(ws, "frame"))["paused"]:
                pass
            paused_time = frame["t"]
            async with client.ws_connect(url) as watcher:
                await kind(watcher, "hello")
                still = await kind(watcher, "frame")
                assert still["paused"] and still["t"] == paused_time
            await ws.send_json({"type": "reset"})
            while (frame := await kind(ws, "frame"))["t"] != 0:
                pass
            assert frame["target"] == before["target"]
            assert all(abs(x) < 1e-8 for x in frame["actual"])
            await ws.send_json({"type": "pause", "on": False})

            async def power(action, state):
                await ws.send_json({"type": "power", "action": action})
                while (frame := await kind(ws, "frame")).get("power") != state:
                    pass
                return frame

            async def after(frame, seconds):
                end = frame["t"] + seconds
                while (frame := await kind(ws, "frame"))["t"] < end:
                    pass
                return frame

            def moved(a, b):
                return max(abs(x-y) / (c["max"] - c["min"]) for x,y,c in zip(a["actual"], b["actual"], controls, strict=True))

            await ws.send_json({"type": "targets", "q": {c["joint"]: v for c,v in zip(controls,target,strict=True)}})
            while moved(frame, before) < .05:
                frame = await kind(ws, "frame")
            stopped = await after(await power("stop", "stopped"), .3)
            held = await after(stopped, 1)
            assert moved(held, stopped) < .005, "Stop let the machine go"
            assert max(abs(a-b) for a,b in zip(held["target"], target, strict=True)) > .01, "Stop kept the old target"
            released = await after(await power("release", "off"), .3)
            await ws.send_json({"type": "power", "action": "stop"})
            again = await power("enable", "on")
            assert moved({"actual": again["target"]}, again) < .02, "Enable jumps to the target before the release"
            await power("release", "off")
            print("OK", len(controls), "actuators; paused at", paused_time, "reset; Stop held within", round(moved(held, stopped), 5),
                  "of the range; released it moved", round(moved(released, held), 3))


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(sys.argv[1]), 20))
