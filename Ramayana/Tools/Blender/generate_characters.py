"""
Character generators (v2 — stylized-realistic mobile pre-production) for Ramayana — The Divine Journey.

Builds respectful, expressive ancient Indian heroes & Rakshasa enemy archetypes sharing a 26-bone UE5 rig:
- SM_Hero_Rama (sculpted facial planes + 1024px painted noble face & Vaishnava tilak, lotus-crest jata-mukuta,
  beaded gold mala, cylindrical zari-bordered saffron dhoti, uttariya, articulated hands, paduka sandals,
  back quiver, Kodanda bow seated cleanly inside left hand)
- SM_NPC_Lakshmana (warm golden-wheat skin + painted face & tilak, ochre-cream zari-bordered dhoti with
  forest-green border, distinct compact bow/quiver variant)
- SM_Enemy_Scout (angular shoulder guard, fierce painted Rakshasa face, horned bronze circlet, curved blade)
- SM_Enemy_Brute (2.29m guardian, angular riveted layered plate pauldrons, lamellar cuirass, waist tassets,
  crested horned helm, fluted ribbed bronze gada mace)
- SM_Enemy_Archer (draped olive hood cowl, fierce painted face, quiver, darkwood recurve bow)

All meshes: shared 26-bone humanoid armature, <=4 bone influences/vert, z_min=0.000m,
monotonic LOD0/LOD1/LOD2, UCX_* collision, hero <= 30k tris / enemy <= 15k tris.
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
    create_ucx_cylinder,
    ensure_box_uv,
    get_or_create_collection,
    ground_objects_to_z,
    join_meshes,
    link_exclusively,
    set_smooth_shading,
)
from generate_props import _mesh_from_bmesh, _sweep_tube, build_kodanda_bow, build_quiver


# ---------------------------------------------------------------------------
# Anatomical Lofting & Dedicated UV Projection Helpers
# ---------------------------------------------------------------------------

def _loft_ellipses(
    bm: bmesh.types.BMesh,
    rings_spec: List[Tuple[Vector, float, float, float]],
    segments: int = 16,
    cap_bottom: bool = True,
    cap_top: bool = True,
) -> None:
    rings = []
    for center, rx, ry, fold_amp in rings_spec:
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            ca, sa = math.cos(ang), math.sin(ang)
            mod = 1.0 + fold_amp * math.sin(ang * 5.0)
            ring.append(bm.verts.new((center.x + ca * rx * mod, center.y + sa * ry * mod, center.z)))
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
            ring.append(bm.verts.new(p + side_x * (math.cos(ang) * rx) + side_y * (math.sin(ang) * ry)))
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


def _apply_planar_face_uv(obj: bpy.types.Object, h: float, w: float) -> None:
    """Map front-facing head vertices onto painted [0..1] face portrait UVs (facing -Y)."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    z_min, z_max = 1.545 * h, 1.785 * h
    half_x = 0.095 * w
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            u = 0.5 + (co.x / (2.0 * half_x))
            v = (co.z - z_min) / max(z_max - z_min, 1e-4)
            # Clamp rear-facing vertices to neutral cheek edge skin so face features never mirror on back
            if face.normal.y > 0.15:
                u, v = 0.08, 0.85
            else:
                u = max(0.02, min(0.98, u))
                v = max(0.02, min(0.98, v))
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def _apply_cylindrical_dhoti_uv(obj: bpy.types.Object, z_bot: float, z_top: float, repeats: float = 2.0) -> None:
    """Wrap cylindrical UVs around dhoti skirt so golden zari border hugs bottom hem (v=0..0.16)."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    span = max(z_top - z_bot, 1e-4)
    for face in bm.faces:
        us = []
        for loop in face.loops:
            co = loop.vert.co
            ang = math.atan2(co.y, co.x)
            u = ((ang + math.pi) / (2.0 * math.pi)) * repeats
            v = max(0.01, min(0.99, (co.z - z_bot) / span))
            us.append((loop, u, v))
        # Avoid seam wrap jump on faces straddling angle +/-pi
        u_vals = [t[1] for t in us]
        if max(u_vals) - min(u_vals) > repeats * 0.5:
            us = [(lp, u + repeats if u < repeats * 0.5 else u, v) for lp, u, v in us]
        for lp, u, v in us:
            lp[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


# ---------------------------------------------------------------------------
# Shared Humanoid Armature (26 Deform/Socket Bones)
# ---------------------------------------------------------------------------

def create_humanoid_armature(name: str, height_scale: float, width_scale: float, col: bpy.types.Collection) -> bpy.types.Object:
    arm_data = bpy.data.armatures.new(name + "_ArmatureData")
    arm_obj = bpy.data.objects.new(name + "_Armature", arm_data)
    link_exclusively(arm_obj, col)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    h, w = height_scale, width_scale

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
    add_bone("Quiver_Socket", (0.10 * w, 0.18 * w, 1.32 * h), (0.18 * w, 0.22 * w, 1.52 * h), "Spine_02")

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
    bones = [b for b in arm_obj.data.bones if b.name not in ("Root", "Head_Top")]
    bone_segs = []
    for b in bones:
        bh = arm_obj.matrix_world @ b.head_local
        bt = arm_obj.matrix_world @ b.tail_local
        vgroup = mesh_obj.vertex_groups.get(b.name) or mesh_obj.vertex_groups.new(name=b.name)
        bone_segs.append((b.name, bh, bt, vgroup))

    mesh_world = mesh_obj.matrix_world
    for v in mesh_obj.data.vertices:
        p = mesh_world @ v.co
        dists = []
        for bname, a, b, vg in bone_segs:
            ab = b - a
            l2 = ab.length_squared
            proj = a if l2 < 1e-8 else a + ab * max(0.0, min(1.0, (p - a).dot(ab) / l2))
            d = (p - proj).length
            if "Weapon_" in bname or "Quiver_" in bname:
                d *= 1.35
            dists.append((d, vg))
        dists.sort(key=lambda pair: pair[0])
        top = dists[:4]
        raw_w = [1.0 / ((d + 0.045) ** 2.6) for d, _ in top]
        total = sum(raw_w)
        if total > 1e-8:
            for (_, vg), weight in zip(top, raw_w):
                nw = weight / total
                if nw > 0.01:
                    vg.add([v.index], nw, "REPLACE")

    clamp_vertex_weights(mesh_obj, max_influences=4)
    mesh_obj.parent = arm_obj
    arm_mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object = arm_obj


# ---------------------------------------------------------------------------
# Sculpted Realistic Body, Face, Articulated Hands & Paduka Sandals
# ---------------------------------------------------------------------------

def _build_body_parts(
    name: str,
    col: bpy.types.Collection,
    mats: Dict[str, bpy.types.Material],
    skin_key: str,
    face_key: str,
    h: float = 1.0,
    w: float = 1.0,
    bulk: float = 1.0,
    with_sandals: bool = True,
) -> List[bpy.types.Object]:
    parts: List[bpy.types.Object] = []
    skin_mat = mats[skin_key]
    face_mat = mats[face_key]

    # Torso with sculpted athletic pec/waist/collarbone taper & overlapping neck
    bm_torso = bmesh.new()
    torso_rings = [
        (Vector((0, 0.0, 0.85 * h)), 0.145 * w * bulk, 0.106 * w * bulk, 0.0),
        (Vector((0, -0.005 * h, 0.96 * h)), 0.152 * w * bulk, 0.114 * w * bulk, 0.0),
        (Vector((0, 0.0, 1.08 * h)), 0.132 * w * bulk, 0.102 * w * bulk, 0.0),
        (Vector((0, -0.008 * h, 1.22 * h)), 0.162 * w * bulk, 0.122 * w * bulk, 0.0),
        (Vector((0, -0.015 * h, 1.34 * h)), 0.196 * w * bulk, 0.134 * w * bulk, 0.0),
        (Vector((0, -0.004 * h, 1.43 * h)), 0.192 * w * bulk, 0.114 * w * bulk, 0.0),
        (Vector((0, -0.004 * h, 1.48 * h)), 0.098 * w * bulk, 0.078 * w * bulk, 0.0),
        (Vector((0, -0.008 * h, 1.54 * h)), 0.064 * w * bulk, 0.064 * w * bulk, 0.0),
        (Vector((0, -0.012 * h, 1.61 * h)), 0.058 * w * bulk, 0.058 * w * bulk, 0.0),
    ]
    _loft_ellipses(bm_torso, torso_rings, segments=18)
    torso = _mesh_from_bmesh(name + "_Torso", bm_torso, col, skin_mat, smooth=True, auto_smooth=False)
    _add_subsurf(torso, 1)
    parts.append(torso)

    # Sculpted Head with subtle noble facial planes (brow ridge, cheekbones, chin, ears, sculpted nose)
    bm_head = bmesh.new()
    head_rings = [
        (Vector((0, -0.016 * h, 1.545 * h)), 0.048 * w, 0.056 * w, 0.0),
        (Vector((0, -0.032 * h, 1.584 * h)), 0.068 * w, 0.090 * w, 0.0),
        (Vector((0, -0.022 * h, 1.630 * h)), 0.084 * w, 0.102 * w, 0.0),
        (Vector((0, -0.012 * h, 1.682 * h)), 0.090 * w, 0.108 * w, 0.0),
        (Vector((0, -0.005 * h, 1.734 * h)), 0.083 * w, 0.099 * w, 0.0),
        (Vector((0, 0.004 * h, 1.772 * h)), 0.058 * w, 0.068 * w, 0.0),
        (Vector((0, 0.006 * h, 1.792 * h)), 0.020 * w, 0.024 * w, 0.0),
    ]
    _loft_ellipses(bm_head, head_rings, segments=20)
    # Subtle facial relief sculpting: brow ridge, cheeks, slightly sharper jawline
    for v in bm_head.verts:
        if v.co.y < -0.02 * w:
            if 1.68 * h < v.co.z < 1.715 * h and abs(v.co.x) < 0.065 * w:
                v.co.y -= 0.007 * w  # noble brow ridge
            elif 1.64 * h < v.co.z < 1.68 * h and 0.018 * w < abs(v.co.x) < 0.062 * w:
                v.co.y += 0.005 * w  # soft recessed eye socket plane
            elif 1.595 * h < v.co.z < 1.635 * h and 0.025 * w < abs(v.co.x) < 0.072 * w:
                v.co.y -= 0.006 * w  # cheekbone prominence
    # Sculpted nose bridge + tip + ears
    nose_pts = [
        Vector((0.0, -0.102 * w, 1.686 * h)),
        Vector((0.0, -0.118 * w, 1.652 * h)),
        Vector((0.0, -0.123 * w, 1.634 * h)),
        Vector((0.0, -0.104 * w, 1.622 * h)),
    ]
    _sweep_tube(bm_head, nose_pts, [0.009 * w, 0.011 * w, 0.014 * w, 0.011 * w], segments=8, scale_x=1.05, scale_y=0.92)
    for sgn in (-1.0, 1.0):
        bmesh.ops.create_uvsphere(
            bm_head, u_segments=8, v_segments=6, radius=0.018 * w,
            matrix=Matrix.Translation((0.090 * sgn * w, 0.0, 1.658 * h)) @ Matrix.Diagonal((0.44, 0.86, 1.38, 1.0)),
        )
    head_obj = _mesh_from_bmesh(name + "_Head", bm_head, col, face_mat, smooth=True, auto_smooth=False)
    _apply_planar_face_uv(head_obj, h, w)
    _add_subsurf(head_obj, 1)
    # Re-project clean face UVs after subsurf so painted eyes/lips/tilak stay razor sharp!
    _apply_planar_face_uv(head_obj, h, w)
    parts.append(head_obj)

    # Arms + ARTICULATED HANDS (palm + opposable thumb + curved 4-finger grip block!)
    bm_arms = bmesh.new()
    for sgn in (-1.0, 1.0):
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
            Vector((0.338 * sgn * w, -0.056 * w, 0.905 * h)),
            Vector((0.342 * sgn * w, -0.070 * w, 0.858 * h)),
        ]
        arm_rads = [
            (0.068 * w * bulk, 0.064 * w * bulk),
            (0.060 * w * bulk, 0.056 * w * bulk),
            (0.052 * w * bulk, 0.050 * w * bulk),
            (0.044 * w * bulk, 0.042 * w * bulk),
            (0.046 * w * bulk, 0.042 * w * bulk),
            (0.036 * w * bulk, 0.032 * w * bulk),
            (0.032 * w * bulk, 0.026 * w * bulk),
        ]
        _loft_limb(bm_arms, arm_pts, arm_rads, segments=12)

        # Seamless Articulated Hand: palm overlaps solidly up into wrist cuff & encloses finger roots!
        palm_c = Vector((0.342 * sgn * w, -0.072 * w, 0.832 * h))
        bmesh.ops.create_cube(
            bm_arms, size=1.0,
            matrix=Matrix.Translation(palm_c) @ Matrix.Diagonal((0.040 * w * bulk, 0.070 * w * bulk, 0.104 * h, 1.0)),
        )
        # Compact wrist-to-palm bridge loft so Subsurf never pinches a gap below cuff!
        bmesh.ops.create_uvsphere(
            bm_arms, u_segments=10, v_segments=8, radius=0.034 * w * bulk,
            matrix=Matrix.Translation((0.342 * sgn * w, -0.072 * w, 0.870 * h)) @ Matrix.Diagonal((0.78, 0.96, 1.20, 1.0)),
        )
        # Curved finger mass rooted cleanly inside lower palm (no separated beads!)
        for fi in range(4):
            fy = -0.094 * w + fi * 0.0145 * w
            f_pts = [
                Vector((0.342 * sgn * w, fy, 0.812 * h)),
                Vector((0.340 * sgn * w, fy - 0.005 * w, 0.782 * h)),
                Vector((0.330 * sgn * w, fy - 0.008 * w, 0.764 * h)),
            ]
            _sweep_tube(bm_arms, f_pts, [0.0115 * w, 0.010 * w, 0.008 * w], segments=6)
        # Opposable thumb rooted firmly inside palm side
        t_pts = [
            Vector((0.332 * sgn * w, -0.088 * w, 0.840 * h)),
            Vector((0.318 * sgn * w, -0.104 * w, 0.816 * h)),
            Vector((0.324 * sgn * w, -0.102 * w, 0.796 * h)),
        ]
        _sweep_tube(bm_arms, t_pts, [0.0125 * w, 0.011 * w, 0.0085 * w], segments=6)
    arms_obj = _mesh_from_bmesh(name + "_Arms", bm_arms, col, skin_mat, smooth=True, auto_smooth=False)
    _add_subsurf(arms_obj, 1)
    parts.append(arms_obj)

    # Legs + Sculpted Feet planted firmly at Z=0.018 (sole sits on sandal base at Z=0.000!)
    bm_legs = bmesh.new()
    bm_sandals = bmesh.new()
    foot_base_z = 0.018 * h if with_sandals else 0.0
    for sgn in (-1.0, 1.0):
        leg_pts = [
            Vector((0.095 * sgn * w, 0.0, 0.91 * h)),
            Vector((0.105 * sgn * w, -0.004 * w, 0.68 * h)),
            Vector((0.110 * sgn * w, 0.002 * w, 0.48 * h)),
            Vector((0.114 * sgn * w, 0.016 * w, 0.31 * h)),
            Vector((0.116 * sgn * w, 0.015 * w, 0.12 * h)),
            Vector((0.118 * sgn * w, 0.008 * w, foot_base_z + 0.042 * h)),
            Vector((0.118 * sgn * w, 0.005 * w, foot_base_z + 0.018 * h)),
        ]
        leg_rads = [
            (0.084 * w * bulk, 0.086 * w * bulk),
            (0.075 * w * bulk, 0.078 * w * bulk),
            (0.058 * w * bulk, 0.060 * w * bulk),
            (0.060 * w * bulk, 0.062 * w * bulk),
            (0.044 * w * bulk, 0.046 * w * bulk),
            (0.040 * w * bulk, 0.044 * w * bulk),
            (0.038 * w * bulk, 0.042 * w * bulk),
        ]
        _loft_limb(bm_legs, leg_pts, leg_rads, segments=12)

        # Flat sculpted anatomical foot (heel -> arch -> ball -> tapered toe box)
        foot_pts = [
            Vector((0.118 * sgn * w, 0.052 * w, foot_base_z + 0.026 * h)),
            Vector((0.118 * sgn * w, -0.015 * w, foot_base_z + 0.024 * h)),
            Vector((0.118 * sgn * w, -0.095 * w, foot_base_z + 0.020 * h)),
            Vector((0.118 * sgn * w, -0.158 * w, foot_base_z + 0.014 * h)),
        ]
        foot_rads = [
            (0.040 * w * bulk, 0.026 * h),
            (0.046 * w * bulk, 0.024 * h),
            (0.052 * w * bulk, 0.020 * h),
            (0.038 * w * bulk, 0.014 * h),
        ]
        _loft_limb(bm_legs, foot_pts, foot_rads, segments=12)

        if with_sandals:
            # Carved wooden/leather Paduka sandal sole plate flush at Z=0.000
            sole_c = Vector((0.118 * sgn * w, -0.052 * w, 0.009 * h))
            bmesh.ops.create_cube(
                bm_sandals, size=1.0,
                matrix=Matrix.Translation(sole_c) @ Matrix.Diagonal((0.106 * w * bulk, 0.242 * w * bulk, 0.018 * h, 1.0)),
            )
            # Cross instep strap + ankle strap holding sandal firmly
            _sweep_tube(
                bm_sandals,
                [
                    Vector((0.068 * sgn * w, -0.072 * w, 0.018 * h)),
                    Vector((0.118 * sgn * w, -0.078 * w, 0.056 * h)),
                    Vector((0.168 * sgn * w, -0.072 * w, 0.018 * h)),
                ],
                [0.011 * w, 0.011 * w, 0.011 * w], segments=6, scale_x=1.4, scale_y=0.5,
            )
            _sweep_tube(
                bm_sandals,
                [
                    Vector((0.118 * sgn * w - 0.044 * w, 0.014 * w, foot_base_z + 0.055 * h)),
                    Vector((0.118 * sgn * w, -0.036 * w, foot_base_z + 0.060 * h)),
                    Vector((0.118 * sgn * w + 0.044 * w, 0.014 * w, foot_base_z + 0.055 * h)),
                ],
                [0.009 * w, 0.009 * w, 0.009 * w], segments=6,
            )

    legs_obj = _mesh_from_bmesh(name + "_Legs", bm_legs, col, skin_mat, smooth=True, auto_smooth=False)
    _add_subsurf(legs_obj, 1)
    parts.append(legs_obj)
    if with_sandals:
        parts.append(_mesh_from_bmesh(name + "_Sandals", bm_sandals, col, mats["sandal_wood"], smooth=False))
    else:
        bm_sandals.free()

    return parts


def _build_jata_mukuta(name: str, col: bpy.types.Collection, mats: Dict[str, bpy.types.Material], h: float, w: float, ornate: bool = True) -> List[bpy.types.Object]:
    """Layered twisted jata-mukuta hair crown with full rear nape hair & lotus-crest gold circlet."""
    parts = []
    bm_hair = bmesh.new()
    cap_rings = [
        (Vector((0, 0.020 * w, 1.655 * h)), 0.094 * w, 0.112 * w, 0.0),
        (Vector((0, 0.012 * w, 1.710 * h)), 0.099 * w, 0.116 * w, 0.0),
        (Vector((0, 0.008 * w, 1.758 * h)), 0.090 * w, 0.105 * w, 0.0),
        (Vector((0, 0.012 * w, 1.792 * h)), 0.065 * w, 0.073 * w, 0.0),
    ]
    _loft_ellipses(bm_hair, cap_rings, segments=18)

    # Full rear cranium & nape hair mass reaching cleanly down to collar
    nape_rings = [
        (Vector((0, 0.072 * w, 1.500 * h)), 0.070 * w, 0.038 * w, 0.0),
        (Vector((0, 0.076 * w, 1.575 * h)), 0.084 * w, 0.050 * w, 0.0),
        (Vector((0, 0.068 * w, 1.650 * h)), 0.094 * w, 0.062 * w, 0.0),
        (Vector((0, 0.056 * w, 1.712 * h)), 0.090 * w, 0.060 * w, 0.0),
    ]
    _loft_ellipses(bm_hair, nape_rings, segments=16)

    # Coiled layered jata topknot tiers with twisted ridge profile
    knot_rings = [
        (Vector((0, 0.018 * w, 1.785 * h)), 0.058 * w, 0.060 * w, 0.08),
        (Vector((0, 0.020 * w, 1.825 * h)), 0.062 * w, 0.064 * w, 0.09),
        (Vector((0, 0.022 * w, 1.868 * h)), 0.050 * w, 0.052 * w, 0.08),
        (Vector((0, 0.024 * w, 1.908 * h)), 0.030 * w, 0.032 * w, 0.04),
    ]
    _loft_ellipses(bm_hair, knot_rings, segments=16)

    for sgn in (-1.0, 1.0):
        lock_pts = [
            Vector((0.085 * sgn * w, 0.040 * w, 1.69 * h)),
            Vector((0.090 * sgn * w, 0.058 * w, 1.58 * h)),
            Vector((0.078 * sgn * w, 0.064 * w, 1.49 * h)),
        ]
        _sweep_tube(bm_hair, lock_pts, [0.023 * w, 0.020 * w, 0.013 * w], segments=8)
    parts.append(_mesh_from_bmesh(name + "_JataHair", bm_hair, col, mats["hair_dark"], smooth=True, auto_smooth=False))

    # Gold brow circlet with central sculpted lotus-crest medallion!
    bm_band = bmesh.new()
    _loft_ellipses(
        bm_band,
        [
            (Vector((0, 0.005 * w, 1.714 * h)), 0.102 * w, 0.120 * w, 0.0),
            (Vector((0, 0.005 * w, 1.734 * h)), 0.100 * w, 0.118 * w, 0.0),
        ],
        segments=20, cap_bottom=False, cap_top=False,
    )
    if ornate:
        # Central lotus-petal teardrop crest above brow band
        bmesh.ops.create_uvsphere(
            bm_band, u_segments=10, v_segments=8, radius=0.024 * w,
            matrix=Matrix.Translation((0, -0.115 * w, 1.748 * h)) @ Matrix.Diagonal((0.92, 0.45, 1.55, 1.0)),
        )
        _loft_ellipses(
            bm_band,
            [
                (Vector((0, 0.018 * w, 1.786 * h)), 0.062 * w, 0.064 * w, 0.0),
                (Vector((0, 0.018 * w, 1.808 * h)), 0.065 * w, 0.067 * w, 0.0),
            ],
            segments=18, cap_bottom=False, cap_top=False,
        )
    parts.append(_mesh_from_bmesh(name + "_CrownBand", bm_band, col, mats["bronze"], smooth=True, auto_smooth=False))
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
    """Pleated zari-bordered dhoti (cylindrical UV wrap!) + waist sash + smooth uttariya shawl."""
    parts = []
    bm_dhoti = bmesh.new()
    z_bot, z_top = 0.275 * h, 1.00 * h
    dhoti_rings = [
        (Vector((0, 0.0, 0.99 * h)), 0.162 * w * bulk, 0.124 * w * bulk, 0.025),
        (Vector((0, 0.0, 0.90 * h)), 0.175 * w * bulk, 0.134 * w * bulk, 0.035),
        (Vector((0, 0.0, 0.74 * h)), 0.195 * w * bulk, 0.146 * w * bulk, 0.050),
        (Vector((0, 0.0, 0.56 * h)), 0.212 * w * bulk, 0.156 * w * bulk, 0.060),
        (Vector((0, 0.0, 0.40 * h)), 0.228 * w * bulk, 0.162 * w * bulk, 0.068),
        (Vector((0, 0.0, z_bot)), 0.238 * w * bulk, 0.168 * w * bulk, 0.072),
    ]
    _loft_ellipses(bm_dhoti, dhoti_rings, segments=26, cap_bottom=False, cap_top=True)

    # Central front vertical pleat drape
    pleat_pts = [
        Vector((0.0, -0.132 * w * bulk, 0.96 * h)),
        Vector((0.0, -0.164 * w * bulk, 0.72 * h)),
        Vector((0.0, -0.180 * w * bulk, 0.44 * h)),
        Vector((0.0, -0.184 * w * bulk, 0.255 * h)),
    ]
    _sweep_tube(bm_dhoti, pleat_pts, [0.044 * w, 0.054 * w, 0.060 * w, 0.052 * w], segments=10, scale_x=1.48, scale_y=0.45)

    dhoti_obj = _mesh_from_bmesh(name + "_Dhoti", bm_dhoti, col, mats[fabric_key], smooth=True, auto_smooth=False)
    _apply_cylindrical_dhoti_uv(dhoti_obj, z_bot=0.255 * h, z_top=z_top, repeats=2.0)
    parts.append(dhoti_obj)

    # Smooth curved uttariya shawl (separate trim/accent mesh tucked cleanly beneath quiver)
    bm_sash = bmesh.new()
    sash_pts = [
        Vector((0.115 * w * bulk, 0.105 * w * bulk, 1.430 * h)),
        Vector((0.120 * w * bulk, -0.020 * w * bulk, 1.450 * h)),
        Vector((0.108 * w * bulk, -0.134 * w * bulk, 1.380 * h)),
        Vector((0.020 * w * bulk, -0.152 * w * bulk, 1.240 * h)),
        Vector((-0.085 * w * bulk, -0.142 * w * bulk, 1.095 * h)),
        Vector((-0.172 * w * bulk, -0.060 * w * bulk, 0.985 * h)),
        Vector((-0.172 * w * bulk, 0.088 * w * bulk, 0.985 * h)),
        Vector((-0.055 * w * bulk, 0.126 * w * bulk, 1.155 * h)),
        Vector((0.065 * w * bulk, 0.124 * w * bulk, 1.340 * h)),
        Vector((0.115 * w * bulk, 0.105 * w * bulk, 1.430 * h)),
    ]
    _sweep_tube(bm_sash, sash_pts, [0.042 * w] * len(sash_pts), segments=10, cap_start=False, cap_end=False, scale_x=1.55, scale_y=0.30)
    parts.append(_mesh_from_bmesh(name + "_Uttariya", bm_sash, col, mats[fabric_key], smooth=True, auto_smooth=False))

    # Contrasting kamarbandh waist belt
    bm_trim = bmesh.new()
    _loft_ellipses(
        bm_trim,
        [
            (Vector((0, 0.0, 0.935 * h)), 0.179 * w * bulk, 0.139 * w * bulk, 0.0),
            (Vector((0, 0.0, 1.008 * h)), 0.171 * w * bulk, 0.131 * w * bulk, 0.0),
        ],
        segments=22, cap_bottom=False, cap_top=False,
    )
    parts.append(_mesh_from_bmesh(name + "_Belt", bm_trim, col, mats[trim_key], smooth=True, auto_smooth=False))
    return parts


def _build_ornaments(name: str, col: bpy.types.Collection, mats: Dict[str, bpy.types.Material], h: float, w: float, bulk: float = 1.0) -> bpy.types.Object:
    """Beaded gold/rudraksha chest mala necklace, armlets (keyura), and wide wrist bracers."""
    bm = bmesh.new()
    # 18 sculpted beads forming a graceful hanging chest mala clear of upper chest
    for i in range(18):
        ang = i * 2.0 * math.pi / 18.0
        bx = math.sin(ang) * 0.112 * w * bulk
        by = -math.cos(ang) * 0.162 * w * bulk if math.cos(ang) > 0 else -math.cos(ang) * 0.125 * w * bulk
        bz = 1.448 * h - 0.088 * h * max(0.0, math.cos(ang)) ** 1.2 + 0.032 * h * max(0.0, -math.cos(ang))
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.0115 * w, matrix=Matrix.Translation((bx, by, bz)))

    # Sculpted upper armlets & wide wrist bracers cleared cleanly outside skin
    for sgn in (-1.0, 1.0):
        _sweep_tube(
            bm,
            [Vector((0.244 * sgn * w, 0.016 * w, 1.275 * h)), Vector((0.254 * sgn * w, 0.018 * w, 1.242 * h))],
            [0.064 * w * bulk, 0.062 * w * bulk], segments=14,
        )
        _sweep_tube(
            bm,
            [Vector((0.326 * sgn * w, -0.036 * w, 0.962 * h)), Vector((0.338 * sgn * w, -0.056 * w, 0.892 * h))],
            [0.048 * w * bulk, 0.043 * w * bulk], segments=14,
        )
    return _mesh_from_bmesh(name + "_Ornaments", bm, col, mats["bronze"], smooth=True, auto_smooth=False)


def _attach_back_quiver_and_strap(
    name: str,
    col: bpy.types.Collection,
    mats: Dict[str, bpy.types.Material],
    h: float,
    w: float,
    bulk: float,
    fletch_key: str,
) -> List[bpy.types.Object]:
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
        Vector((0.06 * w, 0.170 * w * bulk, 1.41 * h)),
        Vector((0.125 * w, 0.0, 1.455 * h)),
        Vector((0.06 * w, -0.158 * w * bulk, 1.32 * h)),
        Vector((-0.05 * w, -0.154 * w * bulk, 1.15 * h)),
        Vector((-0.168 * w * bulk, 0.0, 1.03 * h)),
        Vector((-0.04 * w, 0.168 * w * bulk, 1.04 * h)),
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
    b_lod0, b_lods, b_ucx = build_kodanda_bow(mats, name=name + "_BowTmp", col=col, compact=compact, wood_mat_key=wood_key, trim_mat_key=trim_key)
    for extra in b_lods[1:] + b_ucx:
        bpy.data.objects.remove(extra, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    b_lod0.select_set(True)
    bpy.context.view_layer.objects.active = b_lod0
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    scale = 0.86 if compact else 1.0
    grip_local = Vector((0.0, 0.04 * scale, 0.78 * scale))
    for v in b_lod0.data.vertices:
        v.co -= grip_local
    b_lod0.data.update()

    # Exact grip inside articulated left hand palm!
    hand_center = Vector((0.342 * w, -0.075 * w, 0.818 * h))
    b_lod0.rotation_euler = Euler((math.radians(6), math.radians(-4), math.radians(10)))
    b_lod0.location = hand_center
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return b_lod0


# ---------------------------------------------------------------------------
# Enemy Armor (Angular Riveted Pauldrons, Lamellar Plates, Waist Tassets!)
# ---------------------------------------------------------------------------

def _build_angular_pauldron(bm: bmesh.types.BMesh, side_sgn: float, shoulder_pos: Vector, scale: float) -> None:
    """Build layered angular riveted plate pauldron (zero beach-ball spheres!)."""
    for layer_idx in range(3):
        z_off = -layer_idx * 0.055 * scale
        x_off = side_sgn * (0.015 + layer_idx * 0.022) * scale
        tilt = side_sgn * math.radians(24 + layer_idx * 16)
        w_p = (0.145 + layer_idx * 0.014) * scale
        d_p = (0.195 - layer_idx * 0.018) * scale
        mat = (
            Matrix.Translation(shoulder_pos + Vector((x_off, 0.0, z_off)))
            @ Euler((0.0, tilt, 0.0)).to_matrix().to_4x4()
            @ Matrix.Diagonal((w_p, d_p, 0.032 * scale, 1.0))
        )
        bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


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
    bm_cloth = bmesh.new()
    _loft_ellipses(
        bm_cloth,
        [
            (Vector((0, 0, 0.98 * h)), 0.160 * w * bulk, 0.120 * w * bulk, 0.025),
            (Vector((0, 0, 0.86 * h)), 0.176 * w * bulk, 0.132 * w * bulk, 0.045),
            (Vector((0, 0, 0.65 * h)), 0.194 * w * bulk, 0.144 * w * bulk, 0.065),
            (Vector((0, 0, 0.52 * h)), 0.205 * w * bulk, 0.150 * w * bulk, 0.075),
        ],
        segments=20, cap_bottom=False, cap_top=True,
    )
    parts.append(_mesh_from_bmesh(name + "_Cloth", bm_cloth, col, mats[cloth_key], smooth=True, auto_smooth=False))

    bm_armor = bmesh.new()
    # Heavy segmented belt
    _loft_ellipses(
        bm_armor,
        [
            (Vector((0, 0, 0.92 * h)), 0.180 * w * bulk, 0.136 * w * bulk, 0.0),
            (Vector((0, 0, 1.00 * h)), 0.168 * w * bulk, 0.128 * w * bulk, 0.0),
        ],
        segments=18, cap_bottom=False, cap_top=False,
    )
    if heavy_armor:
        # Angular layered riveted pauldrons!
        for sgn in (-1.0, 1.0):
            _build_angular_pauldron(bm_armor, sgn, Vector((0.205 * sgn * w * bulk, 0.0, 1.43 * h)), scale=w * bulk)
        # Tightly interlocking shingled lamellar chest cuirass (zero exposed torso gaps!) + inner backing plate
        _loft_ellipses(
            bm_armor,
            [
                (Vector((0, -0.01 * w, 1.15 * h)), 0.168 * w * bulk, 0.130 * w * bulk, 0.0),
                (Vector((0, -0.01 * w, 1.44 * h)), 0.198 * w * bulk, 0.138 * w * bulk, 0.0),
            ],
            segments=14, cap_bottom=True, cap_top=True,
        )
        for t_idx in range(4):
            zc = 1.155 * h + t_idx * 0.068 * h
            rx = (0.178 + t_idx * 0.010) * w * bulk
            ry = (0.139 + t_idx * 0.006) * w * bulk
            _loft_ellipses(
                bm_armor,
                [
                    (Vector((0, -0.01 * w, zc)), rx * 1.04, ry * 1.03, 0.0),
                    (Vector((0, -0.01 * w, zc + 0.088 * h)), rx, ry, 0.0),
                ],
                segments=14, cap_bottom=False, cap_top=False,
            )
        # Angular waist tasset plates
        for sgn in (-1.0, 1.0):
            mat_t = (
                Matrix.Translation((0.18 * sgn * w * bulk, -0.03 * w, 0.80 * h))
                @ Euler((0.0, sgn * math.radians(-10), 0.0)).to_matrix().to_4x4()
                @ Matrix.Diagonal((0.032 * w, 0.16 * w, 0.24 * h, 1.0))
            )
            bmesh.ops.create_cube(bm_armor, size=1.0, matrix=mat_t)
    else:
        # Agile diagonal strap cleared cleanly outside chest/back
        _sweep_tube(
            bm_armor,
            [
                Vector((0.12 * w, 0.148 * w * bulk, 1.39 * h)),
                Vector((0.12 * w, -0.02 * w, 1.45 * h)),
                Vector((0.08 * w, -0.156 * w * bulk, 1.34 * h)),
                Vector((-0.02 * w, -0.158 * w * bulk, 1.20 * h)),
                Vector((-0.12 * w, -0.138 * w * bulk, 1.07 * h)),
                Vector((-0.174 * w * bulk, 0.0, 0.99 * h)),
            ],
            [0.019 * w] * 6, segments=8, scale_x=1.5, scale_y=0.40,
        )
        # Single sculpted angled shoulder guard on Scout left side
        if "Scout" in name:
            _build_angular_pauldron(bm_armor, 1.0, Vector((0.19 * w, 0.0, 1.42 * h)), scale=0.72 * w)
    parts.append(_mesh_from_bmesh(name + "_Armor", bm_armor, col, mats["iron" if heavy_armor else "bronze"], smooth=False))
    return parts


def _build_curved_blade_in_right_hand(name: str, col: bpy.types.Collection, mats: Dict[str, bpy.types.Material], h: float, w: float) -> bpy.types.Object:
    bm = bmesh.new()
    hx, hy, hz = -0.342 * w, -0.075 * w, 0.818 * h
    _sweep_tube(bm, [Vector((hx, hy + 0.06, hz)), Vector((hx, hy - 0.08, hz))], [0.018, 0.018], segments=8)
    b_pts = [
        Vector((hx, hy - 0.09, hz)),
        Vector((hx, hy - 0.24, hz + 0.02)),
        Vector((hx, hy - 0.42, hz + 0.06)),
        Vector((hx, hy - 0.56, hz + 0.13)),
    ]
    _sweep_tube(bm, b_pts, [0.024, 0.032, 0.028, 0.005], segments=6, scale_x=0.25, scale_y=1.2)
    return _mesh_from_bmesh(name + "_Blade", bm, col, mats["iron"], smooth=False)


def _build_gada_mace_in_right_hand(name: str, col: bpy.types.Collection, mats: Dict[str, bpy.types.Material], h: float, w: float, bulk: float) -> List[bpy.types.Object]:
    """Traditional vertically-ribbed pear-shaped Gada mace in aged cast bronze (no mirror blowout!)."""
    hx, hy, hz = -0.342 * w * bulk, -0.075 * w, 0.818 * h
    axis = Vector((0.0, -0.92, 0.36)).normalized()
    bm_shaft = bmesh.new()
    _sweep_tube(bm_shaft, [Vector((hx, hy, hz)) - axis * 0.18, Vector((hx, hy, hz)) + axis * 0.72], [0.026, 0.036], segments=10)
    shaft = _mesh_from_bmesh(name + "_MaceShaft", bm_shaft, col, mats["iron"])

    bm_head = bmesh.new()
    head_c = Vector((hx, hy, hz)) + axis * 0.84
    rot_q = axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    # Sculpted fluted pear-shaped core (smoothly lathed vertical profile with 8 crisp rib ridges)
    segs = 16
    rings_rz = [
        (0.042, -0.17),
        (0.118, -0.10),
        (0.156, -0.01),
        (0.148, 0.08),
        (0.105, 0.15),
        (0.048, 0.19),
    ]
    rings = []
    for rad, z_l in rings_rz:
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            flute = 1.0 + 0.13 * (1.0 if s % 2 == 0 else -0.6)
            lp = Vector((math.cos(ang) * rad * flute, math.sin(ang) * rad * flute, z_l))
            ring.append(bm_head.verts.new(head_c + (rot_q @ lp)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm_head.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bm_head.faces.new(list(reversed(rings[0])))
    bm_head.faces.new(rings[-1])
    # Base collar ferrule + tapered finial spike
    bmesh.ops.create_cone(
        bm_head, cap_ends=True, cap_tris=False, segments=12,
        radius1=0.056, radius2=0.044, depth=0.05,
        matrix=Matrix.Translation(head_c - axis * 0.185) @ rot_q,
    )
    bmesh.ops.create_cone(
        bm_head, cap_ends=True, cap_tris=False, segments=10,
        radius1=0.046, radius2=0.008, depth=0.12,
        matrix=Matrix.Translation(head_c + axis * 0.24) @ rot_q,
    )
    head = _mesh_from_bmesh(name + "_MaceHead", bm_head, col, mats["bronze_aged"], smooth=False)
    return [shaft, head]


def _build_horned_headgear(name: str, col: bpy.types.Collection, mats: Dict[str, bpy.types.Material], h: float, w: float, style: str = "scout") -> List[bpy.types.Object]:
    parts = []
    bm = bmesh.new()
    if style == "scout":
        _loft_ellipses(
            bm,
            [
                (Vector((0, 0.0, 1.70 * h)), 0.096 * w, 0.112 * w, 0.0),
                (Vector((0, 0.0, 1.745 * h)), 0.098 * w, 0.114 * w, 0.0),
            ],
            segments=16, cap_bottom=False, cap_top=False,
        )
        for sgn in (-1.0, 1.0):
            pts = [
                Vector((0.088 * sgn * w, -0.04 * w, 1.73 * h)),
                Vector((0.128 * sgn * w, -0.06 * w, 1.79 * h)),
                Vector((0.112 * sgn * w, -0.04 * w, 1.85 * h)),
            ]
            _sweep_tube(bm, pts, [0.020 * w, 0.013 * w, 0.004 * w], segments=8)
        parts.append(_mesh_from_bmesh(name + "_Headgear", bm, col, mats["bronze"], smooth=True, auto_smooth=False))
    elif style == "brute":
        _loft_ellipses(
            bm,
            [
                (Vector((0, 0.0, 1.69 * h)), 0.104 * w, 0.118 * w, 0.0),
                (Vector((0, 0.0, 1.77 * h)), 0.108 * w, 0.122 * w, 0.0),
                (Vector((0, 0.0, 1.84 * h)), 0.064 * w, 0.074 * w, 0.0),
                (Vector((0, 0.0, 1.92 * h)), 0.018 * w, 0.020 * w, 0.0),
            ],
            segments=12,
        )
        # Central angular crest ridge along helm crown
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation((0, 0.0, 1.84 * h)) @ Matrix.Diagonal((0.024 * w, 0.18 * w, 0.11 * h, 1.0)),
        )
        for sgn in (-1.0, 1.0):
            pts = [
                Vector((0.100 * sgn * w, -0.01 * w, 1.75 * h)),
                Vector((0.180 * sgn * w, -0.03 * w, 1.80 * h)),
                Vector((0.200 * sgn * w, -0.04 * w, 1.90 * h)),
            ]
            _sweep_tube(bm, pts, [0.026 * w, 0.017 * w, 0.004 * w], segments=8)
        parts.append(_mesh_from_bmesh(name + "_Helm", bm, col, mats["iron"], smooth=False))
    else:
        _loft_ellipses(
            bm,
            [
                (Vector((0, 0.015 * w, 1.48 * h)), 0.146 * w, 0.122 * w, 0.0),
                (Vector((0, 0.018 * w, 1.56 * h)), 0.114 * w, 0.122 * w, 0.0),
                (Vector((0, 0.032 * w, 1.67 * h)), 0.120 * w, 0.140 * w, 0.0),
                (Vector((0, 0.048 * w, 1.76 * h)), 0.102 * w, 0.130 * w, 0.0),
                (Vector((0, 0.108 * w, 1.80 * h)), 0.044 * w, 0.058 * w, 0.0),
            ],
            segments=16,
        )
        parts.append(_mesh_from_bmesh(name + "_Hood", bm, col, mats["fabric_olive"], smooth=True, auto_smooth=False))
    return parts


# ---------------------------------------------------------------------------
# Public Character Builders
# ---------------------------------------------------------------------------

def build_hero_rama(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None):
    name = "SM_Hero_Rama"
    col = col or get_or_create_collection(name)
    h, w, bulk = 1.02, 1.02, 1.04
    parts = _build_body_parts(name, col, mats, "skin_rama", "face_rama", h=h, w=w, bulk=bulk, with_sandals=True)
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
    parts = _build_body_parts(name, col, mats, "skin_lakshmana", "face_lakshmana", h=h, w=w, bulk=bulk, with_sandals=True)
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


def build_enemy_scout(mats: Dict[str, bpy.types.Material], col: Optional[bpy.types.Collection] = None):
    name = "SM_Enemy_Scout"
    col = col or get_or_create_collection(name)
    h, w, bulk = 0.98, 0.98, 0.98
    parts = _build_body_parts(name, col, mats, "skin_enemy_scout", "face_enemy", h=h, w=w, bulk=bulk, with_sandals=True)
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
    parts = _build_body_parts(name, col, mats, "skin_enemy_brute", "face_enemy", h=h, w=w, bulk=bulk, with_sandals=True)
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
    parts = _build_body_parts(name, col, mats, "skin_enemy_archer", "face_enemy", h=h, w=w, bulk=bulk, with_sandals=True)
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
