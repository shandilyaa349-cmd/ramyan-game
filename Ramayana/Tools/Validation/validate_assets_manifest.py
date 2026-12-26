#!/usr/bin/env python3
"""Validator for Ramayana ArtSource exports, asset_manifest.json, textures, renders, and concepts."""

from __future__ import annotations

import argparse
import json
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PNG_SIG = b"\x89PNG\r\n\x1a\n"

# Mobile LOD0 triangle budgets (measured static geometry check)
ASSET_BUDGETS = {
    "hero": (2000, 22000),
    "npc": (2000, 20000),
    "enemy": (1000, 14000),
    "arch": (300, 18000),
    "env": (100, 25000),
    "prop": (40, 2500),
    "terrain": (1000, 150000),
}


@dataclass
class Issue:
    severity: str
    asset: str
    message: str


@dataclass
class Report:
    issues: List[Issue] = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    budget_rows: List[dict] = field(default_factory=list)

    def fail(self, asset: str, msg: str) -> None:
        self.issues.append(Issue("FAIL", asset, msg))

    def warn(self, asset: str, msg: str) -> None:
        self.issues.append(Issue("WARN", asset, msg))

    @property
    def fail_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "FAIL")

    @property
    def warn_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "WARN")


def read_png_dimensions(path: Path) -> Optional[Tuple[int, int, int]]:
    """Return (width, height, bit_depth) from PNG IHDR, or None if invalid."""
    try:
        with path.open("rb") as f:
            header = f.read(25)
        if len(header) < 25 or header[:8] != PNG_SIG or header[12:16] != b"IHDR":
            return None
        w, h, bit_depth = struct.unpack(">IIB", header[16:25])
        return w, h, bit_depth
    except OSError:
        return None


def validate_glb_header(path: Path) -> Optional[str]:
    try:
        with path.open("rb") as f:
            header = f.read(12)
        if len(header) < 12:
            return "file truncated (<12 bytes)"
        magic, version, length = struct.unpack("<4sII", header)
        if magic != b"glTF":
            return f"invalid GLB magic {magic!r}"
        if version != 2:
            return f"unsupported GLB version {version}"
        actual_size = path.stat().st_size
        if length != actual_size:
            return f"GLB header length {length} != actual file size {actual_size}"
        return None
    except OSError as exc:
        return str(exc)


def validate_fbx_header(path: Path) -> Optional[str]:
    try:
        with path.open("rb") as f:
            head = f.read(32)
        if len(head) < 20:
            return "file truncated (<20 bytes)"
        if head.startswith(b"Kaydara FBX Binary"):
            return None
        if b"FBX" in head and (head.startswith(b";") or head.startswith(b"FBX")):
            return None
        return f"unrecognized FBX header {head[:20]!r}"
    except OSError as exc:
        return str(exc)


def classify_asset(name: str, explicit_cat: str = "") -> str:
    s = f"{explicit_cat} {name}".lower()
    if "terrain" in s or "verticalslice" in s or "scene" in s:
        return "terrain"
    if "hero" in s or "rama" in s:
        return "hero"
    if "npc" in s or "lakshmana" in s or "sita" in s or "hanuman" in s:
        return "npc"
    if "enemy" in s or "rakshasa" in s or "scout" in s or "brute" in s or "archer" in s:
        return "enemy"
    if "arch" in s or "hut" in s or "hermitage" in s or "gate" in s or "shrine" in s or "altar" in s:
        return "arch"
    if "prop" in s or "bow" in s or "arrow" in s or "quiver" in s or "diya" in s or "pot" in s:
        return "prop"
    if "env" in s or "tree" in s or "banyan" in s or "sal" in s or "rock" in s or "cliff" in s or "waterfall" in s:
        return "env"
    return "prop"


def extract_assets_list(manifest: Any) -> List[Dict[str, Any]]:
    if isinstance(manifest, list):
        return [a for a in manifest if isinstance(a, dict)]
    if isinstance(manifest, dict):
        if isinstance(manifest.get("assets"), list):
            return [a for a in manifest["assets"] if isinstance(a, dict)]
        if isinstance(manifest.get("assets"), dict):
            out = []
            for k, v in manifest["assets"].items():
                if isinstance(v, dict):
                    item = dict(v)
                    item.setdefault("name", k)
                    out.append(item)
            return out
    return []


def resolve_maybe_rel(path_str: str, project_root: Path, exports_dir: Path) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p
    if (project_root / p).exists():
        return project_root / p
    if (exports_dir / p).exists():
        return exports_dir / p
    if (project_root.parent / p).exists():
        return project_root.parent / p
    return exports_dir / p


