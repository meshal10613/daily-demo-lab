"""Unit tests for the CLI interface."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from json_patch_kit.cli import main


class TestCli(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.dir_path = self.temp_dir.name

    def tearDown(self):
        self.temp_dir.cleanup()

    def _write_json_file(self, filename: str, data: any) -> str:
        path = os.path.join(self.dir_path, filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return path

    def test_cli_get(self):
        f = self._write_json_file("doc.json", {"user": {"profile": {"name": "Alice"}}})
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["get", f, "/user/profile/name"])
        self.assertEqual(code, 0)
        self.assertEqual(buf.getvalue().strip(), "Alice")

    def test_cli_diff_and_apply(self):
        doc1_path = self._write_json_file("doc1.json", {"name": "v1", "items": [1, 2]})
        doc2_path = self._write_json_file("doc2.json", {"name": "v2", "items": [1, 2, 3]})
        patch_path = os.path.join(self.dir_path, "patch.json")
        res_path = os.path.join(self.dir_path, "res.json")

        # 1. Diff
        code = main(["diff", doc1_path, doc2_path, "-o", patch_path])
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(patch_path))

        # 2. Apply
        code = main(["apply", doc1_path, patch_path, "-o", res_path])
        self.assertEqual(code, 0)
        
        with open(res_path, "r", encoding="utf-8") as f:
            result_data = json.load(f)
        self.assertEqual(result_data, {"name": "v2", "items": [1, 2, 3]})

    def test_cli_in_place(self):
        doc_path = self._write_json_file("target.json", {"count": 1})
        patch_path = self._write_json_file("patch.json", [{"op": "replace", "path": "/count", "value": 10}])
        
        code = main(["apply", doc_path, patch_path, "--in-place"])
        self.assertEqual(code, 0)
        
        with open(doc_path, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"count": 10})


if __name__ == "__main__":
    unittest.main()
