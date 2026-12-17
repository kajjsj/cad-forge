from __future__ import annotations

from pathlib import Path

import config
from designs import get


DEFAULT_CAMERA: dict = {"azimuth_deg": 35.0, "elevation_deg": 22.0, "distance_factor": 1.0}


def default_scene(model_path: str, preset: str = "default",
                  interior_lights: list | None = None) -> dict:
    design = get(preset)
    return {
        "model_path": str(model_path),
        "model_url": _model_url(model_path),
        "preset": preset,
        "camera": dict(getattr(design, "CAMERA", DEFAULT_CAMERA)),
        "lights": {
            "hemisphere_intensity": 0.5,
            "sun_intensity": 2.2,
            "sun_azimuth_deg": 45.0,
            "sun_elevation_deg": 55.0,
            "background_color": "#dfe7ef",
        },
        "ground": {"size": 60, "color": "#7da05f"},
        "environment": {
            "trees": 16,
            "sky_top": "#5aa7e0",
            "sky_bottom": "#dfe7ef",
            "grass": "#7da05f",
            "env_intensity": 1.0,
            "exposure": 1.1,
            "ssao": True,
        },
        "materials": dict(design.PALETTE),
        "interior_lights": interior_lights or [],
    }


def write_scene_file(model_path: str, preset: str = "default",
                     interior_lights: list | None = None) -> tuple:
    import json

    scene = default_scene(model_path, preset, interior_lights)
    out = config.OUTPUT_DIR / "scene.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scene))
    return str(out), _model_url(out)


def _model_url(model_path: str) -> str:
    root = Path(config.PROJECT_ROOT)
    p = Path(model_path).resolve()
    return "/" + p.relative_to(root).as_posix()
