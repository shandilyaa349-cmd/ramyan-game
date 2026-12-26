"""
Prop generators for Ramayana — The Divine Journey (Panchavati Vertical Slice).

Generates:
- SM_Prop_KodandaBow (recurve traditional bow with leather grip, bronze tips, bowstring)
- SM_Prop_Arrow (tapered wooden shaft, leaf-shaped bronze head, feather fletching)
- SM_Prop_Quiver (leather/bronze quiver with shoulder rings and 5 nested arrows)
- SM_Prop_Diya (traditional terracotta pinched oil lamp with wick & glowing flame)
- SM_Prop_ClayPot (ancient Indian matka water pot with rolled rim & neck collar)

All props stay within 150-1,500 tris LOD0 with LOD1/LOD2 and UCX collision meshes.
"""

import math
from typing import Dict, List, Tuple

import bmesh
import bpy
from mathutils import Matrix, Vector

from common_utils import (
    assign_material,
    create_lod_copy,
    create_ucx_box,
    create_ucx_cylinder,
    ensure_box_uv,
    get_or_create_collection,
    ground_objects_to_z,
    join_meshes,
    link_exclusively,
    set_smooth_shading,
)


def _mesh_from_bmesh(name: str, bm: bmesh.types.BMesh, col: bpy.types.Collection, mat: bpy.types.Material, smooth: bool = True, auto_smooth: bool = True) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    assign_material(obj, mat)
    ensure_box_uv(obj, scale=2.0)
    set_smooth_shading(obj, smooth, auto_smooth=auto_smooth)
    return obj


def _sweep_tube(
    bm: bmesh.types.BMesh,
    points: List[Vector],
    radii: List[float],
    segments: int = 10,
    cap_start: bool = True,
    cap_end: bool = True,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
) -> None:
    """Sweep a circular/elliptical tube along a 3D polyline."""
    rings = []
    n = len(points)
    for i, p in enumerate(points):
        if i == 0:
            tangent = (points[1] - points[0]).normalized()
        elif i == n - 1:
            tangent = (points[-1] - points[-2]).normalized()
        else:
            tangent = (points[i + 1] - points[i - 1]).normalized()
        if tangent.length < 1e-6:
            tangent = Vector((0, 0, 1))
        up = Vector((1, 0, 0)) if abs(tangent.dot(Vector((1, 0, 0)))) < 0.9 else Vector((0, 1, 0))
        side_a = tangent.cross(up).normalized()
        side_b = tangent.cross(side_a).normalized()
        r = radii[i]
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            offset = side_a * (math.cos(ang) * r * scale_x) + side_b * (math.sin(ang) * r * scale_y)
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    if cap_start and len(rings[0]) >= 3:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end and len(rings[-1]) >= 3:
        bm.faces.new(rings[-1])


def _lathe_profile(
    bm: bmesh.types.BMesh,
    profile_rz: List[Tuple[float, float]],
    segments: int = 16,
    cap_bottom: bool = False,
    cap_top: bool = False,
) -> None:
    """Revolve a list of (radius, z) points around the Z axis."""
    rings = []
    for r, z in profile_rz:
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            ring.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    if cap_bottom and len(rings[0]) >= 3:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top and len(rings[-1]) >= 3:
        bm.faces.new(rings[-1])


