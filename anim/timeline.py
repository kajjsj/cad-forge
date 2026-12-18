"""Animation & storytelling: camera choreography, day-night lighting,
construction sequencing and hinge motion.

Pure math on this side — it emits a compact per-frame spec that the booth
(render_assets/booth.html) evaluates. No design-specific code: everything
is derived from part geometry and optional data declared in a design file
(e.g. HINGES). Coordinates: parts are in builder space (Z-up, metres);
the glb is Y-up, so builder (x, y, z) maps to glb (x, z, -y) — the same
rotation the exporter applies.
"""
from __future__ import annotations

import math

from sim.sunpos import sun_position


def to_glb(x: float, y: float, z: float) -> tuple:
    return (x, z, -y)


def eased(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def model_bbox(parts: dict):
    mn = [float("inf")] * 3
    mx = [float("-inf")] * 3
    for wp in parts.values():
        for val in wp.vals():
            bb = val.BoundingBox()
            mn = [min(mn[0], bb.xmin), min(mn[1], bb.ymin), min(mn[2], bb.zmin)]
            mx = [max(mx[0], bb.xmax), max(mx[1], bb.ymax), max(mx[2], bb.zmax)]
    if mn[0] == float("inf"):
        raise ValueError("no parts to animate")
    return tuple(mn), tuple(mx)


def _part_bbox(wp):
    bb = wp.val().BoundingBox()
    return (bb.xmin, bb.ymin, bb.zmin), (bb.xmax, bb.ymax, bb.zmax)


def _lerp(a, b, t):
    return a + (b - a) * t


def _lerp3(a, b, t):
    return tuple(_lerp(a[i], b[i], t) for i in range(3))


def _hex_lerp(c1: str, c2: str, t: float) -> str:
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(_lerp(x, y, t)):02x}" for x, y in zip(a, b))


def walkthrough_frames(bbox, frames: int, door_center=None,
                       f0: int = 0, f1: int | None = None) -> list:
    """Camera that starts high outside, flies in through the entrance and
    ends inside. Waypoints derive from the model bbox and, when available,
    the entrance part's centre — no names or design knowledge."""
    f1 = frames if f1 is None else f1
    n = max(1, f1 - f0)
    mn, mx = bbox
    cx, cy = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2
    center = (cx, cy)
    zmax = mx[2]
    r = max(mx[0] - mn[0], mx[1] - mn[1], 1.0)
    eye = zmax * 0.45

    if door_center is not None:
        dx, dy = cx - door_center[0], cy - door_center[1]
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        door_z = door_center[2]
    else:
        ux, uy = math.sin(math.radians(35.0)), math.cos(math.radians(35.0))
        door_z = eye

    p0 = (cx + ux * r * 2.4, cy + uy * r * 2.4, zmax * 1.35)
    p1 = (cx + ux * r * 1.15, cy + uy * r * 1.15, door_z)
    p2 = (door_center[0], door_center[1], door_z) if door_center is not None \
        else (cx + ux * r * 0.45, cy + uy * r * 0.45, door_z)
    p3 = (cx - ux * r * 0.12, cy - uy * r * 0.12, eye)
    l0 = (cx, cy, zmax * 0.5)
    l1 = (door_center[0], door_center[1], door_z) if door_center is not None \
        else (cx, cy, zmax * 0.5)
    l2 = (cx, cy, eye)
    l3 = (cx - ux * r * 0.6, cy - uy * r * 0.6, eye)

    def seg(points, looks, t):
        m = (len(points) - 1) * eased(t)
        k = min(int(m), len(points) - 2)
        local = m - k
        return _lerp3(points[k], points[k + 1], local), \
            _lerp3(looks[k], looks[k + 1], local)

    pts = [p0, p1, p2, p3]
    lks = [l0, l1, l2, l3]
    frames_out = []
    for i in range(frames):
        if i < f0:
            cam, look = pts[0], lks[0]
        else:
            cam, look = seg(pts, lks, (i - f0) / (n - 1) if n > 1 else 1.0)
        frames_out.append({"cam": list(to_glb(*cam)),
                           "look": list(to_glb(*look))})
    return frames_out


def _sky_state(el: float) -> dict:
    if el >= 15.0:
        return {"sun_color": "#fff2dc", "bg_top": "#5aa7e0",
                "bg_bottom": "#dfe7ef"}
    if el >= 0.0:
        t = eased(el / 15.0)
        return {"sun_color": _hex_lerp("#ff8f4c", "#fff2dc", t),
                "bg_top": _hex_lerp("#31406e", "#5aa7e0", t),
                "bg_bottom": _hex_lerp("#c97b4a", "#dfe7ef", t)}
    t = eased(max(0.0, 1.0 + el / 8.0))
    return {"sun_color": _hex_lerp("#4a5a8a", "#ff8f4c", t),
            "bg_top": _hex_lerp("#0b1220", "#31406e", t),
            "bg_bottom": _hex_lerp("#1c2a44", "#c97b4a", t)}


