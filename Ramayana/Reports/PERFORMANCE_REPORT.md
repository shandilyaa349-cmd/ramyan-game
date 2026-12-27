# Ramayana — The Divine Journey: Performance & Budget Report

**Report Timestamp:** `2026-12-27T02:36:00Z` (**Round 5 Updated**)  
**Owner:** `qa-verifier` (Independent QA & Performance Auditor)  
**Data Sources:** Directly measured from Round 5 [`Ramayana/ArtSource/Exports/asset_manifest.json`](../ArtSource/Exports/asset_manifest.json), exported `.glb`/`.fbx`/`.blend` binary sizes, PNG `IHDR` headers (`ArtSource/Textures/` & `Content/UI/Icons/`), and `Config/Default{Engine,Scalability,DeviceProfiles}.ini`.

> **Critical Measurement Boundary:**  
> - **Static Geometry, LOD, Rig, Texture, UI Icon, and Disk Budgets:** **MEASURED** directly from Round 5 artifacts (`2026-12-27`).  
> - **Runtime Mobile Performance (FPS, 1% lows, frame time, draw calls, shader compiles, PSS/native heap RAM, thermal throttling, battery drain):** **`NOT TESTED`** — Unreal Engine 5, Android NDK, GPU, and physical Android hardware are absent on this headless Linux VM.

---

## 1. Mobile Quality Tier Targets vs Configured Settings

| Tier | Target FPS | Frame Budget (ms) | Render Scale (`DefaultDeviceProfiles.ini` / `DefaultScalability.ini`) | `MobileContentScaleFactor` | Shadow Cascades / Res | Texture Pool (MiB) | Runtime Status |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **LOW** (`Android_Low`) | 30 FPS | 33.3 ms | `55%` (target band 50–65%) | `1.0` (single-scale fix verified!) | `1` / `512px` | `200` | **`NOT TESTED`** |
| **MEDIUM** (`Android_Mid`) | 30 FPS | 33.3 ms | `75%` (target band 65–85%) | `1.0` (single-scale fix verified!) | `2` / `1024px` | `350` | **`NOT TESTED`** |
| **HIGH** (`Android_High`) | 60 FPS | 16.7 ms | `92%` (target band 85–100%) | `1.0` (single-scale fix verified!) | `2` / `1536px` | `512` | **`NOT TESTED`** |

*Note:* Round 1 QA caught a double-downscaling bug (`0.55×0.55 = 9.2%` pixels on `Android_Low`); fixed in `#16` and verified statically.

---

## 2. Measured Individual Asset Geometry Budgets (`asset_manifest.json` — Round 5)

