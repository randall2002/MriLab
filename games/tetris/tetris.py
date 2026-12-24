#!/usr/bin/env python3
"""Playable Tetris using the Python standard library (tkinter)."""

from __future__ import annotations

import queue
import sys
import threading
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

from chat import PROVIDER_DEEPSEEK, PROVIDER_ECNU, ChatSession
from engine import COLORS, COLS, ROWS, SHAPES, TetrisGame

CELL = 30
BOARD_PAD = 12
SIDEBAR = 180
CHAT_WIDTH = 280
BG = "#12141a"
PANEL = "#1c2030"
GRID = "#2a3144"
EMPTY = "#171b26"
TEXT = "#e8ecf4"
MUTED = "#9aa3b5"
ACCENT = "#7ec8ff"
CHAT_POLL_MS = 50


def _chat_font_family(root):
    families = set(tkfont.families(root))
    for name in (
        "Noto Sans CJK TC",
        "Noto Sans CJK SC",
        "Noto Sans CJK JP",
        "WenQuanYi Micro Hei",
        "Droid Sans Fallback",
        "DejaVu Sans",
    ):
        if name in families:
            return name
    return "TkDefaultFont"


class TetrisApp:
    def __init__(self, root, chat=None):
        self.root = root
        self.root.title("Tetris")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        self.game = TetrisGame()
        self.chat = chat if chat is not None else ChatSession()
        self._tick_id = None
        self._chat_busy = False
        self._chat_generation = 0
        self._chat_results = queue.Queue()

        board_w = COLS * CELL
        board_h = ROWS * CELL
        width = BOARD_PAD * 2 + board_w + SIDEBAR
        height = BOARD_PAD * 2 + board_h

        body = tk.Frame(root, bg=BG)
        body.pack()

        self.canvas = tk.Canvas(
            body,
            width=width,
            height=height,
            bg=BG,
            highlightthickness=0,
        )
        self.canvas.pack(side=tk.LEFT)
        self.canvas.bind("<Button-1>", self._focus_game)

        self.title_font = tkfont.Font(family="DejaVu Sans", size=16, weight="bold")
        self.label_font = tkfont.Font(family="DejaVu Sans", size=11)
        self.small_font = tkfont.Font(family="DejaVu Sans", size=9)
        chat_family = _chat_font_family(root)
        self.chat_font = tkfont.Font(family=chat_family, size=10)
        self.chat_title_font = tkfont.Font(family=chat_family, size=12, weight="bold")

        self._build_chat(body, height)
        self._bind_keys()
        self._show_chat_intro()
        self.redraw()
        self._schedule_tick()
        self.canvas.focus_set()

    def _build_chat(self, parent, height):
        panel = tk.Frame(parent, bg=PANEL, width=CHAT_WIDTH, height=height)
        panel.pack(side=tk.LEFT, fill=tk.Y)
        panel.pack_propagate(False)

        tk.Label(
            panel,
            text="Chat",
            bg=PANEL,
            fg=ACCENT,
            font=self.chat_title_font,
            anchor="w",
        ).pack(fill=tk.X, padx=10, pady=(10, 4))

        provider_row = tk.Frame(panel, bg=PANEL)
        provider_row.pack(fill=tk.X, padx=10, pady=(0, 4))
        tk.Label(
            provider_row,
            text="Provider",
            bg=PANEL,
            fg=MUTED,
            font=self.small_font,
            anchor="w",
        ).pack(side=tk.LEFT)
        self.provider_var = tk.StringVar(value=self.chat.provider)
        self.provider_buttons = []
        for provider_id, label in (
            (PROVIDER_DEEPSEEK, "DeepSeek"),
            (PROVIDER_ECNU, "ECNU"),
        ):
            button = tk.Radiobutton(
                provider_row,
                text=label,
                value=provider_id,
                variable=self.provider_var,
                command=self._on_provider_change,
                bg=PANEL,
                fg=TEXT,
                selectcolor=EMPTY,
                activebackground=PANEL,
                activeforeground=ACCENT,
                highlightthickness=0,
                font=self.small_font,
            )
            button.pack(side=tk.LEFT, padx=(8, 0))
            self.provider_buttons.append(button)

        self.chat_status = tk.Label(
            panel,
            text="",
            bg=PANEL,
            fg=MUTED,
            font=self.small_font,
            anchor="w",
            wraplength=CHAT_WIDTH - 24,
            justify=tk.LEFT,
        )
        self.chat_status.pack(fill=tk.X, padx=10)

        history_frame = tk.Frame(panel, bg=PANEL)
        history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)

        scrollbar = tk.Scrollbar(history_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_history = tk.Text(
            history_frame,
            bg=EMPTY,
            fg=TEXT,
            insertbackground=TEXT,
            font=self.chat_font,
            wrap=tk.WORD,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=GRID,
            highlightcolor=ACCENT,
            yscrollcommand=scrollbar.set,
            state=tk.DISABLED,
            padx=6,
            pady=6,
        )
        self.chat_history.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.chat_history.yview)
        self.chat_history.tag_configure("you", foreground=ACCENT)
        self.chat_history.tag_configure("assistant", foreground=TEXT)
        self.chat_history.tag_configure("system", foreground=MUTED)

        input_row = tk.Frame(panel, bg=PANEL)
        input_row.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.chat_entry = tk.Entry(
            input_row,
            bg=EMPTY,
            fg=TEXT,
            insertbackground=TEXT,
            font=self.chat_font,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=GRID,
            highlightcolor=ACCENT,
        )
        self.chat_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4)
        self.chat_send = tk.Button(
            input_row,
            text="Send",
            command=self._send_chat,
            bg=GRID,
            fg=TEXT,
            activebackground=ACCENT,
            activeforeground=BG,
            relief=tk.FLAT,
            padx=8,
        )
        self.chat_send.pack(side=tk.LEFT, padx=(6, 0))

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
            self.root.bind(sequence, lambda event, h=handler: self._on_game_key(event, h))
        self.root.bind("<Escape>", self._on_escape)
        self.chat_entry.bind("<Return>", self._on_chat_return)
        self.chat_entry.bind("<Escape>", self._on_escape)

    def _chat_has_focus(self):
        widget = self.root.focus_get()
        return widget in (
            self.chat_entry,
            self.chat_history,
            self.chat_send,
            *self.provider_buttons,
        )

    def _on_provider_change(self):
        provider = self.provider_var.get()
        if provider == self.chat.provider:
            return
        self.chat.set_provider(provider)
        self._reset_chat()

    def _on_game_key(self, _event, handler):
        if self._chat_has_focus():
            return
        handler(_event)

    def _on_chat_return(self, _event):
        self._send_chat()
        return "break"

    def _on_escape(self, _event):
        if self._chat_has_focus():
            self._focus_game()
            return "break"
        self.root.destroy()

    def _focus_game(self, _event=None):
        self.canvas.focus_set()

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
        self._reset_chat()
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
            "Chat   click box",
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

    def _show_chat_intro(self):
        if self.chat.has_api_key():
            self._append_chat(
                "Chat",
                "Choose DeepSeek or ECNU above. "
                "Click the box, type a message, and press Enter. "
                "The game keeps running while a reply arrives. "
                "Click the board to use the game keys again.",
                tag="system",
            )
        else:
            self._append_chat("Chat", self.chat.missing_key_message(), tag="system")

    def _reset_chat(self):
        self._chat_generation += 1
        self._chat_busy = False
        while True:
            try:
                self._chat_results.get_nowait()
            except queue.Empty:
                break
        self.chat.reset()
        self.chat_entry.delete(0, tk.END)
        self.chat_history.configure(state=tk.NORMAL)
        self.chat_history.delete("1.0", tk.END)
        self.chat_history.configure(state=tk.DISABLED)
        self._set_chat_busy(False)
        self._show_chat_intro()

    def _append_chat(self, speaker, text, tag="assistant"):
        self.chat_history.configure(state=tk.NORMAL)
        if self.chat_history.index("end-1c") != "1.0":
            self.chat_history.insert(tk.END, "\n\n")
        self.chat_history.insert(tk.END, f"{speaker}: ", tag)
        self.chat_history.insert(tk.END, text, tag)
        self.chat_history.configure(state=tk.DISABLED)
        self.chat_history.see(tk.END)

    def chat_text(self):
        return self.chat_history.get("1.0", tk.END)

    def _set_chat_busy(self, busy):
        self._chat_busy = busy
        self.chat_send.configure(state=tk.DISABLED if busy else tk.NORMAL)
        self.chat_status.configure(text="Waiting for a reply…" if busy else "")

    def _send_chat(self):
        if self._chat_busy:
            return
        text = self.chat_entry.get().strip()
        if not text:
            return
        self.chat_entry.delete(0, tk.END)
        self._append_chat("You", text, tag="you")
        if not self.chat.has_api_key():
            self._append_chat("Chat", self.chat.missing_key_message(), tag="system")
            return

        self._set_chat_busy(True)
        generation = self._chat_generation

        def worker():
            ok, result = self.chat.ask(text)
            self._chat_results.put((generation, ok, result))

        threading.Thread(target=worker, daemon=True).start()
        self.root.after(CHAT_POLL_MS, self._poll_chat)

    def _poll_chat(self):
        try:
            generation, ok, result = self._chat_results.get_nowait()
        except queue.Empty:
            if self._chat_busy:
                self.root.after(CHAT_POLL_MS, self._poll_chat)
            return
        if generation != self._chat_generation:
            if self._chat_busy:
                self.root.after(CHAT_POLL_MS, self._poll_chat)
            return
        self._set_chat_busy(False)
        tag = "assistant" if ok else "system"
        speaker = "Assistant" if ok else "Chat"
        self._append_chat(speaker, result, tag=tag)


def main():
    root = tk.Tk()
    TetrisApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
