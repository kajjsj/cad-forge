"""The CD slot: every module in this package is a swappable design.

A design file must define:
    PARAMS   dict   recipe parameters
    PALETTE  dict   part-name -> color/opacity (scene dressing)
    build(p) -> (parts: dict[str, Workplane], interior_lights: list)
and may define:
    CAMERA   dict   default view (azimuth_deg, elevation_deg, distance_factor)

The player (app.py, scene_builder, renderers) auto-discovers every file
here; adding a design means adding one file and touching nothing else.
"""
from __future__ import annotations

import importlib
from pathlib import Path

import cad.shapes as shapes

_CACHE: dict[str, object] | None = None


def _load() -> dict[str, object]:
    global _CACHE
    if _CACHE is None:
        _CACHE = {}
        for f in sorted(Path(__file__).parent.glob("*.py")):
            if f.name.startswith("_"):
                continue
            _CACHE[f.stem] = importlib.import_module(f"{__name__}.{f.stem}")
    return _CACHE


def names() -> list[str]:
    return sorted(_load())


def get(name: str):
    designs = _load()
    if name not in designs:
        raise KeyError(f"Unknown design {name!r}. Available: {', '.join(names())}")
    return designs[name]


def build_model(preset: str = "default", params: dict | None = None,
                out_path: str | None = None) -> shapes.BuilderResult:
    design = get(preset)
    p = dict(design.PARAMS)
    if params:
        p.update(params)
    parts, lights = design.build(p)
    out = shapes.export_gltf(parts, out_path)
    return shapes.BuilderResult(glb_path=str(out), preset=preset, params=p,
                                parts=list(parts), interior_lights=lights)
