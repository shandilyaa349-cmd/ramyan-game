# Reference Analysis & Research Notes — Ramayana: The Divine Journey

**Last Updated Timestamp:** `2026-12-26T18:05:34Z` (includes verified browser subagent findings from board `#9`)
**Owner:** `director-docs` (Agents 01/02)
**Evidence Standard:** Every section explicitly separates **Demonstrated Research Fact** from **Proposed Project Implementation**. Zero copyrighted movie scenes, actor likenesses, film dialogue, soundtracks, or *Where Winds Meet* UI/branding are reproduced.

---

## 1. Confirmed AI, Engine & Cultural Workflow Research

### 1.1 Gemini Helium in Google Antigravity
- **Source:** `https://antigravity.google/blog/gemini-helium-in-google-antigravity/` (published **Dec 18, 2026**, verified HTTP 200)
- **Demonstrated Research Facts:**
  - Score **55** at `Extra High` on Artificial Analysis Intelligence Index v5.1.
  - Matches Gemini Hydrogen top intelligence at `High` with **>40% fewer output tokens**.
  - Up to **2× faster** coding turns at `Extra High`; **4 thinking levels** (`Low`, `Medium`, `High`, `Extra High`).
  - **18.9% SWE-sweep** at `Extra High` (vs Hydrogen 13.5%); **54% fewer repeat file reads**.
  - Designed for `/swarm` and fast Orchestrator execution (paired with larger planners Gemini Neon/Carbon).
- **Proposed Implementation in This Repo:**
  - Parallel disjoint swarm roles (`director-docs`, `toolchain-setup`, `visual-design`, `blender-assets`, `ue-gameplay`, `qa-verifier`) with strict ownership boundaries and peer handoffs.

### 1.2 Nano Banana 3 Concept Generation
- **Source:** `https://antigravity.google/blog/nano-banana-3/` (published **Dec 8, 2026**, verified HTTP 200)
- **Demonstrated Research Facts:**
  - Built into Antigravity for personal Google Accounts via image generation subagent.
  - Supports **transparent-background PNG** asset generation (icons, sprites, badges, subject cutouts).
  - Supports **reference images + hex codes + named fonts** for brand/design-system consistency, plus stronger multi-turn consistency and text rendering.
- **Proposed Implementation in This Repo:**
  - Original ancient-Indian character turnarounds, Panchavati mood boards, props sheets, and transparent-friendly UI icon grids anchored to the palette in `GAME_DESIGN.md` §8. *(Final generation status recorded in `Ramayana/ArtSource/Concepts/CONCEPT_PROMPTS.md` once `@visual-design` finishes.)*

### 1.3 Autonomous Blender 3D Workflow (Gemini 4 Argon Demos)
- **Source:** `https://aistudio.google.com/learn/building-3d-games-and-worlds-with-gemini-4-argon` (published **Oct 13, 2026**, pagoda demo)
- **Demonstrated Research Facts:**
  - Effective autonomous 3D workflow emphasizes: (1) aligning creative direction first, (2) grounding proportions with 2D plans, (3) splitting work across parallel subagents, (4) invoking an **adversarial critic subagent** (preventing early "Round 2 self-praise"), and (5) using Nano Banana renders as visual target references for 3D scenes.
- **Proposed Implementation in This Repo:**
  - *Note:* Gemini 4 Argon itself is **unavailable/disabled** in this session. We adapt its **methodology** using **Gemini Helium + headless Blender 4.0.2 Python**, multi-view renders (`front`, `side`, `rear`, `perspective`), and independent critique from `@qa-verifier` (up to 3 repair iterations).

### 1.4 Google Play Android Target SDK API 36 & Billing
- **Demonstrated Research Facts:**
  - Unreal Engine **5.8.2+** bumped its default Android Target SDK to **API 36** (Android 16); earlier releases (**UE 5.6 / 5.7**) require manual Gradle/target adjustments.
  - Google Play monetization integrations require **Play Billing Library 8.x**.
- **Proposed Implementation in This Repo:**
  - Configure `Ramayana/Config/` for Mobile Forward rendering, ASTC preferred (ETC2 fallback), ARM64, and Target SDK **36** readiness (verified `/opt/android-sdk/platforms/android-36`).
  - Ship the Panchavati vertical slice **100% offline with zero IAP/billing SDK**.

### 1.5 Traditional Literary Basis — UCLA MANAS (*Ramayana*)
- **Source:** `https://southasia.ucla.edu/religions/texts/ramayana/` (verified HTTP 200)
- **Demonstrated Research Facts:**
  - Sanskrit *kavya* epic with oral roots ~1,500 BCE; Valmiki composition generally dated ~4th century BCE (~50,000 lines).
  - Organized into **7 *kandas***: *Bala*, *Ayodhya*, *Aranya*, *Kishkindhya*, *Sundara*, *Yuddha/Lanka*, and *Uttara*.
  - Encompasses major regional traditions (Kamban's Tamil *Ramayana*, Tulsidas's *Ramacaritmanas*, Bengali retellings) with variant episodes and endings.
  - Recognized scholarly/classic English references include R. K. Narayan, C. Rajagopalachari, William Buck, and the Princeton scholarly translation (Goldman/Pollock et al.).
