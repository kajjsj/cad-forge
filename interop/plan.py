"""Floor plan: slice the model at a height, emit a 2D SVG plan.

Every part whose solid crosses the cut height is sectioned with a
horizontal plane; the resulting edges are projected to the XY plane and
drawn, colored by the design palette. Generic for any design.
"""
from __future__ import annotations

from pathlib import Path

import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.gp import gp_Dir, gp_Pln, gp_Pnt


def _section_polylines(wp, height: float, tol: float = 0.02):
    out = []
    for val in wp.vals():
        sec = BRepAlgoAPI_Section(val.wrapped,
                                  gp_Pln(gp_Pnt(0, 0, height), gp_Dir(0, 0, 1)))
        sec.Build()
        if not sec.IsDone():
            continue
        for e in cq.Shape.cast(sec.Shape()).Edges():
            try:
                curve = BRepAdaptor_Curve(e.wrapped)
            except Exception:
                continue
            disc = GCPnts_QuasiUniformDeflection(curve, tol)
            if not disc.IsDone() or disc.NbPoints() < 2:
                continue
            pts = [(curve.Value(disc.Parameter(i + 1)).X(),
                    curve.Value(disc.Parameter(i + 1)).Y())
                   for i in range(disc.NbPoints())]
            out.append(pts)
    return out


def _svg_path(pts) -> str:
    d = f"M {pts[0][0]:.3f} {pts[0][1]:.3f} "
    d += " ".join(f"L {x:.3f} {y:.3f}" for x, y in pts[1:])
    return d + " Z" if abs(pts[0][0] - pts[-1][0]) < 1e-6 \
        and abs(pts[0][1] - pts[-1][1]) < 1e-6 else d


def write_plan(parts, palette: dict, height: float, out_path: str | Path,
               stroke_width: float = 0.05) -> Path:
    xs, ys, groups = [], [], []
    for name, wp in parts.items():
        lines = _section_polylines(wp, height)
        if not lines:
            continue
        color = palette.get(name, {}).get("color", "#666666")
        if name in ("glass", "glazing"):
            color = "#7fb2d8"
        thin = name in ("glass", "glazing", "trim", "hardware")
        for pts in lines:
            groups.append((color, 0.02 if thin else stroke_width, pts))
            xs += [p[0] for p in pts]
            ys += [p[1] for p in pts]
    if not xs:
        raise ValueError(f"nothing crosses the plane at z={height}")

    pad = 1.0
    x0, x1 = min(xs) - pad, max(xs) + pad
    y0, y1 = min(ys) - pad, max(ys) + pad
    wpx = 1100
    scale = wpx / (x1 - x0)
    hpx = int((y1 - y0) * scale)

    body = []
    for color, sw, pts in groups:
        d = _svg_path([(x, (y1 - y) ) for x, y in pts])
        body.append(f'<path d="{d}" fill="none" stroke="{color}" '
                    f'stroke-width="{sw}" stroke-linejoin="round"/>')

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{wpx}" height="{hpx}" '
           f'viewBox="0 0 {wpx} {hpx}">'
           f'<rect width="100%" height="100%" fill="#ffffff"/>'
           f'<g transform="scale({scale:.6f})">{"".join(body)}</g></svg>')
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg)
    return out
