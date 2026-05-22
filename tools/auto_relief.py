#!/usr/bin/env python3
# Instrumentum automaticum: imago → heightmap → STL, parametris ex lima configurationis.
import argparse
import tomllib
from pathlib import Path

from relief_tools.cli_common import die, validate_positive, validate_negative_mode
from relief_tools.image_processing import (
    add_margin,
    apply_threshold,
    build_heightmap,
    detect_border_color,
    load_grayscale,
    save_heightmap,
    save_preview,
    transform_image,
)
from relief_tools.mesh_generation import build_mesh

PROJECT_ROOT = Path(__file__).parent
CONFIG_PATH = PROJECT_ROOT / "relief_config.toml"

DEFAULT_CONFIG = """\
# relief_config.toml — parameters for auto_relief.py
# Edit and re-run auto_relief.py to iterate without re-typing CLI flags.

[heightmap]
pixel_size_mm = 0.05   # physical size of one pixel in mm
bevel_mm      = 0.5    # width of bevel/slope zone in mm
curve         = "smooth" # linear | smooth | round
blur_mm       = 0.0    # optional Gaussian blur (0 = off)
threshold     = 128    # binarisation threshold 0-255
invert        = false  # swap black and white before processing

[margin]
margin_mm      = 2.5   # flat border around artwork in mm  (0 = off)
margin_percent = 0.0   # flat border as % of plate size each side (overrides margin_mm if > 0)

[stl]
shape             = "square"   # square | round | stamp
width_mm          = 50.0       # square: plate width
height_mm         = 50.0       # square: plate height
diameter_mm       = 50.0       # round / stamp: plate diameter
base_thickness_mm = 2.0
relief_depth_mm   = 0.8
dome_mm           = 0.0  # sag at center in mm: + = convex face, - = concave dimple (always the actual displacement)
dome_radius_mm    = 0.0  # sphere radius in mm: controls curve shape; larger = flatter, 0 = derive from dome_mm alone (must be >= plate radius)
max_size_px       = 1000       # max image dimension; larger images are downsampled
downsample        = 1          # additional manual downsample factor

# stamp shape only — grip knob on the back of the pressing face
handle_diameter_mm = 18.0
handle_height_mm   = 14.0

[output]
modes          = "both"  # both | positive | negative
save_heightmap = true    # write the intermediate heightmap PNG
save_preview   = false   # write a greyscale preview PNG alongside the heightmap

[transform]
scale_x      = 1.0    # horizontal content scale (1.0 = fill plate)
scale_y      = 1.0    # vertical content scale (ignored when scale_locked = true)
scale_locked = true   # if true, scale_y tracks scale_x
offset_x_mm  = 0.0   # shift content right in mm (negative = left)
offset_y_mm  = 0.0   # shift content down in mm  (negative = up)
"""


def load_config() -> dict:
    # Lima configurationis legitur; si abest, cum valoribus praedefinitis creatur.
    if not CONFIG_PATH.exists():
        CONFIG_PATH.write_text(DEFAULT_CONFIG, encoding="utf-8")
        print(f"Created default config: {CONFIG_PATH}")
        print("Edit it to tune parameters, then re-run.")
    with open(CONFIG_PATH, "rb") as f:
        return tomllib.load(f)


def get(cfg: dict, section: str, key: str):
    try:
        return cfg[section][key]
    except KeyError:
        die(f"Missing key [{section}] {key} in {CONFIG_PATH}. Delete the file to regenerate defaults.")


