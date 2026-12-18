"""Parts manifest: one JSON next to every built .glb, describing each named
part (bounding box, volume, center). Generic by construction — it only reads
whatever named parts a design's build() returned, so the drill-down panel and
the bill of materials can work for any design, present or future.
"""
from __future__ import annotations

import json
from pathlib import Path


def build_manifest(parts: dict, preset: str = "", params: dict | None = None) -> dict:
    """Summarize named parts as plain data (no CAD types cross the border)."""
    entries = []
    for name, part in parts.items():
        shape = part.val() if hasattr(part, "val") else part
        try:
            bb = shape.BoundingBox()
            size = [round(bb.xlen, 4), round(bb.ylen, 4), round(bb.zlen, 4)]
            center = [round((bb.xmin + bb.xmax) / 2, 4),
                      round((bb.ymin + bb.ymax) / 2, 4),
                      round((bb.zmin + bb.zmax) / 2, 4)]
            volume = round(shape.Volume(), 4)
        except Exception:
            size, center, volume = [0, 0, 0], [0, 0, 0], 0.0
        entries.append({"name": name, "size": size, "center": center,
                        "volume": volume})
    return {"preset": preset, "params": dict(params or {}), "parts": entries}


def write_manifest(manifest: dict, glb_path: str | Path) -> Path:
    out = Path(glb_path).with_suffix(".parts.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2))
    return out
