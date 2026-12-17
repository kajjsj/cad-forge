from __future__ import annotations

import json
import shutil
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

import config
from renderers.base import RenderRequest, RenderResult

CYCLES_SCRIPT = r'''
import json
import math
import sys

import bpy
from mathutils import Vector


def hex_rgba(hex_color):
    h = hex_color.lstrip("#")
    n = int(h, 16)
    return [((n >> 16) & 255) / 255.0,
            ((n >> 8) & 255) / 255.0,
            (n & 255) / 255.0, 1.0]


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def part_material(name, m, env_intensity):
    mat = bpy.data.materials.new(f"mat_{name}")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    base = hex_rgba(m.get("color", "#888888"))
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Roughness"].default_value = m.get("roughness", 0.85)
    bsdf.inputs["Metallic"].default_value = m.get("metalness", 0.0)
    if m.get("opacity", 1.0) < 1.0:
        bsdf.inputs["Alpha"].default_value = m["opacity"]
        mat.blend_method = "BLEND"
    if m.get("emissive"):
        er, eg, eb, _ = hex_rgba(m["emissive"])
        bsdf.inputs["Emission Color"].default_value = [er, eg, eb, 1.0]
        bsdf.inputs["Emission Strength"].default_value = m.get("emissive_intensity", 1.5)
    if m.get("texture"):
        nt = mat.node_tree
        tex_kind = m["texture"]
        coord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = [0.35 * m.get("tex_scale", 1.0)] * 3
        nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
        if tex_kind == "wood":
            wave = nt.nodes.new("ShaderNodeTexWave")
            wave.wave_type = "BANDS"
            wave.bands_direction = "X"
            wave.inputs["Scale"].default_value = 1.4
            wave.inputs["Distortion"].default_value = 6.0
            wave.inputs["Detail"].default_value = 3.0
            nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].color = [c * 0.7 for c in base[:3]] + [1.0]
            ramp.color_ramp.elements[1].color = [min(1.0, c * 1.2) for c in base[:3]] + [1.0]
            nt.links.new(wave.outputs["Color"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 9.0
            nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = m.get("bump", 0.02) * 8
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        elif tex_kind in ("stucco", "concrete"):
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 22.0 if tex_kind == "stucco" else 9.0
            noise.inputs["Detail"].default_value = 6.0
            nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = m.get("bump", 0.02) * 10
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        elif tex_kind == "shingles":
            brick = nt.nodes.new("ShaderNodeTexBrick")
            brick.inputs["Scale"].default_value = 3.0
            brick.inputs["Mortar Size"].default_value = 0.02
            brick.inputs["Color1"].default_value = [c * 0.8 for c in base[:3]] + [1.0]
            brick.inputs["Color2"].default_value = [min(1.0, c * 1.15) for c in base[:3]] + [1.0]
            brick.inputs["Mortar"].default_value = [c * 0.5 for c in base[:3]] + [1.0]
            nt.links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
            nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = m.get("bump", 0.03) * 10
            nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        elif tex_kind == "brick":
            brick = nt.nodes.new("ShaderNodeTexBrick")
            brick.inputs["Scale"].default_value = 6.0
            brick.inputs["Mortar Size"].default_value = 0.03
            brick.inputs["Color1"].default_value = [c * 0.9 for c in base[:3]] + [1.0]
            brick.inputs["Color2"].default_value = [min(1.0, c * 1.1) for c in base[:3]] + [1.0]
            brick.inputs["Mortar"].default_value = [c * 0.55 for c in base[:3]] + [1.0]
            nt.links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
            nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = m.get("bump", 0.03) * 10
            nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def assign_materials(materials, env_intensity):
    for obj in bpy.data.objects:
        mesh = obj
        while mesh and mesh.type != "MESH":
            mesh = mesh.parent
        if mesh is None:
            continue
        name = mesh.name
        base = name
        while base and base not in materials and "." in base:
            base = base.rsplit(".", 1)[0]
        m = materials.get(base)
        if not m:
            continue
        if obj.type == "MESH":
            obj.data.materials.clear()
            obj.data.materials.append(part_material(base, m, env_intensity))


def setup_lights(lights):
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Strength"].default_value = 1.0
    bg.inputs["Color"].default_value = hex_rgba(lights.get("background_color", "#dfe7ef"))

    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = lights.get("sun_intensity", 2.2) * 2.2
    sun_data.angle = math.radians(2.0)
    sun = bpy.data.objects.new("Sun", sun_data)
    bpy.context.scene.collection.objects.link(sun)
    az = math.radians(lights.get("sun_azimuth_deg", 45.0))
    el = math.radians(lights.get("sun_elevation_deg", 55.0))
    direction = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    sun.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    hemi_data = bpy.data.lights.new("Hemi", type="AREA")
    hemi_data.shape = "SQUARE"
    hemi_data.size = 60.0
    hemi_data.energy = lights.get("hemisphere_intensity", 0.5) * 1600.0
    hemi = bpy.data.objects.new("Hemi", hemi_data)
    hemi.location = (0, 0, 18)
    hemi.rotation_euler = (0, 0, 0)
    bpy.context.scene.collection.objects.link(hemi)


def setup_camera(pose, center, radius, dof_fstop=0.0, dof_focus=0.0):
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    az = math.radians(pose.get("azimuth_deg", 35.0))
    el = math.radians(max(1.0, min(pose.get("elevation_deg", 22.0), 89.0)))
    dist = radius * 2.4 * pose.get("distance_factor", 1.0)
    target = Vector((center.x, center.y, center.z + pose.get("target_z_offset", 0.0)))
    cam.location = target + Vector((
        dist * math.cos(el) * math.sin(az),
        dist * math.cos(el) * math.cos(az),
        dist * math.sin(el),
    ))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if dof_fstop and dof_fstop > 0:
        cam_data.dof.use_dof = True
        cam_data.dof.aperture_fstop = dof_fstop
        cam_data.dof.focus_distance = dof_focus if dof_focus > 0 else dist
    bpy.context.scene.camera = cam
    return cam


def ground_plane(color):
    import bmesh
    mesh = bpy.data.meshes.new("ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60.0)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("ground", mesh)
    bpy.context.scene.collection.objects.link(obj)
    mat = bpy.data.materials.new("mat_ground")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba(color)
    bsdf.inputs["Roughness"].default_value = 0.95
    obj.data.materials.append(mat)


def scene_bounds():
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            mn.x, mn.y, mn.z = min(mn.x, wc.x), min(mn.y, wc.y), min(mn.z, wc.z)
            mx.x, mx.y, mx.z = max(mx.x, wc.x), max(mx.y, wc.y), max(mx.z, wc.z)
    center = (mn + mx) / 2
    radius = (mx - mn).length / 2
    return center, radius


def configure_cycles(samples, exposure=0.4):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev_type in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            if any(d.type == dev_type for d in prefs.devices):
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue
    else:
        scene.cycles.device = "CPU"
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [
        vt.identifier for vt in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items
    ] else "Filmic"
    scene.view_settings.exposure = exposure


def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    with open(argv[0]) as f:
        req = json.load(f)

    env = req.get("environment", {})
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=req["model_abs_path"])
    assign_materials(req.get("materials", {}), env.get("env_intensity", 1.0))
    center, radius = scene_bounds()
    if req.get("model_only_bounds") is not False:
        pass
    ground_plane(req.get("ground_color", "#7da05f"))
    setup_lights(req.get("lights", {}))
    configure_cycles(env.get("cycles_samples", 128), env.get("blender_exposure", 0.4))
    fstop = float(env.get("dof_fstop", 0) or 0)
    cam = setup_camera(req["camera"], center, radius, fstop)

    scene = bpy.context.scene
    scene.render.resolution_x = req.get("width", 1280)
    scene.render.resolution_y = req.get("height", 720)

    if req.get("output") == "turntable":
        frames = req.get("frames", 60)
        scene.cycles.samples = env.get("cycles_samples_turntable", 32)
        for i in range(frames):
            az = 360.0 * i / frames
            pose = dict(req["camera"], azimuth_deg=az)
            setup_camera(pose, center, radius, fstop)
            render_to(req["frames_dir"] + f"/frame_{i:04d}.png")
    else:
        render_to(req["out_path"])


main()
'''


