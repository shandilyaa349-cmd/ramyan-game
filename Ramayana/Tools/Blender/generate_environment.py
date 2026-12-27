"""
Environment and architecture generators (v2 — Round 5 realism upgrade) for Ramayana — The Divine Journey.

Builds:
- SM_Arch_HermitageHut (raised stone plinth, veranda steps, carved teak posts, woven mud-plaster
  walls with waist timber dado rail, arched doorway, shuttered windows, multi-tiered palm-thatch
  hip roof, festive marigold garland toran across front veranda, porch diyas, clay water pot, UCX)
- SM_Arch_StoneGate (ancient Indian temple-style pathway archway: widened stepped plinths,
  carved vertical pillar flutes, lotus capitals, corbel brackets, ornate lintel & lotus arch crest,
  kalasha finial, seated guardian diyas, walk-through UCX left/right/lintel collision)
- SM_Env_BanyanTree (buttress roots, gnarled trunk, multi-tiered curved boughs, hanging aerial
  prop roots, dense angled RGBA foliage leaf-cluster frond cards — zero solid icosphere blobs!)
- SM_Env_SalTree (flared trunk, ascending multi-bough limbs, layered RGBA leaf-cluster frond cards)
- SM_Env_RiverRock (smooth organic layered mossy river boulder cluster, UCX)
- SM_Env_WaterfallCliff (terraced granite boulder cliff with mossy fern-topped ledges & jade-streaked
  cascade sheet, UCX)
"""

import math
import random
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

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
from generate_props import _mesh_from_bmesh, _sweep_tube, build_clay_pot, build_diya


def _box(bm: bmesh.types.BMesh, center: Tuple[float, float, float], size: Tuple[float, float, float], rot_euler=(0, 0, 0)) -> None:
    mat = (
        Matrix.Translation(center)
        @ Euler(rot_euler).to_matrix().to_4x4()
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def _cylinder(
    bm: bmesh.types.BMesh,
    center: Tuple[float, float, float],
    r1: float,
    r2: float,
    depth: float,
    segments: int = 12,
    rot_euler=(0, 0, 0),
) -> None:
    mat = Matrix.Translation(center) @ Euler(rot_euler).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=r1, radius2=r2, depth=depth, matrix=mat)


def _add_curved_leaf_card(
    bm: bmesh.types.BMesh,
    uv_layer,
    center: Vector,
    size: float,
    rot_euler: Euler,
    arch: float = 0.14,
) -> None:
    """Add a gently arched 2x2 subdivided RGBA foliage frond card with exact [0..1]x[0..1] UVs."""
    rot_m = rot_euler.to_matrix().to_4x4()
    half = size * 0.5
    grid_v = []
    for r in range(3):
        v_uv = r / 2.0
        y_l = (v_uv - 0.5) * size
        # Gentle natural leaf-spray arch drooping slightly at outer tips
        z_arch = arch * size * (1.0 - (2.0 * v_uv - 1.0) ** 2)
        row = []
        for c in range(3):
            u_uv = c / 2.0
            x_l = (u_uv - 0.5) * size
            z_cup = -0.06 * size * ((2.0 * u_uv - 1.0) ** 2)
            wp = center + (rot_m @ Vector((x_l, y_l, z_arch + z_cup)))
            row.append((bm.verts.new(wp), u_uv, v_uv))
        grid_v.append(row)

    for r in range(2):
        for c in range(2):
            v00, u00, t00 = grid_v[r][c]
            v10, u10, t10 = grid_v[r][c + 1]
            v11, u11, t11 = grid_v[r + 1][c + 1]
            v01, u01, t01 = grid_v[r + 1][c]
            f = bm.faces.new((v00, v10, v11, v01))
            for lp, (uu, vv) in zip(f.loops, ((u00, t00), (u10, t10), (u11, t11), (u01, t01))):
                lp[uv_layer].uv = (uu, vv)


