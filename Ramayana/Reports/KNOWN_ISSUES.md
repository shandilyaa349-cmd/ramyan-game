# Known Issues, Blockers & Risks — Ramayana: The Divine Journey

**Last Updated Timestamp:** `2026-12-26T18:05:44Z`
**Owner:** `director-docs` (cross-referenced with `@qa-verifier` & `@toolchain-setup`)

---

## P0 — Hard Environment Blockers (Preventing Playable APK Here)

| ID | Issue | Status | Impact | Mitigation / Unblock Path |
| --- | --- | --- | --- | --- |
| `KI-001` | **Unreal Engine 5 not installed on devbox** (`NO_UE`; 15 GiB RAM, 85 GB avail disk, no GPU) | `BLOCKED` | Cannot compile C++ via UBT, cook `.uasset`/`.umap`, run PIE, or package UE5 APK/AAB here | Open `Ramayana/Ramayana.uproject` on GPU workstation with UE 5.5–5.8+, OR use Godot 4.x import path with exported `.glb` assets |
| `KI-002` | **No GPU / headless Linux environment** (`/dev/dri` & `nvidia-smi` absent) | `BLOCKED` | Cannot verify real-time shaders, mobile rendering lighting parity, frame rate, or editor viewport | Use Blender 4.0.2 CPU renders for 3D structural QA; defer real-time shader/lighting tests to workstation + device |
| `KI-003` | **Android NDK & CMake not installed** in `/opt/android-sdk` | `BLOCKED` | Cannot compile native ARM64 C++ Android libraries here | Deferred on this VM (large download); install matching NDK per chosen UE5 version matrix on build workstation |
| `KI-004` | **No physical Android device or emulator system images** (`adb devices -l` empty) | `BLOCKED` | Cannot execute touch control, install, FPS, PSS memory, thermal, or battery QA | Attach physical ARM64 Android phone(s) (mid-range + low-end) in Phase 4 |

---

## P1 — External Reference & Content Dependencies

| ID | Issue | Status | Impact | Mitigation / Unblock Path |
| --- | --- | --- | --- | --- |
| `KI-005` | **Google Drive MKV excluded for copyright/lawful access policy** (`Ramayana.2026...WEB-DL...HDHub4u.Ag.mkv`, ID `1a8Ur5tCeT1uYRjBNOn41oknnW29Hihcg`) | `BLOCKED` | Playback/download intentionally skipped because filename indicates an unauthorized third-party commercial film rip; zero timestamps fabricated | Ground all creative direction strictly in public-domain traditional Ramayana texts (`UCLA MANAS` / Valmiki tradition) and original concept art |
| `KI-006` | **`godot4` not available in Ubuntu 24.04 default apt** (only `godot3 3.5.2-stable-2build4` present) | `INFO` | Cannot install Godot 4 via apt on this VM (engine NOT switched; UE5 preserved) | If adopting Godot 4.x fallback externally, download official Godot 4 Linux/Windows release archive directly |
| `KI-007` | **Paid Orchestrator / Gemini 4 Argon / Claude unavailable** in this session | `INFO` | Cannot invoke Gemini 4 Argon directly | Adapted Argon's multi-view + adversarial critic Blender workflow using Gemini Helium |
| `KI-008` | **No Devanagari font bundled yet** (`Noto Sans Devanagari`) | `NOT TESTED` | Devanagari conjuncts/matras require HarfBuzz + proper font file at engine runtime | Bundle SIL OFL-licensed `Noto Sans Devanagari` + `OFL.txt` during Phase 3 engine integration |
| `KI-009` | **No recorded voiceover, music, or SFX assets** | `NOT TESTED` | Audio direction is specified in docs only; silent slice until audio production | Record original EN/HI VO + bansuri/percussion/ambience or source verified CC0 audio in Phase 4 |

---

## P2 — Integration & Technical Risks to Watch

| ID | Risk | Likelihood | Mitigation |
| --- | --- | --- | --- |
| `KI-010` | **UE5 C++ minor API signature deltas across UE 5.4 → 5.8** | Medium | `@ue-gameplay` targets clean standard UE5 idioms; expect routine warning/include tweaks on first workstation UBT compile |
| `KI-011` | **UE 5.6/5.7 vs UE 5.8.2+ Android Target SDK 36 mismatch** | Medium | UE 5.8.2+ defaults to API 36; if using 5.6/5.7, apply manual Gradle & Target SDK 36 configuration |
| `KI-012` | **Blender 4.0.2 vs 4.1+ Python API differences** (`use_auto_smooth`, Principled BSDF names) | Low | `@blender-assets` uses Blender 4.x socket names + `hasattr` guards |
| `KI-013` | **Headless procedural character quality vs cinematic target** | High | Honest expectation: procedural Blender characters provide rigged vertical-slice greybox/stylized heroes — expect manual sculpting/retopology polish for commercial release |
| `KI-014` | **Devanagari text overflow in mobile touch UI buttons** | Medium | Keep HUD labels concise, test Large/Extra Large text sizes on real landscape aspect ratios (16:9 / 20:9) |
