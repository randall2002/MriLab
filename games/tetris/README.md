# Tetris

A playable Tetris (俄罗斯方块) window. Pieces fall on a 10×20 board. You can move, rotate, and drop them, clear lines, score points, and restart after game over. A chat box sits beside the board. During a game you can type a message, and a cloud model answers in that box.

The game uses Python 3 and tkinter from the standard library. Chat uses the OpenAI Chat Completions HTTP API. No extra Python packages are required. On some Linux systems tkinter is installed separately, for example `sudo apt install python3-tk`.

## Run

From the repository root:

```bash
python games/tetris/tetris.py
```

If `python` is not available, use:

```bash
python3 games/tetris/tetris.py
```

A graphical display is required. Tetris itself does not need an API key. Chat needs `OPENAI_API_KEY`, described below. If the key is missing or the network fails, the chat box shows the reason and the game can still be played.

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

The chat client calls OpenAI's Chat Completions API at `https://api.openai.com/v1/chat/completions` and uses the `gpt-6-luna` model. That service was chosen because its HTTP chat interface is widely used and documented. You can override the model with the optional `OPENAI_MODEL` environment variable.

### Get an OpenAI API key

1. Create or sign in to an account at [https://platform.openai.com](https://platform.openai.com). A ChatGPT subscription does not pay for API use.
2. Open billing on the platform and add API credits if the account has none.
3. Open [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys) and create a secret key. Copy it immediately. OpenAI shows the full key only once.
4. Put the key in the `OPENAI_API_KEY` environment variable. Do not paste the key into the source code, a commit, or a pull request.

On macOS or Linux:

```bash
export OPENAI_API_KEY="your_api_key_here"
python3 games/tetris/tetris.py
```

On Windows PowerShell:

```powershell
$env:OPENAI_API_KEY="your_api_key_here"
python games/tetris/tetris.py
```

The game reads the key from the environment when it starts. Restart the game after setting the variable.

## Tests

The rules can be checked without opening a window:

```bash
python3 games/tetris/test_engine.py
python3 games/tetris/test_chat.py
```

`test_chat.py` uses a fake HTTP poster. It does not call OpenAI.

Key bindings, including Page Down and chat focus, can be checked when a graphical display is available:

```bash
python3 games/tetris/test_controls.py
```
