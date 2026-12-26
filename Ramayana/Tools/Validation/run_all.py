#!/usr/bin/env python3
"""Run all Ramayana automated validators and print a unified summary."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Run all Ramayana validation scripts.")
    parser.add_argument("--json-dir", help="Optional directory to save individual JSON reports")
    args = parser.parse_args()

    val_dir = Path(__file__).resolve().parent
    scripts = [
        ("uproject_and_cpp", val_dir / "validate_uproject_and_cpp.py"),
        ("localization", val_dir / "validate_localization.py"),
        ("assets_manifest", val_dir / "validate_assets_manifest.py"),
        ("no_secrets", val_dir / "validate_no_secrets.py"),
    ]

    json_dir = Path(args.json_dir) if args.json_dir else None
    if json_dir:
        json_dir.mkdir(parents=True, exist_ok=True)

    summary = {}
    overall_rc = 0
    for name, script in scripts:
        cmd = [sys.executable, str(script)]
        out_path = None
        if json_dir:
            out_path = json_dir / f"{name}.json"
            cmd.extend(["--json-out", str(out_path)])
        proc = subprocess.run(cmd, capture_output=True, text=True)
        print(proc.stdout.rstrip())
        if proc.stderr.strip():
            print(proc.stderr.rstrip(), file=sys.stderr)
        print("-" * 72)
        summary[name] = {
            "exit_code": proc.returncode,
            "status": "PASS" if proc.returncode == 0 else "FAIL",
        }
        if out_path and out_path.is_file():
            summary[name]["report"] = json.loads(out_path.read_text(encoding="utf-8"))
        if proc.returncode != 0:
            overall_rc = 1

    print("UNIFIED VALIDATION SUMMARY:")
    for name, info in summary.items():
        print(f"  - {name:20s}: {info['status']} (exit {info['exit_code']})")
    return overall_rc


if __name__ == "__main__":
    sys.exit(main())
