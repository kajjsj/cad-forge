from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Protocol


@dataclass
class CameraPose:
    azimuth_deg: float = 35.0
    elevation_deg: float = 22.0
    distance_factor: float = 1.0
    target_z_offset: float = 0.0


@dataclass
class LightSetup:
    hemisphere_intensity: float = 1.15
    sun_intensity: float = 1.8
    sun_azimuth_deg: float = 45.0
    sun_elevation_deg: float = 55.0
    background_color: str = "#dfe7ef"


@dataclass
class RenderRequest:
    model_path: str
    output: str = "png"
    camera: CameraPose = field(default_factory=CameraPose)
    lights: LightSetup = field(default_factory=LightSetup)
    materials: dict = field(default_factory=dict)
    ground_color: str = "#7da05f"
    environment: dict = field(default_factory=dict)
    width: int = 1280
    height: int = 720
    frames: int = 60

    def to_json(self, model_url: str) -> dict:
        return {
            "model_url": model_url,
            "output": self.output,
            "camera": asdict(self.camera),
            "lights": asdict(self.lights),
            "materials": self.materials,
            "ground_color": self.ground_color,
            "environment": self.environment,
            "width": self.width,
            "height": self.height,
            "frames": self.frames,
        }


@dataclass
class RenderResult:
    job_dir: str
    files: list
    metadata: dict


class Renderer(Protocol):
    def setup(self) -> None: ...
    def render(self, request: RenderRequest) -> RenderResult: ...
    def teardown(self) -> None: ...


def build_renderer(name: str | None = None) -> Renderer:
    import config

    name = name or config.RENDERER
    if name == "playwright":
        from renderers.playwright_renderer import PlaywrightRenderer
        return PlaywrightRenderer()
    if name == "pyrender":
        from renderers.pyrender_renderer import PyrenderRenderer
        return PyrenderRenderer()
    if name == "node_sidecar":
        from renderers.node_sidecar_renderer import NodeSidecarRenderer
        return NodeSidecarRenderer()
    if name == "blender":
        from renderers.blender_renderer import BlenderRenderer
        return BlenderRenderer()
    raise ValueError(f"Unknown renderer: {name!r} (expected playwright, pyrender, node_sidecar, blender)")
