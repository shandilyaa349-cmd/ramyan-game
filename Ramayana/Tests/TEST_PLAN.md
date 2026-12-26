# Ramayana — The Divine Journey: Test Plan

**Scope:** Panchavati Vertical Slice & Repository Deliverables  
**Owner:** `qa-verifier` (Independent QA, Performance Auditor & Adversarial Visual Critic)  
**Environment Boundary:** Ubuntu 24.04.5 LTS CPU-only headless devbox (NO GPU, NO Unreal Engine 5 installation, NO Android NDK, NO connected physical Android device).

---

## 1. Verification Tiers

Every acceptance item in `Ramayana/Reports/QA_REPORT.md` MUST declare its test tier explicitly:

| Tier | Description | Executable Here? |
|------|-------------|------------------|
| **Static / Schema / Headless** | Python AST/regex/JSON/INI/binary header checks, unit tests of validators, Blender headless export checks, visual critique of rendered PNGs | **YES** |
| **UE5 Editor / PIE / UBT** | UnrealHeaderTool, UnrealBuildTool compilation, Cook/Stage, Blueprint/UMG binding, Play-In-Editor smoke & combat tests | **BLOCKED** (UE5 not installed on CPU-only VM) |
| **Physical Android Device** | APK/AAB install via `adb`, touchscreen ergonomics, FPS/frame pacing, PSS RAM, GPU thermal throttling, ASTC/ETC2 fallback, offline save/resume | **NOT TESTED** (No UE5, no NDK, no physical device attached) |

Status vocabulary is strictly restricted to: **`PASS`**, **`FAIL`**, **`BLOCKED`**, **`NOT TESTED`**.

---

## 2. Automated Test Suite (`Ramayana/Tests/`)

Run via:
```bash
python3 -m unittest discover -s Ramayana/Tests -p "test_*.py" -v
```

- `test_validation_suite.py`: Self-tests for all 4 validators using synthetic temporary fixtures (verifies they catch missing `.generated.h`, mismatched braces, duplicate localization keys, Devanagari leaks in `hi_roman.json`, missing placeholders, corrupt GLB magic bytes, non-monotonic LODs, >4 bone influences, leaked API keys — and pass on clean fixtures).
- `test_docs_audit.py`: Adversarial checks on `Ramayana/Docs/*`, `Ramayana/Reports/*`, and `README.md` for required files, honest uncompiled/unwatched disclaimers, forbidden copyrighted asset claims, leaked secrets, and placeholder stubs (`TODO`, `TBD`, `LOREM IPSUM`).
- `test_cross_layer_contracts.py`: Verifies cross-agent contract integrity (e.g., localization keys referenced in `Source/Ramayana/` C++ exist in `Content/Localization/*.json`; asset names documented in `Docs/` match `ArtSource/Exports/asset_manifest.json` when present).

---

## 3. Manual / Visual Critique Protocol (Adversarial Critic)

Applied to every PNG under `Ramayana/ArtSource/Concepts/` and `Ramayana/ArtSource/Renders/`:
1. Open the actual image via `view_file`.
2. Inspect geometry completeness (no missing limbs/roofs/pillars/intersections).
3. Inspect grounding (no floating characters, props, huts, trees, or gates).
4. Inspect proportions & silhouettes (respectful traditional depiction, realistic human head-to-body ratio, architecture scale vs hero height).
5. Inspect lighting & materials (no blown-out pure white, no crushed pitch black, no unshaded plastic look, clear earthy palette).
6. Inspect camera framing (subject legible, centered, no clipping into geometry).
7. Issue explicit Round-tagged findings (`PASS` or `FAIL` with numbered actionable fixes, max 3 repair iterations per item).

---

## 4. Pending Editor / Device Test Cases (BLOCKED / NOT TESTED)

1. **UBT Compile (Win64 / Linux / Android):** Compile `RamayanaEditor` and `Ramayana` targets cleanly with zero errors.
2. **Panchavati PIE Flow:** Spawn -> intro trigger -> checkpoint -> main quest -> optional side quest -> rakshasa encounter -> completion altar.
3. **Combat Feel & Timing:** Dodge i-frames, bow aiming/projectile hit, light/heavy melee combo, guard/parry window, Lakshmana AI assist & stuck recovery.
4. **Offline Save/Load Recovery:** Corrupt save file checksum triggers fallback recovery without crash.
5. **Localization Runtime Switch:** Toggle `en` / `hi_roman` / `hi_devanagari` live; verify Devanagari glyph shaping and zero truncation/clipping.
6. **Android Device Profile Matrix:** Test LOW (30 FPS, 50-65% scale), MEDIUM (30 FPS, 65-85%), HIGH (60 FPS, 85-100%) on physical Snapdragon/MediaTek hardware with thermal soak >= 20 min.
7. **Touchscreen Ergonomics:** Landscape safe areas (notch/cutout), button scale/position customization, reduced motion toggle.
