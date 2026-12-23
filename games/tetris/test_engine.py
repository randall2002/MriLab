#!/usr/bin/env python3
"""Unit tests for Tetris rules. These tests do not open a window."""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine import COLS, ROWS, TetrisGame


class TetrisEngineTests(unittest.TestCase):
    def make_game(self):
        return TetrisGame(rng=random.Random(0))

    def test_new_game_spawns_a_piece(self):
        game = self.make_game()
        self.assertFalse(game.game_over)
        self.assertIsNotNone(game.current)
        self.assertEqual(game.score, 0)
        self.assertEqual(game.lines, 0)
        self.assertEqual(len(game.current.cells()), 4)

    def test_move_left_and_right(self):
        game = self.make_game()
        start_x = game.current.x
        self.assertTrue(game.move_left())
        self.assertEqual(game.current.x, start_x - 1)
        self.assertTrue(game.move_right())
        self.assertEqual(game.current.x, start_x)

    def test_cannot_move_through_the_wall(self):
        game = self.make_game()
        for _ in range(COLS):
            game.move_left()
        blocked_x = game.current.x
        self.assertFalse(game.move_left())
        self.assertEqual(game.current.x, blocked_x)
        for x, _y in game.current.cells():
            self.assertGreaterEqual(x, 0)

    def test_rotate_changes_orientation(self):
        game = self.make_game()
        game.current.kind = "T"
        game.current.rotation = 0
        game.current.x = 3
        game.current.y = 0
        before = game.current.cells()
        self.assertTrue(game.rotate_clockwise())
        self.assertEqual(game.current.rotation, 1)
        self.assertNotEqual(game.current.cells(), before)

    def test_hard_drop_locks_and_spawns_the_next_piece(self):
        game = self.make_game()
        first = game.current.kind
        next_kind = game.next_kind
        game.hard_drop()
        self.assertTrue(any(kind == first for _x, _y, kind in game.occupied_cells()))
        self.assertEqual(game.current.kind, next_kind)
        self.assertGreater(game.score, 0)

    def test_soft_drop_moves_down_or_locks(self):
        game = self.make_game()
        start_y = game.current.y
        self.assertTrue(game.soft_drop())
        self.assertEqual(game.current.y, start_y + 1)

    def test_hard_drop_lands_on_the_floor_in_one_action(self):
        game = self.make_game()
        first = game.current.kind
        ghost = game.ghost_cells()
        game.hard_drop()
        locked = {(x, y) for x, y, kind in game.occupied_cells() if kind == first}
        self.assertEqual(locked, set(ghost))
        self.assertIsNotNone(game.current)
        self.assertNotEqual(set(game.current.cells()), set(ghost))

    def test_full_line_is_cleared_and_scored(self):
        game = self.make_game()
        game.board[ROWS - 1] = ["I"] * COLS
        game.board[ROWS - 2][0] = "O"
        game.current.kind = "O"
        game.current.rotation = 0
        game.current.x = 3
        game.current.y = ROWS - 2
        # Drop the O piece onto the nearly empty stack so the filled row clears.
        game.hard_drop()
        self.assertEqual(game.lines, 1)
        self.assertGreaterEqual(game.score, 100)
        self.assertIsNone(game.board[ROWS - 1][1])
        self.assertEqual(game.board[ROWS - 1][0], "O")

    def test_game_over_when_spawn_is_blocked(self):
        game = self.make_game()
        for y in range(ROWS):
            game.board[y] = ["Z"] * COLS
        game.next_kind = "T"
        game._spawn()
        self.assertTrue(game.game_over)

    def test_restart_clears_the_board_and_score(self):
        game = self.make_game()
        game.hard_drop()
        game.score = 250
        game.lines = 3
        game.reset()
        self.assertEqual(game.score, 0)
        self.assertEqual(game.lines, 0)
        self.assertFalse(game.game_over)
        self.assertEqual(game.occupied_cells(), [])
        self.assertIsNotNone(game.current)

    def test_pause_blocks_movement(self):
        game = self.make_game()
        start_x = game.current.x
        game.toggle_pause()
        self.assertTrue(game.paused)
        self.assertFalse(game.move_left())
        self.assertEqual(game.current.x, start_x)


if __name__ == "__main__":
    unittest.main()
