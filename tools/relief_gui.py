#!/usr/bin/env python3
"""relief_gui.py — Artist GUI for the relief_tools pipeline.

Live shaded heightmap preview + embedded 3-D mesh viewer (pygame/OpenGL).
"""

import copy
import os
import sys
import threading
import time
import tomllib
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
from PIL import Image, ImageTk

# ── Optional 3-D ──────────────────────────────────────────────────────────────
try:
    import pygame
    HAS_PG = True
except ImportError:
    HAS_PG = False

SESSION_PATH = Path.home() / ".config" / "relief_tools" / "last_session.toml"

from relief_tools.image_processing import (
    load_grayscale, apply_threshold, build_heightmap,
    detect_border_color, add_margin, transform_image,
)
from relief_tools.mesh_generation import build_mesh
from auto_relief import _resolve_margin_mm, clamp_to_max, downsample_hmap

# ── Constants ─────────────────────────────────────────────────────────────────

PREVIEW_PX  = 380   # shaded preview canvas size
GL_PX       = 380   # 3D view size
DEBOUNCE_MS = 250   # ms after last param change before recomputing preview
GL_PREVIEW_MAX_PX = 140  # max heightmap dimension for 3D preview mesh

DEFAULTS: dict = {
    "heightmap": {
        "pixel_size_mm": 0.05,
        "bevel_mm": 0.5,
        "curve": "smooth",
        "blur_mm": 0.0,
        "threshold": 128,
        "invert": False,
    },
    "margin": {
        "margin_mm": 2.5,
        "margin_percent": 0.0,
    },
    "stl": {
        "shape": "round",
        "width_mm": 50.0,
        "height_mm": 50.0,
        "diameter_mm": 50.0,
        "base_thickness_mm": 2.0,
        "relief_depth_mm": 0.8,
        "dome_mm": 0.0,
        "dome_radius_mm": 0.0,
        "max_size_px": 1000,
        "downsample": 1,
        "handle_diameter_mm": 18.0,
        "handle_height_mm": 14.0,
    },
    "output": {
        "modes": "both",
        "save_heightmap": True,
        "save_preview": False,
    },
    "transform": {
        "scale_x":    1.0,
        "scale_y":    1.0,
        "scale_locked": True,
        "offset_x_mm": 0.0,
        "offset_y_mm": 0.0,
    },
}

# (section, key, widget_type, lo, hi, label)
# widget_type: "scale_f" | "scale_i" | "combo" | "check"
PARAM_SCHEMA: dict[str, list] = {
    "Heightmap": [
        ("heightmap", "pixel_size_mm", "scale_f", 0.01,  0.5,   "Pixel size (mm)"),
        ("heightmap", "bevel_mm",      "scale_f", 0.0,   10.0,  "Bevel (mm)"),
        ("heightmap", "curve",         "combo",   ["linear", "smooth", "round"], None, "Curve"),
        ("heightmap", "blur_mm",       "scale_f", 0.0,   5.0,   "Blur (mm)"),
        ("heightmap", "threshold",     "scale_i", 0,     255,   "Threshold"),
        ("heightmap", "invert",        "check",   None,  None,  "Invert"),
    ],
    "Margin": [
        ("margin", "margin_mm",      "scale_f", -30.0, 30.0, "Margin (mm)"),
        ("margin", "margin_percent", "scale_f", 0.0, 49.0, "Margin (%)"),
    ],
    "Shape / STL": [
        ("stl", "shape",              "combo",   ["square", "round", "stamp"], None, "Shape"),
        ("stl", "diameter_mm",        "scale_f", 5.0,   200.0, "Diameter (mm)"),
        ("stl", "width_mm",           "scale_f", 5.0,   200.0, "Width (mm)"),
        ("stl", "height_mm",          "scale_f", 5.0,   200.0, "Height (mm)"),
        ("stl", "base_thickness_mm",  "scale_f", 0.5,   20.0,  "Base (mm)"),
        ("stl", "relief_depth_mm",    "scale_f", 0.1,   5.0,   "Relief depth (mm)"),
        ("stl", "dome_mm",            "scale_f", -15.0, 15.0,  "Dome sag (mm)"),
        ("stl", "dome_radius_mm",     "scale_f", 0.0,   500.0, "Dome radius (mm)"),
        ("stl", "downsample",         "scale_i", 1,     10,    "Downsample"),
        ("stl", "max_size_px",        "scale_i", 100,   2000,  "Max size (px)"),
        ("stl", "handle_diameter_mm", "scale_f", 5.0,   80.0,  "Handle Ø (mm)"),
        ("stl", "handle_height_mm",   "scale_f", 5.0,   80.0,  "Handle H (mm)"),
    ],
    "Output": [
        ("output", "modes",          "combo", ["both", "positive", "negative"], None, "Modes"),
        ("output", "save_heightmap", "check", None, None, "Save heightmap"),
        ("output", "save_preview",   "check", None, None, "Save preview PNG"),
    ],
    "Transform": [
        ("transform", "scale_x",      "scale_f", 0.05, 4.0,  "Scale X  (or both)"),
        ("transform", "scale_y",      "scale_f", 0.05, 4.0,  "Scale Y"),
        ("transform", "scale_locked", "check",   None, None, "Lock X = Y"),
        ("transform", "offset_x_mm", "scale_f", -100.0, 100.0, "Offset X (mm)"),
        ("transform", "offset_y_mm", "scale_f", -100.0, 100.0, "Offset Y (mm)"),
    ],
}

