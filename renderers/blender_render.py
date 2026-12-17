# Runs inside Blender: blender -b -P blender_render.py -- <args>
# Photoreal path tracer: imports the glTF, rebuilds the same scene contract
# (camera + sun + environment from scene JSON), and renders with Cycles.
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:]
    opts = {}
    for i in range(0, len(argv), 2):
        opts[argv[i].lstrip("-")] = argv[i + 1]
    return opts


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def main():
    opts = parse_args()
    scene_json = Path(opts["scene"])
    out_path = Path(opts["out"])
    width, height = int(opts["width"]), int(opts["height"])
    samples = int(opts.get("samples", "128"))
    denoise = opts.get("denoise", "1") == "1"

    desc = json.loads(scene_json.read_text())
    cam_spec, sun_spec = desc["camera"], desc["sun"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(Path(opts["model"]).resolve()))
    imported = [o for o in bpy.context.scene.objects]

    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = _srgb_to_linear(desc.get("background", "#cfe4f0"))
    bg.inputs[1].default_value = float(desc.get("env_intensity", 0.9)) * 0.8

    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = float(sun_spec.get("intensity", 3.0)) * 1.4
    sun_data.angle = math.radians(1.5)
    sun = bpy.data.objects.new("Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    d = Vector(sun_spec.get("direction", [-0.5, -0.6, -0.5])).normalized()
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()

    if desc.get("ground_shadow", True):
        bpy.ops.mesh.primitive_plane_add(size=200)
        ground = bpy.context.active_object
        ground.location = (0, 0, 0)
        ground.cycles.is_shadow_catcher = True

    cam_data = bpy.data.cameras.new("Camera")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 36.0
    cam_data.lens = 18.0 / math.tan(math.radians(float(cam_spec.get("fov_deg", 45))) / 2)
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = cam_spec["position"]
    look_at(cam, cam_spec["target"])
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = denoise
    scene.cycles.max_bounces = 8
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"

    scene.render.filepath = str(out_path.resolve())
    bpy.ops.render.render(write_still=True)


def _srgb_to_linear(hex_color: str):
    hex_color = hex_color.lstrip("#")
    c = [int(hex_color[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


main()