| Asset ID | Category | LOD0 Tris | LOD1 Tris | LOD2 Tris | Budget Cap (LOD0) | Dimensions (W×D×H m) | `z_min` (m) | Bones / Max Inf | `UCX_` Col | GLB Size (B) | FBX Size (B) | Status |
| --- | --- | --: | --: | --: | --: | :---: | --: | :---: | :---: | --: | --: | :---: |
| `SM_Hero_Rama` | `character_hero` | 13,418 | 6,976 | 3,756 | 30,000 | 0.81×0.57×1.96 | 0.000 | 26 / 4 | 1 | 2,318,716 | 2,257,436 | **`PASS`** |
| `SM_NPC_Lakshmana` | `character_npc` | 13,242 | 6,884 | 3,707 | 15,000 | 0.77×0.54×1.90 | 0.000 | 26 / 4 | 1 | 2,388,688 | 2,323,660 | **`PASS`** |
| `SM_Enemy_Scout` | `character_enemy` | 9,742 | 5,358 | 2,921 | 15,000 | 0.73×0.79×1.82 | 0.000 | 26 / 4 | 1 | 1,217,588 | 1,199,356 | **`PASS`** |
| `SM_Enemy_Brute` | `character_enemy` | 10,162 | 5,284 | 2,845 | 15,000 | 1.15×1.36×2.29 | 0.000 | 26 / 4 | 1 | 1,260,416 | 1,213,724 | **`PASS`** |
| `SM_Enemy_Archer` | `character_enemy` | 10,916 | 6,002 | 3,274 | 15,000 | 0.74×0.50×1.80 | 0.000 | 26 / 4 | 1 | 2,267,112 | 2,241,100 | **`PASS`** |
| `SM_Arch_HermitageHut` | `architecture` | 3,360 | 1,848 | 1,008 | 18,000 | 7.44×6.96×5.35 | 0.000 | 0 / 0 | 3 | 2,785,384 | 2,734,140 | **`PASS`** |
| `SM_Arch_StoneGate` | `architecture` | 1,704 | 936 | 510 | 18,000 | 6.16×1.66×6.42 | 0.000 | 0 / 0 | 3 | 1,149,572 | 1,126,764 | **`PASS`** |
| `SM_Env_BanyanTree` | `environment` | 1,884 | 1,054 | 565 | 25,000 | 14.92×15.69×11.67 | -0.080 | 0 / 0 | 1 | 1,298,164 | 1,307,356 | **`PASS`** |
| `SM_Env_SalTree` | `environment` | 636 | 356 | 190 | 25,000 | 10.07×10.99×14.16 | -0.080 | 0 / 0 | 1 | 1,242,520 | 1,260,700 | **`PASS`** |
| `SM_Env_RiverRock` | `environment` | 240 | 132 | 72 | 25,000 | 2.88×1.93×0.93 | -0.050 | 0 / 0 | 1 | 482,492 | 501,212 | **`PASS`** |
| `SM_Env_WaterfallCliff` | `environment` | 1,276 | 700 | 382 | 25,000 | 28.75×12.79×15.96 | -0.150 | 0 / 0 | 3 | 938,348 | 960,828 | **`PASS`** |
| `SM_Prop_KodandaBow` | `prop` | 676 | 370 | 202 | 2,500 | 0.06×0.15×1.57 | 0.000 | 0 / 0 | 1 | 434,836 | 441,436 | **`PASS`** |
| `SM_Prop_Arrow` | `prop` | 212 | 137 | 83 | 2,500 | 0.04×0.04×0.81 | 0.000 | 0 / 0 | 1 | 1,437,368 | 1,452,060 | **`PASS`** |
| `SM_Prop_Quiver` | `prop` | 478 | 262 | 142 | 2,500 | 0.17×0.17×0.71 | 0.000 | 0 / 0 | 1 | 1,451,376 | 1,460,892 | **`PASS`** |
| `SM_Prop_Diya` | `prop` | 332 | 182 | 106 | 2,500 | 0.19×0.24×0.12 | 0.000 | 0 / 0 | 1 | 135,028 | 147,644 | **`PASS`** |
| `SM_Prop_ClayPot` | `prop` | 700 | 384 | 210 | 2,500 | 0.48×0.48×0.57 | 0.000 | 0 / 0 | 1 | 575,596 | 587,564 | **`PASS`** |
| **TOTAL (16 unique assets)** | — | **68,978** | **36,865** | **19,973** | — | — | — | `<=4` inf | **24** | **21,183,204** *(excl. scene GLB)* | **21,215,872** | **`PASS`** |

- **LOD Reduction Ratios:** LOD1 reduces triangles by **46.6%** vs LOD0; LOD2 reduces triangles by **71.0%** vs LOD0. Strictly monotonic on all 16 assets.
- **Mobile Skinning:** All 5 skeletal characters share **26 bones**, **`max_bone_influences = 4`**.
- **Delta vs Round 3:** +6,758 LOD0 tris (+10.9%) for sculpted facial planes, articulated hands/padukas, zari dhotis, Brute lamellar armor, marigold garland, StoneGate flutes/medallion, and multi-bough RGBA foliage cards.

---

## 3. Assembled Scene Summary (`Panchavati_VerticalSlice` — Round 5)

