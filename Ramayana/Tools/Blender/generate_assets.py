"""
Master orchestrator for the Ramayana — The Divine Journey Blender 4.x asset pipeline.

Usage:
    blender --background --python-exit-code 1 --python Ramayana/Tools/Blender/generate_assets.py

Outputs:
- ArtSource/Textures/*.png (tileable procedural PBR textures)
- ArtSource/Blender/*.blend (16 individual assets + Panchavati_VerticalSlice.blend)
- ArtSource/Exports/*.glb and *.fbx + asset_manifest.json
- ArtSource/Renders/*.png (optional unless --no-render is passed after --)
"""

import json
import os
import sys
import time
from typing import Dict, List

import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from assemble_panchavati import assemble_panchavati_scene  # noqa: E402
from common_utils import (  # noqa: E402
    build_material_library,
    clear_scene,
    export_objects_fbx,
    export_objects_glb,
    generate_all_textures,
    get_project_paths,
    measure_asset_record,
    save_blend,
)
from generate_characters import (  # noqa: E402
    build_enemy_archer,
    build_enemy_brute,
    build_enemy_scout,
    build_hero_rama,
    build_npc_lakshmana,
)
from generate_environment import (  # noqa: E402
    build_banyan_tree,
    build_hermitage_hut,
    build_river_rock,
    build_sal_tree,
    build_stone_gate,
    build_waterfall_cliff,
)
from generate_props import (  # noqa: E402
    build_arrow,
    build_clay_pot,
    build_diya,
    build_kodanda_bow,
    build_quiver,
)


def _export_and_record(
    asset_id: str,
    category: str,
    budget_note: str,
    lod_objs: List[bpy.types.Object],
    ucx_objs: List[bpy.types.Object],
    arm_obj=None,
    paths: Dict[str, str] = None,
) -> Dict:
    blend_path = os.path.join(paths["art_blend"], f"{asset_id}.blend")
    glb_path = os.path.join(paths["art_exports"], f"{asset_id}.glb")
    fbx_path = os.path.join(paths["art_exports"], f"{asset_id}.fbx")

    # Save full blend (LOD0 + LOD1 + LOD2 + UCX + Armature)
    save_blend(blend_path)

    # Export clean GLB/FBX (LOD0 + Armature + UCX collision meshes)
    export_set = [lod_objs[0]] + ucx_objs
    if arm_obj is not None:
        export_set = [arm_obj] + export_set
    export_objects_glb(export_set, glb_path)
    export_objects_fbx(export_set, fbx_path)

    return measure_asset_record(
        asset_id=asset_id,
        category=category,
        lod_objs=lod_objs,
        collision_objs=ucx_objs,
        armature_obj=arm_obj,
        glb_path=glb_path,
        fbx_path=fbx_path,
        blend_path=blend_path,
        budget_note=budget_note,
    )


