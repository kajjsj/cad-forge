"""Spacious villa: wide gable house, many windows, two rooms."""

from cad.shapes import GableBuilder

PARAMS = {
    "width": 16.0,
    "depth": 10.0,
    "wall_height": 3.8,
    "door_width": 1.4,
    "door_height": 2.5,
    "windows_front": 3,
    "windows_sides": 2,
    "window_width": 1.6,
    "window_height": 1.4,
    "window_sill": 1.0,
    "roof_overhang": 0.7,
    "roof_height": 2.6,
    "chimney": True,
    "partitions": 1,
    "corner_fillet": 0.12,
}

DESIGN_CLASS = "gable"
FEATURES = ("ground_transition", "entry_path", "door_casing",
            "exterior_lighting", "eave_trim", "rafter_tails",
            "window_sills", "window_lintels", "drainage", "landscaping", "shutters",
            "chimney", "flashing")

PALETTE = {
    "gutter": {"color": "#d8d8d4", "roughness": 0.4, "metalness": 0.6},
    "downspouts": {"color": "#d8d8d4", "roughness": 0.4, "metalness": 0.6},
    "shrubs": {"color": "#4a6b3a", "roughness": 0.9},
    "threshold": {"color": "#8a8a84", "roughness": 0.85, "texture": "concrete", "bump": 0.01},
    "backing": {"color": "#3a3230", "roughness": 0.95},
    "walls": {"color": "#f5efe0", "roughness": 0.92, "texture": "stucco", "bump": 0.04},
    "roof": {"color": "#3a5c7d", "roughness": 0.85, "texture": "shingles", "bump": 0.05, "uv_swap": True},
    "door": {"color": "#8b3a2f", "roughness": 0.6, "texture": "wood", "bump": 0.03},
    "chimney": {"color": "#9a8a7a", "roughness": 0.9, "texture": "brick", "bump": 0.03},
    "flashing": {"color": "#8a8f94", "roughness": 0.35, "metalness": 0.8},
    "trim": {"color": "#f0ead9", "roughness": 0.8},
    "foundation": {"color": "#8f8577", "roughness": 0.95, "texture": "brick", "bump": 0.03},
    "walkway": {"color": "#a8a39a", "roughness": 0.95, "texture": "concrete", "bump": 0.015},
    "porch_light": {"color": "#2a2d31", "roughness": 0.4, "metalness": 0.6,
                   "emissive": "#ffd9a0", "emissive_intensity": 2.0},
    "glass": {"color": "#aac6d8", "opacity": 0.45, "roughness": 0.06, "metalness": 0.0},
    "interior": {"color": "#efe9df", "roughness": 0.92},
    "floor": {"color": "#9b7653", "roughness": 0.55, "texture": "wood", "bump": 0.02},
    "fascia": {"color": "#e8e2d2", "roughness": 0.7, "texture": "wood", "bump": 0.025},
    "rafters": {"color": "#e8e2d2", "roughness": 0.75, "texture": "wood", "bump": 0.02},
    "shutters": {"color": "#3d5a6b", "roughness": 0.65},
    "steps": {"color": "#a8a39a", "roughness": 0.95, "texture": "concrete", "bump": 0.02},
    "hardware": {"color": "#2a2d31", "roughness": 0.35, "metalness": 0.7},
    "ridge_cap": {"color": "#2e4a66", "roughness": 0.85, "texture": "shingles", "bump": 0.03}
}

HINGES = {"door": {"open_deg": 80, "hinge": "left"}}

CAMERA = {"azimuth_deg": 30.0, "elevation_deg": 20.0, "distance_factor": 0.8}


def build(p):
    return GableBuilder().parts(p)

ENV = {
    "trees": 16,
    "sky_top": "#5aa7e0",
    "sky_bottom": "#dfe7ef",
    "grass": "#7da05f",
    "ground_color": "#7da05f",
}
