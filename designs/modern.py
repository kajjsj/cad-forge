"""Two-story modern house: cantilevered volumes with a cedar / stucco
cladding split, sloped shed roofs with dark fascia, mullioned glass
walls, columned patio, planters and stairs."""

from cad.shapes import ModernBuilder

PARAMS = {
    "width": 12.0,
    "depth": 9.0,
    "ground_h": 3.2,
    "upper_width": 8.0,
    "upper_depth": 8.0,
    "upper_h": 2.8,
    "patio_depth": 4.0,
    "upper_cantilever_x": 1.0,
    "upper_cantilever_y": 2.4,
    "roof_t": 0.45,
    "stucco_frac": 0.45,
    "main_roof_rise": 0.34,
    "upper_roof_rise": 0.3,
    "fascia_h": 0.4,
    "partitions": 1,
    "stairs": True,
    "corner_fillet": 0.08,
}

DESIGN_CLASS = "modern"
FEATURES = ("ground_transition", "entry_path", "door_casing",
            "exterior_lighting", "glazing", "pergola",
            "skylight", "patio", "planters", "landscaping")

PALETTE = {
    "casing": {"color": "#e8e2d6", "roughness": 0.8},
    "threshold": {"color": "#8a8a84", "roughness": 0.85, "texture": "concrete", "bump": 0.01},
    "backing": {"color": "#3a3230", "roughness": 0.95},
    "foundation": {"color": "#9a958c", "roughness": 0.95, "texture": "concrete", "bump": 0.02},
    "porch_light": {"color": "#2a2d31", "roughness": 0.4, "metalness": 0.6,
                   "emissive": "#ffd9a0", "emissive_intensity": 2.0},
    "walls": {"color": "#a9a59d", "roughness": 0.92, "texture": "stucco", "bump": 0.035},
    "cladding": {"color": "#b57a3d", "roughness": 0.72, "texture": "wood", "bump": 0.04},
    "upper": {"color": "#b57a3d", "roughness": 0.72, "texture": "wood", "bump": 0.04},
    "roofs": {"color": "#2e3338", "roughness": 0.5, "metalness": 0.45},
    "frames": {"color": "#23262b", "roughness": 0.4, "metalness": 0.6},
    "columns": {"color": "#2e3338", "roughness": 0.45, "metalness": 0.55},
    "door": {"color": "#23262b", "roughness": 0.4, "metalness": 0.5},
    "glass": {"color": "#aac6d8", "opacity": 0.42, "roughness": 0.05, "metalness": 0.0},
    "interior": {"color": "#efe9df", "roughness": 0.92},
    "floor": {"color": "#a97e4f", "roughness": 0.55, "texture": "wood", "bump": 0.02},
    "stairs": {"color": "#a97e4f", "roughness": 0.55, "texture": "wood", "bump": 0.02},
    "patio": {"color": "#c9c4bc", "roughness": 0.95, "texture": "concrete", "bump": 0.04},
    "planters": {"color": "#3a3f45", "roughness": 0.8},
    "pergola": {"color": "#3a3f45", "roughness": 0.6, "metalness": 0.2},
    "hardware": {"color": "#1d2024", "roughness": 0.3, "metalness": 0.8},
    "bollards": {"color": "#3a3f45", "roughness": 0.35, "metalness": 0.85},
    "skylight": {"color": "#aac6d8", "opacity": 0.6, "roughness": 0.1},
    "soil": {"color": "#3d3226", "roughness": 0.95},
    "plants": {"color": "#3e6b35", "roughness": 0.9},
}

CAMERA = {"azimuth_deg": 18.0, "elevation_deg": 12.0, "distance_factor": 0.8}


def build(p):
    return ModernBuilder().parts(p)

ENV = {
    "trees": 16,
    "sky_top": "#5aa7e0",
    "sky_bottom": "#dfe7ef",
    "grass": "#7da05f",
    "ground_color": "#7da05f",
}
