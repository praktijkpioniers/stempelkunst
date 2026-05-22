#!/usr/bin/env python3
import argparse
import sys

from relief_tools.cli_common import die, validate_positive
from relief_tools.image_processing import (
    apply_threshold,
    build_heightmap,
    load_grayscale,
    save_heightmap,
    save_preview,
)


def parse_args():
    p = argparse.ArgumentParser(
        description="Convert a black/white image into a grayscale heightmap."
    )
    p.add_argument("input", help="Input image path (PNG/JPG/BMP)")
    p.add_argument("output", help="Output heightmap path (PNG)")
    p.add_argument("--threshold", type=int, default=128, help="Binarisation threshold (0-255)")
    p.add_argument("--invert", action="store_true", help="Invert black/white before processing")
    p.add_argument("--pixel-size-mm", type=float, default=0.05, metavar="MM",
                   help="Physical size of one pixel in mm (default: 0.05)")
    p.add_argument("--bevel-mm", type=float, default=0.5, metavar="MM",
                   help="Width of bevel zone in mm (default: 0.5)")
    p.add_argument("--curve", choices=["linear", "smooth", "round"], default="smooth",
                   help="Bevel curve shape (default: smooth)")
    p.add_argument("--blur-mm", type=float, default=0.0, metavar="MM",
                   help="Optional Gaussian blur width in mm (default: 0.0)")
    p.add_argument("--levels", type=int, default=256,
                   help="Output grayscale levels (default: 256, currently unused)")
    p.add_argument("--preview", metavar="PATH", help="Save a preview image to this path")
    return p.parse_args()


def main():
    args = parse_args()

    validate_positive(args.pixel_size_mm, "--pixel-size-mm")
    validate_positive(args.bevel_mm, "--bevel-mm")
    if args.blur_mm < 0:
        die("--blur-mm must be >= 0.")
    if not (0 <= args.threshold <= 255):
        die("--threshold must be between 0 and 255.")

    bevel_px = args.bevel_mm / args.pixel_size_mm
    blur_px = args.blur_mm / args.pixel_size_mm

    try:
        gray = load_grayscale(args.input)
    except Exception as e:
        die(f"Could not open input image: {e}")

    mask = apply_threshold(gray, args.threshold, args.invert)
    hmap = build_heightmap(mask, bevel_px, args.curve, blur_px)

    try:
        save_heightmap(hmap, args.output)
    except Exception as e:
        die(f"Could not save heightmap: {e}")

    if args.preview:
        try:
            save_preview(hmap, args.preview)
        except Exception as e:
            die(f"Could not save preview: {e}")

    print(f"Heightmap saved to {args.output}")
    if args.preview:
        print(f"Preview saved to {args.preview}")


if __name__ == "__main__":
    main()
