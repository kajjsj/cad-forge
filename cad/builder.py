from __future__ import annotations

from dataclasses import dataclass, field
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
        "windows_sides": 1,
        "window_width": 1.4,
        "window_height": 1.2,
        "window_sill": 1.0,
        "roof_overhang": 0.5,
        "roof_height": 2.2,
        "chimney": True,
        "partitions": 1,
    },
    "cabin": {
        "width": 7.0,
        "depth": 6.0,
        "wall_height": 2.8,
        "door_width": 1.0,
        "door_height": 2.1,
        "windows_front": 1,
        "windows_sides": 0,
        "window_width": 1.0,
        "window_height": 1.0,
        "window_sill": 0.9,
        "roof_overhang": 0.7,
        "roof_height": 1.8,
        "chimney": False,
        "partitions": 0,
    },
    "modern": {
        "width": 12.0,
        "depth": 9.0,
        "ground_h": 3.2,
        "upper_width": 8.0,
        "upper_depth": 8.0,
        "upper_h": 2.8,
        "patio_depth": 4.0,
        "upper_cantilever_x": 1.0,
        "upper_cantilever_y": 2.4,
        "roof_t": 0.25,
        "partitions": 1,
        "stairs": True,
    },
}


@dataclass
class BuilderResult:
    glb_path: str
    preset: str
    params: dict
    parts: list
    interior_lights: list = field(default_factory=list)


class CadQueryBuilder:
    """Exact CSG/B-REP modeling via OpenCascade (through CadQuery).

    Recipe: solid walls with door/window cutouts on all sides, optional
    interior partitions with doorways, a floor slab, gable roof, door slab,
    window glass and chimney — exported to binary glTF (.glb) as named parts.
    """

    def build(self, preset: str = "default", params: dict | None = None,
              out_path: str | None = None) -> BuilderResult:
        p = dict(PRESETS.get(preset, PRESETS["default"]))
        if params:
            p.update(params)
        parts, lights = self._parts(p)
        out = self._export(parts, out_path)
        return BuilderResult(glb_path=str(out), preset=preset, params=p,
                             parts=list(parts), interior_lights=lights)

    def _parts(self, p: dict) -> tuple[dict[str, cq.Workplane], list]:
        w, d, h = p["width"], p["depth"], p["wall_height"]
        walls = cq.Workplane("XY").box(w, d, h, centered=(True, True, False))

        door_w, door_h = p["door_width"], p["door_height"]
        walls = walls.cut(
            cq.Workplane("XY")
            .box(door_w, d + 0.4, door_h, centered=(True, True, False))
        )

        panes = []
        win_w, win_h, sill = p["window_width"], p["window_height"], p["window_sill"]
        clear = door_w / 2 + win_w / 2 + 0.3

        nf = int(p["windows_front"])
        for i in range(nf):
            x = (i - (nf - 1) / 2) * (w / (nf + 1))
            if abs(x) < clear:
                x = -w / 4 if x >= 0 else w / 4
            for y in (-d / 2, d / 2):
                walls = walls.cut(
                    cq.Workplane("XY")
                    .box(win_w, 0.6, win_h, centered=(True, True, False))
                    .translate((x, y, sill))
                )
                panes.append(
                    cq.Workplane("XY")
                    .box(win_w - 0.1, 0.1, win_h - 0.1, centered=(True, True, False))
                    .translate((x, y + (0.1 if y < 0 else -0.1), sill + 0.05))
                )

        ns = int(p.get("windows_sides", 0))
        for i in range(ns):
            y = (i - (ns - 1) / 2) * (d / (ns + 1))
            for x in (-w / 2, w / 2):
                walls = walls.cut(
                    cq.Workplane("XY")
                    .box(0.6, win_w, win_h, centered=(True, True, False))
                    .translate((x, y, sill))
                )
                panes.append(
                    cq.Workplane("XY")
                    .box(0.1, win_w - 0.1, win_h - 0.1, centered=(True, True, False))
                    .translate((x + (0.1 if x < 0 else -0.1), y, sill + 0.05))
                )

        dividers = int(p.get("partitions", 0))
        xs = [w * (i + 1) / (dividers + 1) - w / 2 for i in range(dividers)]
        interior = None
        for x in xs:
            pw = (
                cq.Workplane("XY")
                .box(0.25, d, h, centered=(True, True, False))
                .translate((x, 0, 0))
            )
            pw = pw.cut(
                cq.Workplane("XY")
                .box(0.5, door_w * 0.9, door_h, centered=(True, True, False))
                .translate((x, 0, 0))
            )
            interior = pw if interior is None else interior.union(pw)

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
        parts["floor"] = (
            cq.Workplane("XY")
            .box(w - 0.1, d - 0.1, 0.06, centered=(True, True, False))
        )
        if interior is not None:
            parts["interior"] = interior
        if p.get("chimney"):
            parts["chimney"] = self._chimney(p)

        bounds = [-w / 2] + xs + [w / 2]
        lights = [[(bounds[i] + bounds[i + 1]) / 2, 0.0, h * 0.7]
                  for i in range(len(bounds) - 1)]
        return parts, lights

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


