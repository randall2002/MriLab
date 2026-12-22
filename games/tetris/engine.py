"""Tetris rules: board, pieces, movement, line clears, and scoring."""

from __future__ import annotations

import random
from dataclasses import dataclass

COLS = 10
ROWS = 20

# Cell offsets for each rotation, origin at the top-left of the piece box.
# y increases downward. Spawn orientation is rotation 0.
SHAPES = {
    "I": (
        ((0, 1), (1, 1), (2, 1), (3, 1)),
        ((2, 0), (2, 1), (2, 2), (2, 3)),
        ((0, 2), (1, 2), (2, 2), (3, 2)),
        ((1, 0), (1, 1), (1, 2), (1, 3)),
    ),
    "O": (
        ((1, 0), (2, 0), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (2, 1)),
    ),
    "T": (
        ((1, 0), (0, 1), (1, 1), (2, 1)),
        ((1, 0), (1, 1), (2, 1), (1, 2)),
        ((0, 1), (1, 1), (2, 1), (1, 2)),
        ((1, 0), (0, 1), (1, 1), (1, 2)),
    ),
    "S": (
        ((1, 0), (2, 0), (0, 1), (1, 1)),
        ((1, 0), (1, 1), (2, 1), (2, 2)),
        ((1, 1), (2, 1), (0, 2), (1, 2)),
        ((0, 0), (0, 1), (1, 1), (1, 2)),
    ),
    "Z": (
        ((0, 0), (1, 0), (1, 1), (2, 1)),
        ((2, 0), (1, 1), (2, 1), (1, 2)),
        ((0, 1), (1, 1), (1, 2), (2, 2)),
        ((1, 0), (0, 1), (1, 1), (0, 2)),
    ),
    "J": (
        ((0, 0), (0, 1), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (1, 2)),
        ((0, 1), (1, 1), (2, 1), (2, 2)),
        ((1, 0), (1, 1), (0, 2), (1, 2)),
    ),
    "L": (
        ((2, 0), (0, 1), (1, 1), (2, 1)),
        ((1, 0), (1, 1), (1, 2), (2, 2)),
        ((0, 1), (1, 1), (2, 1), (0, 2)),
        ((0, 0), (1, 0), (1, 1), (1, 2)),
    ),
}

COLORS = {
    "I": "#00e5e5",
    "O": "#f0d000",
    "T": "#b44cff",
    "S": "#3dcc3d",
    "Z": "#e23b3b",
    "J": "#3b6cff",
    "L": "#f08a1a",
}

LINE_SCORES = {1: 100, 2: 300, 3: 500, 4: 800}

# Super Rotation System wall kicks, converted to y-down coordinates.
KICKS_JLSTZ = {
    (0, 1): ((0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)),
    (1, 0): ((0, 0), (1, 0), (1, 1), (0, -2), (1, -2)),
    (1, 2): ((0, 0), (1, 0), (1, 1), (0, -2), (1, -2)),
    (2, 1): ((0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)),
    (2, 3): ((0, 0), (1, 0), (1, -1), (0, 2), (1, 2)),
    (3, 2): ((0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)),
    (3, 0): ((0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)),
    (0, 3): ((0, 0), (1, 0), (1, -1), (0, 2), (1, 2)),
}

KICKS_I = {
    (0, 1): ((0, 0), (-2, 0), (1, 0), (-2, 1), (1, -2)),
    (1, 0): ((0, 0), (2, 0), (-1, 0), (2, -1), (-1, 2)),
    (1, 2): ((0, 0), (-1, 0), (2, 0), (-1, -2), (2, 1)),
    (2, 1): ((0, 0), (1, 0), (-2, 0), (1, 2), (-2, -1)),
    (2, 3): ((0, 0), (2, 0), (-1, 0), (2, -1), (-1, 2)),
    (3, 2): ((0, 0), (-2, 0), (1, 0), (-2, 1), (1, -2)),
    (3, 0): ((0, 0), (1, 0), (-2, 0), (1, 2), (-2, -1)),
    (0, 3): ((0, 0), (-1, 0), (2, 0), (-1, -2), (2, 1)),
}

PIECE_KINDS = tuple(SHAPES)


