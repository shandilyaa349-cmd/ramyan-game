# Ramayana — The Divine Journey: Independent QA Report

**Report Timestamp:** `2026-12-26T18:33:00Z`  
**Owner:** `qa-verifier` (Independent QA, Performance Auditor & Adversarial Visual Critic — Agents 10/11)  
**Repository:** `/home/antigravity/shandilyaa349-cmd/ramyan-game/`  
**Environment Boundary:** Headless Ubuntu `24.04.5 LTS` CPU-only VM (`4` vCPU, `15Gi` RAM, **NO GPU**, **NO Unreal Engine 5**, **NO Android NDK**, **NO connected physical Android device**).

> **Strict Status Vocabulary:** Only **`PASS`**, **`FAIL`**, **`BLOCKED`**, and **`NOT TESTED`** are used below.  
> **Verification Tiers:** Every row explicitly separates **Static / Headless**, **UE5 Editor / PIE / UBT**, and **Physical Android Device** verification. No uncompiled C++ or unmeasured device metric is marked `PASS`.

---

## 1. Executive Summary

| Suite / Command | Tier | Result | Measured Evidence |
| --- | --- | :---: | --- |
| `Ramayana/Tools/Validation/validate_uproject_and_cpp.py` | Static / Headless | **`PASS`** | `FAILS=0, WARNS=0` (`5` `.ini`, `3` `.cs`, `17` `.h`, `14` `.cpp`, `13` `UCLASS`, `10` `USTRUCT`; **uncompiled — no UBT/UHT**) |
| `Ramayana/Tools/Validation/validate_localization.py` | Static / Headless | **`PASS`** | `FAILS=0, WARNS=0` (`113/113` keys across `en`, `hi_roman`, `hi_devanagari`; `113` Devanagari entries; `0` dupes/empties/stubs) |
| `Ramayana/Tools/Validation/validate_assets_manifest.py` | Static / Headless | **`PASS`** | `FAILS=0, WARNS=0` (`16` assets, `17` GLBs, `16` FBXs, `16` PNG textures, `20` QA renders, `9` concepts; all magic headers & LODs valid) |
| `Ramayana/Tools/Validation/validate_no_secrets.py` | Static / Headless | **`PASS`** | `FAILS=0` (`78` text files scanned; zero API keys, tokens, or `/opt/antigravity/tokens` leaks) |
| `python3 -m unittest discover -s Ramayana/Tests -p "test_*.py" -v` | Static / Headless | **`PASS`** | `15/15` tests passed in `0.018s` |
| Markdown Local Link Audit (`README.md`, `Docs/`, `Reports/`) | Static / Headless | **`PASS`** | `12` markdown files checked, `0` broken local links |
| Concept Art Visual Critique (`ArtSource/Concepts/*.png`) | Static / Headless | **`PASS`** | `9/9` PNGs inspected via `view_file` (with documented 3D-reference & RGB-to-RGBA notes; see §3) |
| Blender 3D Multi-View Visual Critique (`ArtSource/Renders/*.png`) | Static / Headless | **`PASS`** | Round 2 `FAIL` → Round 3 fixes visually verified via `view_file` (stylized pre-production blockout tier; see §4) |
| UE5 Compilation / UHT / UBT / PIE Gameplay Tests | UE5 Editor / UBT | **`BLOCKED`** | UE5 not installed on CPU-only VM (`NO_UE`, no GPU, insufficient RAM/disk) |
| Google Drive MKV Reference Video (`1a8Ur5tCeT1uYRjBNOn41oknnW29Hihcg`) | External Reference | **`BLOCKED`** | Unauthorized third-party `WEB-DL`/`HDHub4u` filename — download & playback intentionally skipped; zero timestamps invented |
| Android ARM64 Native Build & Signing (APK/AAB) | Build / Device | **`BLOCKED`** | Missing UE5 + Android NDK/CMake in `/opt/android-sdk` (API 36 platform itself IS present) |
| On-Device Gameplay, Touch UI, FPS, RAM, Thermals, Font Shaping | Physical Device | **`NOT TESTED`** | `adb devices -l` empty; no Android package compiled |

---

