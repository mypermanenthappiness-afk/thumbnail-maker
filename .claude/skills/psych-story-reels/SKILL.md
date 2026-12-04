---
name: psych-story-reels
description: Make animated psychology / relationship / self-help shorts in the "quiet psychology" TikTok look - a letterboxed 16:9 scene in a black 9:16 frame, a white title pill on top, bold ALL-CAPS captions with one yellow word, moody navy rooms with warm lamps and red bokeh, glowing gold threads between people, floating psychology icons, thought bubbles, phone mock-ups and warp-zoom transitions - starring mp as the man (Minesh, painted from his real face) and Meera as the woman. Default look: human-like painterly stills of the two locked character sheets, animated in code (push-in zooms, pans, overlays, captions; headless Chrome + ffmpeg). A free flat-cartoon puppet mode also exists. Use whenever mp wants a psychology/attraction/relationship/mindset reel, "signs that...", "why you can't stop...", a story-explainer with a boy and a girl, "the quietdominance style", animated Minesh and Meera, or a faceless animated short in this look.
---

# Psych Story Reels (Minesh + Meera)

mp liked the editing of @quietdominance5 (TikTok psychology shorts) and asked for the same **style of
editing and animation** with **himself (Minesh) as the man** and **Meera** (from the Krishna-reel character
sheet) as the woman. This skill makes original reels in that format: never copy that channel's scripts,
titles or shots; take the format only.

`KIT` = `psych-reels-kit/` at the root of the thumbnail-maker repo (or the `kit/` folder next to this file
in the uploaded copy). Everything below runs from `KIT`. Needs Node 18+, Playwright with Chromium
(`npm i -g playwright && npx playwright install chromium` on a new Mac), ffmpeg, Python 3 + numpy + Pillow.

