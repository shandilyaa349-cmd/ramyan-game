# Google Colab + Google Drive UE5 Android Build Guide

> **STATUS: EXPERIMENTAL / UNEXECUTED TEMPLATE**  
> **Engine Policy:** **Unreal Engine 5 ONLY** (no Godot). This workflow is a scripted Colab build template pending a **user-supplied official Epic Games UE5 Linux binary archive**. It has **not** been executed on Colab yet.

---

## 1. Google Drive Storage vs. Local VM Scratch Disk

- **User Google Drive quota:** `5,120 GB` (`4.5 GB` used), project folder [`Ramayana - The Divine Journey`](https://drive.google.com/drive/folders/1Na7Cljk0011kuRm8LvCIyUN7zO5qqYGO) (`1Na7Cljk0011kuRm8LvCIyUN7zO5qqYGO`).
- **Critical constraint:** Mounting Drive (`drive.mount('/content/drive')`) does **not** expand the Colab VM's local `/content` disk.
- **Why local scratch extraction is mandatory:** Reading/writing thousands of small extracted UE5 headers, Intermediate objects, and shader cache files over Drive FUSE triggers `Errno 5` / quota throttling and severe slowdowns. Keep only `.zip` / `.tar.gz` archives and final `.apk` / `.aab` / zipped logs on Google Drive; extract UE5 and the project to `/content/ue5` and `/content/ramayana`.

---

## 2. Official Google Colab Tooling (No Unofficial Hacks)

| Tool | Role | Key Notes |
| :--- | :--- | :--- |
| VS Code Extension `Google.colab` | Official interactive notebook execution against Colab runtimes | Good for manual cell-by-cell runs and inspecting logs |
| `googlecolab/google-colab-cli` | Official CLI for scripted Colab notebook runs | Automates headless execution of `.ipynb` pipelines |
| Colab MCP (`https://colaboratory.googleapis.com/mcp`) | Official MCP endpoint for tool-driven execution | **`600s` cap per `execute_code` call** — UE5 extraction/cooking/compilation exceeds a single call, so run Cells 3–6 interactively or asynchronously |

---

## 3. Colab Free-Tier Restrictions & Practical Limits

- **No SSH shells, no remote desktops, no web UI tunneling, no distributed workers, and no media hosting** on Colab free tier (policy-prohibited).
- **Dynamic resources:** GPU type, RAM, disk size, and idle timeouts are unpublished and dynamically restricted on free tier (`"access to expensive resources like GPUs is heavily restricted"`).
- **Max session length:** `12` hours (sessions may reclaim sooner when idle or under load).
- **UE5 Linux baseline (Epic docs):** Ubuntu 22.04 recommended, `32 GB RAM`, `12–16 CPU cores` practical compile baseline, `GeForce 2080 / 8 GB+ VRAM`, `clang 18.1.0` (UE 5.5–5.6) or `clang 20.1.8` (UE 5.7–5.9). Standard free-tier Colab VMs frequently fall short of the `65 GB` scratch disk threshold checked by Cell 1 — if Cell 1 fails loudly, use Colab Pro/paid high-disk runtime or a local Linux/Windows workstation.

---

## 4. Required Epic Games & GitHub Account Linking

**Never download Unreal Engine 5 from third-party/unofficial mirrors.**

1. Sign in to Epic Games at `https://www.unrealengine.com/en-US/linux` and accept the Unreal Engine EULA.
2. Link your GitHub account to your Epic Games account to gain access to `https://github.com/EpicGames/UnrealEngine`.
   - **Current verified status:** GitHub account `shandilyaa349-cmd` currently returns **HTTP 404** on `EpicGames/UnrealEngine` (not yet linked to Epic).
3. Download the official binary Linux release (`Linux_Unreal_Engine_5.<x>.<y>.zip`) and upload it (alongside `Ramayana_The_Divine_Journey_VerticalSlice_*.zip`) to Google Drive folder `My Drive/Ramayana - The Divine Journey/` (`1Na7Cljk0011kuRm8LvCIyUN7zO5qqYGO`).

---

## 5. Notebook Cell Map (`Ramayana_UE5_Android_Builder.ipynb`)

1. **Cell 1 — Hardware Preflight:** Runs `nvidia-smi`, `lscpu`, `free -h`, `df -h`; raises `RuntimeError` if local scratch disk `< 65 GiB` or RAM `< 10 GiB`.
2. **Cell 2 — Drive Mount & Archive Check:** Mounts Drive and locates `Linux_Unreal_Engine_5*.zip` + `Ramayana_The_Divine_Journey_VerticalSlice_*.zip`. Fails loudly with Epic/GitHub linking instructions if absent.
3. **Cell 3 — Local Scratch Extraction:** Extracts UE5 to `/content/ue5` and project bundle to `/content/ramayana`.
4. **Cell 4 — Android SDK / NDK & Linux Deps:** Installs OpenJDK 17/21, `clang`/`lld`/runtime libs, Android `cmdline-tools`, `platform-tools`, `platforms;android-36`, `build-tools;35.0.0`, and NDK (`27.2.12479018` / r27c, overridable via `RAMAYANA_NDK_VERSION`). Note: defaults to JDK 21 for API 36 / AGP 8+; if compiling UE 5.5 with an older bundled Gradle version, override `JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64` before Cell 6.
5. **Cell 5 — Compile Editor Module & Headless UE5 Import:** Runs `Engine/Build/BatchFiles/Linux/Build.sh RamayanaEditor Linux Development -Project=<UPROJECT_PATH> -waitmutex` so the C++ module and `PanchavatiGameMode` exist, then executes `UnrealEditor-Cmd ... -ExecutePythonScript=Tools/Unreal/import_and_build_panchavati.py -nullrhi -unattended -nop4`.
6. **Cell 6 — Android BuildCookRun:** Writes `~/.config/Unreal Engine/UnrealBuildTool/BuildConfiguration.xml` (`MaxProcessorCount` bounded `1–4`) and runs `RunUAT.sh BuildCookRun -platform=Android -cookflavor=ASTC -clientconfig=Development -build -cook -stage -pak -package -archive`.
7. **Cell 7 — Export & Redacted Logs:** Copies `.apk`/`.aab` + regex-sanitized zipped build logs back to `My Drive/Ramayana - The Divine Journey/Builds/Android/`.

---

## 6. Security Notes

- Never store signing keystores (`*.keystore`, `*.jks`), passwords, or GitHub/Epic tokens inside the notebook, Drive logs, or Git.
- Cell 7 applies basic regex redaction (`AIza...`, `ghp_...`, `github_pat_...`, `ya29...`, `password=/storepass=/keypass=`) before zipping logs to Drive.
