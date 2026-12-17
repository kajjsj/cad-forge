# cad-forge

Parametric 3D modeling pipeline: **Python → CAD kernel → glTF → Three.js**.

Build precise, parametric models (houses, mechanical parts) with an exact-math
CAD kernel, display them interactively in the browser, and render them
headlessly (PNG / turntable video) — with a swappable renderer so the
rendering backend can be changed without touching application code.

## Architecture

```
Python app (the boss, app.py)
        │  BuilderRequest ─▶ BuilderResult
        ▼
cad/  OpenCascade via CadQuery (the brain: exact B-REP, CSG booleans)
        │  exports one standard geometry format: glTF
        ▼
scene/  shared stage description (model + camera + lights as data)
        │
        ├── viewer/index.html  ── Three.js display case (interactive, browser)
        └── renderers/          photo booth (headless, swappable)
              ├── base.py                  the order form (Renderer protocol)
              ├── playwright_renderer.py   option (a): Playwright + Chromium + Three.js
              ├── pyrender_renderer.py     option (b): stub
              └── node_sidecar_renderer.py option (c): stub
```

Design rules:

- One-way flow of truth: CAD (exact) → glTF (facets) → screen. The mesh is
  never edited; "change the model" always means re-running the recipe.
- The model exports as **named parts** (`walls`, `roof`, `door`, `glass`,
  `chimney`); colors live in the scene description (`scene/scene_builder.py`
  palettes), not in the CAD recipe — the brain builds, the scene dresses.
- Swapping the renderer is one line in `config.py` (`RENDERER = "playwright"`);
  the photo booth uses your installed Chrome via `BROWSER_CHANNEL = "chrome"`
  (set to `None` to use Playwright's bundled Chromium instead).
- The scene description (camera, lights, materials, output settings) is plain
  data shared by every renderer and the browser viewer.

## Scope note

The CAD brain builds **exact parametric geometry** (boxes, cylinders, booleans,
fillets — houses, brackets, enclosures). It does not generate organic
artist-sculpted shapes (car bodies, aircraft); such models can only be
imported and displayed, not synthesized.

## Project layout

```
cad-forge/
├── app.py                  CLI: build + view + render
├── config.py               renderer/browser switches + defaults
├── designs/                💿 the CD slot: one file per design
│   ├── __init__.py         auto-discovers designs; build_model lives here
│   ├── default.py          gable house (params + palette + camera + build)
│   ├── cabin.py            wood cabin
│   └── modern.py           two-story cantilever house
├── cad/shapes.py           shared exact-geometry recipes (gable, modern)
├── scene/                  scene description (camera, lights, palette)
├── renderers/              headless renderers + Renderer protocol
├── viewer/                 Three.js browser display case
└── output/                 generated models and renders (git-ignored)
```

**Adding a design = adding one file to `designs/`** (params, palette, camera,
a `build(p)` function) — the player auto-discovers it and `--preset <name>`
just works. No existing file changes.

## Quickstart

```bash
pip install -r requirements.txt
playwright install chromium

python app.py build --preset default            # play a design → output/models/house.glb
python app.py render --preset default           # headless render → output/renders/
python app.py view --preset default             # serve interactive viewer
```

The interactive viewer has a **Cutaway** slider — slide it to slice the house
open (clipping plane) and look inside the rooms, which are lit by warm
interior lights. Interior layout is parametric: `--param partitions=2` adds
more rooms, `--param windows_sides=2` widens the side windows.

## Status

Work in progress — see the open pull requests.
