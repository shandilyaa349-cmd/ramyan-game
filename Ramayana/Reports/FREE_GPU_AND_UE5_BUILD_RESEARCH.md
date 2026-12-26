# Free GPU, Google Drive & UE5 Build Research — Ramayana: The Divine Journey

**Recorded Timestamp:** `2026-12-26T19:00:22Z` (sourced strictly from verified coordinator browser/host checks in swarm board `#22`)
**Owner:** `director-docs` (Agents 01/02)
**Engine Decision:** **Unreal Engine 5 ONLY (NO Godot)** — confirmed by user directive (`#22`).
**Evidence Policy:** Only verified facts recorded below. Pages stopped by security checks are noted honestly with zero bypass attempts.

---

## 1. Executive Summary Matrix

| Platform / Option | Free Tier / Quota Highlights | GPU / VM Fit for UE5 | Status |
| --- | --- | --- | --- |
| **Google Cloud Always Free** | 1 `e2-micro`/month (`2 vCPU` at 12.5% each = 25% total, `30 GB` disk, `1 GB` NA egress) | GPUs/TPUs always charged; E2 does **not** support GPUs, Local SSD, or nested virtualization | **`BLOCKED`** |
| **Google Cloud \$300 Free Trial (90 days)** | Requires payment card; Always Free Cloud Build gives `2,500 e2-standard-2` (`2 vCPU`, `8 GB` RAM) min/month | Explicitly **cannot add GPUs to VMs or request quota increases** during Free Trial | **`BLOCKED`** |
| **Google Cloud Shell** | `5 GB` persistent `$HOME`, `50 hr/week`, `40 min` non-interactive cap, `12 hr` max session | No GPU; tiny persistent storage | **`BLOCKED`** |
| **Antigravity Marketplace & Starter Tier** | `176` plugins (`Android CLI`, `Google Cloud Developer`, `Firebase`, `Gemini API`, `Blender`, etc.); Starter Tier: up to 10 Cloud Run web apps/APIs (`--no-build`, 1 max instance, requires paid Google AI Pro/Ultra) | **No Colab, Kaggle, UE5, or free-GPU compute plugin**; Starter Tier has no GPUs/VMs | **`BLOCKED`** |
| **Google Colab (Free Tier + Official Tools)** | Dynamic/unpublished GPU/disk/idle limits; standard RAM profile; max `12 hr` session | Heavily restricted GPUs; bans SSH shells, remote desktops, web UI tunneling, distributed workers, and media hosting | **`PARTIAL / EXPERIMENTAL`** |
| **Google Drive (User Storage)** | `5,120 GB` quota (`4.5 GB` used); folder `1Na7Cljk0011kuRm8LvCIyUN7zO5qqYGO` holds `68.27 MiB` bundle + 37 preview files | **Does NOT expand VM disk**; `drive.mount()` hits quota errors (`Errno 5`) on many small files | **Archive/Artifact Storage Only** |
| **Dedicated Local/Paid UE5 Workstation** | Recommended Ubuntu 22.04, `32 GB RAM`, `GeForce 2080 / 8 GB+ VRAM`, 12–16 CPU cores | Meets official UE5 Linux development & Android packaging baseline | **Recommended Path** |

---

## 2. Detailed Verified Findings by Platform

### 2.1 Google Cloud Free Tier (Always Free)
- **Verified Sources:** `https://cloud.google.com/free`, `https://docs.cloud.google.com/free/docs/free-cloud-features`, `https://docs.cloud.google.com/compute/docs/general-purpose-machines`
- **Facts:**
  - Always Free includes 1 `e2-micro` VM per month (`2 vCPU` shared at 12.5% each = 25% total CPU, `30 GB` disk, `1 GB` North America egress).
  - GPUs and TPUs are **always billed** (not part of Always Free).
  - The **E2** machine series does not support GPUs, Local SSDs, or nested virtualization.
- **Verdict:** **`BLOCKED`** for UE5 compilation, shader cooking, or GPU rendering.

### 2.2 Google Cloud \$300 Free Trial (90 Days)
- **Verified Source:** `https://docs.cloud.google.com/free/docs/free-cloud-features`
- **Facts:**
  - Requires a payment card to activate.
  - Explicitly **disallows adding GPUs to VMs or requesting quota increases** during the Free Trial.
  - Always Free Cloud Build allowance is `2,500 e2-standard-2` (`2 vCPU`, `8 GB RAM`) minutes/month — far below UE5 compile memory/core needs.
- **Verdict:** **`BLOCKED`** for UE5 GPU/workstation builds.

### 2.3 Google Cloud Shell
- **Verified Source:** `https://docs.cloud.google.com/shell/docs/quotas-limits`
- **Facts:**
  - `5 GB` persistent `$HOME` disk.
  - `50 hr/week` usage quota, `40 min` non-interactive execution cap, `12 hr` max session.
  - No GPU.
- **Verdict:** **`BLOCKED`** for UE5 installation or builds.

### 2.4 Google Antigravity Marketplace & Starter Tier
- **Verified Sources:** `https://antigravity.google/`, `https://antigravity.google/docs/marketplace/`, `https://antigravity.google/docs/apps/`
- **Facts:**
  - Marketplace lists **`176` plugins** including `Android CLI`, `Google Cloud Developer`, `Firebase`, `Gemini API`, `Blender`, etc.
  - There is **no Colab, Kaggle, UE5, or free-GPU compute plugin** in the Marketplace.
  - Starter Tier hosts up to **10 Cloud Run web apps/APIs** (`--no-build`, 1 max instance, no GPUs/VMs) and requires a paid Google AI Pro/Ultra subscription.
