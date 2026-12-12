import io
import json
import unittest
from unittest.mock import patch

from check_secrets import blocked_secret_path, inspect_bytes
from app import (
    allowed_host_header,
    api_url,
    extract_text,
    models_url,
    normalize_base_url,
    parse_answer,
    public_settings,
    request_model,
)


class ApiUrlTests(unittest.TestCase):
    def test_responses_url_from_v1_base(self):
        self.assertEqual(api_url("https://api.daitu.cc/v1", "responses"), "https://api.daitu.cc/v1/responses")

    def test_accepts_full_endpoint(self):
        self.assertEqual(api_url("https://relay.example/custom/responses", "responses"), "https://relay.example/custom/responses")

    def test_chat_completions_url(self):
        self.assertEqual(api_url("https://api.daitu.cc/v1", "chat_completions"), "https://api.daitu.cc/v1/chat/completions")

    def test_models_url_from_full_endpoint(self):
        self.assertEqual(models_url("https://api.daitu.cc/v1/responses"), "https://api.daitu.cc/v1/models")

    def test_rejects_insecure_remote_api(self):
        with self.assertRaisesRegex(ValueError, "必须使用HTTPS"):
            normalize_base_url("http://relay.example/v1")

    def test_allows_local_http_api(self):
        self.assertEqual(normalize_base_url("http://127.0.0.1:9000/v1/"), "http://127.0.0.1:9000/v1")

    def test_rejects_credentials_in_url(self):
        with self.assertRaisesRegex(ValueError, "不能包含用户名"):
            normalize_base_url("https://user:password@relay.example/v1")

    def test_rejects_full_endpoint_for_wrong_protocol(self):
        with self.assertRaisesRegex(ValueError, "与所选协议不匹配"):
            api_url("https://relay.example/v1/responses", "chat_completions")

    def test_host_header_only_accepts_local_addresses(self):
        self.assertTrue(allowed_host_header("127.0.0.1:8765"))
        self.assertTrue(allowed_host_header("localhost:8765"))
        self.assertFalse(allowed_host_header("attacker.example"))
        self.assertFalse(allowed_host_header("127.0.0.1:9999"))


class ResponseParsingTests(unittest.TestCase):
    def test_parse_answer_json_and_array(self):
        self.assertEqual(parse_answer('{"answer":["选项甲","选项乙"],"reason":"因为题意"}'), ("选项甲#选项乙", "因为题意"))

    def test_parse_plain_answer(self):
        self.assertEqual(parse_answer("  正确选项  "), ("正确选项", ""))

    def test_extract_responses_output_text(self):
        self.assertEqual(extract_text({"output_text": "答案"}, "responses"), "答案")

    def test_extract_responses_nested_content(self):
        payload = {"output": [{"content": [{"type": "output_text", "text": "答案"}]}]}
        self.assertEqual(extract_text(payload, "responses"), "答案")

    def test_extract_chat_completion(self):
        payload = {"choices": [{"message": {"content": "答案"}}]}
        self.assertEqual(extract_text(payload, "chat_completions"), "答案")

    def test_public_settings_never_contains_api_key(self):
        public = public_settings({"api_key": "secret-value", "model": "test-model"})
        self.assertNotIn("api_key", public)
        self.assertTrue(public["api_key_set"])

    def test_chat_completions_sends_scalar_reasoning_effort(self):
        captured = {}

        def fake_urlopen(request, timeout):
            captured["body"] = json.loads(request.data.decode("utf-8"))
            return io.BytesIO(b'{"choices":[{"message":{"content":"{\\"answer\\":\\"A\\"}"}}]}')

        config = {
            "api_key": "local-test-key",
            "base_url": "https://relay.example/v1",
            "model": "test-model",
            "protocol": "chat_completions",
            "reasoning_effort": "high",
            "timeout": 30,
        }
        with patch("app.urlopen", side_effect=fake_urlopen):
            request_model(config, "题目", "A", "单选", [])
        self.assertEqual(captured["body"]["reasoning_effort"], "high")
        self.assertNotIn("reasoning", captured["body"])

    def test_responses_sends_nested_reasoning_effort(self):
        captured = {}

        def fake_urlopen(request, timeout):
            captured["body"] = json.loads(request.data.decode("utf-8"))
            return io.BytesIO(b'{"output_text":"{\\"answer\\":\\"A\\"}"}')

        config = {
            "api_key": "local-test-key",
            "base_url": "https://relay.example/v1",
            "model": "test-model",
            "protocol": "responses",
            "reasoning_effort": "medium",
            "timeout": 30,
        }
        with patch("app.urlopen", side_effect=fake_urlopen):
            request_model(config, "题目", "A", "单选", [])
        self.assertEqual(captured["body"]["reasoning"], {"effort": "medium"})


class SecretScannerTests(unittest.TestCase):
    def test_secret_config_files_are_blocked_but_example_is_allowed(self):
        self.assertTrue(blocked_secret_path("config.json"))
        self.assertTrue(blocked_secret_path("config.local.json"))
        self.assertTrue(blocked_secret_path(".env.production"))
        self.assertFalse(blocked_secret_path("config.example.json"))

    def test_scanner_finds_local_key_without_returning_it(self):
        self.assertTrue(inspect_bytes(b"api_key=private-value", b"private-value"))
        self.assertFalse(inspect_bytes(b"api_key=another-value", b"private-value"))


if __name__ == "__main__":
    unittest.main()
