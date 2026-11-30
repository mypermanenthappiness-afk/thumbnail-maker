---
name: reel-editor
description: Edit short reels locally on the Mac mini with reeledit.py and FFmpeg. Plans edits as reviewable JSON, recommends music moods, drafts ElevenLabs Music prompts, and exports 9:16 and 16:9 MP4s only after the user confirms. Use when the user asks to cut, assemble, reframe, caption, add music to, or export a reel or Short from local clips.
---

# Reel editor (local, reviewable)

All work goes through `reeledit.py` in the `aivideoeditor` folder. It is the
only tool this skill uses.

## Hard rules

1. **Stay inside `aivideoeditor/`.** Plans, prompts and exports go in
   `aivideoeditor/projects/<episode>/`. Reading source clips elsewhere is fine.
   Writing, moving or deleting anything outside the folder needs the user's
   explicit approval first, every time.
2. **No browser automation and no account connectors.** Do not open a browser,
   call ElevenLabs, YouTube, Instagram or any other service, or upload anything.
   ElevenLabs prompts are text drafts for the user to paste.
3. **Never answer a confirmation for the user.** `reeledit.py` asks `[y/N]`
   before every export and again before any overwrite. Do not pipe `yes`,
   do not feed `y` on stdin, do not edit the code to skip prompts. Show the
   command and let the user run it, or run it in a terminal they can answer.
4. **Dry-run first.** Before any real write, run the same command with
   `--dry-run` and show the user what would happen.
5. **The JSON plan is the source of truth.** Make every edit in the plan file,
   so the user can read and diff it. Never edit video by hand-written FFmpeg
   commands outside the plan.

## Workflow

1. `python3 reeledit.py doctor`: confirm Python, FFmpeg and FFprobe. If
   something fails, tell the user the fix (`brew install ffmpeg`) and stop.
2. `python3 reeledit.py probe <clips...>`: learn durations, sizes and audio.
3. Draft the plan:
   `python3 reeledit.py init <clips...> -o projects/<ep>/edit.json --name <ep> --theme gita --style story --dry-run`,
   show it, then run without `--dry-run` (the user confirms the write).
4. Edit `in`/`out` points, order, `crop_x`, framing, captions and music in the
   JSON. Explain each change in one line.
5. `python3 reeledit.py review projects/<ep>/edit.json`: show the timeline,
   warnings and the plan hash. Ask the user to approve the plan as shown.
6. Music:
   - `python3 reeledit.py music suggest --plan projects/<ep>/edit.json`
   - For Gita story reels, the default bed is the bansuri track listed in
     `moods.json`. Talking-head reels get a quieter bed (about -24 dB).
   - If a new track is needed:
     `python3 reeledit.py music prompt --plan ... --sections hook,conflict,turn,resolve`
     and hand the draft to the user. They generate it in ElevenLabs themselves.
     Remind them to record the track's source in the episode's KIT.md.
7. `python3 reeledit.py export projects/<ep>/edit.json --format both --dry-run --expect-hash <hash>`
   Show the commands and output paths.
8. Tell the user to run the same command without `--dry-run`. It asks before
   each format and before any overwrite. `--expect-hash` stops the export if
   the plan changed after they approved it.
9. After export, `reeledit.py probe` the outputs and report size, duration and
   audio. Do not post or upload them.

## Plan fields

See `README.md` ("Edit plan reference") for every field. Key ones: `clips[]`
with `source`, `in`, `out`, `label`, `crop_x`/`crop_y` (0 to 1),
`framing_9x16`/`framing_16x9` (`crop`, `blur-pad`, `fit`), `volume_db`,
`mute`; `music` with `file`, `volume_db`, `start`, `fade_in`, `fade_out`,
`duck`; `captions` with `srt`, `burn`, `font`, `font_size`, `margin_v`.
