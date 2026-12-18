"""The Inspector: model-agnostic QA for detailing and stability.

Usage:
    python app.py inspect --preset <name>
    python app.py inspect --preset <name> --render   # also render twice and diff

All checks use physical/geometric facts, not per-model tuning:
  - palette coverage (part without material, entry without part, unknown texture)
  - part placement (below ground, statistical outlier position)
  - z-fight risk (coplanar / near-coplanar overlapping faces between parts)
  - contact map (intersection volume between part pairs - reported as data;
    whether an overlap is an intended embed is a design decision, not a
    generic fact, so it is never auto-flagged)
  - camera framing (projected viewport vs bounding sphere)
  - render determinism (two renders of the same scene must match)
"""

from __future__ import annotations

import math

import config
from designs import build_model, get
from qa import code as building_code

VALID_TEXTURES = {"wood", "stucco", "shingles", "concrete", "brick"}
COPLANAR_TOL = 5e-4
NEAR_COPLANAR_TOL = 5e-3
MIN_OVERLAP_AREA = 2e-3
CONTACT_MIN_VOLUME = 1e-3
MAX_CONTACT_LINES = 10


class Report:
    def __init__(self):
        self.lines: list[tuple[str, str]] = []

    def add(self, level: str, msg: str) -> None:
        self.lines.append((level, msg))

    @property
    def fails(self) -> int:
        return sum(1 for lvl, _ in self.lines if lvl == "FAIL")

    @property
    def warns(self) -> int:
        return sum(1 for lvl, _ in self.lines if lvl == "WARN")

    def to_dict(self, preset: str) -> dict:
        return {
            "preset": preset,
            "fails": self.fails,
            "warnings": self.warns,
            "findings": [{"level": lvl, "message": msg} for lvl, msg in self.lines],
        }

    def print(self) -> None:
        for lvl, msg in self.lines:
            print(f"[{lvl:>4}] {msg}")
        print(f"\n{self.fails} fail(s), {self.warns} warning(s)")


def _faces(solid):
    for val in solid.vals():
        for f in val.Faces():
            if f.geomType() != "PLANE":
                continue
            yield f


def _face_record(f):
    bb = f.BoundingBox()
    n = f.normalAt(f.Center())
    cx, cy, cz = (bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2, (bb.zmin + bb.zmax) / 2
    ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
    aligned = max(ax, ay, az) >= 0.95
    if ax >= ay and ax >= az:
        axis, box = 0, ((bb.ymin, bb.ymax), (bb.zmin, bb.zmax))
    elif ay >= az:
        axis, box = 1, ((bb.xmin, bb.xmax), (bb.zmin, bb.zmax))
    else:
        axis, box = 2, ((bb.xmin, bb.xmax), (bb.ymin, bb.ymax))
    if aligned:
        off = (cx, cy, cz)[axis]
    else:
        off = n.x * cx + n.y * cy + n.z * cz
    return axis, off, box, (n.x, n.y, n.z), (cx, cy, cz), aligned


def _inside_solid(wp, pt) -> bool:
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.gp import gp_Pnt
    from OCP.TopAbs import TopAbs_IN

    for val in wp.vals():
        cls = BRepClass3d_SolidClassifier(val.wrapped)
        cls.Perform(gp_Pnt(*pt), 1e-6)
        if cls.State() == TopAbs_IN:
            return True
    return False


def _overlap(a, b) -> float:
    (a0, a1), (b0, b1) = a
    (c0, c1), (d0, d1) = b
    w = min(a1, c1) - max(a0, c0)
    h = min(b1, d1) - max(b0, d0)
    return w * h if (w > 0 and h > 0) else 0.0


def check_zfights(parts: dict, report: Report) -> None:
    records = {}
    for name, wp in parts.items():
        recs = []
        for f in _faces(wp):
            try:
                recs.append(_face_record(f))
            except Exception:
                continue
        records[name] = recs
    names = list(records)
    for i, na in enumerate(names):
        for nb in names[i + 1:]:
            hits = []
            for axis, off, box, n1, pt1, al1 in records[na]:
                for axis2, off2, box2, n2, _pt2, al2 in records[nb]:
                    if axis != axis2 or al1 != al2:
                        continue
                    dot = n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2]
                    if dot <= (0.99 if not al1 else 0.5):
                        continue
                    if n1[2] < -0.99 and n2[2] < -0.99:
                        continue
                    gap = abs(off - off2)
                    if gap > NEAR_COPLANAR_TOL:
                        continue
                    ov = _overlap(box, box2)
                    if ov < MIN_OVERLAP_AREA:
                        continue
                    if _inside_solid(parts[nb], pt1):
                        continue
                    hits.append((gap, ov, axis, off, off2))
            if hits:
                gap, ov, axis, off, off2 = min(hits)
                axes = "xyz"
                if gap <= COPLANAR_TOL:
                    report.add("FAIL",
                               f"z-fight: '{na}' and '{nb}' share a plane "
                               f"({axes[axis]}={off:.3f} vs {off2:.3f}, overlap {ov * 1e4:.0f} cm2)")
                else:
                    report.add("WARN",
                               f"near-coplanar: '{na}' and '{nb}' {gap * 1000:.1f} mm apart "
                               f"({axes[axis]} axis, overlap {ov * 1e4:.0f} cm2) - shimmer risk")


