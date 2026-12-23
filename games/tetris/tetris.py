#!/usr/bin/env python3
"""Playable Tetris using the Python standard library (tkinter)."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow `python games/tetris/tetris.py` from the repository root.
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import tkinter as tk
    from tkinter import font as tkfont
except ImportError as exc:  # pragma: no cover - depends on the local Python build
    raise SystemExit(
        "Tetris needs tkinter, which ships with most Python installs.\n"
        "On Debian or Ubuntu, install it with: sudo apt install python3-tk"
    ) from exc

from engine import COLORS, COLS, ROWS, SHAPES, TetrisGame

CELL = 30
BOARD_PAD = 12
SIDEBAR = 180
BG = "#12141a"
PANEL = "#1c2030"
GRID = "#2a3144"
EMPTY = "#171b26"
TEXT = "#e8ecf4"
MUTED = "#9aa3b5"
ACCENT = "#7ec8ff"


class TetrisApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Tetris")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        self.game = TetrisGame()
        self._tick_id = None

        board_w = COLS * CELL
        board_h = ROWS * CELL
        width = BOARD_PAD * 2 + board_w + SIDEBAR
        height = BOARD_PAD * 2 + board_h

        self.canvas = tk.Canvas(
            root,
            width=width,
            height=height,
            bg=BG,
            highlightthickness=0,
        )
        self.canvas.pack()

        self.title_font = tkfont.Font(family="DejaVu Sans", size=16, weight="bold")
        self.label_font = tkfont.Font(family="DejaVu Sans", size=11)
        self.small_font = tkfont.Font(family="DejaVu Sans", size=9)

        self._bind_keys()
        self.redraw()
        self._schedule_tick()

    def _bind_keys(self):
        bindings = {
            "<Left>": lambda _e: self._act(self.game.move_left),
            "<Right>": lambda _e: self._act(self.game.move_right),
            "<Down>": lambda _e: self._act(self.game.soft_drop),
            "<Up>": lambda _e: self._act(self.game.rotate_clockwise),
            "<space>": lambda _e: self._act(self.game.hard_drop),
            "<Next>": lambda _e: self._act(self.game.hard_drop),
            "<KP_Next>": lambda _e: self._act(self.game.hard_drop),
            "z": lambda _e: self._act(self.game.rotate_counterclockwise),
            "Z": lambda _e: self._act(self.game.rotate_counterclockwise),
            "x": lambda _e: self._act(self.game.rotate_clockwise),
            "X": lambda _e: self._act(self.game.rotate_clockwise),
            "p": lambda _e: self._pause(),
            "P": lambda _e: self._pause(),
            "r": lambda _e: self._restart(),
            "R": lambda _e: self._restart(),
            "<Return>": lambda _e: self._restart_if_over(),
        }
        for sequence, handler in bindings.items():
            self.root.bind(sequence, handler)
        self.root.bind("<Escape>", lambda _e: self.root.destroy())

    def _act(self, action):
        if self.game.game_over:
            return
        action()
        self.redraw()

    def _pause(self):
        self.game.toggle_pause()
        self.redraw()

    def _restart(self):
        self.game.reset()
        self.redraw()
        self._schedule_tick()

    def _restart_if_over(self):
        if self.game.game_over:
            self._restart()

    def _schedule_tick(self):
        if self._tick_id is not None:
            self.root.after_cancel(self._tick_id)
        self._tick_id = self.root.after(self.game.drop_interval_ms(), self._on_tick)

    def _on_tick(self):
        self._tick_id = None
        if not self.game.paused and not self.game.game_over:
            self.game.tick()
            self.redraw()
        if not self.game.game_over:
            self._schedule_tick()

    def redraw(self):
        self.canvas.delete("all")
        origin_x = BOARD_PAD
        origin_y = BOARD_PAD
        board_w = COLS * CELL
        board_h = ROWS * CELL

        self.canvas.create_rectangle(
            origin_x - 2,
            origin_y - 2,
            origin_x + board_w + 2,
            origin_y + board_h + 2,
            outline=GRID,
            width=2,
        )

        for y in range(ROWS):
            for x in range(COLS):
                self._draw_cell(origin_x, origin_y, x, y, EMPTY, outline=GRID)

        for x, y, kind in self.game.occupied_cells():
            self._draw_cell(origin_x, origin_y, x, y, COLORS[kind])

        if self.game.current is not None and not self.game.game_over:
            current_cells = set(self.game.current.cells())
            for x, y in self.game.ghost_cells():
                if (x, y) not in current_cells and y >= 0:
                    self._draw_ghost(origin_x, origin_y, x, y, COLORS[self.game.current.kind])
            for x, y in self.game.current.cells():
                if y >= 0:
                    self._draw_cell(
                        origin_x, origin_y, x, y, COLORS[self.game.current.kind]
                    )

        self._draw_sidebar(origin_x + board_w + 16, origin_y)

        if self.game.paused and not self.game.game_over:
            self._draw_banner(origin_x, origin_y, board_w, board_h, "Paused", "Press P to resume")
        elif self.game.game_over:
            self._draw_banner(
                origin_x,
                origin_y,
                board_w,
                board_h,
                "Game over",
                "Press R or Enter to restart",
            )

    def _draw_cell(self, origin_x, origin_y, x, y, color, outline="#0b0d12"):
        x0 = origin_x + x * CELL
        y0 = origin_y + y * CELL
        self.canvas.create_rectangle(
            x0 + 1,
            y0 + 1,
            x0 + CELL - 1,
            y0 + CELL - 1,
            fill=color,
            outline=outline,
        )
        if color != EMPTY:
            self.canvas.create_rectangle(
                x0 + 4,
                y0 + 4,
                x0 + CELL - 10,
                y0 + 8,
                fill="#ffffff",
                outline="",
                stipple="gray50",
            )

    def _draw_ghost(self, origin_x, origin_y, x, y, color):
        x0 = origin_x + x * CELL
        y0 = origin_y + y * CELL
        self.canvas.create_rectangle(
            x0 + 3,
            y0 + 3,
            x0 + CELL - 3,
            y0 + CELL - 3,
            outline=color,
            width=2,
        )

    def _draw_sidebar(self, x, y):
        self.canvas.create_text(
            x, y, anchor="nw", text="TETRIS", fill=ACCENT, font=self.title_font
        )
        self.canvas.create_text(
            x,
            y + 36,
            anchor="nw",
            text=f"Score  {self.game.score}",
            fill=TEXT,
            font=self.label_font,
        )
        self.canvas.create_text(
            x,
            y + 58,
            anchor="nw",
            text=f"Lines  {self.game.lines}",
            fill=TEXT,
            font=self.label_font,
        )
        self.canvas.create_text(
            x,
            y + 80,
            anchor="nw",
            text=f"Level  {self.game.level}",
            fill=TEXT,
            font=self.label_font,
        )

        self.canvas.create_text(
            x, y + 118, anchor="nw", text="Next", fill=MUTED, font=self.label_font
        )
        self._draw_next(x, y + 142)

        controls = (
            "Controls",
            "← →    move",
            "↑ / X    rotate",
            "Z    rotate back",
            "↓    soft drop",
            "Space    hard drop",
            "PgDn    hard drop",
            "P    pause",
            "R    restart",
            "Esc    quit",
        )
        top = y + 250
        for index, line in enumerate(controls):
            fill = MUTED if index == 0 else TEXT
            self.canvas.create_text(
                x,
                top + index * 18,
                anchor="nw",
                text=line,
                fill=fill,
                font=self.small_font,
            )

    def _draw_next(self, x, y):
        box = 4 * 18
        self.canvas.create_rectangle(x, y, x + box, y + box, fill=PANEL, outline=GRID)
        kind = self.game.next_kind
        cells = SHAPES[kind][0]
        min_x = min(cx for cx, _ in cells)
        max_x = max(cx for cx, _ in cells)
        min_y = min(cy for _, cy in cells)
        max_y = max(cy for _, cy in cells)
        piece_w = (max_x - min_x + 1) * 18
        piece_h = (max_y - min_y + 1) * 18
        offset_x = x + (box - piece_w) / 2 - min_x * 18
        offset_y = y + (box - piece_h) / 2 - min_y * 18
        for cx, cy in cells:
            x0 = offset_x + cx * 18
            y0 = offset_y + cy * 18
            self.canvas.create_rectangle(
                x0 + 1,
                y0 + 1,
                x0 + 17,
                y0 + 17,
                fill=COLORS[kind],
                outline="#0b0d12",
            )

    def _draw_banner(self, origin_x, origin_y, board_w, board_h, title, subtitle):
        self.canvas.create_rectangle(
            origin_x,
            origin_y + board_h / 2 - 46,
            origin_x + board_w,
            origin_y + board_h / 2 + 46,
            fill="#0b0d12",
            outline=ACCENT,
        )
        self.canvas.create_text(
            origin_x + board_w / 2,
            origin_y + board_h / 2 - 12,
            text=title,
            fill=TEXT,
            font=self.title_font,
        )
        self.canvas.create_text(
            origin_x + board_w / 2,
            origin_y + board_h / 2 + 16,
            text=subtitle,
            fill=MUTED,
            font=self.small_font,
        )


def main():
    root = tk.Tk()
    TetrisApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
