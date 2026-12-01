#!/usr/bin/env python3
"""bgmusic: add background music to a finished reel, and change nothing else.

The reel's picture, burned-in captions, framing, aspect ratio, length, frame
rate and any subtitle tracks are copied untouched (stream copy, no re-encode).
Only the audio is rebuilt: the reel's own audio, at its original level, with a
music bed mixed underneath. Editing the reel itself is the editing skill's job.

Every music edit lives in a JSON plan you can read, diff and approve. Nothing
is written until you confirm it, an existing file is never overwritten without
a second confirmation, and the source reel itself can never be overwritten.
Pass --dry-run to any write command to see what would happen.

No network calls, no browser automation, no accounts. ElevenLabs prompts are
drafted as text for you to paste yourself.

Standard library only. Requires Python >= 3.10 and FFmpeg/FFprobe >= 6.0.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

__version__ = "0.2.0"

TOOL_DIR = Path(__file__).resolve().parent
MOODS_FILE = TOOL_DIR / "moods.json"
PLAN_VERSION = 2

MIN_PYTHON = (3, 10)
MIN_FFMPEG = (6, 0)

# Homebrew puts binaries here on Apple Silicon / Intel Macs. GUI-launched
# shells often miss them on PATH, so we look there too.
EXTRA_BIN_DIRS = ["/opt/homebrew/bin", "/usr/local/bin"]

STYLES = ("story", "talking-head", "explainer", "montage")
DUCK_PRESETS = {  # sidechain compressor settings: how hard music dips under speech
    "light": {"threshold": 0.05, "ratio": 4, "attack": 30, "release": 500},
    "medium": {"threshold": 0.03, "ratio": 8, "attack": 20, "release": 400},
    "strong": {"threshold": 0.02, "ratio": 14, "attack": 10, "release": 350},
}


class PlanError(Exception):
    """The music plan is invalid."""


class Aborted(Exception):
    """The user declined a confirmation."""


# --------------------------------------------------------------------------
# Tool detection
# --------------------------------------------------------------------------

def find_binary(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    for d in EXTRA_BIN_DIRS:
        p = Path(d) / name
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    return None


def parse_version(text: str) -> tuple[int, ...] | None:
    m = re.search(r"version\s+n?(\d+)\.(\d+)(?:\.(\d+))?", text)
    if not m:
        return None
    return tuple(int(g) for g in m.groups() if g is not None)


@dataclass
class Tools:
    ffmpeg: str | None = None
    ffprobe: str | None = None
    ffmpeg_version: tuple[int, ...] | None = None
    ffprobe_version: tuple[int, ...] | None = None
    filters: set[str] = field(default_factory=set)
    encoders: set[str] = field(default_factory=set)


def detect_tools() -> Tools:
    t = Tools(ffmpeg=find_binary("ffmpeg"), ffprobe=find_binary("ffprobe"))
    for attr in ("ffmpeg", "ffprobe"):
        path = getattr(t, attr)
        if not path:
            continue
        try:
            out = subprocess.run([path, "-version"], capture_output=True, text=True, timeout=20).stdout
            setattr(t, f"{attr}_version", parse_version(out))
        except (OSError, subprocess.SubprocessError):
            pass
    if t.ffmpeg:
        for flag, target in (("-filters", t.filters), ("-encoders", t.encoders)):
            try:
                out = subprocess.run([t.ffmpeg, "-hide_banner", flag], capture_output=True, text=True, timeout=20).stdout
            except (OSError, subprocess.SubprocessError):
                continue
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 2 and re.fullmatch(r"[A-Z.]{3,6}", parts[0]):
                    target.add(parts[1])
    return t


def require_tools() -> Tools:
    t = detect_tools()
    missing = [n for n in ("ffmpeg", "ffprobe") if not getattr(t, n)]
    if missing:
        raise SystemExit(
            f"Missing: {', '.join(missing)}. On a Mac: brew install ffmpeg  (then run: python3 bgmusic.py doctor)"
        )
    return t


def fmt_ver(v: tuple[int, ...] | None) -> str:
    return ".".join(map(str, v)) if v else "unknown"


def cmd_doctor(args) -> int:
    ok = True
    print(f"bgmusic {__version__} on {platform.system()} {platform.release()} ({platform.machine()})")
    py = sys.version_info
    py_ok = py[:2] >= MIN_PYTHON
    ok &= py_ok
    print(f"[{'ok' if py_ok else 'FAIL'}] Python {py.major}.{py.minor}.{py.micro} at {sys.executable} (need >= {fmt_ver(MIN_PYTHON)})")

    t = detect_tools()
    for name in ("ffmpeg", "ffprobe"):
        path, ver = getattr(t, name), getattr(t, f"{name}_version")
        if not path:
            ok = False
            print(f"[FAIL] {name} not found on PATH or in {', '.join(EXTRA_BIN_DIRS)}. Install: brew install ffmpeg")
            continue
        v_ok = ver is not None and ver[:2] >= MIN_FFMPEG
        # Builds from git report a date instead of a version, so unknown is a warning only.
        status = "ok" if v_ok else ("warn" if ver is None else "FAIL")
        ok &= status != "FAIL"
        print(f"[{status}] {name} {fmt_ver(ver)} at {path} (need >= {fmt_ver(MIN_FFMPEG)})")

    if t.ffmpeg:
        for kind, name, why in [
            ("filter", "sidechaincompress", "music ducking under speech"),
            ("filter", "amix", "mixing music under the reel's audio"),
            ("filter", "afade", "music fades"),
            ("encoder", "aac", "AAC audio for the mixed track"),
        ]:
            have = name in (t.filters if kind == "filter" else t.encoders)
            ok &= have
            print(f"[{'ok' if have else 'FAIL'}] {kind} {name}: {why}")

    print("\nThe reel's video and captions are stream-copied, never re-encoded.")
    print("Network: this tool makes no network calls. No browser automation, no account connectors.")
    print("Result:", "ready" if ok else "fix the FAIL lines above")
    return 0 if ok else 1


# --------------------------------------------------------------------------
# Probing
# --------------------------------------------------------------------------

def probe(path: Path, tools: Tools) -> dict:
    res = subprocess.run(
        [tools.ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise PlanError(f"ffprobe could not read {path}: {res.stderr.strip()}")
    data = json.loads(res.stdout)
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    dur = float(data.get("format", {}).get("duration") or (v or a or {}).get("duration") or 0)
    info = {
        "path": str(path), "duration": round(dur, 3),
        "has_video": v is not None, "has_audio": a is not None,
        "subtitle_streams": sum(1 for s in streams if s.get("codec_type") == "subtitle"),
    }
    if v:
        info.update({"width": int(v.get("width", 0)), "height": int(v.get("height", 0)), "vcodec": v.get("codec_name")})
    if a:
        info.update({"acodec": a.get("codec_name"), "sample_rate": int(a.get("sample_rate") or 48000),
                     "channels": int(a.get("channels") or 2),
                     "audio_bitrate": int(a.get("bit_rate") or 0) or None})
    return info


def cmd_probe(args) -> int:
    tools = require_tools()
    for f in args.files:
        print(json.dumps(probe(Path(f).expanduser(), tools), indent=2))
    return 0


# --------------------------------------------------------------------------
# Confirmation + safe writes
# --------------------------------------------------------------------------

def confirm(question: str) -> bool:
    """Ask y/N on the terminal. Anything other than y/yes is a no. EOF is a no."""
    try:
        answer = input(f"{question} [y/N] ")
    except EOFError:
        print()
        return False
    return answer.strip().lower() in ("y", "yes")


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def guard_write(path: Path, what: str, dry_run: bool) -> bool:
    """Confirm a write. Returns True if the caller should write.

    Always asks before writing. Asks a second, separate question before
    overwriting an existing file, and another before writing outside the
    aivideoeditor folder. In dry-run mode, reports and returns False.
    """
    path = path.resolve()
    exists = path.exists()
    outside = not _is_within(path, TOOL_DIR)
    if dry_run:
        note = " (would OVERWRITE existing file)" if exists else ""
        note += " (outside the aivideoeditor folder)" if outside else ""
        print(f"[dry-run] would write {what}: {path}{note}")
        return False
    if outside and not confirm(f"{path} is outside the aivideoeditor folder. Write there anyway?"):
        raise Aborted(f"not writing outside aivideoeditor: {path}")
    if not confirm(f"Write {what} to {path}?"):
        raise Aborted(f"skipped {what}")
    if exists and not confirm(f"{path} already exists. OVERWRITE it?"):
        raise Aborted(f"kept existing {path}")
    return True


def write_text(path: Path, text: str, what: str, dry_run: bool) -> bool:
    if not guard_write(path, what, dry_run):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"wrote {path}")
    return True


# --------------------------------------------------------------------------
# Music plan
# --------------------------------------------------------------------------

def load_plan(path: Path) -> dict:
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise PlanError(f"{path} is not valid JSON: {e}") from e
    plan["_base"] = str(path.resolve().parent)
    return plan


def resolve(plan: dict, p: str) -> Path:
    q = Path(p).expanduser()
    return q if q.is_absolute() else (Path(plan["_base"]) / q).resolve()


def plan_hash(plan: dict) -> str:
    clean = {k: v for k, v in plan.items() if not k.startswith("_")}
    return hashlib.sha256(json.dumps(clean, sort_keys=True).encode()).hexdigest()[:12]


def output_path(plan: dict) -> Path:
    reel = resolve(plan, plan["reel"])
    out_dir = resolve(plan, plan.get("output_dir", "exports"))
    return out_dir / f"{plan['name']}{reel.suffix.lower() or '.mp4'}"


def _num(x, name: str, minimum: float | None = None) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise PlanError(f"{name} must be a number, got {x!r}")
    if minimum is not None and x < minimum:
        raise PlanError(f"{name} must be >= {minimum}, got {x}")
    return float(x)


def validate(plan: dict, tools: Tools | None = None) -> tuple[list[str], dict]:
    """Check a plan. Returns (warnings, details). Raises PlanError on errors.

    With tools, probes the reel and the track so times are checked against
    real durations. Without tools, only the JSON shape is checked.
    """
    errors: list[str] = []
    warnings: list[str] = []
    details: dict = {}
    if plan.get("version") != PLAN_VERSION:
        errors.append(f"version must be {PLAN_VERSION}")
    if not isinstance(plan.get("name"), str) or not re.fullmatch(r"[A-Za-z0-9._-]+", plan.get("name", "")):
        errors.append("name must be letters, digits, dot, dash or underscore (it becomes the file name)")
    if plan.get("style", "story") not in STYLES:
        errors.append(f"style must be one of {STYLES}")
    for k in ("clips", "captions", "formats", "crop", "framing"):
        if k in plan:
            errors.append(f"'{k}' is not supported: this tool only edits background music; the reel is left untouched")

    reel = None
    if not isinstance(plan.get("reel"), str):
        errors.append("reel (the finished video file) is required")
    else:
        reel = resolve(plan, plan["reel"])
        if not reel.is_file():
            errors.append(f"reel not found: {reel}")

    m = plan.get("music")
    track = None
    if not isinstance(m, dict) or not isinstance(m.get("file"), str):
        errors.append("music.file is required")
        m = {}
    else:
        track = resolve(plan, m["file"])
        if not track.is_file():
            errors.append(f"music.file not found: {track}")
    try:
        for k, lo in (("volume_db", None), ("track_start", 0), ("track_end", 0), ("at", 0), ("until", 0), ("fade_in", 0), ("fade_out", 0)):
            if k in m and m[k] is not None:
                _num(m[k], f"music.{k}", lo)
        if m.get("track_end") is not None and m["track_end"] <= m.get("track_start", 0):
            errors.append("music.track_end must be after music.track_start")
        if m.get("until") is not None and m["until"] <= m.get("at", 0):
            errors.append("music.until must be after music.at")
        if "reel_volume_db" in plan:
            _num(plan["reel_volume_db"], "reel_volume_db")
    except PlanError as e:
        errors.append(str(e))
    duck = m.get("duck", "medium")
    if duck not in (False, *DUCK_PRESETS):
        errors.append(f"music.duck must be false or one of {list(DUCK_PRESETS)}")
    if not isinstance(m.get("loop", True), bool):
        errors.append("music.loop must be true or false")

    sw = plan.get("switch")
    swtrack = None
    if sw is not None:
        if not isinstance(sw, dict) or not isinstance(sw.get("file"), str) or "at" not in sw:
            errors.append("switch needs at least 'file' and 'at' (the time the solution starts)")
            sw = None
        else:
            swtrack = resolve(plan, sw["file"])
            if not swtrack.is_file():
                errors.append(f"switch.file not found: {swtrack}")
            try:
                for k, lo in (("at", 0), ("track_start", 0), ("volume_db", None), ("crossfade", 0)):
                    if k in sw and sw[k] is not None:
                        _num(sw[k], f"switch.{k}", lo)
            except PlanError as e:
                errors.append(str(e))
            if m.get("until") is not None:
                errors.append("with a switch, leave music.until null: switch.at ends the first bed")
            if not isinstance(sw.get("loop", True), bool):
                errors.append("switch.loop must be true or false")

    if reel and track and output_path(plan).resolve() == reel.resolve():
        errors.append("output would overwrite the source reel; change name or output_dir")

    if not errors and tools:
        try:
            rp = probe(reel, tools)
            tp = probe(track, tools)
        except PlanError as e:
            errors.append(str(e))
        else:
            details = {"reel": rp, "track": tp}
            if not rp["has_video"]:
                errors.append(f"reel has no video stream: {reel}")
            if not tp["has_audio"]:
                errors.append(f"music.file has no audio: {track}")
            at = m.get("at", 0)
            until = m.get("until") if m.get("until") is not None else rp["duration"]
            if sw is not None and swtrack is not None:
                sp = probe(swtrack, tools)
                xf = sw.get("crossfade", 1.5)
                sat = sw["at"]
                if not sp["has_audio"]:
                    errors.append(f"switch.file has no audio: {swtrack}")
                if sat >= rp["duration"]:
                    errors.append(f"switch.at {sat}s is past the end of the reel ({rp['duration']}s)")
                if sat - xf <= at:
                    errors.append(f"switch.at {sat}s must come after music.at + crossfade ({at + xf}s)")
                until = sat
                s_start = max(at, sat - xf)
                s_span = rp["duration"] - s_start
                s_avail = sp["duration"] - sw.get("track_start", 0)
                if s_avail <= 0:
                    errors.append(f"switch.track_start is past the end of its track ({sp['duration']}s)")
                elif s_avail < s_span - 0.05:
                    warnings.append(f"switch track has {s_avail:.1f}s but needs {s_span:.1f}s; "
                                    + ("it will loop (listen at the seam)" if sw.get("loop", True) else "music goes silent after it (loop is off)"))
                details["switch"] = {"track": sp, "at": sat, "start": s_start, "span": s_span, "crossfade": xf}
                # keep the opening tense right up to the switch (see moods.json library "tense_until")
                try:
                    lib = load_moods().get("library", [])
                except (OSError, json.JSONDecodeError):
                    lib = []
                for t in lib:
                    if t.get("tense_until") and (TOOL_DIR / t["path"]).resolve() == track.resolve():
                        end = m.get("track_end") if m.get("track_end") is not None else tp["duration"]
                        ts0 = m.get("track_start", 0)
                        if end > t["tense_until"] + 0.05 and ts0 + (sat - at) > t["tense_until"]:
                            warnings.append(f"the tension track turns calm at {t['tense_until']}s but the switch is at "
                                            f"{sat}s; set music.track_end to {t['tense_until']} so only its tense part loops")
            if at >= rp["duration"]:
                errors.append(f"music.at {at}s is past the end of the reel ({rp['duration']}s)")
            if until > rp["duration"] + 0.05:
                errors.append(f"music.until {until}s is past the end of the reel ({rp['duration']}s)")
            span = min(until, rp["duration"]) - at
            te = m.get("track_end")
            if te is not None and te > tp["duration"] + 0.05:
                errors.append(f"music.track_end {te}s is past the end of the track ({tp['duration']}s)")
            avail = (min(te, tp["duration"]) if te is not None else tp["duration"]) - m.get("track_start", 0)
            if avail <= 0:
                errors.append(f"music.track_start is past the end of the track ({tp['duration']}s)")
            elif avail < span - 0.05:
                if m.get("loop", True):
                    warnings.append(f"track has {avail:.1f}s from track_start but needs {span:.1f}s; it will loop (listen at the seam)")
                else:
                    warnings.append(f"track runs out at {at + avail:.1f}s; music is silent after that (loop is off)")
            # house style (see skill/reel-music/SKILL.md): music under the intro, short fade-in
            if at > 0.5:
                warnings.append(f"house style: music starts at {at}s, so the intro has no music; mp prefers at = 0")
            if m.get("fade_in", 1.0) > 1.5:
                warnings.append(f"house style: fade_in {m.get('fade_in')}s is a slow start; keep it at 1.5s or less")
            if m.get("fade_in", 1.0) + m.get("fade_out", 2.0) > span:
                warnings.append("fade_in + fade_out is longer than the music span")
            if not rp["has_audio"]:
                warnings.append("reel has no audio track; the music will be the only sound (ducking does nothing)")
            elif m.get("volume_db", -18) > -6:
                warnings.append("music.volume_db above -6 dB will likely drown out speech")
            details.update(at=at, until=min(until, rp["duration"]), span=span)

    if errors:
        raise PlanError("plan has errors:\n  - " + "\n  - ".join(errors))
    return warnings, details


def review_report(plan: dict, warnings: list[str], d: dict) -> dict:
    m = plan["music"]
    rp, tp = d.get("reel", {}), d.get("track", {})
    return {
        "plan": plan["name"], "plan_hash": plan_hash(plan),
        "theme": plan.get("theme"), "style": plan.get("style", "story"),
        "reel": {"file": rp.get("path"), "duration": rp.get("duration"),
                 "size": f"{rp.get('width')}x{rp.get('height')}" if rp.get("width") else None,
                 "has_audio": rp.get("has_audio"), "subtitle_streams": rp.get("subtitle_streams"),
                 "unchanged": "video, captions, subtitles, length and frame rate are stream-copied",
                 "reel_volume_db": plan.get("reel_volume_db", 0)},
        "music": {"file": tp.get("path"), "track_duration": tp.get("duration"),
                  "track_start": m.get("track_start", 0), "track_end": m.get("track_end"), "at": d.get("at"), "until": d.get("until"),
                  "volume_db": m.get("volume_db", -18), "fade_in": m.get("fade_in", 1.0),
                  "fade_out": d["switch"]["crossfade"] if d.get("switch") else m.get("fade_out", 2.0),
                  "duck": m.get("duck", "medium"), "loop": m.get("loop", True)},
        "switch": ({"file": d["switch"]["track"].get("path"), "track_duration": d["switch"]["track"].get("duration"),
                    "at": d["switch"]["at"], "crossfade": d["switch"]["crossfade"],
                    "track_start": plan["switch"].get("track_start", 0),
                    "volume_db": plan["switch"].get("volume_db", m.get("volume_db", -18)),
                    "loop": plan["switch"].get("loop", True)} if d.get("switch") else None),
        "output": str(output_path(plan)), "warnings": warnings,
    }


def print_review(r: dict) -> None:
    rl, m = r["reel"], r["music"]
    print(f"Plan: {r['plan']}   hash {r['plan_hash']}   style {r['style']}")
    print(f"Reel:  {rl['file']}  ({rl['duration']}s, {rl['size']}, audio={'yes' if rl['has_audio'] else 'no'}, "
          f"subtitle tracks={rl['subtitle_streams']})")
    print(f"       left untouched: {rl['unchanged']}" +
          (f"; reel audio gain {rl['reel_volume_db']} dB" if rl["reel_volume_db"] else "; reel audio level unchanged"))
    print(f"Music: {m['file']}  ({m['track_duration']}s)")
    print(f"       track from {m['track_start']}s" + (f" to {m['track_end']}s (this section loops)" if m.get("track_end") is not None else "") + f", placed at {m['at']}s-{m['until']}s of the reel, "
          f"{m['volume_db']} dB, fade in {m['fade_in']}s / out {m['fade_out']}s, duck={m['duck']}, loop={m['loop']}")
    if r.get("switch"):
        s = r["switch"]
        print(f"Switch: at {s['at']}s crossfade {s['crossfade']}s into {s['file']}  ({s['track_duration']}s)")
        print(f"       track from {s['track_start']}s to the end of the reel, {s['volume_db']} dB, loop={s['loop']}")
    o = r["output"]
    print(f"Output: {o}" + ("  (EXISTS, export will ask before overwriting)" if Path(o).exists() else ""))
    for w in r["warnings"]:
        print("WARNING:", w)


def cmd_init(args) -> int:
    tools = require_tools()
    out = Path(args.output).expanduser().resolve()
    reel = Path(args.reel).expanduser().resolve()
    probe(reel, tools)  # fail early if unreadable

    def rel(p: Path) -> str:
        try:
            return os.path.relpath(p, out.parent)
        except ValueError:
            return str(p)

    music = Path(args.music).expanduser().resolve() if args.music else None
    if music is None:
        rec = recommend_music(args.theme, args.style, "", None, load_moods())
        lib = [t for t in rec["library_tracks"] if t["exists"]]
        music = (TOOL_DIR / lib[0]["path"]).resolve() if lib else None
    st = load_moods()["styles"].get(args.style, {})
    plan = {
        "version": PLAN_VERSION,
        "name": args.name,
        "theme": args.theme,
        "style": args.style,
        "reel": rel(reel),
        "output_dir": "exports",
        "music": {
            "file": rel(music) if music else "PUT-MUSIC-FILE-HERE.mp3",
            "track_start": 0,
            "at": 0,
            "until": None,
            "volume_db": st.get("volume_db", -18),
            "fade_in": 1.5,
            "fade_out": 2.5,
            "duck": (st.get("duck") if isinstance(st.get("duck"), str) else ("medium" if st.get("duck", True) else False)),
            "loop": True,
        },
        "notes": "Only the music is edited. The reel's video and captions are copied untouched.",
    }
    text = json.dumps(plan, indent=2) + "\n"
    if args.dry_run:
        print(text)
    write_text(Path(args.output), text, "music plan", args.dry_run)
    return 0


def cmd_review(args) -> int:
    tools = require_tools()
    plan = load_plan(Path(args.plan))
    warnings, d = validate(plan, tools)
    report = review_report(plan, warnings, d)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_review(report)
    if args.write:
        out = Path(args.plan).with_suffix(".review.json")
        write_text(out, json.dumps(report, indent=2) + "\n", "review report", args.dry_run)
    return 0


# --------------------------------------------------------------------------
# FFmpeg command
# --------------------------------------------------------------------------

def build_command(plan: dict, d: dict, tools: Tools, out: Path) -> list[str]:
    m = plan["music"]
    rp = d["reel"]
    at, span = d["at"], d["span"]
    rate = rp.get("sample_rate", 48000) if rp["has_audio"] else 48000
    fin, fout = m.get("fade_in", 1.0), m.get("fade_out", 2.0)
    ts = m.get("track_start", 0)
    delay_ms = int(round(at * 1000))

    cmd = [tools.ffmpeg, "-hide_banner", "-nostdin", "-n", "-i", str(resolve(plan, plan["reel"]))]
    te = m.get("track_end")
    if m.get("loop", True) and te is None:
        cmd += ["-stream_loop", "-1"]
    cmd += ["-i", str(resolve(plan, m["file"]))]
    if d.get("switch"):
        if plan["switch"].get("loop", True):
            cmd += ["-stream_loop", "-1"]
        cmd += ["-i", str(resolve(plan, plan["switch"]["file"]))]

    swd = d.get("switch")
    if swd:
        fout = swd["crossfade"]  # the first bed fades out into the second
    parts = [
        (f"[1:a]aresample={rate},aformat=channel_layouts=stereo,atrim={ts}:{te:.3f},asetpts=PTS-STARTPTS,"
         + (f"aloop=loop=-1:size={int(round((te - ts) * rate))}," if m.get("loop", True) else "")
         + f"atrim=0:{span:.3f},asetpts=PTS-STARTPTS,"
         if te is not None else
         f"[1:a]aresample={rate},aformat=channel_layouts=stereo,atrim={ts}:{ts + span:.3f},asetpts=PTS-STARTPTS,")
        + f"volume={m.get('volume_db', -18)}dB,afade=t=in:d={fin},afade=t=out:st={max(0, span - fout):.3f}:d={fout},"
        f"adelay={delay_ms}|{delay_ms},apad" + ("[mus1]" if swd else "[mus]")
    ]
    if swd:
        sw = plan["switch"]
        s_ts, s_span, s_xf = sw.get("track_start", 0), swd["span"], swd["crossfade"]
        s_out = m.get("fade_out", 2.0)
        s_ms = int(round(swd["start"] * 1000))
        parts.append(
            f"[2:a]aresample={rate},aformat=channel_layouts=stereo,atrim={s_ts}:{s_ts + s_span:.3f},asetpts=PTS-STARTPTS,"
            f"volume={sw.get('volume_db', m.get('volume_db', -18))}dB,afade=t=in:d={s_xf},"
            f"afade=t=out:st={max(0, s_span - s_out):.3f}:d={s_out},adelay={s_ms}|{s_ms},apad[mus2]")
        parts.append("[mus1][mus2]amix=inputs=2:duration=longest:normalize=0[mus]")
    if rp["has_audio"]:
        rv = plan.get("reel_volume_db", 0)
        gain = f",volume={rv}dB" if rv else ""
        parts.append(f"[0:a:0]aresample={rate},aformat=channel_layouts=stereo{gain}[reel]")
        duck = m.get("duck", "medium")
        if duck:
            p = DUCK_PRESETS[duck]
            parts.append("[reel]asplit=2[voice][side]")
            parts.append(f"[mus][side]sidechaincompress=threshold={p['threshold']}:ratio={p['ratio']}:"
                         f"attack={p['attack']}:release={p['release']}[musd]")
            parts.append("[voice][musd]amix=inputs=2:duration=first:normalize=0[mix]")
        else:
            parts.append("[reel][mus]amix=inputs=2:duration=first:normalize=0[mix]")
    else:
        parts.append(f"[mus]atrim=0:{rp['duration']:.3f}[mix]")
    # Soft limiter only catches overs created by the added music; it leaves normal levels alone.
    parts.append("[mix]alimiter=limit=0.97:level=false:latency=1[aout]")

    abr = max(192_000, rp.get("audio_bitrate") or 0)
    cmd += [
        "-filter_complex", ";".join(parts),
        "-map", "0:v", "-map", "[aout]", "-map", "0:s?",
        "-c:v", "copy", "-c:s", "copy",
        "-c:a", "aac", "-b:a", str(abr), "-ar", str(rate),
        "-map_metadata", "0", "-map_chapters", "0",
        "-t", f"{rp['duration']:.3f}",
    ]
    if out.suffix.lower() in (".mp4", ".mov", ".m4v"):
        cmd += ["-movflags", "+faststart"]
    cmd.append(str(out))
    return cmd


def cmd_export(args) -> int:
    tools = require_tools()
    plan = load_plan(Path(args.plan))
    warnings, d = validate(plan, tools)
    report = review_report(plan, warnings, d)
    print_review(report)
    if args.expect_hash and args.expect_hash != report["plan_hash"]:
        raise PlanError(f"plan changed since review: expected hash {args.expect_hash}, now {report['plan_hash']}")

    out = output_path(plan)
    cmd = build_command(plan, d, tools, out)
    if args.show_command or args.dry_run:
        print("\n" + shlex.join(cmd))
    if args.dry_run:
        guard_write(out, "reel with music", dry_run=True)
        return 0
    guard_write(out, f"reel with music (plan {report['plan_hash']})", dry_run=False)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".partial" + out.suffix)
    if tmp.exists():
        tmp.unlink()  # our own leftover from an interrupted run
    cmd[-1] = str(tmp)
    res = subprocess.run(cmd)
    if res.returncode != 0:
        if tmp.exists():
            tmp.unlink()
        print(f"FFmpeg failed (exit {res.returncode}). Nothing was written.")
        return res.returncode
    os.replace(tmp, out)
    print(f"exported {out}")
    return 0


# --------------------------------------------------------------------------
# Music moods + ElevenLabs prompt drafting
# --------------------------------------------------------------------------

def load_moods() -> dict:
    return json.loads(MOODS_FILE.read_text(encoding="utf-8"))


def recommend_music(theme: str, style: str, text: str, duration: float | None, moods: dict) -> dict:
    theme = theme if theme in moods["themes"] else "general"
    th = moods["themes"][theme]
    words = set(re.findall(r"[a-z]+", text.lower()))
    scored = []
    for name, mood in moods["moods"].items():
        score = 3 if name in th["preferred_moods"] else 0
        score += 2 * len(words & set(mood["keywords"]))
        if style in mood.get("good_for", []):
            score += 1
        if score:
            scored.append((score, name))
    scored.sort(key=lambda s: (-s[0], th["preferred_moods"].index(s[1]) if s[1] in th["preferred_moods"] else 99))
    picks = [n for _, n in scored[:3]] or th["preferred_moods"][:3]
    st = moods["styles"].get(style, moods["styles"]["story"])
    library = [t for t in moods.get("library", []) if theme in t.get("themes", []) and style in t.get("styles", STYLES)]
    # Library paths in moods.json are relative to the aivideoeditor folder.
    return {
        "theme": theme, "style": style, "duration": duration,
        "moods": [{"name": n, **{k: moods["moods"][n][k] for k in ("description", "instruments", "bpm")}} for n in picks],
        "mix": {"volume_db": st["volume_db"], "duck": st["duck"], "note": st["note"]},
        "library_tracks": [{**t, "exists": (TOOL_DIR / t["path"]).is_file()} for t in library],
    }


def draft_elevenlabs_prompt(rec: dict, moods: dict, sections: list[str] | None) -> str:
    th = moods["themes"][rec["theme"]]
    top = moods["moods"][rec["moods"][0]["name"]]
    second = moods["moods"][rec["moods"][1]["name"]] if len(rec["moods"]) > 1 else None
    dur = rec["duration"] or 60
    lo, hi = top["bpm"]
    # Only the lead mood's instruments: mixing in the second mood's can clash with
    # the theme (e.g. a bansuri in a Tao piece). The theme palette follows.
    instruments = top["instruments"][:3]
    secs = sections or ["hook", "build", "turn", "resolve"]
    step = dur / len(secs)
    arc = "; ".join(f"{int(i * step)}-{int((i + 1) * step)}s {s}" for i, s in enumerate(secs))
    speech = rec["style"] in ("talking-head", "explainer")
    lines = [
        f"Instrumental background score, {int(round(dur))} seconds, {lo}-{hi} BPM.",
        f"Mood: {top['description']}" + (f", moving toward {second['description']}" if second else "") + ".",
        f"Instruments: {', '.join(instruments)}. {th['palette']}.",
        f"Structure: {arc}. Clean ending on a sustained note, no fade-out tail needed.",
        "Sparse, low-mid arrangement that leaves room for a spoken voice; no busy melody in the 1-4 kHz range."
        if speech else "Leave space for occasional dialogue and sound effects.",
        "No vocals, no lyrics, no chanting of real mantras, no drums louder than the lead instrument.",
        "Original composition; do not imitate any existing song or film score.",
    ]
    return "\n".join(lines)


def cmd_music(args) -> int:
    moods = load_moods()
    text, duration, theme, style = args.mood or "", args.duration, args.theme, args.style
    if args.plan:
        plan = load_plan(Path(args.plan))
        theme = theme or plan.get("theme", "general")
        style = style or plan.get("style", "story")
        text += " " + str(plan.get("notes", "")) + " " + str(plan.get("mood", ""))
        if duration is None:
            try:
                _, d = validate(plan, require_tools())
                duration = d.get("span")
            except (PlanError, SystemExit) as e:
                print(f"(could not measure the reel: {e})", file=sys.stderr)
    elif args.reel and duration is None:
        duration = probe(Path(args.reel).expanduser(), require_tools())["duration"]
    rec = recommend_music(theme or "general", style or "story", text, duration, moods)

    if args.action == "suggest":
        if args.json:
            print(json.dumps(rec, indent=2))
            return 0
        print(f"Theme {rec['theme']}, style {rec['style']}" + (f", {rec['duration']:.0f}s" if rec["duration"] else ""))
        for i, m in enumerate(rec["moods"], 1):
            print(f" {i}. {m['name']}: {m['description']} ({m['bpm'][0]}-{m['bpm'][1]} BPM; {', '.join(m['instruments'])})")
        mx = rec["mix"]
        print(f"Mix: music at {mx['volume_db']} dB, ducking {'on' if mx['duck'] else 'off'}. {mx['note']}")
        for t in rec["library_tracks"]:
            print(f"Library: {t['path']} ({t['note']}){'' if t['exists'] else '  [file not found]'}")
        print("Next: bgmusic.py music prompt ...  drafts an ElevenLabs Music prompt for you to paste.")
        return 0

    prompt = draft_elevenlabs_prompt(rec, moods, args.sections.split(",") if args.sections else None)
    print("ElevenLabs Music prompt (draft; paste it yourself, nothing is sent):\n")
    print(prompt)
    print("\nAfter generating: keep the file under music/, note its source and date in the episode's KIT.md,"
          "\nand check your ElevenLabs plan covers commercial use before monetising.")
    if args.save:
        write_text(Path(args.save), prompt + "\n", "ElevenLabs prompt draft", args.dry_run)
    return 0


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="bgmusic", description=__doc__.split("\n\n")[0])
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("doctor", help="detect Python, FFmpeg, FFprobe and the filters used")
    s.set_defaults(func=cmd_doctor)

    s = sub.add_parser("probe", help="show duration, size and audio of media files")
    s.add_argument("files", nargs="+")
    s.set_defaults(func=cmd_probe)

    s = sub.add_parser("init", help="draft a music plan JSON for a finished reel")
    s.add_argument("reel", help="the finished reel (left untouched)")
    s.add_argument("-o", "--output", required=True, help="plan file to write, e.g. projects/ep03/music.json")
    s.add_argument("--name", required=True, help="output file name, e.g. ep03-anger-music")
    s.add_argument("--music", help="music track; defaults to the theme's library track")
    s.add_argument("--theme", default="gita", help="gita, tao, buddhism or general")
    s.add_argument("--style", default="story", choices=STYLES)
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("review", help="validate a music plan and print it for review")
    s.add_argument("plan")
    s.add_argument("--json", action="store_true", help="print the review as JSON")
    s.add_argument("--write", action="store_true", help="save <plan>.review.json next to the plan")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(func=cmd_review)

    s = sub.add_parser("export", help="mix the music in (asks before export and before any overwrite)")
    s.add_argument("plan")
    s.add_argument("--dry-run", action="store_true", help="print the FFmpeg command; write nothing")
    s.add_argument("--show-command", action="store_true")
    s.add_argument("--expect-hash", help="refuse to export if the plan changed since this review hash")
    s.set_defaults(func=cmd_export)

    s = sub.add_parser("music", help="music-mood recommendations and ElevenLabs prompt drafts")
    s.add_argument("action", choices=["suggest", "prompt"])
    s.add_argument("--plan")
    s.add_argument("--reel", help="measure this reel's length for the prompt")
    s.add_argument("--theme")
    s.add_argument("--style", choices=STYLES)
    s.add_argument("--mood", help="free text describing the reel, e.g. 'anger turns to calm'")
    s.add_argument("--duration", type=float)
    s.add_argument("--sections", help="comma list for the music arc, e.g. hook,conflict,krishna,resolve")
    s.add_argument("--save", help="write the prompt draft to this file (asks first)")
    s.add_argument("--json", action="store_true")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(func=cmd_music)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except PlanError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except Aborted as e:
        print(f"stopped: {e}", file=sys.stderr)
        return 3
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