def validate_assets(project_root: Path, report: Report) -> None:
    art_root = project_root / "ArtSource"
    exports_dir = art_root / "Exports"
    manifest_path = exports_dir / "asset_manifest.json"
    textures_dir = art_root / "Textures"
    renders_dir = art_root / "Renders"
    concepts_dir = art_root / "Concepts"

    if not manifest_path.is_file():
        report.fail("asset_manifest.json", f"Missing {manifest_path}")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            report.fail("asset_manifest.json", f"Invalid JSON: {exc}")
            manifest = None

        if manifest is not None:
            assets = extract_assets_list(manifest)
            report.stats["manifest_asset_count"] = len(assets)
            if not assets:
                report.fail("asset_manifest.json", "Manifest contains zero assets")

            total_lod0_tris = 0
            total_lod1_tris = 0
            total_lod2_tris = 0
            seen_names = set()

            for entry in assets:
                name = str(entry.get("name") or entry.get("id") or entry.get("asset_id") or entry.get("asset_name") or "<unnamed>")
                if name in seen_names:
                    report.fail(name, "Duplicate asset entry in manifest")
                seen_names.add(name)

                cat = classify_asset(name, str(entry.get("category") or entry.get("type") or ""))
                lods = entry.get("lods") or entry.get("lod_triangles") or entry.get("triangles_per_lod")

                lod0 = entry.get("lod0_triangles") or entry.get("triangles_lod0") or entry.get("triangles")
                lod1 = entry.get("lod1_triangles") or entry.get("triangles_lod1")
                lod2 = entry.get("lod2_triangles") or entry.get("triangles_lod2")
                if isinstance(lods, dict):
                    lod0 = lod0 if lod0 is not None else lods.get("LOD0", lods.get("lod0"))
                    lod1 = lod1 if lod1 is not None else lods.get("LOD1", lods.get("lod1"))
                    lod2 = lod2 if lod2 is not None else lods.get("LOD2", lods.get("lod2"))
                    # Handle nested dict {"LOD0": {"triangles": ...}}
                    if isinstance(lod0, dict):
                        lod0 = lod0.get("triangles")
                    if isinstance(lod1, dict):
                        lod1 = lod1.get("triangles")
                    if isinstance(lod2, dict):
                        lod2 = lod2.get("triangles")
                elif isinstance(lods, list) and lods:
                    def _t(item):
                        return item.get("triangles") if isinstance(item, dict) else item
                    if lod0 is None and len(lods) >= 1:
                        lod0 = _t(lods[0])
                    if lod1 is None and len(lods) >= 2:
                        lod1 = _t(lods[1])
                    if lod2 is None and len(lods) >= 3:
                        lod2 = _t(lods[2])

                if not isinstance(lod0, (int, float)) or lod0 <= 0:
                    report.fail(name, f"Missing or non-positive LOD0 triangle count: {lod0!r}")
                    lod0_i = 0
                else:
                    lod0_i = int(lod0)
                    total_lod0_tris += lod0_i
                    lo_b, hi_b = ASSET_BUDGETS.get(cat, (1, 50000))
                    if lod0_i > hi_b:
                        report.fail(name, f"LOD0 triangle count {lod0_i} exceeds mobile budget {hi_b} for category '{cat}'")
                    elif lod0_i < lo_b:
                        report.warn(name, f"LOD0 triangle count {lod0_i} is below expected floor {lo_b} for category '{cat}' (possible blockout/placeholder)")

                lod1_i = int(lod1) if isinstance(lod1, (int, float)) else None
                lod2_i = int(lod2) if isinstance(lod2, (int, float)) else None
                if lod1_i is not None:
                    total_lod1_tris += lod1_i
                    if lod0_i and lod1_i >= lod0_i:
                        report.fail(name, f"LOD1 tris ({lod1_i}) must be strictly less than LOD0 tris ({lod0_i})")
                else:
                    if cat not in ("terrain",):
                        report.warn(name, "No LOD1 triangle count declared")
                if lod2_i is not None:
                    total_lod2_tris += lod2_i
                    if lod1_i is not None and lod2_i >= lod1_i:
                        report.fail(name, f"LOD2 tris ({lod2_i}) must be strictly less than LOD1 tris ({lod1_i})")
                else:
                    if cat in ("hero", "npc", "enemy", "arch", "env"):
                        report.warn(name, "No LOD2 triangle count declared")

                # Check real-world dimensions
                dims = entry.get("dimensions_m") or entry.get("dimensions")
                dims_vals: Optional[List[float]] = None
                if isinstance(dims, dict):
                    vals = [dims.get(k) for k in ("x", "y", "z")]
                    if not all(isinstance(v, (int, float)) for v in vals):
                        vals = [dims.get(k) for k in ("width_x", "depth_y", "height_z")]
                    if all(isinstance(v, (int, float)) for v in vals):
                        dims_vals = [float(v) for v in vals]
                elif isinstance(dims, list) and len(dims) == 3 and all(isinstance(v, (int, float)) for v in dims):
                    dims_vals = [float(v) for v in dims]

                # Check grounding via bounding_box_m.min[2]
                bbox = entry.get("bounding_box_m")
                if isinstance(bbox, dict) and isinstance(bbox.get("min"), list) and len(bbox["min"]) == 3:
                    z_min = float(bbox["min"][2])
                    if abs(z_min) > 0.05 and cat in ("hero", "npc", "enemy", "arch", "prop"):
                        report.warn(name, f"Pivot grounding offset z_min={z_min:.3f}m (expected ~0.000m)")

                if dims_vals:
                    max_d = max(dims_vals)
                    height = dims_vals[2]
                    if max_d <= 0.01:
                        report.fail(name, f"Degenerate bounding dimensions: {dims_vals}")
                    if cat in ("hero", "npc", "enemy") and not (1.2 <= height <= 2.6):
                        report.warn(name, f"Character height {height:.2f}m outside expected humanoid range [1.2, 2.6]m")
                    if cat == "terrain" and max_d < 100:
                        report.warn(name, f"Terrain extent {max_d:.1f}m is smaller than expected 500x500m vertical slice")
                else:
                    report.warn(name, "Missing real-world dimensions_m")

                # Check UVs
                uv_ch = entry.get("uv_channel_count", entry.get("uv_channels", entry.get("has_uv")))
                if uv_ch is False or uv_ch == 0 or uv_ch == []:
                    report.fail(name, "Asset missing UV channel")
                elif uv_ch is None:
                    report.warn(name, "UV channel status not recorded in manifest")

                # Check rigging for characters
                if cat in ("hero", "npc", "enemy"):
                    bones = entry.get("bone_count", entry.get("bones"))
                    if bones is None:
                        report.warn(name, "Missing bone_count for character asset")
                    elif isinstance(bones, (int, float)) and bones <= 0:
                        report.fail(name, f"Character bone_count={bones} (expected rigged armature)")
                    max_inf = entry.get("max_bone_influences", entry.get("max_influences_per_vertex"))
                    if isinstance(max_inf, (int, float)) and max_inf > 4:
                        report.fail(name, f"max_bone_influences={max_inf} exceeds mobile GPU limit of 4")

                # Check collision meshes on solids
                if cat in ("arch", "env"):
                    col = entry.get("collision_mesh_count", entry.get("collision_meshes"))
                    if col is None or (isinstance(col, (int, float)) and col <= 0) or (isinstance(col, list) and len(col) == 0):
                        report.warn(name, f"No UCX_ collision mesh recorded for '{cat}' asset")

                # Check referenced export files (flat keys or nested exports dict)
                export_refs: List[Tuple[str, str]] = []
                for key in ("glb_path", "glb", "fbx_path", "fbx", "blend_path", "blend"):
                    val = entry.get(key)
                    if isinstance(val, str) and val.strip():
                        export_refs.append((key, val))
                if isinstance(entry.get("exports"), dict):
                    for key, val in entry["exports"].items():
                        if isinstance(val, str) and val.strip():
                            export_refs.append((f"exports.{key}", val))

                for key, val in export_refs:
                    target = resolve_maybe_rel(val, project_root, exports_dir)
                    if not target.is_file():
                        report.fail(name, f"Referenced {key} missing on disk: {val}")
                    elif target.stat().st_size == 0:
                        report.fail(name, f"Referenced {key} is 0 bytes: {val}")
                    elif target.suffix.lower() == ".glb":
                        err = validate_glb_header(target)
                        if err:
                            report.fail(name, f"Invalid GLB {target.name}: {err}")
                    elif target.suffix.lower() == ".fbx":
                        err = validate_fbx_header(target)
                        if err:
                            report.fail(name, f"Invalid FBX {target.name}: {err}")

                report.budget_rows.append(
                    {
                        "name": name,
                        "category": cat,
                        "lod0": lod0_i,
                        "lod1": lod1_i,
                        "lod2": lod2_i,
                        "dims_m": dims_vals,
                        "bones": entry.get("bone_count", entry.get("bones")),
                        "collisions": entry.get("collision_mesh_count", entry.get("collision_meshes")),
                    }
                )

            report.stats["total_lod0_tris"] = total_lod0_tris
            report.stats["total_lod1_tris"] = total_lod1_tris
            report.stats["total_lod2_tris"] = total_lod2_tris

    # Verify GLB/FBX files on disk
    glbs = sorted(exports_dir.glob("*.glb")) if exports_dir.is_dir() else []
    fbxs = sorted(exports_dir.glob("*.fbx")) if exports_dir.is_dir() else []
    report.stats["glb_files_on_disk"] = len(glbs)
    report.stats["fbx_files_on_disk"] = len(fbxs)
    for g in glbs:
        err = validate_glb_header(g)
        if err:
            report.fail(g.name, f"Corrupt GLB: {err}")
    for f in fbxs:
        err = validate_fbx_header(f)
        if err:
            report.fail(f.name, f"Corrupt FBX: {err}")

    # Verify textures
    tex_files = sorted(textures_dir.glob("*.png")) if textures_dir.is_dir() else []
    report.stats["texture_png_count"] = len(tex_files)
    tex_bytes = 0
    for t in tex_files:
        tex_bytes += t.stat().st_size
        info = read_png_dimensions(t)
        if info is None:
            report.fail(f"Textures/{t.name}", "Invalid PNG file")
            continue
        w, h, _ = info
        if w <= 0 or h <= 0:
            report.fail(f"Textures/{t.name}", f"Degenerate texture dimensions {w}x{h}")
        elif w > 2048 or h > 2048:
            report.warn(f"Textures/{t.name}", f"Texture {w}x{h} exceeds mobile 2048px cap")
        if (w & (w - 1)) != 0 or (h & (h - 1)) != 0:
            report.warn(f"Textures/{t.name}", f"Texture {w}x{h} is not power-of-two (suboptimal for ASTC/ETC2 mipmaps)")
    report.stats["texture_total_bytes"] = tex_bytes

    # Verify renders
    render_files = sorted(renders_dir.glob("*.png")) if renders_dir.is_dir() else []
    report.stats["render_png_count"] = len(render_files)
    if not render_files:
        report.warn("Renders", "No QA render PNGs found in ArtSource/Renders/")
    for r in render_files:
        info = read_png_dimensions(r)
        if info is None:
            report.fail(f"Renders/{r.name}", "Invalid PNG file")
            continue
        w, h, _ = info
        if w < 320 or h < 240:
            report.warn(f"Renders/{r.name}", f"Low-resolution render {w}x{h}")
        if r.stat().st_size < 1024:
            report.fail(f"Renders/{r.name}", f"Suspiciously tiny render ({r.stat().st_size} bytes — possibly blank)")

    # Verify concept art if present
    concept_files = sorted(concepts_dir.glob("*.png")) if concepts_dir.is_dir() else []
    report.stats["concept_png_count"] = len(concept_files)
    for c in concept_files:
        info = read_png_dimensions(c)
        if info is None:
            report.fail(f"Concepts/{c.name}", "Invalid PNG file")
            continue
        w, h, _ = info
        if w < 512 or h < 512:
            report.warn(f"Concepts/{c.name}", f"Concept art resolution {w}x{h} is below 512px")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Ramayana 3D asset manifest, exports, textures, renders, and concepts.")
    parser.add_argument(
        "--project-root",
        default=str(Path(__file__).resolve().parents[2]),
        help="Path to Ramayana/ directory",
    )
    parser.add_argument("--json-out", help="Optional path to write JSON report")
    args = parser.parse_args()

    project_root = Path(args.project_root).resolve()
    report = Report()
    validate_assets(project_root, report)

    result = {
        "validator": "validate_assets_manifest",
        "status": "PASS" if report.fail_count == 0 else "FAIL",
        "fail_count": report.fail_count,
        "warn_count": report.warn_count,
        "stats": report.stats,
        "budget_rows": report.budget_rows,
        "issues": [i.__dict__ for i in report.issues],
    }

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(f"[validate_assets_manifest] STATUS={result['status']} FAILS={report.fail_count} WARNS={report.warn_count}")
    print(f"  Stats: {report.stats}")
    for issue in report.issues:
        print(f"  [{issue.severity}] {issue.asset}: {issue.message}")
    return 0 if report.fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