## 2. Full Acceptance Matrix

| ID | Area | Deliverable / Check | Tier | Status | Evidence Path & Notes |
| --- | --- | --- | --- | :---: | --- |
| ENV-01 | Toolchain | Blender 4.0.2, Git LFS 3.4.1, FFmpeg 6.1.1, system numpy 1.26.4 | Static / Headless | **`PASS`** | [`BUILD_REPORT.md`](BUILD_REPORT.md), [`ENVIRONMENT_REPORT.md`](ENVIRONMENT_REPORT.md) |
| ENV-02 | Android SDK | Platforms API 34/35/36, build-tools 33–35, JDK 21, Gradle 8.8, adb 1.0.41 | Static / Headless | **`PASS`** | `/opt/android-sdk` read-only check documented in [`BUILD_REPORT.md`](BUILD_REPORT.md) |
| ENV-03 | Engine / NDK | Unreal Engine 5 & Android NDK installed | UE5 / Build | **`BLOCKED`** | Absent on devbox (`85G` free disk, `15Gi` RAM, no GPU) |
| ENV-04 | Physical Device | Connected Android device (`adb devices -l`) | Physical Device | **`NOT TESTED`** | Device list empty |
| DOC-01 | Design & Roadmap | `README.md` + 6 docs under `Ramayana/Docs/` | Static / Headless | **`PASS`** | Verified non-empty, `0` broken links, `0` lorem stubs, honest `[EPIC CANON]` vs `[ORIGINAL SIDE QUEST]` tags |
| DOC-02 | Research & IP | `REFERENCE_ANALYSIS.md`, `ASSET_LICENSES.md`, `ENVIRONMENT_REPORT.md`, `DEVELOPMENT_LOG.md`, `KNOWN_ISSUES.md` | Static / Headless | **`PASS`** | Round 1 freshness polish fixed in `#15` (`REFERENCE_ANALYSIS.md:100`, `ASSET_LICENSES.md:15` updated to reference `#12`). Drive MKV honestly `BLOCKED` |
| LOC-01 | Localization Parity | `en.json`, `hi_roman.json`, `hi_devanagari.json` (locked schema `#7`) | Static / Headless | **`PASS`** | `113/113` matching keys, `0` dupes, `0` empties, `0` Devanagari leaks in `hi_roman`, respectful `अग्निकुंड` & grammar fixed in `#15` |
| LOC-02 | Devanagari Shaping | Live HarfBuzz shaping & truncation inside UE5 UMG viewport | UE5 Editor / Device | **`NOT TESTED`** | Requires Noto Sans Devanagari bundled + UE5 runtime |
| ART-01 | 2D Concepts | 9 Nano Banana 3 PNGs + `CONCEPT_PROMPTS.md` | Static / Headless | **`PASS`** | All 9 inspected via `view_file`; zero movie likenesses/watermarks/copyrighted UI (notes in §3) |
| ART-02 | 3D Asset Manifest | `asset_manifest.json`, 16 `.fbx`, 17 `.glb`, 16 `.blend`, 16 `.png` textures | Static / Headless | **`PASS`** | Valid GLB v2/FBX/PNG headers, monotonic LOD0>LOD1>LOD2, `UV=1`, `UCX_>=1`, `26` bones / `<=4` influences |
| ART-03 | 3D Visual Quality | 20 Cycles CPU QA renders (`ArtSource/Renders/*.png`) | Static / Headless | **`PASS`** | Round 2 defects **resolved in Round 3** (`#19`, re-inspected via `view_file`; see §4). Characters honestly tagged as stylized pre-production blockouts |
| UE-01 | Project & Configs | `Ramayana.uproject` + 5 `Config/Default*.ini` | Static / Headless | **`PASS`** | Round 1 critical plugin & double-scaling bugs fixed in `#16`; `0 FAIL, 0 WARN` |
| UE-02 | C++ Static Audit | `3` `.cs`, `17` `.h`, `14` `.cpp` across 9 gameplay subsystems | Static / Headless | **`PASS`** | Balanced delimiters, `#pragma once`, `.generated.h` last, `GENERATED_BODY()`, resolved includes, Round 1 defects fixed in `#16` |
| UE-03 | C++ Compilation | UnrealHeaderTool (UHT) & UnrealBuildTool (UBT) compile | UE5 Editor / UBT | **`BLOCKED`** | UE5 not installed on devbox |
| UE-04 | PIE / Combat / AI | Panchavati vertical slice flow, dodge/parry/bow, Lakshmana stuck recovery, save corruption recovery | UE5 Editor / PIE | **`BLOCKED`** | Requires compiled UE5 project & level import |
| UE-05 | Mobile Touch UI | Landscape safe-area HUD, button scale/offset, graphics tiers, reduced motion | Physical Device | **`NOT TESTED`** | Requires Android APK/AAB + physical phone |
| SEC-01 | Secret Hygiene | Repo-wide scan for API keys, tokens, credentials | Static / Headless | **`PASS`** | `validate_no_secrets.py`: `0` findings across `78` files |
| IP-01 | Copyright Policy | No actor likenesses, movie costumes, *Where Winds Meet* UI copies, or Drive MKV rip usage | Static / Headless | **`PASS`** | Verified across docs, localization, concept PNGs, renders, and source |

