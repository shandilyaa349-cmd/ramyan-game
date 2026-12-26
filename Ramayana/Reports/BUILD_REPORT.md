# BUILD_REPORT — Ramayana: The Divine Journey

**Author:** `toolchain-setup` (Build & Release + Environment Engineer)  
**Verified On:** `2026-12-26` (UTC `2026-12-26T18:04:50Z`)  
**Repository Root:** `/home/antigravity/shandilyaa349-cmd/ramyan-game`  
**Project Root:** `/home/antigravity/shandilyaa349-cmd/ramyan-game/Ramayana`  
**Target Engine Policy:** Unreal Engine 5 architecture preserved (`UE5` NOT installed here; engine NOT silently switched). Free-first tooling only.

---

## 1. Status Summary

| Area | Status | Details |
| :--- | :--- | :--- |
| Directory skeleton (`Ramayana/`) | **PASS** | All required directories created via `mkdir -p`. |
| Free system packages (`apt-get`) | **PASS** | Installed `blender`, `git-lfs`, `ffmpeg`, `python3-numpy` cleanly without modifying pyenv. |
| Blender headless Python + NumPy | **PASS** | `Blender 4.0.2` at `/usr/bin/blender`; bundled Python `3.12.3` + `numpy 1.26.4` verified. |
| Git LFS local setup & rules | **PASS** | `git lfs install --local` completed; `Ramayana/.gitattributes` tracks 10 binary extensions. |
| Environment & SDK scripts | **PASS** | `check_env.sh`, `validate_android_sdk.sh`, syntax-checked and executed. |
| Android SDK Platform API 36 | **PASS** | `/opt/android-sdk/platforms/android-36` (rev 2) + Build-Tools `35.0.0` present (read-only check). |
| UE5 Packaging Templates | **PASS (TEMPLATE ONLY)** | `package_ue5_linux.sh` and `package_ue5_windows.bat` created and guard-tested (`EXIT_CODE=2` when `UE_ROOT` unset). Not executed against UE5. |
| Unreal Engine 5 Build / Cook | **BLOCKED** | UE5 NOT installed; no GPU (`/dev/dri` absent); insufficient workstation resources for UE5 compilation/cooking. |
| Android NDK C++ Build | **BLOCKED** | No `ndk/` directory installed under `/opt/android-sdk`. Not auto-installed to preserve disk/free-first constraints. |
| Emulator / System Images | **BLOCKED** | No `system-images/` installed under `/opt/android-sdk`; no GPU acceleration. |
| Physical Android Device Test | **BLOCKED** | `adb devices -l` returned empty list. |
| APK / AAB Packaging & Play Signing | **NOT TESTED** | Pending UE5 workstation, compatible NDK, and external release keystore. |

---

## 2. Host Hardware & OS

| Metric | Verified Value |
| :--- | :--- |
| OS | Ubuntu `24.04.5 LTS` (`noble`, `x86_64`) |
| Kernel | `Linux devbox 6.18.65 #1-DevBox SMP PREEMPT_DYNAMIC x86_64` |
| CPU | `4` vCPU — `INTEL(R) XEON(R) PLATINUM 8581C CPU @ 2.10GHz` (4 cores, 1 thread/core) |
| RAM | `15Gi` total (`1.3Gi` used, `14Gi` available at check time) |
| Swap | `8.0Gi` total (`0B` used) |
| GPU | **NONE** (`/dev/dri` missing, `nvidia-smi` not present — headless CPU devbox) |

### Disk Usage (Root Filesystem `/`, overlay 98G)

| Snapshot | Used (bytes) | Available (bytes) | Human Summary | Use % |
| :--- | ---: | ---: | :--- | :---: |
| Before `apt-get install` | `8,808,599,552` | `90,895,175,680` | `8.2G` used / `85G` avail | `9%` |
| After `apt-get install` | `9,364,627,456` | `90,339,147,776` | `8.8G` used / `85G` avail | `10%` |
| **Install Delta** | **`+556,027,904`** | **`-556,027,904`** | **`+530.3 MiB`** (`+556.0 MB`) | **`+1%`** |

---

## 3. Verified Tool Versions