# ── TOML writer (stdlib tomllib is read-only) ─────────────────────────────────

def _write_toml(data: dict, path: Path) -> None:
    lines: list[str] = []
    for section, values in data.items():
        lines.append(f"[{section}]")
        if isinstance(values, dict):
            for k, v in values.items():
                if isinstance(v, bool):
                    lines.append(f"{k} = {'true' if v else 'false'}")
                elif isinstance(v, str):
                    lines.append(f'{k} = "{v}"')
                elif isinstance(v, list):
                    items = ", ".join(f'"{x}"' if isinstance(x, str) else str(x) for x in v)
                    lines.append(f"{k} = [{items}]")
                else:
                    lines.append(f"{k} = {v}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")

# ── Heightmap helpers ─────────────────────────────────────────────────────────

def _compute_hmap(image_path: str, params: dict) -> np.ndarray | None:
    """Compute heightmap from image + params. Returns None on error."""
    try:
        gray = load_grayscale(image_path)
    except Exception:
        return None

    h = params["heightmap"]
    s = params["stl"]
    t = params.get("transform", {})
    pixel_size_mm = h["pixel_size_mm"]
    bevel_px = h["bevel_mm"] / pixel_size_mm
    blur_px  = h["blur_mm"]  / pixel_size_mm

    # Transform: scale + offset (applied before margin).
    sx = float(t.get("scale_x", 1.0))
    sy = sx if t.get("scale_locked", True) else float(t.get("scale_y", 1.0))
    ox = float(t.get("offset_x_mm", 0.0)) / pixel_size_mm
    oy = float(t.get("offset_y_mm", 0.0)) / pixel_size_mm
    if abs(sx - 1.0) > 1e-4 or abs(sy - 1.0) > 1e-4 or abs(ox) > 0.1 or abs(oy) > 0.1:
        fill = detect_border_color(gray)
        gray = transform_image(gray, sx, sy, ox, oy, fill=fill)

    margin_mm = _resolve_margin_mm(params)
    if margin_mm != 0:
        ref_w = s["width_mm"] if s["shape"] == "square" else s["diameter_mm"]
        ref_h = s["height_mm"] if s["shape"] == "square" else s["diameter_mm"]
        try:
            fill = detect_border_color(gray)
            gray = add_margin(gray, margin_mm, ref_w, ref_h, fill=fill)
        except ValueError:
            pass

    mask = apply_threshold(gray, h["threshold"], h["invert"])
    return build_heightmap(mask, max(bevel_px, 0.01), h["curve"], blur_px)


def _shade(hmap: np.ndarray) -> np.ndarray:
    """Apply fake diffuse lighting to heightmap → uint8 RGB array."""
    gy, gx = np.gradient(hmap.astype(np.float32))
    nx, ny, nz = -gx, -gy, np.ones_like(hmap, dtype=np.float32)
    mag = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
    nx /= mag; ny /= mag; nz /= mag
    lx, ly, lz = 0.45, 0.35, 0.82
    ln = np.sqrt(lx*lx + ly*ly + lz*lz)
    lx /= ln; ly /= ln; lz /= ln
    diffuse = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    lit = np.clip(0.30 + 0.70 * diffuse, 0.0, 1.0)
    base = 0.55 + 0.45 * hmap
    rgb_v = np.clip(lit * base, 0.0, 1.0)
    arr = (rgb_v * 255).astype(np.uint8)
    return np.stack([arr, arr, arr], axis=-1)


