"""Gable family house: solid walls, gable roof, optional rooms."""

from cad.shapes import GableBuilder

PARAMS = {
    "width": 10.0,
    "depth": 8.0,
    "wall_height": 3.5,
    "door_width": 1.2,
    "door_height": 2.4,
    "windows_front": 2,
    "windows_sides": 1,
    "window_width": 1.4,
    "window_height": 1.2,
    "window_sill": 1.0,
    "roof_overhang": 0.5,
    "roof_height": 2.2,
    "chimney": True,
    "partitions": 1,
}

PALETTE = {
    "walls": {"color": "#e8dcc8"},
    "roof": {"color": "#8b3a2f"},
    "door": {"color": "#4a6b3a"},
    "chimney": {"color": "#6b5b4f"},
    "trim": {"color": "#f4efe4"},
    "glass": {"color": "#aac6d8", "opacity": 0.45},
    "interior": {"color": "#efe9df"},
    "floor": {"color": "#9b7653"},
}

CAMERA = {"azimuth_deg": 35.0, "elevation_deg": 22.0, "distance_factor": 1.0}


def build(p):
    return GableBuilder().parts(p)
