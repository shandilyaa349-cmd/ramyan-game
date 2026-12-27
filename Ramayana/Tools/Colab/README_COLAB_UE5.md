# Google Colab + Google Drive UE5 Android Build Guide (1-Tap Phone Ready)

> **STATUS: EXPERIMENTAL / UNEXECUTED TEMPLATE**  
> **Engine Policy:** **Unreal Engine 5 ONLY** (no Godot). This workflow is a scripted Colab build template pending a **user-supplied official Epic Games UE5 source/binary** (never unofficial mirrors). It has **not** been executed on Colab yet.

---

## 1. 1-Tap Android Phone Workflow

Open directly from your Android phone:
`https://colab.research.google.com/github/shandilyaa349-cmd/ramyan-game/blob/main/Ramayana/Tools/Colab/Ramayana_UE5_Android_Builder.ipynb`

Then tap **Runtime → Run all**:
- **Project code:** Automatically clones/pulls `https://github.com/shandilyaa349-cmd/ramyan-game.git` (with `git lfs pull`) so every phone run builds the latest commit without re-zipping. Falls back automatically to `Ramayana_The_Divine_Journey_VerticalSlice_*.zip` in Drive if GitHub is unreachable.
- **Official UE5 engine source (choose ONE):**
  1. **Drive archive:** Upload official `Linux_Unreal_Engine_5*.zip` (or cached `ue5_cache_*.tar.zst` / `.tar.gz`) to `MyDrive/Ramayana - The Divine Journey/` (`1Na7Cljk0011kuRm8LvCIyUN7zO5qqYGO`).
  2. **Colab Secret `GH_EPIC_TOKEN`:** Link your GitHub account (`shandilyaa349-cmd`) to Epic Games to unlock `EpicGames/UnrealEngine`, then add a GitHub PAT (with `repo` read access) in Colab's key icon (`Secrets`) named `GH_EPIC_TOKEN`. Cell 3 shallow-clones UE5, builds editor tools, and caches a `.tar.zst`/`.tar.gz` snapshot to Google Drive for future runs.
- **Output on your phone:** `.apk`/`.aab` and regex-sanitized `build_logs_<timestamp>.zip` land straight inside `My Drive/Ramayana - The Divine Journey/Builds/Android/`.

---

## 2. Google Drive Storage vs. Local VM Scratch Disk