def check_contacts(parts: dict, report: Report) -> None:
    pairs = []
    names = list(parts)
    for i, na in enumerate(names):
        for nb in names[i + 1:]:
            try:
                inter = parts[na].intersect(parts[nb])
                vol = sum(s.Volume() for s in inter.vals())
            except Exception:
                continue
            if vol > CONTACT_MIN_VOLUME:
                pairs.append((vol, na, nb))
    pairs.sort(reverse=True)
    for vol, na, nb in pairs[:MAX_CONTACT_LINES]:
        report.add("INFO", f"contact: '{na}' x '{nb}' = {vol * 1000:.0f} cm3")
    if len(pairs) > MAX_CONTACT_LINES:
        report.add("INFO", f"... and {len(pairs) - MAX_CONTACT_LINES} more contact pair(s)")


def check_code(parts: dict, design, report: Report) -> None:
    design_class = getattr(design, "DESIGN_CLASS", None)
    if not design_class:
        report.add("FAIL", "design does not declare DESIGN_CLASS")
        return
    if design_class not in building_code.KNOWN_CLASSES:
        report.add("FAIL", f"unknown DESIGN_CLASS '{design_class}' "
                           f"(known: {', '.join(building_code.KNOWN_CLASSES)})")
        return
    declared = getattr(design, "FEATURES", None)
    if not declared:
        report.add("FAIL", "design does not declare FEATURES")
        return
    declared = tuple(declared)
    palette = dict(getattr(design, "PALETTE", {}))
    required = building_code.required_features(design_class)
    for feature in required:
        if feature not in declared:
            report.add("FAIL", f"code violation: class '{design_class}' requires "
                               f"feature '{feature}' - not declared")
    for feature in declared:
        if feature not in building_code.FEATURE_PARTS:
            report.add("FAIL", f"declared feature '{feature}' is not in the code")
            continue
        ok, msg = building_code.feature_satisfied(feature, parts, palette)
        if ok:
            report.add("INFO", f"code: '{feature}' satisfied by {msg}")
        else:
            report.add("FAIL", f"code violation: {msg}")


def check_palette(parts: dict, design, report: Report) -> None:
    palette = dict(getattr(design, "PALETTE", {}))
    for part in parts:
        if part not in palette:
            report.add("FAIL", f"part '{part}' has no palette entry (renders default gray)")
    for entry in palette:
        if entry not in parts:
            report.add("WARN", f"palette entry '{entry}' matches no part")
    for part, m in palette.items():
        tex = m.get("texture")
        if tex and tex not in VALID_TEXTURES:
            report.add("FAIL", f"part '{part}': unknown texture '{tex}' "
                               f"(valid: {', '.join(sorted(VALID_TEXTURES))})")