def _build_leaf_card_canopy(
    name: str,
    clusters: List[Tuple[Vector, float, int]],
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    seed: int = 1,
) -> bpy.types.Object:
    """Build lush organic foliage canopy out of crossed/layered RGBA leaf-cluster frond cards."""
    rng = random.Random(seed)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    for idx, (ctr, radius, card_count) in enumerate(clusters):
        for c_i in range(card_count):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            dist = rng.uniform(0.0, radius * 0.62)
            z_off = rng.uniform(-radius * 0.28, radius * 0.42)
            pos = ctr + Vector((math.cos(ang) * dist, math.sin(ang) * dist, z_off))
            size = radius * rng.uniform(0.88, 1.32)
            # Mix broad horizontal sunlit umbrella cards with pitched crossed volume cards
            pitch = rng.uniform(math.radians(24), math.radians(78)) if (c_i % 3 != 0) else rng.uniform(math.radians(-18), math.radians(22))
            roll = rng.uniform(math.radians(-26), math.radians(26))
            yaw = ang + rng.uniform(-0.8, 0.8)
            _add_curved_leaf_card(bm, uv_layer, pos, size, Euler((pitch, roll, yaw)), arch=0.18)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    assign_material(obj, mat)
    set_smooth_shading(obj, True, auto_smooth=False)
    return obj


# ---------------------------------------------------------------------------
# Architecture: Panchavati Hermitage Hut (Parnakuti)
# ---------------------------------------------------------------------------

