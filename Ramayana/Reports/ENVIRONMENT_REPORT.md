# Environment Report — Ramayana: The Divine Journey

**Verified Snapshot Timestamp:** `2026-12-26T18:05:44Z` (merged `@director-docs` + `@toolchain-setup` `#10` outputs)
**Owner:** `director-docs` (cross-referenced with `@toolchain-setup` [`BUILD_REPORT.md`](BUILD_REPORT.md))
**Policy:** Honest, command-verified environment facts only.

---

## 1. Host Hardware & Operating System

| Component | Verified Value | Status |
| --- | --- | --- |
| **OS** | Ubuntu `24.04.5 LTS` (`noble`), `x86_64` | `PASS` |
| **Kernel** | `Linux devbox 6.18.65 #1-DevBox SMP PREEMPT_DYNAMIC` | `PASS` |
| **CPU** | 4 vCPU — `INTEL(R) XEON(R) PLATINUM 8581C CPU @ 2.10GHz` | `PASS` |
| **RAM** | `15Gi` total (`~14Gi` available before installs) | `PASS` (CPU/docs/Blender) / **Insufficient for UE5** |
| **Swap** | `8.0Gi` total | `PASS` |
| **Disk (`/` overlay 98G)** | Before install: `8,808,599,552` B (`8.2G`, 9%) → After install: `9,364,627,456` B (`8.8G`, 10%), delta **`+556,027,904` B (`+530.3 MiB`)**, **`85G` avail** | `PASS` (Blender/assets) / **Insufficient for UE5** |
| **GPU / DRI** | **NONE** (`/dev/dri` & `nvidia-smi` absent) — headless CPU-only VM | `BLOCKED` (real-time GPU rendering & UE5 Editor) |

---

## 2. Verified Installed Developer Toolchain

| Tool | Verified Version / Path | Status | Notes |
| --- | --- | --- | --- |
| **Blender** | `4.0.2` (`/usr/bin/blender`, apt `4.0.2+dfsg-1ubuntu8`) | `PASS` | Bundled Python `3.12.3` + `numpy 1.26.4`; verified headless via `blender --background --python-exit-code 1` |
| **FFmpeg** | `6.1.1-3ubuntu5` (apt) | `PASS` | Dev-time media tooling only |
| **Git** | `2.56.1` | `PASS` | Connected to GitHub repo `shandilyaa349-cmd/ramyan-game` |
| **Git LFS** | `3.4.1` (`git-lfs/3.4.1`, apt `3.4.1-1ubuntu0.5`) | `PASS` | Local hook initialized (`git lfs install --local`); 10 binary patterns tracked in `Ramayana/.gitattributes` |
| **Python (pyenv active)** | `3.12.16` (`/opt/pyenv/shims/python3`) | `PASS` | Untouched by apt installs; no numpy installed in pyenv |
| **Python (system)** | `/usr/bin/python3` with `numpy 1.26.4` | `PASS` | Available for Blender/system scripts |
| **Java (JDK)** | `openjdk 21.0.13.0.3` (2026-10-24) | `PASS` | Present for Gradle/Android tooling |
| **Gradle** | `8.8` | `PASS` | Present on `PATH` |
| **Android SDK Root** | `/opt/android-sdk` (read-only audit) | `PASS` | `cmdline-tools`, `licenses`, `platform-tools 37.0.1` |
| **Android Platforms** | `platforms;android-34`, `android-35`, `android-36` | `PASS` | API 36 present for future Play compliance |
| **Android Build-Tools** | `build-tools;33.0.2`, `34.0.0`, `35.0.0` | `PASS` | Pre-installed |
| **ADB** | `1.0.41` (`Version 37.0.1-15733141`) | `PASS` | CLI functional |
| **Connected Android Devices** | `adb devices -l` → **empty** | `BLOCKED` | No physical device attached |
| **Android NDK / CMake** | Not installed in `/opt/android-sdk` | `BLOCKED` | Deferred (large download); required for C++/UE5 Android native builds |
| **Android Emulator System Images** | Not installed in `/opt/android-sdk` | `BLOCKED` | No KVM/GPU accel on headless devbox |
| **Unreal Engine 5** | Not installed (`NO_UE`) | `BLOCKED` | Cannot compile/cook/package UE5 on this VM |
| **Godot 4 apt availability** | `godot4` **NOT** in Ubuntu 24.04 default apt | `INFO` | Only `godot3` (`3.5.2-stable-2build4`), `godot3-runner`, `godot3-server` present (NOT installed; engine NOT switched) |

---

## 3. Antigravity Session Capabilities, Models & Plugins

| Capability | Status | Detail |
| --- | --- | --- |
| **Connected Plugins** | `github` ONLY | `gdrive` is **NOT connected** |
| **Google Drive Video (`1a8Ur5tCeT1uYRjBNOn41oknnW29Hihcg`)** | `BLOCKED` | Public listing accessible, **skipped for copyright/lawful access policy** (filename indicates unauthorized third-party `WEB-DL`/`HDHub4u` film rip; NOT downloaded or analyzed — see [`REFERENCE_ANALYSIS.md`](REFERENCE_ANALYSIS.md)) |
| **Available AI Models** | `PASS` | Gemini Helium (`gemini-helium-*`), Nano Banana 3 (`gemini-nano-banana-3`) |
| **Paid Orchestrator / Gemini 4 Argon / Claude** | `BLOCKED` | Disabled or unavailable in this session |

---

## 4. What CAN vs CANNOT Be Executed on This VM

### Feasible Here (`PASS` / Supported)
- Authoring docs, narrative, 9-chapter roadmap, localization JSONs (`en`, `hi_roman`, `hi_devanagari`).
- Generating original concept art PNGs via Nano Banana 3 (where `generate_image` is available).
- Running headless **Blender 4.0.2** Python scripts to generate `.blend`, `.glb`, `.fbx`, procedural textures, `asset_manifest.json`, and CPU multi-view renders.
- Authoring syntactically verified UE5 C++ source & mobile-forward `.ini` configs.
- Running Python static validation, secret scans, localization parity checks, and geometry budget audits.

### Blocked / Not Testable Here
- Compiling UE5 C++ via UnrealBuildTool (UBT) or cooking `.uasset` / `.umap` packages.
- Building/signing native ARM64 Android APKs or AABs with UE5 + NDK.
- Profiling real-time mobile FPS, frame times, GPU shader cost, PSS/heap memory, thermal throttling, battery drain, or touch ergonomics.
- Verifying live HarfBuzz Devanagari font shaping inside an actual game viewport.
- Downloading or analyzing copyrighted third-party film rips.

---

## 5. Recommended Workstation Specs (For Phase 3 UE5 Build)

To compile, cook, and package `Ramayana/Ramayana.uproject` on a local machine:
- **OS:** Windows 11 64-bit or Ubuntu 22.04/24.04 64-bit
- **GPU:** DirectX 12 / Vulkan-capable dedicated GPU (8+ GB VRAM recommended)
- **RAM:** 32 GB+ recommended (64 GB comfortable for shader compilation)
- **Free Disk:** 200+ GB SSD (UE5 + Android Studio + NDK + DerivedDataCache)
- **Android Tooling:** Android Studio, API 36 SDK platform, matching NDK per UE5 version matrix, JDK 17/21 as required by UE5 target release.
- **Test Devices:** At least 1 mid-range ARM64 Android phone (6–8 GB RAM) and 1 entry-level device (4 GB RAM) for LOW/MEDIUM/HIGH validation.
