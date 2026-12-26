# Ramayana — The Divine Journey

A culturally respectful, offline-first, Android-targeted 3D third-person action-adventure RPG inspired by the traditional **Ramayana** epic (Valmiki tradition). Built with a **free-first, original-assets-only** multi-agent pipeline targeting mobile performance and authentic ancient Indian architectural and natural aesthetics.

> **Project Status:** Pre-production & Vertical Slice Source Complete (Panchavati). Unreal Engine 5 is **not installed** on the current headless Linux build VM; the UE5 project architecture and modular C++ gameplay systems are preserved for workstation compilation, alongside documented Godot 4.x / Unity portability pathways.

## Key Pillars

- **Epic Authenticity & Respect:** Grounded in the traditional narrative of the Ramayana. Original invented optional side quests are explicitly tagged separately from traditional canon.
- **No Copyrighted Material:** Zero movie scenes, actor likenesses, film dialogue, copyrighted soundtracks, proprietary game assets, or *Where Winds Meet* UI branding.
- **Offline-First & Free-First:** Zero mandatory accounts, cloud LLMs, ads, or microtransactions in the core vertical slice.
- **Android-Ready Architecture:** Mobile Forward rendering, ASTC preferred (ETC2 fallback), scalable LOW/MEDIUM/HIGH presets, customizable landscape touch HUD, Target SDK API 36 awareness.
- **Multi-Locale Support:** Matching string tables for English (`en`), Romanized Hindi (`hi_roman`), and Devanagari Hindi (`hi_devanagari`).

## Repository Layout

```text
ramyan-game/
├── README.md
└── Ramayana/
    ├── Ramayana.uproject                # UE5 project descriptor (uncompiled on this VM)
    ├── Config/                          # Mobile rendering, input, scalability, device profiles
    ├── Source/Ramayana/                 # Modular UE5 C++ (Characters, Combat, AI, Quests, Save, UI, Localization)
    ├── Content/
    │   └── Localization/                # en.json, hi_roman.json, hi_devanagari.json
    ├── ArtSource/
    │   ├── Concepts/                    # Original concept art & prompt registry
    │   ├── Blender/                     # Generated .blend master assets & Panchavati scene
    │   ├── Exports/                     # Dual-format .glb/.fbx exports + asset_manifest.json
    │   ├── Textures/                    # Procedural earthy PBR textures
    │   └── Renders/                     # Multi-view headless QA renders
    ├── Tools/
    │   ├── Blender/                     # Headless Blender 4.x asset generation pipeline
    │   ├── Build/                       # Environment check, SDK check & UE5 build templates
    │   └── Validation/                  # Automated Python static/schema/secret validators
    ├── Tests/                           # Automated static test suites & test plans
    ├── Docs/                            # Master plan, GDD, tech architecture, quests, licenses
    └── Reports/                         # Honest environment, build, QA, perf, reference logs
```

## Quick Documentation Map

| Document | Purpose |
| --- | --- |
| [MASTER_PLAN.md](Ramayana/Docs/MASTER_PLAN.md) | Vision, phases, agent swarm roles, engine strategy & exit criteria |
| [TASKS.md](Ramayana/Docs/TASKS.md) | Tracked milestones and task statuses across all workstreams |
| [GAME_DESIGN.md](Ramayana/Docs/GAME_DESIGN.md) | Core loop, combat, companion AI, controls, accessibility & UI layout |
| [CHAPTERS_AND_QUESTS.md](Ramayana/Docs/CHAPTERS_AND_QUESTS.md) | All 9 epic chapters + deep Panchavati vertical slice (15–25 min target) |
| [TECHNICAL_ARCHITECTURE.md](Ramayana/Docs/TECHNICAL_ARCHITECTURE.md) | UE5 C++ architecture, Android API 36 notes, Godot/Unity portability |
| [ASSET_LICENSES.md](Ramayana/Docs/ASSET_LICENSES.md) | Asset provenance, originality guarantees & third-party license tracking |
| [ENVIRONMENT_REPORT.md](Ramayana/Reports/ENVIRONMENT_REPORT.md) | Verified hardware, OS, SDK, AI model & plugin constraints |
| [REFERENCE_ANALYSIS.md](Ramayana/Reports/REFERENCE_ANALYSIS.md) | Research facts vs proposed patterns & pending live-reference placeholders |
| [DEVELOPMENT_LOG.md](Ramayana/Reports/DEVELOPMENT_LOG.md) | Chronological session log grounded in real UTC timestamps |
| [KNOWN_ISSUES.md](Ramayana/Reports/KNOWN_ISSUES.md) | Open blockers, risks & honest mitigations |

## Honest Build & Verification Summary

- **Unreal Engine 5 Build / Packaging (APK/AAB):** `BLOCKED` on this VM (no UE5 installation, no GPU, no Android NDK, limited disk/RAM).
- **Physical Android Device Testing (FPS/thermal/touch):** `NOT TESTED` (no connected device via `adb devices -l`; no emulator system images).
- **Blender Headless 3D Pipeline & Exports:** Managed by `@blender-assets` — see `Ramayana/ArtSource/Exports/asset_manifest.json` and `Ramayana/Reports/QA_REPORT.md`.
- **Static Validation (C++ syntax/includes, `.uproject` JSON, localization parity, secret scan):** Managed by `@qa-verifier` — see `Ramayana/Reports/QA_REPORT.md`.
- **Google Drive Reference Video (`1a8Ur5tCeT1uYRjBNOn41oknnW29Hihcg`):** `BLOCKED` (download/analysis skipped under copyright/lawful-access policy — filename indicates an unauthorized third-party `WEB-DL`/`HDHub4u` film rip; zero timestamps invented).

## Next Steps to Reach Playable Android APK

1. Open `Ramayana/Ramayana.uproject` on a GPU-equipped workstation with Unreal Engine 5.5–5.8+, Android Studio, matching NDK/CMake/SDK Build-Tools, and API 36 platform installed (or execute the Godot 4.x import pathway documented in `TECHNICAL_ARCHITECTURE.md` using the exported `.glb` assets).
2. Run `Ramayana/Tools/Validation/` checks locally after asset or C++ edits.
3. Package a Development ARM64 APK/AAB and profile on physical mid-range and low-end Android hardware.
