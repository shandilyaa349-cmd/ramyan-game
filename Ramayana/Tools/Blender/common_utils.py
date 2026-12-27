"""
Shared utilities for the Ramayana — The Divine Journey Blender 4.x asset pipeline.

Provides:
- Blender 4.0 / 4.1 / 4.2+ API compatibility helpers
- Procedural tileable PBR texture generation (numpy + bpy.data.images, zero extra deps)
- Principled BSDF earthy natural material builders
- Grounding, transform, UV projection, LOD decimation, and UCX collision helpers
- Manifest measurement (tris, verts, bbox, dimensions, bones, max influences, UVs, textures)
- GLB and FBX export helpers
"""

import json
import math
import os
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector


# ---------------------------------------------------------------------------
# Path Resolution
# ---------------------------------------------------------------------------

def get_project_paths() -> Dict[str, str]:
    """Return canonical directory paths inside Ramayana/."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    ramayana_root = os.path.abspath(os.path.join(script_dir, "..", ".."))
    paths = {
        "root": ramayana_root,
        "tools_blender": script_dir,
        "art_blend": os.path.join(ramayana_root, "ArtSource", "Blender"),
        "art_exports": os.path.join(ramayana_root, "ArtSource", "Exports"),
        "art_textures": os.path.join(ramayana_root, "ArtSource", "Textures"),
        "art_renders": os.path.join(ramayana_root, "ArtSource", "Renders"),
    }
    for key in ("art_blend", "art_exports", "art_textures", "art_renders"):
        os.makedirs(paths[key], exist_ok=True)
    return paths


# ---------------------------------------------------------------------------
# Scene & Collection Utilities
# ---------------------------------------------------------------------------

def clear_scene() -> None:
    """Reset the Blender scene to a clean empty state."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def get_or_create_collection(name: str, parent: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_exclusively(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    for existing in list(obj.users_collection):
        existing.objects.unlink(obj)
    col.objects.link(obj)


def set_active(obj: bpy.types.Object) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def set_smooth_shading(obj: bpy.types.Object, smooth: bool = True, angle_deg: float = 42.0, auto_smooth: bool = True) -> None:
    """Blender 4.0/4.1+ safe smooth shading."""
    if obj.type != "MESH" or obj.data is None:
        return
    mesh = obj.data
    values = [smooth] * len(mesh.polygons)
    if values:
        mesh.polygons.foreach_set("use_smooth", values)
    # Blender 4.0 has use_auto_smooth; 4.1+ removed it.
    if hasattr(mesh, "use_auto_smooth"):
        mesh.use_auto_smooth = bool(smooth and auto_smooth)
        if smooth and auto_smooth:
            mesh.auto_smooth_angle = math.radians(angle_deg)
    mesh.update()


def apply_transforms(obj: bpy.types.Object, location: bool = False, rotation: bool = True, scale: bool = True) -> None:
    set_active(obj)
    bpy.ops.object.transform_apply(location=location, rotation=rotation, scale=scale)


def ensure_box_uv(obj: bpy.types.Object, scale: float = 1.0) -> None:
    """Assign deterministic tri-planar/box-projected UVs in bmesh (headless-safe, fast)."""
    if obj.type != "MESH" or obj.data is None:
        return
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def world_bbox(obj_list: List[bpy.types.Object]) -> Tuple[Vector, Vector]:
    """Compute combined evaluated world-space AABB for a list of mesh objects."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mins = Vector((float("inf"), float("inf"), float("inf")))
    maxs = Vector((float("-inf"), float("-inf"), float("-inf")))
    found = False
    for obj in obj_list:
        if obj.type != "MESH":
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        for corner in eval_obj.bound_box:
            wc = eval_obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
            found = True
    if not found:
        return Vector((0, 0, 0)), Vector((0, 0, 0))
    return mins, maxs


def ground_objects_to_z(obj_list: List[bpy.types.Object], target_z: float = 0.0) -> float:
    """Shift a hierarchy of root objects so the lowest mesh vertex sits flush at target_z."""
    meshes = [o for o in obj_list if o.type == "MESH"]
    if not meshes:
        return 0.0
    mins, _ = world_bbox(meshes)
    dz = target_z - mins.z
    roots = [o for o in obj_list if o.parent is None or o.parent not in obj_list]
    for root in roots:
        root.location.z += dz
    bpy.context.view_layer.update()
    return dz


def join_meshes(mesh_objs: List[bpy.types.Object], target_name: str, col: bpy.types.Collection) -> bpy.types.Object:
    """Join multiple mesh objects into a single clean mesh object preserving materials and UVs."""
    valid = [o for o in mesh_objs if o is not None and o.type == "MESH"]
    if not valid:
        raise ValueError(f"No valid meshes provided to join into {target_name}")
    bpy.ops.object.select_all(action="DESELECT")
    for o in valid:
        o.select_set(True)
    bpy.context.view_layer.objects.active = valid[0]
    if len(valid) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = target_name
    joined.data.name = target_name + "_Mesh"
    link_exclusively(joined, col)
    return joined


# ---------------------------------------------------------------------------
# Blender 4.x Principled BSDF Helpers
# ---------------------------------------------------------------------------

def set_bsdf_input(bsdf: bpy.types.Node, name: str, value) -> None:
    """Safely assign a Principled BSDF input accounting for Blender 3.x vs 4.x socket names."""
    aliases = {
        "Specular": ["Specular IOR Level", "Specular"],
        "Subsurface": ["Subsurface Weight", "Subsurface"],
        "Emission": ["Emission Color", "Emission"],
        "Transmission": ["Transmission Weight", "Transmission"],
        "Coat": ["Coat Weight", "Clearcoat"],
    }
    candidates = aliases.get(name, [name])
    for cand in candidates:
        if cand in bsdf.inputs:
            bsdf.inputs[cand].default_value = value
            return


# ---------------------------------------------------------------------------
# Procedural Tileable Texture Generation (numpy -> PNG)
# ---------------------------------------------------------------------------

def _tileable_fbm(size: int, base_freq: int = 4, octaves: int = 4, seed: int = 42) -> np.ndarray:
    """Generate smooth tileable fractional Brownian motion noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for o in range(octaves):
        freq = max(2, base_freq * (2 ** o))
        grid = rng.random((freq, freq), dtype=np.float32)
        y = np.linspace(0, freq, size, endpoint=False)
        x = np.linspace(0, freq, size, endpoint=False)
        yi = np.floor(y).astype(np.int32)
        xi = np.floor(x).astype(np.int32)
        yf = (y - yi)[:, None]
        xf = (x - xi)[None, :]
        # Smoothstep
        yf = yf * yf * (3.0 - 2.0 * yf)
        xf = xf * xf * (3.0 - 2.0 * xf)
        y1 = (yi + 1) % freq
        x1 = (xi + 1) % freq
        g00 = grid[yi[:, None], xi[None, :]]
        g10 = grid[yi[:, None], x1[None, :]]
        g01 = grid[y1[:, None], xi[None, :]]
        g11 = grid[y1[:, None], x1[None, :]]
        top = g00 * (1.0 - xf) + g10 * xf
        bot = g01 * (1.0 - xf) + g11 * xf
        layer = top * (1.0 - yf) + bot * yf
        acc += layer * amp
        norm += amp
        amp *= 0.5
    return np.clip(acc / max(norm, 1e-6), 0.0, 1.0)


