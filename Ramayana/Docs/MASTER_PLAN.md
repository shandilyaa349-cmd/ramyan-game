# Master Plan — Ramayana: The Divine Journey

**Last Verified Timestamp:** `2026-12-26T18:03:33Z`
**Document Owner:** `director-docs` (Game Director + Narrative & Research + Localization, Agents 01/02)
**Status:** Active — Vertical Slice Blueprint & Pre-production Delivery

---

## 1. Executive Vision

*Ramayana — The Divine Journey* is an offline-first, single-player, 3D third-person action-adventure RPG for **Android** (with workstation Windows/Linux developer targets) retelling the timeless journey of the **Ramayana** with cultural dignity, warm ancient Indian aesthetics, fluid archery-and-blade combat, and an attentive companion AI (**Lakshmana** in the Panchavati vertical slice).

Rather than attempting an unmaintainable open-world MMO scope, production starts with **one complete, richly structured vertical slice**: **Chapter 4 — Panchavati: The Sacred Forest**. Once Panchavati proves out gameplay feel, visual cohesion, localization, and mobile performance budgets, Chapters 1–3 and 5–9 expand using the same modular systems and asset pipelines.

## 2. Core Principles & Guardrails

1. **Respectful Cultural Representation:** Honour traditional Valmiki Ramayana characterisation — serene strength, dharma, devotion, and humility. No caricatures, gratuitous gore, or disrespectful jokes.
2. **Strict Originality & IP Hygiene:** Zero copyrighted movie scenes, actor likenesses, film scripts, soundtracks, proprietary game assets, or UI branding copied from *Where Winds Meet* or any commercial film/game.
3. **Clear Fact / Fiction Separation:**
   - Every narrative beat in [CHAPTERS_AND_QUESTS.md](CHAPTERS_AND_QUESTS.md) is labelled **`[EPIC CANON]`** or **`[ORIGINAL SIDE QUEST]`**.
   - Every engineering/research claim in [REFERENCE_ANALYSIS.md](../Reports/REFERENCE_ANALYSIS.md) distinguishes **Demonstrated Research Fact** from **Proposed Implementation**.
4. **Honest Status Reporting:** Only `PASS`, `FAIL`, `BLOCKED`, or `NOT TESTED` are permitted in reports. Headless static checks are never presented as compiled engine builds or device benchmarks.
5. **Free-First & Offline-First:** Zero paid APIs, cloud LLMs, forced login, ads, or microtransactions in the core vertical slice.
6. **Preserved UE5 Architecture + Realistic Alternatives:** Unreal Engine 5 architecture and C++ gameplay source are authored cleanly under `Ramayana/`, while acknowledging that UE5 cannot install or compile on the current headless CPU VM. Dual-format `.glb` + `.fbx` exports preserve immediate portability to **Godot 4.x** or **Unity**.

## 3. Swarm Operating Model

The repository is executed by specialized autonomous roles with strictly disjoint file ownership:

| Swarm Member | Agents Covered | Primary Ownership |
| --- | --- | --- |
| `director-docs` | 01 Game Director, 02 Narrative/Research/Localization | `README.md`, `Docs/*`, `Reports/{ENVIRONMENT,REFERENCE_ANALYSIS,DEVELOPMENT_LOG,KNOWN_ISSUES}.md`, `Content/Localization/*.json` |
| `toolchain-setup` | 10/12 Build, Release & Environment Engineer | System packages (`blender`, `git-lfs`, `ffmpeg`), directory skeleton, `.gitignore`/`.gitattributes`, `Tools/Build/*`, `Reports/BUILD_REPORT.md` |
| `visual-design` | 03 Visual Design & Concept Art | `ArtSource/Concepts/*.png`, `ArtSource/Concepts/CONCEPT_PROMPTS.md` |
| `blender-assets` | 04/05/07 3D Assets, World Greybox & Renders | `Tools/Blender/*`, `ArtSource/Blender/*`, `ArtSource/Exports/*`, `ArtSource/Textures/*`, `ArtSource/Renders/*` |
| `ue-gameplay` | 06/08/09 Gameplay, AI, UI & UE5 Systems | `Ramayana.uproject`, `Config/*`, `Source/Ramayana/*` |
| `qa-verifier` | 10/11 Independent QA, Performance & Adversarial Visual Critic | `Tools/Validation/*`, `Tests/*`, `Reports/{QA_REPORT,PERFORMANCE_REPORT}.md` |

## 4. Phased Production Roadmap

### Phase 0 — Environment, Governance & Research (Current Session)
- Inspect hardware, OS, Android SDK (`/opt/android-sdk`, API 34/35/36), JDK 21, Gradle 8.8, and available plugins/models.
- Install lightweight free tools (`blender`, `git-lfs`, `ffmpeg`) without overwriting Android SDK or purchasing paid SDKs.
- Establish honest `ENVIRONMENT_REPORT.md`, `REFERENCE_ANALYSIS.md` (with explicit pending browser placeholders), `ASSET_LICENSES.md`, and `KNOWN_ISSUES.md`.
- **Exit Gate:** Verified tool versions recorded; blockers documented openly.