def build_kodanda_bow(
    mats: Dict[str, bpy.types.Material],
    name: str = "SM_Prop_KodandaBow",
    col: bpy.types.Collection = None,
    compact: bool = False,
    wood_mat_key: str = "wood",
    trim_mat_key: str = "bronze",
) -> Tuple[bpy.types.Object, List[bpy.types.Object], List[bpy.types.Object]]:
    """Build traditional recurved Kodanda bow oriented upright along Z, curved toward -Y."""
    if col is None:
        col = get_or_create_collection(name)
    scale = 0.86 if compact else 1.0
    half_h = 0.78 * scale
    parts = []

    # Graceful double-recurve arc in YZ plane
    limb_pts = []
    limb_rad = []
    steps = 18
    for i in range(steps + 1):
        t = (i / steps) * 2.0 - 1.0  # -1 to +1
        at = abs(t)
        z = t * half_h
        # Belly bulges forward (+Y), mid-limbs sweep back (-Y), tips recurve slightly forward (+Y)
        y = (0.04 * math.cos(t * math.pi * 0.5) - 0.14 * (at ** 1.7) + 0.10 * (max(0.0, at - 0.65) / 0.35) ** 1.8) * scale
        limb_pts.append(Vector((0.0, y, z)))
        rad = (0.022 - 0.011 * (at ** 1.15) + 0.004 * (max(0.0, at - 0.82) / 0.18)) * scale
        limb_rad.append(rad)

    bm_wood = bmesh.new()
    _sweep_tube(bm_wood, limb_pts, limb_rad, segments=10, scale_x=0.85, scale_y=1.18)
    parts.append(_mesh_from_bmesh(name + "_Limbs", bm_wood, col, mats[wood_mat_key]))

    # Wrapped central leather grip
    grip_pts = [Vector((0.0, 0.04 * scale, z * scale)) for z in (-0.11, -0.05, 0.0, 0.05, 0.11)]
    grip_rad = [0.026 * scale, 0.029 * scale, 0.030 * scale, 0.029 * scale, 0.026 * scale]
    bm_grip = bmesh.new()
    _sweep_tube(bm_grip, grip_pts, grip_rad, segments=10)
    parts.append(_mesh_from_bmesh(name + "_Grip", bm_grip, col, mats["leather"]))

    # Decorative bronze collars at grip ends and recurve tips (siyahs)
    bm_bronze = bmesh.new()
    for z_c in (-0.12 * scale, 0.12 * scale):
        c_pts = [Vector((0.0, 0.04 * scale, z_c - 0.016)), Vector((0.0, 0.04 * scale, z_c + 0.016))]
        _sweep_tube(bm_bronze, c_pts, [0.030 * scale, 0.030 * scale], segments=10)
    for tip_idx_slice in (slice(0, 3), slice(-3, None)):
        pts_s = limb_pts[tip_idx_slice]
        rads_s = [r * 1.18 for r in limb_rad[tip_idx_slice]]
        _sweep_tube(bm_bronze, pts_s, rads_s, segments=10)
    parts.append(_mesh_from_bmesh(name + "_Bronze", bm_bronze, col, mats[trim_mat_key]))

    # Bowstring linking top and bottom nocks
    p_bot = limb_pts[0] + Vector((0.0, 0.01 * scale, 0.02 * scale))
    p_top = limb_pts[-1] + Vector((0.0, 0.01 * scale, -0.02 * scale))
    bm_str = bmesh.new()
    _sweep_tube(bm_str, [p_bot, p_top], [0.0028, 0.0028], segments=6)
    parts.append(_mesh_from_bmesh(name + "_String", bm_str, col, mats["bowstring"], smooth=False))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.55, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [create_ucx_box("UCX_" + name.replace("SM_Prop_", ""), Vector((0, -0.03 * scale, half_h)), Vector((0.08, 0.24 * scale, 2.0 * half_h)), col)]
    return lod0, [lod0, lod1, lod2], ucx


def build_arrow(
    mats: Dict[str, bpy.types.Material],
    name: str = "SM_Prop_Arrow",
    col: bpy.types.Collection = None,
) -> Tuple[bpy.types.Object, List[bpy.types.Object], List[bpy.types.Object]]:
    """Build traditional wooden arrow with leaf-shaped bronze head and 3-vane fletching."""
    if col is None:
        col = get_or_create_collection(name)
    parts = []

    bm_shaft = bmesh.new()
    shaft_pts = [Vector((0, 0, z)) for z in (0.0, 0.04, 0.22, 0.45, 0.68, 0.72)]
    shaft_rads = [0.0036, 0.0044, 0.0045, 0.0046, 0.0049, 0.0056]
    _sweep_tube(bm_shaft, shaft_pts, shaft_rads, segments=12)
    parts.append(_mesh_from_bmesh(name + "_Shaft", bm_shaft, col, mats["wood"]))

    # Leaf-shaped bronze arrowhead with socket collar at +Z tip
    bm_head = bmesh.new()
    _sweep_tube(bm_head, [Vector((0, 0, 0.705)), Vector((0, 0, 0.728))], [0.0068, 0.0060], segments=10)
    v_tip = bm_head.verts.new((0, 0, 0.805))
    v_mid_l = bm_head.verts.new((-0.016, 0, 0.742))
    v_mid_r = bm_head.verts.new((0.016, 0, 0.742))
    v_mid_f = bm_head.verts.new((0, 0.0052, 0.742))
    v_mid_b = bm_head.verts.new((0, -0.0052, 0.742))
    v_sh_l = bm_head.verts.new((-0.012, 0, 0.768))
    v_sh_r = bm_head.verts.new((0.012, 0, 0.768))
    v_base = bm_head.verts.new((0, 0, 0.720))
    for tri in (
        (v_tip, v_mid_f, v_sh_r), (v_sh_r, v_mid_f, v_mid_r),
        (v_tip, v_sh_r, v_mid_b), (v_sh_r, v_mid_r, v_mid_b),
        (v_tip, v_mid_b, v_sh_l), (v_sh_l, v_mid_b, v_mid_l),
        (v_tip, v_sh_l, v_mid_f), (v_sh_l, v_mid_l, v_mid_f),
        (v_base, v_mid_r, v_mid_f), (v_base, v_mid_b, v_mid_r),
        (v_base, v_mid_l, v_mid_b), (v_base, v_mid_f, v_mid_l),
    ):
        bm_head.faces.new(tri)
    parts.append(_mesh_from_bmesh(name + "_Head", bm_head, col, mats["bronze"], smooth=False))

    # 3 feather fletching vanes with subtle curvature near Z=0.02..0.145
    bm_fletch = bmesh.new()
    for k in range(3):
        ang = k * 2.0 * math.pi / 3.0
        ca, sa = math.cos(ang), math.sin(ang)
        v_in = [bm_fletch.verts.new((ca * 0.0044, sa * 0.0044, z)) for z in (0.025, 0.055, 0.095, 0.130, 0.148)]
        v_out = [
            bm_fletch.verts.new((ca * 0.019, sa * 0.019, 0.038)),
            bm_fletch.verts.new((ca * 0.024, sa * 0.024, 0.062)),
            bm_fletch.verts.new((ca * 0.025, sa * 0.025, 0.098)),
            bm_fletch.verts.new((ca * 0.021, sa * 0.021, 0.128)),
            bm_fletch.verts.new((ca * 0.009, sa * 0.009, 0.144)),
        ]
        for idx in range(4):
            bm_fletch.faces.new((v_in[idx], v_out[idx], v_out[idx + 1], v_in[idx + 1]))
    parts.append(_mesh_from_bmesh(name + "_Fletch", bm_fletch, col, mats["fabric_saffron"], smooth=False))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.65, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.40, col)
    ucx = [create_ucx_box("UCX_" + name.replace("SM_Prop_", ""), Vector((0, 0, 0.40)), Vector((0.04, 0.04, 0.80)), col)]
    return lod0, [lod0, lod1, lod2], ucx


