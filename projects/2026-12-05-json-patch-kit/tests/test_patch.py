"""Unit tests for RFC 6902 JSON Patch implementation."""

import unittest
from json_patch_kit.patch import apply_patch
from json_patch_kit.exceptions import (
    JsonPatchError,
    PointerNotFoundError,
    PatchTestFailedError,
)


class TestJsonPatch(unittest.TestCase):
    def test_add_object_member(self):
        doc = {"foo": "bar"}
        patch = [{"op": "add", "path": "/baz", "value": "qux"}]
        res = apply_patch(doc, patch)
        self.assertEqual(res, {"foo": "bar", "baz": "qux"})
        # Ensure non-destructive by default
        self.assertNotIn("baz", doc)

    def test_add_array_element(self):
        doc = {"foo": ["bar", "baz"]}
        patch = [{"op": "add", "path": "/foo/1", "value": "qux"}]
        res = apply_patch(doc, patch)
        self.assertEqual(res, {"foo": ["bar", "qux", "baz"]})

    def test_add_array_end(self):
        doc = {"foo": ["bar", "baz"]}
        patch = [{"op": "add", "path": "/foo/-", "value": "qux"}]
        res = apply_patch(doc, patch)
        self.assertEqual(res, {"foo": ["bar", "baz", "qux"]})

    def test_remove_operation(self):
        doc = {"foo": "bar", "baz": "qux"}
        patch = [{"op": "remove", "path": "/baz"}]
        res = apply_patch(doc, patch)
        self.assertEqual(res, {"foo": "bar"})

    def test_replace_operation(self):
        doc = {"foo": "bar", "baz": "qux"}
        patch = [{"op": "replace", "path": "/baz", "value": "boo"}]
        res = apply_patch(doc, patch)
        self.assertEqual(res, {"foo": "bar", "baz": "boo"})

    def test_replace_nonexistent_raises(self):
        doc = {"foo": "bar"}
        patch = [{"op": "replace", "path": "/missing", "value": 123}]
        with self.assertRaises(PointerNotFoundError):
            apply_patch(doc, patch)

    def test_move_operation(self):
        doc = {"foo": {"bar": "baz", "waldo": "fred"}}
        patch = [{"op": "move", "from": "/foo/waldo", "path": "/qux"}]
        res = apply_patch(doc, patch)
        self.assertEqual(res, {"foo": {"bar": "baz"}, "qux": "fred"})

    def test_copy_operation(self):
        doc = {"foo": ["a", "b"], "bar": 10}
        patch = [{"op": "copy", "from": "/foo/0", "path": "/copied"}]
        res = apply_patch(doc, patch)
        self.assertEqual(res["copied"], "a")
        self.assertEqual(res["foo"], ["a", "b"])

    def test_test_success_and_failure(self):
        doc = {"baz": "qux", "foo": ["a", 2]}
        success_patch = [{"op": "test", "path": "/baz", "value": "qux"}]
        self.assertEqual(apply_patch(doc, success_patch), doc)

        fail_patch = [{"op": "test", "path": "/baz", "value": "wrong"}]
        with self.assertRaises(PatchTestFailedError):
            apply_patch(doc, fail_patch)

    def test_in_place_flag(self):
        doc = {"count": 1}
        patch = [{"op": "replace", "path": "/count", "value": 2}]
        res = apply_patch(doc, patch, in_place=True)
        self.assertIs(res, doc)
        self.assertEqual(doc["count"], 2)


if __name__ == "__main__":
    unittest.main()