def _overlay_shape(rgb: np.ndarray, shape: str) -> np.ndarray:
    """Draw a thin circle or rectangle boundary on the preview RGB image."""
    h, w = rgb.shape[:2]
    out = rgb.copy()
    col = np.array([80, 200, 255], dtype=np.uint8)
    if shape in ("round", "stamp"):
        cx, cy = w / 2, h / 2
        r = min(cx, cy) * 0.97
        theta = np.linspace(0, 2 * np.pi, 1200)
        xs = np.clip((cx + r * np.cos(theta)).astype(int), 0, w - 1)
        ys = np.clip((cy + r * np.sin(theta)).astype(int), 0, h - 1)
        out[ys, xs] = col
    else:
        bx = max(1, int(w * 0.015))
        by = max(1, int(h * 0.015))
        out[by:h-by, bx:bx+2] = col
        out[by:h-by, w-bx-2:w-bx] = col
        out[by:by+2, bx:w-bx] = col
        out[h-by-2:h-by, bx:w-bx] = col
    return out

# ── Scrollable frame helper ───────────────────────────────────────────────────

class ScrollFrame(ttk.Frame):
    """A vertically scrollable container."""
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        vscroll = ttk.Scrollbar(self, orient="vertical")
        vscroll.pack(side="right", fill="y")
        self._canvas = tk.Canvas(self, yscrollcommand=vscroll.set, highlightthickness=0)
        self._canvas.pack(side="left", fill="both", expand=True)
        vscroll.config(command=self._canvas.yview)
        self.inner = ttk.Frame(self._canvas)
        self._win = self._canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_inner_configure)
        self._canvas.bind("<Configure>", self._on_canvas_configure)
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self._canvas.bind_all("<Button-4>", self._on_mousewheel)
        self._canvas.bind_all("<Button-5>", self._on_mousewheel)

    def _on_inner_configure(self, _e):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas_configure(self, e):
        self._canvas.itemconfig(self._win, width=e.width)

    def _on_mousewheel(self, e):
        if e.num == 4 or e.delta > 0:
            self._canvas.yview_scroll(-1, "units")
        else:
            self._canvas.yview_scroll(1, "units")

# ── Parameter panel ───────────────────────────────────────────────────────────

class ParamPanel(ttk.Notebook):
    """Tabbed parameter panel.  Calls on_change() whenever any value changes."""

    def __init__(self, parent, params: dict, on_change):
        super().__init__(parent)
        self._params = params
        self._on_change = on_change
        self._vars: dict[tuple, tk.Variable] = {}
        for tab_name, entries in PARAM_SCHEMA.items():
            sf = ScrollFrame(self)
            self.add(sf, text=tab_name)
            self._build_tab(sf.inner, entries)

    def _build_tab(self, frame: ttk.Frame, entries: list):
        for row, entry in enumerate(entries):
            sec, key, wtype, lo, hi, label = entry
            lbl = ttk.Label(frame, text=label, width=18, anchor="w")
            lbl.grid(row=row, column=0, sticky="w", padx=(6, 2), pady=2)
            val = self._params[sec][key]

            if wtype == "check":
                var = tk.BooleanVar(value=bool(val))
                w = ttk.Checkbutton(frame, variable=var,
                                    command=lambda s=sec, k=key, v=var: self._set(s, k, v.get()))
                w.grid(row=row, column=1, sticky="w", padx=4)
                self._vars[(sec, key)] = var

            elif wtype == "combo":
                var = tk.StringVar(value=str(val))
                w = ttk.Combobox(frame, textvariable=var, values=lo,
                                 state="readonly", width=10)
                w.bind("<<ComboboxSelected>>",
                       lambda _e, s=sec, k=key, v=var: self._set(s, k, v.get()))
                w.grid(row=row, column=1, sticky="ew", padx=4)
                self._vars[(sec, key)] = var

            elif wtype in ("scale_f", "scale_i"):
                var = tk.DoubleVar(value=float(val))
                entry_var = tk.StringVar(value=self._fmt(val, wtype))

                scale = ttk.Scale(frame, orient="horizontal", from_=lo, to=hi,
                                  variable=var, length=140)
                scale.grid(row=row, column=1, sticky="ew", padx=(4, 0))

                ent = ttk.Entry(frame, textvariable=entry_var, width=7)
                ent.grid(row=row, column=2, padx=(2, 6))

                def _scale_moved(_, s=sec, k=key, v=var, ev=entry_var, wt=wtype):
                    raw = v.get()
                    cooked = int(round(raw)) if wt == "scale_i" else raw
                    ev.set(self._fmt(cooked, wt))
                    self._set(s, k, cooked)

                def _entry_committed(event, s=sec, k=key, ev=entry_var, sv=var, wt=wtype):
                    try:
                        raw = float(ev.get())
                        cooked = int(round(raw)) if wt == "scale_i" else raw
                        sv.set(cooked)
                        self._set(s, k, cooked)
                    except ValueError:
                        pass

                scale.bind("<ButtonRelease-1>", _scale_moved)
                scale.bind("<Motion>", _scale_moved)
                ent.bind("<Return>", _entry_committed)
                ent.bind("<FocusOut>", _entry_committed)
                self._vars[(sec, key)] = var
                frame.columnconfigure(1, weight=1)

    @staticmethod
    def _fmt(val, wtype: str) -> str:
        if wtype == "scale_i":
            return str(int(round(val)))
        return f"{float(val):.3f}".rstrip("0").rstrip(".")

    def _set(self, section: str, key: str, value):
        self._params[section][key] = value
        self._on_change()

    def sync_to(self, params: dict):
        """Push external params dict into all widgets."""
        self._params.update(copy.deepcopy(params))
        for (sec, key), var in self._vars.items():
            val = params.get(sec, {}).get(key)
            if val is None:
                continue
            if isinstance(var, tk.BooleanVar):
                var.set(bool(val))
            elif isinstance(var, tk.StringVar):
                var.set(str(val))
            else:
                var.set(float(val))