def main() -> None:
    t0 = time.time()
    skip_render = "--no-render" in sys.argv
    paths = get_project_paths()

    print("[generate_assets] Blender version:", bpy.app.version_string)
    print("[generate_assets] Generating procedural PBR textures...")
    clear_scene()
    textures = generate_all_textures(paths["art_textures"])
    print(f"[generate_assets] Generated {len(textures)} textures.")

    manifest_assets: List[Dict] = []

    specs = [
        # (asset_id, category, budget_note, builder_fn, is_skeletal)
        ("SM_Prop_KodandaBow", "prop", "100-1500 tris LOD0", lambda m: build_kodanda_bow(m), False),
        ("SM_Prop_Arrow", "prop", "100-1500 tris LOD0", lambda m: build_arrow(m), False),
        ("SM_Prop_Quiver", "prop", "100-1500 tris LOD0", lambda m: build_quiver(m), False),
        ("SM_Prop_Diya", "prop", "100-1500 tris LOD0", lambda m: build_diya(m), False),
        ("SM_Prop_ClayPot", "prop", "100-1500 tris LOD0", lambda m: build_clay_pot(m), False),
        ("SM_Hero_Rama", "character_hero", "stylized mobile pre-production blockout, 4000-22000 tris LOD0, <=4 bone inf", lambda m: build_hero_rama(m), True),
        ("SM_NPC_Lakshmana", "character_npc", "stylized mobile pre-production blockout, 4000-20000 tris LOD0, <=4 bone inf", lambda m: build_npc_lakshmana(m), True),
        ("SM_Enemy_Scout", "character_enemy", "stylized mobile pre-production blockout, 4000-12000 tris LOD0, <=4 bone inf", lambda m: build_enemy_scout(m), True),
        ("SM_Enemy_Brute", "character_enemy", "stylized mobile pre-production blockout, 4000-12000 tris LOD0, <=4 bone inf", lambda m: build_enemy_brute(m), True),
        ("SM_Enemy_Archer", "character_enemy", "stylized mobile pre-production blockout, 4000-12000 tris LOD0, <=4 bone inf", lambda m: build_enemy_archer(m), True),
        ("SM_Arch_HermitageHut", "architecture", "Panchavati hero landmark + UCX", lambda m: build_hermitage_hut(m), False),
        ("SM_Arch_StoneGate", "architecture", "Walk-through temple archway + UCX", lambda m: build_stone_gate(m), False),
        ("SM_Env_BanyanTree", "environment", "Spreading ancient banyan + UCX", lambda m: build_banyan_tree(m), False),
        ("SM_Env_SalTree", "environment", "Tall sal forest tree + UCX", lambda m: build_sal_tree(m), False),
        ("SM_Env_RiverRock", "environment", "Mossy river boulder cluster + UCX", lambda m: build_river_rock(m), False),
        ("SM_Env_WaterfallCliff", "environment", "Stratified waterfall cliff + UCX", lambda m: build_waterfall_cliff(m), False),
    ]

    for asset_id, category, budget_note, builder_fn, is_skeletal in specs:
        print(f"[generate_assets] Building {asset_id}...")
        clear_scene()
        mats = build_material_library(textures)
        if is_skeletal:
            arm_obj, lod_objs, ucx_objs = builder_fn(mats)
        else:
            _, lod_objs, ucx_objs = builder_fn(mats)
            arm_obj = None
        rec = _export_and_record(asset_id, category, budget_note, lod_objs, ucx_objs, arm_obj=arm_obj, paths=paths)
        manifest_assets.append(rec)
        print(f"  -> {asset_id}: LOD0={rec['triangles_lod0']} tris, bones={rec['bone_count']}, max_inf={rec['max_bone_influences']}, ucx={rec['collision_mesh_count']}, dims={rec['dimensions_m']}")

    # Assemble Panchavati Vertical Slice scene by importing LOD0 meshes from saved .blend files
    print("[generate_assets] Assembling Panchavati_VerticalSlice (500x500m)...")
    clear_scene()
    mats = build_material_library(textures)
    asset_library: Dict[str, bpy.types.Object] = {}
    asset_keys = [
        "SM_Env_WaterfallCliff",
        "SM_Arch_HermitageHut",
        "SM_Arch_StoneGate",
        "SM_Hero_Rama",
        "SM_NPC_Lakshmana",
        "SM_Enemy_Scout",
        "SM_Enemy_Brute",
        "SM_Enemy_Archer",
        "SM_Prop_ClayPot",
        "SM_Prop_Diya",
        "SM_Env_BanyanTree",
        "SM_Env_SalTree",
        "SM_Env_RiverRock",
    ]
    for ak in asset_keys:
        bfile = os.path.join(paths["art_blend"], f"{ak}.blend")
        with bpy.data.libraries.load(bfile, link=False) as (data_from, data_to):
            if ak in data_from.objects:
                data_to.objects = [ak]
        if data_to.objects and data_to.objects[0] is not None:
            asset_library[ak] = data_to.objects[0]

    scene_info = assemble_panchavati_scene(
        asset_library=asset_library,
        mats=mats,
        blend_path=os.path.join(paths["art_blend"], "Panchavati_VerticalSlice.blend"),
        glb_path=os.path.join(paths["art_exports"], "Panchavati_VerticalSlice.glb"),
    )

    manifest = {
        "project": "Ramayana — The Divine Journey",
        "vertical_slice": "Panchavati",
        "blender_version": bpy.app.version_string,
        "units": "meters",
        "textures": [os.path.relpath(p, paths["root"]) for p in sorted(textures.values())],
        "assets": manifest_assets,
        "scene": scene_info,
        "summary": {
            "total_assets": len(manifest_assets),
            "total_textures": len(textures),
            "total_lod0_triangles_all_assets": sum(a["triangles_lod0"] for a in manifest_assets),
            "all_uv_mapped": all(a["uv_channel_count"] >= 1 for a in manifest_assets),
            "all_collision_present": all(a["collision_mesh_count"] >= 1 for a in manifest_assets),
            "all_skeletal_weights_valid": all(a["max_bone_influences"] <= 4 for a in manifest_assets if a["bone_count"] > 0),
        },
    }

    manifest_path = os.path.join(paths["art_exports"], "asset_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[generate_assets] Wrote {manifest_path}")

    if not skip_render:
        import render_qa_views
        render_qa_views.render_all_qa_views()

    elapsed = time.time() - t0
    print(f"[generate_assets] DONE in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
