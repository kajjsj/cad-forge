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
              └── node_sidecar_renderer.py option (c): Blender headless + Cycles
```

Design rules:

- One-way flow of truth: CAD (exact) → glTF (facets) → screen. The mesh is
  never edited; "change the model" always means re-running the recipe.
- Swapping the renderer is one line in `config.py` (`RENDERER = "playwright"`).
- The scene description (camera, lights, output settings) is plain data shared
  by every renderer and the browser viewer.

## Realism stack

Shared by the browser viewer and the photo booth (`renderers/booth.html`) via
`viewer/stage.js`:

- full PBR materials from the palette (`cad/palette.py`): roughness,
  metalness, procedurally generated wood grain / stucco / concrete texture
  maps, embedded in the glTF;
- HDRI-style environment lighting (PMREM `RoomEnvironment`) + ACES filmic
  tone mapping + PCF soft shadows + SSAO post-processing;
- rounded material transitions in the CAD recipes (`cad/house.py`): wall-edge
  fillets and roof chamfers are recipe parameters, not model edits;
- photoreal option: `RENDERER = "blender"` renders the same glTF + scene
  description through headless Cycles (global illumination, AgX, sun shadows).

Three.js is vendored under `viewer/vendor/` so headless rendering works
offline and deterministically.

## Scope note

The CAD brain builds **exact parametric geometry** (boxes, cylinders, booleans,
fillets — houses, brackets, enclosures). It does not generate organic
artist-sculpted shapes (car bodies, aircraft); such models can only be
imported and displayed, not synthesized.

## Project layout

```
cad-forge/
├── app.py                  CLI: build + view + render
├── config.py               renderer switch + defaults
├── cad/                    parametric builders (CadQuery) → glTF
├── scene/                  scene description (camera, lights, output)
├── renderers/              headless renderers + Renderer protocol
├── viewer/                 Three.js browser display case (+ vendored three.js)
└── output/                 generated models and renders (git-ignored)
```

## Quickstart

```bash
pip install -r requirements.txt
playwright install chromium

python app.py build --preset default            # build house → output/default.glb
python app.py render --preset default           # headless render → output/renders/
python app.py render --renderer blender         # photoreal Cycles render
python app.py view --preset default             # serve interactive viewer
```

## Status

Work in progress — see the open pull requests.
