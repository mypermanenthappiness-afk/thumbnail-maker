"""Tests for reeledit. Run: python3 -m pytest tests -q

Integration tests make tiny synthetic clips with FFmpeg's lavfi sources in a
temp directory; nothing outside that directory is written.
"""
import builtins
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reeledit as r  # noqa: E402

TOOLS = r.detect_tools()
needs_ffmpeg = pytest.mark.skipif(not (TOOLS.ffmpeg and TOOLS.ffprobe), reason="ffmpeg/ffprobe not installed")


def make_clip(path: Path, w: int, h: int, secs: float, audio: bool = True):
    cmd = [TOOLS.ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi",
           "-i", f"testsrc2=size={w}x{h}:rate=30:duration={secs}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={secs}", "-c:a", "aac"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-shortest", str(path)]
    subprocess.run(cmd, check=True)


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    # Treat the temp dir as the tool folder so writes there need no "outside" confirmation.
    monkeypatch.setattr(r, "TOOL_DIR", tmp_path)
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


def base_plan(tmp: Path, **extra):
    plan = {"version": 1, "name": "t1", "theme": "gita", "style": "story", "formats": ["9x16", "16x9"],
            "fps": 30, "output_dir": "exports", "clips": [{"source": "a.mp4", "in": 0, "out": 1.0, "label": "hook"}]}
    plan.update(extra)
    p = tmp / "edit.json"
    p.write_text(json.dumps(plan))
    return p


def test_parse_version():
    assert r.parse_version("ffmpeg version 6.1.1-3ubuntu5 Copyright") == (6, 1, 1)
    assert r.parse_version("ffmpeg version n7.0 Copyright") == (7, 0)
    assert r.parse_version("ffmpeg version N-112233-gabc") is None


def test_validation_shape_errors(workdir):
    p = base_plan(workdir, version=2, name="bad name", formats=["4x3"])
    with pytest.raises(r.PlanError) as e:
        r.validate(r.load_plan(p))
    msg = str(e.value)
    assert "version" in msg and "name" in msg and "formats" in msg and "not found" in msg


def test_out_before_in_rejected(workdir):
    (workdir / "a.mp4").write_bytes(b"")
    p = base_plan(workdir, clips=[{"source": "a.mp4", "in": 2, "out": 1}])
    with pytest.raises(r.PlanError, match="must be after"):
        r.validate(r.load_plan(p))


def test_plan_hash_changes_with_edit(workdir):
    p = base_plan(workdir)
    h1 = r.plan_hash(r.load_plan(p))
    base_plan(workdir, name="t2")
    assert r.plan_hash(r.load_plan(p)) != h1


def test_music_recommendations_gita_story():
    rec = r.recommend_music("gita", "story", "anger at night on the phone", 60, r.load_moods())
    names = [m["name"] for m in rec["moods"]]
    assert "inner-conflict" in names
    assert rec["mix"]["volume_db"] == -16
    assert any("bansuri" in t["path"] for t in rec["library_tracks"])


def test_talking_head_quieter_and_prompt_has_no_vocals():
    moods = r.load_moods()
    rec = r.recommend_music("buddhism", "talking-head", "", 45, moods)
    assert rec["mix"]["volume_db"] <= -22
    prompt = r.draft_elevenlabs_prompt(rec, moods, None)
    assert "45 seconds" in prompt and "No vocals" in prompt and "spoken voice" in prompt


def test_guard_write_dry_run_writes_nothing(workdir, monkeypatch):
    asked = answers(monkeypatch)
    target = workdir / "x.txt"
    assert r.write_text(target, "hi", "test", dry_run=True) is False
    assert not target.exists() and asked == []


def test_guard_write_declined(workdir, monkeypatch):
    answers(monkeypatch, "n")
    with pytest.raises(r.Aborted):
        r.write_text(workdir / "x.txt", "hi", "test", dry_run=False)
    assert not (workdir / "x.txt").exists()


def test_overwrite_needs_second_confirmation(workdir, monkeypatch):
    f = workdir / "x.txt"
    f.write_text("old")
    answers(monkeypatch, "y", "n")
    with pytest.raises(r.Aborted):
        r.write_text(f, "new", "test", dry_run=False)
    assert f.read_text() == "old"
    answers(monkeypatch, "y", "y")
    r.write_text(f, "new", "test", dry_run=False)
    assert f.read_text() == "new"


def test_outside_folder_asks_first(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "TOOL_DIR", tmp_path / "inside")
    asked = answers(monkeypatch, "n")
    with pytest.raises(r.Aborted):
        r.write_text(tmp_path / "outside.txt", "x", "test", dry_run=False)
    assert "outside" in asked[0]


@needs_ffmpeg
def test_export_dry_run_and_real_export(workdir, monkeypatch, capsys):
    make_clip(workdir / "a.mp4", 1920, 1080, 1.5)
    make_clip(workdir / "b.mp4", 1080, 1920, 1.5, audio=False)
    subprocess.run([TOOLS.ffmpeg, "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=220:duration=1",
                    str(workdir / "m.mp3")], check=True)
    (workdir / "c.srt").write_text("1\n00:00:00,000 --> 00:00:01,500\nHello: it's a test\n")
    clips = [{"source": "a.mp4", "in": 0.2, "out": 1.2, "label": "wide"},
             {"source": "b.mp4", "in": 0, "out": 1.0, "label": "tall", "framing_16x9": "fit"}]
    caps = {"srt": "c.srt", "burn": "subtitles" in TOOLS.filters}
    p = base_plan(workdir, clips=clips, music={"file": "m.mp3", "volume_db": -18}, captions=caps)

    asked = answers(monkeypatch)
    assert r.main(["export", str(p), "--dry-run", "--format", "both"]) == 0
    assert asked == [] and not (workdir / "exports").exists()
    assert "-filter_complex" in capsys.readouterr().out

    answers(monkeypatch, "y", "n")  # export 9x16, decline 16x9
    assert r.main(["export", str(p), "--format", "both"]) == 0
    v = workdir / "exports" / "t1_9x16.mp4"
    assert v.exists() and not (workdir / "exports" / "t1_16x9.mp4").exists()
    info = r.probe(v, TOOLS)
    assert (info["width"], info["height"]) == (1080, 1920) and info["has_audio"]
    assert abs(info["duration"] - 2.0) < 0.15

    answers(monkeypatch, "y", "y")
    assert r.main(["export", str(p), "--format", "16x9"]) == 0
    info = r.probe(workdir / "exports" / "t1_16x9.mp4", TOOLS)
    assert (info["width"], info["height"]) == (1920, 1080)

    mtime = v.stat().st_mtime
    answers(monkeypatch, "y", "n")  # confirm export, refuse overwrite
    r.main(["export", str(p), "--format", "9x16"])
    assert v.stat().st_mtime == mtime


@needs_ffmpeg
def test_expect_hash_blocks_changed_plan(workdir, monkeypatch):
    make_clip(workdir / "a.mp4", 1080, 1920, 1.2)
    p = base_plan(workdir)
    answers(monkeypatch)
    assert r.main(["export", str(p), "--dry-run", "--expect-hash", "000000000000"]) == 2


@needs_ffmpeg
def test_review_reports_out_of_range(workdir):
    make_clip(workdir / "a.mp4", 1080, 1920, 1.0)
    p = base_plan(workdir, clips=[{"source": "a.mp4", "in": 0, "out": 5}])
    with pytest.raises(r.PlanError, match="past the end"):
        r.validate(r.load_plan(p), TOOLS)
