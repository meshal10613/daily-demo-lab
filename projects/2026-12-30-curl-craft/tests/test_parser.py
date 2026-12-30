"""Unit tests for cURL command parser."""
import unittest
from curl_craft.parser import parse_curl


class TestCurlParser(unittest.TestCase):

    def test_simple_get(self):
        cmd = "curl https://api.example.com/items"
        req = parse_curl(cmd)
        self.assertEqual(req.method, "GET")
        self.assertEqual(req.raw_url, "https://api.example.com/items")
        self.assertEqual(req.headers, {})
        self.assertIsNone(req.body)

    def test_post_json_payload(self):
        cmd = (
            'curl -X POST https://api.example.com/users '
            '-H "Content-Type: application/json" '
            '--data-raw \'{"name": "Alice", "age": 30}\''
        )
        req = parse_curl(cmd)
        self.assertEqual(req.method, "POST")
        self.assertEqual(req.headers.get("Content-Type"), "application/json")
        self.assertTrue(req.is_json_body)
        self.assertEqual(req.parsed_json, {"name": "Alice", "age": 30})

    def test_multiline_and_headers(self):
        cmd = (
            "curl --location 'https://api.example.com/resource' \\\n"
            "  -H 'Authorization: Bearer secret-token' \\\n"
            "  -H 'Accept: text/plain'"
        )
        req = parse_curl(cmd)
        self.assertEqual(req.method, "GET")
        self.assertTrue(req.follow_redirects)
        self.assertEqual(req.headers["Authorization"], "Bearer secret-token")
        self.assertEqual(req.headers["Accept"], "text/plain")

    def test_query_params_extraction(self):
        cmd = "curl 'https://api.example.com/search?q=open+source&sort=stars&page=1'"
        req = parse_curl(cmd)
        self.assertEqual(req.query_params.get("sort"), "stars")
        self.assertEqual(req.query_params.get("page"), "1")
        self.assertEqual(req.base_url, "https://api.example.com/search")

    def test_basic_auth_and_cookies(self):
        cmd = 'curl -u admin:hunter2 -b "session_id=abc123xyz; dark_mode=1" https://api.example.com/dash'
        req = parse_curl(cmd)
        self.assertEqual(req.auth, ("admin", "hunter2"))
        self.assertEqual(req.cookies["session_id"], "abc123xyz")
        self.assertEqual(req.cookies["dark_mode"], "1")

    def test_insecure_and_user_agent(self):
        cmd = 'curl -k -A "CustomBot/1.0" https://self-signed.local/health'
        req = parse_curl(cmd)
        self.assertTrue(req.insecure)
        self.assertEqual(req.headers.get("User-Agent"), "CustomBot/1.0")

    def test_head_flag(self):
        cmd = "curl -I https://example.com"
        req = parse_curl(cmd)
        self.assertEqual(req.method, "HEAD")

    def test_implicit_post_with_data(self):
        cmd = "curl https://example.com/api -d 'param=value&foo=bar'"
        req = parse_curl(cmd)
        self.assertEqual(req.method, "POST")
        self.assertEqual(req.body, "param=value&foo=bar")
        self.assertFalse(req.is_json_body)

    def test_empty_command_raises(self):
        with self.assertRaises(ValueError):
            parse_curl("   ")

    def test_missing_url_raises(self):
        with self.assertRaises(ValueError):
            parse_curl("curl -H 'Content-Type: application/json'")
