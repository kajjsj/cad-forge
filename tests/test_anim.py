import math
import unittest

import cadquery as cq

from anim.timeline import (build_timeline, construction_plan, daynight_frames,
                           eased, hinge_specs, model_bbox, to_glb,
                           walkthrough_frames)


def _parts():
    return {
        "foundation": cq.Workplane("XY").box(4, 3, 0.3, centered=(True, True, False)),
        "walls": cq.Workplane("XY").box(4, 3, 2.4, centered=(True, True, False)).translate((0, 0, 0.3)),
        "roof": cq.Workplane("XY").box(4.4, 3.4, 0.2).translate((0, 0, 2.8)),
        "door": cq.Workplane("XY").box(0.9, 0.1, 2.0).translate((0, 1.5, 1.35)),
    }


class TestConversions(unittest.TestCase):
    def test_to_glb(self):
        self.assertEqual(to_glb(1, 2, 3), (1, 3, -2))

    def test_eased_bounds(self):
        self.assertEqual(eased(0.0), 0.0)
        self.assertEqual(eased(1.0), 1.0)
        self.assertTrue(all(eased(t / 10) <= eased((t + 1) / 10)
                            for t in range(10)))


class TestWalkthrough(unittest.TestCase):
    def test_outside_to_inside_through_door(self):
        parts = _parts()
        bbox = model_bbox(parts)
        door = (0.0, 1.5, 1.2)
        frames = walkthrough_frames(bbox, 90, door)
        self.assertEqual(len(frames), 90)
        start = frames[0]["cam"]
        end = frames[-1]["cam"]
        cx, cy = (bbox[0][0] + bbox[1][0]) / 2, (bbox[0][1] + bbox[1][1]) / 2
        r = max(bbox[1][0] - bbox[0][0], bbox[1][1] - bbox[0][1])
        self.assertGreater(math.hypot(start[0] - cx, start[2] + cy), r * 1.5)
        self.assertLess(math.hypot(end[0] - cx, end[2] + cy), r * 0.25)
        nearest = min(math.dist(f["cam"], door) for f in frames)
        self.assertLess(nearest, r * 0.35)

    def test_story_holds_then_moves(self):
        parts = _parts()
        frames = walkthrough_frames(model_bbox(parts), 100, None, f0=45)
        self.assertEqual(frames[0]["cam"], frames[44]["cam"])
        self.assertNotEqual(frames[44]["cam"], frames[89]["cam"])


class TestDayNight(unittest.TestCase):
    def test_bright_noon_dark_night(self):
        frames = daynight_frames(40, 0, 172, 4, 22, 0, 40)
        self.assertEqual(len(frames), 40)
        noon = frames[len(frames) // 2]
        edge = frames[0]
        self.assertGreater(noon["intensity"], 1.5)
        self.assertLess(edge["intensity"], 0.2)
        self.assertEqual(noon["bg_top"], "#5aa7e0")

    def test_sun_peaks_midday(self):
        frames = daynight_frames(40, 0, 172, 6, 18, 0, 25)
        els = [f["el"] for f in frames]
        self.assertEqual(max(els), els[len(els) // 2])


class TestConstruction(unittest.TestCase):
    def test_low_parts_first_deterministic(self):
        plan = construction_plan(_parts(), 100)
        names = [c["name"] for c in plan]
        self.assertEqual(len(names), 4)
        self.assertEqual(names, sorted(names, key=names.index))
        self.assertLess([c["appear"] for c in plan if c["name"] == "foundation"][0],
                        [c["appear"] for c in plan if c["name"] == "roof"][0])
        self.assertEqual([c["appear"] for c in plan],
                         sorted(c["appear"] for c in plan))

    def test_reruns_identical(self):
        self.assertEqual(construction_plan(_parts(), 60),
                         construction_plan(_parts(), 60))


class TestHinges(unittest.TestCase):
    def test_pivot_on_hinge_edge_in_glb_coords(self):
        specs = hinge_specs({"door": {"open_deg": 85, "hinge": "left"}},
                            _parts())
        self.assertIn("door", specs)
        pivot = specs["door"]["pivot"]
        self.assertAlmostEqual(pivot[0], -0.45, places=2)
        self.assertAlmostEqual(pivot[1], 0.35, places=2)
        self.assertEqual(specs["door"]["open_deg"], 85.0)

    def test_right_hinge_and_missing_part(self):
        specs = hinge_specs({"door": {"hinge": "right"}, "nope": {}}, _parts())
        self.assertAlmostEqual(specs["door"]["pivot"][0], 0.45, places=2)
        self.assertNotIn("nope", specs)


class TestBuildTimeline(unittest.TestCase):
    def _sun(self):
        return {"lat": 40, "lon": 0, "day": 172, "hour_start": 6,
                "hour_end": 20, "tz": 0}

    def test_story_combines_everything(self):
        class D:
            CAMERA = {"azimuth_deg": 35, "elevation_deg": 22, "distance_factor": 1}
            HINGES = {"door": {"open_deg": 85}}
        spec = build_timeline(_parts(), D(), "story", 120, True, self._sun())
        self.assertEqual(sorted(spec),
                         ["camera", "construction", "frames", "hinges", "lighting"])
        self.assertEqual(len(spec["camera"]), 120)
        self.assertEqual(len(spec["lighting"]), 120)

    def test_walkthrough_without_doors_or_sun(self):
        class D:
            CAMERA = {}
        spec = build_timeline(_parts(), D(), "walkthrough", 60, False, {})
        self.assertEqual(sorted(spec), ["camera", "frames"])
        self.assertEqual(len(spec["camera"]), 60)

    def test_walkthrough_auto_opens_by_default(self):
        class D:
            CAMERA = {}
            HINGES = {"door": {"open_deg": 85}}
        spec = build_timeline(_parts(), D(), "walkthrough", 60, None, {})
        self.assertIn("hinges", spec)

    def test_daynight_keeps_closed_by_default(self):
        class D:
            CAMERA = {"azimuth_deg": 35, "elevation_deg": 22, "distance_factor": 1}
            HINGES = {"door": {"open_deg": 85}}
        spec = build_timeline(_parts(), D(), "daynight", 48, None, self._sun())
        self.assertNotIn("hinges", spec)
        forced = build_timeline(_parts(), D(), "daynight", 48, True, self._sun())
        self.assertIn("hinges", forced)

    def test_daynight_static_camera(self):
        class D:
            CAMERA = {"azimuth_deg": 35, "elevation_deg": 22, "distance_factor": 1}
        spec = build_timeline(_parts(), D(), "daynight", 48, False, self._sun())
        self.assertEqual(sorted(spec), ["frames", "lighting", "static_camera"])


if __name__ == "__main__":
    unittest.main()
