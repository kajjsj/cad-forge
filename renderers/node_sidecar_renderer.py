from __future__ import annotations

from renderers.base import RenderRequest, RenderResult


class NodeSidecarRenderer:
    """Option (c): a thin Node.js process rendering with Three.js offscreen.

    Not implemented yet. Accepts the same RenderRequest contract as the
    Playwright renderer; swap to it in config.py once implemented.
    """

    def setup(self) -> None:
        pass

    def render(self, request: RenderRequest) -> RenderResult:
        raise NotImplementedError(
            "node sidecar renderer is a stub. Use RENDERER = 'playwright' in config.py."
        )

    def teardown(self) -> None:
        pass