---

## 3. Visual Critique — 2D Concept Art (`Ramayana/ArtSource/Concepts/`)

Inspected all 9 generated PNGs via `view_file` against [`CONCEPT_PROMPTS.md`](../ArtSource/Concepts/CONCEPT_PROMPTS.md) (`#12`).

- **`concept_rama_turnaround.png` (`PASS`)**: Mirror-consistent quiver (right shoulder) & bow across front/side/back views, respectful original features, clean A-pose, zero watermarks. *Minor 3D ref note:* bow grip/string thickness shifts slightly in side view; model `SM_Prop_KodandaBow` separately.
- **`concept_lakshmana_turnaround.png` (`PASS`)**: Distinct leaner terracotta/cream silhouette vs Rama, consistent straps/pouch/quiver orientation.
- **`concept_sita_turnaround.png` (`PASS`)**: Dignified traditional drape, clean alignment guides. *Minor turnaround nit:* braid drapes forward over left shoulder in front view vs straight down back in side/back views.
- **`concept_hanuman_turnaround.png` (`PASS`)**: Respectful traditional sculptural proportions. *Known turnaround note:* tail pose varies across views (left / raised S-curve / right), already noted in `CONCEPT_PROMPTS.md` — normalize to a single neutral spline when rigging.
- **`concept_panchavati_forest_hermitage.png` (`PASS`)**: Strong foreground-to-waterfall sightline, grounded hut plinth, warm golden-hour atmosphere. Ideal mood target.
- **`concept_ayodhya_mithila_architecture.png` (`PASS`)**: Readable modular sandstone bays, stepped ghats, warm sunset lighting.
- **`concept_kishkindha_lanka_architecture.png` (`PASS`)**: Crisp exact-center diptych split with strong sunlit ochre/jade vs twilight basalt/bronze contrast.
- **`concept_weapons_props_sheet.png` (`PASS`)**: All 7 props isolated with clear materials. *Minor AI nit:* diya lamp shows a tiny extra curved wick arc floating in the oil pool — do not copy literally to 3D.
- **`concept_mobile_ui_icons.png` (`PASS` with import caveat)**: Symmetrical 3×3 unframed gold-bronze icons, zero copyrighted borders. **Not engine-ready yet:** stored as opaque RGB PNG on `#1C1B19` matte charcoal; must be sliced into 9 RGBA textures with careful flame-glow alpha keying before UE5 import.

---

## 4. Adversarial Defect & Repair Ledger (Rounds 1–3)

