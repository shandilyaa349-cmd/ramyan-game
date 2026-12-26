# Technical Architecture — Ramayana: The Divine Journey

**Last Verified Timestamp:** `2026-12-26T18:03:33Z`
**Owner:** `director-docs` (cross-aligned with `@ue-gameplay` and `@blender-assets`)
**Engine Status:** UE5 architecture preserved as primary target (`Ramayana/Ramayana.uproject`). **Uncompiled on this headless CPU devbox** — no Unreal Engine installation present.

---

## 1. Architectural Goals

1. **Zero Cloud Dependencies:** 100% offline execution for core loop, quests, companion AI, save/load, and localization.
2. **Mobile Forward Rendering First:** Avoid desktop-only Nanite, Lumen, and Hardware Ray Tracing. Target stable mobile ES3.1 / Vulkan rendering with ASTC textures (ETC2 fallback).
3. **Clean Modular Separation:** Keep gameplay systems cleanly decoupled in C++ under `Ramayana/Source/Ramayana/` so future engineers can swap assets, add chapters, or port logic cleanly.
4. **Portable Asset Pipeline:** Export every Blender master asset to both **`.glb`** (Godot / glTF tools / web previews) and **`.fbx`** (UE5 / Unity) with measured metrics in `asset_manifest.json`.
5. **Versioned Safe Persistence:** Offline save schema includes version ID, checksum/integrity validation, and graceful fallback recovery.

---

## 2. UE5 C++ Module Layout (`Ramayana/Source/Ramayana/`)

| Subdirectory | Key Classes / Files | Responsibility |
| --- | --- | --- |
| Root | `Ramayana.Build.cs`, `Ramayana.{h,cpp}`, `*.Target.cs` | Module dependencies (`Core`, `CoreUObject`, `Engine`, `InputCore`, `EnhancedInput`, `AIModule`, `GameplayTasks`, `UMG`, `Json`, `JsonUtilities`) |
| `Characters/` | `RamayanaCharacterBase`, `RamaPlayerCharacter` | Locomotion, stamina, camera-relative movement, shoulder aim, bow drawing/firing, melee combos, guard/parry window, target lock-on, reduced motion flag, touch input hooks |
| `Combat/` | `CombatTypes.h`, `ArrowProjectile` | Damage payloads, stagger/parry flags, telegraph enums, projectile trajectory & hit confirmation |
| `AI/` | `LakshmanaCompanionAIController`, `EnemyCharacterBase`, `EnemyAIController` | Companion FSM (`Follow/Wait/Assist/Interact/Regroup/Recover` + stuck recovery) & Enemy FSM (`Idle/Patrol/Investigate/Pursue/Attack/Defend/Retreat/Reset`) across 3 archetypes |
| `Quests/` | `QuestTypes.h`, `QuestSubsystem` | Data-driven quest state machine (`Unavailable/Available/Active/ObjectiveCompleted/Completed/Failed`), Panchavati main/side quests, checkpoint hooks |
| `Inventory/` | `InventoryTypes.h`, `InventoryComponent` | Weapons, quest items, consumables, equipment, lore scrolls keyed by stable string IDs |
| `Save/` | `RamayanaSaveGame`, `SaveSubsystem` | Schema-versioned local save, integrity checksum, fallback recovery, settings persistence (graphics, controls, audio, language, reduced motion) |
| `Localization/` | `LocalizationSubsystem` | Offline JSON loader parsing `Content/Localization/{en,hi_roman,hi_devanagari}.json`, runtime locale switching, font-hint hook for Devanagari shaping |
| `UI/` | `RamayanaTouchHUDWidget` | UMG C++ base exposing touch controls, safe-area layout, customizable scale/offsets, top HUD bars, quest tracker, minimap hook, pause/settings, skip cinematic |
| `Core/` | `PanchavatiGameMode` | Vertical slice orchestration: intro cinematic → checkpoint → quests → encounter → completion |

> Exact source file details and static syntax/include verification results are owned by `@ue-gameplay` and `@qa-verifier`.

---

## 3. Localization JSON Contract

All three locale files under `Ramayana/Content/Localization/` share the exact same schema (locked in swarm board `#7`):

```json
{
  "locale": "en | hi_roman | hi_devanagari",
  "display_name": "English | Hinglish (Roman) | हिन्दी",
  "direction": "ltr",
  "font_hint": "sans_latin | noto_sans_devanagari",
  "strings": {
    "<section>.<name>": "<localized string>"
  }
}
```

- Every key in `en.json` MUST exist in `hi_roman.json` and `hi_devanagari.json` with non-empty values.
- **Font Runtime Note:** UE5 and Godot must bundle a Devanagari-capable font (proposed: **Noto Sans Devanagari**, SIL Open Font License) and enable HarfBuzz complex text shaping so conjuncts (*samyuktakshar*) and *matras* render accurately on Android. Verified runtime shaping is currently `NOT TESTED` until engine build.

