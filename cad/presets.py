"""Parametric presets."""

from cad.house import HouseParams, build_house
from cad.export import export_gltf
from scene import CameraSpec, SceneDescription, SunSpec


def house_default() -> HouseParams:
    return HouseParams()


PRESETS = {
    "default": {
        "params": house_default,
        "scene": lambda: SceneDescription(
            name="modern-house",
            camera=CameraSpec(position=[16, 10, 18], target=[2.5, 2.2, 0]),
            sun=SunSpec(direction=[-0.55, -0.5, -0.67], intensity=3.2),
            background="#cfe4f0",
            env_intensity=0.85,
        ),
    },
    "dusk": {
        "params": house_default,
        "scene": lambda: SceneDescription(
            name="modern-house-dusk",
            camera=CameraSpec(position=[-18, 7, 14], target=[2.5, 2.5, 0]),
            sun=SunSpec(direction=[0.8, -0.25, -0.55], color="#ffb26b", intensity=2.2),
            background="#2a3244",
            env_intensity=0.35,
        ),
    },
}


def build_preset(name: str) -> tuple:
    preset = PRESETS[name]
    parts = build_house(preset["params"]())
    return parts, preset["scene"]()


def build_and_export(name: str, out_path) -> tuple:
    parts, scene = build_preset(name)
    glb = export_gltf(parts, out_path)
    return glb, scene
