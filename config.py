"""Renderer switch + defaults. Swapping the renderer is one line here."""

RENDERER = "playwright"  # "playwright" | "blender" | "pyrender"

OUTPUT_DIR = "output"
RENDER_DIR = "output/renders"

RENDER_WIDTH = 1600
RENDER_HEIGHT = 1000

PLAYWRIGHT_HEADLESS_ARGS = [
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
]

BLENDER_SAMPLES = 256
BLENDER_DENOISE = False  # Debian builds lack OpenImageDenoise; more samples instead