### A. `@director-docs` (Localization & Cross-Docs)
| Round | Finding | Severity | Resolution | Re-verified |
| :---: | --- | :---: | --- | :---: |
| R1 (`#14`) | `obj_02_speak_lakshmana` used `"चूल्हे"` / `"Chulhe"` (kitchen stove) instead of ashram hearth | Polish | Changed to `"अग्निकुंड के पास"` / `"Agnikunda ke paas"` (`#15`) | **`PASS`** |
| R1 (`#14`) | `lore.godavari_hymn.body` (`hi_roman.json`) duplicated `"bahati hui behti hai"` | Polish | Changed to `"saath lekar behti hai"` (`#15`) | **`PASS`** |
| R1 (`#14`) | `REFERENCE_ANALYSIS.md:100` & `ASSET_LICENSES.md:15` still said `"Pending @visual-design output"` | Polish | Updated to cite 9 completed concept PNGs in `CONCEPT_PROMPTS.md` (`#15`) | **`PASS`** |

### B. `@ue-gameplay` (UE5 Project, Configs & C++ — Static Only)
| Round | Finding | Severity | Resolution | Re-verified |
| :---: | --- | :---: | --- | :---: |
| R1 (`#14`) | `Ramayana.uproject` listed engine modules `GameplayTasks` & `AIModule` inside `Plugins` (UE5 fail-to-open) | **CRITICAL** | Removed both from `Plugins`; retained only `EnhancedInput` (`#16`) | **`PASS`** (static) |
| R1 (`#14`) | `DefaultDeviceProfiles.ini` compounded `MobileContentScaleFactor` × `ScreenPercentage` (`Android_Low` = 9.2% native pixels!) | **HIGH** | Locked `r.MobileContentScaleFactor=1.0`; scale solely via `r.ScreenPercentage` (`55`/`75`/`92`) (`#16`) | **`PASS`** (static) |
| R1 (`#14`) | `RamaPlayerCharacter.cpp` `PerformMeleeTrace` lacked self/faction guard (friendly fire on Lakshmana) | **HIGH** | Added `Enemy == this \|\| !Enemy->IsAlive() \|\| same-faction` guard (`#16`) | **`PASS`** (static) |
| R1 (`#14`) | `RamayanaSaveGame.cpp` `ComputeChecksum` summed `ObjectiveCounts` (`ObjSum`), letting equal-sum tampering pass CRC32 | **MEDIUM** | Replaced with sorted `key=value` serialization joined with `&` (`#16`) | **`PASS`** (static) |
| R1 (`#14`) | `SaveSubsystem.cpp` `LoadWithRecovery` skipped restoring `PlayerTransform`/`Health`/`Stamina` | **MEDIUM** | Added `!ContainsNaN()` transform restore + `ApplySavedVitals` finite clamp (`#16`) | **`PASS`** (static) |
| R1 (`#14`) | `RamaPlayerCharacter.cpp` `TriggerInteract` reused proximity delegate `OnInteractionAvailable` | **MEDIUM** | Added dedicated `OnInteractTriggered` delegate (`#16`) | **`PASS`** (static) |
| R1 (`#14`) | `LakshmanaCompanionAIController.cpp` called `GetAllActorsOfClass` every Tick in Follow/Wait | **LOW/PERF** | Throttled behind `HostileScanInterval = 0.35f` accumulator (`#16`) | **`PASS`** (static) |
| R1 (`#14`) | `DefaultEngine.ini` lacked `Projectile` collision profile; non-standard keys `bEnableBundletool` / `bEnableDynamicMaxFPS`; LDR vs Bloom mismatch | **LOW** | Added `Projectile` profile, removed non-standard keys, set `r.DefaultFeature.Bloom=False` (`#16`) | **`PASS`** (static) |

