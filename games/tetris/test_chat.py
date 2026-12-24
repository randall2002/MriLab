#!/usr/bin/env python3
"""Unit tests for Tetris chat. These tests never call the real cloud service."""

import json
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from chat import (
    API_KEY_ENV,
    DEFAULT_MODEL,
    ECNU_API_KEY_ENV,
    ECNU_BASE_URL,
    ECNU_DEFAULT_MODEL,
    ECNU_MISSING_KEY_MESSAGE,
    MISSING_KEY_MESSAGE,
    PROVIDER_DEEPSEEK,
    PROVIDER_ECNU,
    ChatSession,
    read_api_key,
)


def completion_body(text):
    return json.dumps({"choices": [{"message": {"content": text}}]})


class RecordingPoster:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, headers, payload, timeout):
        self.calls.append(
            {
                "url": url,
                "headers": headers,
                "payload": payload,
                "timeout": timeout,
            }
        )
        if not self.responses:
            raise AssertionError("poster was called more times than expected")
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class ChatSessionTests(unittest.TestCase):
    def test_reads_key_from_environment_only(self):
        self.assertEqual(API_KEY_ENV, "DEEPSEEK_API_KEY")
        self.assertEqual(read_api_key({}), "")
        self.assertEqual(read_api_key({API_KEY_ENV: "  secret-key  "}), "secret-key")
        self.assertEqual(read_api_key({"OPENAI_API_KEY": "other-key"}), "")
        self.assertEqual(
            read_api_key({ECNU_API_KEY_ENV: "ecnu-secret"}, PROVIDER_DEEPSEEK),
            "",
        )

    def test_reads_ecnu_key_from_its_own_environment_variable(self):
        self.assertEqual(ECNU_API_KEY_ENV, "ECNU_OPENAI_API_KEY")
        self.assertEqual(read_api_key({}, PROVIDER_ECNU), "")
        self.assertEqual(
            read_api_key({ECNU_API_KEY_ENV: "  ecnu-secret  "}, PROVIDER_ECNU),
            "ecnu-secret",
        )
        self.assertEqual(
            read_api_key({API_KEY_ENV: "deepseek-secret"}, PROVIDER_ECNU),
            "",
        )

    def test_missing_key_does_not_call_the_network(self):
        poster = RecordingPoster([])
        session = ChatSession(api_key="", poster=poster)
        ok, message = session.ask("hello")
        self.assertFalse(ok)
        self.assertEqual(message, MISSING_KEY_MESSAGE)
        self.assertEqual(poster.calls, [])
        self.assertEqual(session.history, [])

    def test_missing_ecnu_key_does_not_call_the_network(self):
        poster = RecordingPoster([])
        session = ChatSession(
            provider=PROVIDER_ECNU,
            environ={},
            poster=poster,
        )
        ok, message = session.ask("hello")
        self.assertFalse(ok)
        self.assertEqual(message, ECNU_MISSING_KEY_MESSAGE)
        self.assertIn("ECNU_OPENAI_API_KEY", message)
        self.assertIn("game can still be played", message)
        self.assertEqual(poster.calls, [])
        self.assertEqual(session.history, [])

    def test_successful_reply_uses_deepseek_chat_completions(self):
        poster = RecordingPoster([(200, completion_body("Keep stacking."))])
        session = ChatSession(api_key="test-key", poster=poster)
        ok, reply = session.ask("Any tips?")
        self.assertTrue(ok)
        self.assertEqual(reply, "Keep stacking.")
        self.assertEqual(len(poster.calls), 1)
        call = poster.calls[0]
        self.assertEqual(call["url"], "https://api.deepseek.com/chat/completions")
        self.assertEqual(call["headers"]["Authorization"], "Bearer test-key")
        self.assertEqual(call["payload"]["model"], DEFAULT_MODEL)
        self.assertEqual(DEFAULT_MODEL, "deepseek-flash")
        self.assertEqual(call["payload"]["thinking"], {"type": "disabled"})
        self.assertEqual(call["payload"]["stream"], False)
        roles = [item["role"] for item in call["payload"]["messages"]]
        self.assertEqual(roles, ["system", "user"])
        self.assertEqual(call["payload"]["messages"][1]["content"], "Any tips?")

    def test_successful_reply_uses_ecnu_chat_completions(self):
        poster = RecordingPoster([(200, completion_body("Keep stacking."))])
        session = ChatSession(
            provider=PROVIDER_ECNU,
            environ={ECNU_API_KEY_ENV: "ecnu-test-key"},
            poster=poster,
        )
        ok, reply = session.ask("Any tips?")
        self.assertTrue(ok)
        self.assertEqual(reply, "Keep stacking.")
        self.assertEqual(len(poster.calls), 1)
        call = poster.calls[0]
        self.assertEqual(
            call["url"],
            "https://chat.ecnu.edu.cn/open/api/v1/chat/completions",
        )
        self.assertEqual(ECNU_BASE_URL, "https://chat.ecnu.edu.cn/open/api/v1")
        self.assertEqual(call["headers"]["Authorization"], "Bearer ecnu-test-key")
        self.assertEqual(call["payload"]["model"], ECNU_DEFAULT_MODEL)
        self.assertEqual(ECNU_DEFAULT_MODEL, "ecnu-plus")
        self.assertEqual(call["payload"]["thinking"], {"type": "disabled"})
        self.assertEqual(call["payload"]["stream"], False)
        self.assertNotIn("ecnu-test-key", json.dumps(call["payload"]))

    def test_switching_provider_reads_the_matching_key_and_clears_history(self):
        poster = RecordingPoster(
            [
                (200, completion_body("DeepSeek reply.")),
                (200, completion_body("ECNU reply.")),
            ]
        )
        session = ChatSession(
            environ={
                API_KEY_ENV: "deepseek-test-key",
                ECNU_API_KEY_ENV: "ecnu-test-key",
            },
            poster=poster,
        )
        session.ask("Hello DeepSeek")
        session.set_provider(PROVIDER_ECNU)
        self.assertEqual(session.provider, PROVIDER_ECNU)
        self.assertEqual(session.history, [])
        ok, reply = session.ask("Hello ECNU")
        self.assertTrue(ok)
        self.assertEqual(reply, "ECNU reply.")
        self.assertEqual(
            poster.calls[1]["url"],
            "https://chat.ecnu.edu.cn/open/api/v1/chat/completions",
        )
        self.assertEqual(
            poster.calls[1]["headers"]["Authorization"],
            "Bearer ecnu-test-key",
        )
        contents = [item["content"] for item in poster.calls[1]["payload"]["messages"]]
        self.assertNotIn("Hello DeepSeek", contents)
        self.assertNotIn("DeepSeek reply.", contents)

    def test_later_turns_keep_this_game_context(self):
        poster = RecordingPoster(
            [
                (200, completion_body("I am here.")),
                (200, completion_body("You asked for tips.")),
            ]
        )
        session = ChatSession(api_key="test-key", poster=poster)
        session.ask("Who are you?")
        ok, reply = session.ask("What did I just ask?")
        self.assertTrue(ok)
        self.assertEqual(reply, "You asked for tips.")
        second = poster.calls[1]["payload"]["messages"]
        contents = [item["content"] for item in second]
        self.assertIn("Who are you?", contents)
        self.assertIn("I am here.", contents)
        self.assertIn("What did I just ask?", contents)
        self.assertEqual(
            [item["role"] for item in session.history],
            ["user", "assistant", "user", "assistant"],
        )

    def test_reset_clears_context_for_a_new_game(self):
        poster = RecordingPoster(
            [
                (200, completion_body("First game.")),
                (200, completion_body("Second game.")),
            ]
        )
        session = ChatSession(api_key="test-key", poster=poster)
        session.ask("Remember this")
        session.reset()
        session.ask("New game")
        second = poster.calls[1]["payload"]["messages"]
        contents = [item["content"] for item in second]
        self.assertNotIn("Remember this", contents)
        self.assertNotIn("First game.", contents)
        self.assertIn("New game", contents)

    def test_network_failure_is_reported_without_raising(self):
        poster = RecordingPoster([urllib.error.URLError("connection refused")])
        session = ChatSession(api_key="test-key", poster=poster)
        ok, message = session.ask("hello")
        self.assertFalse(ok)
        self.assertIn("network error", message)
        self.assertIn("game can still be played", message)
        self.assertNotIn("test-key", message)

    def test_ecnu_network_failure_is_reported_without_raising(self):
        poster = RecordingPoster([urllib.error.URLError("connection refused")])
        session = ChatSession(
            provider=PROVIDER_ECNU,
            api_key="ecnu-test-key",
            poster=poster,
        )
        ok, message = session.ask("hello")
        self.assertFalse(ok)
        self.assertIn("network error", message)
        self.assertIn("game can still be played", message)
        self.assertNotIn("ecnu-test-key", message)

    def test_http_error_is_reported_without_leaking_the_key(self):
        body = json.dumps({"error": {"message": "invalid api key test-key"}})
        poster = RecordingPoster([(401, body)])
        session = ChatSession(api_key="test-key", poster=poster)
        ok, message = session.ask("hello")
        self.assertFalse(ok)
        self.assertIn("API key was rejected", message)
        self.assertIn("DEEPSEEK_API_KEY", message)
        self.assertIn("game can still be played", message)
        self.assertNotIn("test-key", message)

    def test_ecnu_http_error_names_the_ecnu_key_variable(self):
        body = json.dumps({"error": {"message": "invalid api key ecnu-test-key"}})
        poster = RecordingPoster([(401, body)])
        session = ChatSession(
            provider=PROVIDER_ECNU,
            api_key="ecnu-test-key",
            poster=poster,
        )
        ok, message = session.ask("hello")
        self.assertFalse(ok)
        self.assertIn("API key was rejected", message)
        self.assertIn("ECNU_OPENAI_API_KEY", message)
        self.assertIn("game can still be played", message)
        self.assertNotIn("ecnu-test-key", message)

    def test_insufficient_balance_is_reported(self):
        body = json.dumps({"error": {"message": "Insufficient Balance"}})
        poster = RecordingPoster([(402, body)])
        session = ChatSession(api_key="test-key", poster=poster)
        ok, message = session.ask("hello")
        self.assertFalse(ok)
        self.assertIn("insufficient balance", message)
        self.assertIn("game can still be played", message)
        self.assertNotIn("test-key", message)

    def test_rate_limit_message_redacts_the_key(self):
        body = json.dumps({"error": {"message": "quota exceeded for test-key"}})
        poster = RecordingPoster([(429, body)])
        session = ChatSession(api_key="test-key", poster=poster)
        ok, message = session.ask("hello")
        self.assertFalse(ok)
        self.assertIn("rate limit", message)
        self.assertIn("[redacted]", message)
        self.assertNotIn("test-key", message)
        self.assertIn("game can still be played", message)

    def test_empty_message_is_rejected(self):
        poster = RecordingPoster([])
        session = ChatSession(api_key="test-key", poster=poster)
        ok, message = session.ask("   ")
        self.assertFalse(ok)
        self.assertEqual(poster.calls, [])
        self.assertIn("Type a message", message)


if __name__ == "__main__":
    unittest.main()