@dataclass
class Piece:
    kind: str
    rotation: int
    x: int
    y: int

    def cells(self):
        return [
            (self.x + dx, self.y + dy) for dx, dy in SHAPES[self.kind][self.rotation]
        ]

    def moved(self, dx, dy):
        return Piece(self.kind, self.rotation, self.x + dx, self.y + dy)

    def rotated(self, rotation, dx=0, dy=0):
        return Piece(self.kind, rotation, self.x + dx, self.y + dy)


class TetrisGame:
    """A 10x20 Tetris board with a 7-bag randomizer."""

    def __init__(self, rng=None):
        self.rng = rng if rng is not None else random.Random()
        self.reset()

    def reset(self):
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.bag = []
        self.score = 0
        self.lines = 0
        self.level = 1
        self.game_over = False
        self.paused = False
        self.next_kind = self._draw()
        self.current = None
        self._spawn()

    def drop_interval_ms(self):
        """Gravity delay. Higher levels fall faster."""
        return max(80, 800 - (self.level - 1) * 70)

    def toggle_pause(self):
        if not self.game_over:
            self.paused = not self.paused
        return self.paused

    def move_left(self):
        return self._shift(-1, 0)

    def move_right(self):
        return self._shift(1, 0)

    def rotate_clockwise(self):
        return self._rotate(1)

    def rotate_counterclockwise(self):
        return self._rotate(-1)

    def soft_drop(self):
        """Move down one row. Lock the piece if it cannot fall."""
        if not self._can_act():
            return False
        if self._shift(0, 1):
            self.score += 1
            return True
        self._lock()
        return False

    def hard_drop(self):
        """Drop the current piece to the stack and lock it."""
        if not self._can_act():
            return 0
        distance = 0
        while self._shift(0, 1):
            distance += 1
        self.score += distance * 2
        self._lock()
        return distance

    def tick(self):
        """Apply one gravity step. Lock the piece if it cannot fall."""
        if not self._can_act():
            return False
        if self._shift(0, 1):
            return True
        self._lock()
        return False

    def ghost_cells(self):
        """Cells where the current piece would land after a hard drop."""
        if self.current is None:
            return []
        piece = self.current
        while self._fits(piece.moved(0, 1)):
            piece = piece.moved(0, 1)
        return piece.cells()

    def occupied_cells(self):
        cells = []
        for y, row in enumerate(self.board):
            for x, kind in enumerate(row):
                if kind is not None:
                    cells.append((x, y, kind))
        return cells

    def _can_act(self):
        return (
            not self.game_over
            and not self.paused
            and self.current is not None
        )

    def _draw(self):
        if not self.bag:
            self.bag = list(PIECE_KINDS)
            self.rng.shuffle(self.bag)
        return self.bag.pop()

    def _spawn(self):
        kind = self.next_kind
        self.next_kind = self._draw()
        self.current = Piece(kind, 0, 3, 0)
        if not self._fits(self.current):
            self.game_over = True

    def _fits(self, piece):
        for x, y in piece.cells():
            if x < 0 or x >= COLS or y >= ROWS:
                return False
            if y >= 0 and self.board[y][x] is not None:
                return False
        return True

    def _shift(self, dx, dy):
        if not self._can_act():
            return False
        moved = self.current.moved(dx, dy)
        if not self._fits(moved):
            return False
        self.current = moved
        return True

    def _rotate(self, direction):
        if not self._can_act():
            return False
        if self.current.kind == "O":
            return True
        new_rotation = (self.current.rotation + direction) % 4
        kicks = KICKS_I if self.current.kind == "I" else KICKS_JLSTZ
        for dx, dy in kicks[(self.current.rotation, new_rotation)]:
            candidate = self.current.rotated(new_rotation, dx, dy)
            if self._fits(candidate):
                self.current = candidate
                return True
        return False

    def _lock(self):
        if self.current is None:
            return
        for x, y in self.current.cells():
            if y < 0:
                self.game_over = True
                return
            self.board[y][x] = self.current.kind
        cleared = self._clear_lines()
        if cleared:
            self.lines += cleared
            self.score += LINE_SCORES[cleared] * self.level
            self.level = self.lines // 10 + 1
        self._spawn()

    def _clear_lines(self):
        remaining = [row for row in self.board if any(cell is None for cell in row)]
        cleared = ROWS - len(remaining)
        while len(remaining) < ROWS:
            remaining.insert(0, [None] * COLS)
        self.board = remaining
        return cleared
