import unittest
from types import SimpleNamespace

from qa import code
from qa.inspect import Report, check_code


def design(cls="gable", features=(...)):
    if features == (...):
        features = code.required_features(cls)
    return SimpleNamespace(DESIGN_CLASS=cls, FEATURES=features, PALETTE={})


class CodeConformance(unittest.TestCase):
    def test_required_features_include_universal(self):
        for cls in code.KNOWN_CLASSES:
            req = code.required_features(cls)
            for f in code.UNIVERSAL:
                self.assertIn(f, req)

    def test_missing_declaration_fails(self):
        report = Report()
        check_code({}, SimpleNamespace(PALETTE={}), report)
        self.assertEqual(report.fails, 1)

    def test_unknown_class_fails(self):
        report = Report()
        check_code({}, design(cls="igloo"), report)
        self.assertEqual(report.fails, 1)

    def test_violation_when_part_absent(self):
        d = design(cls="gable")
        report = Report()
        check_code({}, d, report)
        codes = [m for l, m in report.lines if l == "FAIL"]
        self.assertTrue(any("ground_transition" in m for m in codes))

    def test_satisfied_when_part_and_palette_present(self):
        d = design(cls="gable")
        parts = {"foundation": object(), "walkway": object(), "trim": object(),
                 "porch_light": object(), "fascia": object(), "rafters": object()}
        palette = {k: {"color": "#fff"} for k in parts}
        report = Report()
        check_code(parts, SimpleNamespace(DESIGN_CLASS="gable",
                                          FEATURES=d.FEATURES, PALETTE=palette),
                   report)
        self.assertEqual(report.fails, 0, msg=str(report.lines))

    def test_part_without_palette_entry_fails(self):
        d = design(cls="gable")
        parts = {"foundation": object(), "walkway": object(), "trim": object(),
                 "porch_light": object(), "fascia": object(), "rafters": object()}
        palette = {k: {"color": "#fff"} for k in parts}
        del palette["foundation"]
        report = Report()
        check_code(parts, SimpleNamespace(DESIGN_CLASS="gable",
                                          FEATURES=d.FEATURES, PALETTE=palette),
                   report)
        self.assertEqual(report.fails, 1)


if __name__ == "__main__":
    unittest.main()
