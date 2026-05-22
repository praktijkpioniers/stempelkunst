# relief_tools

Convert black/white artwork into printable relief STL files for clay pressing, plaster molds, and medallion experiments.

```
B/W image → heightmap → positive STL (raised master)
                      → negative STL (recessed mold face)
```

---

## Known issues / TODO

- **Mesh density:** `heightmap_to_stl.py` generates uniform triangle density across the entire surface — flat base areas get the same density as the relief. High-resolution inputs produce very large STL files (100MB+). Fix: adaptive tessellation (dense only where surface varies).

---

## Setup

```bash
./setup_venv.sh
```

---

## Quick start: `auto_relief.sh`

The main everyday tool. Give it an image; it reads all parameters from `relief_config.toml` and writes STLs next to the source image.

```bash
./auto_relief.sh artwork.png
```

On first run, `relief_config.toml` is created with sensible defaults. Edit it and re-run — no CLI flags to retype.

### Config overview (`relief_config.toml`)

```toml
[heightmap]
pixel_size_mm = 0.05   # physical size of one pixel
bevel_mm      = 0.5    # width of slope zone at feature edges
curve         = "smooth" # linear | smooth | round
blur_mm       = 0.0    # optional Gaussian blur (0 = off)
threshold     = 128    # binarisation threshold 0–255
invert        = false  # swap black/white before processing

[margin]
margin_mm      = 2.5   # flat border around artwork in mm (0 = off)
margin_percent = 0.0   # border as % of plate size each side (overrides margin_mm if > 0)

[stl]
shape             = "round"   # square | round | stamp
width_mm          = 50.0      # square: plate width
height_mm         = 50.0      # square: plate height
diameter_mm       = 50.0      # round / stamp: plate diameter
base_thickness_mm = 2.0
relief_depth_mm   = 0.8
dome_mm           = 0.0       # spherical warp sag: + = convex face, - = concave dimple
dome_radius_mm    = 0.0       # sphere radius override (see below); 0 = use dome_mm
max_size_px       = 1000
downsample        = 1

handle_diameter_mm = 18.0     # stamp only: grip knob diameter
handle_height_mm   = 14.0     # stamp only: grip knob height

[output]
modes          = "both"   # both | positive | negative
save_heightmap = true
save_preview   = false
```

---

## Shapes

| `shape` | Description |
|---------|-------------|
| `square` | Rectangular plate, uses `width_mm` × `height_mm` |
| `round` | Circular disc, uses `diameter_mm` |
| `stamp` | Round pressing face + cylindrical handle on the back, uses `diameter_mm` |

---

## Positive vs negative

| Mode | Use for | Geometry |
|------|---------|----------|
| `positive` | Raised master, resin print | Feature rises above base plate |
| `negative` | Direct mold face, FDM print | Feature recessed into base plate |

Constraint: `base_thickness_mm > relief_depth_mm` in negative mode.

---

## Dome / spherical warp

Makes the pressing face (and base) follow a spherical cap instead of being flat.
Seen from the side, the stamp looks lens- or oval-shaped.

The two parameters are independent:

### `dome_mm` — amplitude (always the actual physical displacement)

```
dome_mm = 3.0   → convex face, center is 3 mm higher than edge
dome_mm = -3.0  → concave face (dimple), center is 3 mm lower
dome_mm = 0.0   → flat (default)
```

### `dome_radius_mm` — curve shape (sphere radius)

Controls how gradually the surface curves from center to edge.

```
dome_radius_mm = 0      → derive sphere from dome_mm alone (default)
dome_radius_mm = 1000   → very flat, almost parabolic
dome_radius_mm = 100    → moderate curve
dome_radius_mm = 25     → aggressive curve (= plate radius on a 50 mm disc)
```

Must be `>= plate radius`. Does not affect the sag at center — that is always `dome_mm`.

### Using both together

```toml
dome_mm        = 3.0    # center will be exactly 3 mm proud of the edge
dome_radius_mm = 200.0  # but using a large-sphere profile (gradual falloff)
```

```toml
dome_mm        = -2.0   # concave dimple, 2 mm deep
dome_radius_mm = 100.0  # with moderate curvature
```

Reference — natural sag when `dome_radius_mm` is used alone on a 50 mm disc:

| `dome_radius_mm` | Natural sag | Feel |
|-----------------|-------------|------|
| 1000 | 0.3 mm | barely perceptible |
| 500 | 0.6 mm | very gentle |
| 200 | 1.6 mm | subtle |
| 100 | 3.2 mm | noticeable |
| 50 | 7.3 mm | aggressive |

---

## Output filenames

`auto_relief.sh` names each STL after the source image plus a compact parameter tag so multiple runs with different settings land in the same folder without colliding.

### Format

```
{source}_{tag}.stl
```

### Tag tokens (all concatenated, no separators)

| Token | Meaning | Example |
|-------|---------|---------|
| `p` / `n` | positive / negative | `p` |
| `C` | Circle (round disc) | `C5c` = 50 mm |
| `S` | Square plate | `S5cx4c` = 50×40 mm |
| `T` | sTamp (round + handle) | `T5c` = 50 mm |
| `{n}c` | dimension in cm (when divisible by 10) | `5c` = 50 mm |
| `{n}` | dimension in mm otherwise | `49` = 49 mm |
| `b{n}` | base thickness | `b5` = 5 mm |
| `r{n}` | relief depth | `r.8` = 0.8 mm |
| `d{n}` | dome sag (`dome_mm`) | `d3` = 3 mm |
| `D{n}` | dome sphere radius (`dome_radius_mm`) | `D500` = 500 mm |
| `i` | inverted (black/white swapped) | `i` |
| `m{n}` | margin | `m3` = 3 mm |

Numbers drop leading zeros below 1 (`0.8` → `.8`) and trailing decimal zeros (`5.0` → `5`).

### Examples

| Tag | Meaning |
|-----|---------|
| `pC5cb5r.8` | positive · round 50 mm · base 5 mm · relief 0.8 mm |
| `nC5cb5r.8` | negative · same settings |
| `pC5cb5r.8m3` | + 3 mm margin |
| `pC5cb5r.8d3` | + dome sag 3 mm (convex) |
| `pC5cb5r.8D500` | + dome radius 500 mm (gentle convex) |
| `nS5cx4cb2r.8im2.5` | negative · square 50×40 mm · base 2 mm · relief 0.8 mm · inverted · margin 2.5 mm |
| `pT5cb5r.8` | positive · stamp 50 mm |

---

## Lower-level tools

### `heightmap_to_stl.py`

Convert an existing grayscale heightmap PNG to STL directly.

```bash
./run.sh heightmap_to_stl.py input_heightmap.png output.stl \
  --shape round --diameter-mm 50 \
  --base-thickness-mm 2.0 --relief-depth-mm 0.8 \
  --mode positive
```

Key flags: `--shape`, `--width-mm`, `--height-mm`, `--diameter-mm`,
`--base-thickness-mm`, `--relief-depth-mm`, `--mode`, `--margin-mm`,
`--dome-mm`, `--dome-radius-mm`, `--handle-diameter-mm`, `--handle-height-mm`,
`--downsample`, `--max-size-px`.

---

## Recommended starting parameters for clay pressing

```toml
bevel_mm          = 0.5
relief_depth_mm   = 0.8
base_thickness_mm = 2.0   # positive / 5.0 for negative
curve             = "smooth"
```

Avoid very thin lines (< 2× bevel_mm) — they wash out in clay.
Always inspect the STL in a slicer before printing.
