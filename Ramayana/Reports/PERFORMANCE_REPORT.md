# Ramayana — The Divine Journey: Performance & Budget Report

**Report Timestamp:** `2026-12-26T18:33:00Z`  
**Owner:** `qa-verifier` (Independent QA & Performance Auditor)  
**Data Sources:** Directly measured from [`Ramayana/ArtSource/Exports/asset_manifest.json`](../ArtSource/Exports/asset_manifest.json), exported `.glb`/`.fbx`/`.blend` binary sizes, PNG `IHDR` headers (`ArtSource/Textures/`), and `Config/Default{Engine,Scalability,DeviceProfiles}.ini`.

> **Critical Measurement Boundary:**  
> - **Static Geometry, LOD, Rig, Texture, and Disk Budgets:** **MEASURED** directly from generated Round 3 artifacts (`2026-12-26`).  
> - **Runtime Mobile Performance (FPS, 1% lows, frame time, draw calls, shader compiles, PSS/native heap RAM, thermal throttling, battery drain):** **`NOT TESTED`** — Unreal Engine 5, Android NDK, GPU, and physical Android hardware are absent on this headless Linux VM.

---

## 1. Mobile Quality Tier Targets vs Configured Settings

| Tier | Target FPS | Frame Budget (ms) | Render Scale (`DefaultDeviceProfiles.ini` / `DefaultScalability.ini`) | `MobileContentScaleFactor` | Shadow Cascades / Res | Texture Pool (MiB) | Runtime Status |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **LOW** (`Android_Low`) | 30 FPS | 33.3 ms | `55%` (target band 50–65%) | `1.0` (single-scale fix verified!) | `1` / `512px` | `200` | **`NOT TESTED`** |
| **MEDIUM** (`Android_Mid`) | 30 FPS | 33.3 ms | `75%` (target band 65–85%) | `1.0` (single-scale fix verified!) | `2` / `1024px` | `350` | **`NOT TESTED`** |
| **HIGH** (`Android_High`) | 60 FPS | 16.7 ms | `92%` (target band 85–100%) | `1.0` (single-scale fix verified!) | `2` / `1536px` | `512` | **`NOT TESTED`** |

*Note:* Round 1 QA caught a double-downscaling bug where both `r.MobileContentScaleFactor` and `r.ScreenPercentage` were `<1.0` (would have rendered `Android_Low` at only `9.2%` of native pixels!). Fixed in `#16` and verified statically.

---

## 2. Measured Individual Asset Geometry Budgets (`asset_manifest.json` — Round 3)

