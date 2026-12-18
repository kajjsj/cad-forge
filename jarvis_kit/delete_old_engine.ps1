# Removes the broken JARVIS AI-CAD engine files, wherever they sit in the
# Jarvis project. It searches by filename, so exact folder layout does not
# matter. It NEVER touches Backend\cadforge (the new pipeline) and never
# deletes anything else. GUI.py, main.py, voice, brain, library: untouched.
#
# Dry run first (recommended):   powershell -File delete_old_engine.ps1 -WhatIf
# Actually delete:               powershell -File delete_old_engine.ps1

param([switch]$WhatIf)

$names = @(
  "cad_schema_math.py",
  "cad_engine.py",
  "cad_orchestrator.py",
  "cad_subagents.py",
  "cad_kernel_worker.py",
  "cad_mesh_builder.py",
  "cad_loft_builders.py",
  "blender_3d_builder.py",
  "blender_bridge.py",
  "viewport_bridge.py",
  "cad_pipeline.py",
  "viewer.js",
  "2.png"
)

$protected = (Resolve-Path ".").Path -replace "\\", "/"
$hits = 0
foreach ($n in $names) {
  Get-ChildItem -Path . -Recurse -Filter $n -File -ErrorAction SilentlyContinue |
    Where-Object {
      $p = $_.FullName -replace "\\", "/"
      $p -notmatch "/Backend/cadforge/" -and
      $p -notmatch "/site-packages/" -and
      $p -notmatch "/\.venv/" -and
      $p -notmatch "/node_modules/"
    } |
    ForEach-Object {
      $hits++
      Write-Host "removing $($_.FullName)" -ForegroundColor Yellow
      Remove-Item $_.FullName -Force -WhatIf:$WhatIf
    }
}
Write-Host "$hits file(s) matched. $(if ($WhatIf) { 'DRY RUN - nothing deleted. Re-run without -WhatIf to delete.' } else { 'Done.' })"
