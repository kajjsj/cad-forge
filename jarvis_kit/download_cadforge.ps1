# Downloads the whole cad-forge project from the branch, rooted at -Root
# (default: Backend\cadforge). Run from the folder that should CONTAIN -Root:
#   powershell -ExecutionPolicy Bypass -File download_cadforge.ps1
#   powershell -ExecutionPolicy Bypass -File download_cadforge.ps1 -Root "."        (fill the current folder)
#   powershell -ExecutionPolicy Bypass -File download_cadforge.ps1 -Root "Backend\tools"
# Re-run any time to refresh files; it never deletes anything.

param([string]$Root = "Backend\cadforge")

$Branch = "vibe/realism-l1-l2-l3-fced22"
$Base   = "https://raw.githubusercontent.com/kajjsj/cad-forge/$Branch"

$files = @(
  "app.py","config.py","bridge.py","history.py","README.md","requirements.txt",".gitignore",
  "anim/__init__.py","anim/timeline.py",
  "cad/__init__.py","cad/shapes.py","cad/manifest.py",
  "designs/__init__.py","designs/barn.py","designs/cabin.py","designs/chapel.py",
  "designs/default.py","designs/jet.py","designs/modern.py","designs/villa.py",
  "interop/__init__.py","interop/bom.py","interop/ifc.py","interop/plan.py","interop/step.py",
  "qa/__init__.py","qa/code.py","qa/inspect.py",
  "render_assets/booth.html",
  "renderers/__init__.py","renderers/base.py","renderers/blender_renderer.py",
  "renderers/node_sidecar_renderer.py","renderers/playwright_renderer.py",
  "renderers/pyrender_renderer.py","renderers/pyrender_worker.py",
  "scene/__init__.py","scene/scene_builder.py",
  "sim/__init__.py","sim/climate.py","sim/sunpos.py","sim/sunstudy.py",
  "tests/__init__.py","tests/test_anim.py","tests/test_builders.py","tests/test_code.py",
  "tests/test_history_bridge.py","tests/test_inspector.py","tests/test_interop.py",
  "tests/test_sim.py","tests/test_viewer_server.py",
  "textures/brick.png","textures/brick_n.png","textures/concrete.png","textures/concrete_n.png",
  "textures/env.hdr","textures/shingles.png","textures/shingles_n.png",
  "textures/stucco.png","textures/stucco_n.png","textures/wood.png","textures/wood_n.png",
  "tools/make_env_hdr.py","tools/make_textures.py",
  "viewer/ar.html","viewer/index.html","viewer/server.py",
  "viewer/vendor/three.module.min.js",
  "viewer/vendor/addons/controls/OrbitControls.js",
  "viewer/vendor/addons/environments/RoomEnvironment.js",
  "viewer/vendor/addons/loaders/GLTFLoader.js",
  "viewer/vendor/addons/loaders/RGBELoader.js",
  "viewer/vendor/addons/math/SimplexNoise.js",
  "viewer/vendor/addons/postprocessing/EffectComposer.js",
  "viewer/vendor/addons/postprocessing/MaskPass.js",
  "viewer/vendor/addons/postprocessing/OutputPass.js",
  "viewer/vendor/addons/postprocessing/Pass.js",
  "viewer/vendor/addons/postprocessing/RenderPass.js",
  "viewer/vendor/addons/postprocessing/SSAOPass.js",
  "viewer/vendor/addons/postprocessing/ShaderPass.js",
  "viewer/vendor/addons/shaders/CopyShader.js",
  "viewer/vendor/addons/shaders/OutputShader.js",
  "viewer/vendor/addons/shaders/SSAOShader.js",
  "viewer/vendor/addons/utils/BufferGeometryUtils.js",
  "jarvis_kit/cadforge_viewport.py",
  "jarvis_kit/delete_old_engine.ps1",
  "jarvis_kit/INTEGRATE.md"
)

$ok = 0; $fail = 0
foreach ($f in $files) {
  $dest = Join-Path $Root ($f -replace "/", "\")
  $dir  = Split-Path $dest -Parent
  if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
  curl.exe -sS -L -o $dest "$Base/$f"
  if ($LASTEXITCODE -eq 0 -and (Test-Path $dest)) { $ok++ }
  else { $fail++; Write-Host "FAILED: $f" -ForegroundColor Red }
}
Write-Host "downloaded $ok files, $fail failed -> $Root"
if ($fail -gt 0) { exit 1 }
