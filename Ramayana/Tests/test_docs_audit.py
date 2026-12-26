#!/usr/bin/env python3
"""Adversarial checks for Ramayana Docs/, Reports/, and README.md quality and honesty."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
RAM_ROOT = REPO_ROOT / "Ramayana"

REQUIRED_DOCS = [
    "MASTER_PLAN.md",
    "TASKS.md",
    "GAME_DESIGN.md",
    "TECHNICAL_ARCHITECTURE.md",
    "ASSET_LICENSES.md",
    "CHAPTERS_AND_QUESTS.md",
]

REQUIRED_DIRECTOR_REPORTS = [
    "ENVIRONMENT_REPORT.md",
    "REFERENCE_ANALYSIS.md",
    "DEVELOPMENT_LOG.md",
    "KNOWN_ISSUES.md",
]

# Phrases claiming verified runtime/compile/device success that cannot be true on this VM
FALSE_CLAIM_PATTERNS = [
    re.compile(r"\b(successfully compiled with (?:UBT|UnrealBuildTool)|APK (?:installed|tested) on (?:device|Android phone)|measured \d+\s*FPS on device)\b", re.I),
    re.compile(r"\b(I watched the (?:entire )?video|timestamp \d{2}:\d{2} verified from MKV)\b", re.I),
]

PLACEHOLDER_PATTERNS = [
    re.compile(r"\b(LOREM IPSUM|TBD\s+TBD|INSERT_TEXT_HERE)\b", re.I),
]


class TestDocsAudit(unittest.TestCase):
    def test_required_docs_exist_and_nonempty(self) -> None:
        docs_dir = RAM_ROOT / "Docs"
        missing = [f for f in REQUIRED_DOCS if not (docs_dir / f).is_file()]
        self.assertEqual(missing, [], f"Missing required Docs files: {missing}")
        for f in REQUIRED_DOCS:
            p = docs_dir / f
            self.assertGreater(p.stat().st_size, 500, f"Doc file suspiciously tiny: {f}")

    def test_required_reports_exist_and_nonempty(self) -> None:
        rep_dir = RAM_ROOT / "Reports"
        missing = [f for f in REQUIRED_DIRECTOR_REPORTS if not (rep_dir / f).is_file()]
        self.assertEqual(missing, [], f"Missing required Reports files: {missing}")
        for f in REQUIRED_DIRECTOR_REPORTS:
            p = rep_dir / f
            self.assertGreater(p.stat().st_size, 300, f"Report file suspiciously tiny: {f}")

    def test_no_fabricated_compile_or_device_claims(self) -> None:
        hits = []
        for folder in (RAM_ROOT / "Docs", RAM_ROOT / "Reports"):
            if not folder.is_dir():
                continue
            for md in sorted(folder.glob("*.md")):
                if md.name in ("QA_REPORT.md", "PERFORMANCE_REPORT.md"):
                    continue
                text = md.read_text(encoding="utf-8")
                for rx in FALSE_CLAIM_PATTERNS:
                    m = rx.search(text)
                    if m:
                        hits.append(f"{md.name}: {m.group(0)!r}")
        self.assertEqual(hits, [], f"Suspicious unverified runtime claims found: {hits}")

    def test_no_stub_lorem_in_docs(self) -> None:
        hits = []
        for folder in (RAM_ROOT / "Docs", RAM_ROOT / "Reports"):
            if not folder.is_dir():
                continue
            for md in sorted(folder.glob("*.md")):
                text = md.read_text(encoding="utf-8")
                for rx in PLACEHOLDER_PATTERNS:
                    m = rx.search(text)
                    if m:
                        hits.append(f"{md.name}: {m.group(0)!r}")
        self.assertEqual(hits, [], f"Placeholder text found: {hits}")


if __name__ == "__main__":
    unittest.main()
