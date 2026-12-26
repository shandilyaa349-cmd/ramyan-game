# Game Design Document (GDD) — Ramayana: The Divine Journey

**Last Verified Timestamp:** `2026-12-26T18:03:33Z`
**Owner:** `director-docs` (Agents 01/02)
**Target Platform:** Android (Landscape, ARM64) | Developer Reference Targets: Linux / Windows

---

## 1. High Concept & Player Fantasy

Walk the sacred forests, carved river ghats, sandstone citadels, and mountain caves of ancient India in a serene yet thrilling third-person action-adventure RPG. In the **Panchavati vertical slice**, you play as **Shri Rama**, accompanied by **Lakshmana**, defending the peaceful forest hermitage beside the Godavari river through disciplined archery, poised bladework, mindful exploration, and respectful dialogue grounded in dharma.

### Tone & Cultural Pillars
- **Warmth & Reverence:** Peaceful forest mornings, golden sunlight filtering through banyan leaves, brass diya lamps, river mist, and measured, dignified speech.
- **Heroic Restraint:** Combat expresses martial mastery and protection of the innocent rather than cruelty or gratuitous gore.
- **Natural Materiality:** Sandstone ochre, terracotta clay, river jade, weathered teak, forest moss, hand-spun saffron cotton, and hammered bronze.

---

## 2. Core Gameplay Loop (Vertical Slice)

```text
Explore Forest Paths & Sacred Landmarks
   → Converse with Lakshmana / Inspect Clues & Lore Scrolls
   → Engage Tactical Skirmishes (Bow Precision + Melee Combo + Guard/Parry)
   → Resolve Main Quest & Optional Shrine Side Quest
   → Rest / Checkpoint Save (Offline) & Unlock Story Beat
```

Target vertical slice duration: **15–25 minutes** on first playthrough (main quest + optional side quest + exploration).

---

## 3. Player Character: Shri Rama

### Locomotion & Camera
- **Movement:** Camera-relative 3D walk, sprint (drains stamina gently), jump, and directional dodge roll (brief invulnerability window, stamina cost).
- **Acceleration / Deceleration:** Smooth blend curves to avoid robotic snapping on virtual thumbsticks.
- **Exploration Camera:** Third-person over-the-back follow camera with soft occlusion pull-in and adjustable sensitivity.
- **Aim Camera:** Over-the-shoulder offset when drawing the **Kodanda bow**, with gentle zoom and reticle clarity.
- **Target Lock-On:** Optional toggle locking camera toward nearest threat within cone; cleanly switches or releases if enemy exits range or dies.
- **Reduced Motion Option:** Lowers camera shake, reduces zoom speed, and tones down dodge roll FOV swings.

### Combat System
| Action | Input (Touch / Pad / KBM) | Mechanics |
| --- | --- | --- |
| **Draw & Fire Bow** | Aim button (hold/toggle) + Fire | Charged shot increases arrow velocity & stagger; soft mobile aim-assist option |
| **Light Melee Strike** | Attack tap | Fast 3-hit curved blade/sword combo; low stamina cost |
| **Heavy Strike** | Attack hold / Heavy button | Breaks enemy guard, higher stagger, clear anticipation wind-up |
| **Guard / Parry** | Shield button | Hold to reduce incoming damage; tap within **parry window (~0.20–0.28s proposed)** before a telegraphed strike to stagger attacker & recover stamina |
| **Dodge Roll** | Dodge button | Directional evade consuming stamina; clears heavy sweeps |
| **Interact / Talk** | Context button | Appears dynamically near hermitage hearth, shrine lamps, lore scrolls, or Lakshmana |

### Respectful Combat Feedback
- Clear amber/bronze weapon **telegraph glints** precede enemy strikes so mobile players can read timing fairly.
- Hit confirmation uses crisp sparks/dust bursts, brief hit-stop micro-freeze, muted resonant percussion, and knockback posture shifts — **no dismemberment or excessive blood**.
- Defeated foes retreat, dissolve in dark mist, or collapse respectfully with bow/staff drop depending on archetype framing.

### Attributes & Resources
- **Health (Prana):** Restored at the hermitage hearth, shrines, or via collected **Sanjeevani-inspired forest herbs** (original minor restorative herbs in Panchavati — clearly distinct from the later Lanka epic herb event).
- **Stamina (Ojas):** Governs sprinting, dodging, heavy strikes, and holding guard; regenerates quickly when idle or upon well-timed parry.
- **Arrows:** Standard wooden arrows restocked at camp quiver rack & dropped bundles (no frustrating permanent soft-locks).

---

## 4. Companion AI: Lakshmana

Lakshmana accompanies Rama using a deterministic state machine (`LakshmanaCompanionAIController`):

