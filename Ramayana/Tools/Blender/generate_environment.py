"""
Environment and architecture generators for Ramayana — The Divine Journey.

Builds:
- SM_Arch_HermitageHut (raised stone plinth, veranda steps, carved teak posts,
  woven mud-plaster walls, arched doorway, shuttered windows, multi-tiered palm-thatch
  hip roof with exposed rafters, porch diyas, veranda clay water pot, UCX collision)
- SM_Arch_StoneGate (ancient Indian temple-style pathway archway: stepped plinths,
  square-to-octagonal carved pillars, lotus capitals, corbel brackets, carved lintel
  with kalasha finial, UCX left/right/lintel walk-through collision)
- SM_Env_BanyanTree (buttress roots, gnarled trunk, wide limbs, grounded aerial roots,
  layered organic foliage canopy clusters, UCX trunk collision)
- SM_Env_SalTree (straight flared trunk, ascending limbs, layered irregular forest canopy,
  UCX trunk collision)
- SM_Env_RiverRock (faceted layered river boulder cluster with mossy flat planes, UCX)
- SM_Env_WaterfallCliff (stratified cliff face with central waterfall chute and translucent
  foaming cascade sheet, UCX)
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


def _add_foliage_cluster(
    bm: bmesh.types.BMesh,
    center: Vector,
    radius_xy: float,
    radius_z: float,
    seed: int = 1,
    subdivisions: int = 2,
) -> None:
    """Create a bumpy organic layered foliage canopy cluster (never a plain smooth sphere)."""
    rng = random.Random(seed)
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    verts = res["verts"]
    for v in verts:
        n = v.co.normalized()
        jitter = 0.80 + 0.36 * math.sin(n.x * 5.2 + seed) * math.cos(n.y * 4.7 - seed) + rng.uniform(-0.10, 0.12)
        v.co.x = center.x + n.x * radius_xy * jitter
        v.co.y = center.y + n.y * radius_xy * jitter
        # Flatten bottom slightly so clusters layer naturally like sunlit tree crowns
        z_scale = radius_z * (0.68 if n.z < 0 else 1.05)
        v.co.z = center.z + n.z * z_scale * jitter


# ---------------------------------------------------------------------------
# Architecture: Panchavati Hermitage Hut (Parnakuti)
# ---------------------------------------------------------------------------

def build_hermitage_hut(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None):
    """Build traditional Panchavati hermitage facing -Y (front veranda & steps on -Y)."""
    name = "SM_Arch_HermitageHut"
    col = col or get_or_create_collection(name)
    parts: List[bpy.types.Object] = []

    # 1. Raised carved stone & packed-earth plinth (6.4m x 5.6m x 0.38m) + 3 front steps
    bm_stone = bmesh.new()
    _box(bm_stone, (0.0, 0.0, 0.19), (6.4, 5.6, 0.38))
    # Subtle beveled plinth trim cap
    _box(bm_stone, (0.0, 0.0, 0.365), (6.56, 5.76, 0.07))
    # Front veranda steps (-Y side)
    _box(bm_stone, (0.0, -3.12, 0.08), (2.4, 0.65, 0.16))
    _box(bm_stone, (0.0, -2.96, 0.21), (2.2, 0.44, 0.14))
    _box(bm_stone, (0.0, -2.84, 0.32), (2.0, 0.28, 0.10))
    # Small low corner stone piers flanking stairs
    for sgn in (-1.0, 1.0):
        _box(bm_stone, (1.28 * sgn, -2.85, 0.34), (0.34, 0.34, 0.68))
        _box(bm_stone, (1.28 * sgn, -2.85, 0.70), (0.40, 0.40, 0.08))
    parts.append(_mesh_from_bmesh(name + "_Plinth", bm_stone, col, mats["stone"], smooth=False))

    # 2. Mud-plaster enclosed cabin walls (4.6m wide x 3.6m deep, shifted +Y=0.55 to leave front veranda!)
    bm_wall = bmesh.new()
    cy = 0.55
    wt = 0.24
    wh = 2.45
    wz = 0.38 + wh * 0.5
    # Back wall (+Y)
    _box(bm_wall, (0.0, cy + 1.80, wz), (4.60, wt, wh))
    # Side walls (-X, +X) with window openings framed cleanly
    for sgn in (-1.0, 1.0):
        wx = 2.18 * sgn
        # Lower apron, upper lintel, front & back piers
        _box(bm_wall, (wx, cy, 0.38 + 0.52), (wt, 3.60, 1.04))
        _box(bm_wall, (wx, cy, 0.38 + 2.15), (wt, 3.60, 0.60))
        _box(bm_wall, (wx, cy - 1.18, 0.38 + 1.45), (wt, 1.24, 0.85))
        _box(bm_wall, (wx, cy + 1.18, 0.38 + 1.45), (wt, 1.24, 0.85))
    # Front wall (-Y) with centered doorway opening (1.26m wide x 2.02m tall)
    fy = cy - 1.80
    _box(bm_wall, (-1.46, fy, wz), (1.68, wt, wh))
    _box(bm_wall, (1.46, fy, wz), (1.68, wt, wh))
    _box(bm_wall, (0.0, fy, 0.38 + 2.24), (1.30, wt, 0.44))
    parts.append(_mesh_from_bmesh(name + "_Walls", bm_wall, col, mats["mud_plaster"], smooth=False))

    # 3. Structural carved teak timber posts, veranda awning beams, doorframe, window shutters & rafters
    bm_wood = bmesh.new()
    # Veranda front support posts (4 posts spanning X=-2.75..+2.75 at Y=-2.42)
    for px in (-2.75, -1.25, 1.25, 2.75):
        _cylinder(bm_wood, (px, -2.42, 0.38 + 1.18), 0.11, 0.095, 2.36, segments=10)
        # Carved square base block & top capital bracket
        _box(bm_wood, (px, -2.42, 0.46), (0.28, 0.28, 0.16))
        _box(bm_wood, (px, -2.42, 2.66), (0.26, 0.48, 0.16))
    # Corner & side structural posts anchored into plinth
    for px in (-2.26, 2.26):
        for py in (cy - 1.80, cy + 1.80):
            _cylinder(bm_wood, (px, py, 0.38 + 1.26), 0.115, 0.105, 2.52, segments=10)
    # Tie beams along eaves perimeter
    _box(bm_wood, (0.0, -2.42, 2.72), (5.80, 0.18, 0.18))
    _box(bm_wood, (0.0, cy + 1.86, 2.84), (4.90, 0.18, 0.18))
    for sgn in (-1.0, 1.0):
        _box(bm_wood, (2.30 * sgn, 0.0, 2.80), (0.18, 5.20, 0.18))
    # Doorframe & threshold + recessed open double doors
    _box(bm_wood, (-0.68, fy, 0.38 + 1.02), (0.14, 0.34, 2.04))
    _box(bm_wood, (0.68, fy, 0.38 + 1.02), (0.14, 0.34, 2.04))
    _box(bm_wood, (0.0, fy, 0.38 + 2.06), (1.60, 0.38, 0.18))
    _box(bm_wood, (0.0, fy, 0.42), (1.42, 0.36, 0.10))
    # Warm recessed wooden back interior panel so doorway doesn't show empty void
    _box(bm_wood, (0.0, fy + 0.55, 0.38 + 1.02), (1.80, 0.10, 2.15))
    # Decorative bamboo/teak window lattice bars on both sides
    for sgn in (-1.0, 1.0):
        wx = 2.18 * sgn
        _box(bm_wood, (wx, cy, 0.38 + 1.04), (0.30, 1.24, 0.08))
        _box(bm_wood, (wx, cy, 0.38 + 1.86), (0.30, 1.24, 0.08))
        for dy in (-0.34, 0.0, 0.34):
            _box(bm_wood, (wx, cy + dy, 0.38 + 1.45), (0.06, 0.06, 0.82))
    # Continuous dark-teak waist dado rail wrapping side & back walls to seal plaster joint cleanly
    for sgn in (-1.0, 1.0):
        _box(bm_wood, (2.18 * sgn, cy, 0.38 + 1.04), (0.31, 3.68, 0.09))
    _box(bm_wood, (0.0, cy + 1.80, 0.38 + 1.04), (4.68, 0.31, 0.09))
    # Roof ridge beam tucked snugly inside thatch ridge cap
    _box(bm_wood, (0.0, 0.35, 4.86), (2.42, 0.16, 0.14))
    # Visible porch eave rafter tails
    for rx in (-2.5, -1.8, -1.1, -0.4, 0.4, 1.1, 1.8, 2.5):
        _box(bm_wood, (rx, -2.55, 2.66), (0.08, 0.90, 0.08), rot_euler=(math.radians(24), 0, 0))
    parts.append(_mesh_from_bmesh(name + "_Timber", bm_wood, col, mats["wood"], smooth=False))

    # 4. Multi-tiered traditional palm-thatch pitched hip roof (generous protective overhang!)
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

    # Main lower sweeping thatch tier
    add_hip_tier(0.0, 0.08, 2.38, 3.62, 3.72, 3.40, 2.32, 1.92)
    # Upper steeper thatch crown tier
    add_hip_tier(0.0, 0.35, 3.48, 4.92, 2.72, 2.24, 1.32, 0.28)
    # Decorative woven thatch ridge cap
    add_hip_tier(0.0, 0.35, 4.84, 5.14, 1.44, 0.34, 1.24, 0.12)
    # Low porch canopy overhang skirt tucked seamlessly under main tier
    add_hip_tier(0.0, -2.55, 2.18, 2.52, 3.55, 0.88, 3.30, 0.56)
    parts.append(_mesh_from_bmesh(name + "_ThatchRoof", bm_roof, col, mats["thatch"], smooth=False))

    # 5. Subtle bronze kalasha finials along roof ridge ends
    bm_finial = bmesh.new()
    for sx in (-1.12, 1.12):
        _cylinder(bm_finial, (sx, 0.35, 5.22), 0.11, 0.03, 0.26, segments=10)
        bmesh.ops.create_uvsphere(bm_finial, u_segments=10, v_segments=8, radius=0.09, matrix=Matrix.Translation((sx, 0.35, 5.16)))
    parts.append(_mesh_from_bmesh(name + "_Finials", bm_finial, col, mats["bronze"]))

    # 6. Warm diya lamps resting flush on front corner piers + clay water pot on veranda!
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
    """Build traditional carved sandstone pathway torana/temple archway (~5.8m wide, walk-through clear)."""
    name = "SM_Arch_StoneGate"
    col = col or get_or_create_collection(name)
    parts: List[bpy.types.Object] = []

    bm_stone = bmesh.new()
    bm_trim = bmesh.new()

    pillar_x = 1.95
    for sgn in (-1.0, 1.0):
        px = pillar_x * sgn
        # Stepped square plinth base widened slightly on -Y so guardian diyas rest on flat open stone ledge!
        _box(bm_stone, (px, -0.05, 0.18), (1.50, 1.66, 0.36))
        _box(bm_stone, (px, 0.0, 0.46), (1.16, 1.12, 0.22))
        _box(bm_stone, (px, 0.0, 0.68), (0.94, 0.94, 0.22))
        # Lower square shaft
        _box(bm_stone, (px, 0.0, 1.38), (0.76, 0.76, 1.20))
        # Mid octagonal collar drum
        _cylinder(bm_stone, (px, 0.0, 2.38), 0.37, 0.35, 0.86, segments=8)
        # Decorative carved band rings
        _box(bm_trim, (px, 0.0, 1.98), (0.86, 0.86, 0.14))
        _box(bm_trim, (px, 0.0, 2.86), (0.84, 0.84, 0.16))
        # Upper square capital block
        _box(bm_stone, (px, 0.0, 3.30), (0.78, 0.78, 0.72))
        # Flared lotus cushion capital
        _cylinder(bm_trim, (px, 0.0, 3.74), 0.38, 0.56, 0.22, segments=12)
        # Stepped corbel brackets supporting lintel
        _box(bm_stone, (px, 0.0, 3.96), (1.28, 0.98, 0.24))
        _box(bm_stone, (px, 0.0, 4.16), (1.56, 1.06, 0.18))
        # Clean low stepped outer plinth shoulder tucked cleanly BELOW the dark collar band!
        _box(bm_stone, (px + 0.44 * sgn, 0.0, 1.30), (0.16, 0.48, 1.18))

    # Main carved lintel architrave beam spanning clear walk-through opening (~3.1m clear inside!)
    _box(bm_stone, (0.0, 0.0, 4.44), (5.88, 1.18, 0.42))
    _box(bm_trim, (0.0, 0.0, 4.76), (6.16, 1.32, 0.22))
    _box(bm_stone, (0.0, 0.0, 5.04), (5.20, 1.06, 0.34))
    _box(bm_stone, (0.0, 0.0, 5.34), (3.85, 0.88, 0.28))
    _box(bm_trim, (0.0, 0.0, 5.62), (2.40, 0.70, 0.28))
    _cylinder(bm_trim, (0.0, -0.60, 4.44), 0.34, 0.30, 0.14, segments=12, rot_euler=(math.radians(90), 0, 0))
    _cylinder(bm_trim, (0.0, 0.60, 4.44), 0.34, 0.30, 0.14, segments=12, rot_euler=(math.radians(90), 0, 0))

    parts.append(_mesh_from_bmesh(name + "_Stone", bm_stone, col, mats["stone"], smooth=False))
    parts.append(_mesh_from_bmesh(name + "_Carving", bm_trim, col, mats["stone_dark"], smooth=False))

    bm_finial = bmesh.new()
    bmesh.ops.create_uvsphere(bm_finial, u_segments=12, v_segments=10, radius=0.22, matrix=Matrix.Translation((0, 0, 5.92)))
    _cylinder(bm_finial, (0.0, 0.0, 6.24), 0.14, 0.025, 0.36, segments=12)
    parts.append(_mesh_from_bmesh(name + "_Kalasha", bm_finial, col, mats["bronze"]))

    # Two warm flanking guardian diyas seated flush on OPEN flat front plinth ledge (y=-0.72, z=0.362)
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
# Environment: Ancient Banyan Tree
# ---------------------------------------------------------------------------

def build_banyan_tree(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None, seed: int = 101):
    """Build iconic spreading ancient banyan with buttress roots, aerial prop roots, and layered canopy."""
    name = "SM_Env_BanyanTree"
    col = col or get_or_create_collection(name)
    rng = random.Random(seed)
    parts: List[bpy.types.Object] = []

    bm_bark = bmesh.new()
    trunk_pts = [
        Vector((0.0, 0.0, -0.15)),
        Vector((0.08, -0.05, 1.1)),
        Vector((-0.06, 0.08, 2.4)),
        Vector((0.05, -0.04, 3.8)),
        Vector((0.0, 0.0, 5.2)),
    ]
    _sweep_tube(bm_bark, trunk_pts, [1.28, 0.92, 0.78, 0.72, 0.56], segments=12)

    for k in range(6):
        ang = k * 2.0 * math.pi / 6.0 + rng.uniform(-0.2, 0.2)
        ca, sa = math.cos(ang), math.sin(ang)
        r_pts = [
            Vector((ca * 0.55, sa * 0.55, 1.8)),
            Vector((ca * 1.15, sa * 1.15, 0.75)),
            Vector((ca * 1.95, sa * 1.95, -0.15)),
        ]
        _sweep_tube(bm_bark, r_pts, [0.34, 0.24, 0.14], segments=8)

    canopy_centers: List[Tuple[Vector, float, float]] = [(Vector((0.0, 0.0, 7.6)), 3.2, 2.1)]
    for k in range(5):
        ang = k * 2.0 * math.pi / 5.0 + 0.35 + rng.uniform(-0.18, 0.18)
        ca, sa = math.cos(ang), math.sin(ang)
        reach = rng.uniform(3.4, 4.6)
        height = rng.uniform(5.2, 6.4)
        l_pts = [
            Vector((ca * 0.35, sa * 0.35, 3.6 + rng.uniform(-0.2, 0.4))),
            Vector((ca * reach * 0.48, sa * reach * 0.48, height - 0.5)),
            Vector((ca * reach, sa * reach, height)),
        ]
        _sweep_tube(bm_bark, l_pts, [0.42, 0.28, 0.16], segments=8)
        tip = l_pts[-1]
        canopy_centers.append((tip + Vector((0, 0, 1.1)), rng.uniform(2.5, 3.3), rng.uniform(1.6, 2.2)))

        root_top = l_pts[1]
        rx, ry = root_top.x + rng.uniform(-0.2, 0.2), root_top.y + rng.uniform(-0.2, 0.2)
        _sweep_tube(
            bm_bark,
            [root_top, Vector((rx, ry, root_top.z * 0.48)), Vector((rx * 1.04, ry * 1.04, -0.05))],
            [0.10, 0.075, 0.09], segments=6,
        )
    parts.append(_mesh_from_bmesh(name + "_Bark", bm_bark, col, mats["bark"], smooth=True, auto_smooth=False))

    bm_deep = bmesh.new()
    bm_sun = bmesh.new()
    for idx, (cc, rxy, rz) in enumerate(canopy_centers):
        _add_foliage_cluster(bm_deep, cc - Vector((0, 0, 0.25)), rxy * 1.04, rz * 0.9, seed=seed + idx * 7, subdivisions=2)
        _add_foliage_cluster(bm_sun, cc + Vector((0.35, -0.35, 0.55)), rxy * 0.78, rz * 0.78, seed=seed + idx * 13 + 3, subdivisions=2)
    parts.append(_mesh_from_bmesh(name + "_CanopyDeep", bm_deep, col, mats["foliage_deep"], smooth=True, auto_smooth=False))
    parts.append(_mesh_from_bmesh(name + "_CanopySun", bm_sun, col, mats["foliage_sun"], smooth=True, auto_smooth=False))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], -0.08)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.50, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.26, col)
    ucx = [create_ucx_cylinder("UCX_BanyanTree", Vector((0, 0, 2.4)), 1.05, 4.8, 10, col)]
    return lod0, [lod0, lod1, lod2], ucx


# ---------------------------------------------------------------------------
# Environment: Tall Panchavati Sal Forest Tree
# ---------------------------------------------------------------------------

def build_sal_tree(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None, seed: int = 202):
    """Build tall straight Panchavati sal forest tree (~13m tall)."""
    name = "SM_Env_SalTree"
    col = col or get_or_create_collection(name)
    rng = random.Random(seed)
    parts: List[bpy.types.Object] = []

    bm_bark = bmesh.new()
    trunk_pts = [
        Vector((0, 0, -0.15)),
        Vector((0.05, 0.04, 1.5)),
        Vector((-0.06, 0.08, 4.2)),
        Vector((0.04, -0.05, 7.2)),
        Vector((0.0, 0.0, 10.2)),
    ]
    _sweep_tube(bm_bark, trunk_pts, [0.58, 0.42, 0.34, 0.26, 0.16], segments=10)

    canopy_centers: List[Tuple[Vector, float, float]] = [
        (Vector((0.0, 0.0, 11.4)), 2.3, 1.9),
        (Vector((0.0, 0.0, 9.6)), 3.0, 1.8),
    ]
    for k in range(4):
        ang = k * 2.0 * math.pi / 4.0 + rng.uniform(-0.3, 0.3)
        ca, sa = math.cos(ang), math.sin(ang)
        z0 = 6.8 + k * 0.65
        tip = Vector((ca * rng.uniform(1.8, 2.6), sa * rng.uniform(1.8, 2.6), z0 + 1.4))
        _sweep_tube(bm_bark, [Vector((0, 0, z0)), tip], [0.18, 0.08], segments=6)
        canopy_centers.append((tip + Vector((0, 0, 0.4)), rng.uniform(1.9, 2.5), rng.uniform(1.4, 1.8)))
    parts.append(_mesh_from_bmesh(name + "_Bark", bm_bark, col, mats["bark"], smooth=True, auto_smooth=False))

    bm_deep = bmesh.new()
    bm_sun = bmesh.new()
    for idx, (cc, rxy, rz) in enumerate(canopy_centers):
        target = bm_sun if idx % 2 == 0 else bm_deep
        _add_foliage_cluster(target, cc, rxy, rz, seed=seed + idx * 11, subdivisions=2)
    parts.append(_mesh_from_bmesh(name + "_CanopyDeep", bm_deep, col, mats["foliage_deep"], smooth=True, auto_smooth=False))
    parts.append(_mesh_from_bmesh(name + "_CanopySun", bm_sun, col, mats["foliage_sun"], smooth=True, auto_smooth=False))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], -0.08)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.50, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.28, col)
    ucx = [create_ucx_cylinder("UCX_SalTree", Vector((0, 0, 3.0)), 0.46, 6.0, 8, col)]
    return lod0, [lod0, lod1, lod2], ucx


# ---------------------------------------------------------------------------
# Environment: River Rock Boulder Cluster
# ---------------------------------------------------------------------------

def build_river_rock(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None, seed: int = 303):
    """Build stratified mossy river rock boulder cluster."""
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
# Environment: Organic Layered Waterfall Cliff Face
# ---------------------------------------------------------------------------

def build_waterfall_cliff(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None, seed: int = 404):
    """Build natural terraced rocky cliff (~20m wide x 12m deep x 13m tall) with mossy ledges & streaked cascade."""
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
        # Central chute backwall & thick top crest lip (seals top gap completely!)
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

    bm_moss = bmesh.new()
    for mx, my, mz, rxy, rz, s in (
        (-6.2, 0.6, 12.6, 3.4, 1.4, seed + 1),
        (6.4, 0.5, 12.2, 3.6, 1.4, seed + 2),
        (-9.8, 1.8, 6.0, 2.8, 1.2, seed + 3),
        (10.0, 1.6, 5.6, 2.9, 1.2, seed + 4),
    ):
        _add_foliage_cluster(bm_moss, Vector((mx, my, mz)), rxy, rz, seed=s, subdivisions=2)
    parts.append(_mesh_from_bmesh(name + "_MossCaps", bm_moss, col, mats["foliage_deep"], smooth=True, auto_smooth=False))

    # Jade-and-foam streaked cascade sheet tucked snugly inside top rock crest (zero gap!)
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
