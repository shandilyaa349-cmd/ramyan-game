# Concept Art Prompts & Asset Reference Ledger

**Project:** Ramayana — The Divine Journey  
**Owner:** `visual-design` (Agent 03 — Visual Design & Concept Art)  
**Directory:** `Ramayana/ArtSource/Concepts/`  
**Date Generated:** 2026-12-26 (UTC)  
**Tool Used:** Antigravity built-in `generate_image` tool (configured with Nano Banana 3 workspace capability; exact internal model build ID is not surfaced by the tool response).  
**Post-Processing:** Lossless RGB PNG conversion from tool-emitted JPEG artifacts using Python Pillow (`PIL.Image.convert("RGB").save(..., format="PNG")`). No painting edits, overlays, or upscaling applied.

> **Important Scope Notice:** Every file in this directory is a **2D concept art reference / mood board only**. None of these PNGs are completed 3D assets, rigged characters, baked PBR textures, or engine-ready transparent UI textures. Final 3D models live under `Ramayana/ArtSource/Blender/` and `Ramayana/ArtSource/Exports/`.

---

## Visual Style & Shared Colour Palette

Cinematic ancient Indian epic fantasy with realistic natural materials, warm golden sunlight, intricate stonework, handwoven cotton/silk/bark-cloth fabrics, expressive yet grounded silhouettes, and atmospheric morning mist. All depictions strictly follow respectful traditional epic descriptions — **no modern film actor likenesses, no copyrighted film costumes, and no *Where Winds Meet* UI framing or assets**.

| Swatch Name | Hex | Typical Material / Usage |
| :--- | :--- | :--- |
| Sandstone Ochre | `#C99A5B` | Palace stonework, bark-cloth, woven bamboo, cliff faces |
| Warm Gold-Bronze | `#B8863B` | Antique ornaments, gada mace, braziers, UI iconography |
| Saffron | `#D97A2B` | Rama/Sita/Hanuman exile drapes, temple banners, accents |
| Forest Moss | `#4A633A` | Forest floor, mossy cobbles, carved pathway stone patina |
| Deep Teak | `#4B2E1E` | Kodanda bow wood, hermitage posts, cross-straps, balconies |
| Terracotta | `#A65238` | Lakshmana dhoti, clay diya lamps, matka pots, roof tiles |
| River Jade | `#4A7B73` | Godavari-inspired river, waterfall pools, mist bounce |
| Warm Cream Cotton | `#E8D8BE` | Unbleached handloom cotton, palm-leaf scroll, highlights |
| Warm Sunlight Mist | `#F2D29B` | Golden-hour god rays, horizon haze, emissive warmth |
| Obsidian Basalt | `#282A2E` | Lanka volcanic coastal citadel stone |
| Studio Parchment Grey | `#D8D0C2` | Neutral turnaround background (concepts 1–4, 8) |
| Matte Charcoal Key | `#1C1B19` | High-contrast background for UI icon extraction (concept 9) |

---

## Rights & Originality Policy

- **Status for all 9 images:** `ORIGINAL_CONCEPT_GENERATED` — newly generated for this project from original text prompts inspired by traditional public-domain *Ramayana* epic descriptions.
- **No Actor Likenesses:** Prompts explicitly prohibited modern movie actors or television serial casts.
- **No Copyrighted Costumes or Props:** Inspired by ancient Indian sculptural, handloom, and architectural traditions only.
- **No Copied Game UI:** `concept_mobile_ui_icons.png` uses original unframed silhouettes on a flat dark matte field — no *Where Winds Meet* frames, iconography, or branding.
- **Commercial / Attribution Note:** Subject to Google/Antigravity generative-media terms and human art-direction review prior to any public store release. Record human sign-off before shipping in `Ramayana/Docs/ASSET_LICENSES.md`.

---

## Asset Inventory

