"""Two-story modern house: cantilevered volumes, shed roof slabs,
columned patio, glass walls and stairs."""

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
    "roof_t": 0.25,
    "partitions": 1,
    "stairs": True,
}

PALETTE = {
    "walls": {"color": "#b8b2a8"},
    "upper": {"color": "#b0722f"},
    "roofs": {"color": "#3a3f45"},
    "columns": {"color": "#3a3f45"},
    "door": {"color": "#2f3338"},
    "glass": {"color": "#aac6d8", "opacity": 0.5},
    "interior": {"color": "#efe9df"},
    "floor": {"color": "#a97e4f"},
    "stairs": {"color": "#a97e4f"},
    "patio": {"color": "#c9c4bc"},
}

CAMERA = {"azimuth_deg": 15.0, "elevation_deg": 16.0, "distance_factor": 1.0}


def build(p):
    return ModernBuilder().parts(p)
