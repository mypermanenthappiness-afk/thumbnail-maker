# aivideoeditor: background music for finished reels

`bgmusic.py` adds background music to a reel that's already edited, and
changes nothing else. Editing the reel itself (cuts, captions, framing, 9:16
or 16:9 versions) is the editing skill's job.

**What stays exactly as it was**
- Picture, burned-in captions, framing, aspect ratio, frame rate and length.
  The video is stream-copied, never re-encoded, so it's bit-identical.
- Subtitle tracks, metadata and chapters (copied).
- The reel's own audio level (unless you set `reel_volume_db`).

**What it changes:** only the audio track. The music bed is mixed under the
reel's own sound, with fades, ducking under speech, and a soft limiter that
only catches peaks the music would push over. The mix is saved as AAC.

**Safety**
- No network calls, no browser automation, no account connectors.
- Every music edit lives in a JSON plan; `review` prints it with a hash.
- Every write supports `--dry-run`.
- The export asks `[y/N]`, an existing file needs a second yes before it's
  overwritten, and writing outside this folder needs its own yes.
- It refuses to overwrite the source reel.
- FFmpeg runs with `-n` and renders to a `.partial` file first, so a failed
  render never replaces a good file.

## Setup on the Mac mini

```sh
brew install ffmpeg python@3.12           # skip what you already have
cd /path/to/thumbnail-maker/aivideoeditor
python3 bgmusic.py doctor
```

`doctor` finds Python, `ffmpeg` and `ffprobe` (on PATH, `/opt/homebrew/bin` or
`/usr/local/bin`), checks their versions (Python 3.10+ and FFmpeg 6.0+), and
checks for the audio filters the tool uses. It uses only the standard library,
so there's nothing to `pip install` (see `requirements.txt`). To run the tests:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt   # pinned versions
.venv/bin/python -m pytest tests -q
```

The tests build tiny synthetic media in a temp directory. They check that the
output video and subtitle streams are byte-identical to the input.

### Optional: use it as a Claude Code skill

`skill/reel-music/SKILL.md` keeps Claude to music only: dry-run first, let you
answer every confirmation, stay inside this folder, and no connectors or
browser. Installing it means writing outside this folder, so it's your call:

```sh
mkdir -p ~/.claude/skills
ln -s "$PWD/skill/reel-music" ~/.claude/skills/reel-music
```

## Workflow

```sh
REEL=~/Movies/ep03/ep03-anger-final.mp4

# 1. Mood ideas (and the default bansuri bed for Gita stories)
python3 bgmusic.py music suggest --reel "$REEL" --theme gita --style story \
        --mood "anger at night, Krishna appears, calm resolve"

# 2. Optional: draft an ElevenLabs Music prompt matched to the reel's length
python3 bgmusic.py music prompt --reel "$REEL" --theme gita --style story \
        --sections hook,conflict,krishna,resolve --save projects/ep03/music-prompt.txt

# 3. Draft the plan (preview with --dry-run, then write; it asks first)
python3 bgmusic.py init "$REEL" -o projects/ep03/music.json --name ep03-anger-music --dry-run
python3 bgmusic.py init "$REEL" -o projects/ep03/music.json --name ep03-anger-music \
        --music music/new-track.mp3     # omit --music to use the theme's library track

# 4. Adjust projects/ep03/music.json, then review it
python3 bgmusic.py review projects/ep03/music.json          # readable summary + hash
python3 bgmusic.py review projects/ep03/music.json --json   # the same as JSON
python3 bgmusic.py review projects/ep03/music.json --write  # saves music.review.json (asks first)

