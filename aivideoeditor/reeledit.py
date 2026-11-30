#!/usr/bin/env python3
"""reeledit: a local, reviewable reel editor built on FFmpeg.

Every edit lives in a JSON plan that you can read, diff and approve. Nothing is
rendered until you confirm it, and nothing is overwritten without a second
confirmation. Pass --dry-run to any write command to see what would happen
without writing anything.

The tool makes no network calls, uses no browser automation and needs no
accounts. ElevenLabs prompts are drafted as text for you to paste yourself.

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

__version__ = "0.1.0"

TOOL_DIR = Path(__file__).resolve().parent
MOODS_FILE = TOOL_DIR / "moods.json"
PLAN_VERSION = 1

MIN_PYTHON = (3, 10)
MIN_FFMPEG = (6, 0)

# Homebrew puts binaries here on Apple Silicon / Intel Macs. GUI-launched
# shells often miss them on PATH, so we look there too.
EXTRA_BIN_DIRS = ["/opt/homebrew/bin", "/usr/local/bin"]

FORMATS = {
    "9x16": {"w": 1080, "h": 1920, "label": "9:16 vertical (Reels, Shorts, TikTok)"},
    "16x9": {"w": 1920, "h": 1080, "label": "16:9 landscape (YouTube)"},
}
FRAMING_MODES = ("crop", "blur-pad", "fit")
STYLES = ("story", "talking-head", "explainer", "montage")


class PlanError(Exception):
    """The edit plan is invalid."""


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
            f"Missing: {', '.join(missing)}. On a Mac: brew install ffmpeg  (then run: python3 reeledit.py doctor)"
        )
    return t


def fmt_ver(v: tuple[int, ...] | None) -> str:
    return ".".join(map(str, v)) if v else "unknown"


def cmd_doctor(args) -> int:
    ok = True
    print(f"reeledit {__version__} on {platform.system()} {platform.release()} ({platform.machine()})")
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
        checks = [
            ("filter", "subtitles", "burned-in captions (needs libass; Homebrew ffmpeg has it)"),
            ("filter", "sidechaincompress", "music ducking under speech"),
            ("filter", "loudnorm", "loudness normalisation to -14 LUFS"),
            ("filter", "boxblur", "blur-pad framing"),
            ("encoder", "libx264", "H.264 export (default)"),
            ("encoder", "h264_videotoolbox", "Apple hardware H.264 (optional, faster on a Mac)"),
            ("encoder", "aac", "AAC audio"),
        ]
        for kind, name, why in checks:
            have = name in (t.filters if kind == "filter" else t.encoders)
            optional = name == "h264_videotoolbox" or name == "subtitles"
            if not have and not optional:
                ok = False
            tag = "ok" if have else ("info" if optional else "FAIL")
            print(f"[{tag}] {kind} {name}: {why}")

    print("\nNetwork: this tool makes no network calls. No browser automation, no account connectors.")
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
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = float(data.get("format", {}).get("duration") or (v or a or {}).get("duration") or 0)
    info = {"path": str(path), "duration": round(dur, 3), "has_video": v is not None, "has_audio": a is not None}
    if v:
        w, h = int(v.get("width", 0)), int(v.get("height", 0))
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = int(sd["rotation"])
        rot = rot or int((v.get("tags") or {}).get("rotate", 0) or 0)
        if abs(rot) in (90, 270):
            w, h = h, w
        num, _, den = (v.get("avg_frame_rate") or "0/1").partition("/")
        fps = float(num) / float(den) if den and float(den) else 0.0
        info.update({"width": w, "height": h, "fps": round(fps, 3), "vcodec": v.get("codec_name")})
    if a:
        info["acodec"] = a.get("codec_name")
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


def guard_write(path: Path, what: str, dry_run: bool) -> bool:
    """Confirm a write. Returns True if the caller should write.

    Always asks before writing. Asks a second, separate question before
    overwriting an existing file. In dry-run mode, reports and returns False.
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


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def write_text(path: Path, text: str, what: str, dry_run: bool) -> bool:
    if not guard_write(path, what, dry_run):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"wrote {path}")
    return True


