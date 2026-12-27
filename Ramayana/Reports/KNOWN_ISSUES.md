# Known Issues, Blockers & Risks — Ramayana: The Divine Journey

**Last Updated Timestamp:** `2026-12-27T03:26:58Z`
**Owner:** `director-docs` (cross-referenced with `@qa-verifier`, `@blender-assets`, `@ue-gameplay` & `@toolchain-setup`)

---

## P0 — Hard Environment Blockers (Preventing Native UE5 APK Here)

| ID | Issue | Status | Impact | Mitigation / Unblock Path |
| --- | --- | --- | --- | --- |
| `KI-001` | **Unreal Engine 5 not installed on devbox** (`NO_UE`; 15 GiB RAM, 85 GB avail disk, no GPU; **UE5 ONLY — no Godot** per user directive `#22`) | `BLOCKED` | Cannot compile C++ via UBT, cook `.uasset`/`.umap`, run PIE, or package UE5 APK/AAB here | Supply official UE5 Linux/Windows installation on a dedicated workstation (`32 GB` RAM, `8 GB+` VRAM, 12–16 cores) OR test experimental headless Colab notebook (`Tools/Colab/Ramayana_UE5_Android_Builder.ipynb`) |
| `KI-002` | **No GPU / headless Linux environment** (`/dev/dri` & `nvidia-smi` absent) | `BLOCKED` | Cannot verify real-time UE5 shaders, mobile lighting parity, frame rate, or editor viewport | Use Blender 4.0.2 CPU renders for 3D structural QA; defer real-time UE5 shader/lighting tests to workstation + device |
| `KI-003` | **Android NDK & CMake not installed** in `/opt/android-sdk` | `BLOCKED` | Cannot compile native ARM64 C++ Android libraries here | Deferred on this VM (large download); install matching NDK per chosen UE5 version matrix on build workstation |
| `KI-004` | **No physical Android device or emulator system images** (`adb devices -l` empty) | `BLOCKED` | Cannot execute native APK touch, install, FPS, PSS memory, thermal, or battery QA | Attach physical ARM64 Android phone(s) (mid-range + low-end) in Phase 4 |

---

## Live Playable Web Preview (Companion Browser/PWA Build — NOT Native UE5 APK)

> Hosted live via GitHub Pages (`gh-pages`, deployed at `b127c05`, polished at `07f6d74`) and archived to Google Drive folder `MyDrive/Ramayana - The Divine Journey/06 - Live Playable Web Preview`. Round 6 upgrades underway (`#47`–`#50`).

| Area | Status | Notes |
| --- | --- | --- |
| **Live URL** | `PASS` | `https://shandilyaa349-cmd.github.io/ramyan-game/` |
| **Drive Preview Archive** | `PASS` | `MyDrive/Ramayana - The Divine Journey/06 - Live Playable Web Preview` |
| **Obstacle / Bridge / River Collision** | `IN PROGRESS` | Round 6 (`#48`): solid colliders for Hermitage, StoneGate pillars, trees, rocks, cliff, and water vs bridge priority |
| **Procedural Animation & Combat Feel** | `IN PROGRESS` | Round 6 (`#48`): stride bob, dodge spin, slash ribbon, hit-flash material cloning, knockback, hitstop, damage popups, amber→crimson telegraph ring, ambient audio |
| **Animated Water / Waterfall & Cancel Aim** | `IN PROGRESS` | Round 6 (`#48`): GLSL water shader, scrolling waterfall foam, Cancel Aim pill, zero external Google Fonts, portrait rotate tip |
| **PWA Fullscreen Landscape Install & Offline Cache** | `IN PROGRESS` | Round 6 (`#48`, `#50`): `manifest.json`, `sw.js`, `icon_lotus_192.png` / `icon_lotus_512.png`, optimized `WebPreview/public/assets/*.glb` |
| **Physical Phone Gameplay QA** | `NOT TESTED` | Pending user playtest on physical Android device |

---

## P1 — External Reference & Content Dependencies

