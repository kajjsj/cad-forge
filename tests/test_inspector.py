import unittest

import cadquery as cq

from qa.inspect import Report, check_zfights


def box(dx, dy, dz, cx=0.0, cy=0.0, cz=0.0):
    return (cq.Workplane("XY")
            .box(dx, dy, dz, centered=(True, True, False))
            .translate((cx, cy, cz)))


class ZFightDetection(unittest.TestCase):
    def test_coplanar_overlap_is_fail(self):
        parts = {"a": box(2, 2, 2), "b": box(1, 1, 2, 0.2, 0.2, 0.0)}
        report = Report()
        check_zfights(parts, report)
        self.assertEqual(report.fails, 1,
                         msg=str([m for l, m in report.lines]))

    def test_near_coplanar_is_warn(self):
        parts = {"a": box(2, 2, 2), "b": box(1, 1, 1.997, 0.55, 0.2, 0.0)}
        report = Report()
        check_zfights(parts, report)
        self.assertEqual(report.fails, 0)
        self.assertGreaterEqual(report.warns, 1)

    def test_abutting_opposite_normals_pass(self):
        parts = {"a": box(2, 2, 2), "b": box(1, 1, 0.5, 0.0, 0.0, 2.0)}
        report = Report()
        check_zfights(parts, report)
        self.assertEqual(report.fails, 0, msg=str(report.lines))

    def test_buried_face_pass(self):
        parts = {"a": box(4, 4, 4), "b": box(1, 1, 0.5, 0.0, 0.0, 1.0)}
        report = Report()
        check_zfights(parts, report)
        self.assertEqual(report.fails, 0, msg=str(report.lines))

    def test_down_facing_ground_plane_pass(self):
        parts = {"a": box(2, 2, 2), "b": box(3, 3, 0.2, 0.0, 0.0, -0.2)}
        report = Report()
        check_zfights(parts, report)
        self.assertEqual(report.fails, 0, msg=str(report.lines))


if __name__ == "__main__":
    unittest.main()