### C. `@blender-assets` (3D Geometry, Materials & Multi-View Renders)
| Round | Finding | Severity | Resolution (`#19`) | Re-verified (`view_file`) |
| :---: | --- | :---: | --- | :---: |
| R2 (`#18`) | Floating bow ~15–20 cm beside left hand on Rama, Lakshmana, Archer | **HIGH** | Bow grip centered inside left palm — detached gap eliminated on `rama_front`, `rama_rear`, `lakshmana_perspective`, `enemies_lineup` | **`PASS`** |
| R2 (`#18`) | Rama necklace clipped into chest/neck; wrist bracer clipped; uttariya fin pierced quiver; rear hair formed helmet flaps over bald nape | **HIGH** | Necklace & bracers cleared of skin, uttariya tucked under quiver, full rear cranium/nape hair fills back of skull (`rama_rear.png`) | **`PASS`** |
| R2 (`#18`) | River-crossing stone pathway slabs hovered flat over water with zero bridge structure | **HIGH** | Replaced with grounded timber-and-stone `SM_Bridge_Godavari` with side rails & piers (`panchavati_establishing.png`, `panchavati_aerial.png`) | **`PASS`** |
| R2 (`#18`) | Pure clipped `#FFFFFF` waterfall sheet + gap hole near crest rock | **HIGH** | Streaked jade-and-foam `tex_waterfall_albedo.png` (`emission=0.06`), crest rock gap sealed (`waterfall_cliff_perspective.png`) | **`PASS`** |
| R2 (`#18`) | Heavy sun-reflection firefly noise on aerial river water | **MEDIUM** | River roughness raised to `0.44`; aerial surface reads smoothly (`panchavati_aerial.png`) | **`PASS`** |
| R2 (`#18`) | `SM_Arch_StoneGate` awkward vertical outer pillar fins intersecting collar band + half-sunk plinth diyas | **MEDIUM** | Fins tucked cleanly beneath collar band; diyas seated flush on widened front plinth ledge (`stone_gate_front.png`) | **`PASS`** |
| R2 (`#18`) | `SM_Arch_HermitageHut` horizontal mud-wall seam + lower roof hip overlap line | **MEDIUM** | Continuous dark-teak waist dado rail cleanly seals wall seam; overhang skirt tucked beneath main tier (`hermitage_side.png`) | **`PASS`** |
| R2 (`#18`) | Faceted origami canopy / clay pot shading | **LOW** | Smooth shading on organic canopy/boulders; `ClayPot` raised to 26 lathe segments | **`PASS`** |

**Honest Art-Quality Caveat:** All 5 character `.glb`/`.fbx` meshes are **stylized mobile pre-production blockouts** (explicitly tagged as such in `asset_manifest.json` — blank mannequin faces, simplified limbs, stylized Brute armor). They are structurally clean, rigged (26 bones, `<=4` influences), grounded (`z_min=0.000m`), and within mobile triangle budgets, but require dedicated sculpting/retopology in Phase 3 to match the painterly detail of `ArtSource/Concepts/`.

---

## 5. Open Remaining Items Before Shipping

1. **Compile & Smoke-Test in UE5** on a GPU workstation (Win64/Linux/Android) with UHT/UBT + Cook + PIE.
2. **Slice & Alpha-Key `concept_mobile_ui_icons.png`** into 9 transparent RGBA sprites (`128×128` or `256×256`), preserving soft diya flame glow.
3. **Bundle Noto Sans Devanagari (`OFL-1.1`)** and verify Hindi shaping/line wrapping in real UE5 UMG viewports.
4. **Install Android NDK/CMake** and test signed ARM64 AAB/APK on physical entry-level (`4 GB` RAM) and mid-range (`6–8 GB` RAM) Android hardware (min API 26, target API 36).
5. **Phase 3 Character Sculpting / Texture Atlasing:** Replace stylized character blockouts with detailed hero/enemy sculpts and pack shared textures to trim duplicate `.glb` payload size (see [`PERFORMANCE_REPORT.md`](PERFORMANCE_REPORT.md)).

---

## 6. Round 4 Audit — UE5-Only Automation, Colab Builder & Free-GPU Research (`2026-12-26T19:07:00Z`)

User confirmed **Unreal Engine 5 ONLY (no Godot)**. Static/syntax/policy audit completed on `#25`, `#26`, `#27` and Round 4 repairs `#29`, `#30`.

