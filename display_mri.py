#!/usr/bin/env python3
"""Load the sample brain MRI and display one axial slice."""

import argparse
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent
DEFAULT_IMAGE = ROOT / "data" / "tpl-MNI152NLin2009cAsym_res-02_T1w.nii.gz"
NONINTERACTIVE_BACKENDS = {
    "agg",
    "cairo",
    "module",
    "pdf",
    "pgf",
    "ps",
    "svg",
    "template",
}


def axial_slice(volume, index):
    """Return one axial slice with the front of the head at the top.

    The sample template is RAS: axis 0 runs left to right, axis 1 runs
    posterior to anterior, and axis 2 runs inferior to superior.
    """
    return np.asarray(volume[:, :, index]).T


def main():
    parser = argparse.ArgumentParser(
        description="Load the sample brain MRI and display a middle axial slice."
    )
    parser.add_argument(
        "--image",
        type=Path,
        default=DEFAULT_IMAGE,
        help="NIfTI volume to display (default: the sample in data/)",
    )
    parser.add_argument(
        "--save",
        type=Path,
        metavar="PNG",
        help="write the slice to this PNG instead of opening a window",
    )
    args = parser.parse_args()

    image = nib.load(args.image)
    volume = image.get_fdata()
    if volume.ndim != 3:
        raise SystemExit(f"Expected a 3D volume, got shape {volume.shape}")

    index = volume.shape[2] // 2
    zooms = tuple(float(zoom) for zoom in image.header.get_zooms()[:3])

    figure, axes = plt.subplots(figsize=(5, 5))
    axes.imshow(axial_slice(volume, index), cmap="gray", origin="lower")
    axes.set_title(f"Sample brain MRI, axial slice {index}")
    axes.set_axis_off()
    figure.tight_layout()

    print(
        f"Loaded {args.image} shape={tuple(int(n) for n in volume.shape)} "
        f"voxel_size_mm={zooms} axial_slice={index}"
    )

    if args.save:
        figure.savefig(args.save, dpi=120)
        print(f"Saved {args.save.resolve()}")
    elif matplotlib.get_backend().lower() in NONINTERACTIVE_BACKENDS:
        output = Path("axial_slice.png")
        figure.savefig(output, dpi=120)
        print(f"No interactive display available. Saved {output.resolve()}")
    else:
        plt.show()

    plt.close(figure)


if __name__ == "__main__":
    main()