| # | File | Aspect | Resolution | Size (KiB) | SHA-256 (prefix) | Status | Intended Asset Mapping |
| :-: | :--- | :-: | :-: | --: | :--- | :-: | :--- |
| 1 | `concept_rama_turnaround.png` | 16:9 | 1344×756 | 1102.3 | `dc5c3ff7e7b1` | GENERATED | `SM_Hero_Rama` (3D turnaround ref) |
| 2 | `concept_lakshmana_turnaround.png` | 16:9 | 1344×756 | 1065.7 | `e5dffafa17f5` | GENERATED | `SM_NPC_Lakshmana` (3D turnaround ref) |
| 3 | `concept_sita_turnaround.png` | 16:9 | 1344×756 | 988.1 | `9cd8ed8cc2dd` | GENERATED | Future NPC `SM_NPC_Sita` (turnaround ref) |
| 4 | `concept_hanuman_turnaround.png` | 16:9 | 1344×756 | 1125.5 | `ab43e34f3670` | GENERATED | Future Ally `SM_Hero_Hanuman` (turnaround ref) |
| 5 | `concept_panchavati_forest_hermitage.png` | 16:9 | 1344×756 | 1975.1 | `e97fac2cd809` | GENERATED | `Panchavati_VerticalSlice`, `SM_Arch_HermitageHut`, `SM_Env_BanyanTree`, `SM_Env_WaterfallCliff` |
| 6 | `concept_ayodhya_mithila_architecture.png` | 16:9 | 1344×756 | 1718.9 | `b16e69882455` | GENERATED | Future Ch. 1–2 Ayodhya & Mithila modular sandstone kits |
| 7 | `concept_kishkindha_lanka_architecture.png` | 16:9 | 1344×756 | 1737.1 | `ff137affbf42` | GENERATED | Future Ch. 5–8 Kishkindha rock-cut & Lanka obsidian-bronze kits |
| 8 | `concept_weapons_props_sheet.png` | 16:9 | 1344×756 | 921.7 | `cb1328d1cb88` | GENERATED | `SM_Prop_KodandaBow`, `SM_Prop_Quiver`, `SM_Prop_Arrow`, `SM_Prop_Diya`, `SM_Prop_ClayPot`, pathway marker, lore scroll |
| 9 | `concept_mobile_ui_icons.png` | 1:1 | 1024×1024 | 1024.6 | `e3b5852b0c2e` | GENERATED | `RamayanaTouchHUDWidget` / inventory icon sheet (requires slicing & alpha extraction) |

Full SHA-256 checksums:
```text
b16e69882455abb92e09115b74bfefeb3510b5ee8b5009e18363f139bd1072d4  concept_ayodhya_mithila_architecture.png
ab43e34f3670ec94afdbed1086a6d94ccb89bf40ae98a33706d8f2d266cf7376  concept_hanuman_turnaround.png
ff137affbf42080830f64c90ed154be3dc25f07ad4fcff750d479c028afc040c  concept_kishkindha_lanka_architecture.png
e5dffafa17f54c6a774f73fa31da3c4b14352176f15ad85b3fbf72cc8b32e592  concept_lakshmana_turnaround.png
e3b5852b0c2e4585d2f25c366fbbeeee272644016e4259fb0f96ccbaf96fbb6b  concept_mobile_ui_icons.png
e97fac2cd8090c592ae19af7591c41689ae93cf750d1aac7efcf2b0ddbc18201  concept_panchavati_forest_hermitage.png
dc5c3ff7e7b1c5aaf29cd4d7fb9b7446109e2894a9e59bcac91c6d196ec86876  concept_rama_turnaround.png
9cd8ed8cc2dd5ba08898e79bab3d7c6ca25da633a195714cf0c82f464981beb6  concept_sita_turnaround.png
cb1328d1cb887d6622810d04043ded196b871a9167a02fb7b988429cdcbd2a27  concept_weapons_props_sheet.png
```

---

## Detailed Prompts & Visual Review Notes

