"""Drop-in 3D viewport for the Jarvis Models3DScreen.

Replaces the old viewport (viewer.js + viewport_bridge) with the cad-forge
viewer, keeps the toolbar (Wireframe, Edges, Ortho, Blueprint, Labels, Pause,
Explode, Snapshot), and replaces the old [3D] model list at the bottom with a
send-message box that forwards into the SAME Jarvis brain (one brain, one
memory).

Usage inside GUI.py's Models3DScreen:

    from Backend.cadforge.jarvis_kit.cadforge_viewport import CadForgeViewport

    self.viewport = CadForgeViewport(
        cadforge_root=os.path.join(BASE_DIR, "Backend", "cadforge"))
    layout.addWidget(self.viewport, 1)
    self.viewport.message_submitted.connect(self.on_cad_message)   # -> brain
    self.viewport.build_and_show("cabin")                          # first model

    def on_cad_message(self, text):
        # forward into the same handler your chat box uses, e.g.:
        self.handle_user_message(text)

The widget never talks to an LLM itself; the brain decides what to build and
calls build_and_show() back.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import urllib.parse
from functools import partial
from http.server import ThreadingHTTPServer

from PyQt5.QtCore import Qt, QUrl, pyqtSignal
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QSlider, QVBoxLayout, QWidget)

_TOGGLES = ["wireframe", "edges", "ortho", "blueprint", "labels", "pause"]
_BUTTONS = {"wireframe": "Wireframe", "edges": "Edges", "ortho": "Ortho",
            "blueprint": "Blueprint", "labels": "Labels", "pause": "Pause"}


class _ViewerServer:
    """Serves the cad-forge folder (viewer + models + scene JSON) on loopback."""

    def __init__(self, cadforge_root: str, port: int = 0):
        sys.path.insert(0, cadforge_root)
        os.chdir(cadforge_root)
        from viewer.server import ViewingHandler

        self.server = ThreadingHTTPServer(
            ("127.0.0.1", port), partial(ViewingHandler, directory=cadforge_root))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       daemon=True)
        self.thread.start()


class CadForgeViewport(QWidget):
    message_submitted = pyqtSignal(str)

    def __init__(self, cadforge_root: str, preset: str = "default",
                 parent=None):
        super().__init__(parent)
        self.cadforge_root = os.path.abspath(cadforge_root)
        self.preset = preset
        self._loaded = False
        self._server = _ViewerServer(self.cadforge_root)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(4)
        self._buttons = {}
        for name in _TOGGLES:
            btn = QPushButton(_BUTTONS[name])
            btn.setCheckable(True)
            btn.clicked.connect(lambda _=False, n=name: self.toggle(n))
            self._buttons[name] = btn
            toolbar.addWidget(btn)
        toolbar.addWidget(QLabel("Explode:"))
        self._explode = QSlider(Qt.Horizontal)
        self._explode.setRange(0, 100)
        self._explode.setMaximumWidth(140)
        self._explode.valueChanged.connect(
            lambda v: self._run(f"window.__cadview && window.__cadview.explode({v / 100.0})"))
        toolbar.addWidget(self._explode)
        snap = QPushButton("Snapshot")
        snap.clicked.connect(lambda: self._run("window.__cadview && window.__cadview.snapshot()"))
        toolbar.addWidget(snap)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)

        self.web = QWebEngineView(self)
        self.web.loadFinished.connect(self._on_load_finished)
        layout.addWidget(self.web, 1)

        row = QHBoxLayout()
        self.input = QLineEdit(self)
        self.input.setPlaceholderText(
            "Ask for a model or a change, e.g. 'build a cabin 14 wide with a steeper roof'")
        self.input.returnPressed.connect(self._send)
        send = QPushButton("Send")
        send.clicked.connect(self._send)
        row.addWidget(self.input, 1)
        row.addWidget(send)
        layout.addLayout(row)

        self.show_preset(preset)

    # ---- public API (for the brain / GUI) ------------------------------
    def show_preset(self, preset: str) -> None:
        """Load the last-built glb of a design (build happens elsewhere)."""
        self.preset = preset
        url = (f"http://127.0.0.1:{self._server.port}"
               f"/viewer/index.html?scene=/output/scene.json"
               f"&preset={urllib.parse.quote(preset)}")
        self.web.load(QUrl(url))

    def show_scene(self, scene_url: str, preset: str) -> None:
        """Load a scene JSON written by scene_builder (after any build)."""
        self.preset = preset
        url = (f"http://127.0.0.1:{self._server.port}/viewer/index.html"
               f"?scene={urllib.parse.quote(scene_url)}"
               f"&preset={urllib.parse.quote(preset)}")
        self.web.load(QUrl(url))

    def build_and_show(self, preset: str, params: dict | None = None,
                       note: str | None = None, parent: str | None = None,
                       inspect: bool = True) -> dict:
        """Full loop: build -> inspect -> record history -> show. Returns the
        history entry, so the brain can quote the id and inspector verdict."""
        from designs import build_model
        from scene.scene_builder import write_scene_file
        import history as reg

        built = build_model(preset, params)
        verdict = None
        if inspect:
            from bridge import run_inspect
            verdict = run_inspect(preset, built.params)
        entry = reg.record(preset, built.params, built.glb_path,
                           built.manifest_path, note=note, parent=parent,
                           verdict=verdict)
        scene_path, scene_url = write_scene_file(built.glb_path, preset,
                                                 built.interior_lights)
        self.show_scene(scene_url, preset)
        return entry

    def show_history_entry(self, entry_id: str) -> bool:
        """Load a previous build from the model history registry."""
        import history as reg

        entry = reg.find(entry_id)
        if not entry:
            return False
        rel = os.path.relpath(entry["glb"], self.cadforge_root)
        rel = rel.replace(os.sep, "/")
        self.preset = entry.get("preset", self.preset)
        url = (f"http://127.0.0.1:{self._server.port}/viewer/index.html"
               f"?model=/{urllib.parse.quote(rel)}&preset={self.preset}")
        self.web.load(QUrl(url))
        return True

    def toggle(self, name: str, on: bool | None = None) -> None:
        btn = self._buttons.get(name)
        if on is None and btn is not None:
            on = btn.isChecked()
        if btn is not None:
            btn.setChecked(bool(on))
        self._run(f"window.__cadview && window.__cadview.set({json.dumps(name)},"
                  f"{'true' if on else 'false'})")

    # ---- internals ------------------------------------------------------
    def _send(self) -> None:
        text = self.input.text().strip()
        if text:
            self.message_submitted.emit(text)
            self.input.clear()

    def _on_load_finished(self, ok: bool) -> None:
        self._loaded = bool(ok)

    def _run(self, js: str) -> None:
        if self._loaded:
            self.web.page().runJavaScript(js)