| Tool | Version / Details | Path | Status |
| :--- | :--- | :--- | :--- |
| `git` | `git version 2.56.1` | `/usr/bin/git` | **PASS** |
| `git-lfs` | `git-lfs/3.4.1 (GitHub; linux amd64; go 1.22.2)` (apt `3.4.1-1ubuntu0.5`) | `/usr/bin/git-lfs` | **PASS** |
| `blender` | `Blender 4.0.2` (apt `4.0.2+dfsg-1ubuntu8`) | `/usr/bin/blender` | **PASS** |
| `ffmpeg` | `ffmpeg version 6.1.1-3ubuntu5` (apt `7:6.1.1-3ubuntu5`) | `/usr/bin/ffmpeg` | **PASS** |
| `python3` (active pyenv) | `Python 3.12.16` (no `numpy` installed in pyenv; untouched) | `/opt/pyenv/versions/3.12.16/bin/python3` | **PASS** |
| `/usr/bin/python3` + `python3-numpy` | `numpy 1.26.4` (apt `1:1.26.4+ds-6ubuntu1`) | `/usr/bin/python3` | **PASS** |
| Blender bundled Python | `Python 3.12.3` + `numpy 1.26.4` | `/usr/bin/blender` | **PASS** |
| `java` / `javac` | `openjdk version "21.0.13.0.3"` (`JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64`) | `/usr/bin/java`, `/usr/bin/javac` | **PASS** |
| `gradle` | `Gradle 8.8` | `/usr/share/gradle/bin/gradle` | **PASS** |
| `adb` | `Android Debug Bridge version 1.0.41` (`37.0.1-15733141`) | `/opt/android-sdk/platform-tools/adb` | **PASS** |
| `sdkmanager` | Installed under `/opt/android-sdk/cmdline-tools/latest/bin/sdkmanager` | `/opt/android-sdk/cmdline-tools/latest/bin/sdkmanager` | **PASS** |
| `godot4` / `godot` | Not installed on `PATH` | — | **NOT INSTALLED** |
| Unreal Engine 5 (`RunUAT.sh`) | Not installed | — | **BLOCKED** |

### Godot 4 Linux Availability Check (Read-Only)

Per project rules, **no engine switch was performed** and Godot was **not** installed. Read-only `apt-cache search godot` and `apt-cache policy` on Ubuntu `24.04.5 LTS` (`noble`) confirmed:

- `godot3` (`3.5.2-stable-2build4`, `noble/universe amd64`), `godot3-runner`, `godot3-server` exist on `apt`.
- **`godot4` does NOT exist in Ubuntu 24.04 default `apt` repositories** (would require an official upstream release tarball from `godotengine.org` if an alternative engine prototype is ever approved by the user).

---

## 4. Android SDK Inventory (Read-Only)

- **`ANDROID_HOME`:** `/opt/android-sdk`
- **Top-level layout:** `build-tools`, `cmdline-tools`, `licenses`, `platforms`, `platform-tools`
- **`sdkmanager --list_installed` output (no packages added or modified):**

| Path | Version | Description | Location |
| :--- | :--- | :--- | :--- |
| `build-tools;33.0.2` | `33.0.2` | Android SDK Build-Tools 33.0.2 | `build-tools/33.0.2` |
| `build-tools;34.0.0` | `34.0.0` | Android SDK Build-Tools 34 | `build-tools/34.0.0` |
| `build-tools;35.0.0` | `35.0.0` | Android SDK Build-Tools 35 | `build-tools/35.0.0` |
| `platform-tools` | `37.0.1` | Android SDK Platform-Tools | `platform-tools` |
| `platforms;android-34` | `3` | Android SDK Platform 34 | `platforms/android-34` |
| `platforms;android-35` | `2` | Android SDK Platform 35 | `platforms/android-35` |
| `platforms;android-36` | `2` | Android SDK Platform 36 | `platforms/android-36` |

- **Missing Android Components:**
  - `ndk/` — **BLOCKED** (not installed; required for UE5 C++ Android compilation).
  - `system-images/` — **BLOCKED** (no emulator images installed).
  - Connected device (`adb devices -l`) — **BLOCKED** (empty).

---

## 5. Git LFS & Repository Hygiene

- `git -C /home/antigravity/shandilyaa349-cmd/ramyan-game lfs install --local` succeeded (`Updated Git hooks. Git LFS initialized.`).
- Note: `git lfs env` reports `Endpoint=https://github.com/shandilyaa349-cmd/ramyan-game.git/info/lfs (auth=none)` locally — verify remote GitHub LFS quota/auth before pushing large binary assets.
- `Ramayana/.gitignore` excludes UE5 generated folders (`Binaries/`, `DerivedDataCache/`, `Intermediate/`, `Saved/`, `Build/`), packaged Android outputs (`*.apk`, `*.aab`, `*.symbols.zip`), Blender backups (`*.blend1`, `*.blend2`), keystores (`*.keystore`, `*.jks`), Python caches, and `.env` secrets.
- `Ramayana/.gitattributes` tracks via Git LFS: `*.blend`, `*.fbx`, `*.glb`, `*.uasset`, `*.umap`, `*.png`, `*.wav`, `*.ogg`, `*.apk`, `*.aab`. Confirmed via `git -C .../Ramayana lfs track`.

