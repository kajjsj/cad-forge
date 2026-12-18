"""Sun study: renders a model across the hours of a day at a real place,
using the actual solar position for each hour. Generic — works on any
design; nothing here knows what the model looks like.

Usage (via app.py):
  python app.py sunstudy --preset villa --lat 51.5 --lon 0.0 --date 06-21
"""
from __future__ import annotations

import json
from pathlib import Path

import config
from designs import build_model
from renderers.base import CameraPose, LightSetup, RenderRequest, build_renderer
from scene.scene_builder import default_scene
from sim.sunpos import shadow_hint, sun_position


def parse_date(date: str) -> int:
    """'MM-DD' or 'YYYY-MM-DD' -> day of year."""
    parts = date.split("-")
    month, day = int(parts[-2]), int(parts[-1])
    cum = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    return cum[month - 1] + day


def parse_hours(spec: str, step: float) -> list[float]:
    """'8-18' or '8,12,17' -> list of local hours."""
    if "," in spec:
        return [float(h) for h in spec.split(",")]
    if "-" in spec:
        lo, hi = (float(x) for x in spec.split("-"))
        out, h = [], lo
        while h <= hi + 1e-9:
            out.append(round(h, 4))
            h += step
        return out
    return [float(spec)]


def run_sunstudy(preset: str, lat: float, lon: float, date: str, hours_spec: str,
                 step: float, tz: float, renderer_name: str | None,
                 params: dict | None = None, out_dir: str | None = None) -> dict:
    doy = parse_date(date)
    hours = parse_hours(hours_spec, step)
    built = build_model(preset, params)
    scene = default_scene(built.glb_path, preset, built.interior_lights)

    out = Path(out_dir) if out_dir else (config.OUTPUT_DIR / "sunstudy")
    out.mkdir(parents=True, exist_ok=True)

    renderer = build_renderer(renderer_name)
    renderer.setup()
    results = []
    try:
        for hour in hours:
            sun = sun_position(lat, lon, doy, hour, tz)
            if not sun.daylight:
                results.append({"hour": hour, "sun": None, "note": "below horizon"})
                continue
            lights = dict(scene["lights"])
            lights["sun_azimuth_deg"] = sun.azimuth_deg
            lights["sun_elevation_deg"] = sun.elevation_deg
            lights["hemisphere_intensity"] = 0.5 + 0.5 * max(0.0, sun.elevation_deg) / 90.0
            lights["sun_intensity"] = 2.2 * min(1.0, 0.3 + sun.elevation_deg / 60.0)
            req = RenderRequest(
                model_path=scene["model_path"],
                camera=CameraPose(**scene["camera"]),
                lights=LightSetup(**lights),
                materials=scene["materials"],
                ground_color=scene["ground"]["color"],
                environment=scene["environment"],
                width=config.RENDER_WIDTH, height=config.RENDER_HEIGHT,
            )
            res = renderer.render(req)
            results.append({
                "hour": hour,
                "sun_azimuth_deg": round(sun.azimuth_deg, 1),
                "sun_elevation_deg": round(sun.elevation_deg, 1),
                "shadow_length_per_height": round(shadow_hint(sun.elevation_deg), 2)
                if sun.elevation_deg > 0.5 else None,
                "file": res.files[0] if res.files else None,
            })
    finally:
        renderer.teardown()

    summary = {
        "preset": preset, "lat": lat, "lon": lon, "date": date,
        "day_of_year": doy, "tz": tz, "frames": results,
    }
    sp = out / f"sunstudy-{preset}-{date.replace('-', '')}.json"
    sp.write_text(json.dumps(summary, indent=2))
    summary["summary_path"] = str(sp)
    return summary


def print_summary(summary: dict) -> None:
    print(f"sun study: {summary['preset']} at lat {summary['lat']}, "
          f"lon {summary['lon']}, day {summary['day_of_year']}")
    for fr in summary["frames"]:
        if fr.get("sun") is None and "below" in str(fr.get("note", "")):
            print(f"  {fr['hour']:5.1f}h  sun below horizon")
        else:
            print(f"  {fr['hour']:5.1f}h  sun az {fr['sun_azimuth_deg']:5.1f} el "
                  f"{fr['sun_elevation_deg']:5.1f}  shadow x{fr['shadow_length_per_height']}"
                  f"  -> {Path(fr['file']).name if fr['file'] else '(no frame)'}")
    print(f"summary: {summary['summary_path']}")
