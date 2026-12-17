from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import config
from renderers.base import RenderRequest, RenderResult

WORKER = Path(__file__).resolve().parent / "pyrender_worker.py"


class PyrenderRenderer:
    """Option (b): pure-Python raster rendering via pyrender + trimesh.

    Loads the same glb the booth loads, applies the same palette entries
    (base color, roughness, metalness, emissive, opacity) and the same
    camera math, then rasterizes offscreen — no browser needed. Procedural
    textures (wood/shingles/stucco), trees, fog and tone mapping are
    Playwright/Blender niceties this slot does not attempt; it exists to
    prove the renderer contract with zero browser dependency.

    The GL work runs in a short-lived subprocess (renderers/
    pyrender_worker.py): the parent process is already holding the CadQuery
    build, and software-GL renderers are happier in a fresh process.
    """

    def setup(self) -> None:
        if not WORKER.exists():
            raise SystemExit(f"pyrender worker missing: {WORKER}")

    def render(self, request: RenderRequest) -> RenderResult:
        job_name = f"{time.strftime('%Y%m%d-%H%M%S')}-{request.output}"
        job_dir = config.RENDERS_DIR / job_name
        job_dir.mkdir(parents=True, exist_ok=True)

        payload = request.to_json(str(Path(request.model_path).resolve()))
        payload["job_dir"] = str(job_dir)
        req_json = job_dir / "request.json"
        req_json.write_text(json.dumps(payload))

        proc = subprocess.run(
            [sys.executable, str(WORKER), str(req_json)],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                "pyrender worker failed (exit "
                f"{proc.returncode}):\n{(proc.stderr or proc.stdout or '')[-2000:]}"
            )

        if request.output == "turntable":
            files = sorted(str(p) for p in (job_dir / "frames").glob("frame_*.png"))
            video = self._assemble_video(job_dir)
        else:
            out = job_dir / "render.png"
            files = [str(out)] if out.exists() else []
            video = None
        if not files:
            raise RuntimeError(f"pyrender worker produced no output in {job_dir}")

        metadata = {"renderer": "pyrender", "output": request.output,
                    "width": request.width, "height": request.height}
        if video:
            metadata["video"] = video
        return RenderResult(job_dir=str(job_dir), files=files, metadata=metadata)

    def teardown(self) -> None:
        pass

    def _assemble_video(self, job_dir: Path) -> str | None:
        if not shutil.which("ffmpeg"):
            return None
        out = job_dir / "turntable.mp4"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24",
               "-i", str(job_dir / "frames" / "frame_%04d.png"),
               "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)]
        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError:
            return None
        return str(out)