| State | Behaviour |
| --- | --- |
| **Follow** | Maintains trailing flank position beside Rama with smooth pathing & line-of-sight avoidance |
| **Wait** | Holds position near the hermitage or shrine when commanded or during scripted inspections |
| **Assist** | Engages nearby threats with covering bow shots and defensive melee intercepts without stealing player agency |
| **Interact** | Walks to points of interest (e.g., broken boundary marker, stone altar) and triggers respectful voice/subtitle lines |
| **Regroup** | Closes distance automatically if player moves far ahead or exits combat |
| **Recover** | Rests briefly when posture is depleted, or teleports safely behind Rama on stuck/timeout detection |

---

## 5. Enemy Archetypes (Panchavati Slice)

Framed respectfully as trespassers / hostile forest raiders from the Dandaka–Janasthana frontier under Surpanakha/Khara's domain — distinct from noble civilians or saints.

| Archetype | Asset ID | Silhouette & Weapon | AI Profile & Counterplay |
| --- | --- | --- | --- |
| **Frontier Scout / Skirmisher** | `SM_Enemy_Scout` | Agile silhouette, horned/iron headband, light curved blade | Closes quickly, flanks, fast telegraphed slashes; weak to parry & quick arrows |
| **Heavy Mace Guardian** | `SM_Enemy_Brute` | Broad shoulders, bronze-trimmed shoulder plates, heavy wooden-iron gada/mace | Slow sweeping swings with clear telegraph; breaks guard; counter with dodge or charged bow shot |
| **Bow Hunter** | `SM_Enemy_Archer` | Hooded/feathered mantle, recurve forest bow | Maintains mid-range cover, fires telegraphed arcing arrows; counter by flanking or closing distance |

**AI States:** `Idle` → `Patrol` → `Investigate` → `Pursue` → `Attack` → `Defend` → `Retreat` → `Reset`.

---

## 6. Inventory & Progression (Lightweight Slice Scope)

Stable string IDs tracked by `InventoryComponent` and saved offline:
- **Weapons:** `wpn_kodanda_bow`, `wpn_exile_blade`
- **Quest Items:** `qst_sacred_marker_seal`, `qst_river_offering_lotus`, `qst_unlit_diya_oil`
- **Consumables:** `con_forest_herb` (restores Health), `con_arrow_bundle` (restocks Arrows)
- **Equipment / Charms:** `eqp_bark_bracer` (minor stamina recovery bonus)
- **Lore Scrolls (Collectibles):** `lor_godavari_hymn`, `lor_sage_agastya_note`, `lor_panchavati_trees`

---

## 7. Mobile Touch HUD & Controls

Landscape orientation, safe-area aware (notches, rounded corners, gesture navigation bar). Original minimalist ancient-Indian-inspired iconography — **no UI layout, framing, or branding copied from *Where Winds Meet***.

### Default Layout
- **Left Zone:** Dynamic floating virtual thumbstick (move) + sprint lock threshold.
- **Right Zone:** Primary Attack (large), Aim/Bow toggle, Fire (contextual when aiming), Dodge, Jump, Guard/Parry, Lock-On toggle, and Context Interact button.
- **Top Left:** Compact Health (saffron/jade gradient bar) + Stamina bar + Arrow count.
- **Top Center:** Active Quest Objective tracker (collapsible, concise localized string).
- **Top Right:** Minimalist circular compass/minimap + Pause / Settings gear button.
- **Cutscene Overlay:** Accessible **Skip Cinematic** button in top-right after a brief tap.

### Customization & Accessibility
- Per-button **Scale** (75%–135%) and **Position Offset** saved locally.
- Touch camera **Sensitivity** slider & Y-axis invert toggle.
- **Graphics Preset:** `LOW` (30 fps, 50–65% scale), `MEDIUM` (30 fps, 65–85%), `HIGH` (60 fps, 85–100%).
- **Audio Sliders:** Master, Music, Dialogue, SFX.
- **Language Selector (Runtime):** English (`en`), Romanized Hindi (`hi_roman`), Devanagari Hindi (`hi_devanagari`).
- **Text Size:** Normal / Large / Extra Large.
- **Reduced Motion:** Toggle reducing screen shake & camera FOV swings.

---

## 8. Art & Audio Direction

- **Environment Mood:** Golden-hour Panchavati forest beside a winding jade Godavari-inspired river, ancient carved stone gateway, tiered palm-thatch hermitage hut, mossy banyan roots, small stepped waterfall, flickering clay diyas.
- **Colour Palette (Proposed Hex Reference):**
  - Sandstone Ochre: `#C9985A`
  - Terracotta Clay: `#A65336`
  - Forest Moss: `#4A6641`
  - Deep Teak Bark: `#4B3626`
  - River Jade: `#3B6F6A`
  - Sacred Saffron: `#D97724`
  - Aged Bronze Gold: `#C89D46`
  - Morning Mist Cream: `#EFE5D1`
- **Audio Direction (Future Production Phase — Not Yet Recorded):** Acoustic flute (*bansuri*), tanpura ambient drone, soft temple bells, flowing river bed, forest bird calls, bowstring twang, muted percussion hits, warm natural EN/HI voice acting.
