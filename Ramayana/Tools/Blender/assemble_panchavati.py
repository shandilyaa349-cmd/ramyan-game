"""
Panchavati Vertical Slice World Assembler (500m x 500m).

Assembles `Panchavati_VerticalSlice.blend` and exports `Panchavati_VerticalSlice.glb`:
- True 500x500 m terrain heightmap (160x160 grid) with rolling hills & carved winding
  Godavari-inspired river bed
- Jade river water plane nestled cleanly in the riverbed channel
- Northern river bend waterfall drop (`SM_Env_WaterfallCliff`)
- Ancient carved stone pathway slabs connecting all 5 vertical-slice zones:
  1. Start Spawn (-34, -76)
  2. Hermitage Camp (0, -20) — HermitageHut, Rama, Lakshmana, clay pots, diyas
  3. Exploration Shrine (44, 6) — StoneGate, carved shrine dais & diya
  4. Enemy Clearing (20, 62) — Scout, Brute, Archer, mossy boulder framing
  5. Quest Completion Altar (-20, 88) — StoneGate, sacred dais, diya ring
- Grounded Banyan & Sal trees + River rocks sampled from exact `terrain_height(x, y)`
- Warm golden-hour sun lighting & atmospheric morning sky background
- 3 cameras: `CAM_Establishing`, `CAM_ThirdPerson_Gameplay`, `CAM_Aerial_Overview`
"""

import math
import os
import random
from typing import Dict, List, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from common_utils import (
    assign_material,
    ensure_box_uv,
    export_objects_glb,
    get_or_create_collection,
    link_exclusively,
    save_blend,
    set_smooth_shading,
    world_bbox,
)


# ---------------------------------------------------------------------------
# Deterministic River & Terrain Height Model
# ---------------------------------------------------------------------------

def river_center_x(y: float) -> float:
    """Winding Godavari-inspired river X coordinate as a function of Y."""
    return 32.0 * math.sin(y * 0.019 + 0.35) - 18.0 + 0.08 * y


def river_half_width(y: float) -> float:
    """River channel half-width in meters (wider near waterfall plunge pool & clearing)."""
    base = 9.5 + 2.2 * math.sin(y * 0.031)
    # Widen into plunge pool near the waterfall around y = 108..122
    plunge = 8.5 * math.exp(-((y - 110.0) / 16.0) ** 2)
    return base + plunge


def terrain_height(x: float, y: float) -> float:
    """
    Deterministic height function over [-250, 250] x [-250, 250] meters.
    Water surface rests at WATER_LEVEL = 0.0m; valley floor stays around +1.2..+2.8m.
    """
    # Rolling gentle hill base
    h = (
        1.9
        + 1.3 * math.sin(x * 0.018) * math.cos(y * 0.017)
        + 0.7 * math.sin(x * 0.043 + y * 0.031)
    )
    # Surrounding forested valley ridges rising smoothly toward edges (amphitheater framing)
    dist_center = math.sqrt((x * 0.92) ** 2 + (y * 0.85) ** 2)
    if dist_center > 95.0:
        ridge_t = min(1.0, (dist_center - 95.0) / 145.0)
        h += (ridge_t ** 1.65) * 26.0 * (0.75 + 0.35 * math.sin(math.atan2(y, x) * 4.0 + 0.6))

    # Elevated northern ridge behind waterfall cliff (y > 118)
    if y > 112.0:
        cliff_t = min(1.0, (y - 112.0) / 18.0)
        h += (cliff_t ** 1.35) * 12.5

    # Flatten key gameplay zones gently so architecture & combat spaces read cleanly
    zones = [
        (-34.0, -76.0, 14.0, 2.2),   # Start Spawn
        (0.0, -20.0, 20.0, 2.4),     # Hermitage Camp
        (44.0, 6.0, 14.0, 2.8),      # Exploration Shrine
        (20.0, 62.0, 18.0, 2.5),     # Enemy Clearing
        (-20.0, 88.0, 14.0, 3.6),    # Quest Completion Altar (slightly elevated dais overlooking valley!)
    ]
    for zx, zy, zr, zh in zones:
        d = math.sqrt((x - zx) ** 2 + (y - zy) ** 2)
        if d < zr * 1.65:
            t = max(0.0, min(1.0, 1.0 - max(0.0, d - zr * 0.65) / zr))
            smooth = t * t * (3.0 - 2.0 * t)
            h = h * (1.0 - smooth) + zh * smooth

    # Carve winding river channel below WATER_LEVEL = 0.0
    rcx = river_center_x(y)
    rw = river_half_width(y)
    dr = abs(x - rcx)
    if dr < rw * 1.85 and y < 126.0:
        u = max(0.0, min(1.0, dr / (rw * 1.85)))
        if dr < rw:
            bed_t = dr / max(rw, 1e-4)
            bed_z = -2.2 * (1.0 - bed_t * bed_t) - 0.35
            h = min(h, bed_z)
        else:
            bank_t = (dr - rw) / (rw * 0.85)
            bank_s = bank_t * bank_t * (3.0 - 2.0 * bank_t)
            h = (-0.25) * (1.0 - bank_s) + h * bank_s

    return h


