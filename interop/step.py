"""STEP export: named solids via CadQuery Assembly (exact B-REP, no mesh)."""
from __future__ import annotations

from pathlib import Path

import cadquery as cq


def export_step(parts: dict[str, cq.Workplane], out_path: str | Path) -> Path:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    assy = cq.Assembly(name="cad_forge_model")
    for name, wp in parts.items():
        assy.add(wp, name=name)
    assy.save(str(out), "STEP")
    return out