| ID | Deliverable | Tier | Status | Evidence & Notes |
| --- | --- | --- | :---: | --- |
| R4-01 | `Ramayana/Reports/FREE_GPU_AND_UE5_BUILD_RESEARCH.md` & `KNOWN_ISSUES.md` | Static / Headless | **`PASS`** | Grounded strictly in verified `#22` facts (`GCP Always Free`, `$300` Trial, `Cloud Shell`, `Antigravity` 176 plugins/Starter Tier, `Colab` free-tier bans & `600s` MCP cap, `Drive` `5,120 GB` archive-only constraint, `EpicGames/UnrealEngine` HTTP 404, 2 security-gated Epic pages stopped cleanly). |
| R4-02 | `Ramayana/Ramayana.uproject` editor-only plugins | Static / Headless | **`PASS`** | Added `PythonScriptPlugin` & `EditorScriptingUtilities` with `"TargetAllowList": ["Editor"]` so Android APKs stay lean. `validate_uproject_and_cpp.py`: `PASS (0/0)`. |
| R4-03 | `Ramayana/Tools/Unreal/import_and_build_panchavati.py` | Static / Headless | **`PASS`** *(unexecuted)* | `py_compile` exit 0. Round 4 fixes verified on disk: explicit `unreal.Rotator(pitch=..., yaw=..., roll=...)` (`L311`), `DefaultDiffuse`/`DefaultNormal` defaults (`L169–188`), `unreal.Name("CP_PANCHAVATI_START")` (`L451`). Actual UE5 execution remains **`BLOCKED`** pending UE5 install. |
| R4-04 | `Ramayana/Tools/Colab/Ramayana_UE5_Android_Builder.ipynb` & `README_COLAB_UE5.md` | Static / Headless | **`PASS`** *(unexecuted)* | `nbformat 4.5`, `8` cells (`7/7` pure-Python code cells AST-valid, zero `!` magics). Round 4 enhancements verified on disk: Cell 5 runs `Build.sh RamayanaEditor Linux Development` before `UnrealEditor-Cmd`; Cell 7 redacts `github_pat_`; `README_COLAB_UE5.md` documents JDK 17 override for UE 5.5 Gradle. Live Colab execution remains **`NOT TESTED`** pending user-supplied official Epic archive. |
| R4-05 | Unified Validator & Unit Suite (`84` files scanned) | Static / Headless | **`PASS`** | `run_all.py`: `4/4 PASS` (`0 FAIL, 0 WARN`); `unittest discover`: `15/15 OK` (`0.020s`). |

### Round 4 Defect Ledger
| Round | File | Severity | Finding & Verified Fix | Status |
| :---: | --- | :---: | --- | :---: |
| R4 (`#28`) | `Tools/Unreal/import_and_build_panchavati.py:303` | **CRITICAL** | Positional `unreal.Rotator(p, y, r)` maps to `(roll, pitch, yaw)` in UE5 Python (would tilt Hut sideways, lay StoneGate/Lakshmana flat, flip enemies upside down, point sun upward). Fixed to keyword args (`L311`, `#30`). | **`PASS`** |
| R4 (`#28`) | `Tools/Unreal/import_and_build_panchavati.py:179–181` | **MEDIUM** | `NormalTex` connected unconditionally on 8/13 albedo-only MaterialInstances. Bound `/Engine/EngineMaterials/DefaultNormal` & `DefaultDiffuse` defaults (`L169–188`, `#30`). | **`PASS`** |
| R4 (`#28`) | `Tools/Colab/Ramayana_UE5_Android_Builder.ipynb` (Cell 5 & 7) | **LOW** | Added `Build.sh RamayanaEditor Linux Development` before headless Python import, `github_pat_` log redaction, and JDK 17 note (`#29`). | **`PASS`** |

---

## 7. Round 5 Audit — Realism Upgrade, RGBA UI Icons, Phone CI & Lookdev (`2026-12-27T02:36:00Z`)

All Round 5 assignments (`#32`–`#36`, resumed `#43`) audited via automated validators, YAML/AST checks, programmatic RGBA checks, and adversarial `view_file` inspection of generated PNGs.