WATER_LEVEL = 0.0


# ---------------------------------------------------------------------------
# Pathway Waypoints (Start -> Hermitage -> Shrine -> Enemy Clearing -> Altar)
# ---------------------------------------------------------------------------

def pathway_points() -> List[Tuple[float, float]]:
    return [
        (-34.0, -76.0),
        (-26.0, -60.0),
        (-16.0, -44.0),
        (-6.0, -30.0),
        (0.0, -24.0),
        (12.0, -16.0),
        (26.0, -6.0),
        (44.0, 6.0),
        (36.0, 24.0),
        (28.0, 44.0),
        (20.0, 62.0),
        (6.0, 72.0),
        (-8.0, 80.0),
        (-20.0, 88.0),
    ]


def _dist_to_pathway(x: float, y: float, pts: List[Tuple[float, float]]) -> float:
    best = float("inf")
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 < 1e-6 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / l2))
        px, py = ax + t * dx, ay + t * dy
        d = math.sqrt((x - px) ** 2 + (y - py) ** 2)
        if d < best:
            best = d
    return best


def _instance_mesh(src_obj: bpy.types.Object, name: str, location: Vector, rot_z: float, scale: float, col: bpy.types.Collection) -> bpy.types.Object:
    inst = bpy.data.objects.new(name, src_obj.data)
    inst.location = location
    inst.rotation_euler = Euler((0.0, 0.0, rot_z))
    inst.scale = (scale, scale, scale)
    link_exclusively(inst, col)
    return inst


def _build_stone_dais_and_altar(name: str, pos_xy: Tuple[float, float], mats: Dict[str, bpy.types.Material], diya_obj: bpy.types.Object, col: bpy.types.Collection, with_altar: bool = True):
    x, y = pos_xy
    z = terrain_height(x, y)
    bm = bmesh.new()
    # Stepped circular/octagonal sacred stone dais
    for r, h_step, z_off in ((4.2, 0.34, 0.14), (3.1, 0.30, 0.42)):
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=8, radius1=r, radius2=r * 0.96, depth=h_step,
            matrix=Matrix.Translation((0, 0, z_off)),
        )
    if with_altar:
        # Carved central shrine/altar pedestal
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 1.15)) @ Matrix.Diagonal((1.4, 1.4, 1.15, 1.0)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 1.80)) @ Matrix.Diagonal((1.75, 1.75, 0.22, 1.0)))
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector((x, y, z - 0.12))
    link_exclusively(obj, col)
    assign_material(obj, mats["stone"])
    ensure_box_uv(obj, scale=0.6)
    set_smooth_shading(obj, False)

    # Ring of glowing terracotta diyas seated flush on dais steps
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        dx = x + math.cos(ang) * 2.55
        dy = y + math.sin(ang) * 2.55
        _instance_mesh(diya_obj, f"{name}_Diya_{k}", Vector((dx, dy, z + 0.45)), ang, 1.6, col)