# --------------------------------------------------------------------------
# Edit plan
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


def _num(x, name: str, minimum: float | None = None) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise PlanError(f"{name} must be a number, got {x!r}")
    if minimum is not None and x < minimum:
        raise PlanError(f"{name} must be >= {minimum}, got {x}")
    return float(x)


def validate(plan: dict, tools: Tools | None = None) -> tuple[list[str], list[dict]]:
    """Check a plan. Returns (warnings, clip_infos). Raises PlanError on errors.

    With tools, probes every source so in/out points are checked against real
    durations. Without tools, only the JSON shape is checked.
    """
    errors: list[str] = []
    warnings: list[str] = []
    if plan.get("version") != PLAN_VERSION:
        errors.append(f"version must be {PLAN_VERSION}")
    if not isinstance(plan.get("name"), str) or not re.fullmatch(r"[A-Za-z0-9._-]+", plan.get("name", "")):
        errors.append("name must be letters, digits, dot, dash or underscore (it becomes the file name)")
    clips = plan.get("clips")
    if not isinstance(clips, list) or not clips:
        errors.append("clips must be a non-empty list")
        clips = []
    fmts = plan.get("formats", ["9x16"])
    if not isinstance(fmts, list) or not fmts or any(f not in FORMATS for f in fmts):
        errors.append(f"formats must be a list drawn from {sorted(FORMATS)}")
    if plan.get("style", "story") not in STYLES:
        errors.append(f"style must be one of {STYLES}")
    fps = plan.get("fps", 30)
    if fps not in (24, 25, 30, 50, 60):
        errors.append("fps must be 24, 25, 30, 50 or 60")

    infos: list[dict] = []
    for i, c in enumerate(clips):
        tag = f"clips[{i}]"
        if not isinstance(c, dict) or not isinstance(c.get("source"), str):
            errors.append(f"{tag}.source is required")
            continue
        try:
            start = _num(c.get("in", 0), f"{tag}.in", 0)
            end = c.get("out")
            end = None if end is None else _num(end, f"{tag}.out", 0)
            if end is not None and end <= start:
                raise PlanError(f"{tag}.out must be after {tag}.in")
            for k in ("crop_x", "crop_y"):
                if k in c:
                    v = _num(c[k], f"{tag}.{k}", 0)
                    if v > 1:
                        raise PlanError(f"{tag}.{k} must be between 0 and 1")
            if "volume_db" in c:
                _num(c["volume_db"], f"{tag}.volume_db")
        except PlanError as e:
            errors.append(str(e))
            continue
        for fk in ("framing_9x16", "framing_16x9"):
            if fk in c and c[fk] not in FRAMING_MODES:
                errors.append(f"{tag}.{fk} must be one of {FRAMING_MODES}")
        src = resolve(plan, c["source"])
        info = {"source": str(src), "in": start, "out": end, "label": c.get("label", "")}
        if not src.is_file():
            errors.append(f"{tag}.source not found: {src}")
        elif tools:
            try:
                p = probe(src, tools)
            except PlanError as e:
                errors.append(str(e))
                continue
            if not p["has_video"]:
                errors.append(f"{tag}.source has no video stream: {src}")
            if end is None:
                end = p["duration"]
            if end > p["duration"] + 0.05:
                errors.append(f"{tag}.out {end}s is past the end of the source ({p['duration']}s)")
            if start >= p["duration"]:
                errors.append(f"{tag}.in {start}s is past the end of the source ({p['duration']}s)")
            info.update(probe=p, out=end)
            if not p["has_audio"]:
                warnings.append(f"{tag} has no audio track; silence will be used")
        infos.append(info)

    music = plan.get("music")
    if music is not None:
        if not isinstance(music, dict) or not isinstance(music.get("file"), str):
            errors.append("music.file is required when music is set")
        else:
            m = resolve(plan, music["file"])
            if not m.is_file():
                errors.append(f"music.file not found: {m}")
            for k in ("volume_db", "fade_in", "fade_out", "start"):
                if k in music:
                    try:
                        _num(music[k], f"music.{k}", None if k == "volume_db" else 0)
                    except PlanError as e:
                        errors.append(str(e))
            if music.get("volume_db", -18) > -6:
                warnings.append("music.volume_db above -6 dB will likely drown out speech")
    caps = plan.get("captions")
    if caps is not None:
        if not isinstance(caps, dict) or not isinstance(caps.get("srt"), str):
            errors.append("captions.srt is required when captions is set")
        else:
            s = resolve(plan, caps["srt"])
            if not s.is_file():
                errors.append(f"captions.srt not found: {s}")
            if caps.get("burn") and tools and "subtitles" not in tools.filters:
                errors.append("captions.burn needs FFmpeg built with libass (brew install ffmpeg has it)")

    if errors:
        raise PlanError("plan has errors:\n  - " + "\n  - ".join(errors))

    total = sum((i["out"] or 0) - i["in"] for i in infos)
    if tools:
        if total > 180:
            warnings.append(f"total {total:.1f}s is over 3 minutes; Shorts and Reels cap at 3:00")
        elif total > 90:
            warnings.append(f"total {total:.1f}s; reels between 15 and 90 seconds usually hold viewers best")
        for i, info in enumerate(infos):
            p = info.get("probe", {})
            if p.get("width") and p.get("height"):
                for f in fmts:
                    tw, th = FORMATS[f]["w"], FORMATS[f]["h"]
                    src_vertical = p["height"] > p["width"]
                    tgt_vertical = th > tw
                    mode = clip_framing(plan["clips"][i], f, p)
                    if src_vertical != tgt_vertical and mode == "crop":
                        warnings.append(f"clips[{i}] ({p['width']}x{p['height']}) will be heavily cropped for {f}; check crop_x/crop_y or use blur-pad")
                    if max(p["width"], p["height"]) < max(tw, th) * 0.66:
                        warnings.append(f"clips[{i}] is {p['width']}x{p['height']}; it will look soft when upscaled to {tw}x{th}")
    return warnings, infos


