from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cadquery as cq

import config


PRESETS: dict[str, dict] = {
    "default": {
        "width": 10.0,
        "depth": 8.0,
        "wall_height": 3.5,
        "door_width": 1.2,
        "door_height": 2.4,
        "windows_front": 2,
        "window_width": 1.4,
        "window_height": 1.2,
        "window_sill": 1.0,
        "roof_overhang": 0.5,
        "roof_height": 2.2,
        "chimney": True,
    },
    "cabin": {
        "width": 7.0,
        "depth": 6.0,
        "wall_height": 2.8,
        "door_width": 1.0,
        "door_height": 2.1,
        "windows_front": 1,
        "window_width": 1.0,
        "window_height": 1.0,
        "window_sill": 0.9,
        "roof_overhang": 0.7,
        "roof_height": 1.8,
        "chimney": False,
    },
}


@dataclass
class BuilderResult:
    glb_path: str
    preset: str
    params: dict
    parts: list


class CadQueryBuilder:
    """Exact CSG/B-REP modeling via OpenCascade (through CadQuery).

    Recipe: solid walls (box minus door and window cutouts) plus a gable
    roof, optional chimney, door slab and window glass, exported to binary
    glTF (.glb) as named parts so the scene can dress each one separately.
    """

    def build(self, preset: str = "default", params: dict | None = None,
              out_path: str | None = None) -> BuilderResult:
        p = dict(PRESETS.get(preset, PRESETS["default"]))
        if params:
            p.update(params)
        parts = self._parts(p)
        out = self._export(parts, out_path)
        return BuilderResult(glb_path=str(out), preset=preset, params=p, parts=list(parts))

    def _parts(self, p: dict) -> dict[str, cq.Workplane]:
        w, d, h = p["width"], p["depth"], p["wall_height"]
        walls = cq.Workplane("XY").box(w, d, h, centered=(True, True, False))

        door_w, door_h = p["door_width"], p["door_height"]
        walls = walls.cut(
            cq.Workplane("XY")
            .box(door_w, d + 0.4, door_h, centered=(True, True, False))
        )

        panes = []
        n = int(p["windows_front"])
        win_w, win_h, sill = p["window_width"], p["window_height"], p["window_sill"]
        clear = door_w / 2 + win_w / 2 + 0.3
        for i in range(n):
            x = (i - (n - 1) / 2) * (w / (n + 1))
            if abs(x) < clear:
                x = -w / 4 if x >= 0 else w / 4
            for y in (-d / 2, d / 2):
                walls = walls.cut(
                    cq.Workplane("XY")
                    .box(win_w, 0.6, win_h, centered=(True, True, False))
                    .translate((x, y, sill))
                )
                pane = (
                    cq.Workplane("XY")
                    .box(win_w - 0.1, 0.1, win_h - 0.1, centered=(True, True, False))
                    .translate((x, y + (0.1 if y < 0 else -0.1), sill + 0.05))
                )
                panes.append(pane)

        parts: dict[str, cq.Workplane] = {"walls": walls, "roof": self._roof(p)}
        if panes:
            glass = panes[0]
            for pane in panes[1:]:
                glass = glass.union(pane)
            parts["glass"] = glass
        parts["door"] = (
            cq.Workplane("XY")
            .box(door_w - 0.08, 0.16, door_h - 0.04, centered=(True, True, False))
            .translate((0, -d / 2 + 0.15, 0.02))
        )
        if p.get("chimney"):
            parts["chimney"] = self._chimney(p)
        return parts

    def _roof(self, p: dict) -> cq.Workplane:
        w, d, h = p["width"], p["depth"], p["wall_height"]
        overhang, roof_h = p["roof_overhang"], p["roof_height"]
        eave_z = h - overhang * 0.2
        half = w / 2 + overhang
        profile = (
            cq.Workplane("XZ")
            .moveTo(-half, eave_z)
            .lineTo(half, eave_z)
            .lineTo(0.0, h + roof_h)
            .close()
        )
        roof = profile.extrude(-(d + overhang))
        bb = roof.val().BoundingBox()
        return roof.translate((0, -(bb.ymax + bb.ymin) / 2, 0))

    def _chimney(self, p: dict) -> cq.Workplane:
        w, d, h = p["width"], p["depth"], p["wall_height"]
        top = h + p["roof_height"] + 1.0
        return (
            cq.Workplane("XY")
            .box(0.6, 0.6, top, centered=(True, True, False))
            .translate((w / 4, d / 4, 0))
        )

    def _export(self, parts: dict[str, cq.Workplane], out_path: str | None) -> Path:
        out = Path(out_path) if out_path else config.MODELS_DIR / "house.glb"
        out.parent.mkdir(parents=True, exist_ok=True)
        assy = cq.Assembly(name="cad_forge_model")
        for name, part in parts.items():
            assy.add(part, name=name)
        try:
            assy.export(str(out))
        except AttributeError:
            import warnings

            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                assy.save(str(out))
        return out


def build_model(preset: str = "default", params: dict | None = None,
                out_path: str | None = None) -> BuilderResult:
    return CadQueryBuilder().build(preset, params, out_path)
