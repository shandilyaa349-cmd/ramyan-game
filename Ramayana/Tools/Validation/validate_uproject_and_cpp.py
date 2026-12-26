#!/usr/bin/env python3
"""Static validator for Ramayana UE5 .uproject, Config/*.ini, C# targets, and C++ source.

NOTE: This performs static/syntax/structure validation ONLY.
It does NOT compile C++ with UnrealBuildTool (UBT) or UnrealHeaderTool (UHT).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Set, Tuple


@dataclass
class Issue:
    severity: str  # "FAIL" | "WARN"
    category: str
    path: str
    message: str


@dataclass
class Report:
    issues: List[Issue] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def fail(self, category: str, path: str | Path, message: str) -> None:
        self.issues.append(Issue("FAIL", category, str(path), message))

    def warn(self, category: str, path: str | Path, message: str) -> None:
        self.issues.append(Issue("WARN", category, str(path), message))

    @property
    def fail_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "FAIL")

    @property
    def warn_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "WARN")


FORBIDDEN_DEP_PATTERNS = [
    (re.compile(r"api\.openai\.com|api\.anthropic\.com|generativelanguage\.googleapis\.com", re.I), "cloud LLM API URL"),
    (re.compile(r"\b(InAppPurchase|PlayBilling|OnlineSubsystemStore|Microtransaction)\b"), "monetization/IAP dependency"),
    (re.compile(r"\b(r\.Nanite\.ProjectEnabled\s*=\s*(True|1)|r\.Lumen\.Supported\s*=\s*(True|1)|r\.RayTracing\s*=\s*(True|1))\b", re.I), "desktop-only rendering feature enabled"),
]

REQUIRED_INI_FILES = [
    "DefaultEngine.ini",
    "DefaultGame.ini",
    "DefaultInput.ini",
    "DefaultScalability.ini",
    "DefaultDeviceProfiles.ini",
]

REQUIRED_SOURCE_SUBDIRS = [
    "Characters",
    "Combat",
    "AI",
    "Quests",
    "Inventory",
    "Save",
    "Localization",
    "UI",
    "Core",
]

# Engine/module include roots that will not exist in this repo (UE5 is not installed here).
ENGINE_INCLUDE_PREFIXES = (
    "CoreMinimal.h",
    "CoreTypes.h",
    "Engine/",
    "GameFramework/",
    "Components/",
    "Kismet/",
    "Materials/",
    "PhysicsEngine/",
    "Animation/",
    "Audio/",
    "Sound/",
    "Particles/",
    "Niagara/",
    "AIController.h",
    "BehaviorTree/",
    "Navigation/",
    "NavigationSystem.h",
    "NavigationPath.h",
    "Blueprint/",
    "UMG",
    "Slate",
    "Widgets/",
    "Styling/",
    "Input",
    "EnhancedInput",
    "Subsystems/",
    "UObject/",
    "Templates/",
    "Containers/",
    "Math/",
    "Misc/",
    "HAL/",
    "Serialization/",
    "Dom/",
    "Json",
    "Modules/",
    "TimerManager.h",
    "DrawDebugHelpers.h",
    "Net/",
    "Camera/",
    "CollisionQueryParams.h",
    "PhysicalMaterials/",
    "Internationalization/",
    "Fonts/",
    "GenericPlatform/",
    "Algo/",
    "Logging/",
    "Async/",
    "ProfilingDebugging/",
    "EngineUtils.h",
    "WorldCollision.h",
    "AssetRegistry/",
    "Perception/",
    "Tasks/",
    "Gameplay",
    "StateTree",
)


def strip_comments_and_strings(code: str) -> str:
    """Replace comments and string/char literals with spaces, preserving newlines."""
    out: List[str] = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        nxt = code[i + 1] if i + 1 < n else ""
        # Line comment
        if ch == "/" and nxt == "/":
            out.append("  ")
            i += 2
            while i < n and code[i] != "\n":
                out.append(" ")
                i += 1
        # Block comment
        elif ch == "/" and nxt == "*":
            out.append("  ")
            i += 2
            while i < n and not (code[i] == "*" and i + 1 < n and code[i + 1] == "/"):
                out.append("\n" if code[i] == "\n" else " ")
                i += 1
            if i < n:
                out.append("  ")
                i += 2
        # Raw string literal R"delim(...)delim"
        elif ch == "R" and nxt == '"':
            # Simplified C++ raw string skip
            m = re.match(r'R"([^\(\)\\\s]*)\(', code[i:])
            if m:
                delim = m.group(1)
                end_tok = f'){delim}"'
                end_idx = code.find(end_tok, i + m.end())
                if end_idx != -1:
                    chunk = code[i : end_idx + len(end_tok)]
                    out.extend("\n" if c == "\n" else " " for c in chunk)
                    i = end_idx + len(end_tok)
                    continue
            out.append(ch)
            i += 1
        # Double-quoted string
        elif ch == '"':
            out.append(" ")
            i += 1
            while i < n:
                if code[i] == "\\" and i + 1 < n:
                    out.append("  ")
                    i += 2
                    continue
                if code[i] == '"':
                    out.append(" ")
                    i += 1
                    break
                out.append("\n" if code[i] == "\n" else " ")
                i += 1
        # Single-quoted char literal
        elif ch == "'":
            out.append(" ")
            i += 1
            while i < n:
                if code[i] == "\\" and i + 1 < n:
                    out.append("  ")
                    i += 2
                    continue
                if code[i] == "'":
                    out.append(" ")
                    i += 1
                    break
                out.append("\n" if code[i] == "\n" else " ")
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def check_balanced_delimiters(code: str, path: Path, report: Report) -> None:
    cleaned = strip_comments_and_strings(code)
    pairs = {"{": "}", "(": ")", "[": "]"}
    closing = {v: k for k, v in pairs.items()}
    stack: List[Tuple[str, int]] = []
    line = 1
    for ch in cleaned:
        if ch == "\n":
            line += 1
            continue
        if ch in pairs:
            stack.append((ch, line))
        elif ch in closing:
            if not stack:
                report.fail("syntax", path, f"Unmatched closing '{ch}' at line {line}")
                return
            top, top_line = stack.pop()
            if pairs[top] != ch:
                report.fail(
                    "syntax",
                    path,
                    f"Mismatched delimiter '{top}' (line {top_line}) closed by '{ch}' (line {line})",
                )
                return
    if stack:
        top, top_line = stack[-1]
        report.fail("syntax", path, f"Unclosed '{top}' opened at line {top_line}")


def validate_uproject(root: Path, report: Report) -> None:
    uproj = root / "Ramayana.uproject"
    if not uproj.is_file():
        report.fail("uproject", uproj, "Missing Ramayana.uproject")
        return
    try:
        data = json.loads(uproj.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        report.fail("uproject", uproj, f"Invalid JSON: {exc}")
        return

    for key in ("FileVersion", "EngineAssociation", "Modules", "Plugins", "TargetPlatforms"):
        if key not in data:
            report.fail("uproject", uproj, f"Missing required key '{key}'")

    if data.get("FileVersion") != 3:
        report.warn("uproject", uproj, f"Unexpected FileVersion={data.get('FileVersion')!r} (expected 3)")

    engine_assoc = data.get("EngineAssociation")
    if not isinstance(engine_assoc, str) or not engine_assoc.strip():
        report.fail("uproject", uproj, f"EngineAssociation must be a non-empty string, got {engine_assoc!r}")

    modules = data.get("Modules")
    if not isinstance(modules, list) or not any(m.get("Name") == "Ramayana" for m in modules if isinstance(m, dict)):
        report.fail("uproject", uproj, "Modules array must include a 'Ramayana' module")

    plugins = data.get("Plugins")
    if isinstance(plugins, list):
        plugin_names = {p.get("Name") for p in plugins if isinstance(p, dict) and p.get("Enabled", True)}
        if "EnhancedInput" not in plugin_names:
            report.warn("uproject", uproj, "EnhancedInput plugin is not enabled in .uproject")
        for engine_mod_as_plugin in ("AIModule", "GameplayTasks", "NavigationSystem", "UMG", "Core", "Engine", "InputCore"):
            if engine_mod_as_plugin in plugin_names:
                report.fail("uproject", uproj, f"Engine module '{engine_mod_as_plugin}' is listed under Plugins (belongs in Build.cs Modules, NOT .uproject Plugins — UE5 will fail to open project!)")
        for forbidden in ("Nanite", "GooglePlayBilling", "OnlineSubsystemGooglePlay", "Vivox"):
            if forbidden in plugin_names:
                report.warn("uproject", uproj, f"Unexpected plugin enabled for offline mobile project: {forbidden}")
    else:
        report.fail("uproject", uproj, "Plugins must be a JSON array")

    platforms = data.get("TargetPlatforms")
    if not isinstance(platforms, list) or "Android" not in platforms:
        report.fail("uproject", uproj, "TargetPlatforms must include 'Android'")

    raw = uproj.read_text(encoding="utf-8")
    for pat, label in FORBIDDEN_DEP_PATTERNS:
        if pat.search(raw):
            report.fail("policy", uproj, f"Forbidden pattern detected: {label}")


def validate_configs(root: Path, report: Report) -> None:
    cfg_dir = root / "Config"
    if not cfg_dir.is_dir():
        report.fail("config", cfg_dir, "Missing Config/ directory")
        return

    present = []
    for fname in REQUIRED_INI_FILES:
        fpath = cfg_dir / fname
        if not fpath.is_file():
            report.fail("config", fpath, f"Missing required config file {fname}")
            continue
        present.append(fname)
        text = fpath.read_text(encoding="utf-8")
        if not text.strip():
            report.fail("config", fpath, "Config file is empty")
            continue

        # Check section headers and key=value lines
        has_section = False
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith(";") or stripped.startswith("#"):
                continue
            if stripped.startswith("["):
                if not stripped.endswith("]"):
                    report.fail("config", fpath, f"Malformed INI section header at line {lineno}: {stripped}")
                has_section = True
            elif "=" not in stripped:
                report.warn("config", fpath, f"Non-key/value line outside comment at line {lineno}: {stripped[:80]}")
        if not has_section:
            report.fail("config", fpath, "INI file has no [Section] headers")

        for pat, label in FORBIDDEN_DEP_PATTERNS:
            m = pat.search(text)
            if m:
                report.fail("policy", fpath, f"Forbidden config pattern ({label}): {m.group(0)}")

    engine_ini = cfg_dir / "DefaultEngine.ini"
    if engine_ini.is_file():
        eng = engine_ini.read_text(encoding="utf-8")
        if "TargetSDKVersion=36" not in eng and "TargetSDKVersion = 36" not in eng:
            report.warn("config", engine_ini, "Android TargetSDKVersion=36 not found")
        if "ASTC" not in eng:
            report.warn("config", engine_ini, "ASTC texture compression not referenced")
        if "ETC2" not in eng:
            report.warn("config", engine_ini, "ETC2 fallback texture compression not referenced")
        if "bBuildForES31=True" not in eng and "bSupportsVulkan=True" not in eng:
            report.warn("config", engine_ini, "Neither ES3.1 nor Vulkan mobile rendering flag found")
        if "r.MobileHDR" not in eng and "r.ForwardShading" not in eng:
            report.warn("config", engine_ini, "Explicit Mobile Forward rendering settings not found")

    scal_ini = cfg_dir / "DefaultScalability.ini"
    if scal_ini.is_file():
        sc = scal_ini.read_text(encoding="utf-8")
        if "ScreenPercentage" not in sc and "PerfIndexValues_ResolutionQuality" not in sc:
            report.warn("config", scal_ini, "No ScreenPercentage or PerfIndexValues_ResolutionQuality scaling defined in DefaultScalability.ini")

    dp_ini = cfg_dir / "DefaultDeviceProfiles.ini"
    if dp_ini.is_file():
        cur_section = ""
        sec_vals: dict[str, dict[str, float]] = {}
        for line in dp_ini.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("[") and s.endswith("]"):
                cur_section = s[1:-1]
                sec_vals.setdefault(cur_section, {})
            elif cur_section and ("r.MobileContentScaleFactor=" in s or "r.ScreenPercentage=" in s):
                m_csf = re.search(r"r\.MobileContentScaleFactor\s*=\s*([0-9.]+)", s)
                m_sp = re.search(r"r\.ScreenPercentage\s*=\s*([0-9.]+)", s)
                if m_csf:
                    sec_vals[cur_section]["csf"] = float(m_csf.group(1))
                if m_sp:
                    sec_vals[cur_section]["sp"] = float(m_sp.group(1))
        for sec, vals in sec_vals.items():
            if "csf" in vals and "sp" in vals and vals["csf"] < 0.99 and vals["sp"] < 99.0:
                eff = vals["csf"] * (vals["sp"] / 100.0)
                report.fail(
                    "config",
                    dp_ini,
                    f"Double downscaling in [{sec}]: MobileContentScaleFactor={vals['csf']} * ScreenPercentage={vals['sp']}% => {eff*100:.1f}% effective linear scale ({eff*eff*100:.1f}% pixels!)",
                )

    report.stats["config_files_found"] = len(present)


def is_engine_include(inc: str) -> bool:
    return any(inc.startswith(prefix) for prefix in ENGINE_INCLUDE_PREFIXES)


def validate_csharp_files(root: Path, report: Report) -> int:
    src_dir = root / "Source"
    if not src_dir.is_dir():
        report.fail("source", src_dir, "Missing Source/ directory")
        return 0
    cs_files = sorted(src_dir.rglob("*.cs"))
    expected = [
        src_dir / "Ramayana.Target.cs",
        src_dir / "RamayanaEditor.Target.cs",
        src_dir / "Ramayana" / "Ramayana.Build.cs",
    ]
    for exp in expected:
        if not exp.is_file():
            report.fail("csharp", exp, f"Missing required UE build/target file {exp.name}")
    for cs in cs_files:
        text = cs.read_text(encoding="utf-8")
        check_balanced_delimiters(text, cs, report)
        for pat, label in FORBIDDEN_DEP_PATTERNS:
            if pat.search(text):
                report.fail("policy", cs, f"Forbidden dependency pattern ({label})")
    return len(cs_files)


def validate_cpp_sources(root: Path, report: Report) -> dict:
    mod_dir = root / "Source" / "Ramayana"
    if not mod_dir.is_dir():
        report.fail("source", mod_dir, "Missing Source/Ramayana/ directory")
        return {"headers": 0, "sources": 0, "uclasses": 0, "ustructs": 0}

    for sub in REQUIRED_SOURCE_SUBDIRS:
        if not (mod_dir / sub).is_dir():
            report.fail("source", mod_dir / sub, f"Missing expected C++ module subfolder: {sub}/")

    headers = sorted(mod_dir.rglob("*.h"))
    sources = sorted(mod_dir.rglob("*.cpp"))
    all_cpp = headers + sources
    header_rel_paths: Set[str] = {h.relative_to(mod_dir).as_posix() for h in headers}
    header_basenames: Set[str] = {h.name for h in headers}

    include_re = re.compile(r'^\s*#\s*include\s*"([^"]+)"', re.MULTILINE)
    uclass_re = re.compile(r"\bUCLASS\s*\([^)]*\)\s*(?:\r?\n\s*)*class\s+(?:[A-Z0-9_]+_API\s+)?([A-Za-z_][A-Za-z0-9_]*)")
    ustruct_re = re.compile(r"\bUSTRUCT\s*\([^)]*\)\s*(?:\r?\n\s*)*struct\s+(?:[A-Z0-9_]+_API\s+)?([A-Za-z_][A-Za-z0-9_]*)")
    uenum_re = re.compile(r"\bUENUM\s*\([^)]*\)\s*(?:\r?\n\s*)*enum\s+class\s+([A-Za-z_][A-Za-z0-9_]*)")

    seen_types: dict[str, Path] = {}
    uclass_count = 0
    ustruct_count = 0

    for fpath in all_cpp:
        text = fpath.read_text(encoding="utf-8")
        cleaned = strip_comments_and_strings(text)
        check_balanced_delimiters(text, fpath, report)

        for pat, label in FORBIDDEN_DEP_PATTERNS:
            m = pat.search(text)
            if m:
                report.fail("policy", fpath, f"Forbidden code pattern ({label}): {m.group(0)}")

        # Check unguarded runtime claims or bad placeholders
        if re.search(r"\bTODO\s*:\s*IMPLEMENT", text, re.I):
            report.warn("completeness", fpath, "Contains TODO: IMPLEMENT stub")

        includes = include_re.findall(text)

        if fpath.suffix == ".h":
            has_pragma = bool(re.search(r"^\s*#\s*pragma\s+once\b", text, re.MULTILINE))
            has_guard = bool(re.search(r"^\s*#\s*ifndef\s+\w+", text, re.MULTILINE))
            if not (has_pragma or has_guard):
                report.fail("header", fpath, "Header missing '#pragma once' or include guard")

            needs_generated = bool(
                re.search(r"\b(UCLASS|USTRUCT|UENUM|UINTERFACE)\s*\(", cleaned)
            )
            has_gen_body = bool(re.search(r"\bGENERATED_BODY\s*\(", cleaned))
            expected_gen = f"{fpath.stem}.generated.h"

            if needs_generated:
                if not includes or includes[-1] != expected_gen:
                    if expected_gen not in includes:
                        report.fail(
                            "uht",
                            fpath,
                            f"UHT-reflected header missing '#include \"{expected_gen}\"'",
                        )
                    else:
                        report.fail(
                            "uht",
                            fpath,
                            f"'{expected_gen}' MUST be the last #include (currently last is '{includes[-1]}')",
                        )
            if re.search(r"\b(UCLASS|USTRUCT)\s*\(", cleaned) and not has_gen_body:
                report.fail("uht", fpath, "UCLASS/USTRUCT header missing GENERATED_BODY()")

            # Check unique reflected type names
            for rx, kind in ((uclass_re, "UCLASS"), (ustruct_re, "USTRUCT"), (uenum_re, "UENUM")):
                for m in rx.finditer(cleaned):
                    tname = m.group(1)
                    if kind == "UCLASS":
                        uclass_count += 1
                    elif kind == "USTRUCT":
                        ustruct_count += 1
                    if tname in seen_types:
                        report.fail(
                            "duplicate_type",
                            fpath,
                            f"Duplicate {kind} '{tname}' (also in {seen_types[tname].name})",
                        )
                    else:
                        seen_types[tname] = fpath

            # Check for unprefixed public UCLASS missing RAMAYANA_API (warning only)
            if re.search(r"\bUCLASS\s*\([^)]*\)\s*class\s+[AUF][A-Za-z0-9_]+\s*:", cleaned):
                report.warn("api_macro", fpath, "UCLASS appears to omit RAMAYANA_API export macro")

            # Check for duplicate UFUNCTION/UPROPERTY missing semicolon? Skip naive checks, check UFUNCTION in .cpp
        else:
            # .cpp checks
            matching_h = fpath.with_suffix(".h")
            if matching_h.is_file():
                rel_match = matching_h.relative_to(mod_dir).as_posix()
                if not includes or (includes[0] != matching_h.name and includes[0] != rel_match and not includes[0].endswith("/" + matching_h.name)):
                    report.warn(
                        "iwyu",
                        fpath,
                        f"First #include in .cpp should be matching header '{matching_h.name}', got {includes[0] if includes else 'NONE'!r}",
                    )
            if re.search(r"\b(UCLASS|USTRUCT|UENUM|GENERATED_BODY)\s*\(", cleaned):
                report.fail("uht", fpath, "UHT reflection macro found inside .cpp file")

        # Validate local #includes resolve
        for inc in includes:
            if inc.endswith(".generated.h"):
                continue
            if inc in header_rel_paths or (fpath.parent / inc).is_file() or (mod_dir / inc).is_file():
                continue
            if is_engine_include(inc):
                continue
            # Also check parent path relative (e.g. ../Combat/CombatTypes.h)
            if (fpath.parent / inc).resolve().is_file():
                continue
            # If bare filename matches another header in the repo, warn about missing subdir path
            if Path(inc).name in header_basenames:
                report.warn(
                    "include",
                    fpath,
                    f"Include '{inc}' not found at relative path, but '{Path(inc).name}' exists in Source/Ramayana (check PublicIncludePaths/relative path)",
                )
            else:
                report.fail(
                    "include",
                    fpath,
                    f"Unresolved #include \"{inc}\" (neither local header nor recognized UE5 engine header)",
                )

    return {
        "headers": len(headers),
        "sources": len(sources),
        "uclasses": uclass_count,
        "ustructs": ustruct_count,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Ramayana UE5 project files & C++ sources statically.")
    parser.add_argument(
        "--project-root",
        default=str(Path(__file__).resolve().parents[2]),
        help="Path to Ramayana/ directory containing Ramayana.uproject",
    )
    parser.add_argument("--json-out", help="Optional path to write JSON report")
    args = parser.parse_args()

    root = Path(args.project_root).resolve()
    report = Report()
    report.stats["project_root"] = str(root)
    report.stats["validation_mode"] = "STATIC_ONLY_UNCOMPILED_NO_UBT_UHT"

    validate_uproject(root, report)
    validate_configs(root, report)
    report.stats["cs_files"] = validate_csharp_files(root, report)
    report.stats.update(validate_cpp_sources(root, report))

    result = {
        "validator": "validate_uproject_and_cpp",
        "status": "PASS" if report.fail_count == 0 else "FAIL",
        "fail_count": report.fail_count,
        "warn_count": report.warn_count,
        "stats": report.stats,
        "issues": [i.__dict__ for i in report.issues],
    }

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(f"[validate_uproject_and_cpp] STATUS={result['status']} FAILS={report.fail_count} WARNS={report.warn_count}")
    print(f"  Mode: {report.stats['validation_mode']} (UBT/UHT NOT executed)")
    print(
        f"  Stats: configs={report.stats.get('config_files_found', 0)}, cs={report.stats.get('cs_files', 0)}, "
        f".h={report.stats.get('headers', 0)}, .cpp={report.stats.get('sources', 0)}, "
        f"UCLASS={report.stats.get('uclasses', 0)}, USTRUCT={report.stats.get('ustructs', 0)}"
    )
    for issue in report.issues:
        rel = issue.path
        try:
            rel = str(Path(issue.path).relative_to(root))
        except ValueError:
            pass
        print(f"  [{issue.severity}] ({issue.category}) {rel}: {issue.message}")

    return 0 if report.fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
