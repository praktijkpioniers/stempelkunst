import numpy as np
import trimesh


def _dome_offsets(
    xg: np.ndarray,
    yg: np.ndarray,
    cx: float,
    cy: float,
    r_plate: float,
    dome_mm: float,
    dome_radius_mm: float = 0.0,
) -> np.ndarray:
    # dome_mm    = sag at center in mm (+ convex, - concave); always the actual displacement.
    # dome_radius_mm = sphere radius controlling curve shape (larger = flatter).
    #   When > 0: profile normalized so center = dome_mm, curvature from dome_radius_mm.
    #   When 0:   R derived from dome_mm alone (original behaviour).
    if abs(dome_mm) < 1e-6:
        return np.zeros_like(xg, dtype=np.float64)
    if abs(dome_radius_mm) > 1e-6:
        R = abs(dome_radius_mm)
        if R < r_plate:
            raise ValueError(
                f"dome_radius_mm ({dome_radius_mm:.3f}) must be >= plate radius ({r_plate:.3f} mm)."
            )
        natural_sag = R - np.sqrt(max(R ** 2 - r_plate ** 2, 0.0))
        if natural_sag < 1e-10:
            return np.zeros_like(xg, dtype=np.float64)
        scale = dome_mm / natural_sag
    else:
        R = (r_plate ** 2 + dome_mm ** 2) / (2.0 * abs(dome_mm))
        scale = np.sign(dome_mm)  # natural_sag == |dome_mm| by construction
    r = np.sqrt((xg - cx) ** 2 + (yg - cy) ** 2)
    r_safe = np.minimum(r, r_plate * (1.0 - 1e-7))
    raw = np.sqrt(R ** 2 - r_safe ** 2) - np.sqrt(R ** 2 - r_plate ** 2)
    return raw * scale


def _make_square_mesh(
    hmap: np.ndarray,
    width_mm: float,
    height_mm: float,
    base_thickness_mm: float,
    relief_depth_mm: float,
    mode: str,
    dome_mm: float = 0.0,
    dome_radius_mm: float = 0.0,
) -> trimesh.Trimesh:
    # Reticulum quadratum ex heightmap construitur.
    rows, cols = hmap.shape

    xs = np.linspace(0.0, width_mm, cols)
    ys = np.linspace(0.0, height_mm, rows)
    xg, yg = np.meshgrid(xs, ys)

    if mode == "positive":
        zg = (base_thickness_mm + hmap * relief_depth_mm).astype(np.float64)
    else:
        zg = (base_thickness_mm - hmap * relief_depth_mm).astype(np.float64)

    # Semidiameter ad angulos computata ut ibi offset = 0.
    cx, cy = width_mm / 2.0, height_mm / 2.0
    r_plate = np.sqrt(cx ** 2 + cy ** 2)
    dome = _dome_offsets(xg, yg, cx, cy, r_plate, dome_mm, dome_radius_mm)

    zg = zg + dome
    bot_z = np.zeros_like(zg)

    z_shift = float(zg.min())
    if z_shift < 0:
        zg -= z_shift

    top_verts = np.stack([xg.ravel(), yg.ravel(), zg.ravel()], axis=-1)
    bot_verts = np.stack([xg.ravel(), yg.ravel(), bot_z.ravel()], axis=-1)
    vertices = np.vstack([top_verts, bot_verts])
    n = rows * cols

    faces = []

    def idx(r, c):
        return r * cols + c

    # Trianguli superficiei superioris (normalis +z).
    for r in range(rows - 1):
        for c in range(cols - 1):
            a = idx(r, c);     b = idx(r, c + 1)
            d = idx(r + 1, c + 1); e = idx(r + 1, c)
            faces.append([a, b, d])
            faces.append([a, d, e])

    # Trianguli basis (normalis -z).
    for r in range(rows - 1):
        for c in range(cols - 1):
            a = idx(r, c) + n;     b = idx(r, c + 1) + n
            d = idx(r + 1, c + 1) + n; e = idx(r + 1, c) + n
            faces.append([a, d, b])
            faces.append([a, e, d])

    def wall_strip(top_edge, bot_edge):
        # Tabula lateralis inter marginem superiorem et inferiorem construitur.
        edge = list(zip(top_edge, bot_edge))
        for i in range(len(edge) - 1):
            t0, b0 = edge[i]
            t1, b1 = edge[i + 1]
            faces.append([t0, b0, b1])
            faces.append([t0, b1, t1])

    # Murus anticus (y=0, normalis -y): sinister ad dextrum.
    wall_strip(
        [idx(0, c) for c in range(cols)],
        [idx(0, c) + n for c in range(cols)],
    )
    # Murus posticus (y=max, normalis +y): dexter ad sinistrum.
    wall_strip(
        [idx(rows - 1, c) for c in range(cols - 1, -1, -1)],
        [idx(rows - 1, c) + n for c in range(cols - 1, -1, -1)],
    )
    # Murus sinister (x=0, normalis -x): inferior ad superiorem (r decrescit).
    wall_strip(
        [idx(r, 0) for r in range(rows - 1, -1, -1)],
        [idx(r, 0) + n for r in range(rows - 1, -1, -1)],
    )
    # Murus dexter (x=max, normalis +x): superior ad inferiorem (r crescit).
    wall_strip(
        [idx(r, cols - 1) for r in range(rows)],
        [idx(r, cols - 1) + n for r in range(rows)],
    )

    faces = np.array(faces, dtype=np.int64)
    return trimesh.Trimesh(vertices=vertices, faces=faces, process=False)


