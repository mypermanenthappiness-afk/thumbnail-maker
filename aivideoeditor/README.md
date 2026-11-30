# aivideoeditor

A local, reviewable reel editor for the Mac mini. `reeledit.py` turns source
clips into 9:16 and 16:9 MP4s with FFmpeg. Every edit lives in a JSON plan you
can read and diff, and nothing is written until you confirm it.

- **Local only.** No network calls, no browser automation, no account connectors.
- **Reviewable.** Edits live in `edit.json`; `review` prints the timeline, the warnings and a plan hash.
- **Safe writes.** Every write supports `--dry-run`. Each export asks `[y/N]`,
  an existing file needs a second confirmation before it is overwritten, and
  writing outside this folder needs its own yes. FFmpeg runs with `-n` and
  renders to a `.partial.mp4` file first, so a failed render never replaces a
  good file.
- **Music help.** Recommends a mood from the theme, style and clip labels,
  then drafts an ElevenLabs Music prompt for you to paste yourself.

## Setup on the Mac mini

```sh
brew install ffmpeg python@3.12           # skip what you already have
cd /path/to/thumbnail-maker/aivideoeditor
python3 reeledit.py doctor
```

`doctor` finds Python, `ffmpeg` and `ffprobe` (on PATH, `/opt/homebrew/bin` or
`/usr/local/bin`), checks their versions (Python 3.10+ and FFmpeg 6.0+), and
checks for the filters and encoders the tool uses. `h264_videotoolbox` (Apple
hardware encoding) is optional.