def validate_config(cfg: dict) -> None:
    # Parametri principales validantur.
    validate_positive(get(cfg, "heightmap", "pixel_size_mm"), "pixel_size_mm")
    validate_positive(get(cfg, "heightmap", "bevel_mm"), "bevel_mm")
    if get(cfg, "heightmap", "blur_mm") < 0:
        die("blur_mm must be >= 0.")
    threshold = get(cfg, "heightmap", "threshold")
    if not (0 <= threshold <= 255):
        die("threshold must be between 0 and 255.")

    validate_positive(get(cfg, "stl", "base_thickness_mm"), "base_thickness_mm")
    validate_positive(get(cfg, "stl", "relief_depth_mm"), "relief_depth_mm")

    modes = get(cfg, "output", "modes")
    if modes not in ("both", "positive", "negative"):
        die(f"output.modes must be 'both', 'positive', or 'negative', got '{modes}'.")
    if modes in ("both", "negative"):
        validate_negative_mode(
            get(cfg, "stl", "base_thickness_mm"),
            get(cfg, "stl", "relief_depth_mm"),
        )

    shape = get(cfg, "stl", "shape")
    if shape not in ("square", "round", "stamp"):
        die(f"shape must be 'square', 'round', or 'stamp', got '{shape}'.")
    if shape == "square":
        validate_positive(get(cfg, "stl", "width_mm"), "width_mm")
        validate_positive(get(cfg, "stl", "height_mm"), "height_mm")
    else:
        validate_positive(get(cfg, "stl", "diameter_mm"), "diameter_mm")
    if shape == "stamp":
        validate_positive(get(cfg, "stl", "handle_diameter_mm"), "handle_diameter_mm")
        validate_positive(get(cfg, "stl", "handle_height_mm"), "handle_height_mm")

    curve = get(cfg, "heightmap", "curve")
    if curve not in ("linear", "smooth", "round"):
        die(f"curve must be 'linear', 'smooth', or 'round', got '{curve}'.")

    m = cfg.get("margin", {})
    mm = m.get("margin_mm", 0.0)
    pct = m.get("margin_percent", 0.0)
    if abs(mm) >= min(cfg["stl"].get("width_mm", 50.0), cfg["stl"].get("diameter_mm", 50.0)) / 2:
        die("abs(margin_mm) must be less than half the plate dimension.")
    if not (0.0 <= pct < 50.0):
        die("margin_percent must be in [0, 50).")


def _resolve_margin_mm(cfg: dict) -> float:
    # Marginem in mm computat ex configuratone.
    m = cfg.get("margin", {})
    pct = m.get("margin_percent", 0.0)
    if pct > 0:
        s = cfg["stl"]
        if s["shape"] == "square":
            ref = min(s["width_mm"], s["height_mm"])
        else:
            ref = s["diameter_mm"]
        return ref * pct / 100.0
    return m.get("margin_mm", 0.0)


def _fmt(v: float, dim: bool = False) -> str:
    """Compact float: 50→'5c' (dim cm), 0.8→'.8', 2.5→'2.5', 5.0→'5'."""
    if dim and v % 10 == 0:
        return f"{int(v // 10)}c"
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    if s.startswith("0."):
        s = s[1:]
    return s or "0"


def _output_tag(cfg: dict, mode: str, margin_mm: float) -> str:
    s = cfg["stl"]
    h = cfg["heightmap"]

    m = "p" if mode == "positive" else "n"

    shape = s["shape"]
    if shape == "square":
        w  = _fmt(s["width_mm"],  dim=True)
        ht = _fmt(s["height_mm"], dim=True)
        shp = f"S{w}x{ht}"
    elif shape == "round":
        shp = f"C{_fmt(s['diameter_mm'], dim=True)}"
    else:
        shp = f"T{_fmt(s['diameter_mm'], dim=True)}"

    tag = f"{m}{shp}b{_fmt(s['base_thickness_mm'])}r{_fmt(s['relief_depth_mm'])}"

    dome_r = s.get("dome_radius_mm", 0.0)
    dome_m = s.get("dome_mm", 0.0)
    if abs(dome_r) > 1e-6:
        tag += f"D{_fmt(dome_r)}"
    elif abs(dome_m) > 1e-6:
        tag += f"d{_fmt(dome_m)}"

    if h.get("invert", False):
        tag += "i"

    if margin_mm > 0:
        tag += f"m{_fmt(margin_mm)}"

    return tag


def downsample_hmap(hmap, factor: int):
    # Imago rariore reticulo minuitur.
    if factor <= 1:
        return hmap
    return hmap[::factor, ::factor]


def clamp_to_max(hmap, max_px: int):
    # Imago ad maximum dimensionem tondetur.
    rows, cols = hmap.shape
    largest = max(rows, cols)
    if largest <= max_px:
        return hmap
    factor = (largest + max_px - 1) // max_px
    return hmap[::factor, ::factor]