def build_hermitage_hut(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None):
    """Build traditional Panchavati hermitage facing -Y with festive marigold toran & veranda props."""
    name = "SM_Arch_HermitageHut"
    col = col or get_or_create_collection(name)
    parts: List[bpy.types.Object] = []

    # 1. Raised carved stone plinth + 3 wide front steps
    bm_stone = bmesh.new()
    _box(bm_stone, (0.0, 0.0, 0.19), (6.4, 5.6, 0.38))
    _box(bm_stone, (0.0, 0.0, 0.365), (6.56, 5.76, 0.07))
    _box(bm_stone, (0.0, -3.12, 0.08), (2.4, 0.65, 0.16))
    _box(bm_stone, (0.0, -2.96, 0.21), (2.2, 0.44, 0.14))
    _box(bm_stone, (0.0, -2.84, 0.32), (2.0, 0.28, 0.10))
    for sgn in (-1.0, 1.0):
        _box(bm_stone, (1.28 * sgn, -2.85, 0.34), (0.34, 0.34, 0.68))
        _box(bm_stone, (1.28 * sgn, -2.85, 0.70), (0.40, 0.40, 0.08))
    parts.append(_mesh_from_bmesh(name + "_Plinth", bm_stone, col, mats["stone"], smooth=False))

    # 2. Mud-plaster enclosed cabin walls
    bm_wall = bmesh.new()
    cy = 0.55
    wt = 0.24
    wh = 2.45
    wz = 0.38 + wh * 0.5
    _box(bm_wall, (0.0, cy + 1.80, wz), (4.60, wt, wh))
    for sgn in (-1.0, 1.0):
        wx = 2.18 * sgn
        _box(bm_wall, (wx, cy, 0.38 + 0.52), (wt, 3.60, 1.04))
        _box(bm_wall, (wx, cy, 0.38 + 2.15), (wt, 3.60, 0.60))
        _box(bm_wall, (wx, cy - 1.18, 0.38 + 1.45), (wt, 1.24, 0.85))
        _box(bm_wall, (wx, cy + 1.18, 0.38 + 1.45), (wt, 1.24, 0.85))
    fy = cy - 1.80
    _box(bm_wall, (-1.46, fy, wz), (1.68, wt, wh))
    _box(bm_wall, (1.46, fy, wz), (1.68, wt, wh))
    _box(bm_wall, (0.0, fy, 0.38 + 2.24), (1.30, wt, 0.44))
    parts.append(_mesh_from_bmesh(name + "_Walls", bm_wall, col, mats["mud_plaster"], smooth=False))

    # 3. Structural carved teak timber posts, dado rail, eave brackets & rafters
    bm_wood = bmesh.new()
    for px in (-2.75, -1.25, 1.25, 2.75):
        _cylinder(bm_wood, (px, -2.42, 0.38 + 1.18), 0.11, 0.095, 2.36, segments=10)
        _box(bm_wood, (px, -2.42, 0.46), (0.28, 0.28, 0.16))
        _box(bm_wood, (px, -2.42, 2.66), (0.26, 0.48, 0.16))
        # Subtle carved diagonal porch knee brackets
        for side_b in (-1.0, 1.0):
            if (px == -2.75 and side_b < 0) or (px == 2.75 and side_b > 0):
                continue
            _box(bm_wood, (px + side_b * 0.24, -2.42, 2.40), (0.09, 0.10, 0.42), rot_euler=(0, side_b * math.radians(38), 0))
    for px in (-2.26, 2.26):
        for py in (cy - 1.80, cy + 1.80):
            _cylinder(bm_wood, (px, py, 0.38 + 1.26), 0.115, 0.105, 2.52, segments=10)
    _box(bm_wood, (0.0, -2.42, 2.72), (5.80, 0.18, 0.18))
    _box(bm_wood, (0.0, cy + 1.86, 2.84), (4.90, 0.18, 0.18))
    for sgn in (-1.0, 1.0):
        _box(bm_wood, (2.30 * sgn, 0.0, 2.80), (0.18, 5.20, 0.18))
    _box(bm_wood, (-0.68, fy, 0.38 + 1.02), (0.14, 0.34, 2.04))
    _box(bm_wood, (0.68, fy, 0.38 + 1.02), (0.14, 0.34, 2.04))
    _box(bm_wood, (0.0, fy, 0.38 + 2.06), (1.60, 0.38, 0.18))
    _box(bm_wood, (0.0, fy, 0.42), (1.42, 0.36, 0.10))
    _box(bm_wood, (0.0, fy + 0.55, 0.38 + 1.02), (1.80, 0.10, 2.15))
    for sgn in (-1.0, 1.0):
        wx = 2.18 * sgn
        _box(bm_wood, (wx, cy, 0.38 + 1.04), (0.30, 1.24, 0.08))
        _box(bm_wood, (wx, cy, 0.38 + 1.86), (0.30, 1.24, 0.08))
        for dy in (-0.34, 0.0, 0.34):
            _box(bm_wood, (wx, cy + dy, 0.38 + 1.45), (0.06, 0.06, 0.82))
    # Continuous dark-teak waist dado rail sealing mud wall seam cleanly
    for sgn in (-1.0, 1.0):
        _box(bm_wood, (2.18 * sgn, cy, 0.38 + 1.04), (0.31, 3.68, 0.09))
    _box(bm_wood, (0.0, cy + 1.80, 0.38 + 1.04), (4.68, 0.31, 0.09))
    _box(bm_wood, (0.0, 0.35, 4.86), (2.42, 0.16, 0.14))
    for rx in (-2.5, -1.8, -1.1, -0.4, 0.4, 1.1, 1.8, 2.5):
        _box(bm_wood, (rx, -2.55, 2.66), (0.08, 0.90, 0.08), rot_euler=(math.radians(24), 0, 0))
    parts.append(_mesh_from_bmesh(name + "_Timber", bm_wood, col, mats["wood"], smooth=False))

    # 4. Festive marigold garland toran draped visibly along front porch eave!
    bm_toran = bmesh.new()
    for span_x0, span_x1 in ((-3.30, -1.25), (-1.20, 1.20), (1.25, 3.30)):
        pts = []
        rads = []
        steps = 10
        for s in range(steps + 1):
            t = s / steps
            gx = span_x0 + (span_x1 - span_x0) * t
            sag = 0.22 * (1.0 - (2.0 * t - 1.0) ** 2)
            pts.append(Vector((gx, -3.40, 2.18 - sag)))
            rads.append(0.068 + 0.018 * math.sin(t * math.pi * 6.0))
        _sweep_tube(bm_toran, pts, rads, segments=8)
    parts.append(_mesh_from_bmesh(name + "_MarigoldToran", bm_toran, col, mats["marigold"], smooth=True, auto_smooth=False))

    # 5. Multi-tiered palm-thatch hip roof
    bm_roof = bmesh.new()

    def add_hip_tier(cx, cy_t, z_bot, z_top, bx, by, tx, ty):
        v0 = bm_roof.verts.new((cx - bx, cy_t - by, z_bot))
        v1 = bm_roof.verts.new((cx + bx, cy_t - by, z_bot))
        v2 = bm_roof.verts.new((cx + bx, cy_t + by, z_bot))
        v3 = bm_roof.verts.new((cx - bx, cy_t + by, z_bot))
        t0 = bm_roof.verts.new((cx - tx, cy_t - ty, z_top))
        t1 = bm_roof.verts.new((cx + tx, cy_t - ty, z_top))
        t2 = bm_roof.verts.new((cx + tx, cy_t + ty, z_top))
        t3 = bm_roof.verts.new((cx - tx, cy_t + ty, z_top))
        bm_roof.faces.new((v0, v1, t1, t0))
        bm_roof.faces.new((v1, v2, t2, t1))
        bm_roof.faces.new((v2, v3, t3, t2))
        bm_roof.faces.new((v3, v0, t0, t3))
        bm_roof.faces.new((v3, v2, v1, v0))
        bm_roof.faces.new((t0, t1, t2, t3))

    add_hip_tier(0.0, 0.08, 2.38, 3.62, 3.72, 3.40, 2.32, 1.92)
    add_hip_tier(0.0, 0.35, 3.48, 4.92, 2.72, 2.24, 1.32, 0.28)
    add_hip_tier(0.0, 0.35, 4.84, 5.14, 1.44, 0.34, 1.24, 0.12)
    add_hip_tier(0.0, -2.55, 2.18, 2.52, 3.55, 0.88, 3.30, 0.56)
    parts.append(_mesh_from_bmesh(name + "_ThatchRoof", bm_roof, col, mats["thatch"], smooth=False))

    # 6. Bronze kalasha finials & veranda props
    bm_finial = bmesh.new()
    for sx in (-1.12, 1.12):
        _cylinder(bm_finial, (sx, 0.35, 5.22), 0.11, 0.03, 0.26, segments=10)
        bmesh.ops.create_uvsphere(bm_finial, u_segments=10, v_segments=8, radius=0.09, matrix=Matrix.Translation((sx, 0.35, 5.16)))
    parts.append(_mesh_from_bmesh(name + "_Finials", bm_finial, col, mats["bronze"]))

    for sgn in (-1.0, 1.0):
        d_lod0, d_lods, d_ucx = build_diya(mats, name=f"{name}_Diya_{int(sgn)}", col=col, scale=1.35)
        for ex in d_lods[1:] + d_ucx:
            bpy.data.objects.remove(ex, do_unlink=True)
        d_lod0.location = Vector((1.28 * sgn, -2.85, 0.74))
        parts.append(d_lod0)

    pot_lod0, pot_lods, pot_ucx = build_clay_pot(mats, name=f"{name}_VerandaPot", col=col, scale=1.15)
    for ex in pot_lods[1:] + pot_ucx:
        bpy.data.objects.remove(ex, do_unlink=True)
    pot_lod0.location = Vector((-2.15, -1.78, 0.40))
    parts.append(pot_lod0)

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.55, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [
        create_ucx_box("UCX_HermitageHut_Base", Vector((0.0, 0.0, 0.20)), Vector((6.4, 5.6, 0.40)), col),
        create_ucx_box("UCX_HermitageHut_Cabin", Vector((0.0, 0.55, 1.65)), Vector((4.65, 3.65, 2.55)), col),
        create_ucx_box("UCX_HermitageHut_Roof", Vector((0.0, 0.15, 3.70)), Vector((7.2, 6.6, 2.60)), col),
    ]
    return lod0, [lod0, lod1, lod2], ucx


