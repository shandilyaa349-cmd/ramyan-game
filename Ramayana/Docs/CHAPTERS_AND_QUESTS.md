# Chapters & Quests — Ramayana: The Divine Journey

**Last Verified Timestamp:** `2026-12-26T18:03:33Z`
**Owner:** `director-docs` (Agents 01/02)

> **Narrative Honesty Convention**
> - **`[EPIC CANON]`**: Core events rooted in the traditional public-domain *Valmiki Ramayana* narrative.
> - **`[ORIGINAL SIDE QUEST]`**: Newly invented optional gameplay, exploration tasks, minor patrol skirmishes, and lore notes designed to enrich interactivity without altering sacred canon.
> - Dialogue throughout the game is **100% original respectful writing** — zero copyrighted movie/TV dialogue or actor depictions.

---

## 1. Full 9-Chapter Epic Roadmap

| Ch. | Title | Traditional Kanda Basis | Primary Setting & Mood | Core Gameplay Focus | Status |
| --- | --- | --- | --- | --- | --- |
| **01** | **The Prince of Ayodhya** | Bala Kanda | Sandstone palace courtyards, golden dusk, Sarayu ghats | Tutorial locomotion, dialogue, archery practice with Sage Vishwamitra `[EPIC CANON]` | Roadmap |
| **02** | **Mithila & The Sacred Bow** | Bala Kanda | Carved marble/sandstone halls, festive lamps, garden pavilions | Exploration, ceremonial trials, Pinaka bow event `[EPIC CANON]` | Roadmap |
| **03** | **Exile & Chitrakoot** | Ayodhya Kanda | Quiet riverbanks, misty pine/sal groves, forest hermitages | Companion trust building with Sita & Lakshmana, survival craft `[EPIC CANON]` | Roadmap |
| **04** | **Panchavati — The Sacred Forest** | Aranya Kanda | Godavari river, tiered palm-thatch hermitage, stone gate, waterfall | **VERTICAL SLICE** — Full archery/melee/parry loop, companion AI, main & side quests | **Active Slice Design** |
| **05** | **The Golden Deer** | Aranya Kanda | Sun-dappled deep woodland clearing, dusk haze | Tracking, stealth-chase set piece, dramatic narrative turning point `[EPIC CANON]` | Roadmap |
| **06** | **Kishkindha — Alliance of Heroes** | Kishkindha Kanda | Rocky mountain caverns, mossy waterfall terraces | Vertical traversal, meeting Hanuman & Sugriva, diplomacy & combat `[EPIC CANON]` | Roadmap |
| **07** | **The Ocean & The Bridge** | Sundara / Yuddha Kanda | Wind-swept southern coast, lantern-lit rocky headland | Setu Bandhan assembly, coastal morale, preparation quests `[EPIC CANON]` | Roadmap |
| **08** | **Siege of Lanka** | Yuddha Kanda | Dramatic obsidian-and-bronze citadel, ember sky | Large-scale tactical encounters, hero teamwork, decisive duel `[EPIC CANON]` | Roadmap |
| **09** | **Return to Ayodhya** | Yuddha Kanda (Epilogue) | Lamp-lit city (*Deepavali* glow), peaceful Sarayu dawn | Reflective epilogue walk, coronation & closure `[EPIC CANON]` | Roadmap |

---

## 2. Deep Vertical Slice Design — Chapter 4: Panchavati

**Target First-Playthrough Duration:** **15–25 minutes** (Main Quest: ~12–16 min; Optional Side Quest + Lore Scrolls: ~5–9 min).
**Map Footprint:** **500×500 m** authored Panchavati forest valley (`Panchavati_VerticalSlice.blend` / `.glb`).
**Playable Hero:** Shri Rama (`SM_Hero_Rama`).
**Active Companion:** Lakshmana (`SM_NPC_Lakshmana`).

### World Landmarks & Pacing Flow
1. **Start Spawn — River Bend Overlook** *(0–2 min)*: Morning mist clears over the winding Godavari-inspired river. Brief establishing camera sweep (skippable via HUD). Lakshmana greets Rama along the ancient stone pathway.
2. **Zone 1 — Stone Pathway Gate (`SM_Arch_StoneGate`)** *(2–4 min)*: Ancient temple-style carved lintel marking the hermitage sanctuary boundary. Introduces movement, camera, jump, and interaction cue.
3. **Zone 2 — Panchavati Hermitage Camp (`SM_Arch_HermitageHut`)** *(4–7 min)*: Peaceful clearing with woven mud-plaster walls, tiered palm-thatch roof, clay pots, warm entrance diyas, rest hearth (heals & saves checkpoint), and quiver rack (restocks arrows).
4. **Zone 3 — Quiet River Shrine (Optional Side Quest Hub)** *(+5–9 min)*: Side trail descending beside a small stepped waterfall (`SM_Env_WaterfallCliff`), banyan roots, and mossy river rocks.
5. **Zone 4 — Eastern Timber Clearing (Combat Encounter)** *(7–15 min)*: Sun-streaked clearing past the stone boundary marker where hostile Janasthana frontier scouts trespass toward the hermitage.
6. **Zone 5 — Sacred Completion Altar** *(15–20 min)*: Elevated sandstone platform overlooking the river valley where the boundary seal is restored, triggering chapter completion summary and calm evening reflection beat.

---

## 3. Main Quest: `Q_Main_GuardPanchavati` — *Guardians of the Quiet Grove*

