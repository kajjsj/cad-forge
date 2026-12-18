# Jarvis + cad-forge — Migration Guide

One brain, one memory. Jarvis keeps its screen; the broken AI-CAD engine is
gone; the cad-forge pipeline builds the models. Nothing here is tied to any
particular design — cabin/villa/etc. are test discs only.

## Final layout (inside the Jarvis project)

```
JarvisProject/
├── GUI.py                  kept (patched: viewport + message box)
├── main.py                 kept
├── voice / brain / ops     kept, untouched
├── Backend/
│   └── cadforge/           ← the whole cad-forge project lives here
│       ├── app.py, bridge.py, history.py, config.py
│       ├── cad/ designs/ scene/ renderers/ qa/ viewer/ textures/ ...
│       └── jarvis_kit/
│           └── cadforge_viewport.py   ← the drop-in widget
└── (old cad_engine.py, viewer.js, viewport_bridge.py, 2.png ... deleted)
```

## Step 1 — delete the old engine

From the Jarvis project root:

```powershell
powershell -ExecutionPolicy Bypass -File Backend\cadforge\jarvis_kit\delete_old_engine.ps1 -WhatIf   # dry run
powershell -ExecutionPolicy Bypass -File Backend\cadforge\jarvis_kit\delete_old_engine.ps1           # delete
```

But run it AFTER step 2 (it refuses to touch `Backend\cadforge`).

## Step 2 — download cad-forge into the Jarvis project

From the Jarvis project root (creates `Backend\cadforge\`):

```powershell
curl.exe -L -o download_cadforge.ps1 "https://raw.githubusercontent.com/kajjsj/cad-forge/vibe/realism-l1-l2-l3-fced22/jarvis_kit/download_cadforge.ps1"
powershell -ExecutionPolicy Bypass -File download_cadforge.ps1
```

## Step 3 — python deps (into the Jarvis venv)

```powershell
pip install "cadquery>=2.4" trimesh numpy
```

playwright only if you want headless photo renders from Jarvis (optional).
Blender only for the photo-real slot (optional).

## Step 4 — patch GUI.py (Models3DScreen)

Replace the old viewport construction (`_LocalViewer3DServer` /
`viewport_bridge` / QWebChannel glue) with the widget:

```python
import os
from Backend.cadforge.jarvis_kit.cadforge_viewport import CadForgeViewport

# inside Models3DScreen.__init__ where the old viewport was added:
self.viewport = CadForgeViewport(
    cadforge_root=os.path.join(BASE_DIR, "Backend", "cadforge"),
    preset="default")
your_layout.addWidget(self.viewport, 1)          # the screen stays where it was

# remove the old [3D] model-list widget entirely; the message box is inside
# the viewport widget now.
```

Then wire the message box to the SAME brain your chat uses (one brain, one
memory — the box is just a shortcut):

```python
self.viewport.message_submitted.connect(self.on_cad_message)

def on_cad_message(self, text: str):
    # forward into the exact handler your chat input uses, for example:
    self.handle_user_message(text)      # <- the same function chat sends to
```

## Step 5 — the brain calls back into the pipeline

Wherever the brain handles a message that turns out to be a 3D request, it
calls one of these (all generic — no design names hardcoded):

```python
vp = self.viewport  # the CadForgeViewport

# 1. Build an existing design (optionally with parameter changes):
entry = vp.build_and_show("cabin", params={"width": 14},
                          note="cabin, 14 wide", inspect=True)
# entry has: id, glb, manifest, verdict (inspector report as plain data).
# Reply in chat with the verdict + part list.

# 2. The user asks for something NEW -> the LLM writes one design disc:
from bridge import new_design, DesignError
try:
    disc = new_design(
        name="treehouse",                       # lowercase/underscore
        params={"width": 4.0, "height": 3.0},
        palette={"walls": {"color": "#7a5a3a", "roughness": 0.8}},
        build_source='''
parts = {}
walls = cq.Workplane("XY").box(p["width"], p["width"], p["height"])
parts["walls"] = walls
roof = cq.Workplane("XY").workplane(offset=p["height"]) \\
    .box(p["width"] + 0.6, p["width"] + 0.6, 0.15)
parts["roof"] = roof
return parts, []
''')
    vp.show_preset("treehouse")   # or vp.build_and_show("treehouse")
except DesignError as e:
    reply(f"could not build that: {e}")
```

Rules the brain must follow for `build_source`: pure geometry code only
(`cq` and `math` are in scope), must `return parts, lights`, and it may not
touch files/network/os — `new_design` rejects blocked code, rejects code that
doesn't compile, and smoke-builds the disc before keeping it. A bad disc is
deleted automatically; nothing broken ever reaches the screen.

# 3. History (the model twin of chat history):
from bridge import history, load_entry
entries = history(20)                 # newest last; each has id/preset/params/note/parent
vp.show_history_entry(entries[-1]["id"])   # load an old model back into the screen

# 4. What designs exist right now (auto-discovered, changes as discs are added):
from bridge import designs
```

## What each toolbar button does

| Button | Effect |
| --- | --- |
| Wireframe | all part materials as wireframe |
| Edges | sharp-edge outlines over the model |
| Ortho | orthographic camera (architectural view) |
| Blueprint | navy background, grid, translucent faces + edges |
| Labels | one floating name tag per part |
| Pause | freezes orbit/animation |
| Explode (slider) | parts slide outward from the model center |
| Snapshot | saves a PNG of the current view |

The same controls are callable from the brain/Qt side via
`vp.toggle("wireframe", True)` or in-page `window.__cadview.set(...)`.

## History storage (the drill-down data)

Every build appends to `Backend/cadforge/output/registry/builds.json`:
id, timestamp, preset, params, glb, manifest (`*.parts.json` next to the glb:
per-part size/center/volume), note, parent (edit chains), inspector verdict.
A Jarvis "Models" tab can simply render this file — same pattern as the chat
history list. `python app.py history` prints it from the CLI.

## Smoke test after migration

```powershell
python Backend\cadforge\app.py build --preset cabin      # glb + parts.json + history entry
python Backend\cadforge\app.py history --limit 3
python Backend\cadforge\app.py inspect --preset cabin
# then launch Jarvis: the 3D screen should show the cabin with all toggles live
```
