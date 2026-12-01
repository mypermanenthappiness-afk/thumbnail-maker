---
name: reel-music
description: Add or adjust background music on a finished reel, locally on the Mac mini, with bgmusic.py and FFmpeg. Music only; the reel's video, captions, framing and length are never changed. Recommends music moods, drafts ElevenLabs Music prompts, and exports only after the user confirms. Use when the user wants background music added, swapped, moved, faded or ducked on a reel that is already edited.
---

# Reel background music (local, reviewable)

All work goes through `bgmusic.py` in the `aivideoeditor` folder.

## Scope: music only

- This skill edits **background music only**. It never touches the reel's
  picture, burned-in captions, subtitle tracks, framing, aspect ratio, cuts,
  speed or length. `bgmusic.py` stream-copies the video and rejects plans
  with `clips`, `captions`, `formats`, `crop` or `framing`.
- If the user wants the reel itself changed (cuts, captions, reframing, 9:16
  or 16:9 versions), say that the editing skill handles it, and stop.
- The reel's own audio stays at its original level unless the user asks for
  a `reel_volume_db` change.

## Hard rules

1. **Stay inside `aivideoeditor/`.** Plans, prompts and exports go in
   `aivideoeditor/projects/<episode>/`. Reading the reel from elsewhere is
   fine. Writing, moving or deleting anything outside the folder needs the
   user's explicit approval first, every time. Never overwrite the source reel
   (the tool refuses to).
2. **No browser automation and no account connectors.** Do not open a browser,
   call ElevenLabs, YouTube, Instagram or any other service, or upload anything.
   ElevenLabs prompts are text drafts for the user to paste.
3. **Never answer a confirmation for the user.** `bgmusic.py` asks `[y/N]`
   before every export and again before any overwrite. Do not pipe `yes`, do
   not feed `y` on stdin, and do not edit the code to skip prompts.
4. **Dry-run first.** Before any real write, run the same command with
   `--dry-run` and show the user what would happen.
5. **The JSON plan is the source of truth.** Make every music change in the
   plan, so the user can read and diff it.

## House style: how mp likes the music (from the EP02 original mix)

mp approved the original EP02 mix (bansuri bed, made by `gita-reels/ep02-desire-to-peace/build.py`)
and rejected a version where the music came in late and slowly. Start every plan from this:

| Setting | Value | Why |
|---|---|---|
| `at` | `0` | Music starts on the **first frame**, under the hook/intro. Never leave the intro silent. |
| `track_start` | `0` | Start at the top of the track. Only skip ahead if the track opens with near-silence; then pick the first audible second. |
| `fade_in` | `1.5` (max) | A short, gentle fade, so the music is clearly there within the first 2 s. Never a slow build-in. |
| `fade_out` | `2.5` | Soft tail under the last line or call to action. |
| `volume_db` | `-16` (story/explainer), `-24` (talking head) | Bed sits about 12–14 LU under a −16 LUFS voice. |
| `duck` | `false` for story, `light` for talking head | The original mix had no ducking; the bed stays steady. |
| `loop` | `true` | Cover the whole reel; a track shorter than the reel loops instead of leaving the ending silent. |

- **Don't time-shift the music to line up a swell with a story beat.** It delays the music at the start. Line up beats only if mp asks, and only by moving `track_start`, never `at`.
- The default bed for Gita-message reels is `gita-reels/music/gita-bansuri-89s.mp3`. Other tracks are in `moods.json` → `library`.
- `review` warns when a plan breaks this house style. Fix it, or say why mp asked for something different.

## EP02 lock (default for Gita B-roll reels)

mp locked the EP02 music as the standard for Gita-message reels: the bansuri at 0:00, 1.5 s fade in, −16 dB,
no ducking, loop, 2.5 s fade out (`moods.json` → `presets` → `ep02-lock`). The track changes tone by itself:
quiet 0:00–0:27, **flute swell 0:28–0:36**, full and warm 0:37–1:24, breathing out about 1:25. Don't move the music to fit a
reel. Check that the reel's turning point falls in 0:28–0:38, and if it doesn't, use Style 2 below.
Full timeline and the matching script structure: `.claude/skills/gita-broll/SKILL.md`.

## Style 2: tension → solution switch (mp's favourite for problem/solution reels)

mp loved this on *Restless Mind*: the music opens **tense** under the problem, and **changes the
moment the solution starts** (e.g. "Krishna explained this…", "Here's what to do", the Gita answer).
The change in music marks the turn for the viewer.

**When to use which style** (decide from the script, and say which one you picked and why):

