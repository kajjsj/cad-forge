"""The order form: Renderer protocol + request/result dataclasses.

Every renderer — browser-based, Python, or Blender sidecar — consumes the
same RenderRequest and produces the same RenderResult. Swapping renderers
never touches application code.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from scene import SceneDescription


@dataclass
class RenderRequest:
    model_path: Path          # glTF binary
    scene: SceneDescription   # camera + lights + output settings
    scene_json_path: Path     # the scene description as written JSON (consumed by web renderers)
    out_path: Path            # PNG destination
    width: int = 1600
    height: int = 1000


@dataclass
class RenderResult:
    out_path: Path
    width: int
    height: int
    renderer: str


class Renderer(ABC):
    name: str = "abstract"

    @abstractmethod
    def render(self, request: RenderRequest) -> RenderResult:
        ...


def get_renderer(name: str) -> Renderer:
    if name == "playwright":
        from renderers.playwright_renderer import PlaywrightRenderer
        return PlaywrightRenderer()
    if name == "blender":
        from renderers.node_sidecar_renderer import BlenderSidecarRenderer
        return BlenderSidecarRenderer()
    if name == "pyrender":
        from renderers.pyrender_renderer import PyrenderRenderer
        return PyrenderRenderer()
    raise ValueError(f"unknown renderer: {name!r}")