### 1. `concept_rama_turnaround.png`
- **Tool / Aspect:** `generate_image` | `16:9` (1344×756 RGB PNG)
- **Intended Mapping:** `SM_Hero_Rama` (protagonist rig, dhoti/uttariya drape, jata-mukuta hair, Kodanda bow & quiver attachments)
- **Rights Status:** `ORIGINAL_CONCEPT_GENERATED` (no actor likeness, no movie costume)
- **Exact Prompt:**
> Clean professional 3D-production character turnaround concept sheet for an ancient Indian epic fantasy video game, showing three full-body orthographic views arranged evenly left to right: FRONT view, SIDE profile view, and BACK view, all in a neutral relaxed standing A-pose on a flat solid warm parchment-grey studio background (#D8D0C2) with subtle ground alignment lines and soft even studio lighting. Subject: Prince Rama in traditional forest exile (vanavasa) attire — dignified, serene, heroic young South Asian man with warm dusky-bronze skin tone (shyamala), calm compassionate expression, classic timeless sculpted features completely original with no resemblance to any modern actor or film. Hair neatly tied up in a traditional ascetic jata-mukuta topknot. Wearing handwoven saffron-ochre (#D97A2B) and natural unbleached bark-cloth valkala/cotton dhoti (#C99A5B) draped with realistic folds, a matching draped uttariya shawl across the shoulder, simple carved wooden rudraksha-style prayer beads and minimal antique bronze armlets (#B8863B), bare feet or simple leather-corded forest paduka sandals. Carried gear clearly visible on the back/side views: a traditional curved wooden-and-horn Kodanda bow (#4B2E1E) slung across the back and a woven leather-and-bamboo quiver holding feathered arrows. Realistic natural fabric textures, crisp silhouette readability for 3D modeling reference, intricate traditional Indian aesthetic, painterly realism concept art style. Zero text labels, zero watermarks, zero movie costumes, zero neon glow.
- **Visual Review / Modeling Notes:** Strong front/side/back consistency (quiver on right shoulder, bow angled from upper-left to lower-right from rear view, matching front view). Clean A-pose, grounded feet, zero text/watermarks. Note for 3D: model Kodanda bow and quiver as separate socketed static meshes (`SM_Prop_KodandaBow`, `SM_Prop_Quiver`) rather than fusing into torso geometry.

### 2. `concept_lakshmana_turnaround.png`
- **Tool / Aspect:** `generate_image` | `16:9` (1344×756 RGB PNG)
- **Intended Mapping:** `SM_NPC_Lakshmana` (companion variant sharing base humanoid skeleton with Rama)
- **Rights Status:** `ORIGINAL_CONCEPT_GENERATED` (no actor likeness, no movie costume)
- **Exact Prompt:**
> Clean professional 3D-production character turnaround concept sheet for an ancient Indian epic fantasy video game, showing three full-body orthographic views arranged evenly left to right: FRONT view, SIDE profile view, and BACK view, all in a neutral relaxed standing A-pose on a flat solid warm parchment-grey studio background (#D8D0C2) with subtle ground alignment lines and soft even studio lighting. Subject: Prince Lakshmana in traditional forest exile (vanavasa) attire complementing his elder brother Rama — vigilant, disciplined, athletic young South Asian man with warm golden-wheatish skin tone, earnest alert noble expression, classic timeless features completely original with no resemblance to any modern actor or film. Hair tied back in a practical tight ascetic jata-mukuta topknot. Wearing a handwoven muted terracotta-rust (#A65238) and warm cream-ochre (#E8D8BE) pleated dhoti and bark-cloth sash, an angled deep-teak leather cross-chest strap (#4B2E1E), minimal dark bronze wristguards and anklets (#B8863B), sturdy wrapped forest sandals. Slightly leaner and more compact warrior-ranger silhouette compared to a royal archer; wearing a compact curved bamboo-and-teak bow and a sleeker hip/back quiver filled with natural feathered arrows visible clearly in side and back views. Realistic draped linen and cotton textures, high readability for 3D modeling reference, earthy ancient Indian epic fantasy aesthetic, painterly realism concept art style. Zero text labels, zero watermarks, zero copyrighted movie costumes, zero flashy magic effects.
- **Visual Review / Modeling Notes:** Distinct silhouette and terracotta/cream colourway read clearly next to Rama's saffron/sandstone attire. Cross-chest leather strap, bronze wristguards, and quiver side align consistently across all three views. Zero text/watermarks.

### 3. `concept_sita_turnaround.png`
- **Tool / Aspect:** `generate_image` | `16:9` (1344×756 RGB PNG)
- **Intended Mapping:** Future `SM_NPC_Sita` (Panchavati narrative / Ch. 2–9)
- **Rights Status:** `ORIGINAL_CONCEPT_GENERATED` (respectful traditional depiction, no actor likeness)
- **Exact Prompt:**
> Clean professional 3D-production character turnaround concept sheet for an ancient Indian epic fantasy video game, showing three full-body orthographic views arranged evenly left to right: FRONT view, SIDE profile view, and BACK view, all in a neutral graceful standing pose on a flat solid warm parchment-grey studio background (#D8D0C2) with subtle ground alignment lines and soft even studio lighting. Subject: Princess Sita (Janaki) in respectful traditional forest exile attire — dignified, serene, graceful South Asian woman with warm golden-brown skin, calm intelligent compassionate expression, natural unexaggerated classic proportions, completely original face with no resemblance to any modern actor or film. Long dark hair braided and partially coiled with a few small ivory forest jasmine blossoms. Wearing a traditionally draped handwoven saffron-ochre (#D97A2B) and warm sandstone-gold (#C99A5B) cotton-silk sari with woven terracotta geometric borders (#A65238), draped modestly and practically over the shoulders for forest living, simple traditional floral and minimal antique gold-bronze jewelry (#B8863B) — delicate small jhumka earrings, thin bangles, a subtle slender necklace. Realistic soft cotton-silk drape and handloom texture, modest respectful traditional Indian epic depiction, crisp silhouette for 3D modeling reference, painterly realism concept art style. Zero text labels, zero watermarks, zero modern Bollywood fashion, zero movie costumes.
- **Visual Review / Modeling Notes:** Very clean horizontal alignment guides, dignified modest drape, consistent sari border and jasmine braid across front/side/back. Zero text/watermarks. **QA Round 1 note:** Braid drapes over the front-left shoulder in front view vs down the center back in side/back views — normalize to one consistent rest pose (center back) during 3D modeling/rigging. Note for 3D: consider subtle cloth-sim or bone chain for hanging pallu tail behind left shoulder.

### 4. `concept_hanuman_turnaround.png`
- **Tool / Aspect:** `generate_image` | `16:9` (1344×756 RGB PNG)
- **Intended Mapping:** Future `SM_Hero_Hanuman` / `SM_Prop_Gada` (Kishkindha through Lanka chapters)
- **Rights Status:** `ORIGINAL_CONCEPT_GENERATED` (traditional sculptural epic inspiration, no movie costume)
- **Exact Prompt:**
> Clean professional 3D-production character turnaround concept sheet for an ancient Indian epic fantasy video game, showing three full-body orthographic views arranged evenly left to right: FRONT view, SIDE profile view, and BACK view, all in a neutral dignified standing pose on a flat solid warm parchment-grey studio background (#D8D0C2) with subtle ground alignment lines and soft even studio lighting. Subject: Hanuman, noble traditional Vanara hero from the ancient Indian epic — powerful yet deeply serene and humble broad-shouldered anthropomorphic langur/vanara warrior with natural warm russet-brown and golden-amber fur blending smoothly into realistic anatomy, calm wise devoted facial features (traditional sculptural Indian temple art inspiration, respectful and majestic, never cartoonish or monstrous), long graceful curving tail visible clearly in side and back views. Wearing a handwoven saffron-vermilion (#D97A2B) and warm cream-cotton (#E8D8BE) traditional dhoti tied with a knotted sash, antique hand-hammered gold-bronze armlets, shoulder torc, thick wrist bracers, and waist belt (#B8863B), barefoot. Holding vertically beside him (in front view) a traditional fluted antique-bronze and carved teakwood gada mace (#B8863B / #4B2E1E) resting gently on the ground, with the back view showing clean back/tail silhouette. Realistic fur, woven cloth, and hammered bronze PBR-friendly textures, painterly realism concept art style. Zero text labels, zero watermarks, zero movie costumes, zero neon aura.
- **Visual Review / Modeling Notes:** Majestic, respectful, finely detailed anatomy and ornaments. **Known turnaround variance to handle in 3D:** Tail pose differs across front (hanging left), side (raised S-curve), and back (hanging right) — normalize tail to a single neutral rest spline when rigging. Gada mace intentionally appears only in the front view so the side/back silhouette stays unobstructed for modeling.

### 5. `concept_panchavati_forest_hermitage.png`
- **Tool / Aspect:** `generate_image` | `16:9` (1344×756 RGB PNG)
- **Intended Mapping:** Target mood board & lighting guide for `Panchavati_VerticalSlice`, `SM_Arch_HermitageHut`, `SM_Env_BanyanTree`, `SM_Env_SalTree`, `SM_Env_WaterfallCliff`, `SM_Env_RiverRock`
- **Rights Status:** `ORIGINAL_CONCEPT_GENERATED`
- **Exact Prompt:**
> Cinematic wide-angle environment concept art and 3D scene mood board for an ancient Indian epic fantasy game: Panchavati forest hermitage (Parnashala) at warm golden-hour sunrise. Lush ancient Godavari-region forest framed by colossal banyan trees with hanging aerial roots and tall sal trees. In the mid-ground clearing sits a finely crafted traditional thatched hermitage hut built of weathered teakwood posts (#4B2E1E), woven bamboo and warm ochre mud-plaster walls (#C99A5B), a stepped veranda platform, and a tiered palm-thatch roof, with small terracotta diya oil lamps (#A65238) glowing gently along the entrance steps. A winding ancient sandstone-and-cobble pathway with moss (#4A633A) and a carved stone boundary marker leads past the hut toward a gentle jade-green forest river (#4A7B73) fed by a delicate terraced rock waterfall in the distance. Volumetric warm morning golden sunlight (#F2D29B) filters through drifting river mist and forest canopy, creating rich atmospheric depth and clear playable sightlines. Realistic natural materials, earthy harmonious palette (sandstone ochre, forest moss, terracotta, deep teak, river jade, saffron accents), painterly-realistic video game environment art style. Zero text, zero UI overlays, zero modern structures, zero characters blocking the composition.
- **Visual Review / Modeling Notes:** Excellent spatial composition and clear sightline from foreground cobble path → carved marker → Parnashala veranda & diyas → sacred fire pit → river & waterfall backdrop. Ideal target reference for comparing Blender QA renders (`ArtSource/Renders/`).

### 6. `concept_ayodhya_mithila_architecture.png`
- **Tool / Aspect:** `generate_image` | `16:9` (1344×756 RGB PNG)
- **Intended Mapping:** Future Ch. 1–2 modular palace sandstone kit (pillars, corbel arches, teak balconies, stepped ghats, braziers)
- **Rights Status:** `ORIGINAL_CONCEPT_GENERATED`
- **Exact Prompt:**
> Cinematic wide-angle architectural environment concept art for an ancient Indian epic fantasy game: a grand sunlit palace courtyard and riverside stepped ghat blending traditional Ayodhya and Mithila architectural motifs. Monumental carved sandstone pillars and lotus-bracketed corbel arches (#C99A5B) framing an open terraced courtyard, finely detailed relief friezes, scalloped eaves, terracotta tiled accents (#A65238), dark teakwood doors and cantilevered balconies (#4B2E1E), and broad carved stone steps (ghats) descending into a serene reflective jade-amber river (#4A7B73). Warm bronze oil braziers (#B8863B) and restrained saffron woven cloth banners (#D97A2B) catch the late afternoon golden sunset glow (#F2D29B). Distant palace pavilions and spires softened by warm atmospheric haze. Grounded historical-inspired ancient Indian masonry, realistic stone wear and natural patina, readable architectural modularity for 3D environment artists, painterly realism concept art style. Zero text, zero watermarks, zero modern elements, zero movie-set copies.
- **Visual Review / Modeling Notes:** Clean repeating modular bays (column + scalloped arch + lintel frieze), cantilevered teak jharokha balconies, stepped riverside ghats, and warm golden sunset lighting. Small distant civilian silhouettes are scale references only.

### 7. `concept_kishkindha_lanka_architecture.png`
- **Tool / Aspect:** `generate_image` | `16:9` (1344×756 RGB PNG)
- **Intended Mapping:** Future Ch. 5–8 biome contrast sheet — LEFT: Kishkindha rock-cut cliff sanctuaries; RIGHT: Lanka volcanic obsidian-bronze citadel
- **Rights Status:** `ORIGINAL_CONCEPT_GENERATED`
- **Exact Prompt:**
> Cinematic split diptych architectural concept art sheet for an ancient Indian epic fantasy game, divided cleanly down the center by a thin dark hairline into two contrasting environmental studies. LEFT PANEL (Kishkindha): lush ancient granite mountain valley carved with monumental terraced stone cave sanctuaries, cascading multi-tier waterfalls into misty jade pools (#4A7B73), mossy carved rock steps (#4A633A), towering sunlit boulders, and warm ochre cliff faces (#C99A5B) under misty golden daylight (#F2D29B). RIGHT PANEL (Lanka): dramatic fortress citadel perched atop dark volcanic coastal cliffs above crashing sea waves at twilight-amber sunset, constructed from dark carved obsidian-basalt masonry (#282A2E) inlaid with monumental hammered antique gold-bronze ribs, spiked spires, and warm ember braziers (#B8863B / #D97A2B) casting amber reflections across wet stone. Cohesive painterly-realistic epic fantasy art direction, intricate traditional South Asian architectural language, strong value contrast and clear architectural silhouettes. Zero text labels, zero watermarks, zero sci-fi neon, zero copyrighted film designs.
- **Visual Review / Modeling Notes:** Crisp vertical split down exact center. Clear silhouette and value contrast between sunlit ochre-and-jade mountain terraces (Kishkindha) and twilight volcanic basalt-and-bronze coastal citadel (Lanka). Can be cropped horizontally into two 670×756 biome mood panels during pre-production.

### 8. `concept_weapons_props_sheet.png`
- **Tool / Aspect:** `generate_image` | `16:9` (1344×756 RGB PNG)
- **Intended Mapping:** `SM_Prop_KodandaBow`, `SM_Prop_Quiver`, `SM_Prop_Arrow`, `SM_Prop_Diya`, `SM_Prop_ClayPot`, carved pathway marker pillar, parchment lore scroll
- **Rights Status:** `ORIGINAL_CONCEPT_GENERATED`
- **Exact Prompt:**
> Clean professional 3D-production prop design turnaround sheet for an ancient Indian epic fantasy video game, arranged neatly in an organized balanced grid on a flat solid warm parchment-grey studio background (#D8D0C2) with soft even studio lighting and realistic subtle contact shadows. Showing 7 distinct handcrafted ancient Indian assets clearly separated with generous margins: 1) Traditional curved Kodanda bow crafted of dark carved teakwood (#4B2E1E), horn tips, wrapped sinew grip, and antique bronze end-caps (#B8863B); 2) Cylindrical woven leather-and-bamboo archery quiver (#4B2E1E / #C99A5B) with braided strap; 3) Two traditional wooden arrows with natural split-feather fletching and forged dark-bronze leaf-shaped arrowheads; 4) Shallow hand-thrown terracotta clay diya oil lamp (#A65238) with delicate soot rim and tiny golden flame wick; 5) Classic rounded earthen water pot (matka) in warm terracotta clay with simple incised geometric band (#A65238 / #C99A5B); 6) Weathered carved sandstone pathway marker pillar with lotus relief and moss touches (#C99A5B / #4A633A); 7) Rolled aged palm-leaf/parchment scroll (#E8D8BE) tied with braided saffron cord and dark teak end-dowels. Realistic PBR-friendly natural material readability (wood grain, forged bronze, raw terracotta, woven bamboo, sandstone), crisp orthographic-leaning presentation for 3D modeling reference. Zero text labels, zero numbers, zero watermarks.
- **Visual Review / Modeling Notes:** All 7 props are clearly isolated with generous margins, realistic PBR material differentiation (carved teak, woven bamboo, hammered bronze, raw terracotta, weathered sandstone, aged palm-leaf parchment), and subtle contact shadows. Zero text labels or overlap. **QA Round 1 note:** Clay diya wick arc slightly floats over the oil pool near the spout — seat the cotton wick flush into the oil surface and spout notch when modeling `SM_Prop_Diya`.

### 9. `concept_mobile_ui_icons.png`
- **Tool / Aspect:** `generate_image` | `1:1` (1024×1024 RGB PNG)
- **Intended Mapping:** Original unframed icon prototypes for `RamayanaTouchHUDWidget`, inventory, and quest items (Row 1: bow, sword/blade, shield/guard; Row 2: herb sprig, clay diya lamp, lore scroll; Row 3: lotus emblem, quiver, healing pot/kamandalu)
- **Rights Status:** `ORIGINAL_CONCEPT_GENERATED` (NO copyrighted UI framing or *Where Winds Meet* motifs)
- **Exact Prompt:**
> Clean square sprite sheet grid of 9 original ancient-Indian-inspired game UI icons for a mobile action RPG, arranged in a neat symmetrical 3x3 grid with generous empty padding between every icon on a pure flat solid matte dark charcoal background (#1C1B19) for crisp transparent alpha extraction. Cohesive antique brushed gold-bronze (#B8863B) and warm sunlit ivory-ochre (#E8D8BE) metallic carved line-and-shape iconography with subtle sandstone/saffron inlaid highlights (#D97A2B), crisp bold readable silhouettes at small mobile screen sizes. NO square boxes, NO borders, NO frames, NO circular badges around the icons — only the clean isolated icon silhouettes themselves! Row 1: (1) curved traditional wooden bow with arrow, (2) classic curved ancient Indian talwar/khanda sword blade, (3) scalloped traditional bronze buckler shield. Row 2: (4) medicinal forest herb sprig with three veined leaves, (5) lit traditional clay diya oil lamp with teardrop flame, (6) tied ancient parchment scroll. Row 3: (7) sacred blooming stylized lotus emblem, (8) pointed feather-fletched quiver of arrows, (9) stylized carved teakwater pot / healing flask. Totally original minimal geometric-artisan ancient Indian craft aesthetic; zero copyrighted UI motifs, zero text, zero numbers, zero watermarks.
- **Visual Review / Slicing Notes:** Symmetrical 3×3 grid, strong legibility at small mobile touch sizes, zero boxes/borders/frames. **Original source preserved untouched (`e3b5852b0c2e`).** **Round 5 slicing completed:** See Addendum below — `Ramayana/Tools/Assets/slice_ui_icons.py` slices this RGB sheet into 9 clean `256×256` RGBA PNGs with background decontamination, enclosed-pocket keying (`bow_arrow`, `kamandalu`), isolated-speck stripping (`lotus`), and soft warm golden aura recovery on `diya_lamp`. Note minor prompt typo (`teakwater`) resolved naturally into a classic brass/bronze spouted kamandalu/pot matching the bronze palette.

---

## Round 5 Addendum — Sliced RGBA UI Icons (`256×256`)

Generated deterministically by [`Ramayana/Tools/Assets/slice_ui_icons.py`](../../Tools/Assets/slice_ui_icons.py) (pure Python + Pillow, zero numpy dependency) from the untouched source sheet `concept_mobile_ui_icons.png` (`e3b5852b0c2e`). Identical byte-for-byte RGBA PNGs are written to both:
- `Ramayana/ArtSource/Textures/UI/icon_<name>.png` (art-source master)
- `Ramayana/Content/UI/Icons/icon_<name>.png` (UE5 import staging for `/Game/UI/Icons/`)

Alpha verification sheet: `Ramayana/ArtSource/Textures/UI/preview_icons_alpha.png` (`465,650` bytes, 3×3 labeled checkerboard composite visually inspected — zero black halos, zero edge clipping, `border_alpha=0` on all 9).

| Cell | File | Subject | Size / Mode | Bytes | SHA-256 (prefix) | Transparent % | Key Extraction Note |
| :-: | :--- | :--- | :-: | --: | :--- | --: | :--- |
| `r0c0` | `icon_bow_arrow.png` | Curved Kodanda bow & drawn arrow | 256×256 RGBA | 41,441 | `58e2719c44b3` | 82.2% | Enclosed bowstring triangles keyed cleanly |
| `r0c1` | `icon_sword.png` | Curved talwar/khanda blade | 256×256 RGBA | 33,840 | `44d434a188cb` | 85.1% | Crisp edge decontamination |
| `r0c2` | `icon_shield.png` | Scalloped bronze buckler shield | 256×256 RGBA | 93,732 | `a148d2c08ef3` | 48.4% | Ornate rim intact, centered |
| `r1c0` | `icon_herb.png` | Medicinal forest herb sprig | 256×256 RGBA | 63,314 | `b980ec87512e` | 68.1% | Clean leaf/stem gaps |
| `r1c1` | `icon_diya_lamp.png` | Lit terracotta clay diya oil lamp | 256×256 RGBA | 55,936 | `edd712b75516` | 64.8% | Soft warm amber halo recovered; zero dark ring; wick intact |
| `r1c2` | `icon_scroll.png` | Tied parchment lore scroll | 256×256 RGBA | 60,942 | `5a9546cdea3c` | 66.9% | Dark interior curl shadow preserved |
| `r2c0` | `icon_lotus.png` | Sacred blooming lotus emblem | 256×256 RGBA | 70,542 | `382a15583efb` | 60.7% | Isolated 8-alpha speck stripped; centered `x=[19,235] y=[29,225]` |
| `r2c1` | `icon_quiver.png` | Woven quiver with feathered arrows | 256×256 RGBA | 50,188 | `e13f751f9d17` | 74.7% | Arrow fletching tips intact |
| `r2c2` | `icon_kamandalu.png` | Spouted bronze healing pot / kamandalu | 256×256 RGBA | 57,750 | `e0052964559f` | 66.4% | Enclosed handle loop keyed cleanly |

*(Status: art-source + UE5-staging RGBA PNGs ready for `import_and_build_panchavati.py`; not yet imported into a live UE5 `.uasset` package because UE5 is not installed on this headless VM.)*

---

## Verification Checklist

- [x] All 9 files exist under `Ramayana/ArtSource/Concepts/` with valid PNG signatures.
- [x] Exact aspect ratios match brief (8× 16:9 at 1344×756, 1× 1:1 at 1024×1024).
- [x] Palette hex codes consistent across character, environment, prop, and UI sheets.
- [x] Respectful traditional depictions; zero movie actor likenesses, zero copyrighted costumes, zero *Where Winds Meet* UI copies.
- [x] Clearly documented as **2D concept references**, not finished 3D assets (and sliced RGBA icons staged in `Content/UI/Icons/`, pending live UE5 import).
- [x] Round 5 sliced RGBA UI icons (`9/9` × `256×256` RGBA, `border_alpha=0`) generated deterministically and verified visually on `preview_icons_alpha.png`.
- [x] Independent visual QA review by `@qa-verifier` completed (#14): **PASS WITH NOTES** (no regeneration required; turnaround/wick/RGBA notes logged above).
- [ ] Round 5 RGBA UI icon review by `@qa-verifier` pending.
- [ ] Human art-direction sign-off pending prior to commercial release.
