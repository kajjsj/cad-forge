"""The Building Code: declared-feature conformance for designs.

A design file declares:
    DESIGN_CLASS = "gable" | "modern" | ...
    FEATURES = ("ground_transition", "window_sills", ...)

The code (this file) defines, generically and per class:
  - which features EVERY design must implement (habitability baseline)
  - which additional features each design class must implement
  - what parts + palette entries each feature must produce

Conformance is checked by qa.inspect.check_code. Adding a new feature
means adding one entry to FEATURE_PARTS; adding a class means one entry
in CLASSES. Nothing here is tuned to any specific design.
"""

from __future__ import annotations

UNIVERSAL = (
    "ground_transition",
    "entry_path",
    "door_casing",
    "exterior_lighting",
)

CLASSES = {
    "gable": (
        "eave_trim",
        "rafter_tails",
        "window_sills",
        "window_lintels",
        "drainage",
        "landscaping",
    ),
    "modern": (
        "glazing",
        "landscaping",
    ),
    "jet": (),
}

# Classes whose required features fully replace the universal (building)
# baseline — non-building designs declare their own feature set.
CLASS_BASES = {
    "jet": (
        "flight_surfaces",
        "propulsion",
        "cockpit_glazing",
        "cabin_windows",
        "landing_gear",
        "entry_door",
    ),
}

KNOWN_CLASSES = tuple(CLASSES)

FEATURE_PARTS = {
    "ground_transition": ("foundation", "plinth", "base", "slab"),
    "entry_path": ("walkway", "path", "steps", "stairs", "patio"),
    "door_casing": ("trim", "casing", "frames"),
    "exterior_lighting": ("porch_light", "lamp", "lantern"),
    "eave_trim": ("fascia", "trim"),
    "rafter_tails": ("rafters",),
    "window_sills": ("trim", "sills", "frames"),
    "window_lintels": ("trim", "lintels", "frames"),
    "shutters": ("shutters",),
    "chimney": ("chimney",),
    "flashing": ("flashing",),
    "glazing": ("glass", "glazing", "windows"),
    "drainage": ("gutter",),
    "landscaping": ("shrubs", "planters", "garden"),
    "pergola": ("pergola",),
    "skylight": ("skylight",),
    "patio": ("patio", "deck"),
    "planters": ("planters",),
    "flight_surfaces": ("wings", "stabilizer", "fin"),
    "propulsion": ("engines",),
    "cockpit_glazing": ("glass",),
    "cabin_windows": ("glass",),
    "landing_gear": ("gear",),
    "entry_door": ("door",),
}


def required_features(design_class: str) -> tuple:
    if design_class in CLASS_BASES:
        return CLASS_BASES[design_class]
    if design_class not in CLASSES:
        return UNIVERSAL
    return UNIVERSAL + CLASSES[design_class]


def feature_satisfied(name: str, parts: dict, palette: dict) -> tuple[bool, str]:
    candidates = FEATURE_PARTS.get(name)
    if not candidates:
        return False, f"feature '{name}' is not in the code (FEATURE_PARTS)"
    for part in candidates:
        if part in parts:
            if part not in palette:
                return False, (f"feature '{name}': part '{part}' exists but has "
                               f"no palette entry")
            return True, f"'{part}'"
    return False, (f"feature '{name}': none of {', '.join(candidates)} "
                   f"exists in parts")
