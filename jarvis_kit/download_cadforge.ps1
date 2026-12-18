# Jarvis viewer3d installer — one command, everything in the right place.
# Run from anywhere; pass -Root if your Jarvis folder is not the current folder.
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

Write-Host "==> Jarvis viewer3d installer"
Write-Host "    Target: $dest"

if (-not (Test-Path (Join-Path $Root "Frontend"))) {
    Write-Warning "'Frontend' not found under $Root - is that the right Jarvis folder?"
    $answer = Read-Host "Install there anyway? (y/N)"
    if ($answer -ne 'y') { Write-Host "Aborted."; exit 1 }
}

$zip = Join-Path $env:TEMP "viewer3d_kit.zip"
$tmp = Join-Path $env:TEMP "viewer3d_kit_extract"

Write-Host "==> Downloading kit (~240 KB)..."
curl.exe -sS -L -o $zip "$base/viewer3d_kit.zip"
if (-not (Test-Path $zip)) { throw "Download failed: $base/viewer3d_kit.zip" }

Write-Host "==> Extracting..."
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
Expand-Archive -Path $zip -DestinationPath $tmp

Write-Host "==> Removing old viewer files (old addons\ and three.min.js)..."
if (Test-Path (Join-Path $dest "addons")) { Remove-Item (Join-Path $dest "addons") -Recurse -Force }
if (Test-Path (Join-Path $dest "three.min.js")) { Remove-Item (Join-Path $dest "three.min.js") -Force }

Write-Host "==> Installing new files..."
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item (Join-Path $tmp "*") $dest -Recurse -Force

$installed = (Get-ChildItem $dest -Recurse -File | Measure-Object).Count
$checks = @(
    "index.html",
    "viewer.js",
    "vendor\three.module.min.js",
    "vendor\addons\controls\OrbitControls.js",
    "vendor\addons\loaders\GLTFLoader.js",
    "vendor\addons\loaders\STLLoader.js",
    "vendor\addons\postprocessing\SSAOPass.js"
)
$missing = @($checks | Where-Object { -not (Test-Path (Join-Path $dest $_)) })

Write-Host ""
if ($missing.Count -eq 0) {
    Write-Host "DONE. $installed files installed at:" -ForegroundColor Green
    Write-Host "  $dest"
    Write-Host "Old addons\ and three.min.js removed. Launch Jarvis and open 3D Models."
} else {
    Write-Warning "Installed, but these files are missing:"
    $missing | ForEach-Object { Write-Host "  $_" }
}
