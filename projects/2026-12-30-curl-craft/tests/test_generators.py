"""Unit tests for code generators."""
import unittest
from curl_craft.parser import parse_curl
from curl_craft.generators import (
    to_python_requests,
    to_python_urllib,
    to_javascript_fetch,
    to_dict,
)


class TestGenerators(unittest.TestCase):

    def setUp(self):
        self.get_cmd = "curl 'https://api.github.com/zen' -H 'User-Agent: test-app'"
        self.post_cmd = (
            'curl -X POST https://api.example.com/v1/data '
            '-H "Content-Type: application/json" '
            '-u myuser:mypass '
            '-d \'{"active": true, "count": 5}\''
        )

    def test_python_requests_generator(self):
        req = parse_curl(self.post_cmd)
        code = to_python_requests(req)
        self.assertIn("import requests", code)
        self.assertIn('url = "https://api.example.com/v1/data"', code)
        self.assertIn("auth = ('myuser', 'mypass')", code)
        self.assertIn("json=json_data", code)
        self.assertIn("requests.post(", code)

    def test_python_urllib_generator(self):
        req = parse_curl(self.post_cmd)
        code = to_python_urllib(req)
        self.assertIn("import urllib.request", code)
        self.assertIn("import base64", code)
        self.assertIn("Basic", code)  # Encoded auth
        self.assertIn('method="POST"', code)

    def test_javascript_fetch_generator(self):
        req = parse_curl(self.post_cmd)
        code = to_javascript_fetch(req)
        self.assertIn('fetch(url, options)', code)
        self.assertIn('"method": "POST"', code)
        self.assertIn('JSON.stringify', code)

    def test_to_dict_structure(self):
        req = parse_curl(self.get_cmd)
        data = to_dict(req)
        self.assertEqual(data["method"], "GET")
        self.assertEqual(data["url"], "https://api.github.com/zen")
        self.assertEqual(data["headers"].get("User-Agent"), "test-app")
        self.assertIsNone(data["body"])