# ---------------------------------------------------------------------------
# Architecture: Carved Ancient Indian Temple Pathway Stone Gate
# ---------------------------------------------------------------------------

def build_stone_gate(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None):
    """Build traditional carved sandstone pathway torana/temple archway with carved flutes & lotus relief."""
    name = "SM_Arch_StoneGate"
    col = col or get_or_create_collection(name)
    parts: List[bpy.types.Object] = []

    bm_stone = bmesh.new()
    bm_trim = bmesh.new()

    pillar_x = 1.95
    for sgn in (-1.0, 1.0):
        px = pillar_x * sgn
        _box(bm_stone, (px, -0.05, 0.18), (1.50, 1.66, 0.36))
        _box(bm_stone, (px, 0.0, 0.46), (1.16, 1.12, 0.22))
        _box(bm_stone, (px, 0.0, 0.68), (0.94, 0.94, 0.22))
        _box(bm_stone, (px, 0.0, 1.38), (0.76, 0.76, 1.20))
        # Subtle carved vertical relief flutes on front & rear faces of lower pillar
        for fx in (-0.22, 0.0, 0.22):
            _box(bm_trim, (px + fx, -0.39, 1.38), (0.07, 0.06, 0.96))
            _box(bm_trim, (px + fx, 0.39, 1.38), (0.07, 0.06, 0.96))
        _cylinder(bm_stone, (px, 0.0, 2.38), 0.37, 0.35, 0.86, segments=8)
        _box(bm_trim, (px, 0.0, 1.98), (0.86, 0.86, 0.14))
        _box(bm_trim, (px, 0.0, 2.86), (0.84, 0.84, 0.16))
        _box(bm_stone, (px, 0.0, 3.30), (0.78, 0.78, 0.72))
        _cylinder(bm_trim, (px, 0.0, 3.74), 0.38, 0.56, 0.22, segments=12)
        _box(bm_stone, (px, 0.0, 3.96), (1.28, 0.98, 0.24))
        _box(bm_stone, (px, 0.0, 4.16), (1.56, 1.06, 0.18))
        _box(bm_stone, (px + 0.44 * sgn, 0.0, 1.30), (0.16, 0.48, 1.18))

    _box(bm_stone, (0.0, 0.0, 4.44), (5.88, 1.18, 0.42))
    _box(bm_trim, (0.0, 0.0, 4.76), (6.16, 1.32, 0.22))
    _box(bm_stone, (0.0, 0.0, 5.04), (5.20, 1.06, 0.34))
    _box(bm_stone, (0.0, 0.0, 5.34), (3.85, 0.88, 0.28))
    _box(bm_trim, (0.0, 0.0, 5.62), (2.40, 0.70, 0.28))
    # Carved lotus medallion keystone + radial petals relief on both sides!
    for y_side in (-0.60, 0.60):
        _cylinder(bm_trim, (0.0, y_side, 4.44), 0.36, 0.32, 0.14, segments=14, rot_euler=(math.radians(90), 0, 0))
    parts.append(_mesh_from_bmesh(name + "_Stone", bm_stone, col, mats["stone"], smooth=False))
    parts.append(_mesh_from_bmesh(name + "_Carving", bm_trim, col, mats["stone_dark"], smooth=False))

    bm_finial = bmesh.new()
    bmesh.ops.create_uvsphere(bm_finial, u_segments=12, v_segments=10, radius=0.22, matrix=Matrix.Translation((0, 0, 5.92)))
    _cylinder(bm_finial, (0.0, 0.0, 6.24), 0.14, 0.025, 0.36, segments=12)
    # Bronze lotus accent ring on medallion keystones
    for y_side in (-0.68, 0.68):
        _cylinder(bm_finial, (0.0, y_side, 4.44), 0.18, 0.16, 0.05, segments=12, rot_euler=(math.radians(90), 0, 0))
    parts.append(_mesh_from_bmesh(name + "_Kalasha", bm_finial, col, mats["bronze"]))

    for sgn in (-1.0, 1.0):
        d_lod0, d_lods, d_ucx = build_diya(mats, name=f"{name}_Diya_{int(sgn)}", col=col, scale=1.15)
        for ex in d_lods[1:] + d_ucx:
            bpy.data.objects.remove(ex, do_unlink=True)
        bpy.ops.object.select_all(action="DESELECT")
        d_lod0.select_set(True)
        bpy.context.view_layer.objects.active = d_lod0
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        d_lod0.location = Vector((pillar_x * sgn, -0.72, 0.362))
        parts.append(d_lod0)

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.55, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [
        create_ucx_box("UCX_StoneGate_Left", Vector((-pillar_x, 0.0, 2.1)), Vector((1.25, 1.25, 4.2)), col),
        create_ucx_box("UCX_StoneGate_Right", Vector((pillar_x, 0.0, 2.1)), Vector((1.25, 1.25, 4.2)), col),
        create_ucx_box("UCX_StoneGate_Lintel", Vector((0.0, 0.0, 4.95)), Vector((6.0, 1.25, 1.5)), col),
    ]
    return lod0, [lod0, lod1, lod2], ucx


