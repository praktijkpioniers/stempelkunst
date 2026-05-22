# Functional Design: `relief_tools`

## 1. Goal

Build a small Python toolkit that converts black/white artwork into printable relief or mold STL files.

Primary use case:

```text
black/white image
↓
softened/beveled heightmap
↓
positive or negative STL
↓
FDM/resin print
↓
clay pressing / plaster mold / silicone mold
```

The toolkit should be simple, scriptable, inspectable, and suitable for iterative experiments.

---

# 2. Tools

The project consists of two command-line tools.

```text
bw_to_heightmap.py
heightmap_to_stl.py
```

Optional later tool:

```text
preview_heightmap.py
```

But preview output can also be built into the first tool.

---

# 3. Tool 1: `bw_to_heightmap.py`

## Purpose

Convert a black/white image into a grayscale heightmap with softened edges.

This solves the problem of hard vertical cliffs from pure black/white input.

## Input

```text
PNG/JPG/BMP black-white or grayscale image
```

White generally means “feature exists”.
Black generally means “background”.

## Output

```text
grayscale PNG heightmap
```

Where:

```text
black = lowest height
white = highest height
gray = slope / bevel / transition
```

## Example command

```bash
python bw_to_heightmap.py input.png heightmap.png \
  --bevel-mm 0.5 \
  --pixel-size-mm 0.05 \
  --curve smooth \
  --blur-mm 0.0
```

## Parameters

```text
input
output

--threshold 128
--invert

--pixel-size-mm 0.05
--bevel-mm 0.5

--curve linear|smooth|round
--blur-mm 0.0

--levels 256
--preview preview.png
```

## Parameter meaning

### `--threshold`

Threshold used to decide black/white mask.

```text
pixel >= threshold → white/feature
pixel < threshold  → black/background
```

### `--invert`

Swaps black and white before processing.

Useful when the artwork is reversed.

### `--pixel-size-mm`

Physical size of one pixel in the final model.

Example:

```text
0.05 mm/pixel = 20 pixels per mm
```

This is needed so `--bevel-mm` can be converted into pixels.

### `--bevel-mm`

Width of the bevel/slope zone near edges.

Example:

```text
0.5 mm bevel
```

This means edges are spread over 0.5 mm instead of becoming vertical cliffs.

### `--curve`

Controls the shape of the bevel.

```text
linear  = straight slope
smooth  = smoothstep curve
round   = more rounded curve
```

Recommended default:

```text
smooth
```

### `--blur-mm`

Optional final Gaussian blur.

Use lightly. Too much blur destroys small text.

Recommended default:

```text
0.0
```

---

# 4. Heightmap algorithm

Use a distance transform.

## Concept

For every white pixel, compute distance to the nearest black pixel.

Then:

```text
height = clamp(distance / bevel_width, 0, 1)
```

This gives:

```text
near edge → low/medium height
far inside shape → full height
outside shape → zero height
```

## Cross-section

Original black/white:

```text
████████
████████
________
```

Beveled heightmap:

```text
    ______
   /
__/
```

## Curves

### Linear

```python
h = t
```

### Smoothstep

```python
h = t * t * (3 - 2 * t)
```

### Round-ish

Possible first version:

```python
h = 1 - sqrt(1 - t*t)
```

or:

```python
h = sin(t * pi / 2)
```

Keep this simple and document the visual effect.

---

# 5. Tool 2: `heightmap_to_stl.py`

## Purpose

Convert a grayscale heightmap into a watertight STL object.

It should support both:

```text
positive raised master
negative recessed mold face
```

## Input

```text
grayscale heightmap PNG
```

## Output

```text
watertight STL
```

## Example: positive master

```bash
python heightmap_to_stl.py heightmap.png master.stl \
  --shape round \
  --diameter-mm 50 \
  --base-thickness-mm 1.5 \
  --relief-depth-mm 0.8 \
  --mode positive
```

## Example: negative mold

```bash
python heightmap_to_stl.py heightmap.png mold.stl \
  --shape round \
  --diameter-mm 50 \
  --base-thickness-mm 2.5 \
  --relief-depth-mm 0.8 \
  --mode negative
```

---

# 6. Parameters for `heightmap_to_stl.py`

```text
input
output

--shape square|round

--width-mm 50
--height-mm 50
--diameter-mm 50

--base-thickness-mm 1.5
--relief-depth-mm 0.8

--mode positive|negative

--downsample 1
--max-size-px 1000

--z-zero top|bottom
--smooth-normals
--repair
```

## Shape modes