def clip_framing(clip: dict, fmt: str, p: dict | None) -> str:
    explicit = clip.get(f"framing_{fmt}")
    if explicit:
        return explicit
    if not p or not p.get("width"):
        return "crop"
    src_vertical = p["height"] > p["width"]
    tgt_vertical = FORMATS[fmt]["h"] > FORMATS[fmt]["w"]
    # Same orientation: crop the small difference. Opposite: blur-pad keeps the whole frame.
    return "crop" if src_vertical == tgt_vertical else "blur-pad"


def cmd_init(args) -> int:
    tools = require_tools()
    clips = []
    for f in args.sources:
        src = Path(f).expanduser().resolve()
        p = probe(src, tools)
        out_path = Path(args.output).expanduser().resolve()
        try:
            rel = os.path.relpath(src, out_path.parent)
        except ValueError:
            rel = str(src)
        clips.append({"source": rel, "in": 0, "out": p["duration"], "label": src.stem})
    plan = {
        "version": PLAN_VERSION,
        "name": args.name,
        "theme": args.theme,
        "style": args.style,
        "formats": args.formats,
        "fps": 30,
        "output_dir": "exports",
        "clips": clips,
        "music": None,
        "captions": None,
        "notes": "Trim each clip's in/out (seconds), add music and captions, then run: reeledit.py review",
    }
    text = json.dumps(plan, indent=2) + "\n"
    if args.dry_run:
        print(text)
    write_text(Path(args.output), text, "edit plan", args.dry_run)
    return 0


def review_report(plan: dict, warnings: list[str], infos: list[dict]) -> dict:
    timeline, t = [], 0.0
    for i, info in enumerate(infos):
        d = (info["out"] or 0) - info["in"]
        p = info.get("probe", {})
        timeline.append({
            "index": i, "label": info["label"], "source": info["source"],
            "source_in": info["in"], "source_out": info["out"],
            "timeline_start": round(t, 3), "timeline_end": round(t + d, 3), "duration": round(d, 3),
            "source_size": f"{p.get('width')}x{p.get('height')}" if p.get("width") else None,
            "framing": {f: clip_framing(plan["clips"][i], f, p) for f in plan.get("formats", ["9x16"])},
            "has_audio": p.get("has_audio"),
        })
        t += d
    outs = {f: str(output_path(plan, f)) for f in plan.get("formats", ["9x16"])}
    return {
        "plan": plan.get("name"), "plan_hash": plan_hash(plan), "total_duration": round(t, 3),
        "theme": plan.get("theme"), "style": plan.get("style", "story"),
        "timeline": timeline, "music": plan.get("music"), "captions": plan.get("captions"),
        "outputs": outs, "warnings": warnings,
    }


