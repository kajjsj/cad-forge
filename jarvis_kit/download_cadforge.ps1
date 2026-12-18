# Jarvis installer — one command, everything in the right place.
# Installs: (1) the carved-out 3D viewer, (2) the model-history backend
# (registry + workshop + bootstrap + GUI.py) with automatic backups.
#
#   powershell -ExecutionPolicy Bypass -File .\download_cadforge.ps1
#   powershell -ExecutionPolicy Bypass -File .\download_cadforge.ps1 -Root "F:\New folder (17)"
#
param(
    [string]$Root = (Get-Location).Path,
    [string]$Branch = "vibe/jarvis-kit-d30aa2"
)

$ErrorActionPreference = 'Stop'
$base = "https://raw.githubusercontent.com/kajjsj/cad-forge/$Branch/jarvis_kit"
$dest = Join-Path $Root "Frontend\Assets\viewer3d"

Write-Host "==> Jarvis installer (viewer3d + model history)"
Write-Host "    Target: $Root"

if (-not (Test-Path (Join-Path $Root "Frontend"))) {
    Write-Warning "'Frontend' not found under $Root - is that the right Jarvis folder?"
    $answer = Read-Host "Install there anyway? (y/N)"
    if ($answer -ne 'y') { Write-Host "Aborted."; exit 1 }
}

$backupDir = Join-Path $Root ("Backups\kit_" + (Get-Date -Format "yyyyMMdd_HHmmss"))

function Fetch-Zip([string]$name) {
    $zip = Join-Path $env:TEMP $name
    $tmp = Join-Path $env:TEMP ($name -replace '\.zip$', '_extract')
    Write-Host "==> Downloading $name ..."
    curl.exe -sS -L -o $zip "$base/$name"
    if (-not (Test-Path $zip)) { throw "Download failed: $base/$name" }
    if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
    Expand-Archive -Path $zip -DestinationPath $tmp
    return $tmp
}

# ---------- Part 1: viewer3d ----------
$tmpViewer = Fetch-Zip "viewer3d_kit.zip"
Write-Host "==> Removing old viewer files (old addons\ and three.min.js)..."
if (Test-Path (Join-Path $dest "addons")) { Remove-Item (Join-Path $dest "addons") -Recurse -Force }
if (Test-Path (Join-Path $dest "three.min.js")) { Remove-Item (Join-Path $dest "three.min.js") -Force }
Write-Host "==> Installing viewer3d..."
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item (Join-Path $tmpViewer "*") $dest -Recurse -Force

# ---------- Part 2: model-history backend ----------
$tmpCore = Fetch-Zip "jarvis_core_kit.zip"
Write-Host "==> Backing up files that will be replaced -> $backupDir"
$coreFiles = @("Frontend\GUI.py", "Backend\Core\bootstrap.py", "Backend\Core\brain_adapter.py", "Backend\Core\voice_bridge.py", "Backend\Core\runtime.py", "Backend\Tools\workshop.py", "Backend\Tools\recipe_writer.py", "Backend\Tools\cad\shapes.py", "Backend\Tools\designs\default.py", "Backend\Tools\designs\cabin.py", "Backend\Tools\designs\barn.py", "Backend\Tools\designs\chapel.py", "Backend\Tools\designs\modern.py", "Backend\Tools\designs\jet.py", "Backend\Tools\designs\bus.py", "Backend\Tools\scene\scene_builder.py", "Frontend\HTML\index.html", "Frontend\HTML\script.js", "Frontend\HTML\style.css")
foreach ($rel in $coreFiles) {
    $src = Join-Path $Root $rel
    if (Test-Path $src) {
        $bak = Join-Path $backupDir $rel
        New-Item -ItemType Directory -Force -Path (Split-Path $bak) | Out-Null
        Copy-Item $src $bak -Force
    }
}
Write-Host "==> Removing old classic-engine files (backed up first)..."
foreach ($rel in @("Backend\Tools\cad_engine.py", "Backend\Tools\blender_bridge.py", "Backend\Tools\blender_3d_builder.py")) {
    $p = Join-Path $Root $rel
    if (Test-Path $p) {
        $bak = Join-Path $backupDir $rel
        New-Item -ItemType Directory -Force -Path (Split-Path $bak) | Out-Null
        Copy-Item $p $bak -Force
        Remove-Item $p -Force
    }
}
Write-Host "==> Installing model-history backend..."
Copy-Item (Join-Path $tmpCore "*") $Root -Recurse -Force

# ---------- Verify ----------
$checks = @(
    "Frontend\Assets\viewer3d\index.html",
    "Frontend\Assets\viewer3d\viewer.js",
    "Frontend\Assets\viewer3d\vendor\three.module.min.js",
    "Frontend\Assets\viewer3d\vendor\es-module-shims.js",
    "Frontend\Assets\viewer3d\vendor\addons\loaders\STLLoader.js",
    "Frontend\GUI.py",
    "Backend\Core\model_registry.py",
    "Backend\Core\brain_adapter.py",
    "Backend\Core\voice_bridge.py",
    "Backend\Core\runtime.py",
    "Backend\Core\bootstrap.py",
    "Backend\Tools\workshop.py",
    "Backend\Tools\recipe_writer.py",
    "Backend\Tools\cad\shapes.py",
    "Backend\Tools\designs\bus.py",
    "Backend\Tools\scene\scene_builder.py"
)
$missing = @($checks | Where-Object { -not (Test-Path (Join-Path $Root $_)) })

Write-Host ""
if ($missing.Count -eq 0) {
    Write-Host "DONE. Viewer + model history installed at:" -ForegroundColor Green
    Write-Host "  $Root"
    Write-Host "Backups of replaced files (incl. removed classic engine): $backupDir"
    Write-Host "Launch Jarvis and try: 'create a 3d model bus' - or ANY subject: 'truck', 'helicopter'..."
} else {
    Write-Warning "Installed, but these files are missing:"
    $missing | ForEach-Object { Write-Host "  $_" }
}