def build_quiver(
    mats: Dict[str, bpy.types.Material],
    name: str = "SM_Prop_Quiver",
    col: bpy.types.Collection = None,
    trim_mat_key: str = "bronze",
    fletch_mat_key: str = "fabric_saffron",
) -> Tuple[bpy.types.Object, List[bpy.types.Object], List[bpy.types.Object]]:
    """Build leather & bronze quiver holding 5 visible arrows."""
    if col is None:
        col = get_or_create_collection(name)
    parts = []

    bm_body = bmesh.new()
    profile = [
        (0.052, 0.0),
        (0.058, 0.04),
        (0.064, 0.24),
        (0.072, 0.44),
        (0.078, 0.50),
        (0.068, 0.50),
        (0.062, 0.42),
    ]
    _lathe_profile(bm_body, profile, segments=14, cap_bottom=True)
    parts.append(_mesh_from_bmesh(name + "_Body", bm_body, col, mats["leather"]))

    bm_bands = bmesh.new()
    for z_b, r_b in ((0.03, 0.060), (0.26, 0.068), (0.48, 0.081)):
        _lathe_profile(bm_bands, [(r_b, z_b - 0.014), (r_b + 0.004, z_b), (r_b, z_b + 0.014)], segments=14)
    parts.append(_mesh_from_bmesh(name + "_Bands", bm_bands, col, mats[trim_mat_key]))

    # 5 nested arrow shafts with fletching protruding out the top
    offsets = [(0.0, 0.0), (0.028, 0.018), (-0.028, 0.018), (0.020, -0.026), (-0.020, -0.026)]
    bm_shafts = bmesh.new()
    bm_fletch = bmesh.new()
    for idx, (ox, oy) in enumerate(offsets):
        h_top = 0.68 + (idx % 2) * 0.035
        _sweep_tube(bm_shafts, [Vector((ox * 0.6, oy * 0.6, 0.34)), Vector((ox, oy, h_top))], [0.0042, 0.0042], segments=6)
        for k in range(3):
            ang = k * 2.0 * math.pi / 3.0 + idx * 0.4
            ca, sa = math.cos(ang), math.sin(ang)
            v0 = bm_fletch.verts.new((ox + ca * 0.004, oy + sa * 0.004, h_top - 0.11))
            v1 = bm_fletch.verts.new((ox + ca * 0.019, oy + sa * 0.019, h_top - 0.09))
            v2 = bm_fletch.verts.new((ox + ca * 0.019, oy + sa * 0.019, h_top - 0.02))
            v3 = bm_fletch.verts.new((ox + ca * 0.004, oy + sa * 0.004, h_top - 0.005))
            bm_fletch.faces.new((v0, v1, v2, v3))
    parts.append(_mesh_from_bmesh(name + "_Arrows", bm_shafts, col, mats["wood"]))
    parts.append(_mesh_from_bmesh(name + "_Fletch", bm_fletch, col, mats[fletch_mat_key], smooth=False))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.55, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [create_ucx_cylinder("UCX_" + name.replace("SM_Prop_", ""), Vector((0, 0, 0.28)), 0.08, 0.56, 10, col)]
    return lod0, [lod0, lod1, lod2], ucx


