# Tasks & Milestones — Ramayana: The Divine Journey

**Last Verified Timestamp:** `2026-12-26T18:03:33Z`
**Status Vocabulary:** `PASS` | `FAIL` | `BLOCKED` | `NOT TESTED` | `IN PROGRESS` | `PENDING`

> Note: Entries owned by other swarm members remain `IN PROGRESS` / `PENDING` until those owners report completion and `@qa-verifier` audits them.

---

## Workstream A — Environment, Build & Repo Skeleton (`toolchain-setup`)

| ID | Task | Status | Notes / Evidence |
| --- | --- | --- | --- |
| A-01 | Inspect OS, CPU, RAM, disk, GPU, Android SDK, JDK, Gradle, ADB | `PASS` | Verified Ubuntu 24.04.5, 4 vCPU, 15 GiB RAM, 85 GB avail, no GPU, API 34/35/36, JDK 21, Gradle 8.8, ADB 1.0.41 |
| A-02 | Install `blender`, `git-lfs`, `ffmpeg` (free apt packages) | `PASS` | `blender 4.0.2`, `git-lfs 3.4.1`, `ffmpeg 6.1.1-3ubuntu5`, `+530.3 MiB` delta (`#10`) |
| A-03 | Create `Ramayana/` directory skeleton, `.gitignore`, `.gitattributes` | `PASS` | Completed by `@toolchain-setup` (`#8`, `#10`), 10 LFS patterns |
| A-04 | Author `Tools/Build/` checks & UE5 packaging templates | `PASS` | Templates guarded & verified by `@toolchain-setup` (`#10`) |
| A-05 | Write `Reports/BUILD_REPORT.md` | `PASS` | Completed by `@toolchain-setup` (`#10`) |
| A-06 | Install Android NDK & emulator system images | `BLOCKED` | Deferred (large downloads; no hardware acceleration on headless VM) |
| A-07 | Install Unreal Engine 5.x Linux Editor | `BLOCKED` | Insufficient disk/RAM/no GPU on current devbox |

## Workstream B — Direction, Research, Narrative & Localization (`director-docs`)

| ID | Task | Status | Notes / Evidence |
| --- | --- | --- | --- |
| B-01 | Rewrite root `README.md` with honest overview & map | `PASS` | `README.md` |
| B-02 | Author `Docs/MASTER_PLAN.md` | `PASS` | `Ramayana/Docs/MASTER_PLAN.md` |
| B-03 | Author `Docs/TASKS.md` | `PASS` | `Ramayana/Docs/TASKS.md` |
| B-04 | Author `Docs/GAME_DESIGN.md` | `PASS` | `Ramayana/Docs/GAME_DESIGN.md` |
| B-05 | Author `Docs/TECHNICAL_ARCHITECTURE.md` | `PASS` | `Ramayana/Docs/TECHNICAL_ARCHITECTURE.md` |
| B-06 | Author `Docs/ASSET_LICENSES.md` | `PASS` | `Ramayana/Docs/ASSET_LICENSES.md` |
| B-07 | Author `Docs/CHAPTERS_AND_QUESTS.md` (9 chapters + Panchavati slice) | `PASS` | `Ramayana/Docs/CHAPTERS_AND_QUESTS.md` |
| B-08 | Author `Reports/ENVIRONMENT_REPORT.md` | `PASS` | Merged exact `@toolchain-setup` versions (`#10`) |
| B-09 | Author `Reports/REFERENCE_ANALYSIS.md` | `PASS` | Verified `#9` research folded in; Drive MKV policy-excluded |
| B-10 | Author `Reports/DEVELOPMENT_LOG.md` & `KNOWN_ISSUES.md` | `PASS` | Grounded in real UTC timestamps |
| B-11 | Author `Content/Localization/{en,hi_roman,hi_devanagari}.json` | `PASS` | 113 identical keys verified across all 3 locales (0 dups, 0 empties, Devanagari check PASS) |
| B-12 | Google Drive reference MKV (`1a8Ur5tCeT1uYRjBNOn41oknnW29Hihcg`) | `BLOCKED` | Excluded: filename indicates unauthorized `WEB-DL`/`HDHub4u` rip; skipped |
| B-13 | Fold live browser findings (Where Winds Meet / blogs / UCLA MANAS) into `REFERENCE_ANALYSIS.md` | `PASS` | Integrated from `#9` |

