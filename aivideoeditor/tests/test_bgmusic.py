"""Tests for bgmusic. Run: python3 -m pytest tests -q

Integration tests make tiny synthetic media with FFmpeg's lavfi sources in a
temp directory; nothing outside that directory is written.
"""
import builtins
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bgmusic as b  # noqa: E402

TOOLS = b.detect_tools()
needs_ffmpeg = pytest.mark.skipif(not (TOOLS.ffmpeg and TOOLS.ffprobe), reason="ffmpeg/ffprobe not installed")


def ff(*args):
    subprocess.run([TOOLS.ffmpeg, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def make_reel(path: Path, secs=3.0, audio=True, subs: Path | None = None):
    args = ["-f", "lavfi", "-i", f"testsrc2=size=1080x1920:rate=30:duration={secs}"]
    if audio:
        args += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={secs}"]
    if subs:
        args += ["-i", str(subs)]
    args += ["-map", "0:v"] + (["-map", "1:a", "-c:a", "aac"] if audio else [])
    if subs:
        args += ["-map", f"{2 if audio else 1}:s", "-c:s", "mov_text"]
    ff(*args, "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path))


def stream_md5(path: Path, sel: str) -> str:
    out = subprocess.run([TOOLS.ffmpeg, "-loglevel", "error", "-i", str(path), "-map", sel, "-c", "copy",
                          "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout
    return out.strip()


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    # Treat the temp dir as the tool folder so writes there need no "outside" confirmation.
    monkeypatch.setattr(b, "TOOL_DIR", tmp_path)
    return tmp_path


def answers(monkeypatch, *replies):
    it = iter(replies)
    asked = []

    def fake_input(prompt=""):
        asked.append(prompt)
        try:
            return next(it)
        except StopIteration:
            raise EOFError
    monkeypatch.setattr(builtins, "input", fake_input)
    return asked


def write_plan(tmp: Path, music=None, **extra):
    plan = {"version": 2, "name": "out1", "theme": "gita", "style": "story", "reel": "reel.mp4",
            "output_dir": "exports", "music": {"file": "m.mp3", "volume_db": -18, **(music or {})}}
    plan.update(extra)
    p = tmp / "music.json"
    p.write_text(json.dumps(plan))
    return p


def test_parse_version():
    assert b.parse_version("ffmpeg version 6.1.1-3ubuntu5 Copyright") == (6, 1, 1)
    assert b.parse_version("ffmpeg version n7.0 Copyright") == (7, 0)
    assert b.parse_version("ffmpeg version N-112233-gabc") is None


def test_shape_errors(workdir):
    p = write_plan(workdir, version=1, name="bad name")
    with pytest.raises(b.PlanError) as e:
        b.validate(b.load_plan(p))
    msg = str(e.value)
    assert "version" in msg and "name" in msg and "reel not found" in msg and "music.file not found" in msg


def test_reel_editing_fields_rejected(workdir):
    for f in ("reel.mp4", "m.mp3"):
        (workdir / f).write_bytes(b"")
    p = write_plan(workdir, captions={"srt": "x.srt"}, clips=[], formats=["16x9"])
    with pytest.raises(b.PlanError) as e:
        b.validate(b.load_plan(p))
    assert "'captions' is not supported" in str(e.value) and "'clips'" in str(e.value)


def test_never_overwrites_source_reel(workdir):
    (workdir / "m.mp3").write_bytes(b"")
    (workdir / "out1.mp4").write_bytes(b"")
    p = write_plan(workdir, reel="out1.mp4", output_dir=".")
    with pytest.raises(b.PlanError, match="overwrite the source reel"):
        b.validate(b.load_plan(p))


def test_plan_hash_changes_with_edit(workdir):
    p = write_plan(workdir)
    h1 = b.plan_hash(b.load_plan(p))
    write_plan(workdir, music={"volume_db": -20})
    assert b.plan_hash(b.load_plan(p)) != h1


def test_music_recommendations_gita_story():
    rec = b.recommend_music("gita", "story", "anger at night on the phone", 60, b.load_moods())
    assert "inner-conflict" in [m["name"] for m in rec["moods"]]
    assert rec["mix"]["volume_db"] == -16
    assert any("bansuri" in t["path"] for t in rec["library_tracks"])


def test_talking_head_quieter_and_prompt_has_no_vocals():
    moods = b.load_moods()
    rec = b.recommend_music("tao", "talking-head", "", 45, moods)
    assert rec["mix"]["volume_db"] <= -22
    prompt = b.draft_elevenlabs_prompt(rec, moods, None)
    assert "45 seconds" in prompt and "No vocals" in prompt and "spoken voice" in prompt
    assert "bansuri" not in prompt


def test_dry_run_writes_nothing(workdir, monkeypatch):
    asked = answers(monkeypatch)
    assert b.write_text(workdir / "x.txt", "hi", "test", dry_run=True) is False
    assert not (workdir / "x.txt").exists() and asked == []


def test_overwrite_needs_second_confirmation(workdir, monkeypatch):
    f = workdir / "x.txt"
    f.write_text("old")
    answers(monkeypatch, "y", "n")
    with pytest.raises(b.Aborted):
        b.write_text(f, "new", "test", dry_run=False)
    assert f.read_text() == "old"
    answers(monkeypatch, "y", "y")
    b.write_text(f, "new", "test", dry_run=False)
    assert f.read_text() == "new"


def test_outside_folder_asks_first(tmp_path, monkeypatch):
    monkeypatch.setattr(b, "TOOL_DIR", tmp_path / "inside")
    asked = answers(monkeypatch, "n")
    with pytest.raises(b.Aborted):
        b.write_text(tmp_path / "outside.txt", "x", "test", dry_run=False)
    assert "outside" in asked[0]


@needs_ffmpeg
def test_export_leaves_video_and_subtitles_untouched(workdir, monkeypatch, capsys):
    srt = workdir / "c.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:02,000\nHello\n")
    make_reel(workdir / "reel.mp4", secs=3.0, subs=srt)
    ff("-f", "lavfi", "-i", "sine=frequency=220:duration=1.2", str(workdir / "m.mp3"))  # short: must loop
    p = write_plan(workdir, music={"at": 0.5, "fade_in": 0.2, "fade_out": 0.5, "duck": "medium"})

    asked = answers(monkeypatch)
    assert b.main(["export", str(p), "--dry-run"]) == 0
    assert asked == [] and not (workdir / "exports").exists()
    assert "-c:v copy" in capsys.readouterr().out

    answers(monkeypatch, "y")
    assert b.main(["export", str(p)]) == 0
    out = workdir / "exports" / "out1.mp4"
    src, dst = b.probe(workdir / "reel.mp4", TOOLS), b.probe(out, TOOLS)
    assert stream_md5(workdir / "reel.mp4", "0:v") == stream_md5(out, "0:v")  # picture bit-identical
    assert stream_md5(workdir / "reel.mp4", "0:s") == stream_md5(out, "0:s")  # subtitle track identical
    assert (dst["width"], dst["height"]) == (src["width"], src["height"])
    assert abs(dst["duration"] - src["duration"]) < 0.1 and dst["has_audio"]
    assert stream_md5(workdir / "reel.mp4", "0:a") != stream_md5(out, "0:a")  # music was mixed in

    mtime = out.stat().st_mtime
    answers(monkeypatch, "y", "n")  # confirm export, refuse overwrite
    assert b.main(["export", str(p)]) == 3
    assert out.stat().st_mtime == mtime


@needs_ffmpeg
def test_silent_reel_gets_music_only(workdir, monkeypatch):
    make_reel(workdir / "reel.mp4", secs=2.0, audio=False)
    ff("-f", "lavfi", "-i", "sine=frequency=220:duration=5", str(workdir / "m.mp3"))
    p = write_plan(workdir)
    answers(monkeypatch, "y")
    assert b.main(["export", str(p)]) == 0
    out = workdir / "exports" / "out1.mp4"
    assert b.probe(out, TOOLS)["has_audio"]
    assert stream_md5(workdir / "reel.mp4", "0:v") == stream_md5(out, "0:v")


@needs_ffmpeg
def test_expect_hash_blocks_changed_plan(workdir, monkeypatch):
    make_reel(workdir / "reel.mp4", secs=1.0)
    ff("-f", "lavfi", "-i", "sine=duration=2", str(workdir / "m.mp3"))
    p = write_plan(workdir)
    answers(monkeypatch)
    assert b.main(["export", str(p), "--dry-run", "--expect-hash", "000000000000"]) == 2


@needs_ffmpeg
def test_music_times_checked_against_reel(workdir):
    make_reel(workdir / "reel.mp4", secs=1.0)
    ff("-f", "lavfi", "-i", "sine=duration=2", str(workdir / "m.mp3"))
    p = write_plan(workdir, music={"at": 0.2, "until": 4})
    with pytest.raises(b.PlanError, match="past the end of the reel"):
        b.validate(b.load_plan(p), TOOLS)


@needs_ffmpeg
def test_switch_crossfades_tension_into_solution(workdir, monkeypatch, capsys):
    make_reel(workdir / "reel.mp4", secs=4.0)
    ff("-f", "lavfi", "-i", "sine=frequency=110:duration=5", str(workdir / "m.mp3"))     # tense bed
    ff("-f", "lavfi", "-i", "sine=frequency=660:duration=1.5", str(workdir / "s.mp3"))   # solution bed, must loop
    p = write_plan(workdir, music={"at": 0, "fade_in": 0.2, "duck": False},
                   switch={"at": 2.0, "file": "s.mp3", "crossfade": 0.5, "volume_db": -16})
    plan = b.load_plan(p)
    warnings, d = b.validate(plan, TOOLS)
    assert d["until"] == 2.0 and d["switch"]["start"] == 1.5
    assert any("switch track" in w and "loop" in w for w in warnings)
    answers(monkeypatch)
    assert b.main(["export", str(p), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Switch: at 2.0s" in out and "[mus1][mus2]amix" in out
    answers(monkeypatch, "y")
    assert b.main(["export", str(p)]) == 0
    res = workdir / "exports" / "out1.mp4"
    assert stream_md5(workdir / "reel.mp4", "0:v") == stream_md5(res, "0:v")


def test_switch_rejects_music_until(workdir):
    for f in ("reel.mp4", "m.mp3", "s.mp3"):
        (workdir / f).write_bytes(b"")
    p = write_plan(workdir, music={"until": 3}, switch={"at": 2, "file": "s.mp3"})
    with pytest.raises(b.PlanError, match="leave music.until null"):
        b.validate(b.load_plan(p))


@needs_ffmpeg
def test_track_end_loops_only_the_tense_section(workdir, monkeypatch, capsys):
    make_reel(workdir / "reel.mp4", secs=4.0)
    ff("-f", "lavfi", "-i", "sine=frequency=110:duration=6", str(workdir / "m.mp3"))
    ff("-f", "lavfi", "-i", "sine=frequency=660:duration=6", str(workdir / "s.mp3"))
    p = write_plan(workdir, music={"at": 0, "fade_in": 0.2, "duck": False, "track_end": 1.0},
                   switch={"at": 3.0, "file": "s.mp3", "crossfade": 0.5})
    warnings, d = b.validate(b.load_plan(p), TOOLS)
    assert any("loop" in w for w in warnings)  # 1 s section must loop to fill 3 s
    answers(monkeypatch)
    assert b.main(["export", str(p), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "aloop=loop=-1" in out
    answers(monkeypatch, "y")
    assert b.main(["export", str(p)]) == 0
    assert stream_md5(workdir / "reel.mp4", "0:v") == stream_md5(workdir / "exports" / "out1.mp4", "0:v")