def _height_to_normal(height: np.ndarray, strength: float = 3.0) -> np.ndarray:
    """Convert a tileable heightfield in [0,1] to tangent-space RGB normal map in [0,1]."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    rgb = np.stack([nx / length * 0.5 + 0.5, ny / length * 0.5 + 0.5, nz / length * 0.5 + 0.5], axis=-1)
    return np.clip(rgb, 0.0, 1.0).astype(np.float32)


def _save_png(rgb: np.ndarray, filepath: str, preserve_alpha: bool = False) -> str:
    """Save an (H, W, 3) or (H, W, 4) float32 array in [0,1] as PNG via Blender's image API."""
    h, w, c = rgb.shape
    has_alpha = preserve_alpha and c == 4
    if c == 3:
        alpha = np.ones((h, w, 1), dtype=np.float32)
        rgba = np.concatenate([np.clip(rgb, 0.0, 1.0), alpha], axis=-1)
    else:
        rgba = np.clip(rgb, 0.0, 1.0)
    img_name = os.path.basename(filepath)
    if img_name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[img_name])
    img = bpy.data.images.new(name=img_name, width=w, height=h, alpha=has_alpha)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return filepath


def _mix_colors(t: np.ndarray, c0: Tuple[float, float, float], c1: Tuple[float, float, float]) -> np.ndarray:
    a = np.array(c0, dtype=np.float32)[None, None, :]
    b = np.array(c1, dtype=np.float32)[None, None, :]
    return a * (1.0 - t[..., None]) + b * t[..., None]