def _make_round_mesh(
    hmap: np.ndarray,
    diameter_mm: float,
    base_thickness_mm: float,
    relief_depth_mm: float,
    mode: str,
    dome_mm: float = 0.0,
    dome_radius_mm: float = 0.0,
) -> trimesh.Trimesh:
    # Reticulum rotundum ex heightmap construitur.
    rows, cols = hmap.shape
    radius = diameter_mm / 2.0

    xs = np.linspace(-radius, radius, cols)
    ys = np.linspace(-radius, radius, rows)
    xg, yg = np.meshgrid(xs, ys)

    if mode == "positive":
        zg = (base_thickness_mm + hmap * relief_depth_mm).astype(np.float64)
    else:
        zg = (base_thickness_mm - hmap * relief_depth_mm).astype(np.float64)

    dome = _dome_offsets(xg, yg, 0.0, 0.0, radius, dome_mm, dome_radius_mm)

    zg = zg + dome
    bot_z = np.zeros_like(zg)

    z_shift = float(zg.min())
    if z_shift < 0:
        zg -= z_shift

    # Quadratum (r,c) inclusivum est si omnes quattuor anguli intra circulum sunt.
    inside_v = (xg ** 2 + yg ** 2) <= radius ** 2
    inside_q = (
        inside_v[:-1, :-1]
        & inside_v[:-1, 1:]
        & inside_v[1:, :-1]
        & inside_v[1:, 1:]
    )

    # Vertices qui ad minimum unum quadratum inclusum attingunt.
    used = np.zeros((rows, cols), dtype=bool)
    used[:-1, :-1] |= inside_q
    used[:-1, 1:] |= inside_q
    used[1:, :-1] |= inside_q
    used[1:, 1:] |= inside_q

    top_idx = np.full((rows, cols), -1, dtype=np.int64)
    bot_idx = np.full((rows, cols), -1, dtype=np.int64)
    top_verts: list = []
    bot_verts: list = []

    vi = 0
    for r in range(rows):
        for c in range(cols):
            if used[r, c]:
                top_verts.append([xg[r, c], yg[r, c], float(zg[r, c])])
                top_idx[r, c] = vi
                vi += 1

    vib = vi
    for r in range(rows):
        for c in range(cols):
            if used[r, c]:
                bot_verts.append([xg[r, c], yg[r, c], float(bot_z[r, c])])
                bot_idx[r, c] = vib
                vib += 1

    vertices = np.array(top_verts + bot_verts, dtype=np.float64)
    faces = []

    def quad_inside(r, c) -> bool:
        return 0 <= r < rows - 1 and 0 <= c < cols - 1 and inside_q[r, c]

    for r in range(rows - 1):
        for c in range(cols - 1):
            if not inside_q[r, c]:
                continue

            t00 = top_idx[r, c];     t01 = top_idx[r, c + 1]
            t10 = top_idx[r + 1, c]; t11 = top_idx[r + 1, c + 1]
            b00 = bot_idx[r, c];     b01 = bot_idx[r, c + 1]
            b10 = bot_idx[r + 1, c]; b11 = bot_idx[r + 1, c + 1]

            # Superficies superior (normalis +z).
            faces.append([t00, t01, t11])
            faces.append([t00, t11, t10])

            # Superficies inferior (normalis -z).
            faces.append([b00, b11, b01])
            faces.append([b00, b10, b11])

            # Murus septentrionalis (normalis -y).
            if not quad_inside(r - 1, c):
                faces.append([t00, b00, b01])
                faces.append([t00, b01, t01])

            # Murus meridionalis (normalis +y).
            if not quad_inside(r + 1, c):
                faces.append([t10, b11, b10])
                faces.append([t10, t11, b11])

            # Murus occidentalis (normalis -x).
            if not quad_inside(r, c - 1):
                faces.append([t00, b10, b00])
                faces.append([t00, t10, b10])

            # Murus orientalis (normalis +x).
            if not quad_inside(r, c + 1):
                faces.append([t01, b01, b11])
                faces.append([t01, b11, t11])

    faces = np.array(faces, dtype=np.int64)
    raw = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)

    # Cylindrus ad scalas angulares removeandas adhibetur.
    z_top_max = float(zg[inside_v].max()) + 0.01
    z_bot_min = float(bot_z[inside_v].min()) - 0.01
    clip_h = z_top_max - z_bot_min
    clip_cyl = trimesh.creation.cylinder(
        radius=diameter_mm / 2.0, height=clip_h, sections=128
    )
    clip_cyl.apply_translation([0.0, 0.0, (z_top_max + z_bot_min) / 2.0])
    return trimesh.boolean.intersection([raw, clip_cyl], engine="manifold")


