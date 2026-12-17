from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import cadquery as cq

import config


@dataclass
class BuilderResult:
    glb_path: str
    preset: str
    params: dict
    parts: list
    interior_lights: list = field(default_factory=list)


def round_vertical_edges(solid: cq.Workplane, radius: float,
                         corners: list, zmin: float = -10.0,
                         zmax: float = 1e4) -> cq.Workplane:
    """Round the vertical corner edges of a box-like solid (Level 2 polish).

    corners: (x, y) points; only edges whose center falls within 0.25 of a
    corner in plan are filleted, so door/window cutouts are untouched.
    Fails soft: a corner that cannot be filleted keeps its sharp edge.
    """
    if radius <= 0:
        return solid
    out = solid
    for cx, cy in corners:
        sel = cq.selectors.BoxSelector(
            (cx - 0.25, cy - 0.25, zmin), (cx + 0.25, cy + 0.25, zmax)
        )
        try:
            out = out.edges(sel).fillet(radius)
        except Exception:
            pass
    return out


class GableBuilder:
    """Exact CSG/B-REP modeling via OpenCascade (through CadQuery).

    Recipe: solid walls with door/window cutouts on all sides, optional
    interior partitions with doorways, a floor slab, gable roof, door slab,
    window glass and chimney — exported to binary glTF (.glb) as named parts.
    """

    def parts(self, p: dict) -> tuple[dict[str, cq.Workplane], list]:
        w, d, h = p["width"], p["depth"], p["wall_height"]
        walls = cq.Workplane("XY").box(w, d, h, centered=(True, True, False))

        door_w, door_h = p["door_width"], p["door_height"]
        walls = walls.cut(
            cq.Workplane("XY")
            .box(door_w, d + 0.4, door_h, centered=(True, True, False))
        )

        panes = []
        wins = []
        win_w, win_h, sill = p["window_width"], p["window_height"], p["window_sill"]
        clear = door_w / 2 + win_w / 2 + 0.3

        nf = int(p["windows_front"])
        margin = 0.5
        nl = (nf + 1) // 2
        span = w / 2 - margin - clear
        for side, cnt in ((-1, nl), (1, nf - nl)):
            for k in range(cnt):
                x = side * (clear + (k + 0.5) * span / cnt)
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
                    wins.append(("x", x, y, sill, win_w, win_h))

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
                wins.append(("y", x, y, sill, win_w, win_h))

        dividers = int(p.get("partitions", 0))
        xs = [w * (i + 1) / (dividers + 1) - w / 2 for i in range(dividers)]
        interior = None
        for x in xs:
            pw = (
                cq.Workplane("XY")
                .box(0.25, d - 0.24, h, centered=(True, True, False))
                .translate((x, 0, 0))
            )
            pw = pw.cut(
                cq.Workplane("XY")
                .box(0.5, door_w * 0.9, door_h, centered=(True, True, False))
                .translate((x, d / 4, 0))
            )
            interior = pw if interior is None else interior.union(pw)

        roof_solid = self._roof(p)
        walls = walls.cut(roof_solid.translate((0, 0, -0.02)))
        parts: dict[str, cq.Workplane] = {"walls": walls, "roof": roof_solid}
        rf = p.get("corner_fillet", 0)
        if rf > 0:
            corners = [(sx * w / 2, sy * d / 2) for sx in (-1, 1) for sy in (-1, 1)]
            parts["walls"] = round_vertical_edges(parts["walls"], rf, corners)

        def gbox(dx, dy, dz, cx=0.0, cy=0.0, cz=0.0):
            return (cq.Workplane("XY")
                    .box(dx, dy, dz, centered=(True, True, False))
                    .translate((cx, cy, cz)))

        trim = None
        for axis, cx, cy, zs, ww, wh in wins:
            if axis == "x":
                r = gbox(ww + 0.16, 0.12, wh + 0.16, cx, cy, zs - 0.08)
                r = r.cut(gbox(ww - 0.04, 0.4, wh - 0.03, cx, cy, zs - 0.01))
                bar = gbox(0.06, 0.12, wh, cx, cy, zs)
                bar = bar.union(gbox(ww, 0.12, 0.06, cx, cy, zs + wh / 2 - 0.03))
                sy_out = -1 if cy < 0 else 1
                r = r.union(gbox(ww + 0.3, 0.24, 0.1, cx, cy + sy_out * 0.06, zs - 0.2))
                r = r.union(gbox(ww + 0.26, 0.18, 0.12, cx, cy + sy_out * 0.04, zs + wh + 0.08))
            else:
                r = gbox(0.12, ww + 0.16, wh + 0.16, cx, cy, zs - 0.08)
                r = r.cut(gbox(0.4, ww - 0.04, wh - 0.03, cx, cy, zs - 0.01))
                bar = gbox(0.12, 0.06, wh, cx, cy, zs)
                bar = bar.union(gbox(0.12, ww, 0.06, cx, cy, zs + wh / 2 - 0.03))
                sx_out = -1 if cx < 0 else 1
                r = r.union(gbox(0.24, ww + 0.3, 0.1, cx + sx_out * 0.06, cy, zs - 0.2))
                r = r.union(gbox(0.18, ww + 0.26, 0.12, cx + sx_out * 0.04, cy, zs + wh + 0.08))
            trim = r.union(bar) if trim is None else trim.union(r).union(bar)
        dr = gbox(door_w + 0.26, 0.16, door_h + 0.12, 0, -d / 2 - 0.06, 0.0)
        dr = dr.cut(gbox(door_w + 0.04, 0.5, door_h + 0.02, 0, -d / 2 - 0.02, 0.0))
        trim = dr if trim is None else trim.union(dr)
        for sx in (-1, 1):
            for sy in (-1, 1):
                cb = gbox(0.16, 0.16, h, sx * (w / 2 + 0.02), sy * (d / 2 + 0.02), 0)
                trim = trim.union(cb)
        eave_z = h - p["roof_overhang"] * 0.2
        half = w / 2 + p["roof_overhang"]
        for sx in (-1, 1):
            fb = gbox(0.12, d + p["roof_overhang"], 0.26, sx * (half - 0.04), 0, eave_z - 0.30)
            trim = trim.union(fb)
        parts["trim"] = trim

        shutters = None
        for axis, cx, cy, zs, ww, wh in wins:
            if axis == "x" and cy < 0:
                for sx in (-1, 1):
                    scx = cx + sx * (ww / 2 + 0.14)
                    scy = cy - 0.045
                    ws = ww * 0.35
                    sh = gbox(ws, 0.06, wh, scx, scy, zs)
                    sh = sh.cut(gbox(ws - 0.09, 0.3, wh - 0.09, scx, scy, zs + 0.045))
                    sh = sh.union(gbox(ws - 0.09, 0.055, 0.09, scx, scy - 0.02,
                                       zs + wh / 2 - 0.045))
                    for i in range(6):
                        sh = sh.union(gbox(ws - 0.09, 0.06, 0.06, scx, scy - 0.02,
                                           zs + 0.09 + i * (wh - 0.18) / 6))
                    shutters = sh if shutters is None else shutters.union(sh)
        if shutters is not None:
            parts["shutters"] = shutters
        parts["steps"] = (gbox(door_w + 1.0, 0.5, 0.16, 0, -d / 2 - 0.25, 0)
                          .union(gbox(door_w + 1.0, 0.5, 0.08, 0, -d / 2 - 0.75, 0)))
        parts["hardware"] = gbox(0.09, 0.07, 0.09, door_w / 2 - 0.22, -d / 2 - 0.05, 1.05)
        foundation = gbox(w + 0.25, d + 0.25, 0.32, 0, 0, 0)
        foundation = foundation.cut(gbox(door_w + 0.34, 0.7, 0.34, 0, -d / 2, 0))
        parts["foundation"] = foundation
        parts["walkway"] = (gbox(1.5, 1.2, 0.07, 0, -d / 2 - 1.45, 0)
                            .union(gbox(1.5, 1.2, 0.07, 0, -d / 2 - 2.65, 0)))
        parts["porch_light"] = gbox(0.12, 0.1, 0.32, door_w / 2 + 0.38, -d / 2 - 0.07, 1.65)
        fascia = None
        for sy in (-1, 1):
            e = gbox(2 * half, 0.14, 0.26, 0, sy * (d / 2 + p["roof_overhang"] / 2 - 0.10),
                     eave_z - 0.15)
            fascia = e if fascia is None else fascia.union(e)
        parts["fascia"] = fascia
        rafters = None
        n_r = max(2, int((w - 0.6) / 0.9) + 1)
        step = (w - 0.6) / (n_r - 1) if n_r > 1 else 0
        for sy in (-1, 1):
            for i in range(n_r):
                rx = -(w / 2 - 0.3) + i * step
                rt = gbox(0.12, 0.5, 0.14, rx,
                          sy * (d / 2 + p["roof_overhang"] / 2 - 0.26), eave_z - 0.34)
                rafters = rt if rafters is None else rafters.union(rt)
        parts["rafters"] = rafters

        gutter = None
        for sy in (-1, 1):
            g = gbox(2 * half, 0.16, 0.14, 0, sy * (d / 2 + p["roof_overhang"] / 2 + 0.02),
                     eave_z - 0.40)
            gutter = g if gutter is None else gutter.union(g)
        parts["gutter"] = gutter
        downspouts = None
        for sx in (-1, 1):
            for sy in (-1, 1):
                dsp = (cq.Workplane("XY").circle(0.05).extrude(eave_z - 0.40)
                       .translate((sx * (half - 0.12),
                                   sy * (d / 2 + p["roof_overhang"] / 2 + 0.02), 0)))
                downspouts = dsp if downspouts is None else downspouts.union(dsp)
        parts["downspouts"] = downspouts

        shrubs = None
        n_sh = max(2, int(w / 4))
        for i in range(n_sh):
            x = -w / 2 + 0.9 + i * (w - 1.8) / max(1, n_sh - 1)
            if abs(x) < door_w / 2 + 1.0:
                continue
            r = 0.26 + 0.05 * ((i * 7) % 3)
            s = cq.Workplane("XY").sphere(r).translate((x, -d / 2 - 0.45, r))
            shrubs = s if shrubs is None else shrubs.union(s)
        if shrubs is not None:
            parts["shrubs"] = shrubs

        parts["threshold"] = gbox(door_w + 0.1, 0.35, 0.18, 0, -d / 2 - 0.02, 0.0)

        backings = None
        for axis, cx, cy, zs, ww, wh in wins:
            if axis == "x":
                sy_out = 1 if cy > 0 else -1
                b = gbox(ww - 0.06, 0.04, wh - 0.06, cx, cy - sy_out * 0.26, zs + 0.03)
            else:
                sx_out = 1 if cx > 0 else -1
                b = gbox(0.04, ww - 0.06, wh - 0.06, cx - sx_out * 0.26, cy, zs + 0.03)
            backings = b if backings is None else backings.union(b)
        parts["backing"] = backings

        if panes:
            glass = panes[0]
            for pane in panes[1:]:
                glass = glass.union(pane)
            parts["glass"] = glass
        door_slab = (
            cq.Workplane("XY")
            .box(door_w - 0.02, 0.16, door_h - 0.06, centered=(True, True, False))
            .translate((0, -d / 2 + 0.15, 0.02))
        )
        door_slab = door_slab.cut(
            cq.Workplane("XY")
            .box(0.045, 0.06, door_h - 0.5, centered=(True, True, False))
            .translate((0, -d / 2 + 0.06, 0.25))
        )
        parts["door"] = door_slab
        door_panel = None
        for pz, ph in ((0.45, 0.6), (1.25, door_h - 1.6)):
            if ph <= 0:
                continue
            pnl = gbox(door_w - 0.34, 0.03, ph, 0, -d / 2 + 0.075, pz)
            door_panel = pnl if door_panel is None else door_panel.union(pnl)
        if door_panel is not None:
            parts["door"] = parts["door"].union(door_panel)
        parts["floor"] = (
            cq.Workplane("XY")
            .box(w - 0.1, d - 0.1, 0.06, centered=(True, True, False))
        )
        if interior is not None:
            parts["interior"] = interior
        if p.get("chimney"):
            parts["chimney"] = self._chimney(p)
            parts["flashing"] = self._flashing(p)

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
        w, h = p["width"], p["wall_height"]
        top = h + p["roof_height"] + 1.0
        body = (cq.Workplane("XY")
                .box(0.6, 0.6, top, centered=(True, True, False))
                .translate((w / 4, 0, 0)))
        cap = (cq.Workplane("XY")
               .box(0.85, 0.85, 0.12, centered=(True, True, False))
               .translate((w / 4, 0, top - 0.04)))
        flue = (cq.Workplane("XY")
                .circle(0.13)
                .extrude(0.45)
                .translate((w / 4, 0, top + 0.08)))
        return body.union(cap).union(flue)

    def _flashing(self, p: dict) -> cq.Workplane:
        w, h = p["width"], p["wall_height"]
        overhang, roof_h = p["roof_overhang"], p["roof_height"]
        eave_z = h - overhang * 0.2
        half = w / 2 + overhang
        cx = w / 4
        alpha = math.degrees(math.atan(roof_h / half))
        z_surf = eave_z + (h + roof_h - eave_z) * (1 - cx / half)
        apron = (cq.Workplane("XY")
                 .box(0.9, 0.95, 0.05, centered=(True, True, False))
                 .translate((cx + 0.6, 0, z_surf - 0.31))
                 .rotate((0, 0, 0), (0, 1, 0), -alpha))
        z_up = eave_z + (h + roof_h - eave_z) * (1 - (cx - 0.6) / half)
        uphill = (cq.Workplane("XY")
                  .box(0.6, 0.95, 0.05, centered=(True, True, False))
                  .translate((cx - 0.55, 0, z_up - 0.30))
                  .rotate((0, 0, 0), (0, 1, 0), -alpha))
        collar = (cq.Workplane("XY")
                  .box(0.82, 0.82, 0.07, centered=(True, True, False))
                  .translate((cx, 0, z_surf - 0.13)))
        return apron.union(collar).union(uphill)


