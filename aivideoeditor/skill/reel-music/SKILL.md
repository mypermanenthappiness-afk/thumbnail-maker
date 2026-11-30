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