# ---------------------------------------------------------------------------
# Environment: Ancient Banyan Tree (RGBA Leaf-Cluster Frond Cards!)
# ---------------------------------------------------------------------------

def build_banyan_tree(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None, seed: int = 101):
    """Build spreading ancient banyan with buttress roots, aerial prop roots, multi-boughs & RGBA leaf cards."""
    name = "SM_Env_BanyanTree"
    col = col or get_or_create_collection(name)
    rng = random.Random(seed)
    parts: List[bpy.types.Object] = []

    bm_bark = bmesh.new()
    trunk_pts = [
        Vector((0.0, 0.0, -0.15)),
        Vector((0.10, -0.06, 1.15)),
        Vector((-0.08, 0.09, 2.45)),
        Vector((0.06, -0.04, 3.85)),
        Vector((0.0, 0.0, 5.45)),
    ]
    _sweep_tube(bm_bark, trunk_pts, [1.30, 0.94, 0.80, 0.72, 0.54], segments=12)

    for k in range(6):
        ang = k * 2.0 * math.pi / 6.0 + rng.uniform(-0.2, 0.2)
        ca, sa = math.cos(ang), math.sin(ang)
        r_pts = [
            Vector((ca * 0.55, sa * 0.55, 1.85)),
            Vector((ca * 1.20, sa * 1.20, 0.78)),
            Vector((ca * 2.05, sa * 2.05, -0.15)),
        ]
        _sweep_tube(bm_bark, r_pts, [0.34, 0.24, 0.14], segments=8)

    clusters: List[Tuple[Vector, float, int]] = [(Vector((0.0, 0.0, 7.6)), 3.9, 14)]
    for k in range(6):
        ang = k * 2.0 * math.pi / 6.0 + 0.30 + rng.uniform(-0.18, 0.18)
        ca, sa = math.cos(ang), math.sin(ang)
        reach = rng.uniform(3.6, 4.9)
        height = rng.uniform(5.2, 6.7)
        l_pts = [
            Vector((ca * 0.35, sa * 0.35, 3.6 + rng.uniform(-0.2, 0.4))),
            Vector((ca * reach * 0.50, sa * reach * 0.50, height - 0.6)),
            Vector((ca * reach, sa * reach, height)),
        ]
        _sweep_tube(bm_bark, l_pts, [0.40, 0.26, 0.14], segments=8)
        # Secondary fork twig
        f_ang = ang + rng.choice([-0.55, 0.55])
        f_tip = l_pts[1] + Vector((math.cos(f_ang) * 1.85, math.sin(f_ang) * 1.85, 1.35))
        _sweep_tube(bm_bark, [l_pts[1], f_tip], [0.16, 0.08], segments=6)

        clusters.append((l_pts[-1] + Vector((0, 0, 0.9)), rng.uniform(2.9, 3.6), 10))
        clusters.append((f_tip + Vector((0, 0, 0.7)), rng.uniform(2.2, 2.8), 7))

        # Grounded hanging aerial prop roots
        root_top = l_pts[1]
        rx, ry = root_top.x + rng.uniform(-0.25, 0.25), root_top.y + rng.uniform(-0.25, 0.25)
        _sweep_tube(
            bm_bark,
            [root_top, Vector((rx, ry, root_top.z * 0.48)), Vector((rx * 1.04, ry * 1.04, -0.05))],
            [0.09, 0.065, 0.085], segments=6,
        )
    parts.append(_mesh_from_bmesh(name + "_Bark", bm_bark, col, mats["bark"], smooth=True, auto_smooth=False))
    parts.append(_build_leaf_card_canopy(name + "_FoliageCards", clusters, col, mats["foliage_card"], seed=seed))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], -0.08)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.56, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [create_ucx_cylinder("UCX_BanyanTree", Vector((0, 0, 2.4)), 1.05, 4.8, 10, col)]
    return lod0, [lod0, lod1, lod2], ucx


