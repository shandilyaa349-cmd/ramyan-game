#!/usr/bin/env python3
"""
Ramayana — The Divine Journey
Headless Unreal Engine 5.5–5.8 Editor Python Automation Script (Round 5 Lookdev + UI Icon Import)

Imports all exported FBX assets and PBR textures defined in
ArtSource/Exports/asset_manifest.json, imports sliced RGBA UI icons from
Content/UI/Icons/*.png, builds lightweight Mobile Forward PBR / Masked-Foliage /
Godavari-Water materials, and assembles /Game/Maps/Panchavati_VerticalSlice.umap
with golden-hour lighting, layered morning mist, diya point-light accents
(no dynamic shadows), mobile-safe PostProcessVolume, and PanchavatiGameMode override.

STATUS: UNEXECUTED — Unreal Engine 5 is NOT installed on this headless Linux VM.
Run on a UE 5.5–5.8 workstation or Colab builder via:

    UnrealEditor-Cmd <path>/Ramayana.uproject \\
        -ExecutePythonScript=<path>/Tools/Unreal/import_and_build_panchavati.py \\
        -nullrhi -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput

Offline-first: zero cloud LLM, online service, IAP, Nanite, Lumen, or HW-RT usage.
"""

from __future__ import annotations

import json
import math
import pathlib
import sys
from typing import Dict, List, Optional, Tuple

try:
    import unreal  # type: ignore
except ImportError:
    unreal = None


MAP_PACKAGE_PATH = "/Game/Maps/Panchavati_VerticalSlice"
TEX_DEST = "/Game/Textures"
UI_ICON_DEST = "/Game/UI/Icons"
MAT_DEST = "/Game/Materials"
MASTER_MAT_NAME = "M_Ramayana_MobilePBR"
FOLIAGE_MAT_NAME = "M_Ramayana_FoliageMasked"
WATER_MAT_NAME = "M_Ramayana_Water"

CATEGORY_DEST_MAP = {
    "prop": "/Game/Props",
    "character_hero": "/Game/Characters/Hero",
    "character_npc": "/Game/Characters/NPC",
    "character_enemy": "/Game/Characters/Enemies",
    "architecture": "/Game/Environments/Architecture",
    "environment": "/Game/Environments/Nature",
}

# Material Instance definitions: (mi_name, albedo_stem, normal_stem_or_none, roughness, uv_tile)
MATERIAL_DEFS: List[Tuple[str, str, Optional[str], float, float]] = [
    ("MI_Bark", "tex_bark_albedo", "tex_bark_normal", 0.88, 1.0),
    ("MI_Stone", "tex_stone_albedo", "tex_stone_normal", 0.80, 1.0),
    ("MI_StoneDark", "tex_stone_dark_albedo", "tex_stone_normal", 0.76, 1.0),
    ("MI_Thatch", "tex_thatch_albedo", None, 0.94, 1.5),
    ("MI_MudPlaster", "tex_mud_plaster_albedo", None, 0.90, 1.0),
    ("MI_WoodPlank", "tex_wood_plank_albedo", None, 0.74, 1.0),
    ("MI_FabricSaffron", "tex_fabric_saffron_albedo", None, 0.85, 1.0),
    ("MI_FabricOchre", "tex_fabric_ochre_albedo", None, 0.85, 1.0),
    ("MI_FabricEnemy", "tex_fabric_enemy_albedo", None, 0.82, 1.0),
    ("MI_Terracotta", "tex_terracotta_albedo", None, 0.84, 1.0),
    ("MI_ForestGround", "tex_forest_ground_albedo", None, 0.96, 12.0),
    ("MI_Waterfall", "tex_waterfall_albedo", "tex_water_normal", 0.24, 2.0),
]


def log(msg: str) -> None:
    if unreal is not None:
        unreal.log(f"[RamayanaImport] {msg}")
    else:
        print(f"[RamayanaImport] {msg}")


def log_warn(msg: str) -> None:
    if unreal is not None:
        unreal.log_warning(f"[RamayanaImport] {msg}")
    else:
        print(f"[RamayanaImport][WARN] {msg}", file=sys.stderr)


def get_project_root() -> pathlib.Path:
    if unreal is not None:
        return pathlib.Path(unreal.Paths.project_dir()).resolve()
    return pathlib.Path(__file__).resolve().parents[2]


def load_manifest(project_root: pathlib.Path) -> Dict:
    manifest_path = project_root / "ArtSource" / "Exports" / "asset_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing asset manifest: {manifest_path}")
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def ensure_directory(content_path: str) -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(content_path):
        unreal.EditorAssetLibrary.make_directory(content_path)


