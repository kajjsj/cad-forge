from __future__ import annotations

from pathlib import Path

import config


PALETTES: dict[str, dict] = {
    "default": {
        "walls": {"color": "#e8dcc8"},
        "roof": {"color": "#8b3a2f"},
        "door": {"color": "#4a6b3a"},
        "chimney": {"color": "#6b5b4f"},
        "glass": {"color": "#aac6d8", "opacity": 0.45},
        "interior": {"color": "#efe9df"},
        "floor": {"color": "#9b7653"},
    },
    "cabin": {
        "walls": {"color": "#8a5a33"},
        "roof": {"color": "#3f4a3c"},
        "door": {"color": "#5b3a24"},
        "chimney": {"color": "#6f6f6f"},
        "glass": {"color": "#aac6d8", "opacity": 0.45},
        "interior": {"color": "#d9c9ae"},
        "floor": {"color": "#6f4e2d"},
    },
    "modern": {
        "walls": {"color": "#b8b2a8"},
        "upper": {"color": "#b0722f"},
        "roofs": {"color": "#3a3f45"},
        "columns": {"color": "#3a3f45"},
        "door": {"color": "#2f3338"},
        "glass": {"color": "#aac6d8", "opacity": 0.5},
        "interior": {"color": "#efe9df"},
        "floor": {"color": "#a97e4f"},
        "stairs": {"color": "#a97e4f"},
        "patio": {"color": "#c9c4bc"},
    },
}

DEFAULT_PALETTE: dict = {
    "walls": {"color": "#cfc8bd"},
    "roof": {"color": "#8b3a2f"},
    "door": {"color": "#4a6b3a"},
    "chimney": {"color": "#6b5b4f"},
    "glass": {"color": "#aac6d8", "opacity": 0.45},
    "interior": {"color": "#efe9df"},
    "floor": {"color": "#9b7653"},
}


DEFAULT_CAMERAS: dict[str, dict] = {
    "default": {"azimuth_deg": 35.0, "elevation_deg": 22.0, "distance_factor": 1.0},
    "cabin": {"azimuth_deg": 35.0, "elevation_deg": 22.0, "distance_factor": 1.0},
    "modern": {"azimuth_deg": 15.0, "elevation_deg": 16.0, "distance_factor": 1.0},
}

DEFAULT_CAMERA: dict = {"azimuth_deg": 35.0, "elevation_deg": 22.0, "distance_factor": 1.0}


def default_scene(model_path: str, preset: str = "default",
                  interior_lights: list | None = None) -> dict:
    return {
        "model_path": str(model_path),
        "model_url": _model_url(model_path),
        "preset": preset,
        "camera": dict(DEFAULT_CAMERAS.get(preset, DEFAULT_CAMERA)),
        "lights": {
            "hemisphere_intensity": 1.15,
            "sun_intensity": 1.8,
            "sun_azimuth_deg": 45.0,
            "sun_elevation_deg": 55.0,
            "background_color": "#dfe7ef",
        },
        "ground": {"size": 60, "color": "#7da05f"},
        "materials": PALETTES.get(preset, DEFAULT_PALETTE),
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