def print_review(r: dict) -> None:
    print(f"Plan: {r['plan']}   hash {r['plan_hash']}   total {r['total_duration']:.2f}s   style {r['style']}")
    print(f"{'#':>2}  {'timeline':>15}  {'source in-out':>15}  {'size':>9}  framing  label")
    for c in r["timeline"]:
        fr = ",".join(f"{k}:{v}" for k, v in c["framing"].items())
        print(f"{c['index']:>2}  {c['timeline_start']:6.2f}-{c['timeline_end']:6.2f}s  "
              f"{c['source_in']:6.2f}-{c['source_out']:6.2f}s  {c['source_size'] or '?':>9}  {fr}  {c['label']}")
    m = r["music"]
    print("Music:", f"{m['file']} at {m.get('volume_db', -18)} dB, duck={m.get('duck', True)}" if m else "none")
    cap = r["captions"]
    print("Captions:", f"{cap['srt']} ({'burned in' if cap.get('burn') else 'not burned'})" if cap else "none")
    for f, o in r["outputs"].items():
        print(f"Output {f}: {o}" + ("  (EXISTS, export will ask before overwriting)" if Path(o).exists() else ""))
    for w in r["warnings"]:
        print("WARNING:", w)


def cmd_review(args) -> int:
    tools = require_tools()
    plan = load_plan(Path(args.plan))
    warnings, infos = validate(plan, tools)
    report = review_report(plan, warnings, infos)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_review(report)
    if args.write:
        out = Path(args.plan).with_suffix(".review.json")
        write_text(out, json.dumps(report, indent=2) + "\n", "review report", args.dry_run)
    return 0


# --------------------------------------------------------------------------
# FFmpeg command building
# --------------------------------------------------------------------------

def output_path(plan: dict, fmt: str) -> Path:
    out_dir = resolve(plan, plan.get("output_dir", "exports"))
    return out_dir / f"{plan['name']}_{fmt}.mp4"


def _filter_path(p: Path) -> str:
    # Escape for a single-quoted value inside an FFmpeg filtergraph.
    s = str(p).replace("\\", "\\\\").replace("'", "'\\''").replace(":", "\\:")
    return f"'{s}'"