def check_placement(parts: dict, report: Report) -> dict:
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for name, wp in parts.items():
        bb = wp.val().BoundingBox()
        if bb.zmin < -1e-3:
            report.add("WARN", f"part '{name}' dips {abs(bb.zmin) * 1000:.0f} mm below ground")
        lo[0] = min(lo[0], bb.xmin)
        lo[1] = min(lo[1], bb.ymin)
        lo[2] = min(lo[2], bb.zmin)
        hi[0] = max(hi[0], bb.xmax)
        hi[1] = max(hi[1], bb.ymax)
        hi[2] = max(hi[2], bb.zmax)
    center = [(lo[k] + hi[k]) / 2 for k in range(3)]
    radius = 0.0
    for name, wp in parts.items():
        bb = wp.val().BoundingBox()
        for cx in (bb.xmin, bb.xmax):
            for cy in (bb.ymin, bb.ymax):
                for cz in (bb.zmin, bb.zmax):
                    radius = max(radius, math.dist((cx, cy, cz), center))
    return {"center": center, "radius": radius, "size": [hi[k] - lo[k] for k in range(3)],
            "lo": lo, "hi": hi}


def _model_vertices(parts: dict) -> list[tuple[float, float, float]]:
    pts = []
    seen = set()
    for wp in parts.values():
        for val in wp.vals():
            for v in val.Vertices():
                p = v.toTuple()
                key = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
                if key not in seen:
                    seen.add(key)
                    pts.append(p)
    return pts


def check_solidity(parts: dict, report: Report) -> None:
    boxes = {}
    for name, wp in parts.items():
        vol = 0.0
        for val in wp.vals():
            try:
                vol += val.Volume()
            except Exception:
                continue
        if vol < 1e-6:
            report.add("FAIL", f"part '{name}' has no volume (degenerate geometry)")
        boxes[name] = wp.val().BoundingBox()
    dims = []
    for bb in boxes.values():
        dims += [bb.xmax - bb.xmin, bb.ymax - bb.ymin, bb.zmax - bb.zmin]
    model_max = max(dims) if dims else 0.0
    if model_max <= 0:
        return
    for name, bb in boxes.items():
        largest = max(bb.xmax - bb.xmin, bb.ymax - bb.ymin, bb.zmax - bb.zmin)
        if largest > 3.0 * model_max:
            report.add("WARN", f"part '{name}' is {largest:.1f} m vs model max "
                               f"{model_max:.1f} m - runaway geometry?")


def check_camera(bounds: dict, vertices: list, design, report: Report) -> None:
    cam = dict(getattr(design, "CAMERA", {}))
    az = math.radians(cam.get("azimuth_deg", 35.0))
    el = math.radians(min(89.0, max(1.0, cam.get("elevation_deg", 22.0))))
    dist = bounds["radius"] * 2.4 * cam.get("distance_factor", 1.0)
    fwd = (-math.cos(el) * math.sin(az), -math.sin(el), -math.cos(el) * math.cos(az))
    up0 = (0.0, 1.0, 0.0)
    dot = sum(a * b for a, b in zip(up0, fwd))
    up = tuple(a - dot * b for a, b in zip(up0, fwd))
    ulen = math.sqrt(sum(a * a for a in up))
    up = tuple(a / ulen for a in up)
    right = (fwd[1] * up[2] - fwd[2] * up[1],
             fwd[2] * up[0] - fwd[0] * up[2],
             fwd[0] * up[1] - fwd[1] * up[0])
    tan_half = math.tan(math.radians(22.5))
    aspect = config.RENDER_WIDTH / config.RENDER_HEIGHT
    worst = 0.0
    for (px, py, pz) in vertices:
        gx, gy, gz = px, pz, -py
        v = (gx - bounds["center"][0], gy - bounds["center"][2],
             gz + bounds["center"][1])
        depth = dist + sum(a * b for a, b in zip(v, fwd))
        if depth <= 0:
            report.add("WARN", "a model vertex is behind the camera")
            return
        y_img = abs(sum(a * b for a, b in zip(v, up)))
        x_img = abs(sum(a * b for a, b in zip(v, right)))
        worst = max(worst,
                    y_img / (depth * tan_half),
                    x_img / (depth * tan_half * aspect))
    report.add("INFO", f"camera distance {dist:.1f} m; worst vertex fills "
                       f"{worst * 100:.0f}% of the frame")
    if worst > 1.0:
        report.add("WARN", "model geometry projects outside the viewport - "
                           "increase distance_factor")