| Reel shape | Style |
|---|---|
| Clear problem → solution turn: pain/struggle hook, then Krishna, the verse or the practical steps | **Style 2: switch** |
| Calm throughout: devotional story, ritual explainer, a single steady message | **House style** (one bed) |
| Talking head with a problem → solution turn | Style 2 with both beds at talking-head level (−24 dB), `duck: "light"` |

**How to build it** (in the plan JSON):
- `music`: the **tension bed** under the problem, still in house style: `at: 0`, `fade_in` ≤ 1.5 s, `until: null`.
  Pick a library track with role `tension` (see `moods.json`), or the reel's own tense bed if it already has one.
- `switch`: the **solution bed**: `file`, `at` = the **first word of the solution line** (from the
  transcript or captions), `crossfade` 1.0–1.5 s, `volume_db` (default: same as `music`), `track_start`, `loop`.
  Default solution bed for Gita reels: `gita-reels/music/gita-bansuri-89s.mp3`.
- The tension bed fades out and the solution bed fades in over `crossfade`, ending exactly at `switch.at`,
  so the new music is fully in when the solution line starts. The solution bed runs to the end with `music.fade_out`.

```json
"music":  {"file": "../../../gita-reels/music/ep02-fire-to-ocean-85s.mp3", "at": 0, "track_start": 0,
           "until": null, "volume_db": -16, "fade_in": 1.5, "fade_out": 2.5, "duck": false, "loop": true},
"switch": {"file": "../../../gita-reels/music/gita-bansuri-89s.mp3", "at": 31.5, "crossfade": 1.5,
           "volume_db": -16, "track_start": 28, "loop": true}
```
- **Make the change land:** set `switch.track_start` so the solution bed's swell starts on the switch.
  For the bansuri that's `28` (its flute swell is 0:28–0:36). This is what made *Restless Mind* and
  *Parent Side v3* work. From 0:28 it has 61 s left, which is enough for most solution sections without looping.
- **The opening must stay tense until the switch.** If the tension track turns calm partway through
  (library field `tense_until`; "Fire to Ocean" turns at 0:43), set `music.track_end` to that time so only the
  tense part loops. `review` warns when this is missing.
- `review` prints a `Switch:` line. Check the switch time against the script out loud before approving.
- If the tension section is longer than the tension track, it loops. A tense track with a quiet or
  calm ending section is cut off by the switch anyway, so pick `track_start` inside its tense part.

## Everything is editable per reel

All of these live in the plan JSON, so each reel can be tuned (then re-reviewed, which gives a new hash):

| Want to change | Field |
|---|---|
| When the music starts / stops in the reel | `music.at`, `music.until` (house style: `at` 0) |
| Which part of the track plays | `music.track_start`, `music.track_end` (that section loops) |
| How loud each bed is | `music.volume_db`, `switch.volume_db` (story −16, talking head −24; lower = quieter) |
| Fades | `music.fade_in` (≤ 1.5), `music.fade_out`, `switch.crossfade` |
| Where the solution music comes in | `switch.at` (first word of the solution line), `switch.track_start` (bansuri: 28) |
| Dip under the voice | `music.duck`: `false`, `light`, `medium`, `strong` |
| The reel's own audio level | `reel_volume_db` |

The total length is always the reel's length; the music is trimmed, looped and faded to fit it.

## Workflow

1. `python3 bgmusic.py doctor`: confirm Python, FFmpeg and FFprobe. If
   something fails, give the fix (`brew install ffmpeg`) and stop.
2. `python3 bgmusic.py music suggest --reel <reel> --theme gita --style story --mood "<what happens>"`
   For Gita story reels, the default bed is the bansuri track in
   `moods.json`. Talking-head reels get a quieter bed (about -24 dB).
3. If a new track is needed:
   `python3 bgmusic.py music prompt --reel <reel> --theme ... --sections hook,conflict,turn,resolve`
   Hand the draft to the user to generate in ElevenLabs themselves, and remind
   them to note the track's source in the episode's KIT.md.
4. Draft the plan:
   `python3 bgmusic.py init <reel> -o projects/<ep>/music.json --name <ep>-music --theme gita --style story --dry-run`,
   show it, then run without `--dry-run` (the user confirms the write).
5. Adjust `music.*` in the JSON: `track_start`, `at`, `until`, `volume_db`,
   fades, `duck` (`light`, `medium`, `strong` or `false`) and `loop`. Explain
   each change in one line.
6. `python3 bgmusic.py review projects/<ep>/music.json`: show it, and ask the
   user to approve the plan and its hash.
7. `python3 bgmusic.py export projects/<ep>/music.json --dry-run --expect-hash <hash>`,
   then tell the user to run it without `--dry-run`. It asks before the export
   and before any overwrite.
8. After export, run `bgmusic.py probe` on the output and report its duration
   and audio. Do not post or upload it.
