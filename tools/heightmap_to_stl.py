#!/usr/bin/env python3
import argparse

import numpy as np
from PIL import Image

from relief_tools.cli_common import die, validate_positive, validate_negative_mode
from relief_tools.image_processing import add_margin
from relief_tools.mesh_generation import build_mesh


def parse_args():
    p = argparse.ArgumentParser(
        description="Convert a grayscale heightmap into a watertight STL."
    )
    p.add_argument("input", help="Input heightmap path (grayscale PNG)")
    p.add_argument("output", help="Output STL path")
    p.add_argument("--shape", choices=["square", "round", "stamp"], default="square",
                   help="Plate shape (default: square)")
    p.add_argument("--width-mm", type=float, default=50.0, metavar="MM",
                   help="Plate width in mm, square mode (default: 50)")
    p.add_argument("--height-mm", type=float, default=50.0, metavar="MM",
                   help="Plate height in mm, square mode (default: 50)")
    p.add_argument("--diameter-mm", type=float, default=50.0, metavar="MM",
                   help="Plate diameter in mm, round/stamp mode (default: 50)")
    p.add_argument("--base-thickness-mm", type=float, default=2.0, metavar="MM",
                   help="Base plate thickness in mm (default: 2.0)")
    p.add_argument("--relief-depth-mm", type=float, default=0.8, metavar="MM",
                   help="Relief depth in mm (default: 0.8)")
    p.add_argument("--mode", choices=["positive", "negative"], default="positive",
                   help="Positive = raised master, negative = recessed mold (default: positive)")
    p.add_argument("--margin-mm", type=float, default=0.0, metavar="MM",
                   help="Flat border around artwork in mm (default: 0)")
    p.add_argument("--downsample", type=int, default=1, metavar="N",
                   help="Downsample factor before meshing (default: 1)")
    p.add_argument("--max-size-px", type=int, default=1000, metavar="PX",
                   help="Maximum image dimension in pixels (default: 1000)")
    p.add_argument("--handle-diameter-mm", type=float, default=18.0, metavar="MM",
                   help="Stamp handle diameter in mm (default: 18)")
    p.add_argument("--handle-height-mm", type=float, default=14.0, metavar="MM",
                   help="Stamp handle height in mm (default: 14)")
    p.add_argument("--dome-mm", type=float, default=0.0, metavar="MM",
                   help="Spherical warp sag in mm: positive = convex face, negative = concave dimple (default: 0)")
    p.add_argument("--dome-radius-mm", type=float, default=0.0, metavar="MM",
                   help="Sphere radius in mm: overrides --dome-mm; larger = gentler curve; sign = convex/concave (default: 0)")
    return p.parse_args()


def load_heightmap(path: str) -> np.ndarray:
    # Heightmap ex imagine cinerea legitur.
    return np.array(Image.open(path).convert("L"), dtype=np.float32) / 255.0


def downsample_hmap(hmap: np.ndarray, factor: int) -> np.ndarray:
    # Imago rariore reticulo minuitur.
    if factor <= 1:
        return hmap
    return hmap[::factor, ::factor]


def clamp_to_max(hmap: np.ndarray, max_px: int) -> np.ndarray:
    # Imago ad maximum dimensionem tondetur.
    rows, cols = hmap.shape
    largest = max(rows, cols)
    if largest <= max_px:
        return hmap
    factor = (largest + max_px - 1) // max_px
    return hmap[::factor, ::factor]


def main():
    args = parse_args()

    validate_positive(args.base_thickness_mm, "--base-thickness-mm")
    validate_positive(args.relief_depth_mm, "--relief-depth-mm")

    if args.mode == "negative":
        validate_negative_mode(args.base_thickness_mm, args.relief_depth_mm)

    if args.shape == "square":
        validate_positive(args.width_mm, "--width-mm")
        validate_positive(args.height_mm, "--height-mm")
    else:
        validate_positive(args.diameter_mm, "--diameter-mm")

    if args.shape == "stamp":
        validate_positive(args.handle_diameter_mm, "--handle-diameter-mm")
        validate_positive(args.handle_height_mm, "--handle-height-mm")

    if args.margin_mm < 0:
        die("--margin-mm must be >= 0.")
    if args.downsample < 1:
        die("--downsample must be >= 1.")
    if args.max_size_px < 2:
        die("--max-size-px must be >= 2.")

    try:
        hmap = load_heightmap(args.input)
    except Exception as e:
        die(f"Could not open heightmap: {e}")

    hmap = clamp_to_max(hmap, args.max_size_px)
    hmap = downsample_hmap(hmap, args.downsample)

    if args.margin_mm > 0:
        ref_w = args.width_mm if args.shape == "square" else args.diameter_mm
        ref_h = args.height_mm if args.shape == "square" else args.diameter_mm
        try:
            hmap = add_margin(hmap, args.margin_mm, ref_w, ref_h)
        except ValueError as e:
            die(str(e))

    rows, cols = hmap.shape
    if rows < 2 or cols < 2:
        die("Heightmap is too small after downsampling (need at least 2×2 pixels).")

    print(f"Building mesh from {cols}×{rows} heightmap...")

    try:
        mesh = build_mesh(
            hmap,
            shape=args.shape,
            width_mm=args.width_mm,
            height_mm=args.height_mm,
            diameter_mm=args.diameter_mm,
            base_thickness_mm=args.base_thickness_mm,
            relief_depth_mm=args.relief_depth_mm,
            mode=args.mode,
            handle_diameter_mm=args.handle_diameter_mm,
            handle_height_mm=args.handle_height_mm,
            dome_mm=args.dome_mm,
            dome_radius_mm=args.dome_radius_mm,
        )
    except Exception as e:
        die(f"Mesh generation failed: {e}")

    print(f"Mesh: {len(mesh.vertices)} vertices, {len(mesh.faces)} faces")

    if not mesh.is_watertight:
        print("Warning: mesh is not watertight. Check for gaps or overlapping faces.")

    try:
        mesh.export(args.output)
    except Exception as e:
        die(f"Could not save STL: {e}")

    print(f"STL saved to {args.output}")


if __name__ == "__main__":
    main()