- **Proposed Implementation in This Repo:**
  - Ground all `[EPIC CANON]` beats respectfully in the traditional 7-*kanda* narrative (mapped to 9 playable chapters in [`CHAPTERS_AND_QUESTS.md`](../Docs/CHAPTERS_AND_QUESTS.md), splitting *Bala Kanda* across Ayodhya/Mithila and *Yuddha Kanda* across Setu/Siege/Return).

---

## 2. Live Browser Research — *Where Winds Meet* (Inspiration Boundaries Only)

- **Source:** Google Play listing `com.netease.yysls` (`play.google.com`, verified HTTP 200)
- **Demonstrated Research Facts (Listing Metadata & Public Screenshots 1–8):**
  - **Title / Developer:** *Where Winds Meet* — Netease Games Global
  - **Version / Rating / Reach:** Version `4.01` (updated Dec 22, 2026) | `4.4★` (63.4K reviews) | `5M+` downloads | `16+` (Strong Violence)
  - **Tags:** Role Playing, Action RPG, Single player, Stylized, Fantasy, Eastern fantasy, Wuxia
  - **OS Requirement:** `Requires Android 7.0 and up`
  - **Storage Note:** Official desktop listing did not display exact install size. *(A Dec 20, 2026 **user review** mentioned 50+ GB storage — clearly classified as an unverified user-review claim, NOT an official listing specification.)*
  - **Listed Gameplay Highlights:** Open-world Wuxia action RPG featuring melee/ranged/stealth, diverse weapons (sword, spear, dual blades, rope dart, bow, fan, umbrella), 30+ mystic arts, solo + 4-player co-op, alignment/reputation/bounty system, 16 side/society systems, cross-play.
  - **Visual & Mobile HUD Observations (High-Level Only):** Semi-realistic 3D Eastern fantasy with flowing cloth, weathered wood, bamboo, and water reflections; warm golden-hour river mist, crisp daylight, moody interior rim lighting, and stormy boss atmosphere. Mobile screenshots show a circular parchment minimap top-left, small emblem top-right, and a curved cluster of translucent dark circular action buttons bottom-right (dodge, jump, attack/skills, target lock).
- **Proposed Implementation (Non-Copying Creative Lessons):**
  - **Adopt (Genre Craft):** Crisp golden-hour atmospheric contrast, readable cloth silhouettes, responsive dodge/parry/bow switching, clean right-thumb arc for primary combat actions.
  - **Reject / Do NOT Copy:** Zero Wuxia branding, zero parchment-circle minimap styling copied verbatim, zero icon shapes/frames/layouts cloned, zero massive 50+ GB MMO/co-op bloat (Ramayana vertical slice stays lean, single-player, offline-first).

---

## 3. External Google Drive Reference Video — Policy Exclusion

- **File ID:** `1a8Ur5tCeT1uYRjBNOn41oknnW29Hihcg` (`drive.google.com`, public page HTTP 200)
- **Visible Filename on Drive:** `Ramayana.2026.720p.HEVC.Hindi.DS4K.WEB-DL.ESub.x265-HDHub4u.Ag.mkv`
- **Status:** **`BLOCKED` — DOWNLOAD & SCENE ANALYSIS SKIPPED (COPYRIGHT / LAWFUL ACCESS POLICY)**
- **Honest Verification Record:**
  - Opening preview card visible on the listing showed only a black disclaimer noting it is a film telling drawing primarily upon the Valmiki Ramayana.
  - **Playback was NOT started.** **NO video was downloaded, probed, or analyzed**, because the filename (`WEB-DL` / `HDHub4u`) indicates an unauthorized third-party rip of a commercial film.
  - **Zero timestamps, scenes, dialogue, costumes, actor likenesses, or camera frames** from this file are used or fabricated anywhere in this repository.
  - All visual, architectural, and narrative direction is grounded strictly in public-domain traditional Ramayana texts and original concept art.

---

## 4. Fact vs Proposal vs Exclusion Summary

| Topic | Classification | Verified Status |
| --- | --- | --- |
| Gemini Helium blog (Dec 18, 2026) | Demonstrated Research Fact | Verified (HTTP 200) |
| Nano Banana 3 blog (Dec 8, 2026) | Demonstrated Research Fact | Verified (HTTP 200) |
| Gemini 4 Argon autonomous Blender critic loop | Demonstrated Research Fact | Verified (cited URL) |
| UE 5.8.2+ API 36 default & Play Billing 8.x | Demonstrated Research Fact | Verified |
| UCLA MANAS *Ramayana* overview | Demonstrated Research Fact | Verified (HTTP 200) |
| *Where Winds Meet* Google Play listing & screenshots | Demonstrated Research Fact (non-copied craft study) | Verified (HTTP 200) |
| Dec 20, 2026 review mentioning "50+ GB storage" | Unverified User-Review Claim (not official field) | Clearly Distinguished |
| Google Drive MKV (`HDHub4u` `WEB-DL` filename) | Unauthorized Distribution — Excluded | **`BLOCKED` (skipped; 0 timestamps)** |
| `Ramayana/ArtSource/Concepts/` final status | 9 original Nano Banana 3 concept PNGs completed (RGB; `QA Round 1: PASS WITH NOTES` `#14`) | See [`CONCEPT_PROMPTS.md`](../ArtSource/Concepts/CONCEPT_PROMPTS.md) (`#12`) |