# ---------------------------------------------------------------------------
# Environment: Tall Panchavati Sal Tree (RGBA Leaf-Cluster Frond Cards!)
# ---------------------------------------------------------------------------

def build_sal_tree(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None, seed: int = 202):
    """Build tall straight Panchavati sal forest tree (~13m tall) with RGBA leaf-cluster frond cards."""
    name = "SM_Env_SalTree"
    col = col or get_or_create_collection(name)
    rng = random.Random(seed)
    parts: List[bpy.types.Object] = []

    bm_bark = bmesh.new()
    trunk_pts = [
        Vector((0, 0, -0.15)),
        Vector((0.06, 0.04, 1.6)),
        Vector((-0.07, 0.08, 4.4)),
        Vector((0.04, -0.05, 7.4)),
        Vector((0.0, 0.0, 10.6)),
    ]
    _sweep_tube(bm_bark, trunk_pts, [0.58, 0.42, 0.34, 0.26, 0.14], segments=10)

    clusters: List[Tuple[Vector, float, int]] = [
        (Vector((0.0, 0.0, 11.4)), 2.8, 10),
        (Vector((0.0, 0.0, 9.6)), 3.2, 10),
    ]
    for k in range(5):
        ang = k * 2.0 * math.pi / 5.0 + rng.uniform(-0.28, 0.28)
        ca, sa = math.cos(ang), math.sin(ang)
        z0 = 6.6 + k * 0.62
        tip = Vector((ca * rng.uniform(2.0, 2.9), sa * rng.uniform(2.0, 2.9), z0 + 1.5))
        _sweep_tube(bm_bark, [Vector((0, 0, z0)), tip], [0.18, 0.07], segments=6)
        clusters.append((tip + Vector((0, 0, 0.45)), rng.uniform(2.2, 2.9), 7))
    parts.append(_mesh_from_bmesh(name + "_Bark", bm_bark, col, mats["bark"], smooth=True, auto_smooth=False))
    parts.append(_build_leaf_card_canopy(name + "_FoliageCards", clusters, col, mats["foliage_card"], seed=seed))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], -0.08)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.56, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [create_ucx_cylinder("UCX_SalTree", Vector((0, 0, 3.0)), 0.46, 6.0, 8, col)]
    return lod0, [lod0, lod1, lod2], ucx


