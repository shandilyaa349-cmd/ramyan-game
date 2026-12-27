# Android Phone Developer Guide — Ramayana: The Divine Journey

**Last Updated Timestamp:** `2026-12-26T19:19:36Z`
**Owner:** `director-docs` (Agents 01/02)
**Engine Target:** **Unreal Engine 5 ONLY (NO Godot)** — offline-first, free-first Android build workflow.

> This guide is written for developing and testing **entirely from an Android phone** using free official tools (GitHub mobile app, mobile browser, Google Drive, and Google Colab). Zero paid services, zero pirated mirrors, and zero hardcoded credentials.

---

## Honest Status Before You Start

Because the project targets **Unreal Engine 5 ONLY** (no Godot) and uses **zero paid cloud GPU services**:
- All source code, Mobile Forward configs, UE5 Editor Python auto-builder (`Ramayana/Tools/Unreal/import_and_build_panchavati.py`), Colab builder notebook, concept art, 3D assets, localization tables, and CI validators are already in GitHub (`shandilyaa349-cmd/ramyan-game`).
- **Actual `.apk` compilation still requires an official Unreal Engine 5 installation or source access** — linked via your Epic Games account (or an official `Linux_Unreal_Engine_5*.zip` uploaded to Google Drive) — because:
  1. GitHub account `shandilyaa349-cmd` currently returns **HTTP 404** on `EpicGames/UnrealEngine` (not yet linked to Epic Games).
  2. Google Cloud Always Free, `$300` Free Trial, Cloud Shell, and Antigravity Starter Tier do **not** provide free GPUs for UE5 builds (see [`FREE_GPU_AND_UE5_BUILD_RESEARCH.md`](../Reports/FREE_GPU_AND_UE5_BUILD_RESEARCH.md)).
  3. **Google Colab** is `PARTIAL / EXPERIMENTAL` for scripted headless builds (dynamic GPU/disk/RAM limits, max `12 hr` session, bans SSH/remote desktop/tunneling).

---

## Step 1 — Unlock Official Unreal Engine 5 Access (Mobile Browser)

Choose **one** official path (never download UE5 from unofficial/pirated mirrors):

### Path A: Link Epic Games Account to GitHub (`shandilyaa349-cmd`)
1. Open your Android browser and sign in to your **Epic Games** account at `https://www.epicgames.com/account/connections`.
2. Tap **Apps / Accounts** → **GitHub** → **Connect**, and authorize **`shandilyaa349-cmd`**.
3. Check your email (or GitHub notifications) and accept the invitation to the **EpicGames** GitHub organization.
4. Confirm UE5 EULA acceptance is complete so `https://github.com/EpicGames/UnrealEngine` loads instead of returning HTTP 404.
5. *(Optional for Colab / GitHub Actions)* In GitHub mobile web (**Settings → Developer settings → Fine-grained tokens**), create a read-only personal access token scoped to `EpicGames/UnrealEngine` (`Contents: Read`). Save it privately — **never paste it into code, issues, or chat**.

### Path B: Upload Official UE5 Linux Archive to Google Drive
1. On a browser/device with bandwidth, download the official **`Linux_Unreal_Engine_5*.zip`** release from Epic Games (requires authenticated Epic login).
2. Upload the `.zip` archive directly into your existing Google Drive folder:
   ```text
   MyDrive/Ramayana - The Divine Journey/
   ```
   *(Reminder: Google Drive holds large `.zip` archives and finished `.apk` files — never extract live UE5 source trees onto Drive FUSE, which hits `Errno 5` quota errors on small files.)*

---

## Step 2 — 1-Tap Build via Google Colab (Experimental Headless Runner)

Tap the link below on your Android phone to open the prebuilt notebook directly from `main`:

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/shandilyaa349-cmd/ramyan-game/blob/main/Ramayana/Tools/Colab/Ramayana_UE5_Android_Builder.ipynb)

Direct URL:
`https://colab.research.google.com/github/shandilyaa349-cmd/ramyan-game/blob/main/Ramayana/Tools/Colab/Ramayana_UE5_Android_Builder.ipynb`

### Optional: Add `GH_EPIC_TOKEN` Secret on Your Phone
If using **Path A** (GitHub-linked Epic account) instead of a Drive `.zip`:
1. In Colab, tap the **Key icon (`Secrets`)** in the left sidebar (switch browser to *Desktop site* if the sidebar icon is hidden on narrow phone screens).
2. Tap **+ Add new secret**:
   - **Name:** `GH_EPIC_TOKEN`
   - **Value:** your fine-grained read-only GitHub token from Step 1
   - Toggle **Notebook access** ON.
3. Also verify **Runtime → Change runtime type** (GPU if available; remember free-tier Colab limits RAM/disk dynamically and forbids SSH/remote desktop/web tunnels).