### Square

Creates a rectangular tile.

Uses:

```text
--width-mm
--height-mm
```

### Round

Creates a circular coin/medallion insert.

Uses:

```text
--diameter-mm
```

The image should be fitted into the circular working area.

---

# 7. Positive vs negative geometry

## Positive mode

Used for a master.

```text
base plate + raised relief
```

Cross-section:

```text
        raised design
       /‾‾‾‾‾\
______/       \______
```

Formula:

```python
z_top = base_thickness + heightmap * relief_depth
z_bottom = 0
```

## Negative mode

Used for direct mold face.

```text
base plate with recessed relief
```

Cross-section:

```text
____          ____
    \________/
```

Formula:

```python
z_top = base_thickness - heightmap * relief_depth
z_bottom = 0
```

Important:

```text
base_thickness must be greater than relief_depth
```

The tool should reject impossible settings.

Example:

```text
base-thickness-mm 0.6
relief-depth-mm 0.8
```

should produce an error.

---

# 8. Mesh generation

## Basic grid method

For an image of size:

```text
W × H pixels
```

Create vertices:

```text
top surface:    W × H vertices
bottom surface: W × H vertices or simplified flat base
```

Then create triangles:

```text
two triangles per grid cell for top
two triangles per grid cell for bottom
side-wall triangles around boundary
```

## MVP simplification

Start with square plates.

For square plates:

```text
top surface = heightmap grid
bottom surface = flat rectangle
side walls = four edges
```

This is easiest to make watertight.

## Round shape

Round shape can be implemented after square mode works.

Two possible approaches:

### Approach A: circular mask on grid

Keep only grid points inside circle.

More complex side wall.

### Approach B: square STL with circular raised/recessed region

Simpler, but not a true round insert.

For MVP+1, implement true round mode.

Recommended implementation:

```text
generate full grid
apply circular mask
create triangles only where all triangle points are inside circle
extract boundary edges
create side walls along boundary
```

Using `trimesh` can help identify/fix boundary edges.

---

# 9. Dependencies

Use:

```text
Pillow
numpy
scipy
trimesh
```

`requirements.txt`:

```text
Pillow
numpy
scipy
trimesh
```

Optional later:

```text
opencv-python
```

But avoid OpenCV for MVP unless necessary.

---

# 10. Project layout

```text
relief_tools/
  README.md
  requirements.txt

  bw_to_heightmap.py
  heightmap_to_stl.py

  relief_tools/
    __init__.py
    image_processing.py
    mesh_generation.py
    cli_common.py

  examples/
    input_bw.png
    heightmap.png
    master_positive.stl
    mold_negative.stl

  tests/
    test_heightmap.py
    test_mesh_basic.py
```

Keep command-line tools thin.

Actual logic should live in modules.

---

# 11. Suggested implementation order

## Phase 1: heightmap generation

Implement:

```text
bw_to_heightmap.py
```

Minimum features:

```text
load image
threshold to mask
optional invert
distance transform
linear/smooth curve
save grayscale PNG
save optional preview
```

Test with:

```text
circle
square
text
simple black/white logo
```

Success criteria:

```text
edges are visibly softened
white interiors remain high
black background remains low
thin features still visible
```

---

## Phase 2: rectangular STL

Implement:

```text
heightmap_to_stl.py
```

Minimum features:

```text
load grayscale PNG
scale to width/height
generate square/rectangular watertight STL
positive mode
negative mode
```

Success criteria:

```text
STL opens in slicer
STL is watertight/manifold
positive relief prints upward
negative relief cuts downward
base has real thickness
```

---

## Phase 3: round STL

Add:

```text
--shape round
--diameter-mm
```

Success criteria:

```text
round insert imports correctly
side wall is closed
slicer accepts the model
no weird missing boundary faces
```

---

## Phase 4: quality controls

Add:

```text
--downsample
--max-size-px
--margin-mm
--flip-x
--flip-y
```

Important because raw image resolution can explode triangle count.

Example:

```text
1000 × 1000 image
≈ 2 million top triangles
```

That is already plenty.

Avoid generating silly 8000×8000 meshes.

---

# 12. Important defaults

Use practical defaults for our mold experiments.

```text
pixel-size-mm:       0.05
bevel-mm:            0.5
curve:               smooth
base-thickness-mm:   2.0
relief-depth-mm:     0.8
shape:               square
mode:                positive
max-size-px:         1000
```

For direct FDM clay mold:

```text
mode: negative
relief-depth-mm: 0.6 to 1.0
bevel-mm: 0.4 to 0.8
```