| Metric | Measured Value | Delta vs R3 | Mobile Assessment (Static Estimate Only) |
| --- | --: | --: | --- |
| World Terrain Size | `500.0 × 500.0 m` | — | Single-stream vertical slice |
| Terrain Grid | `140 × 140` (`~39,200` tris est.) | — | Reasonable across LOW/MEDIUM/HIGH |
| Tree Instances | `86` (`Banyan` + `Sal`, RGBA leaf cards) | — | Convert to `HISM` instancing in UE5 |
| River Rock Instances | `34` (+ riverbank reed/fern clusters) | — | Convert to `HISM` instancing |
| Pathway Waypoints | `14` (+ `SM_Bridge_Godavari`) | — | Grounded bridge piers verified |
| Total Mesh Objects | `149` | +1 | Static actor count before UE5 instancing |
| Total Instanced Triangles | **`207,872` tris** | +10,518 (+5.3%) | Healthy for mid-range mobile (`HIGH`/`MEDIUM`); test masked-foliage overdraw on `LOW` |
| Exported Disk Footprint | `.glb` (17): **`32,607,728 B` (31.10 MiB)** · `.fbx` (16): **`21,215,872 B` (20.23 MiB)** · `.blend` (17): **`31,771,080 B` (30.30 MiB)** | +13.7 / +9.6 / +2.6 MiB | Embedded 1024px textures inflate raw exports; UE5 imports shared `Texture2D` once |

---

## 4. Texture & UI Icon Memory Footprint (`ArtSource/Textures/` & `Content/UI/Icons/`)

### A. 3D Environment & Character Textures (21 POT PNGs)
| Count | Resolution | Textures | Disk Size (Bytes) | Uncompressed RGBA8 (Mip 0) |
| :-: | :-: | --- | --: | --: |
| 13 | `1024×1024` | `bark_{albedo,normal}`, `fabric_{ochre,saffron}_albedo`, `face_{lakshmana,rama}_albedo`, `foliage_leaf_card` (RGBA), `forest_ground_albedo`, `mud_plaster_albedo`, `stone_{albedo,normal}`, `thatch_albedo`, `wood_plank_albedo` | 6,620,664 | 52.00 MiB |
| 8 | `512×512` | `fabric_enemy_albedo`, `face_enemy_albedo`, `marigold_albedo`, `stone_dark_albedo`, `terracotta_albedo`, `water_{albedo,normal}`, `waterfall_albedo` | 1,154,378 | 8.00 MiB |
| **21** | — | **Total 3D Texture Set (`15,728,640` px)** | **`7,775,042 B` (7.41 MiB)** | **`60.00 MiB`** *(~80.00 MiB w/ mips)* |

### B. Sliced RGBA UI Icons (`Content/UI/Icons/` — 9 PNGs)
| Count | Resolution | Format | Disk Size (Bytes) | Uncompressed RGBA8 (No Mips) |
| :-: | :-: | --- | --: | --: |
| 9 | `256×256` | RGBA (`TMGS_NO_MIPMAPS`, `TEXTUREGROUP_UI`) | **`567,685 B` (0.54 MiB)** | **`2.25 MiB`** |

**Analytical Mobile VRAM Estimates (NOT device-measured):**
- **ASTC 6×6 (preferred):** 3D textures `~6.67 MiB` mip 0 (`~8.90 MiB` w/ mips) + UI icons `2.25 MiB` uncompressed (`~0.25 MiB` ASTC) → **~9–11 MiB total VRAM** (well inside `LOW` `r.Streaming.PoolSize=200 MiB`!).
- **ETC2 fallback:** 3D textures `~7.5–15.0 MiB` mip 0 (`~10.0–20.0 MiB` w/ mips).

---

## 5. Static Performance Findings & Recommendations

