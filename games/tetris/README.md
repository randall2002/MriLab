# Tetris

A playable Tetris (俄罗斯方块) window. Pieces fall on a 10×20 board. You can move, rotate, and drop them, clear lines, score points, and restart after game over. A chat box sits beside the board. During a game you can type a message, and a cloud model answers in that box.

The game uses Python 3 and tkinter from the standard library. Chat uses DeepSeek's official Chat Completions HTTP API. No extra Python packages are required. On some Linux systems tkinter is installed separately, for example `sudo apt install python3-tk`.

## Run

From the repository root:

```bash
python games/tetris/tetris.py
```

If `python` is not available, use:

```bash
python3 games/tetris/tetris.py
```

A graphical display is required. Tetris itself does not need an API key. Chat needs `DEEPSEEK_API_KEY`, described below. If the key is missing or the network fails, the chat box shows the reason and the game can still be played.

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

## Chat

The chat panel is on the right of the Tetris window.

1. Click the chat box.
2. Type a message and press Enter, or click Send.
3. Keep playing. The piece continues to fall while the reply is on the way.
4. Click the board, or press Esc, when you want the game keys again. While the chat box is focused, letter keys and arrows type or move the cursor. They do not move, rotate, drop, pause, or restart the piece.

Chat keeps the conversation for the current game. Restarting with R starts a new game and clears that context.

The chat client calls DeepSeek's official Chat Completions API at `https://api.deepseek.com/chat/completions` and uses the `deepseek-flash` model. Thinking is turned off so replies come back quickly while a piece is falling. You can override the model with the optional `DEEPSEEK_MODEL` environment variable. DeepSeek's docs also list `deepseek-v4-pro`.

### Set the DeepSeek API key

DeepSeek's own API docs read the key from `DEEPSEEK_API_KEY`. Put the key in that environment variable. Do not paste the key into the source code, a commit, or a pull request.

If you already have a DeepSeek API key, set the variable and start the game from the same environment.

On Windows PowerShell, for the current window:

```powershell
$env:DEEPSEEK_API_KEY="your_api_key_here"
python games/tetris/tetris.py
```

On Windows Command Prompt, for the current window:

```bat
set DEEPSEEK_API_KEY=your_api_key_here
python games/tetris/tetris.py
```

To keep the key for later Windows terminals, set a user environment variable, then open a new terminal:

```powershell
setx DEEPSEEK_API_KEY "your_api_key_here"
```

You can also set it in Windows Settings: search for "environment variables", edit the user variables, add `DEEPSEEK_API_KEY`, and paste the key. After `setx` or the Settings change, close the old terminal and open a new one before starting Tetris.

On macOS or Linux:

```bash
export DEEPSEEK_API_KEY="your_api_key_here"
python3 games/tetris/tetris.py
```

The game reads the key from the environment when it starts. Restart the game after setting the variable.

### Get a DeepSeek API key

If you do not already have a key:

1. Create or sign in to an account at [https://platform.deepseek.com](https://platform.deepseek.com). The free DeepSeek chat app does not pay for API use.
2. Open Top up and add API credit if the account balance is empty.
3. Open API keys and create a new key. Copy it immediately. DeepSeek shows the full key only once.
4. Put the key in `DEEPSEEK_API_KEY` as described above.

## Tests

The rules can be checked without opening a window:

```bash
python3 games/tetris/test_engine.py
python3 games/tetris/test_chat.py
```

`test_chat.py` uses a fake HTTP poster. It does not call DeepSeek.

Key bindings, including Page Down and chat focus, can be checked when a graphical display is available:

```bash
python3 games/tetris/test_controls.py
```
