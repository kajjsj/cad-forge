"""Village chapel: tall narrow gable, arched round-top windows, stone
stucco walls, dark slate roof, single interior partition."""

from cad.shapes import GableBuilder

PARAMS = {
    "width": 6.0,
    "depth": 10.0,
    "wall_height": 4.6,
    "door_width": 1.4,
    "door_height": 2.6,
    "windows_front": 1,
    "windows_sides": 3,
    "window_width": 1.0,
    "window_height": 1.9,
    "window_sill": 1.3,
    "roof_overhang": 0.45,
    "roof_height": 2.8,
    "chimney": False,
    "partitions": 1,
    "corner_fillet": 0.0,
    "window_arch": 1.0,
    "shutters": False,
    "ridge_cap": 0.16,
    "foundation_chamfer": 0.04,
}

DESIGN_CLASS = "gable"
FEATURES = ("ground_transition", "entry_path", "door_casing",
            "exterior_lighting", "eave_trim", "rafter_tails",
            "window_sills", "window_lintels", "drainage", "landscaping")

PALETTE = {
    "gutter": {"color": "#4a4d50", "roughness": 0.45, "metalness": 0.6},
    "downspouts": {"color": "#4a4d50", "roughness": 0.45, "metalness": 0.6},
    "shrubs": {"color": "#3d5c33", "roughness": 0.9},
    "threshold": {"color": "#8a8a84", "roughness": 0.85, "texture": "concrete", "bump": 0.01},
    "backing": {"color": "#26221f", "roughness": 0.95},
    "walls": {"color": "#cfc7b4", "roughness": 0.93, "texture": "stucco", "bump": 0.05},
    "roof": {"color": "#3a3d44", "roughness": 0.82, "texture": "shingles", "bump": 0.04, "uv_swap": True},
    "ridge_cap": {"color": "#31343a", "roughness": 0.82, "texture": "shingles", "bump": 0.03},
    "door": {"color": "#4a3324", "roughness": 0.62, "texture": "wood", "bump": 0.03},
    "trim": {"color": "#e2dccb", "roughness": 0.8},
    "foundation": {"color": "#8f8577", "roughness": 0.95, "texture": "brick", "bump": 0.03},
    "walkway": {"color": "#a8a39a", "roughness": 0.95, "texture": "concrete", "bump": 0.015},
    "porch_light": {"color": "#2a2d31", "roughness": 0.4, "metalness": 0.6,
                    "emissive": "#ffd9a0", "emissive_intensity": 2.0},
    "glass": {"color": "#9fb8c6", "opacity": 0.5, "roughness": 0.06, "metalness": 0.0},
    "interior": {"color": "#e8e2d5", "roughness": 0.92},
    "floor": {"color": "#7a6a58", "roughness": 0.6, "texture": "concrete", "bump": 0.02},
    "fascia": {"color": "#d8d1bf", "roughness": 0.75},
    "rafters": {"color": "#d8d1bf", "roughness": 0.8},
    "steps": {"color": "#a8a39a", "roughness": 0.95, "texture": "concrete", "bump": 0.02},
    "hardware": {"color": "#2a2d31", "roughness": 0.35, "metalness": 0.7},
}

CAMERA = {"azimuth_deg": 30.0, "elevation_deg": 16.0, "distance_factor": 0.9}

ENV = {
    "trees": 10,
    "sky_top": "#5aa7e0",
    "sky_bottom": "#dfe7ef",
    "grass": "#7da05f",
    "ground_color": "#7da05f",
}


def build(p):
    return GableBuilder().parts(p)
