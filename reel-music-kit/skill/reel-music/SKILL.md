---
name: reel-music
description: Add background music to a finished reel automatically from its captions, locally on the Mac mini, with bgmusic.py and FFmpeg. Reads what the reel says (problem, turn, answer, call to action), picks and cuts the beds, switches music on the turn word, adds a riser, sets phone-audible levels, previews before export, and drafts an ElevenLabs Music prompt for a brand-new track. Music only; the reel's video, captions, framing and length are never changed. Use when the user wants music added, swapped, cut, timed or re-levelled on an edited reel, or a new track brief.
---

# Reel background music (local, reviewable)

All work goes through `bgmusic.py` in the `reel-music-kit` folder.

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

1. **Stay inside `reel-music-kit/`.** Plans, prompts and exports go in
   `reel-music-kit/projects/<episode>/`. Reading the reel from elsewhere is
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
6. **Show the inputs, then a preview, then export.** mp checks everything here
   first: paste the plan JSON, the input files (and how any was made), the style
   picked and why, and a time table of what they'll hear. Then render a
   **preview** to the scratch folder with the same plan and send it. Run the
   real export only after mp says "go" for that plan hash. A trial reel gets
   previews only, never an export.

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

## Loudness: judge it on phone speakers (learned on EP02, 2026-12-01)

A bed can measure fine and still be **inaudible on a phone**. The Fire to Ocean
opening is deep sub-bass; at the same setting as the bansuri it was "non
existent", and raising the volume twice didn't help, because phone speakers
play almost nothing below ~200 Hz.

- `review` now measures every bed in the **phone-speaker band** (above 200 Hz)
  against the reel's voice, and prints a `Loudness` block: each bed's level,
  how many LU it sits under the voice, and its first 5 s.
- **Target: about 10 LU under the voice** for story and explainer reels (mp's
  EP02 v4 level), 16 for talking heads, 4 for montages (`moods.json` →
  `styles` → `below_voice_lu`).
- **Use `"volume_db": "auto"`** on `music` and `switch`. The tool sets each gain
  to hit the target, so two beds sound equally loud across a switch. Tracks
  are mastered at very different levels (Fire to Ocean is ~9 dB quieter than
  the bansuri), so one number for both is wrong.
- **Never answer "I can't hear it" by only raising volume_db.** Read the
  `Loudness` block first:
  - *"opening is weak on phone speakers … mostly sub-bass"*: the start of that
    part of the track has nothing a phone can play. Move `track_start` to where
    the audible part begins, or **edit the track**: keep only its audible part
    as `music.sections` in the plan (rising waves, seams on caption lines).
    `auto` does this by itself; no edited audio file is needed.
  - *"hard to hear" / "may cover the words"*: use `"auto"` or move volume_db.
  - *"level jumps at the switch"*: set both beds to `"auto"`.
- After any level change, render a **music-only check** with
  `bgmusic.py preview <plan> --music-only` (levels still come from the real voice) and measure
  the bed around the opening, every seam, the riser and the switch.
- EP02 example: `auto` cut Fire to Ocean to `"sections": [[23.1, 43], [22.97, 43]]`, two rising
  waves with the seam on "Stage two: the chase", audible from the first second. Its first 20 s are
  sub-bass and vanish on phones.

## Everything is editable per reel

All of these live in the plan JSON, so each reel can be tuned (then re-reviewed, which gives a new hash):

| Want to change | Field |
|---|---|
| When the music starts / stops in the reel | `music.at`, `music.until` (house style: `at` 0) |
| Which part of the track plays | `music.track_start`, `music.track_end` (that section loops), or `music.sections` (cuts stitched as rising waves; `auto` sets these) |
| How loud each bed is | `music.volume_db`, `switch.volume_db`: `"auto"` (about 10 LU under the voice on phone speakers), or a fixed dB |
| Fades | `music.fade_in` (≤ 1.5), `music.fade_out`, `switch.crossfade` |
| Where the solution music comes in | `switch.at` (first word of the solution line), `switch.track_start` (bansuri: 28) |
| Dip under the voice | `music.duck`: `false`, `light`, `medium`, `strong` |
| A lift into the turn | `riser`: `end` (turn time), `length`, `volume_db` (`"auto"`), optional `file` |
| The reel's own audio level | `reel_volume_db` |