# ---------------------------------------------------------------------------
# Environment: River Rock Boulder Cluster
# ---------------------------------------------------------------------------

def build_river_rock(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None, seed: int = 303):
    name = "SM_Env_RiverRock"
    col = col or get_or_create_collection(name)
    rng = random.Random(seed)
    bm = bmesh.new()

    specs = [
        (Vector((0.0, 0.0, 0.42)), Vector((1.45, 1.05, 0.68))),
        (Vector((0.92, 0.42, 0.26)), Vector((0.78, 0.68, 0.48))),
        (Vector((-0.85, -0.35, 0.22)), Vector((0.72, 0.58, 0.40))),
    ]
    for idx, (ctr, scl) in enumerate(specs):
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in res["verts"]:
            n = v.co.normalized()
            facet = 0.84 + 0.22 * math.sin(n.x * 4.1 + idx) * math.cos(n.y * 3.7) + rng.uniform(-0.08, 0.08)
            z = n.z * scl.z * facet
            if z < -0.25 * scl.z:
                z = -0.25 * scl.z
            v.co = Vector((ctr.x + n.x * scl.x * facet, ctr.y + n.y * scl.y * facet, ctr.z + z))

    lod0 = _mesh_from_bmesh(name, bm, col, mats["stone_dark"], smooth=True, auto_smooth=False)
    ground_objects_to_z([lod0], -0.05)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.55, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [create_ucx_box("UCX_RiverRock", Vector((0.05, 0.05, 0.5)), Vector((2.9, 2.0, 1.05)), col)]
    return lod0, [lod0, lod1, lod2], ucx


# ---------------------------------------------------------------------------
# Environment: Waterfall Cliff Face (RGBA Fern-Crowned Ledges!)
# ---------------------------------------------------------------------------

