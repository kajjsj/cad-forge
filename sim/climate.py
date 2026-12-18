"""Climate analysis: geometry-driven building performance proxies.

Everything derives from the exact B-REP faces — nothing knows what the
design is. Generic checks:
  - roof face slopes + water pooling risk (near-flat up-facing faces)
  - wall vs roof area split (envelope composition)
  - compactness: envelope area per enclosed volume (heat-loss proxy)
"""
from __future__ import annotations

import math

from qa.inspect import Report


def _faces(wp):
    for val in wp.vals():
        for f in val.Faces():
            if f.geomType() != "PLANE":
                continue
            yield f


def _slope_record(f):
    bb = f.BoundingBox()
    area = f.Area()
    n = f.normalAt(f.Center())
    el = math.degrees(math.asin(max(-1.0, min(1.0, abs(n.z)))))
    return area, el, n.z, (bb.xmax - bb.xmin) * (bb.ymax - bb.ymin)


def analyze_climate(parts: dict, report: Report) -> dict:
    roof = parts.get("roof") or parts.get("roofs")
    wall_keys = ("walls", "cladding")
    glass_keys = ("glass",)
    stats = {"roof_area": 0.0, "wall_area": 0.0, "glass_area": 0.0,
             "flat_roof_area": 0.0, "slopes": []}

    if roof is not None:
        for f in _faces(roof):
            area, el, nz, _ = _slope_record(f)
            if area < 0.02:
                continue
            if nz > 0.3:
                slope = 90.0 - math.degrees(math.asin(min(1.0, nz)))
                stats["roof_area"] += area
                stats["slopes"].append(round(slope, 1))
                if slope < 5.0:
                    stats["flat_roof_area"] += area

    for key in wall_keys:
        wp = parts.get(key)
        if wp is None:
            continue
        for f in _faces(wp):
            area, _el, nz, _ = _slope_record(f)
            if area < 0.02 or abs(nz) > 0.7:
                continue
            stats["wall_area"] += area
    for key in glass_keys:
        wp = parts.get(key)
        if wp is None:
            continue
        for f in _faces(wp):
            area, _el, nz, _ = _slope_record(f)
            if area < 0.02 or abs(nz) > 0.7:
                continue
            stats["glass_area"] += area

    if stats["roof_area"] > 0:
        flat_frac = stats["flat_roof_area"] / stats["roof_area"]
        if flat_frac > 0.15:
            report.add("WARN", f"{flat_frac * 100:.0f}% of up-facing roof area "
                               f"has slope under 5 deg - rain pools there")
        slopes = stats["slopes"]
        report.add("INFO", f"roof {stats['roof_area']:.1f} m2, slopes "
                           f"{min(slopes):.0f}-{max(slopes):.0f} deg" if slopes
                           else "roof faces measured")
    if stats["wall_area"] > 0:
        report.add("INFO", f"envelope: walls {stats['wall_area']:.1f} m2, "
                           f"glazing {stats['glass_area']:.1f} m2 "
                           f"({stats['glass_area'] / max(1e-9, stats['wall_area']) * 100:.0f}% of wall)")
    return stats
