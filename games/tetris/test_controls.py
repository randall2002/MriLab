#!/usr/bin/env python3
"""Check Tetris key bindings, including Page Down hard drop."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import tkinter as tk
except ImportError:  # pragma: no cover
    tk = None

from tetris import TetrisApp


@unittest.skipIf(tk is None, "tkinter is required for control tests")
class TetrisControlTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:  # pragma: no cover - headless environments
            self.skipTest(f"no graphical display: {exc}")
        self.app = TetrisApp(self.root)
        if self.app._tick_id is not None:
            self.root.after_cancel(self.app._tick_id)
            self.app._tick_id = None
        self.root.deiconify()
        self.root.focus_force()
        self.root.update()

    def tearDown(self):
        if getattr(self, "root", None) is not None:
            self.root.destroy()

    def press(self, sequence):
        self.root.focus_force()
        self.root.event_generate(sequence, when="now")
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


if __name__ == "__main__":
    unittest.main()