def run_asset_import_tasks(tasks: List) -> None:
    if tasks:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)


def import_textures(project_root: pathlib.Path, manifest: Dict) -> Dict[str, object]:
    """Import all PNG textures listed in manifest plus optional foliage leaf card."""
    ensure_directory(TEX_DEST)
    tasks = []
    expected_assets: Dict[str, str] = {}

    candidate_paths: List[pathlib.Path] = [
        (project_root / rel_path).resolve()
        for rel_path in manifest.get("textures", [])
    ]

    # Pick up optional RGBA leaf-cluster frond card if exported outside manifest list
    leaf_card_path = (project_root / "ArtSource" / "Textures" / "tex_foliage_leaf_card.png").resolve()
    if leaf_card_path.is_file() and leaf_card_path not in candidate_paths:
        candidate_paths.append(leaf_card_path)

    for abs_path in candidate_paths:
        if not abs_path.is_file():
            log_warn(f"Texture file missing on disk: {abs_path}")
            continue

        asset_name = abs_path.stem
        task = unreal.AssetImportTask()
        task.filename = str(abs_path)
        task.destination_path = TEX_DEST
        task.destination_name = asset_name
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)
        expected_assets[asset_name] = f"{TEX_DEST}/{asset_name}"

    run_asset_import_tasks(tasks)

    loaded: Dict[str, object] = {}
    for asset_name, obj_path in expected_assets.items():
        tex = unreal.EditorAssetLibrary.load_asset(obj_path)
        if not tex:
            log_warn(f"Failed to load imported texture: {obj_path}")
            continue
        is_normal = asset_name.endswith("_normal")
        if is_normal:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("flip_green_channel", False)
        else:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
            tex.set_editor_property("srgb", True)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
        loaded[asset_name] = tex

    log(f"Imported {len(loaded)}/{len(expected_assets)} textures into {TEX_DEST}")
    return loaded


def import_ui_icons(project_root: pathlib.Path) -> Dict[str, object]:
    """Import sliced RGBA PNG UI icons from Content/UI/Icons/*.png into /Game/UI/Icons/."""
    icons_dir = project_root / "Content" / "UI" / "Icons"
    if not icons_dir.is_dir():
        log(f"UI icons directory not present ({icons_dir}); skipping icon import cleanly.")
        return {}

    png_files = sorted(icons_dir.glob("*.png"))
    if not png_files:
        log(f"No PNG icons found in {icons_dir}; skipping icon import cleanly.")
        return {}

    ensure_directory(UI_ICON_DEST)
    tasks = []
    expected_icons: Dict[str, str] = {}

    for abs_path in png_files:
        asset_name = abs_path.stem
        task = unreal.AssetImportTask()
        task.filename = str(abs_path)
        task.destination_path = UI_ICON_DEST
        task.destination_name = asset_name
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)
        expected_icons[asset_name] = f"{UI_ICON_DEST}/{asset_name}"

    run_asset_import_tasks(tasks)

    loaded: Dict[str, object] = {}
    for asset_name, obj_path in expected_icons.items():
        tex = unreal.EditorAssetLibrary.load_asset(obj_path)
        if not tex:
            log_warn(f"Failed to load imported UI icon: {obj_path}")
            continue
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tex.set_editor_property("srgb", True)
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
        loaded[asset_name] = tex

    log(f"Imported {len(loaded)}/{len(expected_icons)} UI icons into {UI_ICON_DEST}")
    return loaded


