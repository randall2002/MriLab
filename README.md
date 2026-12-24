# MriLab

MriLab is a small starter project for basic MRI processing. Its first program prints a single greeting. A standard brain MRI is kept in `data/` and can be loaded and displayed from the command line.

## Run the greeting

You need Python 3. From the repository root:

```bash
python hello.py
```

If `python` is not available, use:

```bash
python3 hello.py
```

The program prints exactly:

```
Hello, world! --randall and his 编程助手
```

## Sample brain image

`data/tpl-MNI152NLin2009cAsym_res-02_T1w.nii.gz` is the 2 mm T1-weighted ICBM 152 Nonlinear Asymmetrical template, version 2009c. Source, citation, and license are in [data/ATTRIBUTION.md](data/ATTRIBUTION.md). The copyright notice required by that license is in [data/LICENSE](data/LICENSE).

## Display the sample

Install the Python packages, then load the volume and show its middle axial slice:

```bash
python -m pip install -r requirements.txt
python display_mri.py
```

Use `python3` in place of `python` if that is the interpreter on your machine. When a graphical display is available, the command opens a window. Otherwise it writes `axial_slice.png` in the current directory. To choose the PNG path yourself:

```bash
python display_mri.py --save axial_slice.png
```

The command prints the volume shape, voxel size, and slice index after the image loads.

## Small games

The `games/` directory is for small game programs. Each game has its own folder.

### Tetris

Tetris (俄罗斯方块) is in `games/tetris/`. It uses Python 3 and tkinter from the standard library. From the repository root:

```bash
python games/tetris/tetris.py
```

If `python` is not available, use:

```bash
python3 games/tetris/tetris.py
```

A graphical display is required. On some Linux systems tkinter is installed separately, for example `sudo apt install python3-tk`.

Controls: Left and Right move the piece, Up or X rotates clockwise, Z rotates counterclockwise, Down soft-drops, Space or Page Down hard-drops, P pauses, R restarts, and Esc quits. After game over, press R or Enter to play again.

A chat box sits beside the board. Choose DeepSeek or ECNU in the chat panel, click the box, type a message, and press Enter. The selected model answers while the game keeps running. DeepSeek chat needs `DEEPSEEK_API_KEY`. ECNU chat needs `ECNU_OPENAI_API_KEY`. If the selected key is missing, Tetris still plays. How to set both variables and choose the provider is in [games/tetris/README.md](games/tetris/README.md).

## How this project grows

Future work is driven by [GitHub Issues](https://github.com/randall2002/MriLab/issues).

1. Collaborators open an issue that describes the change they want.
2. That issue is implemented.
3. The implementation is committed back to this repository.