- **Verdict:** **`BLOCKED`** for UE5 builds.

### 2.5 Google Colab (Free Tier + Official Tooling)
- **Verified Sources:** `https://colab.research.google.com/`, `https://research.google.com/colaboratory/faq.html`, `https://marketplace.visualstudio.com/items?itemName=Google.colab`, `https://developers.google.com/colab/api/reference/mcp`
- **Facts:**
  - Dynamic/unpublished GPU, disk, and idle timeout limits (`"access to expensive resources like GPUs is heavily restricted"`).
  - Standard RAM profile on free tier; max `12 hr` session length.
  - **Free tier prohibits:** SSH shells, remote desktops, web UI tunneling, distributed workers, and media hosting.
  - **Official automation interfaces exist:**
    - VS Code extension: `Google.colab`
    - CLI: `googlecolab/google-colab-cli`
    - REST API
    - Colab MCP endpoint: `https://colaboratory.googleapis.com/mcp` (`600s` per `execute_code` call)
- **Verdict:** **`PARTIAL / EXPERIMENTAL`** — usable **only** as a scripted headless notebook runner (see `Ramayana/Tools/Colab/Ramayana_UE5_Android_Builder.ipynb` prepared by `@toolchain-setup`), **not** as an interactive persistent UE5 workstation.

### 2.6 Google Drive Storage Reality
- **Verified Facts:**
  - User Google Drive has **`5,120 GB`** total quota (**`4.5 GB`** used).
  - Existing project folder **`Ramayana - The Divine Journey`** (ID: `1Na7Cljk0011kuRm8LvCIyUN7zO5qqYGO`) stores the `68.27 MiB` project bundle plus `37` preview files.
  - **Important technical constraint:** Google Drive **does NOT expand local VM disk capacity**, and `drive.mount()` triggers quota/I/O errors (**`Errno 5`**) when reading/writing many small files.
- **Required Storage Pattern:**
  - Store **large single archives and outputs** on Drive: official `.zip`/`.tar.gz` UE5 engine archives, zipped project bundles, zipped build logs, and final `.apk`/`.aab` deliverables.
  - Always **extract onto fast local scratch disk** (e.g., `/content/ue5`, `/content/ramayana`) before running builds — **never** run UE5 or Android Gradle directly from Drive FUSE.

---

## 3. Official UE5 Linux Requirements & Epic Access Status

- **Verified Sources:**
  - `https://dev.epicgames.com/documentation/unreal-engine/linux-development-requirements-for-unreal-engine`
  - `https://dev.epicgames.com/documentation/unreal-engine/hardware-and-software-specifications-for-unreal-engine`
- **Verified Requirements:**
  - Recommended OS: **Ubuntu 22.04**
  - RAM: **`32 GB RAM`**
  - GPU: **`GeForce 2080 / 8 GB+ VRAM`**
  - Compiler toolchain: **`clang 18.1.0`** (UE 5.5–5.6) / **`clang 20.1.8`** (UE 5.7–5.9)
  - CPU guidance: **`"at least 12 to 16 cores is a practical local-compile baseline"`**
- **GitHub / Epic Access Blocker:**
  - Connected GitHub account **`shandilyaa349-cmd`** returned **HTTP 404** on `EpicGames/UnrealEngine` (meaning the GitHub account is **not yet linked** to an Epic Games account with EULA acceptance).
- **Unreached Pages (Security Check — NOT Bypassed):**
  - `https://www.unrealengine.com/en-US/linux` — triggered a security check; browsing stopped cleanly without bypass.
  - `https://dev.epicgames.com/documentation/unreal-engine/downloading-source-code-in-unreal-engine` — triggered a security check; browsing stopped cleanly without bypass.

---

## 4. Practical Next Steps (UE5-Only Path)

1. **Link Epic Games + GitHub (if building UE5 from source) or download official UE5 Linux archive** manually via an authenticated browser session on `epicgames.com` / `unrealengine.com` (never use unofficial mirrors).
2. **Option A (Recommended — Reliable):** Build and package `Ramayana/Ramayana.uproject` on a dedicated workstation meeting UE5 Linux/Windows specs (`32 GB` RAM, `8 GB+` VRAM, 12–16 cores, `200+ GB` SSD), running `Ramayana/Tools/Unreal/import_and_build_panchavati.py` headless or in Editor.
3. **Option B (Experimental — Zero-Cost Attempt):** Upload the official `Linux_Unreal_Engine_5*.zip` archive + zipped project bundle to Google Drive folder `1Na7Cljk0011kuRm8LvCIyUN7zO5qqYGO`, and run `Ramayana/Tools/Colab/Ramayana_UE5_Android_Builder.ipynb` on Colab extracting strictly to `/content/` local scratch (noting free-tier dynamic disk/RAM/12h/ToS limits).
4. **Store Outputs on Drive:** Archive compiled `.apk`/`.aab` files and zipped build logs back to Drive; never run live UE5 trees over `drive.mount()`.