def _setup_world_and_lighting(col: bpy.types.Collection) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Panchavati_GoldenMorning")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (450, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (200, 0)
    bg.inputs["Strength"].default_value = 0.95

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-550, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-350, 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-100, 0)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.94, 0.72, 0.44, 1.0)  # glowing warm golden mist horizon
    mid = ramp.color_ramp.elements.new(0.18)
    mid.color = (0.86, 0.76, 0.58, 1.0)
    ramp.color_ramp.elements[-1].position = 0.56
    ramp.color_ramp.elements[-1].color = (0.28, 0.48, 0.72, 1.0)  # crisp morning azure zenith
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Dramatic low golden-hour morning Sun light (~19 deg elevation -> long sculpted shadows!)
    sun_data = bpy.data.lights.new("SUN_GoldenMorning", type="SUN")
    sun_data.energy = 4.6
    sun_data.color = (1.0, 0.81, 0.54)
    sun_data.angle = math.radians(1.8)
    sun_obj = bpy.data.objects.new("SUN_GoldenMorning", sun_data)
    sun_obj.rotation_euler = Euler((math.radians(71), math.radians(8), math.radians(-44)))
    link_exclusively(sun_obj, col)

    # Cool blue-jade sky fill bounce opposite the sun
    fill_data = bpy.data.lights.new("SUN_CoolFill", type="SUN")
    fill_data.energy = 0.85
    fill_data.color = (0.68, 0.82, 0.98)
    fill_obj = bpy.data.objects.new("SUN_CoolFill", fill_data)
    fill_obj.rotation_euler = Euler((math.radians(48), 0.0, math.radians(136)))
    link_exclusively(fill_obj, col)

    # Subtle golden morning valley mist via Cycles Mist Pass + compositor mix (fast, zero noisy volumetrics!)
    scene.view_layers[0].use_pass_mist = True
    world.mist_settings.use_mist = True
    world.mist_settings.start = 52.0
    world.mist_settings.depth = 380.0
    world.mist_settings.falloff = "QUADRATIC"

    scene.use_nodes = True
    cnt = scene.node_tree
    cnt.nodes.clear()
    rl = cnt.nodes.new("CompositorNodeRLayers")
    rl.location = (-320, 0)
    mix = cnt.nodes.new("CompositorNodeMixRGB")
    mix.blend_type = "MIX"
    mix.location = (60, 0)
    mix.inputs[2].default_value = (0.90, 0.78, 0.58, 1.0)
    math_n = cnt.nodes.new("CompositorNodeMath")
    math_n.operation = "MULTIPLY"
    math_n.location = (-130, -160)
    math_n.inputs[1].default_value = 0.28
    comp = cnt.nodes.new("CompositorNodeComposite")
    comp.location = (300, 0)
    cnt.links.new(rl.outputs["Mist"], math_n.inputs[0])
    cnt.links.new(math_n.outputs["Value"], mix.inputs["Fac"])
    cnt.links.new(rl.outputs["Image"], mix.inputs[1])
    cnt.links.new(mix.outputs["Image"], comp.inputs["Image"])


def _create_look_at_camera(name: str, loc: Tuple[float, float, float], target: Tuple[float, float, float], lens: float, col: bpy.types.Collection) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name + "_Data")
    cam_data.lens = lens
    cam_data.clip_start = 0.2
    cam_data.clip_end = 1000.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    link_exclusively(cam_obj, col)
    return cam_obj


# ---------------------------------------------------------------------------
# Main Panchavati Assembly
# ---------------------------------------------------------------------------