| ID | Deliverable | Tier | Status | Evidence & Notes |
| --- | --- | --- | :---: | --- |
| R5-01 | `.github/workflows/validate_ramayana.yml` & `build_ue5_android.yml` (`#39`) | Static / Headless | **`PASS`** | Validated with `/usr/bin/python3` `yaml.safe_load` (`jobs=['validate']`, `jobs=['build-android']`). Honest self-hosted runner disk note, official-only UE5 resolution, secret redaction (`AIza`/`ghp_`/`github_pat_`/`ya29`/`AUTHORIZATION: basic`/passwords). Live GitHub Actions execution **`NOT TESTED`**. |
| R5-02 | `Tools/Colab/Ramayana_UE5_Android_Builder.ipynb` & `README_COLAB_UE5.md` (`#39`) | Static / Headless | **`PASS`** *(unexecuted)* | `nbformat 4.5`, `7/7` pure-Python code cells AST-valid, clones `ramyan-game` + `git lfs pull` (Drive `.zip` fallback), supports Drive UE5 zip/cache + optional `GH_EPIC_TOKEN`. Live Colab execution **`NOT TESTED`**. |
| R5-03 | `Tools/Unreal/import_and_build_panchavati.py` (`#37`, `#41`) | Static / Headless | **`PASS`** *(unexecuted)* | `py_compile` exit 0. Round 5 caught & verified fix for `unreal.Color` BGRA positional bug → explicit `r/g/b/a` kwargs (`L528/580/598`, `#41`); `Rotator` kwargs intact (`L509`); `MI_Water_Godavari`, `MI_Foliage_Masked`, UI icon import, golden-hour lighting & unshadowed diya lights. UE5 execution **`BLOCKED`**. |
| R5-04 | `Docs/PHONE_DEV_GUIDE.md`, `README.md`, `CHAPTERS_AND_QUESTS.md` (`#38`, `#42`) | Static / Headless | **`PASS`** | Round 5 caught & verified fix aligning quest IDs to C++ (`Q_PANCHAVATI_MAIN`, `Q_PANCHAVATI_SHRINE` — zero stale refs). Colab badge + UE5-only notes clean. |
| R5-05 | `Tools/Assets/slice_ui_icons.py` + `9` RGBA icons (`#44`) | Static / Headless | **`PASS`** | `py_compile` exit 0. Verified `9/9` byte-for-byte identical `256×256` RGBA PNGs in `ArtSource/Textures/UI/` & `Content/UI/Icons/`, `border_alpha=0` on all 9. Inspected `preview_icons_alpha.png` via `view_file`: crisp enclosed-loop cutouts (bowstring/kamandalu handle), soft diya flame aura, zero dark halos, centered lotus. |
| R5-06 | Blender v2 Assets & `21` QA Renders (`#45`) | Static / Headless | **`PASS`** *(with honest v2 backlog notes)* | `validate_assets_manifest.py`: `PASS (0/0)` — `16` assets (`68,978` LOD0 / `36,865` LOD1 / `19,973` LOD2 tris), `21` textures, `207,872` instanced tris, `26` bones / `<=4` inf, `100%` UV/UCX. Visually inspected `rama_closeup_face`, `rama_front`, `rama_rear`, `lakshmana_perspective`, `enemies_lineup`, `panchavati_{establishing,aerial,gameplay}`, `banyan_tree_perspective`, `hermitage_perspective`, `stone_gate_front`. Massive leap on RGBA frond canopies, golden-hour mist, marigold veranda garland, fluted lotus StoneGate, zari-bordered dhotis, wooden padukas, and painted tilak/eyes! |
| R5-07 | Unified Suite (`run_all.py` + `unittest`) | Static / Headless | **`PASS`** | `4/4` validators `PASS` (`88` files secret-scanned, `0` findings); `15/15` unit/contract tests `OK` (`0.023s`). |

### Round 5 Defect Ledger & Honest Non-Blocking Polish Backlog
| Round | File / Asset | Severity | Finding / Status |
| :---: | --- | :---: | --- |
| R5 (`#40`) | `Tools/Unreal/import_and_build_panchavati.py` (`L527/579/597`) | **HIGH** | Positional `unreal.Color(r,g,b,a)` maps to `(b,g,r,a)` in UE5 Python (blue diyas/sun, peach sky fill). Fixed to explicit keyword args (`#41`) → **`PASS`**. |
| R5 (`#40`) | `Docs/PHONE_DEV_GUIDE.md:96` & `CHAPTERS_AND_QUESTS.md` | **LOW** | Stale quest IDs `Q_Main_GuardPanchavati` / `Q_Side_RiverLamps` → aligned to C++ `Q_PANCHAVATI_MAIN` / `Q_PANCHAVATI_SHRINE` (`#42`) → **`PASS`**. |
| R5 (Backlog) | `enemies_lineup.png` (`SM_Enemy_Brute`) | Non-blocking (Phase 3) | Brute's golden `gada` mace head is specularly blown out near white (reads like a glowing swirl), and lamellar chest/shoulder plates sit slightly spaced like flat silver slats. |
| R5 (Backlog) | `rama_front.png` & `lakshmana_perspective.png` | Non-blocking (Phase 3) | Right-hand articulated finger beads show tiny visual gaps below the wrist cuff rather than a fused palm mesh. Characters remain accurately tagged as `"stylized-realistic mobile character v2"` (not film-grade sculpted meshes). |