- **Classification:** Inspired by **`[EPIC CANON]`** (living peacefully in Panchavati and protecting the sacred hermitage and sages of Dandaka/Janasthana from hostile trespassers — Valmiki *Aranya Kanda*), with the specific **3-skirmisher boundary patrol** framing structured as **`[ORIGINAL GAMEPLAY ENCOUNTER]`**.
- **Objective Flow:**

| Step ID | Objective | Location | Trigger / Completion | Checkpoint |
| --- | --- | --- | --- | --- |
| `obj_01_follow_path` | Follow the stone path with Lakshmana to the Panchavati hermitage | Spawn → Stone Gate → Hermitage | Enter Hermitage veranda radius | `cp_hermitage_arrival` |
| `obj_02_speak_lakshmana` | Speak with Lakshmana beside the hearth | Hermitage Camp | Trigger Interact dialogue (`dlg.rama.*` / `dlg.lakshmana.*`) | — |
| `obj_03_inspect_marker` | Investigate the disturbed boundary stone east of the camp | Stone Gate / East Trail | Interact with boundary marker (grants `qst_sacred_marker_seal`) | `cp_marker_found` |
| `obj_04_defeat_raiders` | Repel the trespassing frontier raiders threatening the grove | Eastern Timber Clearing | Defeat Wave 1 (2× `SM_Enemy_Scout`, 1× `SM_Enemy_Archer`) + Wave 2 (1× `SM_Enemy_Brute`, 1× `SM_Enemy_Scout`) | `cp_clearing_cleared` |
| `obj_05_restore_altar` | Light the guardian diya at the River Overlook Altar & report to Lakshmana | Sacred Completion Altar | Interact with altar & complete closing dialogue | `cp_slice_complete` |

- **Fail / Recovery Conditions:**
  - If Rama's health reaches 0, fade respectfully to checkpoint (`cp_marker_found` or `cp_hermitage_arrival`) with full health, restored herbs/arrows, and zero lost lore scrolls.
  - Lakshmana cannot permanently die in the slice; if overwhelmed, he enters `Recover` state and rejoins after combat pressure lowers.

---

## 4. Optional Side Quest: `Q_Side_RiverLamps` — *Lamps Along the Godavari*

- **Classification:** **`[ORIGINAL SIDE QUEST]`** — Respectfully echoes ancient river-lamp reverence without claiming to be an episode from Valmiki's text.
- **Discovery:** Notice unlit clay diyas and a small resting boat/offering stone along the waterfall trail north-west of the hermitage; Lakshmana remarks gently that a quiet river offering brings solace to wandering sages.
- **Objectives:**
  1. `side_01_gather_oil`: Gather sacred sesame lamp oil (`qst_unlit_diya_oil`) near the mossy banyan root alcove.
  2. `side_02_pick_lotus`: Gather fresh river lotus (`qst_river_offering_lotus`) along the shallow Godavari bank near the stepped rocks.
  3. `side_03_light_diyas`: Light **3 unlit stone diya lanterns** spaced along the waterfall shrine path (introduces calm exploration + vertical jumping over smooth river stones).
  4. `side_04_offer_prayer`: Offer the lotus at the quiet shrine stone to receive **`eqp_bark_bracer`** (minor stamina recovery charm) and **`lor_godavari_hymn`** (lore scroll).
- **Duration:** ~5–8 minutes; completely optional and never blocks `Q_Main_GuardPanchavati`.

---

## 5. Collectible Lore Scrolls (Optional Exploration)

All scroll texts are original reflective summaries tagged clearly as tradition-inspired notes:

1. **`lor_godavari_hymn`** *(River Shrine)*: A brief original verse praising the steady calm of the Godavari river.
2. **`lor_sage_agastya_note`** *(Hermitage veranda table)*: References `[EPIC CANON]` Sage Agastya guiding Rama toward the fertile banks of Panchavati.
3. **`lor_panchavati_trees`** *(Banyan alcove)*: Explains the traditional meaning of *Panchavati* — a grove sheltered by five sacred banyan trees.

---

## 6. Respectful Dialogue Tone Examples (Original Writing)

> Exact localized versions live in `Ramayana/Content/Localization/{en,hi_roman,hi_devanagari}.json`.

- **Lakshmana (greeting near the hermitage):** *"The morning mist is clearing over the Godavari, brother. The hearth is warm, yet faint tracks cross the eastern stones."*
- **Rama (measured reply):** *"Let us keep watch with calm hearts, Lakshmana. We shall protect those who dwell in peace here, without seeking conflict where none is forced upon us."*
- **Lakshmana (spotting the disturbed marker):** *"Someone disturbed the boundary seal beyond the old gate. Shall I hold the flank while you inspect the clearing?"*
- **Rama (after resolving the encounter):** *"Peace returns to the grove. Let us light the guardian lamp and rest before dusk falls."*

---

## 7. Vertical Slice Exit Criteria (Playable Target)

- Player smoothly traverses spawn → stone gate → hermitage → optional waterfall shrine → eastern clearing → completion altar with zero dead-ends or falling off terrain.
- Both `Q_Main_GuardPanchavati` and `Q_Side_RiverLamps` complete cleanly and persist across offline save/reload.
- All 3 locales (`en`, `hi_roman`, `hi_devanagari`) swap live with zero missing keys or placeholder IDs visible.
- Average session pacing hits **15–25 minutes** during external device playtesting (`NOT TESTED` until engine build exists).