### Phase 1 — Design, Narrative & Localization Foundation (Current Session)
- Author `MASTER_PLAN.md`, `GAME_DESIGN.md`, `CHAPTERS_AND_QUESTS.md`, `TECHNICAL_ARCHITECTURE.md`, and `TASKS.md`.
- Author matching 3-locale JSON tables (`en.json`, `hi_roman.json`, `hi_devanagari.json`).
- Generate original concept art prompts and visual boards (Nano Banana 3 when available).
- **Exit Gate:** 100% key parity across 3 locales; zero copyrighted references; all 9 chapters outlined with Panchavati vertical slice deeply specified.

### Phase 2 — Headless 3D Pipeline & UE5 C++ Vertical Slice Source (Current Session)
- Adapt the Gemini 4 Argon autonomous Blender workflow: proportion planning → modular Blender Python generation → dual `.glb`/`.fbx` exports + `asset_manifest.json` → multi-view CPU renders → adversarial visual critique (up to 3 repair iterations).
- Author uncompiled, syntactically validated UE5 C++ systems (`Characters`, `Combat`, `AI`, `Quests`, `Inventory`, `Save`, `Localization`, `UI`, `Core`) and mobile-forward `.ini` configs.
- **Exit Gate:** Validators pass on `.uproject`, C++ structure/includes, localization parity, secret scan, and `asset_manifest.json` budgets; QA renders critiqued honestly by `@qa-verifier`.

### Phase 3 — Workstation Engine Integration & First Playable APK (External Prerequisite)
- Open `Ramayana.uproject` on a GPU workstation with UE 5.5–5.8+ (or execute the Godot 4.x portability path using `.glb` assets).
- Resolve any compiler warnings, import `.fbx`/`.glb` assets, bind animations, author Blueprints/UMG layouts against C++ bases, hook audio beds and Devanagari fonts (e.g., Noto Sans Devanagari — SIL OFL).
- Package signed Development ARM64 APK/AAB targeting Android API 36.
- **Exit Gate:** Clean compile + install + boot to Panchavati main menu on physical Android device.

### Phase 4 — Playtesting, Mobile Profiling & Vertical Slice Polish
- Measure runtime FPS, frame time, PSS/heap memory, thermal throttling, battery drain, and touch ergonomics across LOW (30 fps), MEDIUM (30 fps), and HIGH (60 fps) profiles.
- Execute full 15–25 minute Panchavati playthrough (main quest + optional side quest + checkpoint save/reload + 3-language live switching).
- **Exit Gate:** Zero P0/P1 crashes; stable target frame rates; verified localization rendering including Devanagari shaping.

### Phase 5 — Full 9-Chapter Expansion (Post-Slice)
- Reuse modular quest, companion, combat, biome, and UI frameworks to build Ayodhya, Mithila, Chitrakoot, Kishkindha, Setu Bandhan, Lanka, and Coronation epilogue.

## 5. Engine Strategy & Trade-Off Summary

| Criterion | Unreal Engine 5.5–5.8+ (Preserved Primary) | Godot 4.x (Recommended Free/Light Alt.) | Unity LTS (Alternative) |
| --- | --- | --- | --- |
| Build on current headless CPU VM | **BLOCKED** (no UE5, no GPU, 15 GiB RAM, 85 GB free disk) | **Feasible** for export/headless checks if binary installed | Requires license/account + heavy editor |
| Mobile Android API 36 readiness | UE 5.8.2+ defaults to API 36; 5.6/5.7 require Gradle tuning | Strong Gradle/API 36 support, fast APK builds | Strong Gradle/API 36 support |
| Visual ceiling (workstation) | Highest (stylized-realistic mobile forward + cinematic tools) | High (Mobile/Compatibility Vulkan renderer) | High (URP mobile) |
| Export compatibility from this repo | `.fbx` / `.glb` + C++ source | Direct `.glb` import | Direct `.fbx` / `.glb` import |
| License / cost | Free up to \$1M gross revenue royalty threshold | 100% MIT, zero royalties | Free tier below revenue cap |

*Decision:* Keep **UE5 as the primary preserved project architecture** per user direction; never silently switch engines. Document Godot 4.x clearly as the lowest-friction fallback if no UE5 GPU workstation is available.

## 6. Available AI Workflow Stack (Current Session)

- **Reasoning & Execution:** Gemini Helium (`gemini-helium-*`) — fast multi-agent execution suited to parallel swarm work.
- **Concept Imagery:** Nano Banana 3 (`gemini-nano-banana-3`) — reference-aligned, transparent-PNG-capable concept generation when invoked by an agent with `generate_image`.
- **Unavailable / Disabled:** Paid Orchestrator, Gemini 4 Argon, Claude.
- **Methodological Adaptation:** Apply the published Gemini 4 Argon autonomous Blender workflow lessons (creative alignment → 2D proportion plan → modular scripting → multi-view renders → adversarial critic pass → bounded iteration) using Gemini Helium + Blender 4.x.
