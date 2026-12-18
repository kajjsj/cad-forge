import json
import os
import unittest
from pathlib import Path

import config


class TestManifest(unittest.TestCase):
    def test_build_writes_manifest_next_to_glb(self):
        from designs import build_model

        built = build_model("cabin")
        path = Path(built.manifest_path)
        self.assertTrue(path.exists(), built.manifest_path)
        self.assertEqual(path.suffixes[-2:], [".parts", ".json"])
        data = json.loads(path.read_text())
        self.assertEqual(data["preset"], "cabin")
        self.assertEqual([p["name"] for p in data["parts"]],
                         [str(n) for n in built.parts])
        for part in data["parts"]:
            self.assertEqual(len(part["size"]), 3)
            self.assertGreater(part["volume"], 0.0)
        os.remove(path)

    def test_manifest_generic_for_any_parts(self):
        import cadquery as cq
        from cad.manifest import build_manifest

        m = build_manifest({"cube": cq.Workplane("XY").box(1, 1, 1)},
                           preset="x", params={"a": 1})
        self.assertEqual(m["parts"][0]["name"], "cube")
        self.assertAlmostEqual(m["parts"][0]["size"][0], 1.0, places=3)


class TestHistory(unittest.TestCase):
    def setUp(self):
        import history as reg

        self.reg = reg
        self.path = reg._registry_path()
        self.saved = self.path.read_text() if self.path.exists() else None

    def tearDown(self):
        if self.saved is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(self.saved)
        elif self.path.exists():
            self.path.unlink()

    def test_record_and_find(self):
        entry = self.reg.record("cabin", {"width": 8}, "/tmp/x.glb",
                                note="test", parent=None)
        got = self.reg.find(entry["id"])
        self.assertIsNotNone(got)
        self.assertEqual(got["preset"], "cabin")
        self.assertEqual(got["note"], "test")
        self.assertIn(entry["id"], [e["id"] for e in self.reg.load()])

    def test_parent_link(self):
        parent = self.reg.record("cabin", {}, "/tmp/a.glb")
        child = self.reg.record("cabin", {"width": 9}, "/tmp/b.glb",
                                parent=parent["id"])
        self.assertEqual(child["parent"], parent["id"])

    def test_load_missing_file_is_empty(self):
        self.path.unlink(missing_ok=True)
        self.assertEqual(self.reg.load(), [])


class TestBridgeDesigns(unittest.TestCase):
    TEST_NAME = "zz_bridge_test_disc"

    def tearDown(self):
        import designs as pkg

        disc = config.PROJECT_ROOT / "designs" / f"{self.TEST_NAME}.py"
        disc.unlink(missing_ok=True)
        pkg._MODULES.pop(self.TEST_NAME, None)
        for extra in ("glb",):
            p = config.MODELS_DIR / f"{self.TEST_NAME}.{extra}"
            p.unlink(missing_ok=True)
        (config.MODELS_DIR / f"{self.TEST_NAME}.parts.json").unlink(missing_ok=True)

    def test_designs_listing_generic(self):
        import bridge

        listed = bridge.designs()
        self.assertIsInstance(listed, list)
        self.assertTrue(all("name" in d and "params" in d for d in listed))

    def test_new_design_writes_and_builds_disc(self):
        import bridge
        import designs as pkg

        source = ('parts = {"block": cq.Workplane("XY").box(1, 1, 1)}\n'
                  'return parts, []')
        result = bridge.new_design(self.TEST_NAME, source,
                                   params={"size": 1},
                                   palette={"block": {"color": "#888888"}})
        self.assertEqual(result["parts"], ["block"])
        self.assertTrue((config.PROJECT_ROOT / "designs"
                         / f"{self.TEST_NAME}.py").exists())
        self.assertIn(self.TEST_NAME, pkg.names())
        self.assertIn(self.TEST_NAME, [d["name"] for d in bridge.designs()])

    def test_bad_name_rejected(self):
        import bridge

        with self.assertRaises(bridge.DesignError):
            bridge.new_design("Bad Name", "return {}, []", {}, {})

    def test_blocked_code_rejected_and_file_removed(self):
        import bridge

        for bad in ("import os\nreturn {}, []",
                    "subprocess.call('x')\nreturn {}, []",
                    "eval('1')\nreturn {}, []"):
            with self.assertRaises(bridge.DesignError):
                bridge.new_design(self.TEST_NAME, bad, {}, {})
        self.assertFalse((config.PROJECT_ROOT / "designs"
                          / f"{self.TEST_NAME}.py").exists())

    def test_broken_geometry_rejected_and_file_removed(self):
        import bridge

        with self.assertRaises(bridge.DesignError):
            bridge.new_design(self.TEST_NAME,
                              "return {}, []",  # no parts
                              {}, {})
        self.assertFalse((config.PROJECT_ROOT / "designs"
                          / f"{self.TEST_NAME}.py").exists())

    def test_syntax_error_rejected_and_file_removed(self):
        import bridge

        with self.assertRaises(bridge.DesignError):
            bridge.new_design(self.TEST_NAME, "def broken(:\nreturn {}, []",
                              {}, {})
        self.assertFalse((config.PROJECT_ROOT / "designs"
                          / f"{self.TEST_NAME}.py").exists())


if __name__ == "__main__":
    unittest.main()