---

## 4. Android Rendering, Performance & API 36 Strategy

### Graphics Quality Profiles (`DefaultScalability.ini` / `DefaultDeviceProfiles.ini`)
| Preset | Target FPS | Resolution Scale | Shadows & Foliage | Target Hardware Class |
| --- | --- | --- | --- | --- |
| **LOW** | 30 fps | 50–65% | Basic blob/low-res shadows, reduced grass draw | Entry-level ARM64 (4 GB RAM) |
| **MEDIUM** | 30 fps | 65–85% | Single cascade directional shadow, balanced mist | Mid-range ARM64 (6–8 GB RAM) |
| **HIGH** | 60 fps | 85–100% | Soft shadows, fuller foliage density, warm bloom | Upper-mid / flagship ARM64 (8+ GB RAM) |

### Texture Compression & Asset Budgets (Initial Vertical Slice Targets)
- **Preferred Format:** ASTC (e.g., `6x6` albedo, `4x4` hero/normal), **ETC2 fallback** for legacy GPUs.
- **Environment:** 500×500 m Panchavati heightmap with baked/procedural earthy textures (512×512 – 1024×1024) and simple convex collision (`UCX_*`).
- **Hero/Companion (`SM_Hero_Rama`, `SM_NPC_Lakshmana`):** LOD0 ~4k–22k tris (with LOD1/LOD2 reductions), humanoid armature, `<= 4` bone influences per vertex.
- **Enemies:** ~5k–12k tris LOD0 target (or clean stylized mid-poly + LODs).
- **Props:** 100–1,500 tris each.
- *Actual measured triangle/vertex/texture stats are audited strictly in `Reports/PERFORMANCE_REPORT.md` from `ArtSource/Exports/asset_manifest.json`.*

### Google Play & Android API 36 Readiness (Confirmed Research vs Proposed)
- **Demonstrated Research Fact:** Unreal Engine **5.8.2+** bumped the default Android Target SDK to **API 36** (Android 16); earlier versions (UE 5.6 / 5.7) require manual Gradle/target adjustments. Google Play billing integrations require **Play Billing Library 8.x** if monetization is ever added.
- **Current Devbox Status:** `/opt/android-sdk` already contains `platforms/android-34`, `android-35`, and `android-36`, `build-tools/33.0.2`, `34.0.0`, `35.0.0`, JDK 21, and Gradle 8.8. **Missing:** Android NDK, CMake, and emulator system images.
- **Proposed Implementation:** Core game ships **offline with zero IAP/billing** (no Play Billing SDK dependency in the vertical slice). When packaging on a workstation, align `TargetSDKVersion=36`, ARM64 `arm64-v8a`, `.aab` App Bundle format, and matching NDK version per the chosen UE5 release matrix.

---

## 5. Headless 3D Pipeline (Adapted from Published Gemini 4 Argon Workflow)

```text
Creative Direction & 2D Proportion Notes
  → Modular Blender 4.x Python Scripts (Ramayana/Tools/Blender/)
  → Headless Build: blender --background --python-exit-code 1
  → Dual Exports (.glb + .fbx) + asset_manifest.json + Procedural Textures
  → Headless Multi-View CPU Renders (front, side, rear, perspective, overview)
  → Adversarial Critic Visual Audit (@qa-verifier via view_file)
  → Targeted Script Repair (max 3 iterations)
```

- **Blender 4.x API Safety:** Use `Specular IOR Level`, `Subsurface Weight`, and defensive `hasattr` guards (e.g., `use_auto_smooth` differences across Blender 4.0 vs 4.1+).

---

## 6. Portability Pathways (If No UE5 Workstation Is Available)

| Path | Effort | Assets Reused | Notes |
| --- | --- | --- | --- |
| **UE5.5–5.8+ Workstation (Primary)** | Low–Medium | `.fbx` + `.glb` + `Source/Ramayana/` C++ + `Config/` + `Localization/*.json` | Compile with UBT, bind Blueprints/UMG widgets, add animations/audio |
| **Godot 4.x (Recommended Free Alt.)** | Medium | `.glb` directly + `Panchavati_VerticalSlice.glb` + `Localization/*.json` + design/FSM specs | Lightweight (<200 MB editor), MIT license, smooth API 36 Android export, native glTF 2.0 workflow |
| **Unity LTS (Alternative)** | Medium | `.fbx` / `.glb` + `Localization/*.json` + design/FSM specs | Mature URP mobile pipeline; requires Unity account/license terms |

---

## 7. Security & Privacy Posture

- Zero hard-coded tokens, passwords, signing keys, or cloud endpoints in repository.
- Release keystore generation occurs strictly offline outside git (`.gitignore` excludes `*.jks`, `*.keystore`, `*.pem`).
- No telemetry, analytics SDKs, or user data collection in the vertical slice.
