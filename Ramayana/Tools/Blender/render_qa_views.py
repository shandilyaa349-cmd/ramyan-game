"""
Headless CPU multi-view QA render script for Ramayana — The Divine Journey.

Renders clean neutral-lit turntable shots (`front`, `side`, `rear`, `perspective`)
for hero Rama, HermitageHut, and StoneGate, plus lineup/sheet renders for Lakshmana,
enemies, props, and Panchavati establishing / aerial / 3rd-person gameplay views.
Uses Cycles CPU (deterministic headless on Linux without GPU/EGL) with safe denoiser check.
"""

import math
import os
import sys
from typing import Dict, List, Tuple

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from common_utils import get_project_paths, world_bbox  # noqa: E402


def _configure_cycles_cpu(width: int = 800, height: int = 600, samples: int = 24) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.use_denoising = False  # safe across minimal apt Blender builds

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Filmic" if "Filmic" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    scene.view_settings.exposure = 0.0


def _setup_studio_lighting() -> List[bpy.types.Object]:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("QA_StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.72, 0.75, 0.80, 1.0)
        bg.inputs["Strength"].default_value = 0.75

    created = []
    # Soft key, cool fill, warm rim
    lights = [
        ("QA_Key", (1.0, 0.94, 0.84), 3.0, (math.radians(52), 0.0, math.radians(-35))),
        ("QA_Fill", (0.80, 0.88, 1.0), 1.15, (math.radians(65), 0.0, math.radians(125))),
        ("QA_Rim", (1.0, 0.90, 0.76), 1.1, (math.radians(72), 0.0, math.radians(190))),
    ]
    for lname, color, energy, rot in lights:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.color = color
        ld.energy = energy
        ld.angle = math.radians(6.0)
        lo = bpy.data.objects.new(lname, ld)
        lo.rotation_euler = Euler(rot)
        scene.collection.objects.link(lo)
        created.append(lo)

    # Neutral studio ground disc so contact/grounding errors are immediately visible!
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=32.0, fill_type="NGON", location=(0, 0, -0.002))
    floor = bpy.context.active_object
    floor.name = "QA_StudioFloor"
    mat = bpy.data.materials.new("QA_StudioFloorMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.52, 0.50, 0.46, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.90
    floor.data.materials.append(mat)
    created.append(floor)
    return created


def _aim_camera(cam: bpy.types.Object, loc: Vector, target: Vector, lens: float = 48.0) -> None:
    cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()


def render_turntable(blend_file: str, prefix: str, out_dir: str, views: List[str], width: int = 768, height: int = 576, samples: int = 20, dist_mult: float = 2.05) -> List[str]:
    """Load an individual asset .blend file and render requested multi-angle QA views."""
    bpy.ops.wm.open_mainfile(filepath=blend_file)
    scene = bpy.context.scene
    _configure_cycles_cpu(width=width, height=height, samples=samples)
    _setup_studio_lighting()

    # Keep only LOD0 visible (hide LOD1/LOD2/UCX)
    visible_meshes = []
    for o in scene.objects:
        if o.type == "MESH":
            if o.name.startswith("UCX_") or "_LOD1" in o.name or "_LOD2" in o.name:
                o.hide_render = True
            elif o.name != "QA_StudioFloor":
                o.hide_render = False
                visible_meshes.append(o)

    mins, maxs = world_bbox(visible_meshes)
    center = (mins + maxs) * 0.5
    dims = maxs - mins
    radius = max(0.6, max(dims.x, dims.y, dims.z) * 0.65)
    dist = radius * dist_mult

    cam_data = bpy.data.cameras.new("QA_CamData")
    cam = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    angles = {
        "front": Vector((0.0, -dist, center.z + dims.z * 0.05)),
        "side": Vector((dist, 0.0, center.z + dims.z * 0.05)),
        "rear": Vector((0.0, dist, center.z + dims.z * 0.05)),
        "perspective": Vector((dist * 0.72, -dist * 0.78, center.z + dims.z * 0.32)),
    }

    written = []
    for v in views:
        if v not in angles:
            continue
        _aim_camera(cam, Vector((center.x, center.y, 0.0)) + angles[v], center, lens=46.0)
        out_path = os.path.join(out_dir, f"{prefix}_{v}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        written.append(out_path)
    return written


def render_lineup(blend_files: List[Tuple[str, float]], out_path: str, width: int = 960, height: int = 540, samples: int = 20, spacing_extra: float = 0.0) -> str:
    """Append LOD0 meshes from multiple asset .blend files side-by-side for QA inspection."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    _configure_cycles_cpu(width=width, height=height, samples=samples)
    _setup_studio_lighting()

    all_meshes = []
    for bfile, x_pos in blend_files:
        with bpy.data.libraries.load(bfile, link=False) as (data_from, data_to):
            data_to.objects = [n for n in data_from.objects if not n.startswith("UCX_") and "_LOD1" not in n and "_LOD2" not in n]
        for obj in data_to.objects:
            if obj is not None and obj.type == "MESH":
                scene.collection.objects.link(obj)
                obj.location.x += x_pos + spacing_extra
                obj.hide_render = False
                all_meshes.append(obj)

    bpy.context.view_layer.update()
    mins, maxs = world_bbox(all_meshes)
    center = (mins + maxs) * 0.5
    dims = maxs - mins
    dist = max(dims.x * 1.48, dims.z * 2.55, 1.8)

    cam_data = bpy.data.cameras.new("Lineup_CamData")
    cam = bpy.data.objects.new("Lineup_Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    _aim_camera(cam, Vector((center.x + dist * 0.14, center.y - dist, center.z + dims.z * 0.22)), center, lens=42.0)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


def render_panchavati_views(scene_blend: str, out_dir: str, width: int = 960, height: int = 540, samples: int = 24) -> List[str]:
    bpy.ops.wm.open_mainfile(filepath=scene_blend)
    scene = bpy.context.scene
    _configure_cycles_cpu(width=width, height=height, samples=samples)
    shots = [
        ("CAM_Establishing", "panchavati_establishing.png"),
        ("CAM_Aerial_Overview", "panchavati_aerial.png"),
        ("CAM_ThirdPerson_Gameplay", "panchavati_gameplay.png"),
    ]
    written = []
    for cam_name, filename in shots:
        if cam_name in bpy.data.objects:
            scene.camera = bpy.data.objects[cam_name]
            out_path = os.path.join(out_dir, filename)
            scene.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
            written.append(out_path)
    return written


def render_face_closeup(blend_file: str, out_path: str, width: int = 768, height: int = 768, samples: int = 30) -> str:
    """Close-up portrait render verifying sculpted facial planes, painted eyes/tilak, lotus crest & mala."""
    bpy.ops.wm.open_mainfile(filepath=blend_file)
    scene = bpy.context.scene
    _configure_cycles_cpu(width=width, height=height, samples=samples)
    _setup_studio_lighting()
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o.name.startswith("UCX_") or "_LOD1" in o.name or "_LOD2" in o.name
    cam_data = bpy.data.cameras.new("FaceCamData")
    cam = bpy.data.objects.new("FaceCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    # Rama head sits around z=1.60..1.90m (h=1.02)
    target = Vector((0.0, -0.02, 1.66))
    _aim_camera(cam, Vector((0.18, -0.78, 1.68)), target, lens=65.0)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


def render_all_qa_views() -> List[str]:
    paths = get_project_paths()
    bdir = paths["art_blend"]
    rdir = paths["art_renders"]
    rendered: List[str] = []

    # 1. Hero Rama (4-angle turnaround + close-up face portrait!)
    rendered += render_turntable(os.path.join(bdir, "SM_Hero_Rama.blend"), "rama", rdir, ["front", "side", "rear", "perspective"], width=768, height=768, samples=26, dist_mult=2.55)
    rendered.append(render_face_closeup(os.path.join(bdir, "SM_Hero_Rama.blend"), os.path.join(rdir, "rama_closeup_face.png"), width=768, height=768, samples=30))

    # 2. Lakshmana perspective check
    rendered += render_turntable(os.path.join(bdir, "SM_NPC_Lakshmana.blend"), "lakshmana", rdir, ["perspective"], width=768, height=768, samples=24, dist_mult=2.55)

    # 3. Hermitage Hut (4-angle turnaround)
    rendered += render_turntable(os.path.join(bdir, "SM_Arch_HermitageHut.blend"), "hermitage", rdir, ["front", "side", "rear", "perspective"], width=800, height=560, samples=24, dist_mult=2.85)

    # 4. Stone Gate (4-angle turnaround — generous margin so golden kalasha stays framed!)
    rendered += render_turntable(os.path.join(bdir, "SM_Arch_StoneGate.blend"), "stone_gate", rdir, ["front", "side", "rear", "perspective"], width=800, height=620, samples=24, dist_mult=3.25)

    # 5. Enemy Trio Lineup
    rendered.append(
        render_lineup(
            [
                (os.path.join(bdir, "SM_Enemy_Scout.blend"), -1.45),
                (os.path.join(bdir, "SM_Enemy_Brute.blend"), 0.0),
                (os.path.join(bdir, "SM_Enemy_Archer.blend"), 1.55),
            ],
            os.path.join(rdir, "enemies_lineup.png"),
            width=960, height=640, samples=24,
        )
    )

    # 6. Props Sheet (Bow, Arrow, Quiver, Diya, ClayPot)
    rendered.append(
        render_lineup(
            [
                (os.path.join(bdir, "SM_Prop_KodandaBow.blend"), -0.85),
                (os.path.join(bdir, "SM_Prop_Arrow.blend"), -0.35),
                (os.path.join(bdir, "SM_Prop_Quiver.blend"), 0.05),
                (os.path.join(bdir, "SM_Prop_Diya.blend"), 0.45),
                (os.path.join(bdir, "SM_Prop_ClayPot.blend"), 0.90),
            ],
            os.path.join(rdir, "props_sheet.png"),
            width=960, height=540, samples=22,
        )
    )

    # 7. Environment assets preview (Banyan + WaterfallCliff)
    rendered += render_turntable(os.path.join(bdir, "SM_Env_BanyanTree.blend"), "banyan_tree", rdir, ["perspective"], width=768, height=576, samples=22, dist_mult=2.45)
    rendered += render_turntable(os.path.join(bdir, "SM_Env_WaterfallCliff.blend"), "waterfall_cliff", rdir, ["perspective"], width=768, height=576, samples=22, dist_mult=2.45)

    # 8. Panchavati Vertical Slice Scene Views
    rendered += render_panchavati_views(os.path.join(bdir, "Panchavati_VerticalSlice.blend"), rdir, width=960, height=540, samples=26)

    print(f"[render_qa_views] Rendered {len(rendered)} PNGs to {rdir}")
    for p in rendered:
        print(f"  - {p}")
    return rendered


if __name__ == "__main__":
    render_all_qa_views()
