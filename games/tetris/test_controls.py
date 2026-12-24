#!/usr/bin/env python3
"""Check Tetris key bindings, including Page Down hard drop and chat focus."""

import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import tkinter as tk
except ImportError:  # pragma: no cover
    tk = None

from chat import (
    ECNU_MISSING_KEY_MESSAGE,
    MISSING_KEY_MESSAGE,
    PROVIDER_DEEPSEEK,
    PROVIDER_ECNU,
    ChatSession,
)
from tetris import TetrisApp


def completion_body(text):
    return json.dumps({"choices": [{"message": {"content": text}}]})


@unittest.skipIf(tk is None, "tkinter is required for control tests")
class TetrisControlTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:  # pragma: no cover - headless environments
            self.skipTest(f"no graphical display: {exc}")
        self.app = TetrisApp(
            self.root, chat=ChatSession(environ={}, poster=self._no_network)
        )
        if self.app._tick_id is not None:
            self.root.after_cancel(self.app._tick_id)
            self.app._tick_id = None
        self.root.deiconify()
        self.root.focus_force()
        self.root.update()

    def tearDown(self):
        if getattr(self, "root", None) is not None:
            self.root.destroy()

    def _no_network(self, url, headers, payload, timeout):
        raise AssertionError("control tests must not call the cloud service")

    def press(self, sequence):
        self.root.focus_force()
        self.app.canvas.focus_set()
        self.root.update()
        self.root.event_generate(sequence, when="now")
        self.root.update()

    def press_in_chat(self, sequence):
        self.app.chat_entry.focus_force()
        self.root.update()
        self.app.chat_entry.event_generate(sequence, when="now")
        self.root.update()

    def test_down_soft_drops_one_row(self):
        start_y = self.app.game.current.y
        self.press("<Down>")
        self.assertEqual(self.app.game.current.y, start_y + 1)
        self.assertEqual(self.app.game.occupied_cells(), [])

    def test_space_hard_drops_and_locks(self):
        first = self.app.game.current.kind
        ghost = set(self.app.game.ghost_cells())
        self.press("<space>")
        locked = {
            (x, y) for x, y, kind in self.app.game.occupied_cells() if kind == first
        }
        self.assertEqual(locked, ghost)

    def test_page_down_hard_drops_and_locks(self):
        first = self.app.game.current.kind
        ghost = set(self.app.game.ghost_cells())
        start_y = self.app.game.current.y
        self.press("<Next>")
        locked = {
            (x, y) for x, y, kind in self.app.game.occupied_cells() if kind == first
        }
        self.assertEqual(locked, ghost)
        self.assertNotEqual(self.app.game.current.y, start_y + 1)
        self.assertGreater(len(self.app.game.occupied_cells()), 0)

    def test_missing_key_is_shown_in_the_chat_box(self):
        self.assertIn(MISSING_KEY_MESSAGE, self.app.chat_text())

    def test_typing_in_chat_does_not_trigger_game_controls(self):
        start_x = self.app.game.current.x
        start_y = self.app.game.current.y
        start_rotation = self.app.game.current.rotation
        self.press_in_chat("p")
        self.press_in_chat("r")
        self.press_in_chat("z")
        self.press_in_chat("x")
        self.press_in_chat("<space>")
        self.press_in_chat("<Left>")
        self.press_in_chat("<Right>")
        self.press_in_chat("<Down>")
        self.assertFalse(self.app.game.paused)
        self.assertEqual(self.app.game.current.x, start_x)
        self.assertEqual(self.app.game.current.y, start_y)
        self.assertEqual(self.app.game.current.rotation, start_rotation)
        self.assertEqual(self.app.game.occupied_cells(), [])
        typed = self.app.chat_entry.get()
        self.assertIn("p", typed)
        self.assertIn("z", typed)

    def test_chat_without_a_key_leaves_the_game_playable(self):
        self.app.chat_entry.focus_force()
        self.app.chat_entry.insert(0, "hello")
        self.app._send_chat()
        self.root.update()
        self.assertIn("You: hello", self.app.chat_text())
        self.assertIn(MISSING_KEY_MESSAGE, self.app.chat_text())
        start_y = self.app.game.current.y
        self.press("<Down>")
        self.assertEqual(self.app.game.current.y, start_y + 1)

    def test_restart_clears_chat_for_the_new_game(self):
        self.app.chat_entry.insert(0, "keep this")
        self.app._send_chat()
        self.assertIn("You: keep this", self.app.chat_text())
        self.press("r")
        self.assertNotIn("You: keep this", self.app.chat_text())
        self.assertEqual(self.app.chat.history, [])

    def test_provider_choice_defaults_to_deepseek(self):
        self.assertEqual(self.app.provider_var.get(), PROVIDER_DEEPSEEK)
        self.assertEqual(self.app.chat.provider, PROVIDER_DEEPSEEK)
        labels = [button.cget("text") for button in self.app.provider_buttons]
        self.assertEqual(labels, ["DeepSeek", "ECNU"])

    def test_choosing_ecnu_without_a_key_shows_the_reason_and_keeps_playing(self):
        self.app.provider_buttons[1].invoke()
        self.root.update()
        self.assertEqual(self.app.provider_var.get(), PROVIDER_ECNU)
        self.assertEqual(self.app.chat.provider, PROVIDER_ECNU)
        self.assertIn(ECNU_MISSING_KEY_MESSAGE, self.app.chat_text())
        self.app.chat_entry.focus_force()
        self.app.chat_entry.insert(0, "hello")
        self.app._send_chat()
        self.root.update()
        self.assertIn("You: hello", self.app.chat_text())
        self.assertIn(ECNU_MISSING_KEY_MESSAGE, self.app.chat_text())
        start_y = self.app.game.current.y
        self.press("<Down>")
        self.assertEqual(self.app.game.current.y, start_y + 1)

    def test_choosing_a_provider_does_not_trigger_game_controls(self):
        start_x = self.app.game.current.x
        start_y = self.app.game.current.y
        self.app.provider_buttons[1].focus_force()
        self.root.update()
        self.app.provider_buttons[1].event_generate("p", when="now")
        self.app.provider_buttons[1].event_generate("<Left>", when="now")
        self.root.update()
        self.assertFalse(self.app.game.paused)
        self.assertEqual(self.app.game.current.x, start_x)
        self.assertEqual(self.app.game.current.y, start_y)