def generate_all_textures(tex_dir: str) -> Dict[str, str]:
    """Generate earthy, natural, tileable PBR textures for Panchavati assets."""
    os.makedirs(tex_dir, exist_ok=True)
    generated: Dict[str, str] = {}

    # 1. Bark albedo + normal (1024)
    s_hi, s_lo = 1024, 512
    yy, xx = np.mgrid[0:s_hi, 0:s_hi].astype(np.float32) / s_hi
    ridge = 0.5 + 0.5 * np.sin((xx * 24.0 + _tileable_fbm(s_hi, 4, 4, 11) * 1.45) * 2.0 * math.pi)
    detail = _tileable_fbm(s_hi, 10, 4, 12)
    bark_h = np.clip(ridge * 0.62 + detail * 0.38, 0.0, 1.0)
    bark_rgb = _mix_colors(bark_h, (0.11, 0.07, 0.04), (0.31, 0.21, 0.13))
    moss_mask = np.clip((_tileable_fbm(s_hi, 5, 3, 13) - 0.60) * 3.0, 0.0, 1.0)
    bark_rgb = bark_rgb * (1.0 - moss_mask[..., None] * 0.58) + np.array([0.14, 0.23, 0.09], dtype=np.float32) * (moss_mask[..., None] * 0.58)
    generated["bark_albedo"] = _save_png(bark_rgb, os.path.join(tex_dir, "tex_bark_albedo.png"))
    generated["bark_normal"] = _save_png(_height_to_normal(bark_h, 4.8), os.path.join(tex_dir, "tex_bark_normal.png"))

    # 2. Sandstone ochre albedo + normal (1024) — carved relief grain, weathered lichen
    stone_n1 = _tileable_fbm(s_hi, 5, 5, 21)
    stone_n2 = _tileable_fbm(s_hi, 14, 4, 23)
    stone_strata = 0.5 + 0.5 * np.sin((yy * 3.0 + stone_n1 * 1.15) * 2.0 * math.pi)
    stone_h = np.clip(stone_n1 * 0.56 + stone_n2 * 0.32 + stone_strata * 0.12, 0.0, 1.0)
    # Subtle ashlar carved chisel grid lines
    chisel = np.minimum(np.abs(np.mod(yy * 4.0, 1.0) - 0.5), 0.5)
    chisel_line = np.clip((0.025 - (0.5 - chisel)) * 35.0, 0.0, 1.0)
    stone_h = np.clip(stone_h - chisel_line * 0.14, 0.0, 1.0)
    stone_rgb = _mix_colors(stone_h, (0.37, 0.27, 0.18), (0.66, 0.53, 0.37))
    lichen = np.clip((_tileable_fbm(s_hi, 9, 3, 22) - 0.64) * 2.9, 0.0, 1.0)
    stone_rgb = stone_rgb * (1.0 - lichen[..., None] * 0.34) + np.array([0.24, 0.29, 0.17], dtype=np.float32) * (lichen[..., None] * 0.34)
    generated["stone_albedo"] = _save_png(stone_rgb, os.path.join(tex_dir, "tex_stone_albedo.png"))
    generated["stone_normal"] = _save_png(_height_to_normal(stone_h, 3.8), os.path.join(tex_dir, "tex_stone_normal.png"))

    # 2b. Weathered dark granite / river stone albedo (512)
    dark_n = _tileable_fbm(s_lo, 6, 5, 27)
    dark_m = _tileable_fbm(s_lo, 10, 3, 28)
    dark_rgb = _mix_colors(dark_n * 0.7 + dark_m * 0.3, (0.18, 0.16, 0.13), (0.36, 0.31, 0.25))
    dmoss = np.clip((_tileable_fbm(s_lo, 7, 3, 29) - 0.60) * 3.0, 0.0, 1.0)
    dark_rgb = dark_rgb * (1.0 - dmoss[..., None] * 0.52) + np.array([0.15, 0.24, 0.10], dtype=np.float32) * (dmoss[..., None] * 0.52)
    generated["stone_dark_albedo"] = _save_png(dark_rgb, os.path.join(tex_dir, "tex_stone_dark_albedo.png"))

    # 2c. Hand-thrown terracotta clay albedo (512)
    tc_n = _tileable_fbm(s_lo, 6, 4, 34)
    tc_rgb = _mix_colors(tc_n, (0.44, 0.19, 0.10), (0.66, 0.31, 0.16))
    generated["terracotta_albedo"] = _save_png(tc_rgb, os.path.join(tex_dir, "tex_terracotta_albedo.png"))

    # 3. Palm thatch albedo (1024)
    straw = 0.5 + 0.5 * np.sin((xx * 72.0 + _tileable_fbm(s_hi, 6, 3, 31) * 0.85) * 2.0 * math.pi)
    tiers = np.mod(yy * 7.0, 1.0)
    tier_shadow = np.clip(tiers * 3.5, 0.40, 1.0)
    thatch_t = np.clip(straw * 0.52 + _tileable_fbm(s_hi, 8, 3, 32) * 0.48, 0.0, 1.0)
    thatch_rgb = _mix_colors(thatch_t, (0.27, 0.19, 0.09), (0.64, 0.49, 0.25)) * tier_shadow[..., None]
    generated["thatch_albedo"] = _save_png(thatch_rgb, os.path.join(tex_dir, "tex_thatch_albedo.png"))

    # 4. Mud / terracotta plaster wall albedo (1024)
    mud_n = _tileable_fbm(s_hi, 6, 5, 41)
    mud_n2 = _tileable_fbm(s_hi, 18, 3, 42)
    mud_rgb = _mix_colors(mud_n * 0.72 + mud_n2 * 0.28, (0.48, 0.34, 0.21), (0.71, 0.56, 0.38))
    generated["mud_plaster_albedo"] = _save_png(mud_rgb, os.path.join(tex_dir, "tex_mud_plaster_albedo.png"))

    # 5. Teak wood plank albedo (1024)
    grain = 0.5 + 0.5 * np.sin((xx * 20.0 + _tileable_fbm(s_hi, 4, 4, 51) * 1.25) * 2.0 * math.pi)
    wood_rgb = _mix_colors(grain * 0.65 + _tileable_fbm(s_hi, 8, 3, 52) * 0.35, (0.14, 0.08, 0.04), (0.35, 0.20, 0.10))
    generated["wood_albedo"] = _save_png(wood_rgb, os.path.join(tex_dir, "tex_wood_plank_albedo.png"))

    # 6. Saffron silk/cotton weave WITH vertical pleat shade & golden zari lotus hem border (1024)
    yw, xw = np.mgrid[0:s_lo, 0:s_lo].astype(np.float32) / s_lo
    weave_hi = 0.5 + 0.25 * np.sin(xx * 180.0 * 2.0 * math.pi) + 0.25 * np.sin(yy * 180.0 * 2.0 * math.pi)
    pleat_hi = 0.85 + 0.15 * np.sin(xx * 14.0 * 2.0 * math.pi)
    saff_t = np.clip(weave_hi * 0.28 + _tileable_fbm(s_hi, 6, 3, 61) * 0.72, 0.0, 1.0)
    saff_rgb = _mix_colors(saff_t, (0.72, 0.26, 0.05), (0.95, 0.50, 0.11)) * pleat_hi[..., None]
    # Ornate golden zari woven border near bottom hem (yy < 0.16)
    zari_band = ((yy > 0.03) & (yy < 0.14)).astype(np.float32)
    zari_edge = (((yy > 0.02) & (yy < 0.04)) | ((yy > 0.125) & (yy < 0.145))).astype(np.float32)
    diamond = (np.abs(np.mod(xx * 24.0, 1.0) - 0.5) + np.abs(np.mod((yy - 0.03) * 18.0, 1.0) - 0.5) < 0.36).astype(np.float32)
    crimson_band = ((yy > 0.035) & (yy < 0.13)).astype(np.float32)
    saff_rgb = saff_rgb * (1.0 - crimson_band[..., None] * 0.72) + np.array([0.48, 0.08, 0.06], dtype=np.float32) * (crimson_band[..., None] * 0.72)
    gold_mask = np.clip(zari_edge + zari_band * diamond * 0.92, 0.0, 1.0)
    saff_rgb = saff_rgb * (1.0 - gold_mask[..., None]) + np.array([0.89, 0.69, 0.24], dtype=np.float32) * gold_mask[..., None]
    generated["fabric_saffron_albedo"] = _save_png(saff_rgb, os.path.join(tex_dir, "tex_fabric_saffron_albedo.png"))

    # 7. Ochre-cream cotton fabric weave WITH forest-green & golden zari border (1024)
    ochre_t = np.clip(weave_hi * 0.28 + _tileable_fbm(s_hi, 6, 3, 62) * 0.72, 0.0, 1.0)
    ochre_rgb = _mix_colors(ochre_t, (0.64, 0.46, 0.24), (0.88, 0.75, 0.50)) * pleat_hi[..., None]
    ochre_rgb = ochre_rgb * (1.0 - crimson_band[..., None] * 0.75) + np.array([0.11, 0.32, 0.17], dtype=np.float32) * (crimson_band[..., None] * 0.75)
    ochre_rgb = ochre_rgb * (1.0 - gold_mask[..., None]) + np.array([0.86, 0.66, 0.22], dtype=np.float32) * gold_mask[..., None]
    generated["fabric_ochre_albedo"] = _save_png(ochre_rgb, os.path.join(tex_dir, "tex_fabric_ochre_albedo.png"))

    # 8. Enemy charcoal-crimson woven cloth (512)
    weave = 0.5 + 0.25 * np.sin(xw * 120.0 * 2.0 * math.pi) + 0.25 * np.sin(yw * 120.0 * 2.0 * math.pi)
    enemy_t = np.clip(weave * 0.3 + _tileable_fbm(s_lo, 7, 3, 63) * 0.7, 0.0, 1.0)
    enemy_rgb = _mix_colors(enemy_t, (0.13, 0.06, 0.06), (0.44, 0.11, 0.09))
    generated["fabric_enemy_albedo"] = _save_png(enemy_rgb, os.path.join(tex_dir, "tex_fabric_enemy_albedo.png"))

    # 9. Forest moss ground albedo (1024) — lush moss, dark soil patches, fallen golden leaves
    g1 = _tileable_fbm(s_hi, 6, 5, 71)
    g2 = _tileable_fbm(s_hi, 12, 4, 72)
    ground_rgb = _mix_colors(g1, (0.11, 0.18, 0.07), (0.28, 0.34, 0.12))
    soil_mask = np.clip((g2 - 0.55) * 2.6, 0.0, 1.0)
    ground_rgb = ground_rgb * (1.0 - soil_mask[..., None] * 0.65) + np.array([0.26, 0.18, 0.10], dtype=np.float32) * (soil_mask[..., None] * 0.65)
    leaf_mask = np.clip((_tileable_fbm(s_hi, 26, 2, 73) - 0.76) * 5.2, 0.0, 1.0)
    ground_rgb = ground_rgb * (1.0 - leaf_mask[..., None] * 0.58) + np.array([0.52, 0.31, 0.10], dtype=np.float32) * (leaf_mask[..., None] * 0.58)
    generated["forest_ground_albedo"] = _save_png(ground_rgb, os.path.join(tex_dir, "tex_forest_ground_albedo.png"))

    # 10. River jade water albedo + normal (512)
    wn1 = _tileable_fbm(s_lo, 6, 4, 81)
    wn2 = 0.5 + 0.5 * np.sin((yw * 16.0 + wn1 * 1.1) * 2.0 * math.pi)
    wh = np.clip(wn1 * 0.6 + wn2 * 0.4, 0.0, 1.0)
    water_rgb = _mix_colors(wh, (0.05, 0.19, 0.18), (0.14, 0.38, 0.34))
    generated["water_albedo"] = _save_png(water_rgb, os.path.join(tex_dir, "tex_water_albedo.png"))
    generated["water_normal"] = _save_png(_height_to_normal(wh, 1.4), os.path.join(tex_dir, "tex_water_normal.png"))

    # 11. Waterfall vertical jade-and-foam streaks (512)
    wf_n = _tileable_fbm(s_lo, 6, 4, 91)
    wf_streak = 0.5 + 0.5 * np.sin((xw * 22.0 + wf_n * 1.35) * 2.0 * math.pi)
    wf_t = np.clip(wf_streak * 0.58 + wf_n * 0.42, 0.0, 1.0)
    wf_rgb = _mix_colors(wf_t, (0.20, 0.46, 0.46), (0.72, 0.84, 0.84))
    generated["waterfall_albedo"] = _save_png(wf_rgb, os.path.join(tex_dir, "tex_waterfall_albedo.png"))

    # 12. Marigold garland festive texture (512)
    mg_puff = 0.5 + 0.5 * np.sin(xw * 18.0 * 2.0 * math.pi) * np.sin(yw * 18.0 * 2.0 * math.pi)
    mg_t = np.clip(mg_puff * 0.65 + _tileable_fbm(s_lo, 8, 3, 95) * 0.35, 0.0, 1.0)
    mg_rgb = _mix_colors(mg_t, (0.82, 0.30, 0.03), (0.98, 0.68, 0.08))
    generated["marigold_albedo"] = _save_png(mg_rgb, os.path.join(tex_dir, "tex_marigold_albedo.png"))

    # 13. Painted expressive stylized-realistic character face textures (1024 / 512)
    def paint_face(size: int, base_col, blush_col, eye_col, has_tilak: bool, tilak_style: str = "rama", fierce: bool = False) -> np.ndarray:
        fy, fx = np.mgrid[0:size, 0:size].astype(np.float32) / size
        skin_n = _tileable_fbm(size, 6, 3, 121 if not fierce else 129)
        img = np.ones((size, size, 3), dtype=np.float32) * np.array(base_col, dtype=np.float32)[None, None, :]
        img *= (0.94 + 0.12 * skin_n)[..., None]

        # Subtle sculpted forehead & nose-bridge highlight + jaw/cheek contour
        for cx, cy, sx, sy, strength, col in (
            (0.50, 0.72, 0.22, 0.14, 0.14, (1.0, 0.96, 0.90)),  # forehead warmth
            (0.50, 0.44, 0.05, 0.16, 0.16, (1.0, 0.96, 0.90)),  # nose bridge highlight
            (0.32, 0.38, 0.12, 0.09, 0.22, blush_col),           # left cheek warmth
            (0.68, 0.38, 0.12, 0.09, 0.22, blush_col),           # right cheek warmth
            (0.50, 0.14, 0.34, 0.12, 0.20, (0.08, 0.05, 0.05)),  # chin/jaw shadow
        ):
            g = np.exp(-(((fx - cx) / sx) ** 2 + ((fy - cy) / sy) ** 2)) * strength
            if col[0] > 0.9:
                img = img * (1.0 - g[..., None]) + np.clip(img * 1.25, 0.0, 1.0) * g[..., None]
            else:
                img = img * (1.0 - g[..., None]) + np.array(col, dtype=np.float32)[None, None, :] * g[..., None]

        # Soft eye socket shade + expressive lotus-shaped eyes + irises + catchlights + arched brows
        for sgn in (-1.0, 1.0):
            ex = 0.50 + sgn * 0.165
            ey = 0.535
            # Socket shadow
            sock = np.exp(-(((fx - ex) / 0.10) ** 2 + ((fy - ey) / 0.058) ** 2)) * (0.28 if fierce else 0.14)
            img = img * (1.0 - sock[..., None]) + np.array([0.08, 0.06, 0.06], dtype=np.float32) * sock[..., None]
            # Sclera almond shape
            dx = (fx - ex) / 0.082
            dy = (fy - ey) / (0.032 * np.maximum(0.1, 1.0 - 0.55 * dx * dx))
            sclera = np.clip((1.0 - (dx * dx + dy * dy)) * 6.0, 0.0, 1.0)
            sclera_col = (0.90, 0.80, 0.72) if fierce else (0.93, 0.90, 0.87)
            img = img * (1.0 - sclera[..., None]) + np.array(sclera_col, dtype=np.float32) * sclera[..., None]
            # Iris + pupil
            ir_d = np.sqrt(((fx - ex) / 0.035) ** 2 + ((fy - ey) / 0.032) ** 2)
            iris = np.clip((1.0 - ir_d) * 7.0, 0.0, 1.0)
            img = img * (1.0 - iris[..., None]) + np.array(eye_col, dtype=np.float32) * iris[..., None]
            pup_d = np.sqrt(((fx - ex) / 0.017) ** 2 + ((fy - ey) / 0.016) ** 2)
            pupil = np.clip((1.0 - pup_d) * 9.0, 0.0, 1.0)
            img = img * (1.0 - pupil[..., None]) + np.array([0.03, 0.03, 0.04], dtype=np.float32) * pupil[..., None]
            # Specular eye catchlight
            glint = np.clip((1.0 - np.sqrt(((fx - (ex + 0.011)) / 0.008) ** 2 + ((fy - (ey + 0.010)) / 0.008) ** 2)) * 8.0, 0.0, 1.0)
            img = np.clip(img + glint[..., None] * 0.85, 0.0, 1.0)
            # Upper lash liner
            lash_y = ey + 0.029 * np.maximum(0.0, 1.0 - 0.55 * dx * dx)
            lash = np.clip((1.0 - np.abs(fy - lash_y) / 0.010) * 3.0, 0.0, 1.0) * (np.abs(dx) < 1.12).astype(np.float32)
            img = img * (1.0 - lash[..., None] * 0.9) + np.array([0.04, 0.03, 0.03], dtype=np.float32) * (lash[..., None] * 0.9)
            # Graceful arched eyebrows (fierce angled down toward center for Rakshasa)
            if fierce:
                brow_y = 0.618 + 0.030 * ((fx - ex) * sgn * 8.0)
            else:
                brow_y = 0.630 - 0.018 * ((fx - ex) / 0.095) ** 2
            brow = np.clip((1.0 - np.abs(fy - brow_y) / 0.013) * 3.0, 0.0, 1.0) * (np.abs(fx - ex) < 0.098).astype(np.float32)
            img = img * (1.0 - brow[..., None] * 0.88) + np.array([0.05, 0.04, 0.04], dtype=np.float32) * (brow[..., None] * 0.88)

        # Serene lips (warm muted terracotta-rose)
        lx = (fx - 0.50) / 0.088
        ly = (fy - 0.285) / 0.026
        lip = np.clip((1.0 - (lx * lx + ly * ly)) * 4.5, 0.0, 1.0)
        lip_col = (0.34, 0.16, 0.15) if fierce else (0.58, 0.28, 0.26)
        img = img * (1.0 - lip[..., None] * 0.72) + np.array(lip_col, dtype=np.float32) * (lip[..., None] * 0.72)
        mouth_line = np.clip((1.0 - np.abs(fy - 0.285) / 0.005) * 2.5, 0.0, 1.0) * (np.abs(lx) < 0.88).astype(np.float32)
        img = img * (1.0 - mouth_line[..., None] * 0.65) + np.array([0.14, 0.06, 0.06], dtype=np.float32) * (mouth_line[..., None] * 0.65)

        # Nostril soft shadow accents
        for sgn in (-1.0, 1.0):
            ns = np.exp(-(((fx - (0.50 + sgn * 0.028)) / 0.016) ** 2 + ((fy - 0.378) / 0.012) ** 2)) * 0.32
            img = img * (1.0 - ns[..., None]) + np.array([0.08, 0.05, 0.05], dtype=np.float32) * ns[..., None]

        # Traditional respectful Vaishnava Urdhva Pundra tilak on Rama & Lakshmana!
        if has_tilak:
            ty_mask = ((fy > 0.65) & (fy < 0.82)).astype(np.float32)
            tx = np.abs(fx - 0.50)
            u_shape = np.clip((1.0 - np.abs(tx - 0.026 * ((fy - 0.64) / 0.18 + 0.35)) / 0.009) * 3.0, 0.0, 1.0) * ty_mask
            u_base = np.clip((1.0 - np.sqrt(((fx - 0.50) / 0.022) ** 2 + ((fy - 0.665) / 0.015) ** 2)) * 4.0, 0.0, 1.0)
            sandal = np.clip(u_shape + u_base, 0.0, 1.0)
            img = img * (1.0 - sandal[..., None] * 0.92) + np.array([0.92, 0.85, 0.68], dtype=np.float32) * (sandal[..., None] * 0.92)
            center_streak = np.clip((1.0 - tx / 0.008) * 3.0, 0.0, 1.0) * ((fy > 0.675) & (fy < 0.805)).astype(np.float32)
            img = img * (1.0 - center_streak[..., None] * 0.92) + np.array([0.78, 0.15, 0.09], dtype=np.float32) * (center_streak[..., None] * 0.92)
        elif fierce:
            # Subtle traditional Rakshasa war-mark ash/ochre brow stroke
            mark = np.clip((1.0 - np.abs(fx - 0.50) / 0.016) * 2.5, 0.0, 1.0) * ((fy > 0.64) & (fy < 0.78)).astype(np.float32)
            img = img * (1.0 - mark[..., None] * 0.78) + np.array([0.66, 0.18, 0.10], dtype=np.float32) * (mark[..., None] * 0.78)
        return np.clip(img, 0.0, 1.0)

    generated["face_rama_albedo"] = _save_png(
        paint_face(s_hi, (0.42, 0.53, 0.67), (0.48, 0.42, 0.56), (0.14, 0.10, 0.08), has_tilak=True, fierce=False),
        os.path.join(tex_dir, "tex_face_rama_albedo.png"),
    )
    generated["face_lakshmana_albedo"] = _save_png(
        paint_face(s_hi, (0.80, 0.61, 0.45), (0.82, 0.47, 0.34), (0.18, 0.12, 0.08), has_tilak=True, fierce=False),
        os.path.join(tex_dir, "tex_face_lakshmana_albedo.png"),
    )
    generated["face_enemy_albedo"] = _save_png(
        paint_face(s_lo, (0.40, 0.34, 0.30), (0.44, 0.26, 0.22), (0.76, 0.44, 0.12), has_tilak=False, fierce=True),
        os.path.join(tex_dir, "tex_face_enemy_albedo.png"),
    )

    # 14. RGBA Botanical Foliage Leaf-Cluster Card (1024x1024, crisp alpha cutout for Banyan/Sal/Ferns!)
    rng_leaf = np.random.default_rng(777)
    ly, lx = np.mgrid[0:s_hi, 0:s_hi].astype(np.float32) / s_hi
    leaf_rgb = np.zeros((s_hi, s_hi, 3), dtype=np.float32)
    leaf_a = np.zeros((s_hi, s_hi), dtype=np.float32)

    # Central slender dark woody twig
    twig_d = np.abs(lx - (0.50 + 0.03 * np.sin(ly * math.pi * 1.6)))
    twig_mask = ((twig_d < 0.011 * (1.15 - ly * 0.6)) & (ly > 0.04) & (ly < 0.88)).astype(np.float32)
    leaf_rgb = np.where(twig_mask[..., None] > 0.5, np.array([0.20, 0.13, 0.07], dtype=np.float32), leaf_rgb)
    leaf_a = np.maximum(leaf_a, twig_mask)

    # 44 overlapping pointed Banyan/Sal leaves radiating organically in a lush spray
    for idx in range(44):
        ang = rng_leaf.uniform(-math.pi, math.pi)
        dist = rng_leaf.uniform(0.05, 0.33)
        cx = 0.50 + math.cos(ang) * dist
        cy = 0.48 + math.sin(ang) * dist * 1.05
        rot = math.atan2(cy - 0.30, cx - 0.50) + rng_leaf.uniform(-0.45, 0.45)
        length = rng_leaf.uniform(0.11, 0.19)
        width = length * rng_leaf.uniform(0.36, 0.48)
        ca, sa = math.cos(rot), math.sin(rot)
        dx = lx - cx
        dy = ly - cy
        u = dx * ca + dy * sa       # along leaf axis
        v = -dx * sa + dy * ca      # across leaf width
        un = u / length
        # Tapered pointed oval leaf profile
        prof = width * np.maximum(0.0, 1.0 - un * un) * (1.0 - 0.25 * np.maximum(0.0, un))
        in_leaf = ((np.abs(u) < length) & (np.abs(v) < prof)).astype(np.float32)
        if not np.any(in_leaf > 0.5):
            continue
        # Warm olive / deep moss / sunlit golden-tip shading
        hue_mix = rng_leaf.uniform(0.0, 1.0)
        c_base = np.array([0.11, 0.22, 0.07], dtype=np.float32) * (1.0 - hue_mix) + np.array([0.21, 0.34, 0.09], dtype=np.float32) * hue_mix
        c_tip = np.array([0.31, 0.45, 0.12], dtype=np.float32)
        tip_t = np.clip((un + 1.0) * 0.5, 0.0, 1.0)
        vein = np.exp(-((v / 0.005) ** 2)) * 0.14
        col = c_base[None, None, :] * (1.0 - tip_t[..., None] * 0.55) + c_tip[None, None, :] * (tip_t[..., None] * 0.55)
        col = np.clip(col + vein[..., None], 0.0, 1.0)
        mask_b = in_leaf > 0.5
        leaf_rgb[mask_b] = col[mask_b]
        leaf_a[mask_b] = 1.0

    leaf_rgba = np.concatenate([leaf_rgb, leaf_a[..., None]], axis=-1)
    generated["foliage_leaf_card"] = _save_png(leaf_rgba, os.path.join(tex_dir, "tex_foliage_leaf_card.png"), preserve_alpha=True)

    return generated


