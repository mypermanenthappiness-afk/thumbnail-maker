---
name: gita-broll
description: Make Gita-message reels in mp's locked EP02 look - painterly 2D B-roll stills with the two fixed characters (Aarav and Krishna), slow Ken Burns zooms, word-synced captions, and the locked bansuri background-music timeline. Use whenever mp wants a new Gita reel, B-roll scenes, image prompts with Aarav or Krishna, or "the EP02 style".
---

# Gita B-roll reels: the locked EP02 look

mp chose **EP02 "The Fire You Fought Was Never Your Enemy"** (`gita-reels/ep02-desire-to-peace/`) as the
reference for every future Gita-message reel: its B-roll style, its two characters and its background
music. Keep all three exactly as described here unless mp asks for a change.

## 1. The characters (locked)

Reference images are in `gita-reels/characters/`. Pass them as the reference image to every image
generation (vidIQ `referenceImages`, Higgsfield `medias`, or Flow/Gemini "ingredients"):

| File | Use |
|---|---|
| `character-sheet-ep02.jpg` | Aarav, Krishna and Meera side by side: the main reference |
| `aarav-ref.jpg` | Aarav alone |
| `krishna-ref.jpg` | Krishna alone |
| `style-ref-aarav-krishna.jpg` | the two together in a finished scene (Krishna in the golden doorway): for style and lighting |

The reference images are not public URLs. For a tool that needs a URL, first make a hosted copy, for
example by generating a fresh character sheet from the text below with the sheet as reference.

Copy these descriptions **word for word** into every prompt (name the character exactly the same way each time):

