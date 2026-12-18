# cad-forge

Parametric 3D modeling pipeline: **Python → CAD kernel → glTF → Three.js**.

Build precise, parametric models (houses, mechanical parts) with an exact-math
CAD kernel, display them interactively in the browser, and render them
headlessly (PNG / turntable video) — with a swappable renderer so the
rendering backend can be changed without touching application code.

## Architecture

```
Python app (the boss, app.py)  ← CLI flags / --preset --param
        │  design name + recipe parameters
        ▼
designs/  the CD slot — one file per design (PARAMS + PALETTE + CAMERA + build),
        │  auto-discovered; adding a design = adding one file
        ▼
cad/shapes.py  the brain (exact B-REP, CSG booleans via CadQuery/OpenCascade)
        │  GableBuilder · ModernBuilder · shared export_gltf() → .glb (Y-up)
        ▼
scene/scene_builder.py  the stage description (data only: camera, lights,
        │  ground, environment — palettes/cameras read from the design)
        │
        ├── viewer/index.html  Three.js display case (interactive, browser)
        └── renderers/         photo booth (headless, swappable)
              ├── base.py                  the order form (Renderer protocol)
              ├── playwright_renderer.py   option (a): Playwright + Chromium + Three.js
              ├── pyrender_renderer.py     option (b): pyrender + trimesh (no browser)
              ├── node_sidecar_renderer.py option (c): stub (needs native headless-gl)
              └── blender_renderer.py      option (d): Blender + Cycles path tracer
```

Design rules:

- One-way flow of truth: CAD (exact) → glTF (facets) → screen. The mesh is
  never edited; "change the model" always means re-running the recipe.
- Swapping the renderer is one line in `config.py` (`RENDERER = "playwright"`).
- The scene description (camera, lights, output settings) is plain data shared
  by every renderer and the browser viewer.

## Scope note

The CAD brain builds **exact parametric geometry** (boxes, cylinders, booleans,
fillets — houses, brackets, enclosures). It does not generate organic
artist-sculpted shapes (car bodies, aircraft); such models can only be
imported and displayed, not synthesized.

## Project layout

```
cad-forge/
├── app.py                  CLI: build + render + view
├── config.py               renderer switch + defaults
├── designs/                one file per design (params + palette + camera + build)
├── cad/                    parametric builders (CadQuery) → glTF
├── scene/                  scene description (camera, lights, output)
├── renderers/              headless renderers + Renderer protocol
├── render_assets/booth.html  headless Three.js photo booth page
├── viewer/                 Three.js browser display case (+ vendored three.js)
└── output/                 generated models and renders (git-ignored)
```

## Quickstart

```bash
pip install -r requirements.txt
playwright install chromium

python app.py build --preset default            # build house → output/models/house.glb
python app.py render --preset default           # headless render → output/renders/
python app.py view --preset default             # serve interactive viewer
```

Optional photo-real renderer (Level 3): install [Blender](https://www.blender.org)
4.x and make sure `blender` is on PATH, then:

```bash
python app.py render --preset default --renderer blender
```

Optional browser-free renderer: `pip install pyrender PyOpenGL`, then
`python app.py render --preset default --renderer pyrender`. Flat PBR colors
only (no procedural textures/trees/fog). On headless Linux it needs a software
GL backend (`sudo apt install libosmesa6`, `pip install PyOpenGL==3.1.6`);
the renderer probes for one automatically.

## Realism ladder

- **Level 1 — materials & lighting** (no new deps): palettes carry full PBR
  (`roughness`, `metalness`, procedural `texture`: wood / stucco / shingles /
  concrete, plus `bump`); the viewer and booth use equirect sky IBL
  (PMREM environment), ACES tone mapping, soft shadows and SSAO. Box-projected
  UVs are generated in the browser when the glTF has none, so textures work on
  any B-REP export.
- **Level 2 — geometry polish**: `corner_fillet` param rounds the vertical
  wall corners in the recipes (fails soft per edge).
- **Level 3 — photoreal**: `blender_renderer.py` renders the same
  RenderRequest with Cycles (global illumination, denoising, AgX, procedural
  material nodes, stills or turntable). Slow but photoreal.

Per-design tuning knobs (in any `designs/*.py` PALETTE): `roughness`,
`metalness`, `texture` (`wood` | `stucco` | `shingles` | `concrete`), `bump`,
`tex_scale`, `opacity`; environment: `env_intensity`, `exposure`, `ssao`,
`trees`, `sky_top`, `sky_bottom`, `grass`.

## Viewing modes (viewer toolbar)

Wireframe, Edges, Ortho, Blueprint, Labels, Pause, Explode (slider) and
Snapshot work in the interactive viewer; they drive the model generically
from its named parts. The page also exposes a small API —
`window.__cadview.set(name, on) / explode(t) / snapshot() / parts() /
select(name)` — so an embedding app (e.g. a Qt screen) can drive the same
toggles. Blueprint mode is non-destructive: it swaps materials for a flat
blue style plus edges and a grid, and restores on toggle-off.

## Embedding (Jarvis kit)

`jarvis_kit/` holds a drop-in Qt viewport widget (`cadforge_viewport.py`) that
wraps the viewer with the same toolbar plus a send-message box, a script to
delete the old engine files (`delete_old_engine.ps1`), a full download script
(`download_cadforge.ps1`) and `INTEGRATE.md` with the GUI wiring steps.
Every build also writes `*.parts.json` (per-part size/volume manifest) and
appends to `output/registry/builds.json` (`python app.py history`) — the
model-history twin of chat history. `bridge.py` is the brain-facing API:
list designs, build + inspect + record, and `new_design()` which validates
and smoke-builds an LLM-authored design disc before keeping it.

## Status

Work in progress — see the open pull requests.
