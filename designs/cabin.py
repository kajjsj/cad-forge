"""Small wood cabin: single room, low gable roof, no chimney."""

from cad.shapes import GableBuilder

PARAMS = {
    "width": 7.0,
    "depth": 6.0,
    "wall_height": 2.8,
    "door_width": 1.0,
    "door_height": 2.1,
    "windows_front": 1,
    "windows_sides": 0,
    "window_width": 1.0,
    "window_height": 1.0,
    "window_sill": 0.9,
    "roof_overhang": 0.7,
    "roof_height": 1.8,
    "chimney": False,
    "partitions": 0,
    "corner_fillet": 0.1,
}

DESIGN_CLASS = "gable"
FEATURES = ("ground_transition", "entry_path", "door_casing",
            "exterior_lighting", "eave_trim", "rafter_tails",
            "window_sills", "window_lintels", "drainage", "landscaping", "shutters")

PALETTE = {
    "gutter": {"color": "#d8d8d4", "roughness": 0.4, "metalness": 0.6},
    "downspouts": {"color": "#d8d8d4", "roughness": 0.4, "metalness": 0.6},
    "shrubs": {"color": "#4a6b3a", "roughness": 0.9},
    "threshold": {"color": "#8a8a84", "roughness": 0.85, "texture": "concrete", "bump": 0.01},
    "backing": {"color": "#3a3230", "roughness": 0.95},
    "walls": {"color": "#8a5a33", "roughness": 0.78, "texture": "wood", "bump": 0.04},
    "roof": {"color": "#3f4a3c", "roughness": 0.9, "texture": "shingles", "bump": 0.05, "uv_swap": True},
    "door": {"color": "#5b3a24", "roughness": 0.65, "texture": "wood", "bump": 0.03},
    "trim": {"color": "#d8b98a", "roughness": 0.7, "texture": "wood", "bump": 0.025},
    "foundation": {"color": "#7a6a5a", "roughness": 0.95, "texture": "brick", "bump": 0.03},
    "walkway": {"color": "#a8a39a", "roughness": 0.95, "texture": "concrete", "bump": 0.015},
    "porch_light": {"color": "#2a2d31", "roughness": 0.4, "metalness": 0.6,
                   "emissive": "#ffd9a0", "emissive_intensity": 2.0},
    "glass": {"color": "#aac6d8", "opacity": 0.45, "roughness": 0.06, "metalness": 0.0},
    "floor": {"color": "#6f4e2d", "roughness": 0.55, "texture": "wood", "bump": 0.02},
    "fascia": {"color": "#c9a97a", "roughness": 0.7, "texture": "wood", "bump": 0.025},
    "rafters": {"color": "#c9a97a", "roughness": 0.75, "texture": "wood", "bump": 0.02},
    "shutters": {"color": "#4a6b4a", "roughness": 0.65},
    "steps": {"color": "#9a958c", "roughness": 0.95, "texture": "concrete", "bump": 0.02},
    "hardware": {"color": "#2a2d31", "roughness": 0.35, "metalness": 0.7},
    "ridge_cap": {"color": "#2f382e", "roughness": 0.9, "texture": "shingles", "bump": 0.03}
}

HINGES = {"door": {"open_deg": 85, "hinge": "left"}}

CAMERA = {"azimuth_deg": 35.0, "elevation_deg": 22.0, "distance_factor": 0.85}


def build(p):
    return GableBuilder().parts(p)

ENV = {
    "trees": 16,
    "sky_top": "#5aa7e0",
    "sky_bottom": "#dfe7ef",
    "grass": "#7da05f",
    "ground_color": "#7da05f",
}
