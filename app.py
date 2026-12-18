from __future__ import annotations

import argparse
import datetime
import json
import sys
from dataclasses import asdict
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

import config
from designs import build_model, get, names as design_names
from renderers.base import CameraPose, LightSetup, RenderRequest, build_renderer
from scene.scene_builder import default_scene, write_scene_file


def cmd_build(args) -> None:
    result = build_model(args.preset, args.params, args.out)
    import history as reg

    entry = None
    if args.out is None:
        entry = reg.record(args.preset, result.params, result.glb_path,
                           result.manifest_path, note=args.note,
                           parent=args.parent)
    print(json.dumps({"glb": result.glb_path, "preset": result.preset,
                      "parts": result.parts, "entry": entry}, indent=2))


def cmd_history(args) -> int:
    import history as reg

    entries = reg.load()
    if args.preset:
        entries = [e for e in entries if e.get("preset") == args.preset]
    print(json.dumps(entries[-args.limit:], indent=2))
    return 0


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


def cmd_export(args) -> int:
    from interop.bom import apply_rates, build_bom, print_bom, write_bom
    from interop.ifc import export_ifc
    from interop.plan import write_plan
    from interop.step import export_step

    design = get(args.preset)
    params = dict(design.PARAMS)
    for kv in (args.params or []):
        k, v = kv.split("=", 1)
        params[k] = v
    parts, _ = design.build(params)
    palette = dict(design.PALETTE)

    out_dir = Path(args.out) if args.out else config.OUTPUT_DIR / "export" / args.preset
    formats = [f.strip() for f in args.formats.split(",") if f.strip()]
    written = {}
    if "step" in formats:
        written["step"] = str(export_step(parts, out_dir / "model.step"))
    if "ifc" in formats:
        written["ifc"] = str(export_ifc(parts, out_dir / "model.ifc"))
    if "plan" in formats:
        written["plan"] = str(write_plan(parts, palette, args.height,
                                         out_dir / f"plan-{args.height:.2f}m.svg"))
    if "bom" in formats:
        rows = build_bom(parts, palette)
        total = None
        if args.rates:
            rates = json.loads(Path(args.rates).read_text())
            total = apply_rates(rows, rates)
        j, c = write_bom(rows, out_dir / "bom")
        written["bom_json"] = str(j)
        written["bom_csv"] = str(c)
        print_bom(rows, total)
    print(json.dumps({"preset": args.preset, "exports": written}, indent=2))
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


def cmd_animate(args) -> int:
    from anim.timeline import build_timeline
    from designs import get

    design = get(args.preset)
    params = dict(design.PARAMS)
    for kv in (args.params or []):
        k, v = kv.split("=", 1)
        params[k] = v
    parts, _ = design.build(params)
    built = build_model(args.preset, args.params or None)
    scene = default_scene(built.glb_path, args.preset, built.interior_lights)

    date_parts = args.date.split("-")
    day = (datetime.date(2001, int(date_parts[0]), int(date_parts[1]))
           .timetuple().tm_yday)
    h0, h1 = (float(x) for x in args.hours.split("-"))
    spec = build_timeline(parts, design, args.mode, args.frames,
                          open_doors=args.open,
                          sun={"lat": args.lat, "lon": args.lon, "day": day,
                               "hour_start": h0, "hour_end": h1, "tz": args.tz})
    scene["environment"]["animation"] = spec
    scene["environment"]["ssao"] = False

    request = RenderRequest(
        model_path=scene["model_path"],
        output="animation",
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
    return 0


def cmd_view(args) -> None:
    from viewer.server import ViewingHandler

    built = build_model(args.preset, args.params)
    scene_path, scene_url = write_scene_file(built.glb_path, args.preset, built.interior_lights)
    handler = partial(ViewingHandler, directory=str(config.PROJECT_ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    port = server.server_address[1]
    url = f"http://localhost:{port}/viewer/index.html?scene={scene_url}&preset={args.preset}"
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
    p_build.add_argument("--note", default=None,
                         help="history note, e.g. 'added a porch'")
    p_build.add_argument("--parent", default=None,
                         help="id of the history entry this build edits")
    p_build.set_defaults(func=cmd_build, params=[])

    p_hist = sub.add_parser("history",
                            help="list past builds (the model history panel)")
    p_hist.add_argument("--preset", default=None, help="filter by design name")
    p_hist.add_argument("--limit", type=int, default=50)
    p_hist.set_defaults(func=cmd_history)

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

    p_ex = sub.add_parser("export",
                          help="interoperability exports: step, ifc, plan, bom")
    preset_args(p_ex)
    p_ex.add_argument("--formats", default="step,bom",
                      help="comma list: step, ifc, plan, bom")
    p_ex.add_argument("--height", type=float, default=1.0,
                      help="cut height for the floor plan (m)")
    p_ex.add_argument("--rates", default=None,
                      help="JSON rates file for the BOM, e.g. {\"walls\": {\"per_m3\": 250}}")
    p_ex.add_argument("--out", default=None, help="output directory")
    p_ex.set_defaults(func=cmd_export, params=[])

    p_anim = sub.add_parser("animate",
                            help="choreographed MP4: walkthrough, day-night "
                                 "cycle, construction sequence, or full story")
    preset_args(p_anim)
    p_anim.add_argument("--mode", choices=["walkthrough", "daynight",
                                           "construction", "story"],
                        default="walkthrough")
    p_anim.add_argument("--open", dest="open", action="store_true", default=None,
                        help="swing parts declared in the design's HINGES "
                             "(default: on for walkthrough/story)")
    p_anim.add_argument("--no-open", dest="open", action="store_false",
                        help="keep hinged parts closed")
    p_anim.add_argument("--frames", type=int, default=120)
    p_anim.add_argument("--width", type=int, default=config.RENDER_WIDTH)
    p_anim.add_argument("--height", type=int, default=config.RENDER_HEIGHT)
    p_anim.add_argument("--lat", type=float, default=40.0,
                        help="latitude for the day-night sun (daynight/story)")
    p_anim.add_argument("--lon", type=float, default=0.0)
    p_anim.add_argument("--date", default="06-21", help="MM-DD")
    p_anim.add_argument("--hours", default="6-20", help="'6-20' clock hours")
    p_anim.add_argument("--tz", type=float, default=0.0, help="UTC offset hours")
    p_anim.add_argument("--renderer", default=None, help="override config.RENDERER")
    p_anim.set_defaults(func=cmd_animate, params=[])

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