## Workstream C — Visual Design & Concept Art (`visual-design`)

| ID | Task | Status | Notes / Evidence |
| --- | --- | --- | --- |
| C-01 | Author `ArtSource/Concepts/CONCEPT_PROMPTS.md` | `PASS` | Completed by `@visual-design` (`#12`); prompts, dims & SHA-256 logged |
| C-02 | Generate 9 original concept PNGs (characters, environments, props, UI icons) | `PASS` | 9 RGB PNGs verified; QA Round 1 `PASS WITH NOTES` (`#14`; UI icons need RGBA keying before UE5 import) |

## Workstream D — 3D Assets, World Greybox & Renders (`blender-assets`)

| ID | Task | Status | Notes / Evidence |
| --- | --- | --- | --- |
| D-01 | Write Blender 4.x modular Python scripts (`Tools/Blender/*.py`) | `IN PROGRESS` | Handled by `@blender-assets` |
| D-02 | Execute headless Blender build → `.blend`, `.glb`, `.fbx`, `asset_manifest.json` | `PENDING` | Waits for `@toolchain-setup` Blender confirmation |
| D-03 | Generate procedural earthy PBR textures (`ArtSource/Textures/*.png`) | `PENDING` | Handled by `@blender-assets` |
| D-04 | Render multi-angle QA PNGs (`ArtSource/Renders/*.png`) | `PENDING` | Handled by `@blender-assets` |
| D-05 | Adversarial visual critique & up to 3 repair passes | `PENDING` | Joint with `@qa-verifier` |

## Workstream E — UE5 C++ Architecture & Mobile Configs (`ue-gameplay`)

| ID | Task | Status | Notes / Evidence |
| --- | --- | --- | --- |
| E-01 | Author `Ramayana.uproject` and `Config/*.ini` (Mobile Forward, API 36, LOW/MED/HIGH) | `IN PROGRESS` | Handled by `@ue-gameplay` |
| E-02 | Author Build/Target files & modular C++ subsystems | `IN PROGRESS` | Uncompiled source ready for UE5 workstation |
| E-03 | Static validation (JSON, headers, balanced braces, `UCLASS`/`GENERATED_BODY`) | `PENDING` | Audited by `@qa-verifier` |
| E-04 | Compile with UnrealBuildTool (UBT) & Cook content | `BLOCKED` | No UE5 installation on devbox |

## Workstream F — QA, Performance & Security Auditing (`qa-verifier`)

| ID | Task | Status | Notes / Evidence |
| --- | --- | --- | --- |
| F-01 | Write validators under `Tools/Validation/` & `Tests/` | `IN PROGRESS` | Handled by `@qa-verifier` |
| F-02 | Audit Docs, Reports & 3-locale Localization parity | `PENDING` | Will be triggered by `@director-docs` |
| F-03 | Audit `.uproject`, Configs & UE5 C++ source | `PENDING` | Will be triggered by `@ue-gameplay` |
| F-04 | Audit 3D `asset_manifest.json` budgets & visually critique renders/concepts | `PENDING` | Will be triggered by `@blender-assets` / `@visual-design` |
| F-05 | Write `Reports/QA_REPORT.md` & `Reports/PERFORMANCE_REPORT.md` | `PENDING` | Handled by `@qa-verifier` |

## Workstream G — External Workstation & Android Device Gate (Future)

| ID | Task | Status | Notes / Evidence |
| --- | --- | --- | --- |
| G-01 | Compile UE5 project or execute Godot 4.x import path | `NOT TESTED` | Requires GPU workstation |
| G-02 | Record original voiceover (EN/HI), ambient forest audio & traditional music | `NOT TESTED` | Future audio production phase |
| G-03 | Bundle & verify Devanagari shaping font (e.g., Noto Sans Devanagari, SIL OFL) | `NOT TESTED` | Engine runtime verification required |
| G-04 | Package signed ARM64 APK/AAB (Target SDK 36, Play Billing 8.x N/A offline) | `BLOCKED` | Requires UE5/engine + NDK + keystore |
| G-05 | Physical Android device QA (FPS, frame time, PSS, thermals, touch) | `NOT TESTED` | Zero devices attached |
