# Tetris

A playable Tetris (俄罗斯方块) window. Pieces fall on a 10×20 board. You can move, rotate, and drop them, clear lines, score points, and restart after game over.

The game uses Python 3 and tkinter from the standard library. No extra Python packages are required. On some Linux systems tkinter is installed separately, for example `sudo apt install python3-tk`.

## Run

From the repository root:

```bash
python games/tetris/tetris.py
```

If `python` is not available, use:

```bash
python3 games/tetris/tetris.py
```

A graphical display is required.

## Controls

| Key | Action |
| --- | --- |
| Left / Right | Move the piece |
| Up or X | Rotate clockwise |
| Z | Rotate counterclockwise |
| Down | Soft drop |
| Space or Page Down | Hard drop |
| P | Pause or resume |
| R | Restart |
| Enter | Restart after game over |
| Esc | Quit |

Clearing lines adds to the score. The level rises every 10 lines, and pieces fall faster.

## Tests

The rules can be checked without opening a window:

```bash
python3 games/tetris/test_engine.py
```

Key bindings, including Page Down, can be checked when a graphical display is available:

```bash
python3 games/tetris/test_controls.py
```
