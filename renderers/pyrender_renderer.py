"""Option (b): pure-Python rasterizer. Stub — see README architecture."""

from renderers.base import Renderer, RenderRequest, RenderResult


class PyrenderRenderer(Renderer):
    name = "pyrender"

    def render(self, request: RenderRequest) -> RenderResult:
        raise NotImplementedError(
            "pyrender renderer is a stub; use RENDERER='playwright' or 'blender'"
        )
