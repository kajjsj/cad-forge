"""Bill of materials: count, measure and (optionally) price named parts.

Rates file (optional JSON):
  {"walls": {"per_m3": 250}, "glass": {"per_m2": 120}, "*": {"per_m3": 10}}
Any part without an entry (and without "*") simply gets no cost.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path


def build_bom(parts, palette: dict | None = None) -> list[dict]:
    rows = []
    for name, wp in parts.items():
        n = 0
        volume = 0.0
        area = 0.0
        for val in wp.vals():
            n += 1
            try:
                volume += val.Volume()
            except Exception:
                pass
            try:
                area += val.Area()
            except Exception:
                pass
        bb = wp.val().BoundingBox()
        rows.append({
            "part": name,
            "pieces": n,
            "volume_m3": round(volume, 4),
            "area_m2": round(area, 3),
            "size_m": f"{bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f}",
            "color": (palette or {}).get(name, {}).get("color", "#666666"),
        })
    rows.sort(key=lambda r: -r["volume_m3"])
    return rows


def apply_rates(rows: list[dict], rates: dict) -> float:
    total = 0.0
    default = rates.get("*", {})
    for row in rows:
        r = dict(default)
        r.update(rates.get(row["part"], {}))
        cost = r.get("per_m3", 0) * row["volume_m3"] \
            + r.get("per_m2", 0) * row["area_m2"] \
            + r.get("each", 0) * row["pieces"]
        row["cost"] = round(cost, 2)
        total += cost
    return total


def write_bom(rows: list[dict], out_base: str | Path) -> tuple[Path, Path]:
    out_base = Path(out_base)
    out_base.parent.mkdir(parents=True, exist_ok=True)
    jpath = out_base.with_suffix(".json")
    cpath = out_base.with_suffix(".csv")
    jpath.write_text(json.dumps(rows, indent=2))
    if rows:
        with open(cpath, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return jpath, cpath


def print_bom(rows: list[dict], total: float | None = None) -> None:
    print(f"{'part':<14}{'pieces':>7}{'volume m3':>11}{'area m2':>10}  {'size m':<22}{'cost':>10}")
    for r in rows:
        cost = f"{r['cost']:.2f}" if "cost" in r else "-"
        print(f"{r['part']:<14}{r['pieces']:>7}{r['volume_m3']:>11.3f}"
              f"{r['area_m2']:>10.2f}  {r['size_m']:<22}{cost:>10}")
    if total is not None:
        print(f"{'TOTAL':<50}{total:>34.2f}")