**AARAV** (the viewer's stand-in, "the male figure")
> AARAV: slim 19-year-old Indian man, messy wavy black hair, light stubble, tired kind brown eyes,
> oversized charcoal-grey hoodie with drawstrings, dark jeans, white sneakers, thin silver bangle on his left wrist.

**KRISHNA** (the answer; appears at the turning point)
> KRISHNA: blue-skinned, youthful, calm half-smile, single peacock feather in his dark curly hair, simple golden
> crown, yellow-saffron silk dhoti and shawl, pearl and gold necklaces, golden armlets and anklets, barefoot,
> holding a golden bamboo flute, soft golden aura around him.

(MEERA, Aarav's friend, is optional: long black braid, small black bindi, mustard-yellow kurta, denim jacket, canvas tote bag.)

**Casting rules**
- Aarav carries the struggle (the first half). Krishna enters **at the turning point**, usually in light
  (a glowing doorway, beside him at dawn, on a still ocean). Never show Krishna in the "problem" scenes.
- Krishna is always calm and kind, never angry or dramatic. Aarav's emotions change; his outfit never does.
- Keep it respectful: no Krishna in comedic, romantic or commercial scenes.

## 2. The B-roll style (locked)

**Style line**, the last sentence of every image prompt:
> Warm painterly 2D animation, soft brush texture, gentle film grain, cinematic lighting, moonlit indigo
> blues with saffron-gold accents, no text. Vertical 9:16. Main subject in the upper two-thirds of the frame.

**Colour story:** the problem is night, indigo and red/neon (fire, phone glow, craving). The turn is gold light.
The solution is dawn, saffron-gold and soft blue. The ending is a still ocean or a diya flame.

**Scene grammar** (from EP02, 16 stills for about 97 s):
- One symbolic image per idea: fire coiling around Aarav (desire); a glowing 8-step staircase (journey);
  a treadmill of phones (hedonic treadmill); a hollow puzzle piece in the chest (emptiness);
  Krishna in a golden doorway (the turning point); red smoke turning to gold in cupped hands (watching the urge);
  a still ocean fed by rivers (Gita 2.70); a diya climbing temple steps (the ending).
- Mix close-ups of Aarav's face (emotion) with wide symbolic scenes (concept). End on an image that rhymes with the opening.
- Examples of complete prompts: `gita-reels/ep02-desire-to-peace/KIT.md` (shot list) and the images in `assets/scenes/`.

**Editing (mp's style, see the mp-video-editing-style skill):**
- Every still slow-zooms 1.00↔1.15, alternating in and out, toward the face or key object.
- 0.35 s crossfades. Cut on the first word of each line, using word timings from the voiceover transcript.
- Captions: 1–3 words, Inter Display Black, white with the spoken word in saffron, lower third (y ≈ 1420).
  Stage or section titles go at the top, and never over Krishna's face.
- Narrator: ElevenLabs "Prashant Nair – Warm Indian Narrator" (`XWBnHn9U9jH8OYZ1nfdO`), eleven_v4, sped up 1.06×.
- **Template:** copy `gita-reels/ep02-desire-to-peace/build.py` into the new episode folder, change `SHOTS`
  (image, cue phrase, focal x/y) and `TITLES`, then run `python3 build.py`. It renders, mixes and makes a contact sheet.

## 3. Background music: the EP02 lock

Track: `gita-reels/music/gita-bansuri-89s.mp3` (ElevenLabs Music, made at mp's request).
Mix it **exactly** like EP02. mp approved this, and the same settings are in `build.py`:

| Setting | Value |
|---|---|
| Starts | reel 0:00, track 0:00 (under the very first word) |
| Fade in | 1.5 s |
| Level | volume 0.16 (≈ −16 dB) under a −16 LUFS voice; no ducking |
| Loop | yes (`-stream_loop -1`); the track is 89.5 s |
| Fade out | 2.5 s at the end of the reel |

**How it plays, and how the script should fit it.** The track changes tone by itself, so write and time the
script around it instead of moving the music:

| Track time | What the music does | What the script should be doing |
|---|---|---|
| 0:00–0:27 | soft, sparse flute and pad: quiet, a little uneasy | hook + the problem / struggle |
| 0:28–0:36 | **flute swell**, building to the peak at 0:36 | the question → **turning point**; Krishna appears here (EP02: Krishna in the doorway at 0:38) |
| 0:37–1:24 | full, warm, sustained | the answer: stages, practices, the Gita verse |
| 1:25–1:29 | the track breathes out to near-silence | the memorable line (spoken almost alone, which lands hard) |
| 1:29→ | the loop restarts softly | the call to action / comment ask |

So for a ~90–100 s Gita reel, aim the turning point at **0:30–0:38** and the closing line at about **1:25**.
For a shorter reel (~60 s), still put the turn at 0:28–0:36. The fade-out covers the end.

For problem → solution reels whose turn can't land at 0:28–0:36, use the reel-music skill's **Style 2 switch**
(a tense bed, then the bansuri starting at track 0:28 on the solution line). On a finished reel, apply the
music with `reel-music-kit/bgmusic.py`, using the `ep02-lock` values from `reel-music-kit/moods.json`.

## 4. The "Gita Messages" series cast (LOCKED: approved by mp on 2026-12-04)
mp approved EP04 "How to Deal With Toxic People": "i like the image of me… music is good too". Keep these exactly
for every Gita-message reel:
- **Minesh** = `gita-reels/characters/minesh-sheet.jpg` (the man; young, athletic, smooth skin, no wrinkles, all-black hair)
- **Meera** = `gita-reels/characters/meera-sheet.jpg` (the woman; kind friend, never the villain)
- **Krishna** = `gita-reels/characters/krishna-master.jpg` (mp's own image; `krishna-sheet.jpg` for extra angles)
- **Music** = `gita-reels/music/gita-bansuri-89s.mp3` as mixed in `ep04-toxic-people/build.py` (track from 0:09, opening 0.45 → 0.16 by 0:20)
- **Prompt lines that worked:** see the scene prompts summarised in `ep04-toxic-people/KIT.md`; refs passed in this order: Minesh sheet, Meera sheet, Krishna master.
- **Look (mp, 2026-12-04, reel #2):** brighter, warmer, glowing and cinematic, like a golden-hour painting. Run
  `gita-reels/grade.sh <episode>` on every episode's stills before `build.py` (originals kept in `assets/scenes-original/`),
  and ask Flow for "luminous golden-hour light, soft bloom and glow, rich warm saturated colours, bright and cinematic".
- **Voice:** mp's own ElevenLabs voice **"MINESH P"** (`7JfnACqG1f4PGHZXBCDz`, eleven_v4) at **1.08×** (`TEMPO`).
- **Editing (mp's `video-editor` playbook, which lives on mp's Mac):** white-circle word bubbles behind the spoken word
  (`CAP_SIZE`/`CAP_Y`/`pill()` in `ep05-happy-alone/build.py`), a ding on Krishna's entrance, the verse and each step (`DINGS`),
  covers in exact gold **#FE9200**, and an `UPLOAD_READY/` folder (MP4 48 kHz, −1.5 dBTP; covers; captions; `UPLOAD.md`).
  Never post until mp says so. Template episode is now `ep05-happy-alone/`.
- **No CTA:** end on the closing line. No "comment Krishna", no "send this to someone" (set `CUT_AT` in build.py, or leave it out of the script).
- **Flow (Google):** if the `flow` MCP server (flow-mcp) is connected, it can make these stills in Google Flow with the same
  sheets as ingredients instead of vidIQ; check `Check my Flow session` first.

For the 30-reel series in `gita-reels/SERIES-30-MESSAGES.md`, mp asked for **himself (Minesh)** as the man,
**Meera** as the woman and an **adult Krishna**, in this same painterly style. Attach these sheets instead of Aarav's:
`gita-reels/characters/minesh-sheet.jpg` (mp's approved v3: youthful, athletic, smooth skin with **no wrinkles**,
all-black hair, never grey; say "smooth youthful skin, no wrinkles" in every prompt and spell out non-smiling expressions),
`meera-sheet.jpg`, and for Krishna **mp's own image `krishna-master.jpg`** (pass it as the reference and say "Krishna
exactly as in the reference image"; `krishna-sheet.jpg` gives extra angles). Older sheets (`minesh-sheet-v1-old`,
`krishna-adult-sheet`) are retired. Messages: use @hinduismlessons' own top messages in the series list, in our own words.
Template episode: `gita-reels/ep04-toxic-people/` (build.py with
`MUSIC_START = 9` so the bansuri swell lands on a turn at ~0:19, and a lifted opening for phone speakers; `make_cover.py`).
Krishna's casting rules above still apply.
