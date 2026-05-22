# Stempelkunst

Handgemaakte penningen en medailles — ontworpen voor kleidrukken en gietvormen — met 3D-geprinte meesters en negatieve mallen.

Themes live in subfolders (`romeins/`, etc.) so the repo can grow beyond any single style.

## Workflow

```
B/W artwork → heightmap → positive STL (raised master)
                        → negative STL (recessed mold face)
                        → gcode (ready to print)
```

See `tools/README.md` for the full pipeline.

## Directory layout

| Path | Contents |
|------|----------|
| `tools/` | Python relief pipeline: image → heightmap → STL |
| `romeins/designs/images/` | Source B/W coin artwork (PNG) |
| `romeins/designs/scad/` | OpenSCAD source files |
| `romeins/designs/blender/` | Blender files |
| `romeins/designs/concepts/` | Concept and reference images |
| `romeins/output/stl/` | Generated STL files |
| `romeins/output/gcode/` | Sliced gcode, ready to print |
| `romeins/output/heightmaps/` | Intermediate heightmap PNGs |

## Gcode notes

All gcode in `*/output/gcode/` is sliced for the **Creality Ender 3 V2 Neo** (or V2; should also work on V1 with updated Marlin firmware). The Neo's adaptive/dynamic layer height works well for coin reliefs — finer layers on raised detail, coarser on flat areas.

## License

| What | License |
|------|---------|
| Code (`tools/`) | [CC0 1.0 — Public Domain](LICENSE) |
| Artwork & outputs (`*/designs/`, `*/output/`) | [CC0 1.0 — Public Domain](LICENSE-ARTWORK) |

No rights reserved. Some artwork is AI-generated and/or hand post-processed — see `LICENSE-ARTWORK`.