# ---------------------------------------------------------------------------
# Material Factory
# ---------------------------------------------------------------------------

def _load_image_cached(filepath: str, is_data: bool = False) -> bpy.types.Image:
    name = os.path.basename(filepath)
    if name in bpy.data.images:
        img = bpy.data.images[name]
    else:
        img = bpy.data.images.load(filepath, check_existing=True)
    img.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
    return img


def get_or_create_material(
    name: str,
    base_color: Tuple[float, float, float, float] = (0.6, 0.5, 0.4, 1.0),
    roughness: float = 0.65,
    metallic: float = 0.0,
    albedo_path: Optional[str] = None,
    normal_path: Optional[str] = None,
    emission_color: Optional[Tuple[float, float, float, float]] = None,
    emission_strength: float = 0.0,
    alpha: float = 1.0,
    normal_strength: float = 0.7,
    uv_scale: float = 1.0,
    subsurface: float = 0.0,
    use_image_alpha: bool = False,
) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (450, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    set_bsdf_input(bsdf, "Base Color", base_color)
    set_bsdf_input(bsdf, "Roughness", roughness)
    set_bsdf_input(bsdf, "Metallic", metallic)
    set_bsdf_input(bsdf, "Specular", 0.35 if metallic < 0.5 else 0.7)
    if subsurface > 0.0:
        set_bsdf_input(bsdf, "Subsurface", subsurface)
    if emission_color is not None and emission_strength > 0.0:
        set_bsdf_input(bsdf, "Emission", emission_color)
        set_bsdf_input(bsdf, "Emission Strength", emission_strength)
    if alpha < 0.999 and not use_image_alpha:
        set_bsdf_input(bsdf, "Alpha", alpha)
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    mapping = None
    if albedo_path or normal_path:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-820, 0)
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.location = (-620, 0)
        mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
        nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    if albedo_path and os.path.exists(albedo_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-340, 180)
        tex.image = _load_image_cached(albedo_path, is_data=False)
        if use_image_alpha:
            tex.extension = "CLIP"
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if use_image_alpha:
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            if hasattr(mat, "blend_method"):
                mat.blend_method = "CLIP"
            if hasattr(mat, "alpha_threshold"):
                mat.alpha_threshold = 0.35
            if hasattr(mat, "use_backface_culling"):
                mat.use_backface_culling = False

    if normal_path and os.path.exists(normal_path):
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.location = (-340, -160)
        ntex.image = _load_image_cached(normal_path, is_data=True)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-60, -160)
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(mapping.outputs["Vector"], ntex.inputs["Vector"])
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def build_material_library(textures: Dict[str, str]) -> Dict[str, bpy.types.Material]:
    """Build the shared earthy Panchavati PBR material palette."""
    return {
        "bark": get_or_create_material(
            "MAT_Bark", base_color=(0.24, 0.16, 0.10, 1.0), roughness=0.88,
            albedo_path=textures.get("bark_albedo"), normal_path=textures.get("bark_normal"),
            normal_strength=0.9, uv_scale=1.0,
        ),
        "stone": get_or_create_material(
            "MAT_Sandstone", base_color=(0.56, 0.44, 0.30, 1.0), roughness=0.82,
            albedo_path=textures.get("stone_albedo"), normal_path=textures.get("stone_normal"),
            normal_strength=0.75, uv_scale=0.65,
        ),
        "stone_dark": get_or_create_material(
            "MAT_Stone_Dark", base_color=(0.28, 0.25, 0.22, 1.0), roughness=0.86,
            albedo_path=textures.get("stone_dark_albedo"), normal_path=textures.get("stone_normal"),
            normal_strength=0.85, uv_scale=0.65,
        ),
        "thatch": get_or_create_material(
            "MAT_PalmThatch", base_color=(0.50, 0.38, 0.19, 1.0), roughness=0.92,
            albedo_path=textures.get("thatch_albedo"), uv_scale=1.2,
        ),
        "mud_plaster": get_or_create_material(
            "MAT_MudPlaster", base_color=(0.62, 0.47, 0.32, 1.0), roughness=0.90,
            albedo_path=textures.get("mud_plaster_albedo"), uv_scale=0.9,
        ),
        "wood": get_or_create_material(
            "MAT_TeakWood", base_color=(0.24, 0.14, 0.08, 1.0), roughness=0.72,
            albedo_path=textures.get("wood_albedo"), uv_scale=1.0,
        ),
        "terracotta": get_or_create_material(
            "MAT_Terracotta", base_color=(0.56, 0.25, 0.13, 1.0), roughness=0.76,
            albedo_path=textures.get("terracotta_albedo"), uv_scale=1.5,
        ),
        "bronze": get_or_create_material(
            "MAT_GoldBronze", base_color=(0.76, 0.56, 0.22, 1.0), roughness=0.34, metallic=0.88,
        ),
        "bronze_aged": get_or_create_material(
            "MAT_AgedBronze", base_color=(0.48, 0.33, 0.14, 1.0), roughness=0.44, metallic=0.72,
        ),
        "iron": get_or_create_material(
            "MAT_AncientIron", base_color=(0.26, 0.26, 0.28, 1.0), roughness=0.45, metallic=0.82,
        ),
        "leather": get_or_create_material(
            "MAT_Leather", base_color=(0.25, 0.14, 0.08, 1.0), roughness=0.68,
        ),
        "bowstring": get_or_create_material(
            "MAT_Bowstring", base_color=(0.82, 0.77, 0.66, 1.0), roughness=0.7,
        ),
        "flame": get_or_create_material(
            "MAT_DiyaFlame", base_color=(1.0, 0.76, 0.22, 1.0), roughness=0.2,
            emission_color=(1.0, 0.62, 0.14, 1.0), emission_strength=9.0,
        ),
        "foliage_deep": get_or_create_material(
            "MAT_Foliage_Deep", base_color=(0.11, 0.23, 0.08, 1.0), roughness=0.78, subsurface=0.14,
        ),
        "foliage_sun": get_or_create_material(
            "MAT_Foliage_Sun", base_color=(0.19, 0.32, 0.10, 1.0), roughness=0.74, subsurface=0.18,
        ),
        "forest_ground": get_or_create_material(
            "MAT_ForestGround", base_color=(0.19, 0.25, 0.10, 1.0), roughness=0.92,
            albedo_path=textures.get("forest_ground_albedo"), uv_scale=24.0,
        ),
        "water": get_or_create_material(
            "MAT_RiverWater", base_color=(0.08, 0.27, 0.25, 1.0), roughness=0.44,
            albedo_path=textures.get("water_albedo"), normal_path=textures.get("water_normal"),
            normal_strength=0.22, uv_scale=10.0, alpha=0.90,
        ),
        "waterfall_foam": get_or_create_material(
            "MAT_WaterfallFoam", base_color=(0.48, 0.68, 0.68, 1.0), roughness=0.48,
            albedo_path=textures.get("waterfall_albedo"),
            emission_color=(0.35, 0.56, 0.56, 1.0), emission_strength=0.06, alpha=0.86, uv_scale=1.6,
        ),
        # Character palettes
        "skin_rama": get_or_create_material(
            "MAT_Skin_Rama", base_color=(0.148, 0.242, 0.406, 1.0), roughness=0.50, subsurface=0.08,
        ),
        "skin_lakshmana": get_or_create_material(
            "MAT_Skin_Lakshmana", base_color=(0.604, 0.330, 0.171, 1.0), roughness=0.50, subsurface=0.08,
        ),
        "skin_enemy_scout": get_or_create_material(
            "MAT_Skin_Enemy_Scout", base_color=(0.133, 0.095, 0.073, 1.0), roughness=0.58,
        ),
        "skin_enemy_brute": get_or_create_material(
            "MAT_Skin_Enemy_Brute", base_color=(0.114, 0.082, 0.068, 1.0), roughness=0.58,
        ),
        "skin_enemy_archer": get_or_create_material(
            "MAT_Skin_Enemy_Archer", base_color=(0.141, 0.102, 0.076, 1.0), roughness=0.58,
        ),
        "hair_dark": get_or_create_material(
            "MAT_Hair_Dark", base_color=(0.06, 0.05, 0.05, 1.0), roughness=0.46,
        ),
        "fabric_saffron": get_or_create_material(
            "MAT_Fabric_Saffron", base_color=(0.86, 0.40, 0.09, 1.0), roughness=0.76,
            albedo_path=textures.get("fabric_saffron_albedo"), uv_scale=1.0,
        ),
        "fabric_ochre": get_or_create_material(
            "MAT_Fabric_Ochre", base_color=(0.80, 0.64, 0.36, 1.0), roughness=0.78,
            albedo_path=textures.get("fabric_ochre_albedo"), uv_scale=1.0,
        ),
        "fabric_trim_crimson": get_or_create_material(
            "MAT_Fabric_CrimsonTrim", base_color=(0.56, 0.12, 0.09, 1.0), roughness=0.78,
        ),
        "fabric_trim_forest": get_or_create_material(
            "MAT_Fabric_ForestTrim", base_color=(0.14, 0.34, 0.18, 1.0), roughness=0.80,
        ),
        "fabric_enemy": get_or_create_material(
            "MAT_Fabric_Enemy", base_color=(0.26, 0.09, 0.08, 1.0), roughness=0.82,
            albedo_path=textures.get("fabric_enemy_albedo"), uv_scale=2.0,
        ),
        "fabric_olive": get_or_create_material(
            "MAT_Fabric_Olive", base_color=(0.22, 0.27, 0.14, 1.0), roughness=0.84,
        ),
        "marigold": get_or_create_material(
            "MAT_Marigold", base_color=(0.96, 0.50, 0.06, 1.0), roughness=0.82,
            albedo_path=textures.get("marigold_albedo"), uv_scale=2.5,
        ),
        "sandal_wood": get_or_create_material(
            "MAT_SandalWood", base_color=(0.24, 0.13, 0.07, 1.0), roughness=0.76,
            albedo_path=textures.get("wood_albedo"), uv_scale=2.0,
        ),
        "foliage_card": get_or_create_material(
            "MAT_Foliage_LeafCard", base_color=(0.20, 0.34, 0.10, 1.0), roughness=0.68,
            albedo_path=textures.get("foliage_leaf_card"), uv_scale=1.0,
            subsurface=0.22, use_image_alpha=True,
        ),
        "face_rama": get_or_create_material(
            "MAT_Face_Rama", base_color=(0.34, 0.44, 0.56, 1.0), roughness=0.50,
            albedo_path=textures.get("face_rama_albedo"), uv_scale=1.0, subsurface=0.14,
        ),
        "face_lakshmana": get_or_create_material(
            "MAT_Face_Lakshmana", base_color=(0.76, 0.56, 0.40, 1.0), roughness=0.50,
            albedo_path=textures.get("face_lakshmana_albedo"), uv_scale=1.0, subsurface=0.14,
        ),
        "face_enemy": get_or_create_material(
            "MAT_Face_Enemy", base_color=(0.30, 0.25, 0.22, 1.0), roughness=0.58,
            albedo_path=textures.get("face_enemy_albedo"), uv_scale=1.0,
        ),
    }


