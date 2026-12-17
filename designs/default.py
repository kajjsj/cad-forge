"""Compact single-plus-loft modern house: warm stucco with dark timber
accents, low shed roofs, deep covered patio — a smaller sibling of the
`modern` design with its own palette and camera."""

from cad.shapes import ModernBuilder

PARAMS = {
    "width": 10.0,
    "depth": 8.0,
    "ground_h": 3.0,
    "upper_width": 7.0,
    "upper_depth": 7.0,
    "upper_h": 2.6,
    "patio_depth": 3.0,
    "upper_cantilever_x": 1.2,
    "upper_cantilever_y": 1.6,
    "roof_t": 0.4,
    "stucco_frac": 0.6,
    "main_roof_rise": 0.22,
    "upper_roof_rise": 0.42,
    "fascia_h": 0.35,
    "partitions": 1,
    "stairs": True,
    "corner_fillet": 0.0,
}

DESIGN_CLASS = "modern"
FEATURES = ("ground_transition", "entry_path", "door_casing",
            "exterior_lighting", "glazing", "pergola",
            "skylight", "patio", "planters", "landscaping")

PALETTE = {
    "foundation": {"color": "#8f8a80", "roughness": 0.95, "texture": "concrete", "bump": 0.02},
    "porch_light": {"color": "#2a2d31", "roughness": 0.4, "metalness": 0.6,
                    "emissive": "#ffd9a0", "emissive_intensity": 2.0},
    "casing": {"color": "#d9d2c4", "roughness": 0.8},
    "threshold": {"color": "#8a8a84", "roughness": 0.85, "texture": "concrete", "bump": 0.01},
    "backing": {"color": "#3a3230", "roughness": 0.95},
    "walls": {"color": "#e8dfcc", "roughness": 0.92, "texture": "stucco", "bump": 0.035},
    "cladding": {"color": "#5c4a38", "roughness": 0.72, "texture": "wood", "bump": 0.04},
    "upper": {"color": "#5c4a38", "roughness": 0.72, "texture": "wood", "bump": 0.04},
    "roofs": {"color": "#4a4440", "roughness": 0.55, "metalness": 0.35},
    "frames": {"color": "#2e2a26", "roughness": 0.4, "metalness": 0.6},
    "columns": {"color": "#4a4440", "roughness": 0.45, "metalness": 0.55},
    "door": {"color": "#8b3a2f", "roughness": 0.6, "texture": "wood", "bump": 0.03},
    "glass": {"color": "#b8d0dc", "opacity": 0.42, "roughness": 0.05, "metalness": 0.0},
    "interior": {"color": "#efe9df", "roughness": 0.92},
    "floor": {"color": "#9b7653", "roughness": 0.55, "texture": "wood", "bump": 0.02},
    "stairs": {"color": "#9b7653", "roughness": 0.55, "texture": "wood", "bump": 0.02},
    "patio": {"color": "#b5aea2", "roughness": 0.95, "texture": "concrete", "bump": 0.04},
    "planters": {"color": "#4a4440", "roughness": 0.8},
    "pergola": {"color": "#4a4440", "roughness": 0.6, "metalness": 0.2},
    "hardware": {"color": "#1d2024", "roughness": 0.3, "metalness": 0.8},
    "bollards": {"color": "#3a3f45", "roughness": 0.35, "metalness": 0.85},
    "skylight": {"color": "#b8d0dc", "opacity": 0.6, "roughness": 0.1},
    "soil": {"color": "#3d3226", "roughness": 0.95},
    "plants": {"color": "#3e6b35", "roughness": 0.9},
}

CAMERA = {"azimuth_deg": -28.0, "elevation_deg": 16.0, "distance_factor": 0.85}


def build(p):
    return ModernBuilder().parts(p)

ENV = {
    "trees": 16,
    "sky_top": "#5aa7e0",
    "sky_bottom": "#dfe7ef",
    "grass": "#7da05f",
    "ground_color": "#7da05f",
}
