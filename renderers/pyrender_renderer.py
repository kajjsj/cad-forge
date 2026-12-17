from __future__ import annotations

from renderers.base import RenderRequest, RenderResult


class PyrenderRenderer:
    """Option (b): Python-side raster rendering via pyrender/trimesh.

    Not implemented yet. Accepts the same RenderRequest contract as the
    Playwright renderer; swap to it in config.py once implemented.
    """

    def setup(self) -> None:
        pass

    def render(self, request: RenderRequest) -> RenderResult:
        raise NotImplementedError(
            "pyrender renderer is a stub. Use RENDERER = 'playwright' in config.py."
        )

    def teardown(self) -> None:
        pass
