"""cad-forge CLI: build + view + render.

    python app.py build --preset default            # CAD → output/<preset>.glb
    python app.py render --preset default           # headless PNG → output/renders/
    python app.py render --renderer blender ...     # photoreal path-traced PNG
    python app.py view --preset default             # serve interactive viewer
"""

from __future__ import annotations

import argparse
import functools
import http.server
import threading
from pathlib import Path

import config
from cad.presets import PRESETS, build_and_export
from renderers.base import get_renderer
from scene import SceneDescription

REPO_ROOT = Path(__file__).resolve().parent


def _glb_path(preset: str) -> Path:
    return REPO_ROOT / config.OUTPUT_DIR / f"{preset}.glb"


def _scene_path(preset: str) -> Path:
    return REPO_ROOT / config.OUTPUT_DIR / f"{preset}.scene.json"


def cmd_build(args) -> None:
    if args.preset not in PRESETS:
        raise SystemExit(f"unknown preset {args.preset!r}; available: {', '.join(PRESETS)}")
    glb, scene = build_and_export(args.preset, _glb_path(args.preset))
    scene_path = _scene_path(args.preset)
    scene.save(scene_path)
    print(f"built {glb}  ({glb.stat().st_size / 1e6:.2f} MB)")
    print(f"scene {scene_path}")


def cmd_render(args) -> None:
    if args.preset not in PRESETS:
        raise SystemExit(f"unknown preset {args.preset!r}; available: {', '.join(PRESETS)}")
    glb, scene = build_and_export(args.preset, _glb_path(args.preset))
    scene_path = _scene_path(args.preset)
    scene.save(scene_path)

    out = REPO_ROOT / config.RENDER_DIR / f"{scene.name}-{args.renderer}.png"
    request = _make_request(glb, scene, scene_path, out, args.width, args.height)
    renderer = get_renderer(args.renderer)
    print(f"rendering {glb.name} with {renderer.name} → {out}")
    result = renderer.render(request)
    print(f"done {result.out_path} ({result.width}x{result.height})")


def _make_request(glb, scene, scene_path, out, width, height):
    from renderers.base import RenderRequest
    return RenderRequest(
        model_path=glb,
        scene=scene,
        scene_json_path=scene_path,
        out_path=out,
        width=width,
        height=height,
    )


def cmd_view(args) -> None:
    if args.preset not in PRESETS:
        raise SystemExit(f"unknown preset {args.preset!r}; available: {', '.join(PRESETS)}")
    if not _glb_path(args.preset).exists():
        print("model missing, building first...")
        cmd_build(args)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(REPO_ROOT))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    url = f"http://127.0.0.1:{args.port}/viewer/index.html?model=/{config.OUTPUT_DIR}/{args.preset}.glb&scene=/{config.OUTPUT_DIR}/{args.preset}.scene.json"
    print(f"viewer: {url}  (Ctrl-C to stop)")
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nbye")


def main() -> None:
    ap = argparse.ArgumentParser(prog="cad-forge")
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build")
    b.add_argument("--preset", default="default")

    r = sub.add_parser("render")
    r.add_argument("--preset", default="default")
    r.add_argument("--renderer", default=config.RENDERER,
                   choices=["playwright", "blender", "pyrender"])
    r.add_argument("--width", type=int, default=config.RENDER_WIDTH)
    r.add_argument("--height", type=int, default=config.RENDER_HEIGHT)

    v = sub.add_parser("view")
    v.add_argument("--preset", default="default")
    v.add_argument("--port", type=int, default=8000)

    args = ap.parse_args()
    {"build": cmd_build, "render": cmd_render, "view": cmd_view}[args.cmd](args)


if __name__ == "__main__":
    main()
