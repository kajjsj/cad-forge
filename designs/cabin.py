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
}

PALETTE = {
    "walls": {"color": "#8a5a33"},
    "roof": {"color": "#3f4a3c"},
    "door": {"color": "#5b3a24"},
    "chimney": {"color": "#6f6f6f"},
    "trim": {"color": "#d8b98a"},
    "glass": {"color": "#aac6d8", "opacity": 0.45},
    "interior": {"color": "#d9c9ae"},
    "floor": {"color": "#6f4e2d"},
}

CAMERA = {"azimuth_deg": 35.0, "elevation_deg": 22.0, "distance_factor": 1.0}


def build(p):
    return GableBuilder().parts(p)
