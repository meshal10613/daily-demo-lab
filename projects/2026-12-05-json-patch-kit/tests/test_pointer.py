"""Unit tests for RFC 6901 JSON Pointer implementation."""

import unittest
from json_patch_kit.pointer import (
    parse_pointer,
    format_pointer,
    escape_token,
    unescape_token,
    resolve_pointer,
    set_pointer,
    delete_pointer,
)
from json_patch_kit.exceptions import InvalidPointerError, PointerNotFoundError


class TestJsonPointer(unittest.TestCase):
    def setUp(self):
        # Document from RFC 6901 section 5
        self.rfc_doc = {
            "foo": ["bar", "baz"],
            "": 0,
            "a/b": 1,
            "c%d": 2,
            "e^f": 3,
            "g|h": 4,
            "i\\j": 5,
            "k\"l": 6,
            " ": 7,
            "m~n": 8,
        }

    def test_rfc6901_examples(self):
        """Test exact examples defined in RFC 6901 Section 5."""
        self.assertEqual(resolve_pointer(self.rfc_doc, ""), self.rfc_doc)
        self.assertEqual(resolve_pointer(self.rfc_doc, "/foo"), ["bar", "baz"])
        self.assertEqual(resolve_pointer(self.rfc_doc, "/foo/0"), "bar")
        self.assertEqual(resolve_pointer(self.rfc_doc, "/"), 0)
        self.assertEqual(resolve_pointer(self.rfc_doc, "/a~1b"), 1)
        self.assertEqual(resolve_pointer(self.rfc_doc, "/c%d"), 2)
        self.assertEqual(resolve_pointer(self.rfc_doc, "/e^f"), 3)
        self.assertEqual(resolve_pointer(self.rfc_doc, "/g|h"), 4)
        self.assertEqual(resolve_pointer(self.rfc_doc, "/i\\j"), 5)
        self.assertEqual(resolve_pointer(self.rfc_doc, "/k\"l"), 6)
        self.assertEqual(resolve_pointer(self.rfc_doc, "/ "), 7)
        self.assertEqual(resolve_pointer(self.rfc_doc, "/m~0n"), 8)

    def test_escaping_roundtrip(self):
        tokens = ["user", "a/b", "c~d", "~1/~0"]
        encoded = format_pointer(tokens)
        decoded = parse_pointer(encoded)
        self.assertEqual(decoded, tokens)

    def test_invalid_pointer_syntax(self):
        with self.assertRaises(InvalidPointerError):
            parse_pointer("foo/bar")  # missing leading slash

    def test_missing_keys_and_indices(self):
        doc = {"users": [{"name": "Alice"}]}
        with self.assertRaises(PointerNotFoundError):
            resolve_pointer(doc, "/users/99")
        with self.assertRaises(PointerNotFoundError):
            resolve_pointer(doc, "/users/0/age")
        with self.assertRaises(PointerNotFoundError):
            resolve_pointer(doc, "/nonexistent")
        with self.assertRaises(PointerNotFoundError):
            resolve_pointer(doc, "/users/0/name/first")

    def test_set_pointer(self):
        doc = {"a": {"b": 1}}
        set_pointer(doc, "/a/b", 42)
        self.assertEqual(doc["a"]["b"], 42)
        
        set_pointer(doc, "/a/c", "new")
        self.assertEqual(doc["a"]["c"], "new")
        
        # Array append via -
        doc["list"] = [10]
        set_pointer(doc, "/list/-", 20)
        self.assertEqual(doc["list"], [10, 20])

    def test_delete_pointer(self):
        doc = {"a": 1, "b": [10, 20, 30]}
        delete_pointer(doc, "/a")
        self.assertNotIn("a", doc)
        
        delete_pointer(doc, "/b/1")
        self.assertEqual(doc["b"], [10, 30])


if __name__ == "__main__":
    unittest.main()
