from pathlib import Path

RENDERER = "playwright"

BROWSER_CHANNEL = "chrome"

# Level 3 photo-real slot: Blender headless + Cycles path tracer.
# Swap with RENDERER = "blender" above; needs Blender 4.x on PATH.
BLENDER_CMD = "blender"

PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_ROOT / "output"
MODELS_DIR = OUTPUT_DIR / "models"
RENDERS_DIR = OUTPUT_DIR / "renders"
VIEWER_DIR = PROJECT_ROOT / "viewer"

RENDER_WIDTH = 1280
RENDER_HEIGHT = 720

TT_CAMERA_HEIGHT = 3.2
TT_VIEWER_HEIGHT = 1.6

HEADLESS_WIDTH = 1280
HEADLESS_HEIGHT = 720
