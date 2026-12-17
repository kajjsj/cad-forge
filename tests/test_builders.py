import unittest

from designs import names, get
from qa.inspect import Report, check_zfights, check_code, check_palette


class Builders(unittest.TestCase):
    def test_all_presets_pass_inspection(self):
        for name in names():
            design = get(name)
            raw, _ = design.build(dict(design.PARAMS))
            report = Report()
            check_code(raw, design, report)
            check_palette(raw, design, report)
            check_zfights(raw, report)
            fails = [m for l, m in report.lines if l == "FAIL"]
            self.assertEqual(report.fails, 0, msg=f"{name}: {fails}")

    def test_villa_parts_present(self):
        design = get("villa")
        raw, _ = design.build(dict(design.PARAMS))
        for part in ("foundation", "walkway", "flashing", "porch_light",
                     "rafters", "shutters", "trim", "chimney"):
            self.assertIn(part, raw)

    def test_villa_door_slab_below_reveal_ceiling(self):
        design = get("villa")
        raw, _ = design.build(dict(design.PARAMS))
        p = design.PARAMS
        door_top = raw["door"].val().BoundingBox().zmax
        self.assertLessEqual(door_top, p["door_height"] - 0.035)

    def test_partition_inset_from_exterior(self):
        design = get("villa")
        raw, _ = design.build(dict(design.PARAMS))
        bb = raw["interior"].val().BoundingBox()
        self.assertGreater(bb.ymin, -design.PARAMS["depth"] / 2 + 0.05)

    def test_corner_boards_protrude(self):
        design = get("cabin")
        raw, _ = design.build(dict(design.PARAMS))
        self.assertGreater(raw["trim"].val().BoundingBox().xmax,
                           design.PARAMS["width"] / 2 + 0.005)

    def test_cabin_camera_fits_model(self):
        import math
        design = get("cabin")
        raw, _ = design.build(dict(design.PARAMS))
        lo = [1e9] * 3
        hi = [-1e9] * 3
        for wp in raw.values():
            bb = wp.val().BoundingBox()
            for k, (a, b) in enumerate([(bb.xmin, bb.xmax), (bb.ymin, bb.ymax),
                                        (bb.zmin, bb.zmax)]):
                lo[k] = min(lo[k], a)
                hi[k] = max(hi[k], b)
        center = [(lo[k] + hi[k]) / 2 for k in range(3)]
        radius = 0.0
        for wp in raw.values():
            bb = wp.val().BoundingBox()
            for cx in (bb.xmin, bb.xmax):
                for cy in (bb.ymin, bb.ymax):
                    for cz in (bb.zmin, bb.zmax):
                        radius = max(radius, math.dist((cx, cy, cz), center))
        dist = radius * 2.4 * design.CAMERA["distance_factor"]
        half_h = dist * math.tan(math.radians(22.5))
        self.assertGreaterEqual(half_h, radius * 0.8)


if __name__ == "__main__":
    unittest.main()