def frame_filter(mode: str, w: int, h: int, cx: float, cy: float, inp: str, out: str, idx: int) -> str:
    if mode == "crop":
        return (f"[{inp}]scale={w}:{h}:force_original_aspect_ratio=increase,"
                f"crop={w}:{h}:(iw-{w})*{cx}:(ih-{h})*{cy},setsar=1[{out}]")
    if mode == "fit":
        return (f"[{inp}]scale={w}:{h}:force_original_aspect_ratio=decrease,"
                f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1[{out}]")
    # blur-pad: the same shot, blurred and filled behind the fitted frame.
    return (f"[{inp}]split=2[bg{idx}][fg{idx}];"
            f"[bg{idx}]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=20:2,eq=brightness=-0.08[bgb{idx}];"
            f"[fg{idx}]scale={w}:{h}:force_original_aspect_ratio=decrease[fgs{idx}];"
            f"[bgb{idx}][fgs{idx}]overlay=(W-w)/2:(H-h)/2,setsar=1[{out}]")


def build_command(plan: dict, infos: list[dict], fmt: str, tools: Tools, out: Path) -> list[str]:
    w, h = FORMATS[fmt]["w"], FORMATS[fmt]["h"]
    fps = plan.get("fps", 30)
    cmd = [tools.ffmpeg, "-hide_banner", "-nostdin", "-n"]  # -n: FFmpeg itself never overwrites
    parts: list[str] = []
    for i, info in enumerate(infos):
        d = info["out"] - info["in"]
        cmd += ["-ss", f"{info['in']:.3f}", "-t", f"{d:.3f}", "-i", info["source"]]
    n = len(infos)
    music = plan.get("music")
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(resolve(plan, music["file"]))]

    total = sum(i["out"] - i["in"] for i in infos)
    for i, info in enumerate(infos):
        clip = plan["clips"][i]
        p = info.get("probe", {})
        d = info["out"] - info["in"]
        mode = clip_framing(clip, fmt, p)
        parts.append(f"[{i}:v]fps={fps},setpts=PTS-STARTPTS[vraw{i}]")
        parts.append(frame_filter(mode, w, h, clip.get("crop_x", 0.5), clip.get("crop_y", 0.5), f"vraw{i}", f"v{i}", i))
        vol = clip.get("volume_db", 0)
        if p.get("has_audio", True) and not clip.get("mute"):
            parts.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,"
                         f"volume={vol}dB,apad,atrim=0:{d:.3f}[a{i}]")
        else:
            parts.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{d:.3f}[a{i}]")
    concat_in = "".join(f"[v{i}][a{i}]" for i in range(n))
    parts.append(f"{concat_in}concat=n={n}:v=1:a=1[vcat][acat]")

    vlast = "vcat"
    caps = plan.get("captions")
    if caps and caps.get("burn"):
        size = caps.get("font_size", 16 if fmt == "9x16" else 22)
        # libass measures SRT styles on a 288-line canvas, whatever the video size.
        # 9:16 default (~70) keeps captions above the Reels/Shorts button area.
        margin = caps.get("margin_v", 70 if fmt == "9x16" else 18)
        style = f"FontName={caps.get('font', 'Helvetica')},Fontsize={size},Bold=1,Outline=2,Shadow=0,Alignment=2,MarginV={margin}"
        parts.append(f"[vcat]subtitles=filename={_filter_path(resolve(plan, caps['srt']))}:"
                     f"original_size={w}x{h}:force_style='{style}'[vsub]")
        vlast = "vsub"
    parts.append(f"[{vlast}]format=yuv420p[vout]")

    if music:
        mi = n
        mvol = music.get("volume_db", -18)
        fin, fout = music.get("fade_in", 1.0), music.get("fade_out", 2.0)
        mstart = music.get("start", 0)
        parts.append(f"[{mi}:a]aresample=48000,aformat=channel_layouts=stereo,atrim={mstart}:{mstart + total:.3f},"
                     f"asetpts=PTS-STARTPTS,volume={mvol}dB,afade=t=in:d={fin},"
                     f"afade=t=out:st={max(0, total - fout):.3f}:d={fout}[mus]")
        if music.get("duck", True):
            parts.append("[acat]asplit=2[voice][side]")
            parts.append("[mus][side]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[musd]")
            parts.append("[voice][musd]amix=inputs=2:duration=first:normalize=0[amix]")
        else:
            parts.append("[acat][mus]amix=inputs=2:duration=first:normalize=0[amix]")
        alast = "amix"
    else:
        alast = "acat"
    parts.append(f"[{alast}]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")

    enc = plan.get("encoder", "libx264")
    if enc == "h264_videotoolbox":
        venc = ["-c:v", "h264_videotoolbox", "-b:v", "12M" if fmt == "9x16" else "10M", "-profile:v", "high"]
    else:
        venc = ["-c:v", "libx264", "-preset", plan.get("preset", "medium"), "-crf", str(plan.get("crf", 18)), "-profile:v", "high"]
    cmd += ["-filter_complex", ";".join(parts), "-map", "[vout]", "-map", "[aout]", *venc,
            "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-t", f"{total:.3f}", str(out)]
    return cmd