class BlenderRenderer:
    """Option (c): Blender headless + Cycles, a real path tracer.

    Global illumination, glossy reflections and depth of field — slower
    (minutes per frame) but photoreal. Same RenderRequest contract as the
    Playwright renderer; swap to it with RENDERER = "blender" in config.py.
    Requires Blender on PATH (or config.BLENDER_CMD).
    """

    def __init__(self) -> None:
        self._blender = None

    def setup(self) -> None:
        cmd = getattr(config, "BLENDER_CMD", "blender")
        path = shutil.which(cmd)
        if not path:
            raise SystemExit(
                f"Blender not found (BLENDER_CMD = {cmd!r}). Install Blender 4.x and "
                "ensure the executable is on PATH, or set BLENDER_CMD in config.py."
            )
        self._blender = path

    def render(self, request: RenderRequest) -> RenderResult:
        job_name = f"{time.strftime('%Y%m%d-%H%M%S')}-{request.output}"
        job_dir = config.RENDERS_DIR / job_name
        job_dir.mkdir(parents=True, exist_ok=True)

        script = job_dir / "render_cycles.py"
        script.write_text(CYCLES_SCRIPT)

        req_json = job_dir / "request.json"
        payload = request.to_json(str(Path(request.model_path).resolve()))
        payload["model_abs_path"] = str(Path(request.model_path).resolve())
        payload["out_path"] = str(job_dir / "render.png")
        payload["frames_dir"] = str(job_dir / "frames")
        req_json.write_text(json.dumps(payload))

        env = request.environment or {}
        samples = env.get("cycles_samples", 128)
        cmd = [
            self._blender, "-b", "--factory-startup",
            "-P", str(script), "--", str(req_json),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        expected = [job_dir / "render.png"] if request.output != "turntable" \
            else sorted((job_dir / "frames").glob("frame_*.png"))
        if proc.returncode != 0 or not all(p.exists() for p in expected):
            tail = (proc.stderr or proc.stdout or "")[-2000:]
            raise RuntimeError(f"Blender render failed (exit {proc.returncode}):\n{tail}")

        if request.output == "turntable":
            frames_dir = job_dir / "frames"
            files = sorted(str(p) for p in frames_dir.glob("frame_*.png"))
            video = self._assemble_video(job_dir)
        else:
            out = job_dir / "render.png"
            files = [str(out)] if out.exists() else []
            video = None

        metadata = {"renderer": "blender", "engine": "cycles", "samples": samples,
                    "output": request.output, "width": request.width,
                    "height": request.height}
        if video:
            metadata["video"] = video
        return RenderResult(job_dir=str(job_dir), files=files, metadata=metadata)

    def teardown(self) -> None:
        pass

    def _assemble_video(self, job_dir: Path) -> str | None:
        if not shutil.which("ffmpeg"):
            return None
        out = job_dir / "turntable.mp4"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24",
               "-i", str(job_dir / "frames" / "frame_%04d.png"),
               "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)]
        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError:
            return None
        return str(out)
