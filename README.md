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

## How this project grows

Future work is driven by [GitHub Issues](https://github.com/randall2002/MriLab/issues).

1. Collaborators open an issue that describes the change they want.
2. That issue is implemented.
3. The implementation is committed back to this repository.