def cmd_export(args) -> int:
    tools = require_tools()
    plan = load_plan(Path(args.plan))
    warnings, infos = validate(plan, tools)
    report = review_report(plan, warnings, infos)
    print_review(report)
    fmts = plan.get("formats", ["9x16"]) if args.format == "plan" else (list(FORMATS) if args.format == "both" else [args.format])
    if plan.get("encoder") == "h264_videotoolbox" and "h264_videotoolbox" not in tools.encoders:
        raise PlanError("encoder h264_videotoolbox is not available in this FFmpeg build; remove it to use libx264")
    if args.expect_hash and args.expect_hash != report["plan_hash"]:
        raise PlanError(f"plan changed since review: expected hash {args.expect_hash}, now {report['plan_hash']}")

    done = []
    for fmt in fmts:
        out = output_path(plan, fmt)
        cmd = build_command(plan, infos, fmt, tools, out)
        print(f"\n--- {FORMATS[fmt]['label']} -> {out}")
        if args.show_command or args.dry_run:
            print(shlex.join(cmd))
        if args.dry_run:
            guard_write(out, f"{fmt} export", dry_run=True)
            continue
        try:
            guard_write(out, f"{fmt} export ({report['total_duration']:.1f}s, plan {report['plan_hash']})", dry_run=False)
        except Aborted as e:
            print(f"skipped: {e}")
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(out.stem + ".partial.mp4")
        if tmp.exists():
            tmp.unlink()  # our own leftover from an interrupted run
        cmd[-1] = str(tmp)
        res = subprocess.run(cmd)
        if res.returncode != 0:
            if tmp.exists():
                tmp.unlink()
            print(f"FFmpeg failed for {fmt} (exit {res.returncode}). Nothing was written.")
            return res.returncode
        os.replace(tmp, out)
        done.append(str(out))
        print(f"exported {out}")
    if done:
        print("\nDone:", *done, sep="\n  ")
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
        text += " " + " ".join(c.get("label", "") + " " + c.get("note", "") for c in plan.get("clips", []))
        text += " " + str(plan.get("notes", ""))
        if duration is None:
            try:
                tools = require_tools()
                _, infos = validate(plan, tools)
                duration = sum(i["out"] - i["in"] for i in infos)
            except (PlanError, SystemExit) as e:
                print(f"(could not measure plan duration: {e})", file=sys.stderr)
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
        print("Next: reeledit.py music prompt ...  drafts an ElevenLabs Music prompt for you to paste.")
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
    ap = argparse.ArgumentParser(prog="reeledit", description=__doc__.split("\n\n")[0])
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("doctor", help="detect Python, FFmpeg, FFprobe and required filters")
    s.set_defaults(func=cmd_doctor)

    s = sub.add_parser("probe", help="show duration, size, fps and audio for media files")
    s.add_argument("files", nargs="+")
    s.set_defaults(func=cmd_probe)

    s = sub.add_parser("init", help="draft an edit plan JSON from source clips")
    s.add_argument("sources", nargs="+")
    s.add_argument("-o", "--output", required=True, help="plan file to write, e.g. projects/ep03/edit.json")
    s.add_argument("--name", required=True, help="output base name, e.g. ep03-anger")
    s.add_argument("--theme", default="gita", help="gita, tao, buddhism or general")
    s.add_argument("--style", default="story", choices=STYLES)
    s.add_argument("--formats", nargs="+", default=["9x16", "16x9"], choices=list(FORMATS))
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("review", help="validate a plan and print the timeline for review")
    s.add_argument("plan")
    s.add_argument("--json", action="store_true", help="print the review as JSON")
    s.add_argument("--write", action="store_true", help="save <plan>.review.json next to the plan")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(func=cmd_review)

    s = sub.add_parser("export", help="render the plan (asks before every export and overwrite)")
    s.add_argument("plan")
    s.add_argument("--format", default="plan", choices=["plan", "both", *FORMATS])
    s.add_argument("--dry-run", action="store_true", help="print the FFmpeg commands; write nothing")
    s.add_argument("--show-command", action="store_true")
    s.add_argument("--expect-hash", help="refuse to export if the plan changed since this review hash")
    s.set_defaults(func=cmd_export)

    s = sub.add_parser("music", help="music-mood recommendations and ElevenLabs prompt drafts")
    s.add_argument("action", choices=["suggest", "prompt"])
    s.add_argument("--plan")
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
