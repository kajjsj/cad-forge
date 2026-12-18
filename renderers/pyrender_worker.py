"""Subprocess worker for the pyrender renderer.

Runs as: python pyrender_worker.py <request.json>

Kept in its own process because the parent (app.py) already holds the
CadQuery build in memory and the software-GL renderer leaks a little per
frame; a fresh short-lived process keeps both well under control.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import trimesh

PROBE = r"""
import numpy, trimesh, pyrender
s = pyrender.Scene()
s.add(pyrender.Mesh.from_trimesh(trimesh.creation.box()))
s.add(pyrender.PerspectiveCamera(yfov=0.8), pose=numpy.eye(4))
r = pyrender.OffscreenRenderer(32, 32)
r.render(s)
r.delete()
"""


def prepare_gl() -> None:
    """Pick a working offscreen-GL backend before pyrender is imported.

    Windows (and any machine with a real GL context) works out of the box.
    Headless Linux needs PYOPENGL_PLATFORM set to a display-less backend,
    so probe in a subprocess and remember the winner.
    """
    if not sys.platform.startswith("linux"):
        return
    for platform in (None, "egl", "osmesa"):
        env = dict(os.environ)
        env.pop("PYOPENGL_PLATFORM", None)
        if platform:
            env["PYOPENGL_PLATFORM"] = platform
        proc = subprocess.run([sys.executable, "-c", PROBE], env=env,
                              capture_output=True, text=True)
        if proc.returncode == 0:
            if platform:
                os.environ["PYOPENGL_PLATFORM"] = platform
            return
    raise SystemExit(
        "pyrender could not create an offscreen GL context.\n"
        "On headless Linux, install a software GL backend (e.g. "
        "'sudo apt install libosmesa6') and pin 'pip install PyOpenGL==3.1.6';\n"
        "or use RENDERER = 'playwright' in config.py."
    )


def hex_rgba(hex_color: str) -> np.ndarray:
    h = hex_color.lstrip("#")
    n = int(h, 16)
    return np.array([((n >> 16) & 255) / 255.0,
                     ((n >> 8) & 255) / 255.0,
                     (n & 255) / 255.0, 1.0])


def material_key(node_name: str, materials: dict) -> str | None:
    """Resolve a glTF node name to a palette entry.

    Loaders deduplicate repeated node names by appending _1, _2, ... so the
    suffixes are stripped until a palette key matches (mirrors the booth's
    walk-up-the-parents lookup).
    """
    name = node_name
    while name:
        if name in materials:
            return name
        base, _, tail = name.rpartition("_")
        if base and tail.isdigit():
            name = base
        else:
            return None
    return None


def look_at(eye: np.ndarray, target: np.ndarray) -> np.ndarray:
    fwd = target - eye
    fwd = fwd / np.linalg.norm(fwd)
    world_up = np.array([0.0, 1.0, 0.0])
    right = np.cross(fwd, world_up)
    right = right / np.linalg.norm(right)
    up = np.cross(right, fwd)
    pose = np.eye(4)
    pose[:3, 0] = right
    pose[:3, 1] = up
    pose[:3, 2] = -fwd
    pose[:3, 3] = eye
    return pose


def camera_pose(pose_cfg: dict, center: np.ndarray, radius: float,
                azimuth_deg: float) -> np.ndarray:
    az = math.radians(azimuth_deg)
    el = math.radians(max(1.0, min(pose_cfg.get("elevation_deg", 22.0), 89.0)))
    dist = radius * 2.4 * (pose_cfg.get("distance_factor", 1.0) or 1.0)
    target = center + np.array([0.0, pose_cfg.get("target_z_offset", 0.0), 0.0])
    eye = target + np.array([
        dist * math.cos(el) * math.sin(az),
        dist * math.sin(el),
        dist * math.cos(el) * math.cos(az),
    ])
    return look_at(eye, target)


def bounds(model_path: str) -> tuple:
    tm = trimesh.load(model_path)
    mn = np.array([np.inf] * 3)
    mx = np.array([-np.inf] * 3)
    for node in tm.graph.nodes_geometry:
        transform, geom_name = tm.graph[node]
        geom = tm.geometry[geom_name]
        world = (transform[:3, :3] @ geom.bounds.T).T + transform[:3, 3]
        mn = np.minimum(mn, world.min(axis=0))
        mx = np.maximum(mx, world.max(axis=0))
    center = (mn + mx) / 2
    radius = float(np.linalg.norm(mx - mn)) / 2
    return center, radius


def make_material(pyrender, m: dict):
    color = hex_rgba(m.get("color", "#888888"))
    kwargs = {
        "baseColorFactor": color,
        "roughnessFactor": float(m.get("roughness", 0.85)),
        "metallicFactor": float(m.get("metalness", 0.0)),
    }
    if m.get("opacity", 1.0) < 1.0:
        kwargs["alphaMode"] = "BLEND"
        kwargs["baseColorFactor"] = np.array(
            [color[0], color[1], color[2], float(m["opacity"])])
    if m.get("emissive"):
        e = hex_rgba(m["emissive"])
        kwargs["emissiveFactor"] = e[:3] * float(
            m.get("emissive_intensity", 1.5))
    return pyrender.MetallicRoughnessMaterial(**kwargs)


def save_png(color: np.ndarray, depth: np.ndarray, bg_hex: str, out: Path) -> None:
    bg = np.array(hex_rgba(bg_hex)[:3]) * 255.0
    img = color.astype(np.float64).copy()
    img[depth <= 0] = bg
    from PIL import Image

    Image.fromarray(img.astype(np.uint8)).save(out)


def main() -> int:
    prepare_gl()
    import pyrender

    with open(sys.argv[1]) as f:
        req = json.load(f)

    job_dir = Path(req["job_dir"])
    scene = pyrender.Scene(ambient_light=np.array(
        [0.55, 0.55, 0.60]) * req["lights"]["hemisphere_intensity"])

    tm = trimesh.load(req["model_url"])
    for node in tm.graph.nodes_geometry:
        transform, geom_name = tm.graph[node]
        geom = tm.geometry[geom_name]
        if len(geom.faces) == 0:
            continue
        key = material_key(node, req["materials"])
        m = req["materials"].get(key or "", {})
        mesh = pyrender.Mesh.from_trimesh(
            geom, material=make_material(pyrender, m), smooth=False)
        scene.add(mesh, pose=transform)

    ground = trimesh.creation.box(extents=[200.0, 200.0, 0.04])
    ground.apply_translation([0.0, -0.03, 0.0])
    ground_mat = pyrender.MetallicRoughnessMaterial(
        baseColorFactor=hex_rgba(req["ground_color"]), roughnessFactor=0.95)
    scene.add(pyrender.Mesh.from_trimesh(ground, material=ground_mat,
                                         smooth=False))

    lights = req["lights"]
    az = math.radians(lights["sun_azimuth_deg"])
    el = math.radians(lights["sun_elevation_deg"])
    direction = np.array([
        math.cos(el) * math.cos(az),
        math.sin(el),
        math.cos(el) * math.sin(az),
    ])
    light = pyrender.DirectionalLight(
        intensity=lights["sun_intensity"] * 3.0)
    light_pose = np.eye(4)
    light_pose[:3, 2] = -direction / np.linalg.norm(direction)
    scene.add(light, pose=light_pose)

    camera = pyrender.PerspectiveCamera(yfov=math.radians(45.0),
                                        znear=0.1, zfar=1000.0)
    center, radius = bounds(req["model_url"])

    renderer = None
    try:
        if req["output"] == "turntable":
            frames_dir = job_dir / "frames"
            frames_dir.mkdir(exist_ok=True)
            for i in range(req["frames"]):
                pose = camera_pose(req["camera"], center, radius,
                                   360.0 * i / req["frames"])
                node = scene.add(camera, pose=pose)
                renderer = pyrender.OffscreenRenderer(req["width"], req["height"])
                color, depth = renderer.render(scene)
                renderer.delete()
                renderer = None
                scene.remove_node(node)
                save_png(color, depth, lights["background_color"],
                         frames_dir / f"frame_{i:04d}.png")
        else:
            pose = camera_pose(req["camera"], center, radius,
                               req["camera"]["azimuth_deg"])
            scene.add(camera, pose=pose)
            renderer = pyrender.OffscreenRenderer(req["width"], req["height"])
            color, depth = renderer.render(scene)
            save_png(color, depth, lights["background_color"],
                     job_dir / "render.png")
    finally:
        if renderer is not None:
            renderer.delete()
    return 0


if __name__ == "__main__":
    sys.exit(main())