## 1. The look (what makes it this style)
Measured from three of the channel's reels (Dec 2026):
- **Frame:** black 1080x1920. The scene is a **16:9 panel** (1080x608 at y=650). Above it a **white rounded pill**
  with the title in black semibold sans (stays the whole reel). Below it the **captions**: heavy ALL-CAPS white
  sans with a black outline, 1-3 words at a time, **exactly one word yellow** (#FFE600) = the word being said.
- **Art:** flat 2D cut-out characters, thin dark outlines, flat fills + one soft shade, simple faces that blink.
  Moody night palette: navy/charcoal #0D1117-#212C36, warm lamp gold #FFCE54, coral/rose for her, red bokeh
  floating everywhere, gold glow for "connection".
- **Motion:** every shot slowly pushes in (about 5-8 %); characters breathe and blink; poses switch on cuts
  (not walk cycles); threads draw themselves; icons pop in one by one and bob.
- **Edit:** a cut every **2.5-3.5 s** on the narration's clauses. Hard cuts inside a point, **warp-zoom**
  (zoom blur + RGB split + whoosh) on topic shifts. Soft pop on icons, whoosh on warps.
- **Sound:** calm, deep, measured male narration (~130-145 wpm); low lo-fi / ambient bed under it.
- **Script shape:** hook that names a feeling the viewer has (0-3 s) → what's really going on → 2-3 points or
  the mechanism → the turn (awareness / control) → calm resolving last line. 30-90 s.

## 2. The cast (LOCKED: approved by mp on 2026-12-03)
- **Minesh** = mp himself. Master sheet: `KIT/characters/minesh/painted/sheet.jpg` (painted from his real face).
  Thick **all-black** hair swept back (mp rejected grey temples: never add grey), slim face, warm medium-brown
  skin, around 40, black open-collar short-sleeve shirt, charcoal trousers, black loafers. His face must stay
  identical to the sheet: that is mp's real face. He is the viewer's stand-in: the one who overthinks, chases,
  burns, learns, walks into the light. Approved scenes: `painted/fire.jpg`, `painted/chase.jpg`.
- **Meera**. Master sheet: `KIT/characters/meera/painted/sheet.jpg`. Early-mid 20s, long black braid over the
  right shoulder, small bindi, silver jhumkas, mustard kurta with white block print, light denim jacket, cream
  trousers, white sneakers, canvas tote. Scene: `painted/window-phone.jpg`. She is the person on his mind;
  keep her kind and dignified (never mocked, never sexualised).
- Prompts, references and the generation steps: `KIT/characters/CHARACTERS.md`. The old flat puppets
  (`"who": "minesh"|"meera"` in code) stay for a free, no-credit version only; mp found them too cartoonish.

## 3. Workflow
1. **Intake (one message, defaults filled):** topic or "give me 3 ideas", length (default 35-45 s),
   voice: **mp's own recording** (best; he reads the script after seeing it) · an ElevenLabs / other TTS file ·
   captions-only preview; music (default `gita-reels/music/talking-head-lofi-dharma-115s.mp3` from 70 s);
   end line / handle.
2. **Plan, shown in chat, then wait** (mp's standing rule: inputs first, then a preview, export only on "go"):
   title · the narration one line per cut · the shot list (set, who, pose, mood, effect, the word it lands on) ·
   voice + music choice. Run the script through the `story-loop` skill if mp wants it tightened.
3. **Build** `KIT/projects/<name>/project.json` (start from `projects/demo-cant-stop-thinking/`).
4. **Timing:** `python3 tools/timing.py projects/<name>` (finds `voice.*` in the project or `--audio file`;
   uses faster-whisper/whisper if installed, otherwise estimates; with no voice it estimates at `wpm`).
5. **Check + QA:** `node tools/capture.mjs projects/<name> check` (must say CHECK OK; split any shot it flags
   as long) → `node tools/capture.mjs projects/<name> sheet review/sheet.jpg 0.5 8` and LOOK at every frame
   (section 6) → fix → repeat. Single frames: `frames review/f "3.2,7.5"`.
6. **Sound + preview:** `node tools/capture.mjs projects/<name> cues` → `python3 tools/mix.py projects/<name>`
   → `node tools/capture.mjs projects/<name> video projects/<name>/renders/preview.mp4` (≈45 s per 30 s of
   reel). Send the preview. Final export only after mp says go; trial reels get previews only.
7. **Deliver:** the MP4, a cover frame, a title, caption and 3-5 hashtags (`instagram-agent:ig-caption`).

## 4. project.json
```json
{ "title": "Why Your Mind Keeps Going Back To Them", "fps": 30, "wpm": 140,
  "music": "../../../gita-reels/music/talking-head-lofi-dharma-115s.mp3", "musicStart": 70,
  "lines": ["One line per cut, as it is spoken.", "..."],
  "shots": [ { "line": 0, "set": "bedroom", "trans": "cut", "cam": {"from":1.0,"to":1.08,"focus":[900,600]},
               "cast": [ {"who":"minesh","pose":"sit-phone","mood":"worried","x":820,"y":930,"s":1} ],
               "fx":   [ {"type":"bubble","of":"minesh","show":"meera","at":0.5} ] } ] }
```
- **Scene space** is 1920x1080; `y` is where the feet touch the floor (most sets: 930-960). `s` = scale (1 ≈ 600 px tall).
- A shot starts on its `line` (or on `"word": "some words"` inside that line, to cut mid-sentence). It runs until the next shot.
- **Times** in `at`, `enterAt`, `exitAt`: a number = seconds into the shot, or a word/phrase from the shot's line (`"chasing"`, `"word@3"` for another line).
- Optional top-level: `handle`, `titleSize`, `captionSize`, `captionY`, `captions:false`, `musicVol`, `sfxGain`, `tail`, `fadeOut`, `voice`.

**Sets:** `bedroom` (bed, window+moon, floor lamp; seat `x≈980`) · `cafe` (night window bokeh, pendant lamps,
table drawn in front: sit people at `y≈960` behind it) · `street` (city night, streetlights) · `doorway` (dark room,
glowing door: someone leaving / the way out) · `lounge` (spotlights, sofa) · `void` (dark mist + floor ring: concept
shots; `setOpts.mistA/mistB` colours) · `dawn` (sunrise path: endings). Or `"plate": "assets/bg.jpg"` for any 16:9 image.
**Split screen:** `"split": [ {"set":"bedroom","cast":[...]}, {"set":"bedroom","cast":[...]} ]` (two rooms, one divider).

**Poses:** `stand` `pockets` `phone` `chest` (hand on heart) `think` (hand to chin) `wave` `point` `shrug` `hug`
`walk` · seated: `sit` `sit-phone` `sit-sad` `sit-head` (head in hands) `sit-think` `sit-cup`.
**Moods:** `neutral` `smile` `happy` `sad` `worried` `think` `surprised` `calm` `shy`.
**Cast options:** `flip` (mirror), `turn` (-1..1 face turn), `back` (seen from behind), `enter: left|right|fade|pop`,
`exit: left|right|fade` + `exitAt`, `poseAt: ["word","pose2"]`, `moodAt: ["word","mood2"]`, `move: [x2, secs]`,
`moveY: [y2, secs]` + `shrink` (walk into the distance), `silhouette`, `ghost: 0.4`, `talk`, `sprite` + `h` (image cut-out).

**Effects (`fx`):** anchors are `"minesh.head|top|heart|chest|hand|feet"` or `[x,y]`.
- `thread` `from`/`to`, `dur`, `sag`, `snap` (flash where it breaks), `out` (fade) — the invisible connection
- `icons` `items` (heart eye lock flame brain chat shield bell star loop user door phone mask magnet check x),
  `around`, `layout: arc|row|ring`, `r`, `size`, `step` — psychology glyphs that pop in one by one
- `bubble` `of`, `show: "meera"|"minesh"` or `icon`, `dx`, `dy`, `r` — thought bubble with a portrait
- `phone` `ui: chats|viewers|share|dm`, `rows: [{who,name,text,hi,badge}]`, `msgs: [{me,text,at}]`, `typing`,
  `side: left|right|center`, `scale` (default 1.3), `tap`, `tapAt` — phone mock-up that slides up (screen space, not zoomed)
- `rings` `around`, `r`, `n`, `break` (seconds until the loop shatters) — the mental loop
- `aura` `around`, `color`, `r`, `a` · `hearts` `around`, `n` · `arrow` `from`, `to`, `bend` · `label` `text` (e.g. "1. BODY LANGUAGE")
- any effect: `until` (seconds it stays).
**Transitions (`trans`):** `cut` (default; soft tick), `warp` (topic change; whoosh), `fade`, `flash`.
**Camera (`cam`):** `from`, `to` (zoom), `focus` [x,y], `pan` (px), `shake`. Close-up = `from 1.4+` with focus on the face.

## 5. Painted mode (the default look)
mp wants the characters human-like, like the EP02 fire/chasing scenes, not cartoons.
0. **Start from the free library: `KIT/library/` (index in `library/LIBRARY.md`).** 12 transparent poses of
   Minesh, 12 of Meera, 8 empty painted rooms. Compose them in code (plate + sprites + effects): a whole reel
   costs **no credits**. Example: `projects/library-test/`. Generate only what the library lacks, and add it there.
1. **Shot list first** (as in §3), then one painted still per shot, made from the locked sheets as reference
   images (prompt template + steps in `CHARACTERS.md`). Tell mp the most it can cost before generating
   (vidIQ: ≤22 credits an image; send all shots of a reel in one call so they come out consistent).
2. **Letterbox format (quietdominance look):** ask for **16:9** stills and put each in its shot as
   `"plate": "assets/s03.jpg"`, with an empty `cast` or no `cast`. The engine already gives every plate a slow
   push-in (`cam from/to/focus/pan`), and every effect still works on top: `thread` and `rings` between
   `[x,y]` points on the painting, `icons`, `bubble`, `phone`, `label`, warps, captions, title pill, sound.
3. **Full-screen 9:16 format (EP02 look):** the same stills at 9:16, edited by `gita-reels/ep02-desire-to-peace/build.py`
   style (Ken Burns 1.00↔1.15 toward a focal point, 0.35 s crossfades, word captions) via `mp-video-editing-style`.
4. **Real motion (optional, costs more):** any still can be turned into a 5-10 s clip with an image-to-video model
   (vidIQ `vidiq_generate_video`, Higgsfield Kling/Veo): fire swirling, hair moving, him reaching. Use it for the
   hook and 1-2 key beats, keep the rest as zooming stills. Always quote the price and ask first.
5. Cut-out sprites still work: `python3 tools/cutout.py in.png assets/minesh/<pose>.png --crop` on a plain
   background image, then cast `{"sprite":"assets/minesh/phone.png","x":820,"y":930,"h":600}`.

## 6. QA: never show a frame you haven't looked at
For every frame of the sheet: Does the picture match the words at that moment (it changes just before its
line, reveals land on their word)? One yellow word, spelled right, readable? Nothing important behind the
title pill or off the panel edge (icons near the top!)? Arms and props make sense (phone in both hands,
hand really on the chest)? Threads start/end on the right person? No shot over ~4 s without a new beat?
The voice clearly above the music; effects soft. Fix, re-render the sheet, re-check, and tell mp what you fixed.

## Never
Copy another creator's script, title or frames · put Krishna or any deity in these romance/psychology reels
(that look belongs to `gita-broll`) · mock or sexualise Meera · export before mp's go · spend credits without asking.