def create_master_mobile_material() -> Optional[object]:
    """Create lightweight Mobile Forward PBR master material with UV tiling & safe defaults."""
    ensure_directory(MAT_DEST)
    mat_path = f"{MAT_DEST}/{MASTER_MAT_NAME}"
    existing = unreal.EditorAssetLibrary.load_asset(mat_path)
    if existing:
        return existing

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = asset_tools.create_asset(MASTER_MAT_NAME, MAT_DEST, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        log_warn(f"Could not create master material {mat_path}")
        return None

    mat_edit = unreal.MaterialEditingLibrary

    # UV tiling parameter
    uv_node = mat_edit.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate, -820, -40)
    tile_node = mat_edit.create_material_expression(material, unreal.MaterialExpressionScalarParameter, -820, 100)
    tile_node.set_editor_property("parameter_name", "UVTile")
    tile_node.set_editor_property("default_value", 1.0)
    mul_uv = mat_edit.create_material_expression(material, unreal.MaterialExpressionMultiply, -640, 20)
    mat_edit.connect_material_expressions(uv_node, "", mul_uv, "A")
    mat_edit.connect_material_expressions(tile_node, "", mul_uv, "B")

    # Base Color texture parameter (safe DefaultDiffuse fallback)
    base_tex_node = mat_edit.create_material_expression(material, unreal.MaterialExpressionTextureSampleParameter2D, -420, -180)
    base_tex_node.set_editor_property("parameter_name", "BaseColorTex")
    default_base = unreal.EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultDiffuse")
    if default_base:
        base_tex_node.set_editor_property("texture", default_base)
    mat_edit.connect_material_expressions(mul_uv, "", base_tex_node, "UVs")
    mat_edit.connect_material_property(base_tex_node, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    # Roughness scalar parameter (safe default for earthy natural materials)
    rough_node = mat_edit.create_material_expression(material, unreal.MaterialExpressionScalarParameter, -420, 40)
    rough_node.set_editor_property("parameter_name", "Roughness")
    rough_node.set_editor_property("default_value", 0.85)
    mat_edit.connect_material_property(rough_node, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # Optional Normal Map parameter (defaults to flat neutral normal for albedo-only instances)
    norm_node = mat_edit.create_material_expression(material, unreal.MaterialExpressionTextureSampleParameter2D, -420, 220)
    norm_node.set_editor_property("parameter_name", "NormalTex")
    norm_node.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    default_normal = unreal.EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultNormal")
    if default_normal:
        norm_node.set_editor_property("texture", default_normal)
    else:
        log_warn("Could not load /Engine/EngineMaterials/DefaultNormal — albedo-only MaterialInstances may need a neutral normal texture assigned.")
    mat_edit.connect_material_expressions(mul_uv, "", norm_node, "UVs")
    mat_edit.connect_material_property(norm_node, "RGB", unreal.MaterialProperty.MP_NORMAL)

    material.set_editor_property("use_material_attributes", False)
    mat_edit.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log(f"Created Mobile Forward master material: {mat_path}")
    return material


def create_foliage_masked_material(textures: Dict[str, object]) -> Optional[object]:
    """Create two-sided BLEND_MASKED foliage material for RGBA leaf-cluster frond cards."""
    leaf_tex = textures.get("tex_foliage_leaf_card")
    if not leaf_tex:
        log("tex_foliage_leaf_card not present yet; skipping M_Ramayana_FoliageMasked creation cleanly.")
        return None

    ensure_directory(MAT_DEST)
    mat_path = f"{MAT_DEST}/{FOLIAGE_MAT_NAME}"
    existing = unreal.EditorAssetLibrary.load_asset(mat_path)
    if existing:
        return existing

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = asset_tools.create_asset(FOLIAGE_MAT_NAME, MAT_DEST, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        log_warn(f"Could not create foliage masked material {mat_path}")
        return None

    mat_edit = unreal.MaterialEditingLibrary
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    material.set_editor_property("two_sided", True)
    material.set_editor_property("opacity_mask_clip_value", 0.35)

    leaf_node = mat_edit.create_material_expression(material, unreal.MaterialExpressionTextureSampleParameter2D, -420, -120)
    leaf_node.set_editor_property("parameter_name", "LeafCardTex")
    leaf_node.set_editor_property("texture", leaf_tex)
    mat_edit.connect_material_property(leaf_node, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mat_edit.connect_material_property(leaf_node, "A", unreal.MaterialProperty.MP_OPACITY_MASK)

    rough_node = mat_edit.create_material_expression(material, unreal.MaterialExpressionScalarParameter, -420, 120)
    rough_node.set_editor_property("parameter_name", "Roughness")
    rough_node.set_editor_property("default_value", 0.72)
    mat_edit.connect_material_property(rough_node, "", unreal.MaterialProperty.MP_ROUGHNESS)

    mat_edit.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log(f"Created two-sided masked foliage material: {mat_path}")
    return material


def create_water_godavari_material(textures: Dict[str, object]) -> Optional[object]:
    """Create lightweight Mobile Forward river water material + MI_Water_Godavari."""
    ensure_directory(MAT_DEST)
    mat_path = f"{MAT_DEST}/{WATER_MAT_NAME}"
    master = unreal.EditorAssetLibrary.load_asset(mat_path)
    mat_edit = unreal.MaterialEditingLibrary
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

    if not master:
        master = asset_tools.create_asset(WATER_MAT_NAME, MAT_DEST, unreal.Material, unreal.MaterialFactoryNew())
        if not master:
            log_warn(f"Could not create water master material {mat_path}")
            return None

        uv_node = mat_edit.create_material_expression(master, unreal.MaterialExpressionTextureCoordinate, -820, 0)
        tile_node = mat_edit.create_material_expression(master, unreal.MaterialExpressionScalarParameter, -820, 130)
        tile_node.set_editor_property("parameter_name", "NormalTile")
        tile_node.set_editor_property("default_value", 6.0)
        mul_uv = mat_edit.create_material_expression(master, unreal.MaterialExpressionMultiply, -640, 40)
        mat_edit.connect_material_expressions(uv_node, "", mul_uv, "A")
        mat_edit.connect_material_expressions(tile_node, "", mul_uv, "B")

        tint_node = mat_edit.create_material_expression(master, unreal.MaterialExpressionVectorParameter, -420, -180)
        tint_node.set_editor_property("parameter_name", "WaterTint")
        tint_node.set_editor_property("default_value", unreal.LinearColor(0.08, 0.24, 0.24, 1.0))
        mat_edit.connect_material_property(tint_node, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

        rough_node = mat_edit.create_material_expression(master, unreal.MaterialExpressionScalarParameter, -420, 0)
        rough_node.set_editor_property("parameter_name", "Roughness")
        rough_node.set_editor_property("default_value", 0.12)
        mat_edit.connect_material_property(rough_node, "", unreal.MaterialProperty.MP_ROUGHNESS)

        spec_node = mat_edit.create_material_expression(master, unreal.MaterialExpressionScalarParameter, -420, 100)
        spec_node.set_editor_property("parameter_name", "Specular")
        spec_node.set_editor_property("default_value", 0.65)
        mat_edit.connect_material_property(spec_node, "", unreal.MaterialProperty.MP_SPECULAR)

        norm_node = mat_edit.create_material_expression(master, unreal.MaterialExpressionTextureSampleParameter2D, -420, 220)
        norm_node.set_editor_property("parameter_name", "NormalTex")
        norm_node.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        default_normal = unreal.EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultNormal")
        if default_normal:
            norm_node.set_editor_property("texture", default_normal)
        mat_edit.connect_material_expressions(mul_uv, "", norm_node, "UVs")
        mat_edit.connect_material_property(norm_node, "RGB", unreal.MaterialProperty.MP_NORMAL)

        mat_edit.recompile_material(master)
        unreal.EditorAssetLibrary.save_loaded_asset(master)

    mi_name = "MI_Water_Godavari"
    mi_path = f"{MAT_DEST}/{mi_name}"
    mi = unreal.EditorAssetLibrary.load_asset(mi_path)
    if not mi:
        mi = asset_tools.create_asset(mi_name, MAT_DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if mi:
        mi.set_editor_property("parent", master)
        mat_edit.set_material_instance_vector_parameter_value(mi, "WaterTint", unreal.LinearColor(0.07, 0.25, 0.24, 1.0))
        mat_edit.set_material_instance_scalar_parameter_value(mi, "Roughness", 0.12)
        mat_edit.set_material_instance_scalar_parameter_value(mi, "Specular", 0.65)
        mat_edit.set_material_instance_scalar_parameter_value(mi, "NormalTile", 8.0)
        if "tex_water_normal" in textures:
            mat_edit.set_material_instance_texture_parameter_value(mi, "NormalTex", textures["tex_water_normal"])
        unreal.EditorAssetLibrary.save_loaded_asset(mi)
        log(f"Prepared Mobile Forward water instance: {mi_path}")
    return mi


def create_material_instances(master_mat: object, textures: Dict[str, object]) -> Dict[str, object]:
    """Create lightweight MaterialInstanceConstant assets for each PBR texture group."""
    instances: Dict[str, object] = {}
    if not master_mat:
        return instances

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat_edit = unreal.MaterialEditingLibrary
    factory = unreal.MaterialInstanceConstantFactoryNew()

    for mi_name, albedo_key, normal_key, roughness, uv_tile in MATERIAL_DEFS:
        mi_path = f"{MAT_DEST}/{mi_name}"
        mi = unreal.EditorAssetLibrary.load_asset(mi_path)
        if not mi:
            mi = asset_tools.create_asset(mi_name, MAT_DEST, unreal.MaterialInstanceConstant, factory)
        if not mi:
            log_warn(f"Failed creating material instance: {mi_path}")
            continue

        mi.set_editor_property("parent", master_mat)
        mat_edit.set_material_instance_scalar_parameter_value(mi, "Roughness", roughness)
        mat_edit.set_material_instance_scalar_parameter_value(mi, "UVTile", uv_tile)

        if albedo_key in textures:
            mat_edit.set_material_instance_texture_parameter_value(mi, "BaseColorTex", textures[albedo_key])
        if normal_key and normal_key in textures:
            mat_edit.set_material_instance_texture_parameter_value(mi, "NormalTex", textures[normal_key])

        unreal.EditorAssetLibrary.save_loaded_asset(mi)
        instances[mi_name] = mi

    # Add specialized Mobile Forward water & masked-foliage materials
    water_mi = create_water_godavari_material(textures)
    if water_mi:
        instances["MI_Water_Godavari"] = water_mi

    foliage_mat = create_foliage_masked_material(textures)
    if foliage_mat:
        mi_path = f"{MAT_DEST}/MI_Foliage_Masked"
        foliage_mi = unreal.EditorAssetLibrary.load_asset(mi_path)
        if not foliage_mi:
            foliage_mi = asset_tools.create_asset("MI_Foliage_Masked", MAT_DEST, unreal.MaterialInstanceConstant, factory)
        if foliage_mi:
            foliage_mi.set_editor_property("parent", foliage_mat)
            if "tex_foliage_leaf_card" in textures:
                mat_edit.set_material_instance_texture_parameter_value(foliage_mi, "LeafCardTex", textures["tex_foliage_leaf_card"])
            unreal.EditorAssetLibrary.save_loaded_asset(foliage_mi)
            instances["MI_Foliage_Masked"] = foliage_mi

    log(f"Prepared {len(instances)} Mobile Forward material instances in {MAT_DEST}")
    return instances


def build_fbx_import_options(is_skeletal: bool) -> object:
    options = unreal.FbxImportUI()
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_textures", False)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_animations", False)

    if is_skeletal:
        options.set_editor_property("import_as_skeletal", True)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        skel_opts = options.skeletal_mesh_import_data
        skel_opts.set_editor_property("import_mesh_lo_ds", True)
        skel_opts.set_editor_property("import_morph_targets", False)
    else:
        options.set_editor_property("import_as_skeletal", False)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        static_opts = options.static_mesh_import_data
        static_opts.set_editor_property("auto_generate_collision", False)
        static_opts.set_editor_property("one_convex_hull_per_ucx", True)
        static_opts.set_editor_property("import_mesh_lo_ds", True)
        static_opts.set_editor_property("combine_meshes", False)
        static_opts.set_editor_property("generate_lightmap_u_vs", True)

    return options


def import_meshes(project_root: pathlib.Path, manifest: Dict) -> Dict[str, object]:
    """Import all FBX meshes with skeletal vs static detection from asset_manifest.json."""
    tasks = []
    expected: Dict[str, Tuple[str, bool]] = {}

    for entry in manifest.get("assets", []):
        asset_id = entry["asset_id"]
        rel_fbx = entry.get("exports", {}).get("fbx", "")
        abs_fbx = (project_root / rel_fbx).resolve()
        if not abs_fbx.is_file():
            log_warn(f"FBX missing for {asset_id}: {abs_fbx}")
            continue

        category = entry.get("category", "prop")
        dest_dir = CATEGORY_DEST_MAP.get(category, "/Game/Props")
        ensure_directory(dest_dir)
        is_skeletal = int(entry.get("bone_count", 0)) > 0

        task = unreal.AssetImportTask()
        task.filename = str(abs_fbx)
        task.destination_path = dest_dir
        task.destination_name = asset_id
        task.automated = True
        task.replace_existing = True
        task.save = True
        task.options = build_fbx_import_options(is_skeletal)
        tasks.append(task)
        expected[asset_id] = (f"{dest_dir}/{asset_id}", is_skeletal)

    run_asset_import_tasks(tasks)

    loaded: Dict[str, object] = {}
    for asset_id, (obj_path, is_skeletal) in expected.items():
        mesh = unreal.EditorAssetLibrary.load_asset(obj_path)
        if mesh:
            loaded[asset_id] = mesh
            log(f"Imported {'SkeletalMesh' if is_skeletal else 'StaticMesh'}: {obj_path}")
        else:
            log_warn(f"Failed loading imported mesh: {obj_path}")

    log(f"Imported {len(loaded)}/{len(expected)} FBX meshes")
    return loaded


def get_actor_subsystem():
    if hasattr(unreal, "get_editor_subsystem") and hasattr(unreal, "EditorActorSubsystem"):
        return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    return None


def spawn_actor(actor_cls, location: Tuple[float, float, float], rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0), label: str = ""):
    loc = unreal.Vector(location[0], location[1], location[2])
    # Always pass explicit keyword args — UE Python Rotator positional order is (roll, pitch, yaw).
    rot = unreal.Rotator(pitch=rotation[0], yaw=rotation[1], roll=rotation[2])
    subsys = get_actor_subsystem()
    if subsys:
        actor = subsys.spawn_actor_from_class(actor_cls, loc, rot)
    else:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(actor_cls, loc, rot)
    if actor and label:
        actor.set_actor_label(label)
    return actor


def spawn_diya_point_light(location: Tuple[float, float, float], label: str, intensity: float = 1200.0, radius: float = 340.0):
    """Unshadowed warm amber diya accent light tailored for low Mobile Forward shader cost."""
    pt = spawn_actor(unreal.PointLight, location, (0.0, 0.0, 0.0), label)
    if pt:
        lc = pt.light_component
        lc.set_editor_property("mobility", unreal.ComponentMobility.STATIONARY)
        lc.set_editor_property("intensity", intensity)
        # Always pass explicit keyword args — UE Python Color positional order is (b, g, r, a).
        lc.set_editor_property("light_color", unreal.Color(r=255, g=174, b=82, a=255))
        lc.set_editor_property("attenuation_radius", radius)
        lc.set_editor_property("cast_shadows", False)
    return pt


def place_static_mesh(
    meshes: Dict[str, object],
    asset_id: str,
    location: Tuple[float, float, float],
    rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
    label: str = "",
    material: Optional[object] = None,
):
    mesh = meshes.get(asset_id)
    if not mesh:
        return None
    actor = spawn_actor(unreal.StaticMeshActor, location, rotation, label or asset_id)
    if actor:
        comp = actor.static_mesh_component
        comp.set_static_mesh(mesh)
        actor.set_actor_scale3d(unreal.Vector(scale[0], scale[1], scale[2]))
        if material:
            comp.set_material(0, material)
    return actor


def place_skeletal_mesh(
    meshes: Dict[str, object],
    asset_id: str,
    location: Tuple[float, float, float],
    rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    label: str = "",
):
    mesh = meshes.get(asset_id)
    if not mesh:
        return None
    actor = spawn_actor(unreal.SkeletalMeshActor, location, rotation, label or asset_id)
    if actor:
        actor.skeletal_mesh_component.set_skeletal_mesh_asset(mesh)
    return actor


def setup_golden_hour_atmosphere() -> None:
    """Configure Mobile Forward golden-hour lighting, river mist, and mobile-safe PostProcessVolume."""
    # Warm morning/late-afternoon sun with tuned CSM distance for hero clarity
    sun = spawn_actor(unreal.DirectionalLight, (0.0, 0.0, 2000.0), (-22.0, 42.0, 0.0), "Light_GoldenHourSun")
    if sun:
        lc = sun.light_component
        lc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        lc.set_editor_property("intensity", 7.2)
        lc.set_editor_property("light_color", unreal.Color(r=255, g=224, b=178, a=255))
        lc.set_editor_property("use_temperature", True)
        lc.set_editor_property("temperature", 4600.0)
        lc.set_editor_property("atmosphere_sun_light", True)
        lc.set_editor_property("dynamic_shadow_distance_movable_light", 2800.0)
        lc.set_editor_property("num_dynamic_shadow_cascades", 2)

    sky = spawn_actor(unreal.SkyAtmosphere, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), "Sky_Panchavati")
    if sky and hasattr(sky, "get_component_by_class"):
        sky_comp = sky.get_component_by_class(unreal.SkyAtmosphereComponent)
        if sky_comp:
            sky_comp.set_editor_property("mie_scattering_scale", 0.0085)
            sky_comp.set_editor_property("mie_anisotropy", 0.80)

    sky_light = spawn_actor(unreal.SkyLight, (0.0, 0.0, 1000.0), (0.0, 0.0, 0.0), "SkyLight_CoolFill")
    if sky_light:
        slc = sky_light.light_component
        slc.set_editor_property("intensity", 1.15)
        slc.set_editor_property("light_color", unreal.Color(r=208, g=224, b=248, a=255))
        slc.set_editor_property("real_time_capture", True)

    fog = spawn_actor(unreal.ExponentialHeightFog, (0.0, 0.0, 160.0), (0.0, 0.0, 0.0), "Fog_RiverMorningMist")
    if fog:
        fc = fog.component
        fc.set_editor_property("fog_density", 0.015)
        fc.set_editor_property("fog_height_falloff", 0.30)
        fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.95, 0.78, 0.54, 1.0))

    # Mobile-safe unbound PostProcessVolume:
    # NOTE: With r.MobileHDR=False in DefaultEngine.ini (Mobile LDR Forward path), HDR bloom,
    # auto-exposure, and full filmic grading are skipped on low/mid devices. Subtle warmth &
    # vignette settings here remain staged cleanly for Android_High or editor HDR preview.
    ppv = spawn_actor(unreal.PostProcessVolume, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), "PPV_Panchavati_GoldenGrade")
    if ppv:
        ppv.set_editor_property("unbound", True)
        settings = ppv.get_editor_property("settings")
        settings.set_editor_property("override_vignette_intensity", True)
        settings.set_editor_property("vignette_intensity", 0.25)
        settings.set_editor_property("override_color_saturation", True)
        settings.set_editor_property("color_saturation", unreal.Vector4(1.06, 1.03, 0.96, 1.0))
        settings.set_editor_property("override_white_temp", True)
        settings.set_editor_property("white_temp", 6100.0)
        ppv.set_editor_property("settings", settings)