def daynight_frames(lat: float, lon: float, day_of_year: int,
                    hour_start: float, hour_end: float, tz: float,
                    frames: int) -> list:
    """Real solar positions (Room E) drive light colour, intensity and sky
    across the timeline. Below-horizon sun becomes a faint moon."""
    out = []
    for i in range(frames):
        hour = hour_start + (hour_end - hour_start) * (i / max(1, frames - 1))
        sp = sun_position(lat, lon, day_of_year, hour, tz)
        el = sp.elevation_deg
        az = sp.azimuth_deg
        if el < 5.0:
            az = (az + 180.0) % 360.0
            el = 35.0
            intensity = 0.08
            state = {"sun_color": "#4a5a8a", "bg_top": "#0b1220",
                     "bg_bottom": "#1c2a44"}
        else:
            d = max(0.0, math.sin(math.radians(el))) ** 0.6
            intensity = 0.06 + 2.2 * d
            state = _sky_state(el)
        state.update({
            "az": round(az, 2), "el": round(el, 2),
            "intensity": round(intensity, 3),
            "hemi": round(0.12 + 1.05 * max(0.0, math.sin(math.radians(el))), 3),
            "ground_f": round(0.18 + 0.82 * max(0.0, math.sin(math.radians(el))), 3),
            "env": i % 8 == 0,
        })
        out.append(state)
    return out


def construction_plan(parts: dict, frames: int,
                      span: float = 0.85) -> list:
    """Build order from geometry alone: lower parts rise first (foundation
    before walls before roof), ties broken by name for determinism."""
    order = sorted(parts, key=lambda name: (
        round(_part_bbox(parts[name])[0][2], 1),
        _part_bbox(parts[name])[1][2], name))
    n = len(order)
    return [{"name": name, "appear": int(span * frames * k / n)}
            for k, name in enumerate(order)]


def hinge_specs(hinges: dict, parts: dict, t0: float = 0.55,
                t1: float = 0.85) -> dict:
    """Resolve hinge declarations (design data, not code) into pivots on the
    part's own bounding box, in glb coordinates."""
    specs = {}
    for name, cfg in (hinges or {}).items():
        if name not in parts:
            continue
        mn, mx = _part_bbox(parts[name])
        x = mn[0] if cfg.get("hinge", "left") == "left" else mx[0]
        pivot = to_glb(x, (mn[1] + mx[1]) / 2, mn[2])
        specs[name] = {"pivot": list(pivot),
                       "open_deg": float(cfg.get("open_deg", 80.0)),
                       "t0": float(cfg.get("t0", t0)),
                       "t1": float(cfg.get("t1", t1))}
    return specs


def build_timeline(parts: dict, design, mode: str, frames: int,
                   open_doors: bool | None = None, sun: dict | None = None) -> dict:
    sun = sun or {}
    if open_doors is None:
        open_doors = mode in ("walkthrough", "story")
    spec = {"frames": frames}
    hinges = hinge_specs(getattr(design, "HINGES", {}), parts)
    if open_doors:
        spec["hinges"] = hinges
    door_center = None
    for name in hinges:
        mn, mx = _part_bbox(parts[name])
        door_center = ((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2,
                       (mn[2] + mx[2]) / 2)
        break

    if mode in ("construction", "story"):
        spec["construction"] = construction_plan(
            parts, frames, span=0.5 if mode == "story" else 0.85)
    if mode in ("walkthrough", "story"):
        f0 = int(frames * 0.45) if mode == "story" else 0
        spec["camera"] = walkthrough_frames(model_bbox(parts), frames,
                                            door_center, f0=f0)
    elif mode == "daynight":
        spec["static_camera"] = dict(getattr(design, "CAMERA", {}))
    elif mode == "construction":
        cam = dict(getattr(design, "CAMERA", {}))
        spec["orbit"] = {"az0": cam.get("azimuth_deg", 35.0),
                         "el": max(10.0, cam.get("elevation_deg", 20.0) * 0.8),
                         "dist": cam.get("distance_factor", 1.0) * 1.2}
    if mode in ("daynight", "story"):
        spec["lighting"] = daynight_frames(sun["lat"], sun["lon"],
                                           sun["day"], sun["hour_start"],
                                           sun["hour_end"], sun["tz"], frames)
    return spec