def assign_material(obj: bpy.types.Object, mat: bpy.types.Material) -> None:
    if obj.type != "MESH":
        return
    obj.data.materials.clear()
    obj.data.materials.append(mat)


# ---------------------------------------------------------------------------
# Collision & LOD Generation
# ---------------------------------------------------------------------------

def create_ucx_box(name: str, center: Vector, size: Vector, col: bpy.types.Collection) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size.x
        v.co.y *= size.y
        v.co.z *= size.z
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.display_type = "WIRE"
    obj.hide_render = True
    link_exclusively(obj, col)
    return obj


def create_ucx_cylinder(name: str, center: Vector, radius: float, height: float, segments: int, col: bpy.types.Collection) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=height,
    )
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.display_type = "WIRE"
    obj.hide_render = True
    link_exclusively(obj, col)
    return obj


def create_lod_copy(src_obj: bpy.types.Object, lod_name: str, ratio: float, col: bpy.types.Collection) -> bpy.types.Object:
    """Create a decimated LOD copy preserving armature modifier, vertex groups, materials, and UVs."""
    lod_obj = src_obj.copy()
    lod_obj.data = src_obj.data.copy()
    lod_obj.name = lod_name
    lod_obj.data.name = lod_name + "_Mesh"
    link_exclusively(lod_obj, col)

    # Apply decimate on a temporary copy before/without breaking armature modifier
    arm_mod_props = None
    for m in list(lod_obj.modifiers):
        if m.type == "ARMATURE":
            arm_mod_props = (m.name, m.object)
            lod_obj.modifiers.remove(m)

    dec = lod_obj.modifiers.new(name="LOD_Decimate", type="DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = max(0.08, min(1.0, ratio))
    dec.use_collapse_triangulate = False
    set_active(lod_obj)
    bpy.ops.object.modifier_apply(modifier=dec.name)

    if arm_mod_props is not None:
        am = lod_obj.modifiers.new(name=arm_mod_props[0], type="ARMATURE")
        am.object = arm_mod_props[1]

    # Hide LOD1/LOD2 from default scene render (they are exported/measured separately)
    lod_obj.hide_render = True
    return lod_obj


# ---------------------------------------------------------------------------
# Measurement & Manifest Helpers
# ---------------------------------------------------------------------------

def count_mesh_tris_verts(obj: bpy.types.Object) -> Tuple[int, int]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    verts = len(mesh.vertices)
    eval_obj.to_mesh_clear()
    return tris, verts


def max_bone_influences(obj: bpy.types.Object) -> int:
    if obj.type != "MESH" or not obj.vertex_groups:
        return 0
    max_inf = 0
    for v in obj.data.vertices:
        nonzero = sum(1 for g in v.groups if g.weight > 1e-4)
        if nonzero > max_inf:
            max_inf = nonzero
    return max_inf


def clamp_vertex_weights(obj: bpy.types.Object, max_influences: int = 4) -> None:
    """Enforce UE5/mobile <= 4 bone influences per vertex and re-normalize weights."""
    if obj.type != "MESH" or not obj.vertex_groups:
        return
    for v in obj.data.vertices:
        groups = [(g.group, g.weight) for g in v.groups if g.weight > 1e-4]
        if not groups:
            continue
        groups.sort(key=lambda pair: pair[1], reverse=True)
        keep = groups[:max_influences]
        drop = groups[max_influences:]
        for g_idx, _ in drop:
            obj.vertex_groups[g_idx].remove([v.index])
        total = sum(w for _, w in keep)
        if total > 1e-6:
            for g_idx, w in keep:
                obj.vertex_groups[g_idx].add([v.index], w / total, "REPLACE")


def gather_texture_paths(mesh_obj: bpy.types.Object) -> List[str]:
    found = set()
    for slot in mesh_obj.material_slots:
        mat = slot.material
        if mat and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image is not None:
                    fp = bpy.path.abspath(node.image.filepath)
                    if fp:
                        found.add(os.path.relpath(fp, get_project_paths()["root"]))
    return sorted(found)


def measure_asset_record(
    asset_id: str,
    category: str,
    lod_objs: List[bpy.types.Object],
    collision_objs: List[bpy.types.Object],
    armature_obj: Optional[bpy.types.Object] = None,
    glb_path: str = "",
    fbx_path: str = "",
    blend_path: str = "",
    budget_note: str = "",
) -> Dict:
    root = get_project_paths()["root"]
    lod0 = lod_objs[0]
    mins, maxs = world_bbox([lod0])
    dims = maxs - mins

    lods_info = {}
    for idx, lo in enumerate(lod_objs):
        t, v = count_mesh_tris_verts(lo)
        lods_info[f"LOD{idx}"] = {
            "name": lo.name,
            "triangles": t,
            "vertices": v,
        }

    uv_layers = [uv.name for uv in lod0.data.uv_layers]
    bone_count = len(armature_obj.data.bones) if armature_obj and armature_obj.type == "ARMATURE" else 0
    max_inf = max_bone_influences(lod0) if armature_obj else 0

    return {
        "asset_id": asset_id,
        "category": category,
        "budget_note": budget_note,
        "lods": lods_info,
        "lod_count": len(lod_objs),
        "triangles_lod0": lods_info["LOD0"]["triangles"],
        "vertices_lod0": lods_info["LOD0"]["vertices"],
        "bounding_box_m": {
            "min": [round(float(mins.x), 3), round(float(mins.y), 3), round(float(mins.z), 3)],
            "max": [round(float(maxs.x), 3), round(float(maxs.y), 3), round(float(maxs.z), 3)],
        },
        "dimensions_m": {
            "width_x": round(float(dims.x), 3),
            "depth_y": round(float(dims.y), 3),
            "height_z": round(float(dims.z), 3),
        },
        "bone_count": bone_count,
        "max_bone_influences": max_inf,
        "uv_channel_count": len(uv_layers),
        "uv_channels": uv_layers,
        "collision_mesh_count": len(collision_objs),
        "collision_meshes": [c.name for c in collision_objs],
        "textures": gather_texture_paths(lod0),
        "exports": {
            "blend": os.path.relpath(blend_path, root) if blend_path else "",
            "glb": os.path.relpath(glb_path, root) if glb_path else "",
            "fbx": os.path.relpath(fbx_path, root) if fbx_path else "",
        },
    }


# ---------------------------------------------------------------------------
# Export Helpers
# ---------------------------------------------------------------------------

def export_objects_glb(objs: List[bpy.types.Object], filepath: str) -> str:
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    kwargs = {
        "filepath": filepath,
        "use_selection": True,
        "export_format": "GLB",
        "export_yup": True,
        "export_apply": False,
        "export_texcoords": True,
        "export_normals": True,
        "export_materials": "EXPORT",
        "export_skins": True,
    }
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError:
        # Fallback for minor glTF exporter parameter differences
        bpy.ops.export_scene.gltf(filepath=filepath, use_selection=True, export_format="GLB")
    return filepath


def export_objects_fbx(objs: List[bpy.types.Object], filepath: str) -> str:
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    kwargs = {
        "filepath": filepath,
        "use_selection": True,
        "axis_forward": "-Z",
        "axis_up": "Y",
        "apply_unit_scale": True,
        "use_mesh_modifiers": True,
        "mesh_smooth_type": "FACE",
        "add_leaf_bones": False,
        "bake_anim": False,
        "path_mode": "COPY",
        "embed_textures": True,
    }
    bpy.ops.export_scene.fbx(**kwargs)
    return filepath


def save_blend(filepath: str) -> str:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=filepath)
    return filepath