The tool itself uses only the standard library, so there's nothing to
`pip install` (see `requirements.txt`). To run the tests:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt   # pinned versions
.venv/bin/python -m pytest tests -q
```

The tests build tiny synthetic clips in a temp directory and write nothing else.

### Optional: use it as a Claude Code skill

`skill/reel-editor/SKILL.md` tells Claude how to drive the tool: dry-run first,
let you answer every confirmation, stay inside this folder, and never use
connectors or a browser. Installing it means writing outside this folder, so
it's your call. To use it:

```sh
mkdir -p ~/.claude/skills
ln -s "$PWD/skill/reel-editor" ~/.claude/skills/reel-editor
```

## Workflow

```sh
# 1. Look at the sources
python3 reeledit.py probe ~/Movies/ep03/*.mp4

# 2. Draft a plan (preview with --dry-run, then write; it asks first)
python3 reeledit.py init ~/Movies/ep03/*.mp4 -o projects/ep03/edit.json \
        --name ep03-anger --theme gita --style story --dry-run
python3 reeledit.py init ~/Movies/ep03/*.mp4 -o projects/ep03/edit.json \
        --name ep03-anger --theme gita --style story

# 3. Edit projects/ep03/edit.json, then review it
python3 reeledit.py review projects/ep03/edit.json          # readable timeline + hash
python3 reeledit.py review projects/ep03/edit.json --json   # the same as JSON
python3 reeledit.py review projects/ep03/edit.json --write  # saves edit.review.json (asks first)

# 4. Music
python3 reeledit.py music suggest --plan projects/ep03/edit.json
python3 reeledit.py music prompt  --plan projects/ep03/edit.json \
        --sections hook,conflict,krishna,resolve --save projects/ep03/music-prompt.txt

# 5. Export: dry-run, then the real thing
python3 reeledit.py export projects/ep03/edit.json --format both --dry-run
python3 reeledit.py export projects/ep03/edit.json --format both --expect-hash <hash from review>
```

`--format` is `plan` (the plan's `formats` list, the default), `9x16`, `16x9`
or `both`. `--expect-hash` refuses to export if the plan changed after you
reviewed it. Exports go to `<output_dir>/<name>_9x16.mp4` and `<name>_16x9.mp4`,
next to the plan.

Exit codes: `0` ok, `1` doctor found a problem, `2` the plan is invalid,
`3` you said no at a confirmation.

## What an export does

| Step | Detail |
|---|---|
| Trim | Each clip from `in` to `out` (seconds); 30 fps by default |
| Reframe | 9:16 = 1080×1920, 16:9 = 1920×1080. `crop` fills the frame (aim with `crop_x`/`crop_y`), `blur-pad` fits the shot over a blurred copy of itself, `fit` adds black bars. Default: `crop` when the clip's orientation matches the export, `blur-pad` when it doesn't |
| Audio | Clips without audio get silence. Music loops if it's short, fades in and out, and ducks under speech (sidechain) unless `duck` is false |
| Captions | An SRT burned in with libass, white bold with an outline, bottom-centre. In 9:16 it sits clear of the Reels/Shorts buttons |
| Loudness | Normalised to −14 LUFS, true peak −1.5 dBTP |
| Encode | H.264 High, CRF 18 (`libx264`) or `h264_videotoolbox`; AAC 192k at 48 kHz; `+faststart` |

## Edit plan reference

`examples/edit.example.json` is a complete example. Paths are relative to the plan file.

| Field | Meaning |
|---|---|
| `version` | Always `1` |
| `name` | Output base name (letters, digits, `.`, `-`, `_`) |
| `theme` | `gita`, `tao`, `buddhism` or `general` (used for music suggestions) |
| `style` | `story`, `talking-head`, `explainer`, `montage` |
| `formats` | Any of `["9x16", "16x9"]` |
| `fps` | 24, 25, 30, 50 or 60 |
| `output_dir` | Default `exports` |
| `encoder` | `libx264` (default) or `h264_videotoolbox`; `crf` and `preset` apply to libx264 |
| `clips[].source` / `in` / `out` | File, start and end in seconds. If `out` is omitted, the clip runs to the end of the source |
| `clips[].label`, `note` | Free text; also feeds the music-mood suggestions |
| `clips[].crop_x`, `crop_y` | 0 to 1; where to aim the crop (0.5 = centre) |
| `clips[].framing_9x16`, `framing_16x9` | `crop`, `blur-pad` or `fit` |
| `clips[].volume_db`, `mute` | Clip audio gain; `mute: true` uses silence instead |
| `music.file`, `volume_db`, `start`, `fade_in`, `fade_out`, `duck` | Background bed. `start` is the offset into the track |
| `captions.srt`, `burn`, `font`, `font_size`, `margin_v` | Burned-in subtitles. Size and margin are in libass units on a 288-line canvas |

`review` blocks: missing files, `out` past the end of a source, `out` before
`in`, bad values. It warns about: clips with no audio, reels longer than
90 s or 3 min, heavy cross-orientation crops, low-resolution sources, and
music louder than −6 dB.

## Music moods and ElevenLabs prompts

`moods.json` holds the rules, and you can edit it:

- **themes:** preferred moods and an instrument palette for Gita, Tao, Buddhism and general.
- **styles:** mix level per style. Story −16 dB, talking-head −24 dB, explainer −22 dB, montage −10 dB.
- **moods:** description, instruments, BPM range and trigger keywords.
- **library:** your own tracks. It starts with the bansuri bed
  (`gita-reels/ep01-lust-vs-love/assets/audio/music-bansuri-89s.mp3`), the
  default for Gita story reels. Add your Tao and Buddhism tracks here once
  they're in the repo.

`music prompt` writes an instrumental prompt that matches the reel's length,
with a BPM, instruments, a timed arc (from `--sections`), "no vocals", room
for speech on talking-head reels, and "original composition". It's only text:
paste it into ElevenLabs Music yourself. Record each new track's source and
date in the episode's `KIT.md`, and check that your ElevenLabs plan covers
commercial use before you monetise.

## Folder layout

```
aivideoeditor/
  reeledit.py              the CLI (standard library only)
  moods.json               music-mood rules + track library
  requirements.txt         runtime requirements (system FFmpeg; no pip packages)
  requirements-dev.txt     pinned test dependencies
  examples/edit.example.json
  skill/reel-editor/SKILL.md
  tests/test_reeledit.py
  projects/                your plans and exports (git-ignored)
```
