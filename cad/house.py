"""Parametric builders (CadQuery) → tagged parts for glTF export.

The CAD brain owns exact B-REP geometry. Each part carries a material name
from cad/palette.py; export.py turns parts into a textured glTF scene.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

import cadquery as cq


@dataclass
class Part:
    name: str
    shape: cq.Workplane
    material: str


@dataclass
class HouseParams:
    # masses (meters)
    main_w: float = 10.0
    main_d: float = 6.0
    main_h: float = 3.4
    clad_w: float = 6.0
    clad_d: float = 6.5
    clad_h: float = 4.8
    slab_t: float = 0.2
    roof_t: float = 0.28
    roof_overhang: float = 0.45
    # Level 2: rounded material transitions
    fillet_r: float = 0.12      # rounds vertical wall edges (0 disables)
    chamfer_c: float = 0.045    # bevels roof slab top edges (0 disables)
    # openings
    win_w: float = 2.4
    win_h: float = 1.8
    win_sill: float = 0.9
    frame_t: float = 0.09
    glass_offset: float = 0.10


def _box(w: float, d: float, h: float) -> cq.Workplane:
    return cq.Workplane("XY").box(w, d, h)


def _fillet_verticals(shape: cq.Workplane, radius: float) -> cq.Workplane:
    if radius <= 0:
        return shape
    try:
        return shape.edges("|Z").fillet(radius)
    except Exception:
        return shape


def _chamfer_top(shape: cq.Workplane, distance: float) -> cq.Workplane:
    if distance <= 0:
        return shape
    try:
        return shape.edges(">Z").chamfer(distance)
    except Exception:
        return shape


def build_house(p: Optional[HouseParams] = None) -> List[Part]:
    p = p or HouseParams()
    parts: List[Part] = []

    slab = _box(p.main_w + 2.0, p.clad_d + 2.0, p.slab_t)
    parts.append(Part("terrace_slab", _fillet_verticals(slab, min(0.08, p.fillet_r)), "ground"))

    main = _box(p.main_w, p.main_d, p.main_h).translate((0, 0, p.slab_t + p.main_h / 2))
    clad_x = p.main_w / 2 + p.clad_w / 2 - 1.2
    clad = _box(p.clad_w, p.clad_d, p.clad_h).translate((clad_x, -0.5, p.slab_t + p.clad_h / 2))

    openings: List[Tuple[str, float, float, float, float]] = [
        ("main_volume", -p.main_w / 4, p.win_w, p.win_h, p.slab_t + p.win_sill + p.win_h / 2),
        ("main_volume", p.main_w / 4, p.win_w, p.win_h, p.slab_t + p.win_sill + p.win_h / 2),
        ("cladding_volume", clad_x - 1.0, 1.1, 2.3, p.slab_t + 1.15),
    ]
    face_y = {"main_volume": p.main_d / 2, "cladding_volume": -p.clad_d / 2 - 0.5}
    sign = {"main_volume": 1.0, "cladding_volume": -1.0}

    volumes = {"main_volume": main, "cladding_volume": clad}
    for owner, cx, ow, oh, cz in openings:
        depth = {"main_volume": p.main_d, "cladding_volume": p.clad_d}[owner]
        cut = _box(ow, depth + 0.4, oh).translate((cx, face_y[owner], cz))
        volumes[owner] = volumes[owner].cut(cut)

    main = _fillet_verticals(volumes["main_volume"], p.fillet_r) if p.fillet_r > 0 else volumes["main_volume"]
    clad = _fillet_verticals(volumes["cladding_volume"], p.fillet_r) if p.fillet_r > 0 else volumes["cladding_volume"]
    parts.append(Part("main_volume", main, "stucco"))
    parts.append(Part("cladding_volume", clad, "wood_cladding"))

    for owner, cx, ow, oh, cz in openings:
        fy = face_y[owner]
        s = sign[owner]
        frame = _box(ow + 2 * p.frame_t, 0.12, oh + 2 * p.frame_t).cut(
            _box(ow, 0.12, oh)
        ).translate((cx, fy, cz))
        glass = _box(ow, 0.02, oh).translate((cx, fy - s * p.glass_offset, cz))
        tag = f"{owner}_{cx:.1f}"
        parts.append(Part(f"frame_{tag}", frame, "metal_frame"))
        parts.append(Part(f"glass_{tag}", glass, "glass"))

    roofs = [
        ("roof_main", p.main_w, p.main_d, 0.0, 0.0, p.slab_t + p.main_h),
        ("roof_clad", p.clad_w, p.clad_d, clad_x, -0.5, p.slab_t + p.clad_h),
    ]
    for name, w, d, cx, cy, top_z in roofs:
        roof = _box(w + 2 * p.roof_overhang, d + 2 * p.roof_overhang, p.roof_t).translate(
            (cx, cy, top_z - p.roof_t / 2)
        )
        parts.append(Part(name, _chamfer_top(roof, p.chamfer_c), "roof"))

    return parts