def main() -> None:
    p = argparse.ArgumentParser(
        description="Convert a B/W image to a relief STL using relief_config.toml."
    )
    p.add_argument("input", help="Input image path (PNG/JPG/BMP)")
    args = p.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.exists():
        die(f"Input file not found: {input_path}")

    cfg = load_config()
    validate_config(cfg)

    stem = input_path.stem
    out_dir = input_path.parent

    heightmap_path = out_dir / f"{stem}_heightmap.png"
    preview_path   = out_dir / f"{stem}_preview.png"

    # --- Heightmap ---

    h = cfg["heightmap"]
    pixel_size_mm = h["pixel_size_mm"]
    bevel_px = h["bevel_mm"] / pixel_size_mm
    blur_px  = h["blur_mm"]  / pixel_size_mm

    try:
        gray = load_grayscale(str(input_path))
    except Exception as e:
        die(f"Could not open input image: {e}")

    # Transformatio: scala et translatio ante marginem applicantur.
    s = cfg["stl"]
    tr = cfg.get("transform", {})
    sx = float(tr.get("scale_x", 1.0))
    sy = sx if tr.get("scale_locked", True) else float(tr.get("scale_y", 1.0))
    ox = float(tr.get("offset_x_mm", 0.0)) / pixel_size_mm
    oy = float(tr.get("offset_y_mm", 0.0)) / pixel_size_mm
    if abs(sx - 1.0) > 1e-4 or abs(sy - 1.0) > 1e-4 or abs(ox) > 0.1 or abs(oy) > 0.1:
        fill = detect_border_color(gray)
        gray = transform_image(gray, sx, sy, ox, oy, fill=fill)

    # Imago cinerea cum colore fundi sui ad magnitudinem laminae augetur.
    margin_mm = _resolve_margin_mm(cfg)
    if margin_mm != 0:
        ref_w = s["width_mm"] if s["shape"] == "square" else s["diameter_mm"]
        ref_h = s["height_mm"] if s["shape"] == "square" else s["diameter_mm"]
        try:
            fill = detect_border_color(gray)
            gray = add_margin(gray, margin_mm, ref_w, ref_h, fill=fill)
        except ValueError as e:
            die(str(e))

    mask = apply_threshold(gray, h["threshold"], h["invert"])

    hmap = build_heightmap(mask, bevel_px, h["curve"], blur_px)

    if get(cfg, "output", "save_heightmap"):
        save_heightmap(hmap, str(heightmap_path))
        print(f"  Heightmap → {heightmap_path}")

    if get(cfg, "output", "save_preview"):
        save_preview(hmap, str(preview_path))
        print(f"  Preview   → {preview_path}")

    hmap = clamp_to_max(hmap, s["max_size_px"])
    hmap = downsample_hmap(hmap, s["downsample"])

    # --- STL ---

    rows, cols = hmap.shape
    if rows < 2 or cols < 2:
        die("Heightmap too small after downsampling (need at least 2×2 pixels).")

    print(f"  Mesh      ← {cols}×{rows} px")

    modes = get(cfg, "output", "modes")
    mode_list = ["positive", "negative"] if modes == "both" else [modes]

    for mode in mode_list:
        tag = _output_tag(cfg, mode, margin_mm)
        stl_path = out_dir / f"{stem}_{tag}.stl"
        print(f"  Building {mode} …", end=" ", flush=True)

        mesh = build_mesh(
            hmap,
            shape=s["shape"],
            width_mm=s["width_mm"],
            height_mm=s["height_mm"],
            diameter_mm=s["diameter_mm"],
            base_thickness_mm=s["base_thickness_mm"],
            relief_depth_mm=s["relief_depth_mm"],
            mode=mode,
            handle_diameter_mm=s["handle_diameter_mm"],
            handle_height_mm=s["handle_height_mm"],
            dome_mm=s.get("dome_mm", 0.0),
            dome_radius_mm=s.get("dome_radius_mm", 0.0),
        )

        print(f"{len(mesh.faces)} faces")

        if not mesh.is_watertight:
            print(f"  Warning: {mode} mesh is not watertight.")

        try:
            mesh.export(str(stl_path))
        except Exception as e:
            die(f"Could not save STL: {e}")

        print(f"  STL       → {stl_path}")


if __name__ == "__main__":
    main()