def build_panchavati_level(meshes: Dict[str, object], materials: Dict[str, object]) -> None:
    """Create /Game/Maps/Panchavati_VerticalSlice with lighting, assets, AI markers, and GameMode."""
    ensure_directory("/Game/Maps")
    level_subsys = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem) if hasattr(unreal, "LevelEditorSubsystem") else None
    if level_subsys:
        level_subsys.new_level(MAP_PACKAGE_PATH)
    else:
        unreal.EditorLevelLibrary.new_level(MAP_PACKAGE_PATH)

    # Configure WorldSettings override -> /Script/Ramayana.PanchavatiGameMode
    world = unreal.EditorLevelLibrary.get_editor_world()
    if world:
        gm_class = unreal.load_class(None, "/Script/Ramayana.PanchavatiGameMode")
        if gm_class:
            world.get_world_settings().set_editor_property("default_game_mode", gm_class)
            log("Set WorldSettings GameMode override to /Script/Ramayana.PanchavatiGameMode")
        else:
            log_warn("PanchavatiGameMode C++ class not yet compiled — assign in WorldSettings after building RamayanaEditor.")

    setup_golden_hour_atmosphere()

    # 500x500 m baseline ground plane (UE units are cm -> Plane is 100x100 cm, so scale 500)
    plane_mesh = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Plane")
    if plane_mesh:
        ground = spawn_actor(unreal.StaticMeshActor, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), "Terrain_Panchavati_BasePlane")
        if ground:
            ground.static_mesh_component.set_static_mesh(plane_mesh)
            ground.set_actor_scale3d(unreal.Vector(500.0, 500.0, 1.0))
            if "MI_ForestGround" in materials:
                ground.static_mesh_component.set_material(0, materials["MI_ForestGround"])

        # Lightweight Godavari river ribbon plane with MI_Water_Godavari
        if "MI_Water_Godavari" in materials:
            river = spawn_actor(unreal.StaticMeshActor, (0.0, 1950.0, -4.0), (0.0, -6.0, 0.0), "Water_Godavari_RiverRibbon")
            if river:
                river.static_mesh_component.set_static_mesh(plane_mesh)
                river.set_actor_scale3d(unreal.Vector(420.0, 26.0, 1.0))
                river.static_mesh_component.set_material(0, materials["MI_Water_Godavari"])

    # Primary Architecture & Landmarks (UE coordinates in cm: 1 m = 100 cm)
    place_static_mesh(meshes, "SM_Arch_HermitageHut", (0.0, 0.0, 0.0), (0.0, 15.0, 0.0), label="Hermitage_Hut_Main")
    place_static_mesh(meshes, "SM_Arch_StoneGate", (-1200.0, -400.0, 0.0), (0.0, 90.0, 0.0), label="StoneGate_Entrance")
    place_static_mesh(meshes, "SM_Arch_StoneGate", (2400.0, 400.0, 0.0), (0.0, -75.0, 0.0), label="StoneGate_Clearing")
    place_static_mesh(meshes, "SM_Env_WaterfallCliff", (-1800.0, 3200.0, 0.0), (0.0, -145.0, 0.0), label="Waterfall_Godavari")

    # Camp props & unshadowed warm amber diya accent lights (Hermitage veranda + StoneGate plinths)
    place_static_mesh(meshes, "SM_Prop_Diya", (-180.0, -240.0, 20.0), label="Diya_Veranda_L")
    place_static_mesh(meshes, "SM_Prop_Diya", (180.0, -240.0, 20.0), label="Diya_Veranda_R")
    spawn_diya_point_light((-180.0, -240.0, 52.0), "PtLight_Diya_Veranda_L", intensity=1100.0, radius=320.0)
    spawn_diya_point_light((180.0, -240.0, 52.0), "PtLight_Diya_Veranda_R", intensity=1100.0, radius=320.0)
    spawn_diya_point_light((-1265.0, -270.0, 65.0), "PtLight_Diya_Gate_L", intensity=900.0, radius=260.0)
    spawn_diya_point_light((-1265.0, -530.0, 65.0), "PtLight_Diya_Gate_R", intensity=900.0, radius=260.0)

    place_static_mesh(meshes, "SM_Prop_ClayPot", (340.0, -180.0, 0.0), label="ClayPot_Camp_01")
    place_static_mesh(meshes, "SM_Prop_ClayPot", (385.0, -135.0, 0.0), (0.0, 40.0, 0.0), (0.85, 0.85, 0.85), label="ClayPot_Camp_02")
    place_static_mesh(meshes, "SM_Prop_KodandaBow", (-240.0, -110.0, 0.0), (0.0, 30.0, 0.0), label="Prop_KodandaBow_Ref")
    place_static_mesh(meshes, "SM_Prop_Quiver", (-260.0, -85.0, 0.0), label="Prop_Quiver_Ref")
    place_static_mesh(meshes, "SM_Prop_Arrow", (-220.0, -70.0, 0.0), (0.0, 12.0, 0.0), label="Prop_Arrow_Ref")

    # Banyan & Sal forest ring framing the Panchavati clearing
    for i in range(12):
        angle = (2.0 * math.pi * i) / 12.0
        radius = 2800.0 + (i % 3) * 600.0
        tx = math.cos(angle) * radius
        ty = math.sin(angle) * radius
        tree_id = "SM_Env_BanyanTree" if i % 3 == 0 else "SM_Env_SalTree"
        s = 0.9 + (i % 4) * 0.12
        place_static_mesh(meshes, tree_id, (tx, ty, 0.0), (0.0, i * 31.0, 0.0), (s, s, s), label=f"{tree_id}_{i:02d}")

    # Riverbank rock clusters
    rock_coords = [
        (-950.0, 1400.0), (-500.0, 1650.0), (200.0, 1800.0),
        (900.0, 1550.0), (1450.0, 1200.0), (-1400.0, 2100.0),
    ]
    for idx, (rx, ry) in enumerate(rock_coords):
        s = 0.8 + (idx % 3) * 0.25
        place_static_mesh(meshes, "SM_Env_RiverRock", (rx, ry, -10.0), (0.0, idx * 47.0, 0.0), (s, s, s), label=f"RiverRock_{idx:02d}")

    # PlayerStart (Rama spawn checkpoint) & companion/enemy placement markers
    player_start = spawn_actor(unreal.PlayerStart, (-1650.0, -400.0, 100.0), (0.0, 0.0, 0.0), "PlayerStart_Rama")
    if player_start:
        player_start.tags = [unreal.Name("CP_PANCHAVATI_START")]

    place_skeletal_mesh(meshes, "SM_NPC_Lakshmana", (-180.0, -520.0, 0.0), (0.0, 90.0, 0.0), label="NPC_Lakshmana_Companion")
    place_skeletal_mesh(meshes, "SM_Enemy_Scout", (3200.0, 150.0, 0.0), (0.0, 180.0, 0.0), label="Enemy_Scout_01")
    place_skeletal_mesh(meshes, "SM_Enemy_Brute", (3550.0, 480.0, 0.0), (0.0, 195.0, 0.0), label="Enemy_Brute_01")
    place_skeletal_mesh(meshes, "SM_Enemy_Archer", (3850.0, -120.0, 0.0), (0.0, 165.0, 0.0), label="Enemy_Archer_01")

    # Reference framing cameras matching asset_manifest.json
    spawn_actor(unreal.CameraActor, (-2400.0, -1200.0, 480.0), (-10.0, 22.0, 0.0), "CAM_Establishing")
    spawn_actor(unreal.CameraActor, (-2050.0, -460.0, 185.0), (-5.0, 2.0, 0.0), "CAM_ThirdPerson_Gameplay")
    spawn_actor(unreal.CameraActor, (0.0, -3200.0, 2600.0), (-38.0, 90.0, 0.0), "CAM_Aerial_Overview")

    if level_subsys:
        level_subsys.save_current_level()
    else:
        unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorAssetLibrary.save_directory("/Game/", only_if_is_dirty=True, recursive=True)
    log(f"Saved vertical slice level: {MAP_PACKAGE_PATH}")


def main() -> int:
    if unreal is None:
        log_warn("Not running inside Unreal Engine Python environment. Exiting cleanly (unexecuted).")
        return 0

    project_root = get_project_root()
    log(f"Starting Panchavati import from project root: {project_root}")
    manifest = load_manifest(project_root)

    textures = import_textures(project_root, manifest)
    import_ui_icons(project_root)
    master_mat = create_master_mobile_material()
    materials = create_material_instances(master_mat, textures)
    meshes = import_meshes(project_root, manifest)
    build_panchavati_level(meshes, materials)

    log("Panchavati vertical slice import and map build finished.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