| Asset ID | Category | LOD0 Tris | LOD1 Tris | LOD2 Tris | Budget Cap (LOD0) | Dimensions (W×D×H m) | `z_min` (m) | Bones / Max Inf | `UCX_` Col | GLB Size (B) | FBX Size (B) | Budget Status |
| --- | --- | --: | --: | --: | --: | :---: | --: | :---: | :---: | --: | --: | :---: |
| `SM_Hero_Rama` | `character_hero` | 11,250 | 5,850 | 3,149 | 22,000 | 0.81×0.56×1.96 | 0.000 | 26 / 4 | 1 | 963,640 | 936,940 | **`PASS`** |
| `SM_NPC_Lakshmana` | `character_npc` | 11,218 | 5,832 | 3,140 | 20,000 | 0.77×0.53×1.90 | 0.000 | 26 / 4 | 1 | 973,428 | 947,692 | **`PASS`** |
| `SM_Enemy_Scout` | `character_enemy` | 9,080 | 4,994 | 2,724 | 14,000 | 0.73×0.79×1.82 | 0.000 | 26 / 4 | 1 | 674,300 | 684,044 | **`PASS`** |
| `SM_Enemy_Brute` | `character_enemy` | 9,812 | 5,102 | 2,747 | 14,000 | 1.20×1.24×2.29 | 0.000 | 26 / 4 | 1 | 713,348 | 710,364 | **`PASS`** |
| `SM_Enemy_Archer` | `character_enemy` | 10,294 | 5,660 | 3,088 | 14,000 | 0.75×0.50×1.81 | 0.000 | 26 / 4 | 1 | 1,543,008 | 1,539,660 | **`PASS`** *(size note §5)* |
| `SM_Arch_HermitageHut` | `architecture` | 2,772 | 1,523 | 830 | 18,000 | 7.44×6.92×5.35 | 0.000 | 0 / 0 | 3 | 1,665,952 | 1,621,660 | **`PASS`** |
| `SM_Arch_StoneGate` | `architecture` | 1,456 | 800 | 436 | 18,000 | 6.16×1.66×6.42 | 0.000 | 0 / 0 | 3 | 864,344 | 851,852 | **`PASS`** |
| `SM_Env_BanyanTree` | `environment` | 1,720 | 860 | 446 | 25,000 | 12.89×12.90×10.04 | -0.080 | 0 / 0 | 1 | 737,244 | 741,868 | **`PASS`** |
| `SM_Env_SalTree` | `environment` | 656 | 328 | 182 | 25,000 | 8.59×8.02×13.53 | -0.080 | 0 / 0 | 1 | 690,076 | 703,580 | **`PASS`** |
| `SM_Env_RiverRock` | `environment` | 240 | 132 | 72 | 25,000 | 2.88×1.93×0.93 | -0.050 | 0 / 0 | 1 | 284,384 | 303,100 | **`PASS`** |
| `SM_Env_WaterfallCliff` | `environment` | 1,324 | 727 | 397 | 25,000 | 28.75×12.79×13.89 | -0.150 | 0 / 0 | 3 | 512,700 | 531,996 | **`PASS`** |
| `SM_Prop_KodandaBow` | `prop` | 676 | 370 | 202 | 2,500 | 0.06×0.15×1.57 | 0.000 | 0 / 0 | 1 | 170,808 | 177,420 | **`PASS`** |
| `SM_Prop_Arrow` | `prop` | 212 | 137 | 83 | 2,500 | 0.04×0.04×0.81 | 0.000 | 0 / 0 | 1 | 443,216 | 457,820 | **`PASS`** |
| `SM_Prop_Quiver` | `prop` | 478 | 262 | 142 | 2,500 | 0.17×0.17×0.71 | 0.000 | 0 / 0 | 1 | 457,228 | 466,636 | **`PASS`** |
| `SM_Prop_Diya` | `prop` | 332 | 182 | 106 | 2,500 | 0.19×0.24×0.12 | 0.000 | 0 / 0 | 1 | 135,028 | 147,644 | **`PASS`** |
| `SM_Prop_ClayPot` | `prop` | 700 | 384 | 210 | 2,500 | 0.48×0.48×0.57 | 0.000 | 0 / 0 | 1 | 285,220 | 297,196 | **`PASS`** |
| **TOTAL (16 unique assets)** | — | **62,220** | **33,143** | **17,954** | — | — | — | `<=4` inf | **24** | **11,113,924** *(excl. scene GLB)* | **11,119,472** | **`PASS`** |

- **LOD Reduction Ratios:** LOD1 reduces triangles by **46.7%** vs LOD0; LOD2 reduces triangles by **71.1%** vs LOD0. Every asset satisfies strict monotonic reduction (`LOD0 > LOD1 > LOD2`).
- **Mobile Skinning Limit:** All 5 skeletal characters use **26 bones** and **`max_bone_influences = 4`** (well within mobile GPU hardware skinning limits).
- **Root Embeds Note:** Environment roots/rocks (`z_min` `-0.05m` to `-0.15m`) intentionally sink slightly below `z=0` to prevent slope gaps on uneven terrain; all characters, architecture, and props ground at `0.000m`.

---

## 3. Assembled Scene Summary (`Panchavati_VerticalSlice`)

