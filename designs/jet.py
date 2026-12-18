"""Mid-size business jet: low-wing monoplane with swept wings and
winglets, T-tail, rear-fuselage engines, tricycle gear — a test design
for the exact-CSG kernel on lofted (non-boxy) geometry."""

from cad.shapes import JetBuilder

PARAMS = {
    "length": 14.0,
    "radius": 0.95,
    "nose_len": 2.4,
    "tail_len": 4.6,
    "tail_rise": 0.85,
    "tail_r": 0.32,
    "deck_z": 1.85,
    "span": 15.0,
    "wing_sweep_deg": 27.0,
    "wing_chord_root": 2.6,
    "wing_chord_tip": 0.9,
    "wing_thickness": 0.2,
    "wing_dihedral_deg": 5.0,
    "wing_x": 7.2,
    "winglet_h": 1.1,
    "fin_h": 2.8,
    "stab_span": 5.4,
    "engine_len": 2.7,
    "engine_r": 0.56,
    "windows": 8,
}

DESIGN_CLASS = "jet"

FEATURES = ("flight_surfaces", "propulsion", "cockpit_glazing",
            "cabin_windows", "landing_gear", "entry_door")

PALETTE = {
    "fuselage": {"color": "#f2f4f6", "roughness": 0.32, "metalness": 0.15},
    "glass": {"color": "#141c22", "opacity": 0.85, "roughness": 0.06, "metalness": 0.1},
    "wings": {"color": "#cfd4d9", "roughness": 0.42, "metalness": 0.5},
    "fin": {"color": "#22456b", "roughness": 0.4, "metalness": 0.3},
    "stabilizer": {"color": "#cfd4d9", "roughness": 0.42, "metalness": 0.5},
    "engines": {"color": "#d9dde1", "roughness": 0.3, "metalness": 0.75},
    "gear": {"color": "#22262a", "roughness": 0.6, "metalness": 0.4},
    "door": {"color": "#dfe3e7", "roughness": 0.4, "metalness": 0.2},
    "antenna": {"color": "#dfe3e7", "roughness": 0.4, "metalness": 0.2},
    "pitot": {"color": "#3a3f45", "roughness": 0.3, "metalness": 0.85},
    "nav_left": {"color": "#8a1f1f", "roughness": 0.3, "emissive": "#ff2020", "emissive_intensity": 2.5},
    "nav_right": {"color": "#1f6b2a", "roughness": 0.3, "emissive": "#20ff50", "emissive_intensity": 2.5},
}

CAMERA = {"azimuth_deg": -35.0, "elevation_deg": 12.0, "distance_factor": 0.9}


def build(p):
    return JetBuilder().parts(p)

ENV = {
    "sky_top": "#5aa7e0",
    "sky_bottom": "#dfe7ef",
    "ground_color": "#9aa0a6",
}
