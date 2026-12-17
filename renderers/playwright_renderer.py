"""Option (a): Playwright + Chromium + the shared Three.js stage, headless.

Serves the repo root on a loopback-only HTTP port (module imports and glTF
fetches need http://), loads renderers/booth.html with the model + scene
description, and screenshots the canvas once the GPU frame is complete.
"""

from __future__ import annotations

import functools
import http.server
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

import config
from renderers.base import Renderer, RenderRequest, RenderResult

REPO_ROOT = Path(__file__).resolve().parent.parent


@functools.lru_cache(maxsize=1)
def _server() -> tuple:
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(REPO_ROOT)
    )
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, httpd.server_address[1]


class PlaywrightRenderer(Renderer):
    name = "playwright"

    def render(self, request: RenderRequest) -> RenderResult:
        httpd, port = _server()
        request.out_path.parent.mkdir(parents=True, exist_ok=True)

        def rel(path: Path) -> str:
            p = Path(path).resolve()
            try:
                return "/" + p.relative_to(REPO_ROOT).as_posix()
            except ValueError:
                raise RuntimeError(f"path {p} is outside the served root {REPO_ROOT}")

        url = (
            f"http://127.0.0.1:{port}/renderers/booth.html"
            f"?model={rel(request.model_path)}"
            f"&scene={rel(request.scene_json_path)}"
            f"&width={request.width}&height={request.height}"
        )

        with sync_playwright() as p:
            browser = p.chromium.launch(args=config.PLAYWRIGHT_HEADLESS_ARGS)
            page = browser.new_page(
                viewport={"width": request.width, "height": request.height}
            )
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            try:
                page.goto(url)
                page.wait_for_function("window.__RENDER_DONE !== undefined", timeout=120_000)
                done = page.evaluate("window.__RENDER_DONE")
                if errors or not done.get("ok"):
                    raise RuntimeError(
                        "booth render failed: "
                        + (errors[0] if errors else done.get("error", "unknown"))
                    )
                page.locator("canvas").screenshot(path=str(request.out_path))
            finally:
                browser.close()
            return RenderResult(request.out_path, request.width, request.height, self.name)