| Metric | Measured Value | Mobile Assessment (Static Estimate Only) |
| --- | --: | --- |
| World Terrain Size | `500.0 × 500.0 m` | Fits single-stream vertical slice nicely |
| Terrain Grid | `140 × 140` (`~39,200` tris est.) | Reasonable for LOW/MEDIUM/HIGH |
| Tree Instances | `86` (`Banyan` + `Sal`) | Recommend HLOD / `HISM` instancing in UE5 to minimize draw calls |
| River Rock Instances | `34` | Recommend `HISM` instancing |
| Pathway Waypoints | `14` | Plus `SM_Bridge_Godavari` arched river crossing |
| Total Mesh Objects | `148` | Static actor count before UE5 instancing/merging |
| Total Instanced Triangles | **`197,354` tris** | Healthy for mid-range mobile (`HIGH`/`MEDIUM`) with frustum culling & LODs; test `LOW` overdraw & `r.ViewDistanceScale=0.6` on device |
| Total Exported Disk Footprint | `.glb` (17 files): **`18,212,480 B` (17.37 MiB)** · `.fbx` (16 files): **`11,119,472 B` (10.60 MiB)** · `.blend` (17 files): **`29,031,632 B` (27.69 MiB)** | Raw source exports — cooked UE5 PAK/IoStore + ASTC will differ substantially |

---

## 4. Texture & Estimated GPU Memory Footprint (`ArtSource/Textures/`)

All 16 procedural PBR textures are **power-of-two** PNGs (`<= 1024×1024`), ideal for mobile ASTC/ETC2 mipmapping:

| Count | Resolution | Textures | Disk Size (Bytes) | Uncompressed RGBA8 (Mip 0) |
| :-: | :-: | --- | --: | --: |
| 4 | `1024×1024` | `tex_bark_albedo`, `tex_forest_ground_albedo`, `tex_stone_albedo`, `tex_thatch_albedo` | 1,779,067 | 16.00 MiB |
| 12 | `512×512` | `bark_normal`, `fabric_{enemy,ochre,saffron}_albedo`, `mud_plaster_albedo`, `stone_{dark_albedo,normal}`, `terracotta_albedo`, `water_{albedo,normal}`, `waterfall_albedo`, `wood_plank_albedo` | 2,198,880 | 12.00 MiB |
| **16** | — | **Total Texture Set (`7,340,032` px)** | **`3,977,947 B` (3.79 MiB)** | **`28.00 MiB`** *(~37.33 MiB w/ full mip chain)* |

**Analytical Mobile VRAM Estimates (NOT device-measured):**
- **ASTC 6×6 (preferred in `DefaultEngine.ini`):** `~3.56 bpp` → **~3.11 MiB** mip 0 / **~4.15 MiB** with full mip chain.
- **ETC2 fallback:** `4–8 bpp` → **~3.5–7.0 MiB** mip 0 / **~4.7–9.3 MiB** with full mip chain.
- Fits comfortably inside even the `LOW` tier `r.Streaming.PoolSize=200 MiB` budget (leaving huge headroom for future sculpted assets, lightmaps, UI atlas, and audio).

---

## 5. Static Performance Findings & Optimization Recommendations

1. **Duplicate Embedded Textures in `.glb`/`.fbx` Exports:** `SM_Enemy_Archer.glb` (`1.54 MB`) is more than double `SM_Enemy_Scout.glb` (`674 KB`) despite similar vertex count because shared textures are embedded per export. In UE5, import **shared `Texture2D` assets once** under `/Game/Textures/` and share `MaterialInstanceConstant`s so PAK size and shader permutations stay minimal.
2. **Instanced Foliage & Rocks (`148` scene objects):** Convert the `86` trees and `34` river rocks into UE5 `HierarchicalInstancedStaticMesh` (`HISM`) / Foliage Type instances so draw calls drop dramatically on Mobile Forward rendering.
3. **Character AI Tick Hygiene (Verified Fixed in `#16`):** `LakshmanaCompanionAIController` previously invoked `GetAllActorsOfClass` every Tick; now throttled to `0.35s`. Keep checking `RamaPlayerCharacter::FindBestLockOnTarget` (invoked only on button press — good).
4. **Water & Overdraw Check:** Ensure the Godavari river surface stays single-layer opaque/masked-edge or low-instruction translucent material on `LOW`/`MEDIUM` to avoid mobile tile-GPU overdraw spikes.

---

## 6. Unmeasured Runtime Metrics (Strictly `NOT TESTED`)

The following KPIs **cannot** be measured without a compiled UE5 Android build and physical test devices:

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
