"""Unit tests for structural diff generation and roundtrip patching."""

import unittest
from json_patch_kit.diff import make_diff
from json_patch_kit.patch import apply_patch


class TestJsonDiff(unittest.TestCase):
    def test_identical_docs_produce_empty_patch(self):
        doc = {"a": 1, "b": [1, 2, {"c": 3}]}
        self.assertEqual(make_diff(doc, doc), [])

    def test_primitive_diff(self):
        patch = make_diff(10, 20)
        self.assertEqual(patch, [{"op": "replace", "path": "", "value": 20}])
        self.assertEqual(apply_patch(10, patch), 20)

    def test_dict_addition_and_removal(self):
        source = {"a": 1, "b": 2}
        target = {"b": 2, "c": 3}
        patch = make_diff(source, target)
        self.assertEqual(apply_patch(source, patch), target)

    def test_array_modifications(self):
        source = [1, 2, 3]
        target = [1, 20, 3, 4]
        patch = make_diff(source, target)
        self.assertEqual(apply_patch(source, patch), target)

    def test_array_shrink(self):
        source = ["alpha", "beta", "gamma", "delta"]
        target = ["alpha", "beta"]
        patch = make_diff(source, target)
        self.assertEqual(apply_patch(source, patch), target)

    def test_complex_nested_roundtrip(self):
        source = {
            "database": {
                "host": "localhost",
                "port": 5432,
                "replicas": ["node1", "node2"],
                "options": {"ssl": True, "timeout": 30},
            },
            "version": 1,
            "deprecated": True,
        }
        target = {
            "database": {
                "host": "db.internal.net",
                "port": 5432,
                "replicas": ["node1", "node3", "node4"],
                "options": {"ssl": True, "timeout": 60, "pool_size": 10},
            },
            "version": 2,
            "tags": ["prod", "primary"],
        }
        
        patch = make_diff(source, target)
        result = apply_patch(source, patch)
        self.assertEqual(result, target)


if __name__ == "__main__":
    unittest.main()
