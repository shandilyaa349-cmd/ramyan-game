"""
Character generators for Ramayana — The Divine Journey (Panchavati Vertical Slice).

Builds respectful, stylized heroic humanoids with shared 28-bone UE5-friendly armature:
- SM_Hero_Rama (traditional Shyama dusky blue-slate tone, saffron dhoti & uttariya,
  jata-mukuta topknot crown, gold/rudraksha ornaments, back quiver, Kodanda bow)
- SM_NPC_Lakshmana (warm golden-wheat tone, ochre-cream dhoti with forest-green border,
  distinct diagonal shoulder cloth, compact Kodanda bow & quiver)
- SM_Enemy_Scout (agile Rakshasa skirmisher, horned bronze headband, curved short blade)
- SM_Enemy_Brute (2.15m heavy guardian, crested bronze helm, shoulder pauldrons, gada mace)
- SM_Enemy_Archer (hooded forest bow hunter, quiver, darkwood recurve bow)

All meshes are grounded flush at Z=0.0, UV-mapped, LOD0/LOD1/LOD2 generated,
UCX capsule-box collision built, and vertex weights clamped to <= 4 influences/vertex.
"""

import math
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from common_utils import (
    assign_material,
    clamp_vertex_weights,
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
from generate_props import _lathe_profile, _mesh_from_bmesh, _sweep_tube, build_kodanda_bow, build_quiver


# ---------------------------------------------------------------------------
# Anatomical Lofting Helpers
# ---------------------------------------------------------------------------

def _loft_ellipses(
    bm: bmesh.types.BMesh,
    rings_spec: List[Tuple[Vector, float, float, float]],
    segments: int = 16,
    cap_bottom: bool = True,
    cap_top: bool = True,
) -> None:
    """
    Loft smooth elliptical cross-sections along Z/curve.
    rings_spec: list of (center Vector, radius_x, radius_y, forward_bulge_or_fold_amp)
    """
    rings = []
    for center, rx, ry, fold_amp in rings_spec:
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            ca, sa = math.cos(ang), math.sin(ang)
            mod = 1.0 + fold_amp * math.sin(ang * 5.0)
            x = center.x + ca * rx * mod
            y = center.y + sa * ry * mod
            ring.append(bm.verts.new((x, y, center.z)))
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


def _loft_limb(
    bm: bmesh.types.BMesh,
    points: List[Vector],
    radii: List[Tuple[float, float]],
    segments: int = 14,
    cap_start: bool = True,
    cap_end: bool = True,
) -> None:
    """Loft an elliptical limb along a 3D spine polyline."""
    rings = []
    n = len(points)
    for i, p in enumerate(points):
        if i == 0:
            t = (points[1] - points[0]).normalized()
        elif i == n - 1:
            t = (points[-1] - points[-2]).normalized()
        else:
            t = (points[i + 1] - points[i - 1]).normalized()
        ref = Vector((0, 1, 0)) if abs(t.dot(Vector((0, 1, 0)))) < 0.88 else Vector((1, 0, 0))
        side_x = ref.cross(t).normalized()
        side_y = t.cross(side_x).normalized()
        rx, ry = radii[i]
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            off = side_x * (math.cos(ang) * rx) + side_y * (math.sin(ang) * ry)
            ring.append(bm.verts.new(p + off))
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    if cap_start:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end:
        bm.faces.new(rings[-1])


def _add_subsurf(obj: bpy.types.Object, levels: int = 1) -> None:
    mod = obj.modifiers.new(name="SmoothSub", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


# ---------------------------------------------------------------------------
# Shared Humanoid Armature (28 Bones)
# ---------------------------------------------------------------------------

def create_humanoid_armature(
    name: str,
    height_scale: float,
    width_scale: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Create a clean UE5-friendly 28-bone humanoid skeleton facing -Y (Blender front)."""
    arm_data = bpy.data.armatures.new(name + "_ArmatureData")
    arm_obj = bpy.data.objects.new(name + "_Armature", arm_data)
    link_exclusively(arm_obj, col)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    h = height_scale
    w = width_scale

    def add_bone(bname: str, head, tail, parent_name: Optional[str] = None, connected: bool = False):
        b = arm_data.edit_bones.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent_name and parent_name in arm_data.edit_bones:
            b.parent = arm_data.edit_bones[parent_name]
            b.use_connect = connected
        return b

    add_bone("Root", (0, 0, 0), (0, 0, 0.14 * h))
    add_bone("Pelvis", (0, 0, 0.90 * h), (0, 0, 1.04 * h), "Root")
    add_bone("Spine_01", (0, 0, 1.04 * h), (0, 0, 1.24 * h), "Pelvis", True)
    add_bone("Spine_02", (0, 0, 1.24 * h), (0, 0, 1.46 * h), "Spine_01", True)
    add_bone("Neck", (0, 0, 1.46 * h), (0, -0.01 * h, 1.56 * h), "Spine_02", True)
    add_bone("Head", (0, -0.01 * h, 1.56 * h), (0, -0.01 * h, 1.77 * h), "Neck", True)
    add_bone("Head_Top", (0, 0.0, 1.77 * h), (0, 0.0, 1.92 * h), "Head", True)
    add_bone("Quiver_Socket", (0.10 * w, 0.15 * w, 1.32 * h), (0.18 * w, 0.20 * w, 1.52 * h), "Spine_02")

    for side, sgn in (("L", 1.0), ("R", -1.0)):
        add_bone(f"Clavicle_{side}", (0.04 * sgn * w, 0.0, 1.41 * h), (0.19 * sgn * w, 0.01 * w, 1.41 * h), "Spine_02")
        add_bone(f"UpperArm_{side}", (0.19 * sgn * w, 0.01 * w, 1.41 * h), (0.29 * sgn * w, 0.02 * w, 1.15 * h), f"Clavicle_{side}", True)
        add_bone(f"LowerArm_{side}", (0.29 * sgn * w, 0.02 * w, 1.15 * h), (0.33 * sgn * w, -0.05 * w, 0.90 * h), f"UpperArm_{side}", True)
        add_bone(f"Hand_{side}", (0.33 * sgn * w, -0.05 * w, 0.90 * h), (0.34 * sgn * w, -0.08 * w, 0.80 * h), f"LowerArm_{side}", True)
        add_bone(f"Weapon_{side}", (0.34 * sgn * w, -0.07 * w, 0.86 * h), (0.34 * sgn * w, -0.17 * w, 0.86 * h), f"Hand_{side}")

        add_bone(f"Thigh_{side}", (0.10 * sgn * w, 0.0, 0.90 * h), (0.11 * sgn * w, 0.0, 0.48 * h), "Pelvis")
        add_bone(f"Calf_{side}", (0.11 * sgn * w, 0.0, 0.48 * h), (0.115 * sgn * w, 0.02 * w, 0.09 * h), f"Thigh_{side}", True)
        add_bone(f"Foot_{side}", (0.115 * sgn * w, 0.02 * w, 0.09 * h), (0.12 * sgn * w, -0.10 * w, 0.03 * h), f"Calf_{side}", True)
        add_bone(f"Toe_{side}", (0.12 * sgn * w, -0.10 * w, 0.03 * h), (0.12 * sgn * w, -0.18 * w, 0.02 * h), f"Foot_{side}", True)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _bind_mesh_to_armature(mesh_obj: bpy.types.Object, arm_obj: bpy.types.Object) -> None:
    """Bind mesh to armature using smooth distance-to-bone-segment weights clamped to <= 4 influences."""
    bones = [b for b in arm_obj.data.bones if b.name not in ("Root", "Head_Top")]
    bone_segs = []
    for b in bones:
        h = arm_obj.matrix_world @ b.head_local
        t = arm_obj.matrix_world @ b.tail_local
        vgroup = mesh_obj.vertex_groups.get(b.name) or mesh_obj.vertex_groups.new(name=b.name)
        bone_segs.append((b.name, h, t, vgroup))

    mesh_world = mesh_obj.matrix_world
    for v in mesh_obj.data.vertices:
        p = mesh_world @ v.co
        dists = []
        for bname, a, b, vg in bone_segs:
            ab = b - a
            ab_len2 = ab.length_squared
            if ab_len2 < 1e-8:
                proj = a
            else:
                u = max(0.0, min(1.0, (p - a).dot(ab) / ab_len2))
                proj = a + ab * u
            d = (p - proj).length
            # Bias Weapon / Quiver slightly lower unless very close
            if "Weapon_" in bname or "Quiver_" in bname:
                d *= 1.35
            dists.append((d, vg))
        dists.sort(key=lambda pair: pair[0])
        top = dists[:4]
        raw_w = [1.0 / ((d + 0.045) ** 2.6) for d, _ in top]
        total = sum(raw_w)
        if total > 1e-8:
            for (d, vg), w in zip(top, raw_w):
                nw = w / total
                if nw > 0.01:
                    vg.add([v.index], nw, "REPLACE")

    clamp_vertex_weights(mesh_obj, max_influences=4)
    mesh_obj.parent = arm_obj
    arm_mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object = arm_obj


# ---------------------------------------------------------------------------
# Core Body Builder (Respectful Stylized Heroic Anatomy)
# ---------------------------------------------------------------------------

def _build_body_parts(
    name: str,
    col: bpy.types.Collection,
    mats: Dict[str, bpy.types.Material],
    skin_key: str,
    h: float = 1.0,
    w: float = 1.0,
    bulk: float = 1.0,
    is_hero: bool = True,
) -> List[bpy.types.Object]:
    parts: List[bpy.types.Object] = []
    skin_mat = mats[skin_key]

    # Torso (pelvis -> waist -> ribcage -> broad heroic chest -> collarbone -> neck overlapped cleanly into head!)
    bm_torso = bmesh.new()
    torso_rings = [
        (Vector((0, 0.0, 0.85 * h)), 0.145 * w * bulk, 0.106 * w * bulk, 0.0),
        (Vector((0, -0.005 * h, 0.96 * h)), 0.152 * w * bulk, 0.114 * w * bulk, 0.0),
        (Vector((0, 0.0, 1.08 * h)), 0.132 * w * bulk, 0.102 * w * bulk, 0.0),
        (Vector((0, -0.008 * h, 1.22 * h)), 0.160 * w * bulk, 0.120 * w * bulk, 0.0),
        (Vector((0, -0.012 * h, 1.34 * h)), 0.194 * w * bulk, 0.130 * w * bulk, 0.0),
        (Vector((0, -0.004 * h, 1.43 * h)), 0.192 * w * bulk, 0.114 * w * bulk, 0.0),
        (Vector((0, -0.004 * h, 1.48 * h)), 0.098 * w * bulk, 0.078 * w * bulk, 0.0),
        (Vector((0, -0.008 * h, 1.54 * h)), 0.064 * w * bulk, 0.064 * w * bulk, 0.0),
        (Vector((0, -0.012 * h, 1.61 * h)), 0.058 * w * bulk, 0.058 * w * bulk, 0.0),
    ]
    _loft_ellipses(bm_torso, torso_rings, segments=18)
    torso = _mesh_from_bmesh(name + "_Torso", bm_torso, col, skin_mat)
    parts.append(torso)

    # Sculpted Head (facing -Y, base seated firmly over neck!)
    bm_head = bmesh.new()
    head_rings = [
        (Vector((0, -0.014 * h, 1.545 * h)), 0.052 * w, 0.056 * w, 0.0),
        (Vector((0, -0.028 * h, 1.588 * h)), 0.072 * w, 0.088 * w, 0.0),
        (Vector((0, -0.020 * h, 1.635 * h)), 0.084 * w, 0.100 * w, 0.0),
        (Vector((0, -0.010 * h, 1.685 * h)), 0.089 * w, 0.107 * w, 0.0),
        (Vector((0, -0.004 * h, 1.735 * h)), 0.082 * w, 0.098 * w, 0.0),
        (Vector((0, 0.004 * h, 1.772 * h)), 0.058 * w, 0.068 * w, 0.0),
        (Vector((0, 0.006 * h, 1.792 * h)), 0.020 * w, 0.024 * w, 0.0),
    ]
    _loft_ellipses(bm_head, head_rings, segments=16)

    # Subtle nose bridge & ears for clean side/3-4 profile
    bmesh.ops.create_cone(
        bm_head, cap_ends=True, cap_tris=False, segments=6,
        radius1=0.015 * w, radius2=0.006 * w, depth=0.044 * h,
        matrix=Matrix.Translation((0, -0.116 * w, 1.655 * h)) @ Matrix.Rotation(math.radians(-18), 4, "X"),
    )
    for sgn in (-1.0, 1.0):
        bmesh.ops.create_uvsphere(
            bm_head, u_segments=8, v_segments=6, radius=0.018 * w,
            matrix=Matrix.Translation((0.089 * sgn * w, 0.0, 1.662 * h)) @ Matrix.Diagonal((0.45, 0.85, 1.35, 1.0)),
        )
    parts.append(_mesh_from_bmesh(name + "_Head", bm_head, col, skin_mat))

    # Shoulders seated deeply inside torso + continuous arms & hands
    bm_arms = bmesh.new()
    for sgn in (-1.0, 1.0):
        # Deltoid muscle anchored solidly inside upper chest so zero ball-joint gap!
        bmesh.ops.create_uvsphere(
            bm_arms, u_segments=12, v_segments=8, radius=0.078 * w * bulk,
            matrix=Matrix.Translation((0.168 * sgn * w, 0.004 * w, 1.385 * h)) @ Matrix.Diagonal((1.16, 0.98, 1.08, 1.0)),
        )
        arm_pts = [
            Vector((0.155 * sgn * w, 0.006 * w, 1.39 * h)),
            Vector((0.205 * sgn * w, 0.012 * w, 1.35 * h)),
            Vector((0.250 * sgn * w, 0.016 * w, 1.25 * h)),
            Vector((0.292 * sgn * w, 0.020 * w, 1.13 * h)),
            Vector((0.320 * sgn * w, -0.020 * w, 1.00 * h)),
            Vector((0.338 * sgn * w, -0.056 * w, 0.89 * h)),
            Vector((0.344 * sgn * w, -0.072 * w, 0.82 * h)),
        ]
        arm_rads = [
            (0.068 * w * bulk, 0.064 * w * bulk),
            (0.060 * w * bulk, 0.056 * w * bulk),
            (0.052 * w * bulk, 0.050 * w * bulk),
            (0.044 * w * bulk, 0.042 * w * bulk),
            (0.046 * w * bulk, 0.042 * w * bulk),
            (0.033 * w * bulk, 0.029 * w * bulk),
            (0.028 * w * bulk, 0.020 * w * bulk),
        ]
        _loft_limb(bm_arms, arm_pts, arm_rads, segments=12)
        bmesh.ops.create_uvsphere(
            bm_arms, u_segments=10, v_segments=8, radius=0.044 * w * bulk,
            matrix=Matrix.Translation((0.344 * sgn * w, -0.075 * w, 0.812 * h)) @ Matrix.Diagonal((0.72, 0.95, 1.22, 1.0)),
        )
    parts.append(_mesh_from_bmesh(name + "_Arms", bm_arms, col, skin_mat))

    # Legs + continuous ankles overlapping firmly into rounded sculpted feet flat at Z=0
    bm_legs = bmesh.new()
    for sgn in (-1.0, 1.0):
        leg_pts = [
            Vector((0.095 * sgn * w, 0.0, 0.91 * h)),
            Vector((0.105 * sgn * w, -0.004 * w, 0.68 * h)),
            Vector((0.110 * sgn * w, 0.002 * w, 0.48 * h)),
            Vector((0.114 * sgn * w, 0.016 * w, 0.31 * h)),
            Vector((0.116 * sgn * w, 0.015 * w, 0.12 * h)),
            Vector((0.118 * sgn * w, 0.008 * w, 0.040 * h)),
            Vector((0.118 * sgn * w, 0.005 * w, 0.012 * h)),
        ]
        leg_rads = [
            (0.084 * w * bulk, 0.086 * w * bulk),
            (0.075 * w * bulk, 0.078 * w * bulk),
            (0.058 * w * bulk, 0.060 * w * bulk),
            (0.060 * w * bulk, 0.062 * w * bulk),
            (0.044 * w * bulk, 0.046 * w * bulk),
            (0.042 * w * bulk, 0.046 * w * bulk),
            (0.038 * w * bulk, 0.042 * w * bulk),
        ]
        _loft_limb(bm_legs, leg_pts, leg_rads, segments=12)
        # Sculpted rounded foot extending forward from ankle & grounded cleanly on Z=0
        foot_pts = [
            Vector((0.118 * sgn * w, 0.048 * w, 0.034 * h)),
            Vector((0.118 * sgn * w, -0.010 * w, 0.034 * h)),
            Vector((0.118 * sgn * w, -0.090 * w, 0.028 * h)),
            Vector((0.118 * sgn * w, -0.155 * w, 0.020 * h)),
        ]
        foot_rads = [
            (0.042 * w * bulk, 0.034 * h),
            (0.048 * w * bulk, 0.034 * h),
            (0.052 * w * bulk, 0.028 * h),
            (0.034 * w * bulk, 0.019 * h),
        ]
        _loft_limb(bm_legs, foot_pts, foot_rads, segments=12)
    legs_obj = _mesh_from_bmesh(name + "_Legs", bm_legs, col, skin_mat)
    parts.append(legs_obj)

    # Apply level-1 subdivision for silky hero AND enemy mid-poly silhouettes!
    _add_subsurf(torso, 1)
    _add_subsurf(parts[1], 1)  # Head
    _add_subsurf(parts[2], 1)  # Arms
    _add_subsurf(legs_obj, 1)

    return parts


def _build_jata_mukuta(name: str, col: bpy.types.Collection, mats: Dict[str, bpy.types.Material], h: float, w: float, ornate: bool = True) -> List[bpy.types.Object]:
    """Traditional respectful ascetic coiled hair crown (jata-mukuta) with full rear nape hair & gold band."""
    parts = []
    bm_hair = bmesh.new()
    cap_rings = [
        (Vector((0, 0.018 * w, 1.655 * h)), 0.092 * w, 0.110 * w, 0.0),
        (Vector((0, 0.010 * w, 1.710 * h)), 0.097 * w, 0.114 * w, 0.0),
        (Vector((0, 0.008 * w, 1.758 * h)), 0.088 * w, 0.104 * w, 0.0),
        (Vector((0, 0.012 * w, 1.792 * h)), 0.064 * w, 0.072 * w, 0.0),
    ]
    _loft_ellipses(bm_hair, cap_rings, segments=16)

    # Full rear cranium & nape hair mass covering the back of the head cleanly to collar
    nape_rings = [
        (Vector((0, 0.072 * w, 1.505 * h)), 0.068 * w, 0.036 * w, 0.0),
        (Vector((0, 0.076 * w, 1.575 * h)), 0.082 * w, 0.048 * w, 0.0),
        (Vector((0, 0.068 * w, 1.650 * h)), 0.092 * w, 0.060 * w, 0.0),
        (Vector((0, 0.056 * w, 1.710 * h)), 0.088 * w, 0.060 * w, 0.0),
    ]
    _loft_ellipses(bm_hair, nape_rings, segments=14)

    knot_rings = [
        (Vector((0, 0.018 * w, 1.785 * h)), 0.056 * w, 0.058 * w, 0.05),
        (Vector((0, 0.020 * w, 1.825 * h)), 0.060 * w, 0.062 * w, 0.06),
        (Vector((0, 0.022 * w, 1.868 * h)), 0.048 * w, 0.050 * w, 0.05),
        (Vector((0, 0.024 * w, 1.902 * h)), 0.028 * w, 0.030 * w, 0.0),
    ]
    _loft_ellipses(bm_hair, knot_rings, segments=14)

    for sgn in (-1.0, 1.0):
        lock_pts = [
            Vector((0.084 * sgn * w, 0.042 * w, 1.69 * h)),
            Vector((0.088 * sgn * w, 0.060 * w, 1.58 * h)),
            Vector((0.076 * sgn * w, 0.066 * w, 1.49 * h)),
        ]
        _sweep_tube(bm_hair, lock_pts, [0.022 * w, 0.020 * w, 0.013 * w], segments=8)
    parts.append(_mesh_from_bmesh(name + "_JataHair", bm_hair, col, mats["hair_dark"]))

    bm_band = bmesh.new()
    _loft_ellipses(
        bm_band,
        [
            (Vector((0, 0.004 * w, 1.710 * h)), 0.101 * w, 0.119 * w, 0.0),
            (Vector((0, 0.004 * w, 1.728 * h)), 0.099 * w, 0.117 * w, 0.0),
        ],
        segments=18, cap_bottom=False, cap_top=False,
    )
    if ornate:
        _loft_ellipses(
            bm_band,
            [
                (Vector((0, 0.018 * w, 1.786 * h)), 0.060 * w, 0.062 * w, 0.0),
                (Vector((0, 0.018 * w, 1.805 * h)), 0.063 * w, 0.065 * w, 0.0),
            ],
            segments=16, cap_bottom=False, cap_top=False,
        )
    parts.append(_mesh_from_bmesh(name + "_CrownBand", bm_band, col, mats["bronze"]))
    return parts


def _build_dhoti_and_uttariya(
    name: str,
    col: bpy.types.Collection,
    mats: Dict[str, bpy.types.Material],
    fabric_key: str,
    trim_key: str,
    h: float,
    w: float,
    bulk: float = 1.0,
) -> List[bpy.types.Object]:
    """Pleated traditional draped dhoti + waist sash + smooth uttariya shawl clear of quiver."""
    parts = []
    bm_dhoti = bmesh.new()
    dhoti_rings = [
        (Vector((0, 0.0, 0.99 * h)), 0.162 * w * bulk, 0.124 * w * bulk, 0.02),
        (Vector((0, 0.0, 0.90 * h)), 0.175 * w * bulk, 0.134 * w * bulk, 0.03),
        (Vector((0, 0.0, 0.74 * h)), 0.195 * w * bulk, 0.146 * w * bulk, 0.045),
        (Vector((0, 0.0, 0.56 * h)), 0.212 * w * bulk, 0.156 * w * bulk, 0.055),
        (Vector((0, 0.0, 0.40 * h)), 0.228 * w * bulk, 0.162 * w * bulk, 0.062),
        (Vector((0, 0.0, 0.29 * h)), 0.236 * w * bulk, 0.166 * w * bulk, 0.068),
    ]
    _loft_ellipses(bm_dhoti, dhoti_rings, segments=22, cap_bottom=False, cap_top=True)

    pleat_pts = [
        Vector((0.0, -0.130 * w * bulk, 0.96 * h)),
        Vector((0.0, -0.160 * w * bulk, 0.72 * h)),
        Vector((0.0, -0.176 * w * bulk, 0.44 * h)),
        Vector((0.0, -0.180 * w * bulk, 0.26 * h)),
    ]
    _sweep_tube(bm_dhoti, pleat_pts, [0.042 * w, 0.052 * w, 0.058 * w, 0.050 * w], segments=8, scale_x=1.45, scale_y=0.45)

    # Smooth closed uttariya drape curving snugly around torso underneath back quiver (zero fin!)
    sash_pts = [
        Vector((0.115 * w * bulk, 0.105 * w * bulk, 1.430 * h)),
        Vector((0.120 * w * bulk, -0.020 * w * bulk, 1.450 * h)),
        Vector((0.108 * w * bulk, -0.130 * w * bulk, 1.380 * h)),
        Vector((0.020 * w * bulk, -0.148 * w * bulk, 1.240 * h)),
        Vector((-0.085 * w * bulk, -0.140 * w * bulk, 1.095 * h)),
        Vector((-0.170 * w * bulk, -0.060 * w * bulk, 0.985 * h)),
        Vector((-0.170 * w * bulk, 0.088 * w * bulk, 0.985 * h)),
        Vector((-0.055 * w * bulk, 0.128 * w * bulk, 1.155 * h)),
        Vector((0.065 * w * bulk, 0.126 * w * bulk, 1.340 * h)),
        Vector((0.115 * w * bulk, 0.105 * w * bulk, 1.430 * h)),
    ]
    _sweep_tube(bm_dhoti, sash_pts, [0.040 * w] * len(sash_pts), segments=10, cap_start=False, cap_end=False, scale_x=1.5, scale_y=0.30)
    parts.append(_mesh_from_bmesh(name + "_Dhoti", bm_dhoti, col, mats[fabric_key]))

    bm_trim = bmesh.new()
    _loft_ellipses(
        bm_trim,
        [
            (Vector((0, 0.0, 0.935 * h)), 0.178 * w * bulk, 0.138 * w * bulk, 0.0),
            (Vector((0, 0.0, 1.005 * h)), 0.170 * w * bulk, 0.130 * w * bulk, 0.0),
        ],
        segments=20, cap_bottom=False, cap_top=False,
    )
    _loft_ellipses(
        bm_trim,
        [
            (Vector((0, 0.0, 0.275 * h)), 0.240 * w * bulk, 0.170 * w * bulk, 0.068),
            (Vector((0, 0.0, 0.315 * h)), 0.236 * w * bulk, 0.167 * w * bulk, 0.068),
        ],
        segments=22, cap_bottom=False, cap_top=False,
    )
    parts.append(_mesh_from_bmesh(name + "_Trim", bm_trim, col, mats[trim_key]))
    return parts


def _build_ornaments(name: str, col: bpy.types.Collection, mats: Dict[str, bpy.types.Material], h: float, w: float, bulk: float = 1.0) -> bpy.types.Object:
    """Traditional bronze/gold necklace, armlets (keyura), and wrist bracers cleared outside skin."""
    bm = bmesh.new()
    neck_pts = [
        Vector((0.0, -0.145 * w * bulk, 1.385 * h)),
        Vector((0.092 * w * bulk, -0.098 * w * bulk, 1.440 * h)),
        Vector((0.088 * w * bulk, 0.092 * w * bulk, 1.475 * h)),
        Vector((0.0, 0.118 * w * bulk, 1.482 * h)),
        Vector((-0.088 * w * bulk, 0.092 * w * bulk, 1.475 * h)),
        Vector((-0.092 * w * bulk, -0.098 * w * bulk, 1.440 * h)),
        Vector((0.0, -0.145 * w * bulk, 1.385 * h)),
    ]
    _sweep_tube(bm, neck_pts, [0.011 * w] * len(neck_pts), segments=8, cap_start=False, cap_end=False)

    for sgn in (-1.0, 1.0):
        # Upper armlet clearly outside bicep
        _sweep_tube(
            bm,
            [Vector((0.244 * sgn * w, 0.016 * w, 1.275 * h)), Vector((0.254 * sgn * w, 0.018 * w, 1.242 * h))],
            [0.064 * w * bulk, 0.062 * w * bulk],
            segments=14,
        )
        # Wrist bracer clearly outside forearm/wrist (zero skin poke-through!)
        _sweep_tube(
            bm,
            [Vector((0.326 * sgn * w, -0.036 * w, 0.962 * h)), Vector((0.338 * sgn * w, -0.056 * w, 0.892 * h))],
            [0.048 * w * bulk, 0.043 * w * bulk],
            segments=14,
        )
    return _mesh_from_bmesh(name + "_Ornaments", bm, col, mats["bronze"])


def _attach_back_quiver_and_strap(
    name: str,
    col: bpy.types.Collection,
    mats: Dict[str, bpy.types.Material],
    h: float,
    w: float,
    bulk: float,
    fletch_key: str,
) -> List[bpy.types.Object]:
    """Attach quiver cleanly across upper back ON TOP of uttariya with diagonal leather strap."""
    q_lod0, q_lods, q_ucx = build_quiver(mats, name=name + "_QuiverTmp", col=col, fletch_mat_key=fletch_key)
    for extra in q_lods[1:] + q_ucx:
        bpy.data.objects.remove(extra, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    q_lod0.select_set(True)
    bpy.context.view_layer.objects.active = q_lod0
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    q_lod0.scale = (0.94, 0.94, 0.94)
    q_lod0.rotation_euler = Euler((math.radians(-4), math.radians(-24), math.radians(8)))
    q_lod0.location = Vector((0.08 * w, 0.195 * w * bulk, 0.98 * h))
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    bm_strap = bmesh.new()
    s_pts = [
        Vector((0.06 * w, 0.168 * w * bulk, 1.41 * h)),
        Vector((0.125 * w, 0.0, 1.455 * h)),
        Vector((0.06 * w, -0.155 * w * bulk, 1.32 * h)),
        Vector((-0.05 * w, -0.150 * w * bulk, 1.15 * h)),
        Vector((-0.165 * w * bulk, 0.0, 1.03 * h)),
        Vector((-0.04 * w, 0.165 * w * bulk, 1.04 * h)),
    ]
    _sweep_tube(bm_strap, s_pts, [0.014 * w] * len(s_pts), segments=8, scale_x=1.5, scale_y=0.35)
    strap_obj = _mesh_from_bmesh(name + "_QuiverStrap", bm_strap, col, mats["leather"])
    return [q_lod0, strap_obj]


def _build_bow_in_left_hand(
    name: str,
    col: bpy.types.Collection,
    mats: Dict[str, bpy.types.Material],
    h: float,
    w: float,
    compact: bool = False,
    wood_key: str = "wood",
    trim_key: str = "bronze",
) -> bpy.types.Object:
    """Place Kodanda bow with its leather grip centered directly INSIDE the left hand palm (zero floating gap!)."""
    b_lod0, b_lods, b_ucx = build_kodanda_bow(mats, name=name + "_BowTmp", col=col, compact=compact, wood_mat_key=wood_key, trim_mat_key=trim_key)
    for extra in b_lods[1:] + b_ucx:
        bpy.data.objects.remove(extra, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    b_lod0.select_set(True)
    bpy.context.view_layer.objects.active = b_lod0
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Compute exact local leather grip centroid inside b_lod0 after grounding
    scale = 0.86 if compact else 1.0
    grip_local = Vector((0.0, 0.04 * scale, 0.78 * scale))
    # Shift vertices so origin (0,0,0) IS the exact bow grip!
    for v in b_lod0.data.vertices:
        v.co -= grip_local
    b_lod0.data.update()

    # Rotate gently about the grip pivot, then seat grip squarely inside the left hand palm!
    hand_center = Vector((0.342 * w, -0.075 * w, 0.818 * h))
    b_lod0.rotation_euler = Euler((math.radians(6), math.radians(-4), math.radians(10)))
    b_lod0.location = hand_center
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return b_lod0


# ---------------------------------------------------------------------------
# Public Character Generators
# ---------------------------------------------------------------------------

def build_hero_rama(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None):
    name = "SM_Hero_Rama"
    col = col or get_or_create_collection(name)
    h, w, bulk = 1.02, 1.02, 1.04
    parts = _build_body_parts(name, col, mats, "skin_rama", h=h, w=w, bulk=bulk, is_hero=True)
    parts += _build_jata_mukuta(name, col, mats, h=h, w=w, ornate=True)
    parts += _build_dhoti_and_uttariya(name, col, mats, "fabric_saffron", "fabric_trim_crimson", h=h, w=w, bulk=bulk)
    parts.append(_build_ornaments(name, col, mats, h=h, w=w, bulk=bulk))
    parts += _attach_back_quiver_and_strap(name, col, mats, h=h, w=w, bulk=bulk, fletch_key="fabric_saffron")
    parts.append(_build_bow_in_left_hand(name, col, mats, h=h, w=w, compact=False))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    arm = create_humanoid_armature(name, height_scale=h, width_scale=w, col=col)
    _bind_mesh_to_armature(lod0, arm)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.52, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.28, col)
    ucx = [create_ucx_cylinder("UCX_Hero_Rama", Vector((0, 0, 0.96 * h)), 0.34, 1.92 * h, 10, col)]
    return arm, [lod0, lod1, lod2], ucx


def build_npc_lakshmana(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None):
    name = "SM_NPC_Lakshmana"
    col = col or get_or_create_collection(name)
    h, w, bulk = 0.99, 0.98, 1.00
    parts = _build_body_parts(name, col, mats, "skin_lakshmana", h=h, w=w, bulk=bulk, is_hero=True)
    parts += _build_jata_mukuta(name, col, mats, h=h, w=w, ornate=False)
    parts += _build_dhoti_and_uttariya(name, col, mats, "fabric_ochre", "fabric_trim_forest", h=h, w=w, bulk=bulk)
    parts.append(_build_ornaments(name, col, mats, h=h, w=w, bulk=bulk))
    parts += _attach_back_quiver_and_strap(name, col, mats, h=h, w=w, bulk=bulk, fletch_key="fabric_trim_forest")
    parts.append(_build_bow_in_left_hand(name, col, mats, h=h, w=w, compact=True))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    arm = create_humanoid_armature(name, height_scale=h, width_scale=w, col=col)
    _bind_mesh_to_armature(lod0, arm)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.52, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.28, col)
    ucx = [create_ucx_cylinder("UCX_NPC_Lakshmana", Vector((0, 0, 0.94 * h)), 0.32, 1.88 * h, 10, col)]
    return arm, [lod0, lod1, lod2], ucx


def _build_enemy_base_gear(
    name: str,
    col: bpy.types.Collection,
    mats: Dict[str, bpy.types.Material],
    h: float,
    w: float,
    bulk: float,
    cloth_key: str,
    heavy_armor: bool = False,
) -> List[bpy.types.Object]:
    parts = []
    # Shorter combat loincloth/dhoti wrap
    bm_cloth = bmesh.new()
    _loft_ellipses(
        bm_cloth,
        [
            (Vector((0, 0, 0.98 * h)), 0.160 * w * bulk, 0.120 * w * bulk, 0.02),
            (Vector((0, 0, 0.86 * h)), 0.176 * w * bulk, 0.132 * w * bulk, 0.04),
            (Vector((0, 0, 0.65 * h)), 0.194 * w * bulk, 0.144 * w * bulk, 0.06),
            (Vector((0, 0, 0.52 * h)), 0.205 * w * bulk, 0.150 * w * bulk, 0.07),
        ],
        segments=18, cap_bottom=False, cap_top=True,
    )
    parts.append(_mesh_from_bmesh(name + "_Cloth", bm_cloth, col, mats[cloth_key]))

    # Bronze belt + diagonal chest harness
    bm_armor = bmesh.new()
    _loft_ellipses(
        bm_armor,
        [
            (Vector((0, 0, 0.92 * h)), 0.178 * w * bulk, 0.134 * w * bulk, 0.0),
            (Vector((0, 0, 1.00 * h)), 0.166 * w * bulk, 0.126 * w * bulk, 0.0),
        ],
        segments=18, cap_bottom=False, cap_top=False,
    )
    if heavy_armor:
        # Layered shoulder pauldrons & chest plate
        for sgn in (-1.0, 1.0):
            bmesh.ops.create_uvsphere(
                bm_armor, u_segments=12, v_segments=8, radius=0.105 * w * bulk,
                matrix=Matrix.Translation((0.22 * sgn * w * bulk, 0.0, 1.40 * h)) @ Matrix.Diagonal((1.15, 1.05, 0.72, 1.0)),
            )
        _loft_ellipses(
            bm_armor,
            [
                (Vector((0, -0.01 * w, 1.16 * h)), 0.172 * w * bulk, 0.132 * w * bulk, 0.0),
                (Vector((0, -0.012 * w, 1.38 * h)), 0.208 * w * bulk, 0.142 * w * bulk, 0.0),
            ],
            segments=16, cap_bottom=False, cap_top=False,
        )
    # Agile chest strap seated cleanly outside chest and back (zero clipping!)
    else:
        _sweep_tube(
            bm_armor,
            [
                Vector((0.12 * w, 0.148 * w * bulk, 1.39 * h)),
                Vector((0.12 * w, -0.02 * w, 1.45 * h)),
                Vector((0.08 * w, -0.155 * w * bulk, 1.34 * h)),
                Vector((-0.02 * w, -0.156 * w * bulk, 1.20 * h)),
                Vector((-0.12 * w, -0.138 * w * bulk, 1.07 * h)),
                Vector((-0.172 * w * bulk, 0.0, 0.99 * h)),
            ],
            [0.019 * w] * 6, segments=8, scale_x=1.5, scale_y=0.40,
        )
    parts.append(_mesh_from_bmesh(name + "_Armor", bm_armor, col, mats["iron" if heavy_armor else "bronze"]))
    return parts


def _build_curved_blade_in_right_hand(name: str, col: bpy.types.Collection, mats: Dict[str, bpy.types.Material], h: float, w: float) -> bpy.types.Object:
    bm = bmesh.new()
    hx, hy, hz = -0.344 * w, -0.075 * w, 0.815 * h
    _sweep_tube(bm, [Vector((hx, hy + 0.05, hz)), Vector((hx, hy - 0.08, hz))], [0.018, 0.018], segments=8)
    b_pts = [
        Vector((hx, hy - 0.09, hz)),
        Vector((hx, hy - 0.24, hz + 0.02)),
        Vector((hx, hy - 0.42, hz + 0.06)),
        Vector((hx, hy - 0.56, hz + 0.13)),
    ]
    _sweep_tube(bm, b_pts, [0.024, 0.032, 0.028, 0.005], segments=6, scale_x=0.25, scale_y=1.2)
    return _mesh_from_bmesh(name + "_Blade", bm, col, mats["iron"], smooth=False)


def _build_gada_mace_in_right_hand(name: str, col: bpy.types.Collection, mats: Dict[str, bpy.types.Material], h: float, w: float, bulk: float) -> List[bpy.types.Object]:
    hx, hy, hz = -0.348 * w * bulk, -0.078 * w, 0.815 * h
    bm_shaft = bmesh.new()
    _sweep_tube(bm_shaft, [Vector((hx, hy + 0.16, hz)), Vector((hx, hy - 0.72, hz + 0.28))], [0.026, 0.034], segments=10)
    shaft = _mesh_from_bmesh(name + "_MaceShaft", bm_shaft, col, mats["iron"])

    bm_head = bmesh.new()
    head_c = Vector((hx, hy - 0.78, hz + 0.30))
    bmesh.ops.create_uvsphere(bm_head, u_segments=14, v_segments=10, radius=0.145, matrix=Matrix.Translation(head_c))
    for k in range(8):
        ang = k * 2.0 * math.pi / 8.0
        dir_v = Vector((math.cos(ang), 0.15, math.sin(ang))).normalized()
        bmesh.ops.create_cone(
            bm_head, cap_ends=True, cap_tris=False, segments=6,
            radius1=0.032, radius2=0.008, depth=0.068,
            matrix=Matrix.Translation(head_c + dir_v * 0.155) @ dir_v.to_track_quat("Z", "Y").to_matrix().to_4x4(),
        )
    head = _mesh_from_bmesh(name + "_MaceHead", bm_head, col, mats["bronze"])
    return [shaft, head]


def _build_horned_headgear(name: str, col: bpy.types.Collection, mats: Dict[str, bpy.types.Material], h: float, w: float, style: str = "scout") -> List[bpy.types.Object]:
    parts = []
    bm = bmesh.new()
    if style == "scout":
        _loft_ellipses(
            bm,
            [
                (Vector((0, 0.0, 1.69 * h)), 0.094 * w, 0.110 * w, 0.0),
                (Vector((0, 0.0, 1.735 * h)), 0.096 * w, 0.112 * w, 0.0),
            ],
            segments=14, cap_bottom=False, cap_top=False,
        )
        for sgn in (-1.0, 1.0):
            pts = [
                Vector((0.085 * sgn * w, -0.05 * w, 1.72 * h)),
                Vector((0.125 * sgn * w, -0.08 * w, 1.78 * h)),
                Vector((0.115 * sgn * w, -0.06 * w, 1.84 * h)),
            ]
            _sweep_tube(bm, pts, [0.020 * w, 0.013 * w, 0.004 * w], segments=8)
        parts.append(_mesh_from_bmesh(name + "_Headgear", bm, col, mats["bronze"]))
    elif style == "brute":
        _loft_ellipses(
            bm,
            [
                (Vector((0, 0.0, 1.68 * h)), 0.102 * w, 0.116 * w, 0.0),
                (Vector((0, 0.0, 1.76 * h)), 0.106 * w, 0.120 * w, 0.0),
                (Vector((0, 0.0, 1.83 * h)), 0.062 * w, 0.072 * w, 0.0),
                (Vector((0, 0.0, 1.91 * h)), 0.018 * w, 0.020 * w, 0.0),
            ],
            segments=14,
        )
        for sgn in (-1.0, 1.0):
            pts = [
                Vector((0.098 * sgn * w, -0.02 * w, 1.74 * h)),
                Vector((0.175 * sgn * w, -0.04 * w, 1.79 * h)),
                Vector((0.205 * sgn * w, -0.06 * w, 1.88 * h)),
            ]
            _sweep_tube(bm, pts, [0.028 * w, 0.018 * w, 0.005 * w], segments=8)
        parts.append(_mesh_from_bmesh(name + "_Helm", bm, col, mats["iron"]))
    else:  # archer wrapped scarf & swept hood cowl draping cleanly onto shoulders
        _loft_ellipses(
            bm,
            [
                (Vector((0, 0.015 * w, 1.48 * h)), 0.145 * w, 0.120 * w, 0.0),
                (Vector((0, 0.018 * w, 1.56 * h)), 0.112 * w, 0.120 * w, 0.0),
                (Vector((0, 0.032 * w, 1.67 * h)), 0.118 * w, 0.138 * w, 0.0),
                (Vector((0, 0.048 * w, 1.76 * h)), 0.100 * w, 0.128 * w, 0.0),
                (Vector((0, 0.105 * w, 1.80 * h)), 0.042 * w, 0.056 * w, 0.0),
            ],
            segments=16,
        )
        parts.append(_mesh_from_bmesh(name + "_Hood", bm, col, mats["fabric_olive"]))
    return parts


def build_enemy_scout(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None):
    name = "SM_Enemy_Scout"
    col = col or get_or_create_collection(name)
    h, w, bulk = 0.98, 0.98, 0.98
    parts = _build_body_parts(name, col, mats, "skin_enemy_scout", h=h, w=w, bulk=bulk, is_hero=False)
    parts += _build_enemy_base_gear(name, col, mats, h=h, w=w, bulk=bulk, cloth_key="fabric_enemy", heavy_armor=False)
    parts += _build_horned_headgear(name, col, mats, h=h, w=w, style="scout")
    parts.append(_build_curved_blade_in_right_hand(name, col, mats, h=h, w=w))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    arm = create_humanoid_armature(name, height_scale=h, width_scale=w, col=col)
    _bind_mesh_to_armature(lod0, arm)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.55, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [create_ucx_cylinder("UCX_Enemy_Scout", Vector((0, 0, 0.92 * h)), 0.32, 1.84 * h, 10, col)]
    return arm, [lod0, lod1, lod2], ucx


def build_enemy_brute(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None):
    name = "SM_Enemy_Brute"
    col = col or get_or_create_collection(name)
    h, w, bulk = 1.18, 1.18, 1.24
    parts = _build_body_parts(name, col, mats, "skin_enemy_brute", h=h, w=w, bulk=bulk, is_hero=False)
    parts += _build_enemy_base_gear(name, col, mats, h=h, w=w, bulk=bulk, cloth_key="fabric_enemy", heavy_armor=True)
    parts += _build_horned_headgear(name, col, mats, h=h, w=w, style="brute")
    parts += _build_gada_mace_in_right_hand(name, col, mats, h=h, w=w, bulk=bulk)

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    arm = create_humanoid_armature(name, height_scale=h, width_scale=w, col=col)
    _bind_mesh_to_armature(lod0, arm)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.52, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.28, col)
    ucx = [create_ucx_cylinder("UCX_Enemy_Brute", Vector((0, 0, 1.08 * h)), 0.48, 2.16 * h, 10, col)]
    return arm, [lod0, lod1, lod2], ucx


def build_enemy_archer(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None):
    name = "SM_Enemy_Archer"
    col = col or get_or_create_collection(name)
    h, w, bulk = 1.00, 0.96, 0.96
    parts = _build_body_parts(name, col, mats, "skin_enemy_archer", h=h, w=w, bulk=bulk, is_hero=False)
    parts += _build_enemy_base_gear(name, col, mats, h=h, w=w, bulk=bulk, cloth_key="fabric_olive", heavy_armor=False)
    parts += _build_horned_headgear(name, col, mats, h=h, w=w, style="archer")
    parts += _attach_back_quiver_and_strap(name, col, mats, h=h, w=w, bulk=bulk, fletch_key="fabric_enemy")
    parts.append(_build_bow_in_left_hand(name, col, mats, h=h, w=w, compact=True, wood_key="bark", trim_key="iron"))

    lod0 = join_meshes(parts, name, col)
    ground_objects_to_z([lod0], 0.0)
    arm = create_humanoid_armature(name, height_scale=h, width_scale=w, col=col)
    _bind_mesh_to_armature(lod0, arm)
    lod1 = create_lod_copy(lod0, name + "_LOD1", 0.55, col)
    lod2 = create_lod_copy(lod0, name + "_LOD2", 0.30, col)
    ucx = [create_ucx_cylinder("UCX_Enemy_Archer", Vector((0, 0, 0.94 * h)), 0.32, 1.88 * h, 10, col)]
    return arm, [lod0, lod1, lod2], ucx
