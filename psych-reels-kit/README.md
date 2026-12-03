# psych-reels-kit

Code-animated psychology / relationship shorts in the "quiet psychology" TikTok look, starring
**Minesh** (mp) and **Meera**. The how-to is the skill: `.claude/skills/psych-story-reels/SKILL.md`
(type `/psych-story-reels` in a Claude Code chat opened on this repo).

```
engine/            index.html + src/ (core timeline, people = puppets, sets, fx, main composer), fonts/ (Inter, OFL)
tools/capture.mjs  check | cues | sheet | frames | video   (headless Chrome via Playwright -> ffmpeg)
tools/timing.py    words.json from mp's voice file (whisper if installed) or an estimate
tools/mix.py       voice + music bed + generated whoosh/pop/shimmer at the cues -> renders/audio.m4a
tools/cutout.py    character image on a plain background -> transparent sprite
characters/        LOCKED painted sheets (minesh/painted, meera/painted), source photos, CHARACTERS.md (prompts + how to generate)
projects/demo-cant-stop-thinking/   a complete 32 s example (captions-only preview, lo-fi bed)
```

Quick start (from this folder):
```
python3 tools/timing.py projects/demo-cant-stop-thinking
node tools/capture.mjs projects/demo-cant-stop-thinking check
node tools/capture.mjs projects/demo-cant-stop-thinking cues
python3 tools/mix.py projects/demo-cant-stop-thinking
node tools/capture.mjs projects/demo-cant-stop-thinking video projects/demo-cant-stop-thinking/renders/preview.mp4
```