---

## 6. Build & Environment Scripts Created

| File | Purpose | Verification |
| :--- | :--- | :--- |
| `Ramayana/.gitignore` | Ignore build caches, binaries, keystores, backups, secrets | Created & reviewed |
| `Ramayana/.gitattributes` | Git LFS rules for 10 binary extensions + EOL normalization | Verified via `git lfs track` |
| `Ramayana/Tools/Build/check_env.sh` | Read-only check of OS, CPU/RAM/disk/GPU, core tools, Python/NumPy, UE5, Git LFS | `bash -n` OK + executed (exit `0`) |
| `Ramayana/Tools/Build/validate_android_sdk.sh` | Read-only inspection of `/opt/android-sdk`, API 36, Build-Tools, NDK, system-images, `adb` | `bash -n` OK + executed (exit `0`) |
| `Ramayana/Tools/Build/package_ue5_linux.sh` | **TEMPLATE ONLY** — `RunUAT.sh BuildCookRun` Android packaging (pending UE5 + NDK) | `bash -n` OK + guard test exits `2` (`[BLOCKED]`) when `UE_ROOT` unset |
| `Ramayana/Tools/Build/package_ue5_windows.bat` | **TEMPLATE ONLY** — `RunUAT.bat BuildCookRun` Android packaging (pending UE5 + NDK) | Created (not runnable on Linux) |

---

## 7. Blockers & Recommended Next Steps (Workstation)

1. **Unreal Engine 5 Workstation Required:** UE5 is not installed on this headless 4-vCPU / 15 GiB RAM / 0-GPU VM. Install UE5 (`5.8.2+` recommended for default Android Target SDK 36 support, or `5.4+` with manual Gradle/SDK adjustments) on a dedicated workstation with GPU and >=150 GB free disk.
2. **Android NDK Missing:** On the build workstation (or if approved here later), install the UE-compatible NDK version via `sdkmanager` (e.g., `ndk;<ue-required-version>`) and export `NDKROOT`.
3. **Physical Android Device / Testing:** Connect a representative target Android phone (low/mid/high tier) via USB debugging for APK/AAB installation, FPS/PSS/thermal profiling, and touch control QA.
4. **Release Keystore:** Generate signing keystore externally; never commit `*.keystore`, `*.jks`, or signing passwords to Git.

---

## 8. Reproducible Commands

```bash
# 1. Install free system packages (Debian/Ubuntu 24.04)
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y blender git-lfs ffmpeg python3-numpy

# 2. Initialize Git LFS hooks locally in repo
git -C /home/antigravity/shandilyaa349-cmd/ramyan-game lfs install --local

# 3. Create project directory skeleton
mkdir -p /home/antigravity/shandilyaa349-cmd/ramyan-game/Ramayana/{Config,Content/{Characters,Environments,Gameplay,Animation,Audio,Cinematics,UI,Maps,Localization},Source/Ramayana,ArtSource/{Concepts,Blender,Exports,Textures,Renders},Tools/{Blender,Build,Validation},Tests,Docs,Reports,Builds/Android}

# 4. Verify Blender headless Python + NumPy
blender --background --python-exit-code 1 --python-expr \
  "import bpy, bmesh, mathutils, numpy; bpy.ops.mesh.primitive_cube_add(size=1.0); obj = bpy.context.active_object; print('BLENDER_OK', bpy.app.version_string, 'numpy', numpy.__version__, 'verts', len(obj.data.vertices))"

# 5. Run read-only environment and Android SDK checks
/home/antigravity/shandilyaa349-cmd/ramyan-game/Ramayana/Tools/Build/check_env.sh
/home/antigravity/shandilyaa349-cmd/ramyan-game/Ramayana/Tools/Build/validate_android_sdk.sh

# 6. Verify Git LFS tracked patterns
git -C /home/antigravity/shandilyaa349-cmd/ramyan-game/Ramayana lfs track

# 7. Package on a UE5-equipped Linux workstation (TEMPLATE — blocked on this VM)
UE_ROOT=/opt/UnrealEngine \
ANDROID_HOME=/opt/android-sdk \
NDKROOT=/opt/android-sdk/ndk/<version> \
/home/antigravity/shandilyaa349-cmd/ramyan-game/Ramayana/Tools/Build/package_ue5_linux.sh Development ASTC aab
```
