import tempfile
import unittest
from pathlib import Path

import cadquery as cq

from interop.bom import apply_rates, build_bom, write_bom
from interop.ifc import export_ifc
from interop.plan import write_plan
from interop.step import export_step


def _box_parts() -> dict:
    return {
        "walls": cq.Workplane("XY").box(4, 3, 2.5, centered=(True, True, False)),
        "roof": cq.Workplane("XY").box(4.4, 3.4, 0.2).translate((0, 0, 2.6)),
        "glass": cq.Workplane("XY").box(0.1, 1.0, 1.0).translate((2.0, 0, 1.0)),
    }


class TestStep(unittest.TestCase):
    def test_step_contains_solid_brep(self):
        with tempfile.TemporaryDirectory() as d:
            p = export_step(_box_parts(), Path(d) / "m.step")
            self.assertTrue(p.exists())
            text = p.read_text(errors="ignore")
            self.assertIn("MANIFOLD_SOLID_BREP", text)


class TestIfc(unittest.TestCase):
    def test_ifc_header_and_structure(self):
        with tempfile.TemporaryDirectory() as d:
            p = export_ifc(_box_parts(), Path(d) / "m.ifc")
            text = p.read_text()
            self.assertTrue(text.startswith("ISO-10303-21;"))
            self.assertIn("FILE_SCHEMA(('IFC4'));", text)
            self.assertIn("IFCBUILDINGELEMENTPROXY", text)
            self.assertIn("IFCPOLYGONALFACESET", text)
            self.assertIn("IFCRELCONTAINEDINSPATIALSTRUCTURE", text)

    def test_face_indices_are_one_based(self):
        with tempfile.TemporaryDirectory() as d:
            p = export_ifc(_box_parts(), Path(d) / "m.ifc")
            for line in p.read_text().splitlines():
                if "IFCINDEXEDPOLYGONALFACE" in line:
                    idx = [int(x) for x in
                           line.split("((")[1].split("))")[0].split(",")]
                    self.assertGreaterEqual(min(idx), 1)

    def test_ifc_shares_one_point_list_per_part(self):
        with tempfile.TemporaryDirectory() as d:
            p = export_ifc(_box_parts(), Path(d) / "m.ifc")
            n_pts = sum(1 for ln in p.read_text().splitlines()
                        if "IFCCARTESIANPOINTLIST3D" in ln)
            self.assertEqual(n_pts, 3)

    def test_ifc_geom_validity(self):
        try:
            import ifcopenshell
            import ifcopenshell.geom as geom
        except ImportError:
            self.skipTest("ifcopenshell not installed")
        with tempfile.TemporaryDirectory() as d:
            p = export_ifc(_box_parts(), Path(d) / "m.ifc")
            f = ifcopenshell.open(str(p))
            s = geom.settings()
            for proxy in f.by_type("IfcBuildingElementProxy"):
                geom.create_shape(s, proxy)


class TestBom(unittest.TestCase):
    def test_bom_rows_and_write(self):
        parts = _box_parts()
        palette = {"walls": {"color": "#ffffff"}, "roof": {"color": "#333333"}}
        rows = build_bom(parts, palette)
        by_name = {r["part"]: r for r in rows}
        self.assertEqual(set(by_name), {"walls", "roof", "glass"})
        self.assertAlmostEqual(by_name["walls"]["volume_m3"], 30.0, places=1)
        self.assertEqual(by_name["glass"]["color"], "#666666")
        with tempfile.TemporaryDirectory() as d:
            j, c = write_bom(rows, Path(d) / "bom")
            self.assertTrue(j.exists() and c.exists())
            self.assertIn("part", c.read_text())

    def test_rates_default_and_specific(self):
        rows = build_bom(_box_parts())
        total = apply_rates(rows, {"*": {"per_m3": 10}, "roof": {"per_m3": 100}})
        self.assertGreater(total, 0)
        by_name = {r["part"]: r for r in rows}
        self.assertAlmostEqual(
            by_name["walls"]["cost"], round(10 * by_name["walls"]["volume_m3"], 2))


class TestPlan(unittest.TestCase):
    def test_plan_svg_output(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_plan(_box_parts(), {"walls": {"color": "#ffffff"}},
                           1.0, Path(d) / "plan.svg")
            text = p.read_text()
            self.assertTrue(text.startswith("<svg"))
            self.assertIn("<path", text)
            self.assertIn("viewBox", text)


if __name__ == "__main__":
    unittest.main()
