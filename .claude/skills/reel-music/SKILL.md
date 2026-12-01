---
name: reel-music
description: Add background music to a finished reel automatically from its captions, locally on the Mac mini, with bgmusic.py and FFmpeg. Reads what the reel says (problem, turn, answer, call to action), picks and cuts the beds, switches music on the turn word, adds a riser, sets phone-audible levels, previews before export, and drafts an ElevenLabs Music prompt for a brand-new track. Music only; the reel's video, captions, framing and length are never changed. Use when the user wants music added, swapped, cut, timed or re-levelled on an edited reel, or a new track brief.
---

# Reel background music (project entry point)

The full skill lives in **`aivideoeditor/skill/reel-music/SKILL.md`**. Read that file now and
follow it exactly. It is the single source of truth: the house style, Style 2 switch, phone-speaker
loudness, the automatic workflow (`analyze`, `auto`, `preview`) and the ElevenLabs brief.

Run every command from the `aivideoeditor/` folder (`cd aivideoeditor` first), e.g.
`python3 bgmusic.py doctor`, then `python3 bgmusic.py analyze --reel <reel> --captions <captions.srt>`.

Never skip these, even before you've read the full skill:
- **Music only.** Never change the reel's picture, captions, framing or length.
- **Show the inputs, then a preview, then export** only on mp's "go" for that plan hash.
  Trial reels get previews only.
- Never answer a `[y/N]` confirmation for the user; no browser automation, no account connectors;
  ElevenLabs prompts are text for mp to paste.
- Write only inside `aivideoeditor/` unless mp approves.
