from __future__ import annotations

import json
import math
import shutil
import subprocess
import threading
import time
from dataclasses import asdict
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

import config
from renderers.base import RenderRequest, RenderResult

BOOTH_URL = "/render_assets/booth.html"


class PlaywrightRenderer:
    """Option (a): a headless Chromium photo booth running Three.js.

    The renderer serves the project root over a loopback-only HTTP server,
    loads the booth page (Three.js scene: glTF model + lights + camera),
    drives the camera per frame via CDP evaluate, and screenshots the canvas.
    """

    def __init__(self) -> None:
        self._server = None
        self._server_thread = None
        self._pw = None
        self._browser = None

    def setup(self) -> None:
        from playwright.sync_api import sync_playwright, Error as PlaywrightError

        self._pw = sync_playwright().start()
        launch_kwargs = {
            "headless": True,
            "args": [
                "--use-gl=angle",
                "--use-angle=swiftshader",
                "--enable-unsafe-swiftshader",
            ],
        }
        channel = getattr(config, "BROWSER_CHANNEL", None)
        if channel:
            launch_kwargs["channel"] = channel
        try:
            self._browser = self._pw.chromium.launch(**launch_kwargs)
        except PlaywrightError as e:
            if channel and ("executable" in str(e).lower() or "not found" in str(e).lower()):
                raise SystemExit(
                    f"BROWSER_CHANNEL = {channel!r} in config.py, but that browser was not found. "
                    f"Install Google {channel.capitalize()}, or set BROWSER_CHANNEL = None "
                    "in config.py and run: playwright install chromium"
                ) from e
            raise
        self._start_server()

    def render(self, request: RenderRequest) -> RenderResult:
        page = self._browser.new_page(viewport={"width": request.width, "height": request.height})
        js_errors: list = []
        page.on("pageerror", lambda e: js_errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: js_errors.append(f"console.{m.type}: {m.text}")
                if m.type == "error" else None)
        job_name = f"{time.strftime('%Y%m%d-%H%M%S')}-{request.output}"
        job_dir = config.RENDERS_DIR / job_name
        job_dir.mkdir(parents=True, exist_ok=True)

        try:
            req_json = job_dir / "request.json"
            model_url = "/" + Path(request.model_path).resolve().relative_to(config.PROJECT_ROOT).as_posix()
            req_json.write_text(json.dumps(request.to_json(model_url)))

            page.goto(f"http://127.0.0.1:{self._port}{BOOTH_URL}?job=/output/renders/{job_name}")
            try:
                page.wait_for_function("window.__booth && window.__booth.ready === true", timeout=30000)
            except PlaywrightError:
                raise RuntimeError(
                    "Booth page did not become ready in 30s. JavaScript errors seen:\n"
                    + ("\n".join(js_errors) if js_errors else "(none captured — the page may have "
                       "failed before scripts ran; try updating your browser or setting "
                       "BROWSER_CHANNEL = None in config.py to use the bundled Chromium)")
                ) from None

            files = []
            if request.output in ("turntable", "animation"):
                files = self._render_turntable(page, request, job_dir)
                video = self._assemble_video(job_dir, request.output)
            else:
                files = self._render_still(page, request, job_dir)
                video = None
        finally:
            page.close()

        metadata = {"renderer": "playwright", "output": request.output, "width": request.width,
                    "height": request.height}
        if video:
            metadata["video"] = video
        return RenderResult(job_dir=str(job_dir), files=files, metadata=metadata)

    def teardown(self) -> None:
        if self._browser:
            self._browser.close()
            self._browser = None
        if self._pw:
            self._pw.stop()
            self._pw = None
        if self._server:
            self._server.shutdown()
            self._server = None

    def _render_still(self, page, request: RenderRequest, job_dir: Path) -> list:
        c = request.camera
        page.evaluate(
            "pose => window.__booth.setCamera(pose.azimuth_deg, pose.elevation_deg, pose.distance_factor)",
            asdict(c),
        )
        out = job_dir / "render.png"
        page.screenshot(path=str(out))
        return [str(out)]

    def _render_turntable(self, page, request: RenderRequest, job_dir: Path) -> list:
        frames_dir = job_dir / "frames"
        frames_dir.mkdir(exist_ok=True)
        animated = bool(request.environment.get("animation"))
        files = []
        for i in range(request.frames):
            if animated:
                page.evaluate("i => window.__booth.setFrame(i)", i)
            else:
                az = 360.0 * i / request.frames
                page.evaluate(
                    "p => window.__booth.setCamera(p.az, p.el, p.dist)",
                    {"az": az, "el": request.camera.elevation_deg, "dist": request.camera.distance_factor},
                )
            out = frames_dir / f"frame_{i:04d}.png"
            page.screenshot(path=str(out))
            files.append(str(out))
        return files

    def _assemble_video(self, job_dir: Path, name: str = "turntable") -> str | None:
        if not shutil.which("ffmpeg"):
            return None
        out = job_dir / f"{name}.mp4"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24",
               "-i", str(job_dir / "frames" / "frame_%04d.png"),
               "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)]
        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError:
            return None
        return str(out)

    def _start_server(self) -> None:
        handler = partial(SimpleHTTPRequestHandler, directory=str(config.PROJECT_ROOT))
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self._port = self._server.server_address[1]
        self._server_thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._server_thread.start()
