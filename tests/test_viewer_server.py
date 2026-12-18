import json
import threading
import unittest
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer

import config
from viewer.server import ViewingHandler, coerce_params, param_meta


class TestParamMeta(unittest.TestCase):
    def test_numbers_get_slider_range(self):
        meta = param_meta({"width": 10.0, "floors": 2})
        self.assertEqual(meta["width"]["type"], "number")
        self.assertLess(meta["width"]["min"], 10.0)
        self.assertGreater(meta["width"]["max"], 10.0)
        self.assertLess(meta["floors"]["min"], 2.0)
        self.assertGreater(meta["floors"]["max"], 2.0)

    def test_zero_and_text_and_bool(self):
        meta = param_meta({"offset": 0, "name": "oak", "flag": True})
        self.assertEqual(meta["offset"]["min"], -10.0)
        self.assertEqual(meta["name"]["type"], "text")
        self.assertEqual(meta["flag"]["type"], "text")


class TestCoerceParams(unittest.TestCase):
    def test_types_preserved(self):
        out = coerce_params({"w": 12, "h": 2.5, "n": "oak", "b": 1},
                            {"w": 10, "h": 2.0, "n": "pine", "b": False})
        self.assertIsInstance(out["w"], int)
        self.assertIsInstance(out["h"], float)
        self.assertEqual(out["n"], "oak")
        self.assertIs(out["b"], True)

    def test_unknown_param_rejected(self):
        with self.assertRaises(KeyError):
            coerce_params({"bogus": 1}, {"w": 10})

    def test_empty_is_empty(self):
        self.assertEqual(coerce_params(None, {"w": 10}), {})


class TestViewingApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            partial(ViewingHandler, directory=str(config.PROJECT_ROOT)))
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _get(self, path):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}") as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def _post(self, path, payload):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_design_meta_endpoint(self):
        status, data = self._get("/api/design?preset=cabin")
        self.assertEqual(status, 200)
        self.assertIn("params", data)
        self.assertTrue(len(data["params"]) > 0)

    def test_design_meta_unknown_preset(self):
        status, _ = self._get("/api/design?preset=does-not-exist")
        self.assertEqual(status, 404)

    def test_build_rejects_unknown_param(self):
        status, data = self._post("/api/build",
                                  {"preset": "cabin", "params": {"bogus": 1}})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_build_rejects_bad_json(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/build",
            data=b"not json", headers={"Content-Type": "application/json"},
            method="POST")
        try:
            with urllib.request.urlopen(req) as r:
                status = r.status
        except urllib.error.HTTPError as e:
            status = e.code
        self.assertEqual(status, 400)

    def test_build_endpoint_rebuilds(self):
        status, data = self._post("/api/build", {"preset": "jet", "params": {}})
        self.assertEqual(status, 200)
        self.assertTrue(data["model_url"].endswith(".glb"))
        self.assertIn("materials", data["scene"])


if __name__ == "__main__":
    unittest.main()
