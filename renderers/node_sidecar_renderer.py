"""Option (c): Blender sidecar — headless Cycles path tracer.

Runs blender_render.py inside a headless Blender process. Same RenderRequest
contract as every other renderer; true photorealism (global illumination,
soft sun shadows, AgX tonemapping, denoising) at minutes-per-frame cost.
Requires the `blender` executable on PATH.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import config
from renderers.base import Renderer, RenderRequest, RenderResult

SCRIPT = Path(__file__).resolve().parent / "blender_render.py"


class BlenderSidecarRenderer(Renderer):
    name = "blender"

    def render(self, request: RenderRequest) -> RenderResult:
        blender = shutil.which("blender")
        if blender is None:
            raise RuntimeError("blender executable not found on PATH")
        request.out_path.parent.mkdir(parents=True, exist_ok=True)

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
            tmp.write(request.scene.to_json().encode())
            scene_json = Path(tmp.name)

        cmd = [
            blender, "--background", "--factory-startup",
            "--python", str(SCRIPT), "--",
            "--model", str(request.model_path.resolve()),
            "--scene", str(scene_json),
            "--out", str(request.out_path),
            "--width", str(request.width),
            "--height", str(request.height),
            "--samples", str(config.BLENDER_SAMPLES),
            "--denoise", "1" if config.BLENDER_DENOISE else "0",
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        finally:
            scene_json.unlink(missing_ok=True)
        if not request.out_path.exists():
            tail = "\n".join((proc.stderr or proc.stdout).splitlines()[-15:])
            raise RuntimeError(
                f"blender render failed (exit {proc.returncode}, no output written):\n{tail}"
            )
        return RenderResult(request.out_path, request.width, request.height, self.name)