# ── Main application ──────────────────────────────────────────────────────────

class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Relief Tools — Artist GUI")
        root.minsize(1100, 650)

        self._params: dict = copy.deepcopy(DEFAULTS)
        self._images: list[str] = []
        self._selected: int = -1
        self._project_path: Path | None = None

        self._preview_job = None      # pending after() id
        self._preview_photo = None    # keep reference to PhotoImage
        self._sw_ready = False
        self._sw_verts: np.ndarray | None = None   # (N, 3) centred/scaled
        self._sw_faces: np.ndarray | None = None   # (M, 3) int
        self._sw_fnorms: np.ndarray | None = None  # (M, 3) float32
        self._rot_x = 25.0
        self._rot_y = -20.0
        self._zoom = 2.5
        self._drag_last: tuple | None = None
        self._busy = False
        self._resize_job = None
        self._resize_pg_job = None
        self._last_root_h = 0

        self._build_ui()
        self._load_session()
        self._try_init_pygame()
        root.after(50, self._pump_pygame)
        # Delay resize binding so it doesn't fire during initial layout passes
        root.after(600, lambda: root.bind("<Configure>", self._on_root_resize))
        root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self):
        if self._sw_ready:
            try:
                pygame.quit()
            except Exception:
                pass
        self.root.destroy()

    def _on_root_resize(self, e):
        if e.widget is not self.root:
            return
        if abs(e.height - self._last_root_h) < 2:
            return
        self._last_root_h = e.height
        if self._resize_job:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(80, self._apply_square_size)

    def _apply_square_size(self):
        self._resize_job = None
        # Each pane gets half the usable height (minus toolbar + chrome).
        rh = self.root.winfo_height()
        side = max(150, (rh - 115) // 2)
        self._canvas.configure(width=side, height=side)
        self._gl_frame.configure(width=side, height=side)
        self._schedule_preview()
        if self._sw_ready:
            if self._resize_pg_job:
                self.root.after_cancel(self._resize_pg_job)
            self._resize_pg_job = self.root.after(200, lambda s=side: self._resize_pygame(s))

    def _resize_pygame(self, side: int):
        self._resize_pg_job = None
        if not self._sw_ready:
            return
        try:
            self._pg_surface = pygame.display.set_mode((side, side))
            self._render_sw()
        except Exception:
            pass

    # ── UI construction ────────────────────────────────────────────────────────

    def _build_ui(self):
        root = self.root
        # Left and right expand; center column stays as wide as its square panes.
        root.columnconfigure(0, weight=1, minsize=180)
        root.columnconfigure(1, weight=0)
        root.columnconfigure(2, weight=1, minsize=260)
        root.rowconfigure(0, weight=1)

        # Left: image list — expands horizontally with the window
        left = ttk.Frame(root)
        left.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=6)
        self._build_image_panel(left)

        # Center: two square preview panes — width driven by their content
        center = ttk.Frame(root)
        center.grid(row=0, column=1, sticky="ns", padx=6, pady=6)
        center.columnconfigure(0, weight=0)
        self._build_shaded_panel(center)
        self._build_3d_panel(center)

        # Right: parameters — expands horizontally with the window
        right = ttk.Frame(root)
        right.grid(row=0, column=2, sticky="nsew", padx=(0, 6), pady=6)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        self._param_panel = ParamPanel(right, self._params, self._on_param_change)
        self._param_panel.grid(row=0, column=0, sticky="nsew")

        # Bottom toolbar
        bar = ttk.Frame(root)
        bar.grid(row=1, column=0, columnspan=3, sticky="ew", padx=6, pady=(0, 6))
        ttk.Button(bar, text="Build STL",      command=self._build_stl).pack(side="left", padx=4)
        ttk.Button(bar, text="Batch all",      command=self._batch_build).pack(side="left", padx=4)
        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=6)
        ttk.Button(bar, text="Save project",   command=self._save_project).pack(side="left", padx=4)
        ttk.Button(bar, text="Load project",   command=self._load_project).pack(side="left", padx=4)
        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=6)
        ttk.Button(bar, text="Preview 3D",     command=self._update_3d).pack(side="left", padx=4)

        self._status = ttk.Label(bar, text="Ready.", anchor="w")
        self._status.pack(side="left", padx=10, fill="x", expand=True)

    def _build_image_panel(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)

        ttk.Label(parent, text="Images", font=("", 10, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))

        lb_frame = ttk.Frame(parent)
        lb_frame.grid(row=1, column=0, columnspan=2, sticky="nsew")
        lb_frame.columnconfigure(0, weight=1)
        lb_frame.rowconfigure(0, weight=1)

        self._lb = tk.Listbox(lb_frame, selectmode="single", activestyle="dotbox")
        self._lb.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(lb_frame, orient="vertical", command=self._lb.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self._lb.configure(yscrollcommand=sb.set)
        self._lb.bind("<<ListboxSelect>>", self._on_image_select)

        btn_frame = ttk.Frame(parent)
        btn_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        ttk.Button(btn_frame, text="+ Add",    command=self._add_images).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="− Remove", command=self._remove_image).pack(side="left", padx=2)

    def _build_shaded_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="Shaded preview (live)")
        frame.grid(row=0, column=0, sticky="nsew", pady=(0, 4))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        self._canvas = tk.Canvas(frame, width=PREVIEW_PX, height=PREVIEW_PX,
                                 bg="#1e1e1e", cursor="crosshair")
        self._canvas.grid(row=0, column=0, sticky="nsew")
        self._canvas.bind("<Configure>", lambda _e: self._schedule_preview())

    def _build_3d_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="3D preview  (drag to rotate · scroll to zoom)")
        frame.grid(row=1, column=0, sticky="nsew", pady=(4, 0))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        self._gl_frame = tk.Frame(frame, width=GL_PX, height=GL_PX, bg="#1e1e22")
        self._gl_frame.grid(row=0, column=0)
        self._gl_frame.pack_propagate(False)
        self._gl_frame.grid_propagate(False)

        self._gl_placeholder = ttk.Label(
            self._gl_frame,
            text="Click 'Preview 3D' to render." if HAS_PG else "pygame not installed.",
            background="#1e1e22", foreground="#666",
        )
        self._gl_placeholder.place(relx=0.5, rely=0.5, anchor="center")

        self._gl_frame.bind("<Button-1>",        self._gl_mouse_down)
        self._gl_frame.bind("<B1-Motion>",        self._gl_mouse_drag)
        self._gl_frame.bind("<ButtonRelease-1>",  self._gl_mouse_up)
        self._gl_frame.bind("<Button-4>",         self._gl_scroll)
        self._gl_frame.bind("<Button-5>",         self._gl_scroll)

    # ── pygame software 3-D ───────────────────────────────────────────────────

    def _try_init_pygame(self):
        if not HAS_PG:
            return
        self._gl_frame.update()
        win_id = self._gl_frame.winfo_id()
        w = max(self._gl_frame.winfo_width(), GL_PX)
        h = max(self._gl_frame.winfo_height(), GL_PX)
        try:
            os.environ["SDL_WINDOWID"]    = str(win_id)
            os.environ["SDL_VIDEODRIVER"] = "x11"
            pygame.display.init()
            self._pg_surface = pygame.display.set_mode((w, h))
            self._gl_placeholder.place_forget()
            self._sw_ready = True
            self._render_sw()
        except Exception as exc:
            self._gl_placeholder.configure(text=f"3D init failed:\n{exc}")

    def _render_sw(self):
        """Software painter-algorithm renderer drawn into the embedded SDL surface."""
        if not self._sw_ready:
            return
        surf = self._pg_surface
        w, h = surf.get_size()
        surf.fill((28, 28, 32))

        if self._sw_verts is None:
            pygame.display.flip()
            return

        verts  = self._sw_verts   # (N, 3)
        faces  = self._sw_faces   # (M, 3)
        fnorms = self._sw_fnorms  # (M, 3)

        # Build rotation matrix (Rx * Ry)
        rx, ry = np.radians(self._rot_x), np.radians(self._rot_y)
        cx, sx = np.cos(rx), np.sin(rx)
        cy, sy = np.cos(ry), np.sin(ry)
        Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float32)
        Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
        R = Rx @ Ry

        rv = verts  @ R.T   # rotated vertices (N, 3)
        rn = fnorms @ R.T   # rotated normals  (M, 3)

        # Perspective projection
        dist = self._zoom
        fov  = min(w, h) * 0.52
        denom = rv[:, 2] + dist        # (N,)
        denom = np.where(np.abs(denom) < 0.001, 0.001, denom)
        sx_arr = rv[:, 0] / denom * fov + w * 0.5
        sy_arr = -rv[:, 1] / denom * fov + h * 0.5
        screen = np.stack([sx_arr, sy_arr], axis=1)  # (N, 2)

        # Face depths (average rotated z)
        fz = rv[faces, 2].mean(axis=1)   # (M,)
        order = np.argsort(fz)            # back-to-front

        # Diffuse shading
        light = np.array([0.45, 0.55, 0.70], dtype=np.float32)
        light /= np.linalg.norm(light)
        diffuse = np.clip(rn @ light, 0.0, 1.0)   # (M,)
        bright  = 0.32 + 0.68 * diffuse            # (M,)
        # Gold coin colour
        base = np.array([218, 185, 110], dtype=np.float32)

        for fi in order:
            v_idx = faces[fi]
            pts = screen[v_idx]            # (3, 2)
            # Back-face cull: skip if winding faces away
            e1 = pts[1] - pts[0]
            e2 = pts[2] - pts[0]
            if e1[0] * e2[1] - e1[1] * e2[0] > 0:
                continue
            b = float(bright[fi])
            c = (int(base[0]*b), int(base[1]*b), int(base[2]*b))
            pygame.draw.polygon(surf, c, [(int(p[0]), int(p[1])) for p in pts])

        pygame.display.flip()

    def _pump_pygame(self):
        if self._sw_ready:
            try:
                pygame.event.pump()
            except Exception:
                pass
        self.root.after(40, self._pump_pygame)

    def _gl_mouse_down(self, e):
        self._drag_last = (e.x, e.y)

    def _gl_mouse_drag(self, e):
        if self._drag_last:
            dx = e.x - self._drag_last[0]
            dy = e.y - self._drag_last[1]
            self._rot_y += dx * 0.55
            self._rot_x += dy * 0.55
            self._drag_last = (e.x, e.y)
            self._render_sw()

    def _gl_mouse_up(self, _e):
        self._drag_last = None

    def _gl_scroll(self, e):
        if e.num == 4:
            self._zoom = max(0.8, self._zoom - 0.15)
        else:
            self._zoom = min(12.0, self._zoom + 0.15)
        self._render_sw()

    # ── Session persistence ────────────────────────────────────────────────────

    def _load_session(self):
        if not SESSION_PATH.exists():
            return
        try:
            with open(SESSION_PATH, "rb") as f:
                data = tomllib.load(f)
            for p in data.get("images", {}).get("paths", []):
                if Path(p).exists() and p not in self._images:
                    self._images.append(p)
                    self._lb.insert("end", Path(p).name)
            if self._images:
                self._lb.selection_set(0)
                self._selected = 0
                self._schedule_preview()
        except Exception:
            pass

    def _save_session(self):
        try:
            SESSION_PATH.parent.mkdir(parents=True, exist_ok=True)
            _write_toml({"images": {"paths": self._images}}, SESSION_PATH)
        except Exception:
            pass

    # ── Image list ─────────────────────────────────────────────────────────────

    def _open_image_dialog(self) -> tuple:
        """Open file chooser: larger size, hidden folders suppressed."""
        try:
            self.root.tk.call("set", "::tk::dialog::file::showHiddenVar", "0")
        except Exception:
            pass
        # After 120 ms the dialog's toplevel exists; resize it from inside its own event loop.
        def _resize_dialog():
            for w in self.root.winfo_children():
                if isinstance(w, tk.Toplevel):
                    w.geometry("960x640")
                    break
        self.root.after(120, _resize_dialog)
        initial = str(Path(self._images[-1]).parent) if self._images else str(Path.home())
        return filedialog.askopenfilenames(
            title="Add images",
            initialdir=initial,
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff"), ("All", "*.*")],
        )

    def _add_images(self):
        paths = self._open_image_dialog()
        for p in paths:
            if p not in self._images:
                self._images.append(p)
                self._lb.insert("end", Path(p).name)
        if paths:
            self._lb.selection_clear(0, "end")
            self._lb.selection_set(len(self._images) - 1)
            self._on_image_select()
            self._save_session()

    def _remove_image(self):
        sel = self._lb.curselection()
        if not sel:
            return
        idx = sel[0]
        self._lb.delete(idx)
        del self._images[idx]
        self._selected = -1
        self._save_session()

    def _on_image_select(self, _e=None):
        sel = self._lb.curselection()
        self._selected = sel[0] if sel else -1
        self._schedule_preview()

    # ── Parameter changes ──────────────────────────────────────────────────────

    def _on_param_change(self):
        t = self._params.get("transform", {})
        if t.get("scale_locked", True):
            sx = float(t.get("scale_x", 1.0))
            if abs(float(t.get("scale_y", 1.0)) - sx) > 1e-9:
                self._params["transform"]["scale_y"] = sx
                var = self._param_panel._vars.get(("transform", "scale_y"))
                if var is not None:
                    var.set(sx)
        self._schedule_preview()

    def _schedule_preview(self):
        if self._preview_job:
            self.root.after_cancel(self._preview_job)
        self._preview_job = self.root.after(DEBOUNCE_MS, self._refresh_shaded)

    # ── Shaded preview ─────────────────────────────────────────────────────────

    def _refresh_shaded(self):
        self._preview_job = None
        if self._selected < 0 or self._selected >= len(self._images):
            self._canvas.delete("all")
            self._canvas.create_text(
                PREVIEW_PX // 2, PREVIEW_PX // 2,
                text="← Add and select an image", fill="#666", font=("", 11)
            )
            return

        hmap = _compute_hmap(self._images[self._selected], self._params)
        if hmap is None:
            self._canvas.create_text(
                PREVIEW_PX // 2, PREVIEW_PX // 2,
                text="Could not load image", fill="#f88", font=("", 11)
            )
            return

        rgb = _shade(hmap)
        rgb = _overlay_shape(rgb, self._params["stl"]["shape"])

        cw = max(self._canvas.winfo_width(),  PREVIEW_PX)
        ch = max(self._canvas.winfo_height(), PREVIEW_PX)
        img = Image.fromarray(rgb, "RGB").resize((cw, ch), Image.LANCZOS)
        self._preview_photo = ImageTk.PhotoImage(img)
        self._canvas.delete("all")
        self._canvas.create_image(0, 0, anchor="nw", image=self._preview_photo)

    # ── 3D preview ─────────────────────────────────────────────────────────────

    def _update_3d(self):
        if not self._sw_ready:
            messagebox.showinfo("3D not available", "pygame not available.")
            return
        if self._selected < 0 or self._selected >= len(self._images):
            self._set_status("Select an image first.")
            return

        self._set_status("Building 3D preview mesh…")
        params = copy.deepcopy(self._params)
        image  = self._images[self._selected]

        def worker():
            try:
                hmap = _compute_hmap(image, params)
                if hmap is None:
                    self.root.after(0, lambda: self._set_status("Could not load image."))
                    return

                hmap = clamp_to_max(hmap, GL_PREVIEW_MAX_PX)
                hmap = downsample_hmap(hmap, params["stl"]["downsample"])

                s = params["stl"]
                mesh = build_mesh(
                    hmap, shape=s["shape"],
                    width_mm=s["width_mm"], height_mm=s["height_mm"],
                    diameter_mm=s["diameter_mm"],
                    base_thickness_mm=s["base_thickness_mm"],
                    relief_depth_mm=s["relief_depth_mm"],
                    mode="positive",
                    handle_diameter_mm=s["handle_diameter_mm"],
                    handle_height_mm=s["handle_height_mm"],
                    dome_mm=s.get("dome_mm", 0.0),
                    dome_radius_mm=s.get("dome_radius_mm", 0.0),
                )

                verts  = mesh.vertices.astype(np.float32)
                faces  = mesh.faces.astype(np.int32)
                fnorms = mesh.face_normals.astype(np.float32)

                # Centre and scale to fit view
                centre = verts.mean(axis=0)
                verts -= centre
                scale = np.abs(verts).max()
                if scale > 0:
                    verts /= scale

                n_faces = len(faces)
                self.root.after(0, lambda v=verts, f=faces, n=fnorms, nf=n_faces:
                                self._upload_mesh(v, f, n, nf))
            except Exception as exc:
                self.root.after(0, lambda e=exc: self._set_status(f"3D error: {e}"))

        threading.Thread(target=worker, daemon=True).start()

    def _upload_mesh(self, verts, faces, fnorms, n_faces):
        self._sw_verts  = verts
        self._sw_faces  = faces
        self._sw_fnorms = fnorms
        self._render_sw()
        self._set_status(f"3D preview: {n_faces} faces.  Drag to rotate, scroll to zoom.")

    # ── Build STL ─────────────────────────────────────────────────────────────

    def _build_stl(self):
        if self._selected < 0 or self._selected >= len(self._images):
            messagebox.showwarning("No selection", "Select an image first.")
            return
        self._run_pipeline([self._images[self._selected]])

    def _batch_build(self):
        if not self._images:
            messagebox.showwarning("No images", "Add images first.")
            return
        self._run_pipeline(list(self._images))

    def _run_pipeline(self, paths: list[str]):
        if self._busy:
            return
        self._busy = True
        params = copy.deepcopy(self._params)

        def worker():
            from auto_relief import (
                validate_config, _output_tag,
                clamp_to_max, downsample_hmap,
            )
            from relief_tools.image_processing import save_heightmap, save_preview

            for image_path in paths:
                p = Path(image_path)
                self.root.after(0, lambda n=p.name: self._set_status(f"Processing {n}…"))
                try:
                    validate_config(params)
                except Exception as exc:
                    self.root.after(0, lambda e=exc: messagebox.showerror("Config error", str(e)))
                    continue

                hmap = _compute_hmap(image_path, params)
                if hmap is None:
                    self.root.after(0, lambda n=p.name:
                                    self._set_status(f"Skipped {n}: load error."))
                    continue

                out_dir = p.parent
                stem = p.stem

                if params["output"]["save_heightmap"]:
                    save_heightmap(hmap, str(out_dir / f"{stem}_heightmap.png"))
                if params["output"]["save_preview"]:
                    save_preview(hmap, str(out_dir / f"{stem}_preview.png"))

                hmap2 = clamp_to_max(hmap, params["stl"]["max_size_px"])
                hmap2 = downsample_hmap(hmap2, params["stl"]["downsample"])
                if hmap2.shape[0] < 2 or hmap2.shape[1] < 2:
                    self.root.after(0, lambda n=p.name:
                                    self._set_status(f"Skipped {n}: too small after downsample."))
                    continue

                margin_mm = _resolve_margin_mm(params)
                modes_str = params["output"]["modes"]
                mode_list = ["positive", "negative"] if modes_str == "both" else [modes_str]

                for mode in mode_list:
                    tag = _output_tag(params, mode, margin_mm)
                    stl_path = out_dir / f"{stem}_{tag}.stl"
                    s = params["stl"]
                    mesh = build_mesh(
                        hmap2, shape=s["shape"],
                        width_mm=s["width_mm"], height_mm=s["height_mm"],
                        diameter_mm=s["diameter_mm"],
                        base_thickness_mm=s["base_thickness_mm"],
                        relief_depth_mm=s["relief_depth_mm"],
                        mode=mode,
                        handle_diameter_mm=s["handle_diameter_mm"],
                        handle_height_mm=s["handle_height_mm"],
                        dome_mm=s.get("dome_mm", 0.0),
                        dome_radius_mm=s.get("dome_radius_mm", 0.0),
                    )
                    mesh.export(str(stl_path))
                    self.root.after(0, lambda fp=stl_path:
                                    self._set_status(f"Saved → {fp.name}"))

            self.root.after(0, lambda: self._set_status(
                f"Done. {len(paths)} image(s) processed."))
            self._busy = False

        threading.Thread(target=worker, daemon=True).start()

    # ── Project save / load ────────────────────────────────────────────────────

    def _save_project(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".toml",
            filetypes=[("TOML project", "*.toml"), ("All", "*.*")],
            initialfile=self._project_path.name if self._project_path else "project.toml",
        )
        if not path:
            return
        data = copy.deepcopy(self._params)
        data["images"] = {"paths": self._images}
        _write_toml(data, Path(path))
        self._project_path = Path(path)
        self._set_status(f"Project saved → {Path(path).name}")

    def _load_project(self):
        path = filedialog.askopenfilename(
            filetypes=[("TOML project", "*.toml"), ("All", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "rb") as f:
                data = tomllib.load(f)
        except Exception as exc:
            messagebox.showerror("Load error", str(exc))
            return

        images = data.pop("images", {}).get("paths", [])
        for sec in DEFAULTS:
            if sec in data:
                self._params[sec].update(data[sec])

        self._lb.delete(0, "end")
        self._images.clear()
        for img_path in images:
            if Path(img_path).exists():
                self._images.append(img_path)
                self._lb.insert("end", Path(img_path).name)

        self._param_panel.sync_to(self._params)
        self._project_path = Path(path)
        self._schedule_preview()
        self._set_status(f"Project loaded: {Path(path).name}  ({len(self._images)} images)")

    # ── Utilities ──────────────────────────────────────────────────────────────

    def _set_status(self, msg: str):
        self._status.configure(text=msg)


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