def assemble_panchavati_scene(
    asset_library: Dict[str, bpy.types.Object],
    mats: Dict[str, bpy.types.Material],
    blend_path: str,
    glb_path: str,
) -> Dict:
    """
    Assemble the complete 500x500m Panchavati Vertical Slice inside the current scene
    (using pre-built LOD0 meshes passed via `asset_library`).
    """
    scene = bpy.context.scene
    col_env = get_or_create_collection("Panchavati_Environment")
    col_arch = get_or_create_collection("Panchavati_Architecture")
    col_chars = get_or_create_collection("Panchavati_Characters")
    col_props = get_or_create_collection("Panchavati_Props")
    col_cams = get_or_create_collection("Panchavati_Cameras")

    # 1. Build 500x500m terrain heightmap (140x140 quads => 39,200 tris)
    grid_n = 140
    half_ext = 250.0
    bm_terr = bmesh.new()
    verts = []
    for iy in range(grid_n + 1):
        y = -half_ext + (iy / grid_n) * (2.0 * half_ext)
        row = []
        for ix in range(grid_n + 1):
            x = -half_ext + (ix / grid_n) * (2.0 * half_ext)
            z = terrain_height(x, y)
            row.append(bm_terr.verts.new((x, y, z)))
        verts.append(row)
    for iy in range(grid_n):
        for ix in range(grid_n):
            bm_terr.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
    mesh_terr = bpy.data.meshes.new("SM_Terrain_Panchavati_Mesh")
    bm_terr.normal_update()
    bm_terr.to_mesh(mesh_terr)
    bm_terr.free()
    terr_obj = bpy.data.objects.new("SM_Terrain_Panchavati", mesh_terr)
    link_exclusively(terr_obj, col_env)
    assign_material(terr_obj, mats["forest_ground"])
    # Clean planar UVs mapped across 500m
    uv_layer = mesh_terr.uv_layers.new(name="UVMap")
    for poly in mesh_terr.polygons:
        for li in poly.loop_indices:
            v = mesh_terr.vertices[mesh_terr.loops[li].vertex_index].co
            uv_layer.data[li].uv = ((v.x + half_ext) / (2.0 * half_ext), (v.y + half_ext) / (2.0 * half_ext))
    set_smooth_shading(terr_obj, True)

    # 2. River water surface plane (confined to valley y <= 118)
    bm_water = bmesh.new()
    bmesh.ops.create_grid(bm_water, x_segments=32, y_segments=48, size=1.0)
    for v in bm_water.verts:
        v.co.x *= 120.0
        v.co.y = (v.co.y * 0.5 + 0.5) * 320.0 - 200.0
        v.co.z = WATER_LEVEL
    mesh_water = bpy.data.meshes.new("SM_Water_Godavari_Mesh")
    bm_water.to_mesh(mesh_water)
    bm_water.free()
    water_obj = bpy.data.objects.new("SM_Water_Godavari", mesh_water)
    link_exclusively(water_obj, col_env)
    assign_material(water_obj, mats["water"])
    ensure_box_uv(water_obj, scale=0.04)
    set_smooth_shading(water_obj, True)

    # 3. Ancient carved stone pathway slabs on dry ground + REAL grounded timber-and-stone footbridge over river!
    pts = pathway_points()
    bm_path = bmesh.new()
    bm_bridge = bmesh.new()
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        seg_len = math.sqrt((bx - ax) ** 2 + (by - ay) ** 2)
        steps = max(2, int(seg_len / 2.2))
        yaw = math.atan2(by - ay, bx - ax)
        for s in range(steps):
            t = s / steps
            px = ax + (bx - ax) * t
            py = ay + (by - ay) * t
            th = terrain_height(px, py)
            rot_m = Euler((0.0, 0.0, yaw)).to_matrix().to_4x4()
            if th < WATER_LEVEL + 0.12:
                # Over river: sturdy arched timber-plank footbridge + side guard rails + stone piers into riverbed!
                deck_z = WATER_LEVEL + 0.65
                bmesh.ops.create_cube(
                    bm_bridge, size=1.0,
                    matrix=Matrix.Translation((px, py, deck_z)) @ rot_m @ Matrix.Diagonal((2.35, 2.75, 0.24, 1.0)),
                )
                # Twin timber side railing posts & top rails
                for side_sgn in (-1.0, 1.0):
                    off = rot_m @ Vector((0.0, side_sgn * 1.24, 0.0))
                    bmesh.ops.create_cube(
                        bm_bridge, size=1.0,
                        matrix=Matrix.Translation((px + off.x, py + off.y, deck_z + 0.55)) @ rot_m @ Matrix.Diagonal((0.18, 0.18, 1.05, 1.0)),
                    )
                    bmesh.ops.create_cube(
                        bm_bridge, size=1.0,
                        matrix=Matrix.Translation((px + off.x, py + off.y, deck_z + 0.96)) @ rot_m @ Matrix.Diagonal((2.40, 0.14, 0.14, 1.0)),
                    )
                # Grounded stone support piers extending down below riverbed (every other slab)
                if s % 2 == 0:
                    pier_bot = th - 0.55
                    pier_h = max(0.8, (deck_z - 0.05) - pier_bot)
                    for side_sgn in (-1.0, 1.0):
                        off = rot_m @ Vector((0.0, side_sgn * 1.02, 0.0))
                        bmesh.ops.create_cube(
                            bm_path, size=1.0,
                            matrix=Matrix.Translation((px + off.x, py + off.y, pier_bot + pier_h * 0.5)) @ rot_m @ Matrix.Diagonal((0.68, 0.68, pier_h, 1.0)),
                        )
            else:
                pz = th + 0.06
                slab_w = 2.4 + 0.4 * math.sin(i * 3.1 + s)
                mat = (
                    Matrix.Translation((px, py, pz))
                    @ Euler((0.0, 0.0, yaw + 0.08 * math.sin(s * 2.1))).to_matrix().to_4x4()
                    @ Matrix.Diagonal((1.75, slab_w, 0.26, 1.0))
                )
                bmesh.ops.create_cube(bm_path, size=1.0, matrix=mat)
    mesh_path = bpy.data.meshes.new("SM_Path_StoneSlabs_Mesh")
    bm_path.to_mesh(mesh_path)
    bm_path.free()
    path_obj = bpy.data.objects.new("SM_Path_StoneSlabs", mesh_path)
    link_exclusively(path_obj, col_env)
    assign_material(path_obj, mats["stone"])
    ensure_box_uv(path_obj, scale=0.5)
    set_smooth_shading(path_obj, False)

    if len(bm_bridge.verts) > 0:
        mesh_br = bpy.data.meshes.new("SM_Bridge_Godavari_Mesh")
        bm_bridge.to_mesh(mesh_br)
        bm_bridge.free()
        br_obj = bpy.data.objects.new("SM_Bridge_Godavari", mesh_br)
        link_exclusively(br_obj, col_env)
        assign_material(br_obj, mats["wood"])
        ensure_box_uv(br_obj, scale=0.6)
        set_smooth_shading(br_obj, False)
    else:
        bm_bridge.free()

    # 4. Place key hero landmarks & architecture
    wf_x = river_center_x(112.0)
    wf_z = WATER_LEVEL - 0.1
    wf = _instance_mesh(asset_library["SM_Env_WaterfallCliff"], "WaterfallCliff_North", Vector((wf_x, 114.0, wf_z)), 0.08, 1.35, col_env)

    # Hermitage Camp (Zone 2) facing the river & stone pathway
    hut_z = terrain_height(0.0, -20.0)
    hut = _instance_mesh(asset_library["SM_Arch_HermitageHut"], "Hermitage_Panchavati", Vector((0.0, -17.5, hut_z - 0.04)), math.radians(16), 1.05, col_arch)

    # Exploration Shrine Stone Gate (Zone 3) & Altar Dais
    shrine_gate_z = terrain_height(35.0, -1.0)
    _instance_mesh(asset_library["SM_Arch_StoneGate"], "StoneGate_ShrineEntry", Vector((35.0, -1.0, shrine_gate_z - 0.05)), math.radians(-52), 1.0, col_arch)
    _build_stone_dais_and_altar("Shrine_Exploration", (44.0, 6.0), mats, asset_library["SM_Prop_Diya"], col_arch, with_altar=True)

    # Enemy Clearing Entry Gate (Zone 4) — placed cleanly on dry eastern bank!
    enemy_gate_xy = (29.5, 42.0)
    enemy_gate_z = terrain_height(*enemy_gate_xy)
    _instance_mesh(asset_library["SM_Arch_StoneGate"], "StoneGate_EnemyClearing", Vector((enemy_gate_xy[0], enemy_gate_xy[1], enemy_gate_z - 0.05)), math.radians(22), 1.0, col_arch)

    # Quest Completion Altar overlooking waterfall valley (Zone 5)
    altar_gate_z = terrain_height(-12.0, 82.0)
    _instance_mesh(asset_library["SM_Arch_StoneGate"], "StoneGate_CompletionAltar", Vector((-12.0, 82.0, altar_gate_z - 0.05)), math.radians(-58), 1.1, col_arch)
    _build_stone_dais_and_altar("Altar_QuestCompletion", (-20.0, 88.0), mats, asset_library["SM_Prop_Diya"], col_arch, with_altar=True)

    # 5. Place Characters grounded on exact terrain height
    rama_xy = (-2.6, -24.5)
    rama_z = terrain_height(*rama_xy)
    _instance_mesh(asset_library["SM_Hero_Rama"], "Char_Rama_Hero", Vector((rama_xy[0], rama_xy[1], rama_z)), math.radians(-162), 1.0, col_chars)

    lak_xy = (3.4, -24.0)
    lak_z = terrain_height(*lak_xy)
    _instance_mesh(asset_library["SM_NPC_Lakshmana"], "Char_Lakshmana_NPC", Vector((lak_xy[0], lak_xy[1], lak_z)), math.radians(150), 1.0, col_chars)

    # Enemy Clearing Trio (Zone 4)
    for cname, asset_key, exy, erot in (
        ("Char_Enemy_Scout_01", "SM_Enemy_Scout", (16.5, 59.0), math.radians(-22)),
        ("Char_Enemy_Brute_01", "SM_Enemy_Brute", (20.8, 63.5), math.radians(-8)),
        ("Char_Enemy_Archer_01", "SM_Enemy_Archer", (25.0, 65.5), math.radians(14)),
    ):
        ez = terrain_height(*exy)
        _instance_mesh(asset_library[asset_key], cname, Vector((exy[0], exy[1], ez)), erot, 1.0, col_chars)

    # Camp props seated cleanly next to hermitage plinth (well clear of riverbank!)
    for pname, asset_key, pxy, pscale in (
        ("Prop_CampPot_01", "SM_Prop_ClayPot", (-3.9, -18.2), 1.15),
        ("Prop_CampPot_02", "SM_Prop_ClayPot", (-4.4, -17.5), 0.88),
        ("Prop_CampDiya_01", "SM_Prop_Diya", (-1.4, -22.5), 1.6),
        ("Prop_CampDiya_02", "SM_Prop_Diya", (1.8, -22.2), 1.6),
    ):
        pz = terrain_height(*pxy)
        _instance_mesh(asset_library[asset_key], pname, Vector((pxy[0], pxy[1], pz)), 0.4, pscale, col_props)

    # 6. Lush Forest Zones — Banyan & Sal Trees + River Rocks (strictly clear of pathway & landmarks!)
    rng = random.Random(2026)
    keep_clear = [
        (-34.0, -76.0, 12.0),
        (0.0, -19.0, 16.5),
        (44.0, 6.0, 12.0),
        (20.0, 62.0, 14.0),
        (-20.0, 88.0, 13.0),
        (wf_x, 112.0, 20.0),
    ]
    placed_trees = 0
    attempts = 0
    while placed_trees < 86 and attempts < 1000:
        attempts += 1
        tx = rng.uniform(-145.0, 145.0)
        ty = rng.uniform(-125.0, 140.0)
        tz = terrain_height(tx, ty)
        # Keep out of river channel & pathway & gameplay clearings
        if tz < WATER_LEVEL + 0.85:
            continue
        if _dist_to_pathway(tx, ty, pts) < 8.0:
            continue
        if any(math.sqrt((tx - kx) ** 2 + (ty - ky) ** 2) < kr for kx, ky, kr in keep_clear):
            continue
        use_banyan = (placed_trees % 4 == 0)
        src = asset_library["SM_Env_BanyanTree"] if use_banyan else asset_library["SM_Env_SalTree"]
        scale = rng.uniform(0.88, 1.32) if use_banyan else rng.uniform(0.92, 1.48)
        _instance_mesh(src, f"Tree_{'Banyan' if use_banyan else 'Sal'}_{placed_trees:02d}", Vector((tx, ty, tz - 0.14)), rng.uniform(0, 6.28), scale, col_env)
        placed_trees += 1

    # Riverbank boulders framing the Godavari bend & waterfall plunge pool
    placed_rocks = 0
    attempts = 0
    while placed_rocks < 34 and attempts < 400:
        attempts += 1
        ry = rng.uniform(-95.0, 112.0)
        side = -1.0 if (placed_rocks % 2 == 0) else 1.0
        rw = river_half_width(ry)
        rx = river_center_x(ry) + side * rng.uniform(rw * 0.72, rw * 1.45)
        rz = terrain_height(rx, ry)
        if _dist_to_pathway(rx, ry, pts) < 5.5:
            continue
        if any(math.sqrt((rx - kx) ** 2 + (ry - ky) ** 2) < kr * 0.75 for kx, ky, kr in keep_clear[:5]):
            continue
        scale = rng.uniform(0.85, 1.95)
        _instance_mesh(asset_library["SM_Env_RiverRock"], f"RiverRock_{placed_rocks:02d}", Vector((rx, ry, rz - 0.18)), rng.uniform(0, 6.28), scale, col_env)
        placed_rocks += 1

    # Lush riverbank RGBA fern/reed clusters framing the water edge & boulders
    from generate_environment import _add_curved_leaf_card
    bm_reeds = bmesh.new()
    uv_reeds = bm_reeds.loops.layers.uv.verify()
    for ri in range(48):
        ry = rng.uniform(-75.0, 108.0)
        side = -1.0 if (ri % 2 == 0) else 1.0
        rw = river_half_width(ry)
        rx = river_center_x(ry) + side * rng.uniform(rw * 0.88, rw * 1.38)
        rz = terrain_height(rx, ry)
        if _dist_to_pathway(rx, ry, pts) < 3.6:
            continue
        f_sz = rng.uniform(1.6, 2.8)
        for k in range(3):
            yaw = rng.uniform(0, 6.28)
            _add_curved_leaf_card(
                bm_reeds, uv_reeds,
                Vector((rx, ry, max(WATER_LEVEL + 0.1, rz) + f_sz * 0.30)),
                f_sz, Euler((math.radians(rng.uniform(55, 80)), math.radians(rng.uniform(-12, 12)), yaw)),
                arch=0.22,
            )
    mesh_reeds = bpy.data.meshes.new("SM_Env_RiverReeds_Mesh")
    bm_reeds.normal_update()
    bm_reeds.to_mesh(mesh_reeds)
    bm_reeds.free()
    reeds_obj = bpy.data.objects.new("SM_Env_RiverReeds", mesh_reeds)
    link_exclusively(reeds_obj, col_env)
    assign_material(reeds_obj, mats["foliage_card"])
    set_smooth_shading(reeds_obj, True, auto_smooth=False)

    # 7. Golden-hour lighting & Cameras
    _setup_world_and_lighting(col_cams)
    cam_est = _create_look_at_camera("CAM_Establishing", (-36.0, -64.0, 22.0), (2.0, 18.0, 4.5), 32.0, col_cams)
    cam_gp = _create_look_at_camera("CAM_ThirdPerson_Gameplay", (-5.2, -31.5, rama_z + 2.55), (0.8, -16.5, rama_z + 2.2), 36.0, col_cams)
    cam_air = _create_look_at_camera("CAM_Aerial_Overview", (-95.0, -110.0, 115.0), (4.0, 18.0, 2.0), 30.0, col_cams)
    scene.camera = cam_est

    # Save blend & export GLB (meshes only)
    save_blend(blend_path)
    export_objs = [o for o in scene.objects if o.type == "MESH"]
    export_objects_glb(export_objs, glb_path)

    total_tris = 0
    for o in export_objs:
        me = o.data
        total_tris += sum(max(0, len(p.vertices) - 2) for p in me.polygons)

    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    return {
        "scene_id": "Panchavati_VerticalSlice",
        "world_size_m": [500.0, 500.0],
        "terrain_grid": [grid_n, grid_n],
        "tree_instances": placed_trees,
        "river_rock_instances": placed_rocks,
        "pathway_waypoints": len(pts),
        "total_mesh_objects": len(export_objs),
        "total_scene_triangles_instanced": total_tris,
        "cameras": ["CAM_Establishing", "CAM_ThirdPerson_Gameplay", "CAM_Aerial_Overview"],
        "exports": {
            "blend": os.path.relpath(blend_path, root),
            "glb": os.path.relpath(glb_path, root),
        },
    }
