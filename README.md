# Ramayana — The Divine Journey

[![Play Live Web Preview](https://img.shields.io/badge/Play%20Live-Panchavati%20Web%20Preview-D97724)](https://shandilyaa349-cmd.github.io/ramyan-game/)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/shandilyaa349-cmd/ramyan-game/blob/main/Ramayana/Tools/Colab/Ramayana_UE5_Android_Builder.ipynb)
![Engine](https://img.shields.io/badge/Engine-Unreal%20Engine%205%20Only-0E1128)
![CI Validation](https://img.shields.io/badge/CI-validate__ramayana.yml-2E7D32)

A culturally respectful, offline-first, Android-targeted 3D third-person action-adventure RPG inspired by the traditional **Ramayana** epic (Valmiki tradition). Built with a **free-first, original-assets-only** multi-agent pipeline targeting **Unreal Engine 5 (NO Godot)** mobile performance and authentic ancient Indian architectural and natural aesthetics.

## Playable 3D Panchavati Web Preview (Companion Build — Installable PWA)

- **Live Link:** **<https://shandilyaa349-cmd.github.io/ramyan-game/>** (deployed via `gh-pages`, commits `b127c05`, `07f6d74`; Round 6 polish underway).
- **Google Drive Archive:** `MyDrive/Ramayana - The Divine Journey/06 - Live Playable Web Preview`
- **Install on Android Home Screen (PWA):** Open the live link in Chrome on Android → tap **⋮ Menu → Add to Home screen / Install app** for **fullscreen landscape play** with offline service-worker asset caching (`manifest.json` + `sw.js`, rolling out in Round 6 `#48`/`#50`).
- **Honest Engine Note:** The Web Preview lets you explore and test Panchavati immediately in a browser while the **native Unreal Engine 5 Android `.apk` remains `BLOCKED` on this VM** (no UE5 installation, GPU, or NDK; see [PHONE_DEV_GUIDE.md](Ramayana/Docs/PHONE_DEV_GUIDE.md)).

> **Project Status (`dea4b9a` / `b127c05` / `07f6d74` + Round 6 in progress):** Round 5 completed & QA-verified (`4/4` static validators PASS, `15/15` tests PASS, `16` Blender v2 assets / `17` GLBs / `16` FBXs / `21` PBR textures / `9` original concepts / `9` sliced `256×256` RGBA UI icons, phone-first CI & Colab builder). Round 6 adds Brute/hand polish, solid WebPreview collision, procedural animations, combat feel/parry telegraphs, animated river/waterfall shader, ambient audio, PWA offline install, and optimized GLBs.

## Key Pillars

- **Epic Authenticity & Respect:** Grounded in the traditional narrative of the Ramayana. Original invented optional side quests are explicitly tagged separately from traditional canon.
- **No Copyrighted Material:** Zero movie scenes, actor likenesses, film dialogue, copyrighted soundtracks, proprietary game assets, or *Where Winds Meet* UI branding.
- **Offline-First & Free-First:** Zero mandatory accounts, cloud LLMs, ads, or microtransactions in the core vertical slice.
- **UE5 Android-Ready Architecture:** Mobile Forward rendering, ASTC preferred (ETC2 fallback), scalable LOW/MEDIUM/HIGH presets, customizable landscape touch HUD, Target SDK API 36 awareness, editor-only Python auto-builder (`TargetAllowList: ["Editor"]`).
- **Multi-Locale Support:** Matching 113-key string tables for English (`en`), Romanized Hindi (`hi_roman`), and Devanagari Hindi (`hi_devanagari`).

## GitHub Actions CI & 1-Tap Phone Build

- **Automatic Validation (`.github/workflows/validate_ramayana.yml`):** Runs on `push` / `pull_request` to `main` (static C++/`.uproject` checks, localization parity, `asset_manifest.json` budgets, secret scan, `unittest` suite, `py_compile`, and Colab notebook AST validation).
- **Manual Android Build (`.github/workflows/build_ue5_android.yml`):** Triggerable directly from the **GitHub Android app** (`Actions → Run workflow`, requires linked Epic/UE5 archive or self-hosted runner).
- **1-Tap Google Colab Builder:** Open [`Ramayana_UE5_Android_Builder.ipynb`](Ramayana/Tools/Colab/Ramayana_UE5_Android_Builder.ipynb) using the badge above — clones latest `ramyan-game` (+ LFS), extracts official UE5 archive (or `GH_EPIC_TOKEN` shallow clone) to `/content/`, builds `RamayanaEditor` + Panchavati `.umap`, packages Android ASTC, and saves redacted logs + `.apk` to `MyDrive/Ramayana - The Divine Journey/Builds/Android/`.

## Repository Layout

```text
ramyan-game/
├── README.md
├── .github/workflows/                   # validate_ramayana.yml & build_ue5_android.yml
└── Ramayana/
    ├── Ramayana.uproject                # UE5 project descriptor (uncompiled on this VM)
    ├── Config/                          # Mobile rendering, input, scalability, device profiles
    ├── Source/Ramayana/                 # Modular UE5 C++ (Characters, Combat, AI, Quests, Save, UI, Localization)
    ├── Content/
    │   ├── Localization/                # en.json, hi_roman.json, hi_devanagari.json (113 keys each)
    │   └── UI/Icons/                    # 9 sliced 256×256 RGBA mobile UI icons
    ├── WebPreview/                      # Live Three.js companion PWA preview (gh-pages)
    ├── ArtSource/
    │   ├── Concepts/                    # 9 original concept art sheets & prompt registry
    │   ├── Blender/                     # Generated .blend master assets & Panchavati scene
    │   ├── Exports/                     # Dual-format .glb/.fbx exports + asset_manifest.json
    │   ├── Textures/                    # 21 procedural earthy PBR textures (+ UI/ RGBA icons)
    │   └── Renders/                     # 21 multi-view headless Cycles CPU QA renders
    ├── Tools/
    │   ├── Blender/                     # Headless Blender 4.0.2 asset generation pipeline
    │   ├── Unreal/                      # import_and_build_panchavati.py UE5 Editor automation
    │   ├── Colab/                       # Ramayana_UE5_Android_Builder.ipynb + README_COLAB_UE5.md
    │   ├── Assets/                      # slice_ui_icons.py RGBA UI icon slicing script
    │   ├── Build/                       # Environment check, SDK check & UE5 build templates
    │   └── Validation/                  # Automated Python static/schema/secret validators
    ├── Tests/                           # Automated static test suites & test plans (15/15 PASS)
    ├── Docs/                            # Master plan, GDD, phone guide, tech arch, quests, licenses
    └── Reports/                         # Honest environment, build, QA, perf, free-GPU & reference logs
```

## Quick Documentation Map

| Document | Purpose |
| --- | --- |
| [PHONE_DEV_GUIDE.md](Ramayana/Docs/PHONE_DEV_GUIDE.md) | Step-by-step free-first Android phone guide (Epic link, Colab, GitHub app, APK install) |
| [MASTER_PLAN.md](Ramayana/Docs/MASTER_PLAN.md) | Vision, phases, agent swarm roles, engine strategy & exit criteria |
| [TASKS.md](Ramayana/Docs/TASKS.md) | Tracked milestones and task statuses across all workstreams |
| [GAME_DESIGN.md](Ramayana/Docs/GAME_DESIGN.md) | Core loop, combat, companion AI, controls, accessibility & UI layout |
| [CHAPTERS_AND_QUESTS.md](Ramayana/Docs/CHAPTERS_AND_QUESTS.md) | All 9 epic chapters + deep Panchavati vertical slice (`Q_PANCHAVATI_MAIN` / `Q_PANCHAVATI_SHRINE`) |
| [TECHNICAL_ARCHITECTURE.md](Ramayana/Docs/TECHNICAL_ARCHITECTURE.md) | UE5 C++ architecture, Android API 36 notes & headless pipelines |
| [ASSET_LICENSES.md](Ramayana/Docs/ASSET_LICENSES.md) | Asset provenance, originality guarantees & third-party license tracking |
| [FREE_GPU_AND_UE5_BUILD_RESEARCH.md](Ramayana/Reports/FREE_GPU_AND_UE5_BUILD_RESEARCH.md) | Verified Google Cloud/Colab/Drive/Marketplace limits & UE5 Linux specs |
| [ENVIRONMENT_REPORT.md](Ramayana/Reports/ENVIRONMENT_REPORT.md) | Verified hardware, OS, SDK, AI model & plugin constraints |
| [REFERENCE_ANALYSIS.md](Ramayana/Reports/REFERENCE_ANALYSIS.md) | Research facts vs proposed patterns & copyright exclusion log |
| [DEVELOPMENT_LOG.md](Ramayana/Reports/DEVELOPMENT_LOG.md) | Chronological session log grounded in real UTC timestamps |
| [KNOWN_ISSUES.md](Ramayana/Reports/KNOWN_ISSUES.md) | Open blockers, live Web Preview tracker & honest mitigations |

## Honest Build & Verification Summary (Commit `07f6d74` + Round 6)

- **Static & Automated Validation:** `PASS` (`4/4` validators in `run_all.py`, `15/15` tests in `Ramayana/Tests/`, `113/113` locale keys, `0` secrets across `88` scanned files — see `Ramayana/Reports/QA_REPORT.md`).
- **3D Assets, UI Icons & Concept Art:** Round 5 `PASS` (`16` assets = `68,978` LOD0 / `36,865` LOD1 / `19,973` LOD2 tris, `207,872` instanced scene tris, `17` GLBs, `16` FBXs, `21` PBR textures, `21` renders, `9` original concepts, `9` sliced `256×256` RGBA UI icons). *Round 6 targeted Brute/hand polish underway.*
- **Live 3D Web Preview (PWA Companion):** `PASS` live on GitHub Pages (`b127c05`, `07f6d74`) + Drive archive; Round 6 collision, procedural animation, combat feel, shaders, audio & PWA upgrades underway.
- **Native Unreal Engine 5 Compile / Packaging (APK/AAB):** `BLOCKED` on this VM (no UE5, no GPU, no NDK; `shandilyaa349-cmd` GitHub returns HTTP 404 on `EpicGames/UnrealEngine` until linked).
- **Physical Android Device Testing (FPS/thermal/touch/HarfBuzz):** `NOT TESTED` (no connected device; no emulator system images).
- **Google Drive Reference Video (`1a8Ur5tCeT1uYRjBNOn41oknnW29Hihcg`):** `BLOCKED` (download/analysis skipped under copyright/lawful-access policy — filename indicates an unauthorized third-party `WEB-DL`/`HDHub4u` film rip; zero timestamps invented).

## Next Steps to Native UE5 Android APK

1. Follow [PHONE_DEV_GUIDE.md](Ramayana/Docs/PHONE_DEV_GUIDE.md) to link your Epic Games account to GitHub (or upload official `Linux_Unreal_Engine_5*.zip` to Google Drive).
2. Run either the **1-tap Colab notebook** or **`.github/workflows/build_ue5_android.yml`** (or build locally on a 32 GB RAM / 8 GB+ VRAM workstation) executing `import_and_build_panchavati.py` + `RunUAT.sh BuildCookRun`.
3. Install the resulting ARM64 ASTC `.apk` from Drive/Artifacts and execute the offline airplane-mode checklist.