# 5. Export: dry-run, then the real thing
python3 bgmusic.py export projects/ep03/music.json --dry-run
python3 bgmusic.py export projects/ep03/music.json --expect-hash <hash from review>
```

The output is `<output_dir>/<name>` with the reel's own extension, next to the
plan. A 9:16 reel stays 9:16 and a 16:9 reel stays 16:9. `--expect-hash`
refuses to export if the plan changed after you reviewed it.

Exit codes: `0` ok, `1` doctor found a problem, `2` the plan is invalid,
`3` you said no at a confirmation.

## Music plan reference

**House style (mp, from the EP02 original mix):** music from the first frame (`at: 0`), `fade_in` 1.5 s, `fade_out` 2.5 s, story bed at −16 dB with no ducking, `loop: true`. `init` drafts plans this way, and `review` warns when a plan starts late or fades in slowly. Details in `skill/reel-music/SKILL.md`.

**Style 2, tension → solution:** for scripts with a clear problem → solution turn, start with a tense bed and add a `switch` to the calm solution bed (bansuri by default) on the first word of the solution. See the skill for when to use which style.

`examples/music.example.json` is a complete example. Paths are relative to the plan file.

| Field | Meaning |
|---|---|
| `version` | Always `2` |
| `name` | Output file name without extension (letters, digits, `.`, `-`, `_`) |
| `theme`, `style`, `mood` | Feed the music suggestions. Theme: `gita`, `tao`, `buddhism`, `general`. Style: `story`, `talking-head`, `explainer`, `montage` |
| `reel` | The finished reel. Read only, never modified |
| `output_dir` | Default `exports` |
| `reel_volume_db` | Optional gain on the reel's own audio. Default `0` (unchanged) |
| `music.file` | The music track |
| `music.track_start` | Where in the track to start (seconds) |
| `music.at`, `music.until` | When the music plays in the reel. `until: null` runs to the end |
| `music.volume_db` | Music level. Story −16, talking-head −24, explainer −22 are good starts |
| `music.fade_in`, `music.fade_out` | Fade lengths in seconds |
| `music.duck` | How far the music dips under speech: `light`, `medium`, `strong` or `false` |
| `music.loop` | Loop the track if it's shorter than the span (default `true`) |
| `music.track_end` | Optional: play only `track_start`–`track_end` of the track and loop that section (e.g. keep a tension bed in its tense part until the switch) |
| `switch` | Optional **tension → solution** change: `file`, `at` (first word of the solution), `crossfade` (default 1.5), `volume_db`, `track_start`, `loop`. The first bed crossfades into this one so it's fully in at `at`; `music.until` must stay `null` |

`review` blocks: missing files, times past the end of the reel or the track,
`until` before `at`, a plan that would overwrite the source reel, and any
reel-editing field (`clips`, `captions`, `formats`, `crop`, `framing`). It
warns about: a track that will loop or run out, fades longer than the span, a
reel with no audio, and music louder than −6 dB.

## Music moods and ElevenLabs prompts

`moods.json` holds the rules, and you can edit it:

- **themes:** preferred moods and an instrument palette for Gita, Tao, Buddhism and general.
- **styles:** mix level and ducking per style.
- **moods:** description, instruments, BPM range and trigger keywords.
- **library:** your own tracks. It starts with the bansuri bed
  (`gita-reels/music/gita-bansuri-89s.mp3`), the
  default for Gita story reels. Add your Tao and Buddhism tracks once they're
  in the repo.

`music prompt` writes an instrumental prompt that matches the reel's length,
with a BPM, instruments, a timed arc (from `--sections`), "no vocals", room
for speech on talking-head reels, and "original composition". It's only text:
paste it into ElevenLabs Music yourself. Record each new track's source and
date in the episode's `KIT.md`, and check that your ElevenLabs plan covers
commercial use before you monetise.

## Folder layout

```
aivideoeditor/
  bgmusic.py               the CLI (standard library only)
  moods.json               music-mood rules + track library
  requirements.txt         runtime requirements (system FFmpeg; no pip packages)
  requirements-dev.txt     pinned test dependencies
  examples/music.example.json
  skill/reel-music/SKILL.md
  tests/test_bgmusic.py
  projects/                your plans and exports (git-ignored)
```
