from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

import config
from designs import build_model, names as design_names
from renderers.base import CameraPose, LightSetup, RenderRequest, build_renderer
from scene.scene_builder import default_scene, write_scene_file


def cmd_build(args) -> None:
    result = build_model(args.preset, args.params, args.out)
    print(json.dumps({"glb": result.glb_path, "preset": result.preset,
                      "parts": result.parts}, indent=2))


def cmd_render(args) -> None:
    built = build_model(args.preset, args.params)
    scene = default_scene(built.glb_path, args.preset, built.interior_lights)
    if args.samples is not None:
        scene["environment"]["cycles_samples"] = args.samples
    if args.dof is not None:
        scene["environment"]["dof_fstop"] = args.dof
    if args.exposure is not None:
        scene["environment"]["blender_exposure"] = args.exposure
    request = RenderRequest(
        model_path=scene["model_path"],
        output=args.output,
        camera=CameraPose(**scene["camera"]),
        lights=LightSetup(**scene["lights"]),
        materials=scene["materials"],
        ground_color=scene["ground"]["color"],
        environment=scene["environment"],
        width=args.width,
        height=args.height,
        frames=args.frames,
    )
    renderer = build_renderer(args.renderer)
    renderer.setup()
    try:
        result = renderer.render(request)
    finally:
        renderer.teardown()
    print(json.dumps({"job_dir": result.job_dir, "files": result.files,
                      "metadata": result.metadata}, indent=2))


def cmd_inspect(args) -> int:
    from qa.inspect import inspect

    return inspect(args.preset, args.params, with_render=args.render)


def cmd_sunstudy(args) -> int:
    from sim.sunstudy import print_summary, run_sunstudy

    summary = run_sunstudy(
        args.preset, args.lat, args.lon, args.date, args.hours, args.step,
        args.tz, args.renderer, args.params)
    print_summary(summary)
    return 0


def cmd_analyze(args) -> int:
    from designs import get
    from qa.inspect import Report
    from sim.climate import analyze_climate

    design = get(args.preset)
    params = dict(design.PARAMS)
    for kv in (args.params or []):
        k, v = kv.split("=", 1)
        params[k] = v
    parts, _ = design.build(params)
    report = Report()
    stats = analyze_climate(parts, report)
    report.print()
    print(json.dumps({k: round(v, 2) if isinstance(v, float) else v
                      for k, v in stats.items() if k != "slopes"}, indent=2))
    return 1 if report.fails else 0


def cmd_view(args) -> None:
    built = build_model(args.preset, args.params)
    scene_path, scene_url = write_scene_file(built.glb_path, args.preset, built.interior_lights)
    handler = partial(SimpleHTTPRequestHandler, directory=str(config.PROJECT_ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    port = server.server_address[1]
    url = f"http://localhost:{port}/viewer/index.html?scene={scene_url}"
    print(f"Display case running: {url}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="cad-forge", description="Parametric CAD + Three.js pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    def preset_args(p):
        p.add_argument("--preset", default="default",
                       help=f"design: one of {', '.join(design_names())}")
        p.add_argument("--param", dest="params", action="append", default=[],
                       help="override, e.g. --param width=12")

    p_build = sub.add_parser("build", help="build the model -> glTF (.glb)")
    preset_args(p_build)
    p_build.add_argument("--out", default=None, help="output .glb path")
    p_build.set_defaults(func=cmd_build, params=[])

    p_render = sub.add_parser("render", help="headless render (photo booth)")
    preset_args(p_render)
    p_render.add_argument("--output", choices=["png", "turntable"], default="png")
    p_render.add_argument("--width", type=int, default=config.RENDER_WIDTH)
    p_render.add_argument("--height", type=int, default=config.RENDER_HEIGHT)
    p_render.add_argument("--frames", type=int, default=60)
    p_render.add_argument("--renderer", default=None, help="override config.RENDERER")
    p_render.add_argument("--samples", type=int, default=None,
                          help="Cycles samples (Blender renderer)")
    p_render.add_argument("--dof", type=float, default=None, metavar="FSTOP",
                          help="depth of field f-stop, e.g. 2.8 (Blender renderer)")
    p_render.add_argument("--exposure", type=float, default=None,
                          help="exposure in stops (Blender renderer)")
    p_render.set_defaults(func=cmd_render)

    p_inspect = sub.add_parser("inspect", help="QA checks: z-fighting, palette, contacts, stability")
    preset_args(p_inspect)
    p_inspect.add_argument("--render", action="store_true",
                           help="also render twice and check determinism")
    p_inspect.set_defaults(func=cmd_inspect)

    p_sun = sub.add_parser("sunstudy",
                           help="render the design across the hours of a day "
                                "at a real place (solar position math)")
    preset_args(p_sun)
    p_sun.add_argument("--lat", type=float, default=40.0)
    p_sun.add_argument("--lon", type=float, default=0.0)
    p_sun.add_argument("--date", default="06-21", help="MM-DD (or YYYY-MM-DD)")
    p_sun.add_argument("--hours", default="8-18", help="'8-18' or '8,12,17'")
    p_sun.add_argument("--step", type=float, default=2.0)
    p_sun.add_argument("--tz", type=float, default=0.0, help="UTC offset hours")
    p_sun.add_argument("--renderer", default=None, help="override config.RENDERER")
    p_sun.set_defaults(func=cmd_sunstudy)

    p_an = sub.add_parser("analyze",
                          help="climate proxies from the geometry: roof slopes, "
                               "pooling risk, envelope areas")
    preset_args(p_an)
    p_an.set_defaults(func=cmd_analyze, params=[])

    p_view = sub.add_parser("view", help="serve the interactive Three.js viewer")
    preset_args(p_view)
    p_view.add_argument("--port", type=int, default=8000)
    p_view.set_defaults(func=cmd_view, params=[])

    args = parser.parse_args(argv)
    args.params = parse_params(getattr(args, "params", []))
    return args.func(args) or 0


def parse_params(items: list) -> dict | None:
    out = {}
    for item in items:
        if "=" not in item:
            raise SystemExit(f"Bad --param {item!r}: expected key=value")
        k, v = item.split("=", 1)
        try:
            out[k] = int(v) if v.isdigit() else float(v)
        except ValueError:
            out[k] = v
    return out or None


if __name__ == "__main__":
    sys.exit(main())
