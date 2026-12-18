"""Loopback API for the interactive viewer (Room H): design metadata and
live parametric rebuilds. Static files are served as usual; the two JSON
endpoints only read designs/ and write into output/models/. Generic by
construction — sliders come from whatever parameters a design declares.
"""
from __future__ import annotations

import json
import os
import tempfile
import urllib.parse
from http.server import SimpleHTTPRequestHandler

import config


def param_meta(params: dict) -> dict:
    """Slider metadata derived from the design's own declared defaults."""
    meta = {}
    for name, value in params.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            meta[name] = {"type": "text", "default": str(value)}
            continue
        default = float(value)
        lo, hi = sorted((default / 2.0, default * 2.0))
        if default == 0.0:
            lo, hi = -10.0, 10.0
        meta[name] = {"type": "number", "default": default,
                      "min": lo, "max": hi, "step": (hi - lo) / 200.0}
    return meta


def coerce_params(overrides: dict, params: dict) -> dict:
    """Validate overrides against a design's params, preserving value types."""
    out = {}
    for key, value in (overrides or {}).items():
        if key not in params:
            raise KeyError(f"unknown param {key!r}")
        default = params[key]
        if isinstance(default, bool):
            out[key] = bool(value)
        elif isinstance(default, (int, float)):
            out[key] = type(default)(float(value))
        else:
            out[key] = str(value)
    return out


class ViewingHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args) -> None:
        pass

    def send_json(self, obj, status: int = 200) -> None:
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/design":
            super().do_GET()
            return
        from designs import get
        query = urllib.parse.parse_qs(parsed.query)
        try:
            design = get(query.get("preset", ["default"])[0])
        except SystemExit:
            self.send_json({"error": "unknown preset"}, 404)
            return
        self.send_json({
            "preset": query.get("preset", ["default"])[0],
            "params": param_meta(dict(design.PARAMS)),
        })

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/build":
            self.send_json({"error": "unknown endpoint"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            self.send_json({"error": "invalid JSON body"}, 400)
            return
        from designs import get
        try:
            design = get(body.get("preset", "default"))
            overrides = coerce_params(body.get("params") or {},
                                      dict(design.PARAMS))
        except KeyError as e:
            self.send_json({"error": str(e)}, 400)
            return
        params = dict(design.PARAMS)
        params.update(overrides)
        parts, interior_lights = design.build(params)
        from cad.shapes import export_gltf
        from scene.scene_builder import default_scene
        final = config.MODELS_DIR / f"viewer_{body.get('preset', 'default')}.glb"
        final.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(suffix=".glb", dir=str(final.parent))
        os.close(fd)
        try:
            export_gltf(parts, tmp)
            os.replace(tmp, final)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        scene = default_scene(str(final), body.get("preset", "default"),
                              interior_lights)
        self.send_json({"model_url": scene["model_url"], "scene": scene})
