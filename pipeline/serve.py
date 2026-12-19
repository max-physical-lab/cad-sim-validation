"""One local operator page and one shared simulation per process."""
import argparse
import tomllib
from pathlib import Path

from aiohttp import web
from hwc.serve import WEB
from hwc.serve.app import Config, make_app, run_app
from hwc.project import load_project
from session import Session

ROOT = Path(__file__).resolve().parents[1]


def application(root):
    project = load_project(root)
    options = root / "operator.toml"
    settings = tomllib.loads(options.read_text()) if options.exists() else {}
    app = make_app(Config(build=lambda emit: Session(root, emit)))

    async def index(request):
        return web.FileResponse(WEB / "operator/position/control.html")

    async def config(request):
        return web.json_response({"title": root.name, **settings})

    for path in ("/", "/control.html"):
        app.router.add_get(path, index)
    app.router.add_get("/operator.json", config)
    app.router.add_static("/assets/", project.assets)
    app.router.add_static("/three/", ROOT / "node_modules/three")
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("--port", type=int, default=18767)
    args = parser.parse_args()
    run_app(application(args.project.resolve()), host="127.0.0.1", port=args.port)