### Run the Notebook
1. Tap **Runtime → Run all** (or run Cells 1–7 step by step).
2. **Cell 1** checks GPU/CPU/RAM/local scratch disk (`>= 65 GiB` scratch & `>= 10 GiB` RAM required).
3. **Cell 2–3** mounts Drive, clones/pulls the latest `ramyan-game` commit (with `git lfs pull`, falling back to your Drive `.zip` bundle if needed), locates your official UE5 `.zip` (or uses `GH_EPIC_TOKEN`), and extracts everything to fast local scratch (`/content/ue5`, `/content/ramayana`).
4. **Cell 4–6** installs Android SDK API 36 / NDK / Java deps, compiles `RamayanaEditor Linux Development` via `Build.sh`, runs `import_and_build_panchavati.py` headless, and runs `RunUAT.sh BuildCookRun -platform=Android -cookflavor=ASTC`.
5. **Cell 7** redacts secrets (`ghp_`, `github_pat_`, etc.) from logs and copies the built `.apk`/`.aab` + zipped logs straight to:
   ```text
   MyDrive/Ramayana - The Divine Journey/Builds/Android/
   ```

---

## Step 3 — Trigger Validation & Android Builds from the GitHub Android App

1. Install **GitHub** from Google Play and open **`shandilyaa349-cmd/ramyan-game`**.
2. Open the **Actions** tab:
   - **`validate_ramayana.yml`** runs automatically on `push` / `pull_request` to `main` on a free `ubuntu-latest` runner — verifying C++/`.uproject` rules, 3-locale parity, `asset_manifest.json` budgets, secret scan, `unittest` suite, `py_compile`, and Colab notebook AST syntax.
   - **`build_ue5_android.yml`** is a **manual 1-tap `workflow_dispatch`** build: tap **Actions → Build UE5 Android → Run workflow**, choose `ue5_version` (default `5.5.4`) and `runner_label` (default `self-hosted`).
     - *Honest note:* Free GitHub-hosted runners have limited disk and timeout headroom for full UE5 builds unless an official UE5 binary cache/archive is provided via repository secrets (`UE5_LINUX_ARCHIVE_URL` or `EPIC_GITHUB_PAT`) or a self-hosted runner with `/opt/ue5`.
3. Once finished, download the `.apk`/`.aab` and build logs from the workflow's **Artifacts** section (`retention-days: 30`).

---

## Step 4 — Install & Offline Airplane-Mode Playtest on Android

1. Open the **Google Drive** app (or **Files by Google**) on your Android phone.
2. Navigate to **`MyDrive/Ramayana - The Divine Journey/Builds/Android/`** and tap the `.apk` file (e.g., Development ARM64 ASTC build).
3. If Android prompts *"For your security, your phone isn't allowed to install unknown apps from this source"*:
   - Tap **Settings** → toggle **Allow from this source** ON (only for Drive/Files).
   - Tap **Install** (and disable the permission again afterward if you prefer).
4. **Offline Playtest Checklist:**
   - Turn **Airplane Mode ON** (verify zero network/login errors).
   - Launch *Ramayana — The Divine Journey* and verify intro cinematic + **Skip Cinematic** button.
   - Test **LOW (30 fps)** / **MEDIUM (30 fps)** / **HIGH (60 fps)** presets, touch button scale, and **Reduced Motion**.
   - Switch live between **English (`en`)**, **Hindi Roman (`hi_roman`)**, and **Devanagari Hindi (`hi_devanagari`)** — confirm Devanagari conjuncts/matras render cleanly once Noto Sans Devanagari is bundled in UE5.
   - Walk through `Q_PANCHAVATI_MAIN` and optional `Q_PANCHAVATI_SHRINE`, save at a checkpoint, force-close the app, and relaunch to confirm offline checkpoint recovery.
   - Record real device model, Android version, approximate FPS, heat/throttling, and any touch layout bugs into `Ramayana/Reports/KNOWN_ISSUES.md`.

---

## Troubleshooting Quick Reference

| Issue | Likely Cause | Fix |
| --- | --- | --- |
| `EpicGames/UnrealEngine` shows HTTP 404 | GitHub not linked to Epic Games account | Complete Step 1 Path A and accept org invite email |
| Colab Cell 1 stops with low disk/RAM | Free-tier VM allocated below UE5 minimum | Retry later for another runtime, or build on a local/workstation PC (`32 GB` RAM, `8 GB+` VRAM) |
| `Errno 5` I/O error in Colab | Reading/writing many small files on Drive FUSE | Keep Drive strictly for `.zip`/`.apk` archives; build only inside `/content/` |
| `App not installed` on Android | ABI mismatch, low storage, or conflicting debug signature | Ensure ARM64 device, free 2+ GB storage, uninstall older mismatched build first |