def check_render_stability(preset: str, params: dict | None, report: Report) -> None:
    import argparse
    import time

    import numpy as np
    from PIL import Image

    from app import cmd_render

    render_root = config.OUTPUT_DIR / "renders"
    frames = []
    for _ in range(2):
        before = {p for p in render_root.glob("*")}
        ns = argparse.Namespace(preset=preset, params=params, output="png",
                                width=640, height=360, frames=1, renderer=None)
        cmd_render(ns)
        time.sleep(1.1)
        new = max((p for p in render_root.glob("*") if p not in before),
                  key=lambda p: p.name)
        frames.append(np.asarray(Image.open(new / "render.png").convert("RGB"), dtype=int))
    diff = np.abs(frames[0] - frames[1]).mean()
    lum = frames[0].mean()
    if diff < 0.5:
        report.add("PASS", f"render determinism: two frames differ by {diff:.3f} gray levels")
    else:
        report.add("FAIL", f"render not deterministic: two frames differ by {diff:.1f} gray levels")
    if lum < 10:
        report.add("WARN", f"render looks almost black (mean luminance {lum:.0f}/255)")

    img = frames[0]
    gray = img.mean(axis=2)
    black_frac = float((gray < 10).mean())
    blown_frac = float((gray > 250).mean())
    band = gray[gray.shape[0] // 3: 2 * gray.shape[0] // 3]
    detail = float(band.std())
    report.add("INFO", f"render stats: black {black_frac * 100:.0f}%, blown {blown_frac * 100:.0f}%, "
                       f"mid-band detail (std) {detail:.1f}")
    if black_frac > 0.35:
        report.add("WARN", f"{black_frac * 100:.0f}% of pixels are near-black - "
                           f"check lighting or camera angle")
    if blown_frac > 0.1:
        report.add("WARN", f"{blown_frac * 100:.0f}% of pixels are blown out - "
                           f"check exposure")
    if detail < 6:
        report.add("WARN", f"mid-band detail is very low (std {detail:.1f}) - "
                           f"materials may be missing or flat")


def inspect(preset: str, params: dict | None = None, with_render: bool = False) -> int:
    report = Report()
    design = get(preset)
    built = build_model(preset, params)
    raw_parts, _ = design.build(dict(built.params))
    parts = raw_parts

    report.add("INFO", f"design '{preset}': {len(parts)} parts - {', '.join(parts)}")
    check_code(parts, design, report)
    check_palette(parts, design, report)
    bounds = check_placement(parts, report)
    check_solidity(parts, report)
    report.add("INFO", f"model size {bounds['size'][0]:.1f} x {bounds['size'][1]:.1f} "
                       f"x {bounds['size'][2]:.1f} m")
    check_camera(bounds, _model_vertices(parts), design, report)
    check_zfights(parts, report)
    check_contacts(parts, report)
    if with_render:
        check_render_stability(preset, params, report)

    report.print()
    out = config.OUTPUT_DIR / "inspect.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    import json

    out.write_text(json.dumps(report.to_dict(preset), indent=2))
    print(f"report saved: {out}")
    return 1 if report.fails else 0