@unittest.skipIf(tk is None, "tkinter is required for control tests")
class TetrisChatWaitTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:  # pragma: no cover
            self.skipTest(f"no graphical display: {exc}")

        def slow_poster(url, headers, payload, timeout):
            time.sleep(0.7)
            return 200, completion_body("still playing")

        self.app = TetrisApp(
            self.root, chat=ChatSession(api_key="test-key", poster=slow_poster)
        )
        self.root.deiconify()
        self.root.update()

    def tearDown(self):
        if getattr(self, "root", None) is not None:
            self.root.destroy()

    def _pump(self, seconds):
        deadline = time.time() + seconds
        while time.time() < deadline:
            self.root.update()
            time.sleep(0.02)

    def test_game_keeps_falling_while_waiting_for_a_reply(self):
        start_y = self.app.game.current.y
        self.app.chat_entry.insert(0, "hello")
        self.app._send_chat()
        self._pump(0.2)
        self.assertTrue(self.app._chat_busy)
        self.assertNotIn("still playing", self.app.chat_text())

        self._pump(1.0)
        self.assertGreater(self.app.game.current.y, start_y)

        deadline = time.time() + 2.0
        while time.time() < deadline and "still playing" not in self.app.chat_text():
            self.root.update()
            time.sleep(0.02)
        self.assertIn("Assistant: still playing", self.app.chat_text())
        self.assertFalse(self.app._chat_busy)

    def test_network_failure_is_shown_and_game_continues(self):
        def failing_poster(url, headers, payload, timeout):
            raise OSError("offline")

        self.app.chat = ChatSession(api_key="test-key", poster=failing_poster)
        self.app.chat_entry.insert(0, "hello")
        self.app._send_chat()
        deadline = time.time() + 2.0
        while time.time() < deadline and "network error" not in self.app.chat_text():
            self.root.update()
            time.sleep(0.02)
        self.assertIn("network error", self.app.chat_text())
        self.assertIn("game can still be played", self.app.chat_text())
        start_y = self.app.game.current.y
        self.app.canvas.focus_set()
        self.root.event_generate("<Down>", when="now")
        self.root.update()
        self.assertEqual(self.app.game.current.y, start_y + 1)


if __name__ == "__main__":
    unittest.main()
