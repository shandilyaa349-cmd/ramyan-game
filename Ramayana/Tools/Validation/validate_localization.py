#!/usr/bin/env python3
"""Validator for Ramayana localization JSON files (en, hi_roman, hi_devanagari)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

REQUIRED_LOCALES = ["en.json", "hi_roman.json", "hi_devanagari.json"]
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
PLACEHOLDER_RE = re.compile(r"(\{[A-Za-z0-9_]+\}|%[0-9]*[sdfox])")
STUB_RE = re.compile(r"\b(TODO|TBD|FIXME|LOREM\s+IPSUM|INSERT\s+TEXT|PLACEHOLDER)\b", re.I)
COPYRIGHT_RE = re.compile(
    r"\b(Where\s+Winds\s+Meet|Everstone|NetEase|Adipurush|Prabhas|Baahubali|Om\s+Raut|Ramanand\s+Sagar)\b",
    re.I,
)
# Short UI acronyms / numerals / symbols allowed to stay untranslated in all locales
ALLOW_IDENTICAL_KEY_PATTERNS = re.compile(r"(fps|hud|low|medium|high|ok|id|version|ui_lang|ui_num)", re.I)


@dataclass
class Issue:
    severity: str
    locale: str
    key: str
    message: str


@dataclass
class Report:
    issues: List[Issue] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def fail(self, locale: str, key: str, msg: str) -> None:
        self.issues.append(Issue("FAIL", locale, key, msg))

    def warn(self, locale: str, key: str, msg: str) -> None:
        self.issues.append(Issue("WARN", locale, key, msg))

    @property
    def fail_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "FAIL")

    @property
    def warn_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "WARN")


def load_json_no_dups(path: Path, locale: str, report: Report) -> Any:
    def hook(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
        obj: Dict[str, Any] = {}
        for k, v in pairs:
            if k in obj:
                report.fail(locale, k, f"Duplicate JSON key '{k}'")
            obj[k] = v
        return obj

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=hook)


def flatten_strings(obj: Any, prefix: str = "") -> Tuple[Dict[str, str], List[str]]:
    """Flatten nested dict to dot-separated string entries; ignore metadata keys starting with '_'."""
    flat: Dict[str, str] = {}
    errors: List[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not prefix and k.startswith("_"):
                continue
            if k == "strings" and not prefix and isinstance(v, dict):
                sub, sub_err = flatten_strings(v, "")
                flat.update(sub)
                errors.extend(sub_err)
                continue
            if k == "meta" and not prefix and isinstance(v, dict):
                continue
            if k in ("locale", "display_name", "language", "font", "font_hint", "direction") and not prefix and isinstance(v, str):
                continue
            if k == "version" and not prefix and isinstance(v, (str, int, float)):
                continue
            key = f"{prefix}.{k}" if prefix else k
            if isinstance(v, str):
                flat[key] = v
            elif isinstance(v, dict):
                sub, sub_err = flatten_strings(v, key)
                flat.update(sub)
                errors.extend(sub_err)
            elif isinstance(v, list):
                for idx, item in enumerate(v):
                    if isinstance(item, str):
                        flat[f"{key}[{idx}]"] = item
                    else:
                        errors.append(f"Non-string list entry at '{key}[{idx}]'")
            else:
                errors.append(f"Non-string value at '{key}': {type(v).__name__}")
    else:
        errors.append(f"Root JSON value must be an object, got {type(obj).__name__}")
    return flat, errors


def validate_localization(loc_dir: Path, report: Report) -> None:
    if not loc_dir.is_dir():
        report.fail("ALL", "-", f"Missing localization directory: {loc_dir}")
        return

    loaded: Dict[str, Dict[str, str]] = {}
    for fname in REQUIRED_LOCALES:
        fpath = loc_dir / fname
        if not fpath.is_file():
            report.fail(fname, "-", f"Missing required locale file: {fname}")
            continue
        try:
            raw = load_json_no_dups(fpath, fname, report)
        except Exception as exc:
            report.fail(fname, "-", f"Invalid UTF-8 JSON: {exc}")
            continue
        if isinstance(raw, dict) and "strings" in raw:
            for meta_key in ("locale", "display_name", "direction", "font_hint"):
                if not isinstance(raw.get(meta_key), str) or not raw.get(meta_key, "").strip():
                    report.fail(fname, meta_key, f"Missing or empty locked schema metadata field '{meta_key}'")
        flat, errs = flatten_strings(raw)
        for e in errs:
            report.fail(fname, "-", e)
        if not flat:
            report.fail(fname, "-", "No string entries found")
        loaded[fname] = flat
        report.stats[f"keys_{fname}"] = len(flat)

    if len(loaded) < len(REQUIRED_LOCALES):
        return

    all_keys: Set[str] = set()
    for d in loaded.values():
        all_keys.update(d.keys())
    report.stats["total_unique_keys"] = len(all_keys)

    base = loaded["en.json"]
    for fname in REQUIRED_LOCALES:
        cur = loaded[fname]
        missing = sorted(all_keys - set(cur.keys()))
        for k in missing:
            report.fail(fname, k, f"Missing key in {fname}")

    identical_hi_roman = 0
    identical_hi_deva = 0
    checked_trans = 0
    deva_present = 0

    for key in sorted(all_keys):
        en_val = base.get(key)
        base_ph = sorted(PLACEHOLDER_RE.findall(en_val)) if isinstance(en_val, str) else []

        for fname in REQUIRED_LOCALES:
            val = loaded[fname].get(key)
            if val is None:
                continue
            if not val.strip():
                report.fail(fname, key, "Empty or whitespace-only string value")
                continue
            if STUB_RE.search(val):
                report.fail(fname, key, f"Stub/placeholder text found: {val[:80]!r}")
            m_cp = COPYRIGHT_RE.search(val)
            if m_cp:
                report.fail(fname, key, f"Potentially copyrighted reference '{m_cp.group(0)}' in localized string")

            cur_ph = sorted(PLACEHOLDER_RE.findall(val))
            if en_val is not None and cur_ph != base_ph:
                report.fail(fname, key, f"Placeholder mismatch: expected {base_ph}, got {cur_ph}")

            if fname == "hi_roman.json" and DEVANAGARI_RE.search(val):
                report.fail(fname, key, "Devanagari script found inside hi_roman.json (must be Romanized Hindi)")

            if fname == "hi_devanagari.json":
                if DEVANAGARI_RE.search(val):
                    deva_present += 1
                elif en_val and len(val.split()) >= 3 and not ALLOW_IDENTICAL_KEY_PATTERNS.search(key):
                    report.warn(fname, key, f"No Devanagari characters in multi-word value: {val[:60]!r}")

        if key in loaded["en.json"] and key in loaded["hi_roman.json"] and key in loaded["hi_devanagari.json"]:
            en_s = loaded["en.json"][key].strip()
            ro_s = loaded["hi_roman.json"][key].strip()
            dv_s = loaded["hi_devanagari.json"][key].strip()
            if len(en_s) >= 8 and not ALLOW_IDENTICAL_KEY_PATTERNS.search(key):
                checked_trans += 1
                if ro_s == en_s:
                    identical_hi_roman += 1
                if dv_s == en_s:
                    identical_hi_deva += 1

    report.stats["devanagari_script_entries"] = deva_present
    report.stats["hi_roman_identical_to_en"] = identical_hi_roman
    report.stats["hi_deva_identical_to_en"] = identical_hi_deva
    if checked_trans > 0:
        ro_ratio = identical_hi_roman / checked_trans
        dv_ratio = identical_hi_deva / checked_trans
        report.stats["hi_roman_identical_ratio"] = round(ro_ratio, 3)
        report.stats["hi_deva_identical_ratio"] = round(dv_ratio, 3)
        if ro_ratio > 0.25:
            report.fail("hi_roman.json", "-", f"Too many entries identical to English ({identical_hi_roman}/{checked_trans} = {ro_ratio:.1%})")
        if dv_ratio > 0.10:
            report.fail("hi_devanagari.json", "-", f"Too many entries identical to English ({identical_hi_deva}/{checked_trans} = {dv_ratio:.1%})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Ramayana localization JSON parity and quality.")
    parser.add_argument(
        "--loc-dir",
        default=str(Path(__file__).resolve().parents[2] / "Content" / "Localization"),
        help="Path to Content/Localization directory",
    )
    parser.add_argument("--json-out", help="Optional path to write JSON report")
    args = parser.parse_args()

    loc_dir = Path(args.loc_dir).resolve()
    report = Report()
    report.stats["loc_dir"] = str(loc_dir)
    validate_localization(loc_dir, report)

    result = {
        "validator": "validate_localization",
        "status": "PASS" if report.fail_count == 0 else "FAIL",
        "fail_count": report.fail_count,
        "warn_count": report.warn_count,
        "stats": report.stats,
        "issues": [i.__dict__ for i in report.issues],
    }

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(f"[validate_localization] STATUS={result['status']} FAILS={report.fail_count} WARNS={report.warn_count}")
    print(f"  Stats: {report.stats}")
    for issue in report.issues:
        print(f"  [{issue.severity}] ({issue.locale}) {issue.key}: {issue.message}")
    return 0 if report.fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