- **User Google Drive quota:** `5,120 GB` (`4.5 GB` used), project folder [`Ramayana - The Divine Journey`](https://drive.google.com/drive/folders/1Na7Cljk0011kuRm8LvCIyUN7zO5qqYGO) (`1Na7Cljk0011kuRm8LvCIyUN7zO5qqYGO`).
- **Critical constraint:** Mounting Drive (`drive.mount('/content/drive')`) does **not** expand the Colab VM's local `/content` disk.
- **Why local scratch extraction is mandatory:** Reading/writing thousands of small extracted UE5 headers, Intermediate objects, and shader cache files over Drive FUSE triggers `Errno 5` / quota throttling. Keep only compressed archives (`Linux_Unreal_Engine_5*.zip`, `ue5_cache_*.tar.zst`/`.tar.gz`, fallback project zip) and final `.apk`/`.aab`/zipped logs on Drive; extract and compile under `/content/ue5` and `/content/ramyan-game`.

---

## 3. Official Google Colab Tooling & GitHub Actions

| Tool | Role | Key Notes |
| :--- | :--- | :--- |
| VS Code Extension `Google.colab` | Official interactive notebook execution against Colab runtimes | Good for manual cell-by-cell runs and inspecting logs |
| `googlecolab/google-colab-cli` | Official CLI for scripted Colab notebook runs | Automates headless execution of `.ipynb` pipelines |
| Colab MCP (`https://colaboratory.googleapis.com/mcp`) | Official MCP endpoint for tool-driven execution | **`600s` cap per `execute_code` call** — UE5 extraction/cooking/compilation exceeds a single call |
| GitHub Actions `build_ue5_android.yml` | Manual 1-tap `workflow_dispatch` from the **GitHub Android app** | Defaults to `self-hosted` runner (free GitHub-hosted runners lack disk/time for full UE5 builds) |

---

## 4. Colab Free-Tier Restrictions & Practical Limits

- **No SSH shells, no remote desktops, no web UI tunneling, no distributed workers, and no media hosting** on Colab free tier (policy-prohibited).
- **Dynamic resources:** GPU type, RAM, disk size, and idle timeouts are unpublished and dynamically restricted on free tier (`"access to expensive resources like GPUs is heavily restricted"`).
- **Max session length:** `12` hours (sessions may reclaim sooner when idle or under load).
- **UE5 Linux baseline (Epic docs):** Ubuntu 22.04 recommended, `32 GB RAM`, `12–16 CPU cores` practical compile baseline, `GeForce 2080 / 8 GB+ VRAM`, `clang 18.1.0` (UE 5.5–5.6) or `clang 20.1.8` (UE 5.7–5.9). Standard free-tier Colab VMs frequently fall short of the `65 GiB` scratch disk threshold checked by Cell 1 — if Cell 1 fails loudly, use Colab Pro/paid high-disk runtime or a local Linux/Windows workstation.

---

## 5. Required Epic Games & GitHub Account Linking

**Never download Unreal Engine 5 from third-party/unofficial mirrors.**

1. Sign in to Epic Games at `https://www.unrealengine.com/en-US/linux` and accept the Unreal Engine EULA.
2. Link your GitHub account (`shandilyaa349-cmd`) to your Epic Games account to gain access to `https://github.com/EpicGames/UnrealEngine` (currently returns **HTTP 404** until linked).
3. Either upload `Linux_Unreal_Engine_5.<x>.<y>.zip` to Drive **or** provide `GH_EPIC_TOKEN` via Colab Secrets.

---

## 6. Notebook Cell Map (`Ramayana_UE5_Android_Builder.ipynb`)

1. **Cell 1 — Hardware Preflight:** Runs `nvidia-smi`, `lscpu`, `free -h`, `df -h`; raises `RuntimeError` if local scratch disk `< 65 GiB` or RAM `< 10 GiB`.
2. **Cell 2 — Drive Mount & UE5 Source Check:** Mounts Drive, reads optional `GH_EPIC_TOKEN` secret (never printed), and detects Drive archives (`Linux_Unreal_Engine_5*.zip`, `ue5_cache_*.tar.zst`/`.tar.gz`) or fallback project zip.
3. **Cell 3 — Stage Project & UE5:** Clones `ramyan-game` + `git lfs pull` (Drive zip fallback), extracts Drive UE5 archive **or** shallow-clones `EpicGames/UnrealEngine` + caches compressed snapshot to Drive.
4. **Cell 4 — Android SDK / NDK & Linux Deps:** Installs OpenJDK 17/21, `clang`/`lld`/runtime libs (`libasound2t64`/`libasound2` auto-detected), Android `cmdline-tools`, `platform-tools`, `platforms;android-36`, `build-tools;35.0.0`, and NDK (`27.2.12479018` / r27c, env-overridable via `RAMAYANA_NDK_VERSION`). Defaults to JDK 21; set `RAMAYANA_JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64` for UE 5.5 older Gradle if needed.
5. **Cell 5 — Compile Editor Module & Headless UE5 Import:** Runs `Engine/Build/BatchFiles/Linux/Build.sh RamayanaEditor Linux Development -Project=<UPROJECT_PATH> -waitmutex`, then `UnrealEditor-Cmd ... -ExecutePythonScript=Tools/Unreal/import_and_build_panchavati.py -nullrhi -unattended -nop4`.
6. **Cell 6 — Android BuildCookRun:** Writes `~/.config/Unreal Engine/UnrealBuildTool/BuildConfiguration.xml` (`MaxProcessorCount` bounded `1–4`) and runs `RunUAT.sh BuildCookRun -platform=Android -cookflavor=ASTC -clientconfig=Development -build -cook -stage -pak -package -archive`.
7. **Cell 7 — Export & Redacted Logs:** Copies `.apk`/`.aab` + regex-sanitized zipped build logs back to `My Drive/Ramayana - The Divine Journey/Builds/Android/` with phone installation steps.

---

## 7. Security Notes

- Never store signing keystores (`*.keystore`, `*.jks`), passwords, or GitHub/Epic tokens inside the notebook, Drive logs, or Git.
- Cell 7 and `build_ue5_android.yml` apply regex redaction (`AIza...`, `ghp_...`, `github_pat_...`, `ya29...`, `AUTHORIZATION: basic ...`, `password=/storepass=/keypass=`) before archiving logs.