class ModernBuilder:
    """Two-story modern house: stacked cantilevered volumes with a cedar /
    stucco cladding split, sloped shed-roof slabs with dark fascia,
    mullioned floor-to-ceiling glazing, a steel-post covered patio,
    planters, stairs and an interior partition — all exact CSG, exported
    as named parts.
    """

    def parts(self, p: dict) -> tuple[dict[str, cq.Workplane], list]:
        W, D, H = p["width"], p["depth"], p["ground_h"]
        uw, ud, uh = p["upper_width"], p["upper_depth"], p["upper_h"]
        pd, rt = p["patio_depth"], p["roof_t"]
        t = 0.3
        stucco_frac = p.get("stucco_frac", 0.45)
        main_rise = p.get("main_roof_rise", 0.34)
        upper_rise = p.get("upper_roof_rise", 0.58)
        fascia_h = p.get("fascia_h", 0.4)

        x_r = W / 2 + p["upper_cantilever_x"]
        y_f = -(D / 2 + p["upper_cantilever_y"])
        ux, uy = x_r - uw / 2, y_f + ud / 2
        u_x0, u_x1 = ux - uw / 2, ux + uw / 2
        u_y0, u_y1 = uy - ud / 2, uy + ud / 2
        split = u_x0 + uw * stucco_frac

        def box(dx, dy, dz, cx=0.0, cy=0.0, cz=0.0):
            return (cq.Workplane("XY")
                    .box(dx, dy, dz, centered=(True, True, False))
                    .translate((cx, cy, cz)))

        def shell(x0, x1, y0, y1, z0, h):
            s = box(x1 - x0, t, h, (x0 + x1) / 2, y0 + t / 2, z0)
            s = s.union(box(x1 - x0, t, h, (x0 + x1) / 2, y1 - t / 2, z0))
            s = s.union(box(t, y1 - y0 - 2 * t, h, x0 + t / 2, (y0 + y1) / 2, z0))
            return s.union(box(t, y1 - y0 - 2 * t, h, x1 - t / 2, (y0 + y1) / 2, z0))

        def shed(x0, x1, y0, y1, z0, z1):
            prof = (
                cq.Workplane("YZ")
                .moveTo(y0, z0)
                .lineTo(y1, z1)
                .lineTo(y1, z1 - rt)
                .lineTo(y0, z0 - rt)
                .close()
                .extrude(x1 - x0)
            )
            return prof.translate((x0, 0, 0))

        def ring_x(w, h, cx, cy, sill):
            r = box(w + 0.14, 0.16, h + 0.14, cx, cy, sill - 0.07)
            return r.cut(box(w - 0.02, 0.5, h + 0.03, cx, cy, sill - 0.01))

        def ring_y(w, h, cx, cy, sill):
            r = box(0.16, w + 0.14, h + 0.14, cx, cy, sill - 0.07)
            return r.cut(box(0.5, w - 0.02, h + 0.03, cx, cy, sill - 0.01))

        y_front, y_back = -D / 2 + t / 2, D / 2 - t / 2
        x_left, x_right = -W / 2 + t / 2, W / 2 - t / 2

        r_y0, r_y1 = -(D / 2 + pd + 0.8), D / 2 + 0.8
        r_z0, r_z1 = H - 0.12, H - 0.12 + main_rise
        walltop_g = r_z1 - rt - 0.02

        parts: dict[str, cq.Workplane] = {}
        openings: list = []

        ground = shell(-W / 2, W / 2, -D / 2, D / 2, 0.0, walltop_g)
        for cx, cw, ch, sill, n in ((-1.6, 3.6, 2.8, 0.1, 3), (3.2, 4.0, 2.8, 0.1, 4)):
            ground = ground.cut(box(cw, t + 0.4, ch, cx, y_front, sill))
            openings.append(("x", cx, y_front, sill, cw, ch, n))
        ground = ground.cut(box(1.2, t + 0.4, 2.5, -4.6, y_front, 0.0))
        ground = ground.cut(box(3.5, t + 0.4, 2.4, 0.0, y_back, 0.15))
        openings.append(("x", 0.0, y_back, 0.15, 3.5, 2.4, 3))
        ground = ground.cut(box(t + 0.4, 3.0, 2.4, x_left, -0.5, 0.15))
        openings.append(("y", x_left, -0.5, 0.15, 3.0, 2.4, 2))
        ground = ground.cut(box(t + 0.4, 2.5, 2.4, x_right, 0.0, 0.15))
        openings.append(("y", x_right, 0.0, 0.15, 2.5, 2.4, 2))
        parts["cladding"] = ground

        zu = H - 0.2
        walltop_u = zu + uh
        u_r_z0 = walltop_u + (rt - upper_rise) + 0.02
        u_r_z1 = u_r_z0 + upper_rise
        stucco = shell(u_x0, split, u_y0, u_y1, zu, uh)
        stucco = stucco.cut(box(1.5, t + 0.4, 1.3, (u_x0 + split) / 2, u_y0 + t / 2, zu + 0.8))
        openings.append(("x", (u_x0 + split) / 2, u_y0 + t / 2, zu + 0.8, 1.5, 1.3, 0))
        stucco = stucco.cut(box(1.0, t + 0.4, 1.0, (u_x0 + split) / 2, u_y1 - t / 2, zu + 0.9))
        openings.append(("x", (u_x0 + split) / 2, u_y1 - t / 2, zu + 0.9, 1.0, 1.0, 0))
        parts["walls"] = stucco

        wood = shell(split, u_x1, u_y0, u_y1, zu, uh)
        ww = (u_x1 - split) - 1.4
        wcx = (split + u_x1) / 2
        wood = wood.cut(box(ww, t + 0.4, 1.5, wcx, u_y0 + t / 2, zu + 0.6))
        openings.append(("x", wcx, u_y0 + t / 2, zu + 0.6, ww, 1.5, 3))
        wood = wood.cut(box(t + 0.4, 2.0, 1.3, u_x1 - t / 2, uy, zu + 0.7))
        openings.append(("y", u_x1 - t / 2, uy, zu + 0.7, 2.0, 1.3, 2))
        wood = wood.cut(box(2.0, t + 0.4, 1.1, wcx, u_y1 - t / 2, zu + 0.8))
        openings.append(("x", wcx, u_y1 - t / 2, zu + 0.8, 2.0, 1.1, 2))
        parts["upper"] = wood

        rf = p.get("corner_fillet", 0)
        if rf > 0:
            gcorners = [(-W / 2, -D / 2), (-W / 2, D / 2), (W / 2, -D / 2), (W / 2, D / 2)]
            parts["cladding"] = round_vertical_edges(parts["cladding"], rf, gcorners)
            ucorners = [(u_x0, u_y0), (u_x0, u_y1), (u_x1, u_y0), (u_x1, u_y1)]
            parts["walls"] = round_vertical_edges(parts["walls"], rf, ucorners)
            parts["upper"] = round_vertical_edges(parts["upper"], rf, ucorners)

        parts["door"] = box(1.1, 0.16, 2.42, -4.62, y_front, 0.04)
        parts["hardware"] = box(0.05, 0.06, 0.9, -4.25, y_front - 0.13, 0.9)
        casing = box(1.4, 0.14, 2.64, -4.6, y_front - 0.03, 0.02)
        casing = casing.cut(box(1.16, 0.5, 2.5, -4.6, y_front - 0.03, 0.04))
        parts["casing"] = casing
        parts["threshold"] = box(1.24, 0.3, 0.08, -4.6, y_front - 0.08, 0.0)
        parts["foundation"] = box(W + 0.3, D + 0.3, 0.12, 0, 0, 0)
        parts["porch_light"] = box(0.12, 0.1, 0.32, -3.85, y_front - 0.06, 2.05)

        backings = None
        for axis, cx, cy, sill, w, h, _n in openings:
            if axis == "x":
                sy_out = 1 if cy > 0 else -1
                b = box(w - 0.06, 0.04, h - 0.06, cx, cy - sy_out * 0.3, sill + 0.03)
            else:
                sx_out = 1 if cx > 0 else -1
                b = box(0.04, w - 0.06, h - 0.06, cx - sx_out * 0.3, cy, sill + 0.03)
            backings = b if backings is None else backings.union(b)
        parts["backing"] = backings

        glass = None
        for axis, cx, cy, sill, w, h, _n in openings:
            if axis == "x":
                pane = box(w - 0.06, 0.08, h - 0.06, cx, cy, sill + 0.03)
            else:
                pane = box(0.08, w - 0.06, h - 0.06, cx, cy, sill + 0.03)
            glass = pane if glass is None else glass.union(pane)
        parts["glass"] = glass

        frames = None
        for axis, cx, cy, sill, w, h, n in openings:
            fr = ring_x(w, h, cx, cy, sill) if axis == "x" else ring_y(w, h, cx, cy, sill)
            for i in range(1, n + 1):
                if axis == "x":
                    bar = box(0.06, 0.12, h + 0.02, cx - w / 2 + w * i / (n + 1), cy, sill)
                else:
                    bar = box(0.12, 0.06, h + 0.02, cx, cy - w / 2 + w * i / (n + 1), sill)
                fr = fr.union(bar)
            if axis == "x":
                fr = fr.union(box(w + 0.02, 0.12, 0.06, cx, cy, sill + h / 2 - 0.03))
            else:
                fr = fr.union(box(0.12, w + 0.02, 0.06, cx, cy, sill + h / 2 - 0.03))
            frames = fr if frames is None else frames.union(fr)
        parts["frames"] = frames

        roofs = shed(-W / 2 - 0.8, W / 2 + 0.8, r_y0, r_y1, r_z0, r_z1)
        roofs = roofs.union(box(W + 1.84, 0.14, fascia_h, 0, r_y0 + 0.07,
                                r_z0 - rt - fascia_h + 0.05))
        u_r_y0, u_r_y1 = u_y0 - 0.8, u_y1 + 0.8
        roofs = roofs.union(shed(u_x0 - 0.8, u_x1 + 0.8, u_r_y0, u_r_y1, u_r_z0, u_r_z1))
        roofs = roofs.union(box(uw + 1.84, 0.14, fascia_h + 0.05, ux, u_r_y0 + 0.07,
                                u_r_z0 - rt - fascia_h + 0.05))
        parts["roofs"] = roofs

        sky_z = r_z0 + main_rise * (0 - r_y0) / (r_y1 - r_y0)
        parts["skylight"] = box(1.5, 1.1, 0.14, 1.5, 0.0, sky_z - 0.03)

        post_h = r_z0 - rt - 0.1
        cols = None
        for cx in (-W / 2 + 0.5, -1.5, 2.5, W / 2 - 0.5):
            c = (cq.Workplane("XY").circle(0.09).extrude(post_h)
                 .translate((cx, -(D / 2 + pd - 0.7), 0)))
            cols = c if cols is None else cols.union(c)
        beam = box(W + 1.2, 0.14, 0.2, 0, -(D / 2 + pd - 0.7), post_h - 0.2)
        parts["columns"] = cols.union(beam)

        pergola = None
        for i in range(4):
            sl = box(W + 1.4, 0.09, 0.05, 0, -(D / 2 + pd - 0.7) - 0.55 - 0.5 * i,
                     post_h - 0.06)
            pergola = sl if pergola is None else pergola.union(sl)
        parts["pergola"] = pergola

        interior = box(0.25, D - 0.9, H, -2.0, 0, 0)
        interior = interior.cut(box(0.5, 1.1, 2.4, -2.0, 0, 0))
        parts["interior"] = interior

        parts["floor"] = box(W - 0.7, D - 0.7, 0.06, 0, 0, 0.0)

        if p.get("stairs", True):
            steps = None
            rise = (H - 0.02 - 0.06) / 11
            for i in range(1, 12):
                s = box(1.2, 0.28, rise * i, 5.0, 1.8 - 0.28 * i + 0.14, 0.06)
                steps = s if steps is None else steps.union(s)
            parts["stairs"] = steps

        patio = box(W + 4.0, D + pd + 2.6, 0.075, 0, -(pd / 2) + 0.3, 0.0)
        steps_p = box(2.4, 0.4, 0.08, 2.0, r_y0 - 0.3, 0.0).union(
            box(2.4, 0.4, 0.08, 2.0, r_y0 - 0.72, 0.0))
        parts["patio"] = patio.union(steps_p)

        planters = box(1.1, 0.5, 0.45, 5.6, -7.6, 0.1)
        parts["planters"] = planters.union(box(1.1, 0.5, 0.45, 7.0, -7.6, 0.1))
        parts["soil"] = (box(0.95, 0.36, 0.05, 5.6, -7.6, 0.48)
                         .union(box(0.95, 0.36, 0.05, 7.0, -7.6, 0.48)))
        plants = (cq.Workplane("XY").sphere(0.17).translate((5.45, -7.62, 0.62))
                  .union(cq.Workplane("XY").sphere(0.13).translate((5.78, -7.56, 0.6)))
                  .union(cq.Workplane("XY").sphere(0.15).translate((6.9, -7.6, 0.61)))
                  .union(cq.Workplane("XY").sphere(0.12).translate((7.18, -7.55, 0.58))))
        parts["plants"] = plants

        lights = [[-3.9, 0.0, H * 0.7], [1.9, 0.0, H * 0.7], [ux, uy, zu + uh * 0.6]]
        return parts, lights


def export_gltf(parts: dict[str, cq.Workplane], out_path: str | None) -> Path:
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