The total length is always the reel's length; the music is trimmed, looped and faded to fit it.

## Workflow (automatic first)

1. `python3 bgmusic.py doctor`. If something fails, give the fix (`brew install ffmpeg`) and stop.
2. **Read the reel:** `python3 bgmusic.py analyze --reel <reel> --captions <captions.srt> --theme gita --style story`
   - It tags every caption line (hook, problem, question, turn, teaching, verse, cta), finds the
     reel's shape (problem → solution, or calm), the **turn word** and its time, the call-to-action
     start, and the moods before and after the turn. Word-timing JSON (an ElevenLabs alignment)
     also works: `--captions words.json --tempo 1.06` if the voice was sped up afterwards.
   - **Read the captions yourself as well** and check the turn. The lexicon (`moods.json` →
     `meaning`) is simple keyword matching: if it picked the wrong moment, say so and fix the plan.
     If the user's message about the reel disagrees, the user wins.
3. **Build the plan:** `python3 bgmusic.py auto <reel> --captions <srt> -o projects/<ep>/music.json --name <ep>-music --dry-run`
   It decides, and explains each decision:
   - **Problem → solution:** tension bed from 0:00 (house style), **switch** to the solution bed on the
     turn word, with the solution bed's `swell_at` so its swell lands on the turn (Style 2).
   - **Cut:** the tension bed is cut to its phone-audible part (`music.sections`), as rising waves
     with seams on caption lines (e.g. "Stage two"), so the opening is never sub-bass silence.
   - **Riser:** a 3 s synthesized riser (original, no licence) peaking on the turn word. `--no-riser` to skip.
   - **Levels:** every `volume_db` is `"auto"`: about 10 LU under the voice on phone speakers.
   - **Calm reel:** one steady bed from the first frame (house style), no switch, no riser.
4. **Show mp the inputs:** the plan JSON, the decisions list, the turn line and time, and a time
   table of what they'll hear. Then `python3 bgmusic.py review projects/<ep>/music.json` and fix any
   warning.
5. **Preview:** `python3 bgmusic.py preview projects/<ep>/music.json` (asks first; writes
   `exports/previews/<name>-PREVIEW-<hash>.mp4`, never the export). Check the bed alone with
   `--music-only` around the opening, every seam, the riser and the switch. Send the preview.
6. **Adjust by ear** with mp: move `switch.at`, change a cut in `music.sections`, `riser.length`,
   `--no-riser`, a different library track, or a fixed `volume_db`. Re-review and re-preview after
   every change, with the new plan hash.
7. **Export only on mp's "go"** for that hash:
   `python3 bgmusic.py export projects/<ep>/music.json --expect-hash <hash>` (it asks before writing
   and before any overwrite). **Trial reels: previews only, never export.**
8. After export, `bgmusic.py probe` the output and report duration and audio. Never post or upload.

## A brand-new track (ElevenLabs Music)

`analyze` also prints a **prompt timed to this reel** (length, BPM, the tension section, a 3 s swell
ending exactly on the turn, the answer's mood and instruments from the theme palette, the outro at
the call to action) and a **section plan** (`positive_global_styles`, `sections[].duration_ms`, …)
for ElevenLabs Music's composition-plan mode. Save it with `--save-prompt projects/<ep>/elevenlabs.txt`.
Hand it to mp; they generate it themselves (this skill never calls ElevenLabs). When the new track
comes back, add it to `moods.json` → `library` with its `role`, `swell_at` (where its own swell
starts), `tense_until` (tension tracks), its source and date, and run `auto` again.

## Manual adjustments (when auto isn't right)

`init` drafts a single-bed plan; every field is editable by hand. See `README.md` → "Music plan
reference" for `sections`, `section_crossfade`, `switch`, `riser` and `"auto"` levels.
