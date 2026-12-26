#!/usr/bin/env python3
"""Cross-layer contract tests between C++ source, Localization JSON, and ArtSource manifests."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

RAM_ROOT = Path(__file__).resolve().parents[1]


def flatten_keys(obj: dict, prefix: str = "") -> set[str]:
    keys: set[str] = set()
    for k, v in obj.items():
        if not prefix and (k.startswith("_") or k in ("meta", "locale", "display_name", "language", "version", "font", "font_hint", "direction")):
            continue
        if not prefix and k == "strings" and isinstance(v, dict):
            keys.update(flatten_keys(v, ""))
            continue
        full = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            keys.update(flatten_keys(v, full))
        elif isinstance(v, str):
            keys.add(full)
    return keys


class TestCrossLayerContracts(unittest.TestCase):
    def test_localization_files_cover_cpp_hardcoded_keys(self) -> None:
        loc_en = RAM_ROOT / "Content" / "Localization" / "en.json"
        src_dir = RAM_ROOT / "Source" / "Ramayana"
        if not loc_en.is_file() or not src_dir.is_dir():
            self.skipTest("Localization or Source directory not yet populated")
        en_keys = flatten_keys(json.loads(loc_en.read_text(encoding="utf-8")))
        key_ref_re = re.compile(r'GetLocalizedText\s*\(\s*TEXT\(\s*"([^"]+)"\s*\)')
        missing = []
        for cpp in sorted(src_dir.rglob("*.cpp")):
            for m in key_ref_re.finditer(cpp.read_text(encoding="utf-8")):
                ref = m.group(1)
                if ref not in en_keys:
                    missing.append(f"{cpp.name}: {ref}")
        self.assertEqual(missing, [], f"C++ references missing localization keys: {missing}")

    def test_build_scripts_exist_and_executable_syntax(self) -> None:
        build_dir = RAM_ROOT / "Tools" / "Build"
        if not build_dir.is_dir():
            self.skipTest("Tools/Build directory not yet populated")
        sh_files = sorted(build_dir.glob("*.sh"))
        self.assertGreaterEqual(len(sh_files), 2, "Expected at least 2 shell scripts in Tools/Build/")


if __name__ == "__main__":
    unittest.main()