For resin positive master:

```text
mode: positive
relief-depth-mm: 0.6 to 1.0
bevel-mm: 0.3 to 0.6
```

---

# 13. CLI examples

## Direct FDM mold face

```bash
python bw_to_heightmap.py logo_bw.png logo_height.png \
  --bevel-mm 0.6 \
  --pixel-size-mm 0.05 \
  --curve smooth

python heightmap_to_stl.py logo_height.png mold_face.stl \
  --shape round \
  --diameter-mm 50 \
  --base-thickness-mm 2.5 \
  --relief-depth-mm 0.8 \
  --mode negative
```

## Resin positive master

```bash
python bw_to_heightmap.py logo_bw.png logo_height.png \
  --bevel-mm 0.4 \
  --pixel-size-mm 0.05 \
  --curve smooth

python heightmap_to_stl.py logo_height.png master_face.stl \
  --shape round \
  --diameter-mm 50 \
  --base-thickness-mm 1.5 \
  --relief-depth-mm 0.8 \
  --mode positive
```

## Rectangular test strip

```bash
python heightmap_to_stl.py test_height.png test_tile.stl \
  --shape square \
  --width-mm 60 \
  --height-mm 20 \
  --base-thickness-mm 2.0 \
  --relief-depth-mm 0.8 \
  --mode positive
```

---

# 14. Notes for clay mold use

The tool should favor mold-friendly geometry.

Avoid:

```text
vertical cliffs
thin sharp spikes
deep narrow grooves
undercuts
```

Prefer:

```text
beveled edges
rounded shoulders
moderate relief depth
wide enough linework
```

Recommended first physical test set:

```text
bevel 0.3 mm
bevel 0.5 mm
bevel 0.8 mm
```

Same artwork, same depth.

Compare:

```text
printability
clay release
detail sharpness
surface quality
```

---

# 15. Validation checks

The tools should fail clearly when settings are invalid.

Examples:

```text
negative mode with relief-depth >= base-thickness
bevel-mm <= 0
pixel-size-mm <= 0
diameter-mm <= 0
image too large without downsample/max-size
unknown curve
unknown mode
```

Error messages should be human-readable.

Example:

```text
Error: in negative mode, base thickness must be larger than relief depth.
Got base-thickness-mm=0.5 and relief-depth-mm=0.8.
```

---

# 16. Coding style requirements

Use English for:

```text
function names
variable names
CLI parameters
user-facing messages
```

Use Latin for comments.

Example:

```python
# Imago in formam cineream convertitur.
gray = image.convert("L")
```

Keep code modular and boring.

No GUI.

No hidden magic.

---

# 17. README content

The README should explain:

```text
what the tools do
installation
basic examples
positive vs negative mode
recommended settings for clay molds
known limitations
```

Include diagrams like:

```text
positive = raised master
negative = recessed mold
```

Also mention:

```text
Large images create huge STL files.
Downsample before exporting.
Always inspect the STL in a slicer before printing.
```

---

# 18. MVP definition

The MVP is complete when we can do this:

```bash
python bw_to_heightmap.py examples/logo_bw.png examples/logo_height.png \
  --bevel-mm 0.5 \
  --pixel-size-mm 0.05 \
  --curve smooth

python heightmap_to_stl.py examples/logo_height.png examples/logo_tile.stl \
  --shape square \
  --width-mm 50 \
  --height-mm 50 \
  --base-thickness-mm 2.0 \
  --relief-depth-mm 0.8 \
  --mode negative
```

And:

```text
the STL opens in a slicer
it is visibly beveled
it is watertight
it has a real base
it can be printed as a test mold face
```

Round mode can be the next milestone.

---

# 19. Future features

Later additions:

```text
SVG input via rasterization
text-to-relief helper
automatic margin around artwork
fake lighting preview
STL decimation
adaptive mesh density
draft-angle enforcement
multi-level relief
separate rim/border generation
OpenSCAD holder generation
```

But not in MVP.

---

# 20. Summary for Codex

Build a Python CLI project called `relief_tools`.

It contains two tools:

```text
bw_to_heightmap.py
heightmap_to_stl.py
```

The first converts black/white artwork into a softened grayscale heightmap using a distance transform and configurable bevel curve.

The second converts a grayscale heightmap into a watertight STL plate, supporting positive raised masters and negative recessed mold faces.

Start with square/rectangular STL output. Add round coin output after the rectangular mesh is reliable.

The target use is making printable relief inserts and clay mold faces for medallion/coin experiments.