---

## 8. Round 6 Audit — Targeted Character Polish, Live WebPreview PWA & GLB Optimization (`2026-12-27T03:39:00Z`)

All 4 Round 6 assignments (`#47`–`#50`, checklist `#51`) independently verified and **`PASS`**:

| ID | Deliverable | Tier | Status | Evidence & Notes |
| --- | --- | --- | :---: | --- |
| R6-01 | Blender Character Polish (`#54`) | Static / Headless | **`PASS`** | `validate_assets_manifest.py`: `PASS (0/0)` — `16` assets (`74,994` LOD0 / `40,066` LOD1 / `21,705` LOD2 tris; `213,888` instanced scene tris). Visually verified via `view_file`: Brute `gada` mace head now sculpted vertically-fluted aged bronze (zero specular blowout); Brute lamellar slats tightly interlocked (zero torso gaps); Rama/Lakshmana right-hand palms & fingers connected cleanly into wrist cuffs. |
| R6-02 | Live WebPreview PWA & Gameplay (`#53`) | Static / Headless | **`PASS`** | `node --check game.js` & `sw.js` exit 0; `manifest.json` valid (`fullscreen`/`landscape`, 2 icons exist); zero Google Fonts URLs; zero root-relative `/assets/` or `/vendor/` paths; `sw.js` (`ramayana-v2`) precaches 20/20 existing `public/` files + 3/3 `node_modules/three/` vendor files (mounted by `server.js` / copied on `gh-pages` deploy, wrapped in `Promise.allSettled`). Confirmed `cloneEnemyMaterials`, `resolveObstacles`, `isDeepWater`, `riverShaderMat`, `waterfallShaderMat`, `hitstop`, `damagePop`, `telegraph`, Cancel Aim pill, Web Audio breeze/footsteps, and portrait rotate tip. Live browser/phone playtest **`NOT TESTED`**. |
| R6-03 | PWA Icons & Optimized GLBs (`#55`) | Static / Headless | **`PASS`** | Visually inspected `icon_lotus_512.png` (`512×512` RGBA, crisp gold rounded border on `#1e1710`) + verified `icon_lotus_192.png` (`192×192` RGBA). Independently parsed both optimized GLBs: `Panchavati_VerticalSlice.glb` `11,365,932 B` → **`4,253,256 B` (`4.06 MiB`, -62.6%)**, `magic=b'glTF' v2`, 4-byte chunk alignment, `149` nodes (all 4 required nodes present), `21` images (`<=512px`, `tex_foliage_leaf_card` RGBA alpha intact); `SM_Prop_Arrow.glb` `1,437,368 B` → **`69,700 B` (`0.07 MiB`, -95.2%)**. |
| R6-04 | Docs Cleanup (`#52`) | Static / Headless | **`PASS`** | `KNOWN_ISSUES.md` (`KI-013` updated + Live Web Preview table), `README.md` (Play Live badge + PWA install tip), `DEVELOPMENT_LOG.md`. `16` markdown files, `0` broken local links. |
| R6-05 | Unified Suite (`run_all.py` + `unittest`) | Static / Headless | **`PASS`** | Added `node_modules` to `validate_no_secrets.py` `SKIP_DIRS`. `run_all.py`: `4/4 PASS` (`0 FAIL, 0 WARN`, `102` files secret-scanned); `unittest discover`: `15/15 OK` (`0.025s`). |