def build_waterfall_cliff(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None, seed: int = 404):
    name = "SM_Env_WaterfallCliff"
    col = col or get_or_create_collection(name)
    rng = random.Random(seed)
    parts: List[bpy.types.Object] = []

    bm_rock = bmesh.new()
    rock_specs = [
        (Vector((-6.6, 1.4, 5.2)), Vector((5.8, 5.4, 6.2))),
        (Vector((-10.2, 2.2, 2.8)), Vector((4.6, 4.8, 3.8))),
        (Vector((-4.6, -1.6, 2.6)), Vector((3.4, 3.2, 3.2))),
        (Vector((-6.2, 0.8, 9.6)), Vector((4.2, 4.2, 3.8))),
        (Vector((6.6, 1.4, 5.0)), Vector((6.0, 5.5, 6.0))),
        (Vector((10.4, 2.0, 2.6)), Vector((4.8, 4.6, 3.6))),
        (Vector((4.8, -1.6, 2.4)), Vector((3.6, 3.0, 3.0))),
        (Vector((6.4, 0.6, 9.2)), Vector((4.4, 4.2, 3.6))),
        (Vector((0.0, 3.0, 5.6)), Vector((5.8, 3.8, 6.8))),
        (Vector((0.0, 1.8, 10.6)), Vector((5.8, 3.6, 2.8))),
    ]
    for idx, (ctr, scl) in enumerate(rock_specs):
        res = bmesh.ops.create_icosphere(bm_rock, subdivisions=2, radius=1.0)
        for v in res["verts"]:
            n = v.co.normalized()
            crag = 0.82 + 0.24 * math.sin(n.z * 5.2 + idx * 1.3) * math.cos(n.x * 3.8 - n.y * 2.9) + rng.uniform(-0.07, 0.08)
            z = n.z * scl.z * crag
            if ctr.z + z < 0.0:
                z = -ctr.z
            v.co = Vector((ctr.x + n.x * scl.x * crag, ctr.y + n.y * scl.y * crag, ctr.z + z))
    parts.append(_mesh_from_bmesh(name + "_Rock", bm_rock, col, mats["stone_dark"], smooth=True, auto_smooth=False))

    # Hanging lush RGBA foliage/fern sprays draping naturally along cliff ledges!
    cliff_clusters = [
        (Vector((-6.2, 0.3, 12.6)), 3.2, 10),
        (Vector((6.4, 0.3, 12.2)), 3.4, 10),
        (Vector((-9.8, 1.4, 6.0)), 2.8, 7),
        (Vector((10.0, 1.2, 5.6)), 2.9, 7),
    ]
    parts.append(_build_leaf_card_canopy(name + "_CliffFerns", cliff_clusters, col, mats["foliage_card"], seed=seed + 5))

    bm_water = bmesh.new()
    rows = 12
    cols = 6
    grid = []
    for r in range(rows + 1):
        t = r / rows
        z = 10.6 * (1.0 - t)
        y = 1.45 - 3.65 * (t ** 0.72) + 0.14 * math.sin(t * 9.0)
        row_v = []
        for c in range(cols + 1):
            u = (c / cols) * 2.0 - 1.0
            x = u * (2.25 + 0.65 * t)
            y_off = -0.22 * math.cos(u * math.pi * 0.5)
            row_v.append(bm_water.verts.new((x, y + y_off, z)))
        grid.append(row_v)
    for r in range(rows):
        for c in range(cols):
            bm_water.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
    _cylinder(bm_water, (0.0, -2.15, 0.24), 3.3, 2.4, 0.44, segments=16)
    parts.append(_mesh_from_bmesh(name + "_Cascade", bm_water, col, mats["waterfall_foam"], smooth=True, auto_smooth=False))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], -0.15)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.55, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [
        create_ucx_box("UCX_WaterfallCliff_L", Vector((-6.2, 0.8, 6.0)), Vector((7.8, 8.6, 12.2)), col),
        create_ucx_box("UCX_WaterfallCliff_R", Vector((6.2, 0.8, 6.0)), Vector((7.8, 8.6, 12.2)), col),
        create_ucx_box("UCX_WaterfallCliff_Back", Vector((0.0, 3.2, 5.6)), Vector((6.4, 5.2, 11.4)), col),
    ]
    return lod0, [lod0, lod1, lod2], ucx
