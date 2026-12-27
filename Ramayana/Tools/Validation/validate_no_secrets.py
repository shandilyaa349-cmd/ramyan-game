#!/usr/bin/env python3
"""Scan repository text files for leaked secrets, API keys, tokens, or sensitive paths."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Pattern, Tuple

SKIP_DIRS = {".git", "__pycache__", "node_modules", "Builds", "DerivedDataCache", "Intermediate", "Saved", "Binaries"}
BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".ico", ".tga",
    ".glb", ".gltf", ".fbx", ".blend", ".blend1", ".obj",
    ".uasset", ".umap", ".wav", ".ogg", ".mp3", ".mp4", ".mkv",
    ".apk", ".aab", ".so", ".dll", ".exe", ".zip", ".tar", ".gz",
}

SECRET_PATTERNS: List[Tuple[str, Pattern[str]]] = [
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b")),
    ("github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("openai_or_anthropic_key", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9\-_]{24,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |)PRIVATE KEY-----")),
    ("token_file_content_ref", re.compile(r"/opt/antigravity/tokens/\S+")),
    ("hardcoded_bearer", re.compile(r"Authorization\s*:\s*Bearer\s+[A-Za-z0-9\-\._~\+\/]{20,}", re.I)),
    ("hardcoded_secret_assign", re.compile(r"""(?:api[_-]?key|secret[_-]?key|access[_-]?token|password)\s*[:=]\s*["'][A-Za-z0-9/\+=_\-]{16,}["']""", re.I)),
]


def scan_repo(repo_root: Path) -> Tuple[List[Dict[str, str]], int]:
    findings: List[Dict[str, str]] = []
    scanned = 0
    this_file = Path(__file__).resolve()

    for path in sorted(repo_root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in BINARY_EXTS:
            continue
        if path.resolve() == this_file:
            continue
        # Skip test files containing intentional synthetic canary strings labeled with CANARY_NO_REAL_SECRET
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        scanned += 1
        for lineno, line in enumerate(text.splitlines(), start=1):
            if "CANARY_TEST_ONLY" in line:
                continue
            for rule_name, rx in SECRET_PATTERNS:
                if rx.search(line):
                    rel = path.relative_to(repo_root).as_posix()
                    findings.append(
                        {
                            "severity": "FAIL",
                            "rule": rule_name,
                            "file": rel,
                            "line": str(lineno),
                            "message": f"Potential secret match ({rule_name}) — value redacted",
                        }
                    )
    return findings, scanned


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan repository for secrets and sensitive tokens.")
    parser.add_argument(
        "--repo-root",
        default=str(Path(__file__).resolve().parents[3]),
        help="Path to git repository root",
    )
    parser.add_argument("--json-out", help="Optional path to write JSON report")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    findings, scanned = scan_repo(repo_root)
    result = {
        "validator": "validate_no_secrets",
        "status": "PASS" if not findings else "FAIL",
        "fail_count": len(findings),
        "files_scanned": scanned,
        "findings": findings,
    }

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(f"[validate_no_secrets] STATUS={result['status']} FAILS={len(findings)} SCANNED={scanned}")
    for f in findings:
        print(f"  [FAIL] ({f['rule']}) {f['file']}:{f['line']}: {f['message']}")
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
