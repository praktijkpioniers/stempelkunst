import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter


def load_grayscale(path: str) -> np.ndarray:
    # Imago in formam cineream convertitur.
    return np.array(Image.open(path).convert("L"), dtype=np.float32) / 255.0


def apply_threshold(gray: np.ndarray, threshold: int, invert: bool) -> np.ndarray:
    # Imago ad larvam bivalem reducitur.
    mask = (gray * 255.0 >= threshold).astype(np.float32)
    if invert:
        mask = 1.0 - mask
    return mask


def _apply_curve(t: np.ndarray, curve: str) -> np.ndarray:
    # Curva ad valorem t applicatur.
    if curve == "linear":
        return t
    elif curve == "smooth":
        return t * t * (3.0 - 2.0 * t)
    elif curve == "round":
        return np.sin(t * (np.pi / 2.0))
    else:
        raise ValueError(f"Unknown curve '{curve}'. Choose: linear, smooth, round.")


def build_heightmap(
    mask: np.ndarray,
    bevel_px: float,
    curve: str,
    blur_px: float,
) -> np.ndarray:
    # Transformatio distantiae ad altitudinem convertit.
    dist = distance_transform_edt(mask)
    t = np.clip(dist / bevel_px, 0.0, 1.0)
    hmap = _apply_curve(t, curve)
    if blur_px > 0.0:
        hmap = gaussian_filter(hmap, sigma=blur_px)
        hmap = np.clip(hmap, 0.0, 1.0)
    return hmap


def transform_image(
    arr: np.ndarray,
    scale_x: float,
    scale_y: float,
    offset_x_px: float,
    offset_y_px: float,
    fill: float = 0.0,
) -> np.ndarray:
    # Imago scalatur et in tabula desideratis pixelis collocatur.
    rows, cols = arr.shape
    new_cols = max(1, round(cols * scale_x))
    new_rows = max(1, round(rows * scale_y))
    pil = Image.fromarray((arr * 255.0).astype(np.uint8), mode="L")
    scaled = np.array(pil.resize((new_cols, new_rows), Image.LANCZOS), dtype=np.float32) / 255.0
    out = np.full((rows, cols), float(fill), dtype=np.float32)
    # Top-left of scaled content on the output canvas (content centred + offset).
    x0 = round(cols / 2.0 + offset_x_px - new_cols / 2.0)
    y0 = round(rows / 2.0 + offset_y_px - new_rows / 2.0)
    dst_x0 = max(0, x0);          dst_y0 = max(0, y0)
    dst_x1 = min(cols, x0 + new_cols); dst_y1 = min(rows, y0 + new_rows)
    src_x0 = dst_x0 - x0;         src_y0 = dst_y0 - y0
    src_x1 = src_x0 + (dst_x1 - dst_x0); src_y1 = src_y0 + (dst_y1 - dst_y0)
    if dst_x1 > dst_x0 and dst_y1 > dst_y0:
        out[dst_y0:dst_y1, dst_x0:dst_x1] = scaled[src_y0:src_y1, src_x0:src_x1]
    return out


def detect_border_color(gray: np.ndarray) -> float:
    # Color fundi ex pixelis extremis imaginis per medianum aestimatur.
    border = np.concatenate([
        gray[0, :], gray[-1, :], gray[1:-1, 0], gray[1:-1, -1]
    ])
    return float(np.median(border))


def add_margin(
    arr: np.ndarray,
    margin_mm: float,
    width_mm: float,
    height_mm: float,
    fill: float = 0.0,
) -> np.ndarray:
    # Margines positivi adduntur; negativi imaginem tondent (zoom in).
    rows, cols = arr.shape
    inner_w = width_mm - 2.0 * margin_mm
    inner_h = height_mm - 2.0 * margin_mm
    if inner_w <= 0 or inner_h <= 0:
        raise ValueError(
            f"margin_mm={margin_mm} too large for plate {width_mm}x{height_mm} mm."
        )
    delta_x = margin_mm * cols / inner_w
    delta_y = margin_mm * rows / inner_h
    if delta_x >= 0 and delta_y >= 0:
        return np.pad(arr, ((round(delta_y), round(delta_y)),
                            (round(delta_x), round(delta_x))), constant_values=fill)
    # Negative margin: crop symmetrically to zoom in.
    cx = min(round(-delta_x), cols // 2 - 1)
    cy = min(round(-delta_y), rows // 2 - 1)
    if cols - 2 * cx < 2 or rows - 2 * cy < 2:
        raise ValueError(f"margin_mm={margin_mm} crops image to nothing.")
    return arr[cy: rows - cy, cx: cols - cx]


def save_heightmap(hmap: np.ndarray, path: str) -> None:
    # Heightmap ut imago cinerea servatur.
    img = Image.fromarray((hmap * 255.0).astype(np.uint8), mode="L")
    img.save(path)


def save_preview(hmap: np.ndarray, path: str) -> None:
    # Imago colorata ad inspectionem servatur (viridis colormap simulatur).
    arr = (hmap * 255.0).astype(np.uint8)
    rgb = np.stack([arr, arr, arr], axis=-1)
    Image.fromarray(rgb, mode="RGB").save(path)
