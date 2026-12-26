#!/usr/bin/env python3
"""Unit tests verifying that all Ramayana Python validators accurately catch real defects."""

from __future__ import annotations

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

VAL_DIR = Path(__file__).resolve().parents[1] / "Tools" / "Validation"
sys.path.insert(0, str(VAL_DIR))

import validate_assets_manifest as v_assets  # noqa: E402
import validate_localization as v_loc  # noqa: E402
import validate_no_secrets as v_sec  # noqa: E402
import validate_uproject_and_cpp as v_cpp  # noqa: E402


class TestCppValidator(unittest.TestCase):
    def test_catches_missing_generated_header_and_bad_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mod = root / "Source" / "Ramayana"
            for sub in v_cpp.REQUIRED_SOURCE_SUBDIRS:
                (mod / sub).mkdir(parents=True)
            bad_h = mod / "Core" / "BadActor.h"
            bad_h.write_text(
                '#pragma once\n#include "BadActor.generated.h"\n#include "CoreMinimal.h"\n'
                'UCLASS()\nclass RAMAYANA_API ABadActor : public AActor { GENERATED_BODY() };\n',
                encoding="utf-8",
            )
            rep = v_cpp.Report()
            v_cpp.validate_cpp_sources(root, rep)
            cats = [i.category for i in rep.issues if i.severity == "FAIL"]
            self.assertIn("uht", cats)

    def test_catches_unbalanced_brace_ignoring_comments(self) -> None:
        rep = v_cpp.Report()
        v_cpp.check_balanced_delimiters(
            '/* { */ void f() { const char* s = "}";\n', Path("test.cpp"), rep
        )
        self.assertEqual(rep.fail_count, 1)
        self.assertIn("Unclosed", rep.issues[0].message)

    def test_passes_clean_delim_with_commented_braces(self) -> None:
        rep = v_cpp.Report()
        v_cpp.check_balanced_delimiters(
            '// {{{ \n/* ))) */ void f() { const char* s = "({["; }\n', Path("test.cpp"), rep
        )
        self.assertEqual(rep.fail_count, 0)

    def test_catches_invalid_uproject_missing_android(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Ramayana.uproject").write_text(
                json.dumps(
                    {
                        "FileVersion": 3,
                        "EngineAssociation": "5.5",
                        "Modules": [{"Name": "Ramayana"}],
                        "Plugins": [],
                        "TargetPlatforms": ["Win64"],
                    }
                ),
                encoding="utf-8",
            )
            rep = v_cpp.Report()
            v_cpp.validate_uproject(root, rep)
            self.assertGreater(rep.fail_count, 0)


class TestLocalizationValidator(unittest.TestCase):
    def _write_locales(self, d: Path, en: dict, hi_r: dict, hi_d: dict) -> None:
        (d / "en.json").write_text(json.dumps(en), encoding="utf-8")
        (d / "hi_roman.json").write_text(json.dumps(hi_r), encoding="utf-8")
        (d / "hi_devanagari.json").write_text(json.dumps(hi_d, ensure_ascii=False), encoding="utf-8")

    def test_clean_locales_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            self._write_locales(
                d,
                {"ui.start": "Begin Journey", "dlg.hello": "Brother {name}, stay vigilant."},
                {"ui.start": "Yatra Shuru Karein", "dlg.hello": "Bhai {name}, satark raho."},
                {"ui.start": "यात्रा शुरू करें", "dlg.hello": "भाई {name}, सतर्क रहो।"},
            )
            rep = v_loc.Report()
            v_loc.validate_localization(d, rep)
            self.assertEqual(rep.fail_count, 0)

    def test_catches_missing_key_placeholder_and_devanagari_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            self._write_locales(
                d,
                {"ui.start": "Begin Journey", "dlg.hello": "Brother {name}, stay vigilant."},
                {"ui.start": "यात्रा"},  # Devanagari leak + missing dlg.hello
                {"ui.start": "यात्रा शुरू करें", "dlg.hello": "भाई, सतर्क रहो।"},  # missing {name}
            )
            rep = v_loc.Report()
            v_loc.validate_localization(d, rep)
            self.assertGreaterEqual(rep.fail_count, 3)


class TestAssetManifestValidator(unittest.TestCase):
    def test_catches_corrupt_glb_and_non_monotonic_lods(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exp = root / "ArtSource" / "Exports"
            exp.mkdir(parents=True)
            (exp / "bad.glb").write_bytes(b"NOTAGLB123456789")
            manifest = {
                "assets": [
                    {
                        "name": "SM_Hero_Rama",
                        "category": "hero",
                        "lod0_triangles": 10000,
                        "lod1_triangles": 12000,  # invalid!
                        "dimensions_m": [0.8, 0.5, 1.8],
                        "uv_channels": 1,
                        "bone_count": 30,
                        "max_bone_influences": 6,  # exceeds mobile cap 4!
                        "glb_path": "bad.glb",
                    }
                ]
            }
            (exp / "asset_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            rep = v_assets.Report()
            v_assets.validate_assets(root, rep)
            msgs = " | ".join(i.message for i in rep.issues if i.severity == "FAIL")
            self.assertIn("LOD1", msgs)
            self.assertIn("max_bone_influences", msgs)
            self.assertIn("GLB", msgs)

    def test_png_dimension_parser(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.png"
            ihdr = struct.pack(">IIBBBBB", 512, 256, 8, 2, 0, 0, 0)
            p.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + ihdr)
            dims = v_assets.read_png_dimensions(p)
            self.assertEqual(dims, (512, 256, 8))


class TestSecretScanner(unittest.TestCase):
    def test_catches_synthetic_secret_and_ignores_canary_marker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_aws = "AKIA" + "0123456789ABCDEF"
            (root / "leak.txt").write_text(f"key = {fake_aws}\n", encoding="utf-8")
            (root / "safe.txt").write_text(f"key = {fake_aws} # CANARY_TEST_ONLY\n", encoding="utf-8")
            findings, scanned = v_sec.scan_repo(root)
            self.assertEqual(scanned, 2)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0]["file"], "leak.txt")


if __name__ == "__main__":
    unittest.main()