| ID | Issue | Status | Impact | Mitigation / Unblock Path |
| --- | --- | --- | --- | --- |
| `KI-005` | **Google Drive MKV excluded for copyright/lawful access policy** (`Ramayana.2026...WEB-DL...HDHub4u.Ag.mkv`, ID `1a8Ur5tCeT1uYRjBNOn41oknnW29Hihcg`) | `BLOCKED` | Playback/download intentionally skipped because filename indicates an unauthorized third-party commercial film rip; zero timestamps fabricated | Ground all creative direction strictly in public-domain traditional Ramayana texts (`UCLA MANAS` / Valmiki tradition) and original concept art |
| `KI-006` | **No viable free cloud GPU workstation for UE5** (`GCP Always Free`, `$300` Free Trial, `Cloud Shell`, `Antigravity Starter Tier`, `176` Marketplace plugins — see [`FREE_GPU_AND_UE5_BUILD_RESEARCH.md`](FREE_GPU_AND_UE5_BUILD_RESEARCH.md)) | `BLOCKED` | Cannot run interactive UE5 Editor or persistent GPU build VMs for free on Google Cloud / Antigravity | Only **Google Colab** is `PARTIAL / EXPERIMENTAL` for scripted headless runs (no SSH/remote desktop/tunneling, 12h cap, dynamic limits); Drive (`5,120 GB`) is for `.zip`/`.apk` archives only (`drive.mount()` hits `Errno 5` on many small files) |
| `KI-015` | **GitHub `shandilyaa349-cmd` returns HTTP 404 on `EpicGames/UnrealEngine`** (`#22`) | `BLOCKED` | Cannot access UE5 GitHub source repo automatically; two Epic docs pages (`unrealengine.com/en-US/linux`, `downloading-source-code-in-unreal-engine`) also stopped at security checks (not bypassed) | Link GitHub account to an Epic Games account (accept UE EULA) or download official UE5 Linux archive manually from Epic Games |
| `KI-007` | **Paid Orchestrator / Gemini 4 Argon / Claude unavailable** in this session | `INFO` | Cannot invoke Gemini 4 Argon directly | Adapted Argon's multi-view + adversarial critic Blender workflow using Gemini Helium |
| `KI-008` | **No Devanagari font bundled yet** (`Noto Sans Devanagari`) for UE5 runtime | `NOT TESTED` | Devanagari conjuncts/matras require HarfBuzz + proper font file at UE5 engine runtime | Bundle SIL OFL-licensed `Noto Sans Devanagari` + `OFL.txt` during Phase 3 UE5 integration (WebPreview uses system Devanagari fallback stack) |
| `KI-009` | **No recorded voiceover, music, or SFX assets** | `NOT TESTED` | Audio direction is specified in docs only (WebPreview uses synthesized Web Audio ambience/footsteps in Round 6) | Record original EN/HI VO + bansuri/percussion/ambience or source verified CC0 audio in Phase 4 |

---

## P2 — Integration & Technical Risks to Watch

| ID | Risk | Likelihood | Mitigation |
| --- | --- | --- | --- |
| `KI-010` | **UE5 C++ minor API signature deltas across UE 5.4 → 5.8** | Medium | `@ue-gameplay` targets clean standard UE5 idioms; expect routine warning/include tweaks on first workstation UBT compile |
| `KI-011` | **UE 5.6/5.7 vs UE 5.8.2+ Android Target SDK 36 mismatch** | Medium | UE 5.8.2+ defaults to API 36; if using 5.6/5.7, apply manual Gradle & Target SDK 36 configuration |
| `KI-012` | **Blender 4.0.2 vs 4.1+ Python API differences** (`use_auto_smooth`, Principled BSDF names) | Low | `@blender-assets` uses Blender 4.x socket names + `hasattr` guards |
| `KI-013` | **Headless procedural character quality vs cinematic target** | Medium | **Round 5 completed (`dea4b9a`)**: sculpted facial planes, 1024×1024 tilak/eye/zari textures, articulated hands, wooden `paduka`, RGBA leaf-cluster canopies & golden-hour mist (`PASS` `#46`). **Round 6 targeted polish underway (`#47`)**: Brute `gada` aged bronze roughness (fixing specular blowout), tighter lamellar cuirass slat overlap, and closed Rama/Lakshmana right-hand finger-bead gaps. Commercial release will still benefit from manual sculpting/retopology polish. |
| `KI-014` | **Devanagari text overflow in mobile touch UI buttons** | Medium | Keep HUD labels concise, test Large/Extra Large text sizes on real landscape aspect ratios (16:9 / 20:9) |
| `KI-016` | **GitHub-hosted free runners lack disk/time headroom for full UE5 builds** | High | `validate_ramayana.yml` runs cleanly on free `ubuntu-latest`; `build_ue5_android.yml` defaults to `self-hosted` (or requires user-supplied UE5 archive/secret cache). See [`PHONE_DEV_GUIDE.md`](../Docs/PHONE_DEV_GUIDE.md). |
