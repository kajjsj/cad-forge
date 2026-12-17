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

PALETTE = {
    "walls": {"color": "#a9a59d"},
    "cladding": {"color": "#b57a3d"},
    "upper": {"color": "#b57a3d"},
    "roofs": {"color": "#2e3338"},
    "frames": {"color": "#23262b"},
    "columns": {"color": "#2e3338"},
    "door": {"color": "#23262b"},
    "glass": {"color": "#aac6d8", "opacity": 0.42},
    "interior": {"color": "#efe9df"},
    "floor": {"color": "#a97e4f"},
    "stairs": {"color": "#a97e4f"},
    "patio": {"color": "#c9c4bc"},
    "planters": {"color": "#3a3f45"},
}

CAMERA = {"azimuth_deg": 18.0, "elevation_deg": 12.0, "distance_factor": 0.8}


def build(p):
    return ModernBuilder().parts(p)