class ModernBuilder:
    """Two-story modern house: stacked cantilevered volumes, shed roof
    slabs with deep overhangs, columned patio, glass walls, stairs and
    an interior partition — all exact CSG, exported as named parts.
    """

    def build(self, preset: str = "modern", params: dict | None = None,
              out_path: str | None = None) -> BuilderResult:
        p = dict(PRESETS.get(preset, PRESETS["modern"]))
        if params:
            p.update(params)
        parts, lights = self._parts(p)
        out = self._export(parts, out_path)
        return BuilderResult(glb_path=str(out), preset=preset, params=p,
                             parts=list(parts), interior_lights=lights)

    def _parts(self, p: dict) -> tuple[dict[str, cq.Workplane], list]:
        W, D, H = p["width"], p["depth"], p["ground_h"]
        uw, ud, uh = p["upper_width"], p["upper_depth"], p["upper_h"]
        pd, rt = p["patio_depth"], p["roof_t"]
        t = 0.3

        x_r = W / 2 + p["upper_cantilever_x"]
        y_f = -(D / 2 + p["upper_cantilever_y"])
        ux, uy = x_r - uw / 2, y_f + ud / 2

        def box(dx, dy, dz, cx=0.0, cy=0.0, cz=0.0):
            return (cq.Workplane("XY")
                    .box(dx, dy, dz, centered=(True, True, False))
                    .translate((cx, cy, cz)))

        parts: dict[str, cq.Workplane] = {}

        ground = box(W, t, H, 0, -(D / 2 - t / 2))
        ground = ground.union(box(W, t, H, 0, D / 2 - t / 2))
        ground = ground.union(box(t, D - 2 * t, H, -(W / 2 - t / 2), 0))
        ground = ground.union(box(t, D - 2 * t, H, W / 2 - t / 2, 0))

        front_cuts = [(-1.6, 3.6, 2.8), (3.2, 4.0, 2.8)]
        for cx, cw, ch in front_cuts:
            ground = ground.cut(box(cw, 0.6, ch, cx, -(D / 2 - t / 2), 0.1))
        ground = ground.cut(box(1.2, 0.6, 2.5, -4.6, -(D / 2 - t / 2), 0.0))
        ground = ground.cut(box(3.5, 0.6, 2.4, 0.0, D / 2 - t / 2, 0.15))
        ground = ground.cut(box(0.6, 3.0, 2.4, -(W / 2 - t / 2), -0.5, 0.15))
        ground = ground.cut(box(0.6, 2.5, 2.4, W / 2 - t / 2, 0.0, 0.15))
        parts["walls"] = ground

        glass = box(3.5, 0.08, 2.7, -1.6, -(D / 2 - t / 2), 0.1)
        glass = glass.union(box(3.9, 0.08, 2.7, 3.2, -(D / 2 - t / 2), 0.1))
        glass = glass.union(box(3.4, 0.08, 2.3, 0.0, D / 2 - t / 2, 0.15))
        glass = glass.union(box(0.08, 2.9, 2.3, -(W / 2 - t / 2), -0.5, 0.15))
        glass = glass.union(box(0.08, 2.4, 2.3, W / 2 - t / 2, 0.0, 0.15))

        parts["door"] = box(1.1, 0.16, 2.4, -4.6, -(D / 2 - t / 2), 0.1)

        upf = box(uw, ud, 0.15, ux, uy, H + rt)
        upf = upf.cut(box(1.5, 3.3, 0.3, 5.0, 0.35, H + rt))
        upl = box(t, ud - 2 * t, uh, ux - uw / 2 + t / 2, uy, H + rt + 0.15)
        upl = upl.cut(box(0.6, 2.6, 1.5, ux - uw / 2 + t / 2, uy - 1.5, H + rt + 0.15 + 0.6))
        upr = box(t, ud - 2 * t, uh, ux + uw / 2 - t / 2, uy, H + rt + 0.15)
        upr = upr.cut(box(0.6, 1.6, 1.4, ux + uw / 2 - t / 2, uy + 0.6, H + rt + 0.15 + 0.6))
        upf_front_y = uy - ud / 2 + t / 2
        upf_back_y = uy + ud / 2 - t / 2
        upfr = box(uw - 2 * t, t, uh, ux, upf_front_y, H + rt + 0.15)
        upfr = upfr.cut(box(5.2, 0.6, 1.5, ux + 0.2, upf_front_y, H + rt + 0.15 + 0.6))
        upbk = box(uw - 2 * t, t, uh, ux, upf_back_y, H + rt + 0.15)
        upbk = upbk.cut(box(2.8, 0.6, 1.5, ux, upf_back_y, H + rt + 0.15 + 0.6))

        parts["upper"] = upf.union(upl).union(upr).union(upfr).union(upbk)

        glass = glass.union(box(5.1, 0.08, 1.4, ux + 0.2, upf_front_y, H + rt + 0.15 + 0.65))
        glass = glass.union(box(2.7, 0.08, 1.4, ux, upf_back_y, H + rt + 0.15 + 0.65))
        glass = glass.union(box(0.08, 2.5, 1.4, ux - uw / 2 + t / 2, uy - 1.5, H + rt + 0.15 + 0.65))
        glass = glass.union(box(0.08, 1.5, 1.3, ux + uw / 2 - t / 2, uy + 0.6, H + rt + 0.15 + 0.65))
        parts["glass"] = glass

        roofs = box(W + 1.6, D + pd + 1.6, rt, 0, (-(D / 2 + pd + 0.8) + (D / 2 + 0.8)) / 2, H)
        roofs = roofs.union(box(uw + 1.6, ud + 1.6, rt, ux, uy, H + rt + 0.15 + uh))
        accent_w = (ux - uw / 2 - 0.3) - (-(W / 2 + 0.8))
        accent_cx = (-(W / 2 + 0.8) + (ux - uw / 2 - 0.3)) / 2
        roofs = roofs.union(box(accent_w, D + pd + 1.6, rt, accent_cx, 0, H + rt))
        parts["roofs"] = roofs

        cols = None
        for cx in (-W / 2 + 0.5, -1.5, 2.5, W / 2 - 0.5):
            c = cq.Workplane("XY").circle(0.12).extrude(H - 0.05).translate((cx, -(D / 2 + pd - 0.7), 0))
            cols = c if cols is None else cols.union(c)
        parts["columns"] = cols

        interior = box(0.25, D - 0.9, H, -2.0, 0, 0)
        interior = interior.cut(box(0.5, 1.1, 2.4, -2.0, 0, 0))
        parts["interior"] = interior

        parts["floor"] = box(W - 0.7, D - 0.7, 0.06, 0, 0, 0.0)

        if p.get("stairs", True):
            steps = None
            rise = (H + rt + 0.15 - 0.06) / 11
            for i in range(1, 12):
                s = box(1.2, 0.29, rise * i, 5.0, 1.8 - 0.29 * i + 0.145, 0.06)
                steps = s if steps is None else steps.union(s)
            parts["stairs"] = steps

        patio = box(W + 4.0, D + pd + 2.6, 0.1, 0, -(pd / 2) + 0.3, 0.0)
        parts["patio"] = patio

        lights = [[-3.9, 0.0, H * 0.7], [1.9, 0.0, H * 0.7], [ux, uy, H + rt + 0.15 + uh * 0.6]]
        return parts, lights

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
    if preset == "modern":
        return ModernBuilder().build(preset, params, out_path)
    return CadQueryBuilder().build(preset, params, out_path)