1. **Deduplicate Shared Textures in UE5:** Raw `.glb`/`.fbx` exports embed duplicate 1024px textures (`SM_Prop_Quiver.glb` jumped to `1.45 MB` from `457 KB`). UE5 `import_and_build_panchavati.py` correctly sets `import_textures=False` on FBX import and shares `/Game/Textures/` + `MaterialInstanceConstant`s!
2. **Masked Foliage Overdraw (`MI_Foliage_Masked`):** `BLEND_MASKED` two-sided leaf cards (`86` trees) look vastly better than solid blobs, but watch tile-GPU overdraw & alpha-test cost on `Android_Low` (`55%` scale). Use aggressive `LOD1`/`LOD2` switching and `HISM` instancing.
3. **Mobile Forward Point Light Cap:** `import_and_build_panchavati.py` places `4` unshadowed `STATIONARY` diya `PointLight`s (`radius=260–340 cm`) — stays inside Mobile Forward's per-primitive budget.
4. **AI Tick Hygiene:** Verified `LakshmanaCompanionAIController` scans throttled at `0.35s`.

---

## 6. Unmeasured Runtime Metrics (Strictly `NOT TESTED`)

| Metric | Target (LOW / MED / HIGH) | Measured Value | Status |
| --- | --- | :---: | :---: |
| Average FPS / 1% Low FPS | `30 / 30 / 60` FPS | — | **`NOT TESTED`** |
| GPU / Game / Render Thread ms | `<=33.3 / <=33.3 / <=16.7` ms | — | **`NOT TESTED`** |
| Android PSS / Native Heap RAM | `<1.5 GB` (4 GB entry device) | — | **`NOT TESTED`** |
| First-Load Time to Playable | `<15 s` cold start | — | **`NOT TESTED`** |
| Draw Calls per Frame | `<250` (LOW), `<400` (MED), `<600` (HIGH) | — | **`NOT TESTED`** |
| Shader Permutation Count | Minimal Mobile Forward set | — | **`NOT TESTED`** |
| 20-Min Thermal Soak / Throttling | No >20% FPS drop, safe skin temp | — | **`NOT TESTED`** |
| Final Signed AAB / APK Download Size | Lean vertical slice (`<250–500 MB`) | — | **`NOT TESTED`** |
| Battery Drain (`mAh` / 15 min) | Baseline after first APK | — | **`NOT TESTED`** |

---

## 7. Round 6 Geometry & WebPreview GLB Optimization Delta (`2026-12-27T07:50:00Z`)

- **Source 3D Assets (Round 6 `#54`):**
  - `16` assets: **`74,994`** LOD0 / **`40,066`** LOD1 (`-46.6%`) / **`21,705`** LOD2 (`-71.1%`) tris (`+6,016` LOD0 tris vs Round 5 for sculpted fluted Brute `gada` mace, interlocked lamellar cuirass, and seamless wrist-palm hand joins).
  - Full instanced `Panchavati_VerticalSlice`: **`213,888`** tris across `149` mesh objects (`26` bones, `<=4` inf, `100%` UV/UCX, `z_min=0.000m`).
  - `21` PBR textures: `7,775,042 B` (`7.41 MiB`) disk — unchanged from Round 5.
- **Optimized WebPreview GLB Copies (`Ramayana/WebPreview/public/assets/` — `#55`):**
  - `Panchavati_VerticalSlice.glb`: `11,365,932 B` (`10.84 MiB`) → **`4,253,256 B` (`4.06 MiB`, `-62.6%`)**; `21` embedded images resized `<=512px`, `tex_foliage_leaf_card` RGBA alpha intact.
  - `SM_Prop_Arrow.glb`: `1,437,368 B` (`1.37 MiB`) → **`69,700 B` (`0.07 MiB`, `-95.2%`)**.
  - PWA Icons: `icon_lotus_192.png` (`33,989 B`) + `icon_lotus_512.png` (`169,500 B`).
  - Web runtime FPS/PSS/battery on physical phone remain **`NOT TESTED`**.