def build_diya(
    mats: Dict[str, bpy.types.Material],
    name: str = "SM_Prop_Diya",
    col: bpy.types.Collection = None,
    scale: float = 1.0,
) -> Tuple[bpy.types.Object, List[bpy.types.Object], List[bpy.types.Object]]:
    """Build traditional pinched terracotta diya oil lamp with glowing flame."""
    if col is None:
        col = get_or_create_collection(name)
    parts = []

    bm_dish = bmesh.new()
    segs = 20
    # Outer/inner bowl rings with pinched spout at +Y
    layers = [
        (0.055 * scale, 0.0, False),
        (0.072 * scale, 0.018 * scale, True),
        (0.095 * scale, 0.048 * scale, True),
        (0.088 * scale, 0.052 * scale, True),
        (0.068 * scale, 0.025 * scale, True),
        (0.032 * scale, 0.014 * scale, False),
    ]
    rings = []
    for r, z, pinch in layers:
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            x = math.cos(ang) * r
            y = math.sin(ang) * r
            zp = z
            if pinch:
                spout = max(0.0, math.sin(ang)) ** 6
                y += spout * 0.048 * scale
                x *= 1.0 - spout * 0.35
                zp += spout * 0.010 * scale
            ring.append(bm_dish.verts.new((x, y, zp)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm_dish.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bm_dish.faces.new(list(reversed(rings[0])))
    bm_dish.faces.new(rings[-1])
    parts.append(_mesh_from_bmesh(name + "_Dish", bm_dish, col, mats["terracotta"]))

    # Flame teardrop near spout tip
    bm_flame = bmesh.new()
    f_prof = [
        (0.002 * scale, 0.046 * scale),
        (0.014 * scale, 0.064 * scale),
        (0.013 * scale, 0.084 * scale),
        (0.006 * scale, 0.106 * scale),
        (0.001 * scale, 0.124 * scale),
    ]
    _lathe_profile(bm_flame, f_prof, segments=10, cap_bottom=True, cap_top=True)
    bmesh.ops.translate(bm_flame, verts=bm_flame.verts, vec=Vector((0.0, 0.118 * scale, 0.0)))
    parts.append(_mesh_from_bmesh(name + "_Flame", bm_flame, col, mats["flame"]))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.55, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.32, col)
    ucx = [create_ucx_cylinder("UCX_" + name.replace("SM_Prop_", ""), Vector((0, 0.02 * scale, 0.04 * scale)), 0.11 * scale, 0.08 * scale, 10, col)]
    return lod0, [lod0, lod1, lod2], ucx


def build_clay_pot(
    mats: Dict[str, bpy.types.Material],
    name: str = "SM_Prop_ClayPot",
    col: bpy.types.Collection = None,
    scale: float = 1.0,
) -> Tuple[bpy.types.Object, List[bpy.types.Object], List[bpy.types.Object]]:
    """Build traditional ancient Indian terracotta matka water pot."""
    if col is None:
        col = get_or_create_collection(name)
    bm = bmesh.new()
    profile = [
        (0.11 * scale, 0.00 * scale),
        (0.16 * scale, 0.05 * scale),
        (0.22 * scale, 0.15 * scale),
        (0.24 * scale, 0.25 * scale),
        (0.21 * scale, 0.36 * scale),
        (0.14 * scale, 0.44 * scale),
        (0.105 * scale, 0.49 * scale),
        (0.135 * scale, 0.53 * scale),
        (0.142 * scale, 0.555 * scale),
        (0.125 * scale, 0.568 * scale),
        (0.100 * scale, 0.545 * scale),
        (0.095 * scale, 0.48 * scale),
    ]
    _lathe_profile(bm, profile, segments=26, cap_bottom=True)
    pot = _mesh_from_bmesh(name + "_Body", bm, col, mats["terracotta"], smooth=True, auto_smooth=False)

    # Carved decorative bronze/ochre neck band
    bm_band = bmesh.new()
    _lathe_profile(
        bm_band,
        [
            (0.175 * scale, 0.405 * scale),
            (0.184 * scale, 0.420 * scale),
            (0.158 * scale, 0.435 * scale),
        ],
        segments=26,
    )
    band = _mesh_from_bmesh(name + "_Band", bm_band, col, mats["mud_plaster"], smooth=True, auto_smooth=False)

    lod0 = join_meshes([pot, band], name, col)
    ground_objects_to_z([lod0], 0.0)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.55, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [create_ucx_cylinder("UCX_" + name.replace("SM_Prop_", ""), Vector((0, 0, 0.28 * scale)), 0.24 * scale, 0.56 * scale, 10, col)]
    return lod0, [lod0, lod1, lod2], ucx
