"""Exercise both real operator hosts on ephemeral loopback ports."""
import asyncio
from aiohttp.test_utils import TestServer
from aiohttp import ClientSession

from serve import ROOT, application
from check_ws import main as exercise


async def check():
    for case in ("arm", "stewart"):
        async with TestServer(application(ROOT / case)) as server, ClientSession() as client:
            for path in ("/control.html", "/operator.json", "/hwc/operator/viewcube.js",
                         "/hwc/operator/position/control.js", "/three/build/three.module.js",
                         "/assets/robot.json"):
                async with client.get(server.make_url(path)) as response:
                    response.raise_for_status()
            async with asyncio.timeout(15):
                await exercise(str(server.make_url("/ws").with_scheme("ws")))


if __name__ == "__main__":
    asyncio.run(check())
