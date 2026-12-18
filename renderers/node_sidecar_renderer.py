from __future__ import annotations

from renderers.base import RenderRequest, RenderResult


class NodeSidecarRenderer:
    """Option (c): a thin Node.js process rendering with Three.js offscreen.

    Deliberately still a stub. A real implementation needs Three.js plus a
    headless WebGL context in Node (`npm i three gl`), and `gl` is a native
    module that frequently fails to build (node-gyp toolchain required,
    especially on Windows). The need it filled — browser-free raster renders —
    is covered by the pyrender slot, and photoreal renders by the Blender
    slot; both speak the same RenderRequest contract. Swap to the others via
    RENDERER in config.py.
    """

    def setup(self) -> None:
        pass

    def render(self, request: RenderRequest) -> RenderResult:
        raise NotImplementedError(
            "node sidecar renderer is a stub. Use RENDERER = 'playwright' in config.py."
        )

    def teardown(self) -> None:
        pass
