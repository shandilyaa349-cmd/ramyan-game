# Asset Licenses & Provenance Registry

**Last Verified Timestamp:** `2026-12-26T18:03:33Z`
**Owner:** `director-docs` (Agents 01/02)
**Policy:** Strict **free-first, original-assets-only**. Every asset entering `Ramayana/` must record its origin, generator/author, license, and copyright clearance status.

---

## 1. Original Project Assets (Created in This Repository)

| Asset Group | Directory | Origin / Generator | License / Rights Status | Third-Party IP Used? |
| --- | --- | --- | --- | --- |
| Narrative, Design Docs & Reports | `Ramayana/Docs/`, `Ramayana/Reports/` | Original writing by project team (inspired by public-domain traditional Ramayana epic) | Project-owned original work | No |
| Localization Strings (`en`, `hi_roman`, `hi_devanagari`) | `Ramayana/Content/Localization/` | Original respectful dialogue & UI strings | Project-owned original work | No |
| Concept Art PNGs (9 sheets) | `Ramayana/ArtSource/Concepts/` | Generated via Nano Banana 3 (`generate_image`); exact prompts, dimensions & SHA-256 checksums logged in [`CONCEPT_PROMPTS.md`](../ArtSource/Concepts/CONCEPT_PROMPTS.md) (`#12`) | Original AI-assisted 2D concept art (reference only — NOT 3D meshes or final RGBA UI textures; no actor likenesses or movie frames) | No |
| Blender Scripts & Procedural Assets (`.blend`, `.glb`, `.fbx`) | `Ramayana/Tools/Blender/`, `Ramayana/ArtSource/{Blender,Exports}/` | Procedurally generated via original Blender Python scripts | Project-owned original work | No |
| Procedural PBR Textures (`.png`) | `Ramayana/ArtSource/Textures/` | Generated procedurally via Python/Blender noise & shaders | Project-owned original work | No |
| Multi-View QA Renders (`.png`) | `Ramayana/ArtSource/Renders/` | Headless Blender renders of original project `.blend` assets | Project-owned original work | No |
| UE5 C++ Source & Configs | `Ramayana/Source/`, `Ramayana/Config/` | Original C++ & `.ini` files written for UE5 architecture | Project-owned original work | No |
| Validation & Build Scripts | `Ramayana/Tools/{Build,Validation}/`, `Ramayana/Tests/` | Original shell/Python scripts | Project-owned original work | No |

---

## 2. Explicit Prohibitions (Zero Tolerance)

The following sources are **explicitly forbidden** and must **never** be committed or emulated:
- Film stills, storyboards, costumes, dialogue, character actor likenesses, or soundtracks from commercial *Ramayana* movies or TV serials.
- Proprietary 3D meshes, textures, animations, SFX, music, code, logos, or UI layouts/frames extracted from or traced closely after *Where Winds Meet* or any other commercial game.
- Scraped copyrighted fonts, textures, or photographs without a verified open license.
- Unlicensed content from the external Google Drive MKV (`1a8Ur5tCeT1uYRjBNOn41oknnW29Hihcg`, filename indicating an unauthorized `WEB-DL`/`HDHub4u` commercial film rip) — **download, playback, and scene analysis intentionally skipped** under copyright/lawful-access policy.

---

## 3. Planned Third-Party Open-Source Dependencies (Not Yet Bundled)

| Component | Purpose | Planned License | Status |
| --- | --- | --- | --- |
| **Noto Sans Devanagari** | Hindi Devanagari UI shaping & legibility | SIL Open Font License 1.1 (OFL-1.1) | `PENDING` (to bundle at engine integration) |
| **Noto Sans / Serif (Latin)** | English & Romanized Hindi UI typography | SIL Open Font License 1.1 (OFL-1.1) | `PENDING` (to bundle at engine integration) |
| **Unreal Engine 5** | Target commercial/indie game engine | Unreal Engine EULA (royalty-free below threshold) | `NOT INSTALLED` on devbox |
| **Blender 4.x** | Dev-time 3D generation tool (outputs owned by user) | GPL-3.0 (tool only; exported `.glb`/`.fbx` not GPL-encumbered) | Installed/managed by `@toolchain-setup` |
| **FFmpeg** | Dev-time media/inspection tool | LGPL / GPL (dev-time only; not shipped in APK) | Installed/managed by `@toolchain-setup` |
| **Godot 4.x** *(optional fallback)* | Alternative Android export engine | MIT License | `NOT INSTALLED` (documented option only) |

---

## 4. Public-Domain Cultural Source Basis

- **Primary Literary Inspiration:** Traditional *Valmiki Ramayana* (ancient public-domain Sanskrit epic) and widely known pan-Indian traditional retellings.
- **Invented Fiction Boundary:** Any optional side quests, minor patrol encounters, collectible lore scroll text, and newly composed dialogue lines are original creative additions clearly labeled `[ORIGINAL SIDE QUEST]` or original dialogue in [CHAPTERS_AND_QUESTS.md](CHAPTERS_AND_QUESTS.md).
- **Audio & Voiceover (Future):** When audio is produced in Phase 4, record original voiceovers, original bansuri/percussion compositions, or verified CC0/purchased royalty-free sound libraries and append every track + license certificate to this table.

---

## 5. Verification Checklist (Before Any Public Release)

- [ ] Audit every binary in `ArtSource/` and `Content/` has a matching entry above.
- [ ] Verify font license files (`OFL.txt`) are bundled in `Content/Fonts/` or legal credits screen.
- [ ] Verify zero third-party logos, movie references, or copyrighted audio remain in packaged APK/AAB.
- [ ] Review AI-assisted concept art guidelines / store disclosures per current Google Play policy prior to store submission.
