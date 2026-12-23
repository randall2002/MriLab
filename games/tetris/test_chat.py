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
    MISSING_KEY_MESSAGE,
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

    def test_missing_key_does_not_call_the_network(self):
        poster = RecordingPoster([])
        session = ChatSession(api_key="", poster=poster)
        ok, message = session.ask("hello")
        self.assertFalse(ok)
        self.assertEqual(message, MISSING_KEY_MESSAGE)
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

    def test_http_error_is_reported_without_leaking_the_key(self):
        body = json.dumps({"error": {"message": "invalid api key test-key"}})
        poster = RecordingPoster([(401, body)])
        session = ChatSession(api_key="test-key", poster=poster)
        ok, message = session.ask("hello")
        self.assertFalse(ok)
        self.assertIn("API key was rejected", message)
        self.assertIn("game can still be played", message)
        self.assertNotIn("test-key", message)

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