def _make_stamp_mesh(
    hmap: np.ndarray,
    diameter_mm: float,
    base_thickness_mm: float,
    relief_depth_mm: float,
    mode: str,
    handle_diameter_mm: float,
    handle_height_mm: float,
    dome_mm: float = 0.0,
    dome_radius_mm: float = 0.0,
) -> trimesh.Trimesh:
    # Sigillum rotundum: superficies premens cum manubrio cylindrico in dorso.
    if handle_diameter_mm >= diameter_mm:
        raise ValueError(
            f"handle_diameter_mm ({handle_diameter_mm}) must be smaller than "
            f"diameter_mm ({diameter_mm})."
        )

    pressing_face = _make_round_mesh(
        hmap, diameter_mm, base_thickness_mm, relief_depth_mm, mode, dome_mm, dome_radius_mm
    )

    # Bottom is flat at z=0, so handle always starts there.
    back_z_center = 0.0
    handle_total_h = handle_height_mm + back_z_center
    handle = trimesh.creation.cylinder(
        radius=handle_diameter_mm / 2.0,
        height=handle_total_h,
        sections=64,
    )
    handle.apply_translation([0.0, 0.0, back_z_center - handle_total_h / 2.0])

    return trimesh.boolean.union([pressing_face, handle], engine="manifold")


def build_mesh(
    hmap: np.ndarray,
    shape: str,
    width_mm: float = None,
    height_mm: float = None,
    diameter_mm: float = None,
    base_thickness_mm: float = 2.0,
    relief_depth_mm: float = 0.8,
    mode: str = "positive",
    handle_diameter_mm: float = 18.0,
    handle_height_mm: float = 14.0,
    dome_mm: float = 0.0,
    dome_radius_mm: float = 0.0,
) -> trimesh.Trimesh:
    if shape == "square":
        return _make_square_mesh(
            hmap, width_mm, height_mm, base_thickness_mm, relief_depth_mm, mode, dome_mm, dome_radius_mm
        )
    elif shape == "round":
        return _make_round_mesh(
            hmap, diameter_mm, base_thickness_mm, relief_depth_mm, mode, dome_mm, dome_radius_mm
        )
    elif shape == "stamp":
        return _make_stamp_mesh(
            hmap, diameter_mm, base_thickness_mm, relief_depth_mm, mode,
            handle_diameter_mm, handle_height_mm, dome_mm, dome_radius_mm,
        )
    else:
        raise ValueError(f"Unknown shape '{shape}'. Choose: square, round, stamp.")
