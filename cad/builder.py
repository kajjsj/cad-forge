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


class CadQueryBuilder:
    """Exact CSG/B-REP modeling via OpenCascade (through CadQuery).

    Recipe: solid walls (box minus door and window cutouts) plus a gable
    roof and optional chimney, exported to binary glTF (.glb) for display.
    """

    def build(self, preset: str = "default", params: dict | None = None,
              out_path: str | None = None) -> BuilderResult:
        p = dict(PRESETS.get(preset, PRESETS["default"]))
        if params:
            p.update(params)
        model = self._model(p)
        out = self._export(model, out_path)
        return BuilderResult(glb_path=str(out), preset=preset, params=p)

    def _model(self, p: dict) -> cq.Workplane:
        w, d, h = p["width"], p["depth"], p["wall_height"]
        model = cq.Workplane("XY").box(w, d, h, centered=(True, True, False))

        model = model.cut(self._door(p))
        for win in self._windows(p):
            model = model.cut(win)

        model = model.union(self._roof(p))

        if p.get("chimney"):
            model = model.union(self._chimney(p))

        return model

    def _door(self, p: dict) -> cq.Workplane:
        d = p["depth"]
        return (
            cq.Workplane("XY")
            .box(p["door_width"], d + 0.4, p["door_height"], centered=(True, True, False))
            .translate((0, 0, 0))
        )

    def _windows(self, p: dict) -> list[cq.Workplane]:
        w, d = p["width"], p["depth"]
        n = int(p["windows_front"])
        win_w, win_h, sill = p["window_width"], p["window_height"], p["window_sill"]
        clear = p["door_width"] / 2 + win_w / 2 + 0.3
        out = []
        for i in range(n):
            x = (i - (n - 1) / 2) * (w / (n + 1))
            if abs(x) < clear:
                x = -w / 4 if x >= 0 else w / 4
            out.append(
                cq.Workplane("XY")
                .box(win_w, 0.6, win_h, centered=(True, True, False))
                .translate((x, -d / 2 - 0.1, sill))
            )
            out.append(
                cq.Workplane("XY")
                .box(win_w, 0.6, win_h, centered=(True, True, False))
                .translate((x, d / 2 - 0.1, sill))
            )
        return out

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
        dy = -(bb.ymax + bb.ymin) / 2
        return roof.translate((0, dy, 0))

    def _chimney(self, p: dict) -> cq.Workplane:
        w, d, h = p["width"], p["depth"], p["wall_height"]
        top = h + p["roof_height"] + 1.0
        return (
            cq.Workplane("XY")
            .box(0.6, 0.6, top, centered=(True, True, False))
            .translate((w / 4, d / 4, 0))
        )

    def _export(self, model: cq.Workplane, out_path: str | None) -> Path:
        out = Path(out_path) if out_path else config.MODELS_DIR / "house.glb"
        out.parent.mkdir(parents=True, exist_ok=True)
        assy = cq.Assembly(name="cad_forge_model")
        assy.add(model, name="model")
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
