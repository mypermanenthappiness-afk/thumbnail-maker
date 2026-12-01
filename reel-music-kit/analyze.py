"""Read a reel's captions, work out what it says, and plan music around it.

Used by `bgmusic.py analyze` and `bgmusic.py auto`. Standard library only; no
network. The meaning model is a transparent keyword lexicon kept in
moods.json -> "meaning", so you (and Claude) can read and correct it. Claude
should still read the captions itself and override anything that's wrong in
the generated plan before it's previewed.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROLES = ("hook", "problem", "question", "turn", "teaching", "verse", "cta")


# --------------------------------------------------------------------------
# Captions -> timed words -> sentences
# --------------------------------------------------------------------------

def _ts(s: str) -> float:
    h, m, rest = s.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(rest)


def read_captions(path: Path, tempo: float = 1.0) -> list[dict]:
    """Return timed words [{text, start, end}] in reel time.

    Accepts .srt (any chunk size; words inside a chunk are spread evenly
    across it) or a words JSON ({"words": [{"text","start","end","type"?}]},
    e.g. an ElevenLabs alignment). tempo divides JSON times, for a voice that
    was sped up after alignment (EP02: 1.06).
    """
    text = path.read_text(encoding="utf-8-sig")
    words: list[dict] = []
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        items = data["words"] if isinstance(data, dict) else data
        for w in items:
            if w.get("type", "word") != "word" or not str(w.get("text", "")).strip():
                continue
            words.append({"text": str(w["text"]).strip(), "start": w["start"] / tempo, "end": w["end"] / tempo})
        return words
    blocks = re.split(r"\n\s*\n", text.strip())
    for b in blocks:
        lines = [l for l in b.splitlines() if l.strip()]
        tl = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if tl is None:
            continue
        a, _, z = lines[tl].partition("-->")
        start, end = _ts(a), _ts(z.split()[0])
        toks = " ".join(lines[tl + 1:]).split()
        toks = [re.sub(r"<[^>]+>", "", t) for t in toks]
        toks = [t for t in toks if t]
        if not toks:
            continue
        step = (end - start) / len(toks)
        for i, t in enumerate(toks):
            words.append({"text": t, "start": round(start + i * step, 3), "end": round(start + (i + 1) * step, 3)})
    words.sort(key=lambda w: w["start"])
    return words


def sentences(words: list[dict]) -> list[dict]:
    out, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.?!][\"')\]]*$", w["text"]) or len(cur) >= 30:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [{"text": " ".join(w["text"] for w in s), "start": s[0]["start"], "end": s[-1]["end"], "words": s}
            for s in out]


# --------------------------------------------------------------------------
# Meaning
# --------------------------------------------------------------------------

def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9' ]+", " ", s.lower().replace("’", "'")).strip()


def _hits(text: str, phrases: list[str]) -> list[str]:
    t = f" {_norm(text)} "
    return [p for p in phrases if f" {_norm(p)} " in t]


def classify(sents: list[dict], lex: dict, duration: float) -> list[dict]:
    rows = []
    for i, s in enumerate(sents):
        roles = {r: _hits(s["text"], lex.get(r, [])) for r in ("problem", "turn", "teaching", "verse", "cta")}
        tags = [r for r, h in roles.items() if h]
        if s["text"].rstrip().endswith("?") or "?" in s["text"]:
            tags.append("question")
        if s["start"] < min(6.0, duration * 0.08):
            tags.insert(0, "hook")
        rows.append({**{k: s[k] for k in ("text", "start", "end")}, "tags": tags,
                     "hits": {r: h for r, h in roles.items() if h}, "words": s["words"]})
    return rows


def _phrase_time(row: dict, phrase: str) -> float:
    """Start time of the first word of `phrase` inside the sentence, else the sentence start."""
    target = _norm(phrase).split()
    ws = [_norm(w["text"]) for w in row["words"]]
    for i in range(len(ws) - len(target) + 1):
        if ws[i:i + len(target)] == target:
            return row["words"][i]["start"]
    return row["start"]


def find_turn(rows: list[dict], duration: float) -> dict | None:
    """The moment the reel turns from problem to answer, or None for a calm reel."""
    best, best_score = None, 0.0
    for i, r in enumerate(rows):
        pos = r["start"] / duration if duration else 0
        if not 0.15 <= pos <= 0.75:
            continue
        before = rows[max(0, i - 6):i]
        after = rows[i + 1:i + 7]
        score = 3.0 * len(r["hits"].get("turn", []))
        score += 0.6 * sum(1 for x in before if "problem" in x["tags"] or "question" in x["tags"])
        score += 0.6 * sum(1 for x in after if {"teaching", "verse"} & set(x["tags"]))
        score -= 0.5 * sum(1 for x in after if "problem" in x["tags"])
        if i and "question" in rows[i - 1]["tags"]:
            score += 1.0
        if r["hits"].get("turn"):
            score += 1.0
        if score > best_score:
            best, best_score = i, score
    if best is None or best_score < 3.0:
        return None
    r = rows[best]
    phrase = (r["hits"].get("turn") or [None])[0]
    t = _phrase_time(r, phrase) if phrase else r["start"]
    return {"index": best, "time": round(t, 2), "line": r["text"], "phrase": phrase, "score": round(best_score, 1)}


def analyze(caption_path: Path, duration: float, theme: str, style: str, moods: dict, tempo: float = 1.0) -> dict:
    lex = moods.get("meaning", {})
    words = read_captions(caption_path, tempo)
    if not words:
        raise ValueError(f"no words found in {caption_path}")
    rows = classify(sentences(words), lex, duration)
    turn = find_turn(rows, duration)
    cta_start = next((r["start"] for r in rows if "cta" in r["tags"] and r["start"] > duration * 0.7), None)
    text_all = " ".join(r["text"] for r in rows)
    if turn:
        pre = " ".join(r["text"] for r in rows[:turn["index"]])
        post = " ".join(r["text"] for r in rows[turn["index"]:])
    else:
        pre, post = "", text_all
    # Natural seams for cutting music: sentence starts (stage markers count double).
    seams = [{"time": r["start"], "line": r["text"],
              "marker": bool(re.match(r"(?i)\s*(stage|step|part|number|first|second|third|one|two|three)\b", r["text"]))}
             for r in rows[1:]]
    return {
        "captions": str(caption_path), "duration": duration, "theme": theme, "style": style,
        "shape": "problem-solution" if turn else "calm",
        "turn": turn, "cta_start": cta_start,
        "lines": [{k: r[k] for k in ("start", "end", "text", "tags")} for r in rows],
        "mood_text": {"before_turn": pre, "after_turn": post, "all": text_all},
        "seams": seams,
    }


# --------------------------------------------------------------------------
# Music decisions
# --------------------------------------------------------------------------

def audible_windows(measure, track: Path, length: float, step: float = 2.0) -> list[tuple[float, float | None]]:
    out, t = [], 0.0
    while t < length - 0.5:
        out.append((t, measure(track, t, step)))
        t += step
    return out


def audible_region(windows: list[tuple[float, float | None]], until: float | None) -> tuple[float, float] | None:
    """Longest run of windows that phone speakers can hear, within 10 LU of the loudest."""
    vals = [v for t, v in windows if v is not None and (until is None or t < until)]
    if not vals:
        return None
    floor = max(vals) - 10
    best, cur = None, None
    for t, v in windows:
        if until is not None and t >= until:
            break
        if v is not None and v >= floor:
            cur = (cur[0], t + 2.0) if cur else (t, t + 2.0)
            if best is None or cur[1] - cur[0] > best[1] - best[0]:
                best = cur
        else:
            cur = None
    if best and until is not None:
        best = (best[0], min(best[1], until))
    return best


def plan_waves(need: float, region: tuple[float, float], xf: float, seams: list[dict]) -> list[list[float]]:
    """Cover `need` seconds with rising waves cut from `region`, seams on caption lines.

    Every wave ends at the region's end, so each one climbs to the track's peak.
    """
    r0, r1 = region
    R = r1 - r0
    if need <= R:
        return [[round(r1 - need, 2), round(r1, 2)]]
    n = math.ceil((need - xf) / (R - xf))
    total = need + xf * (n - 1)
    cuts, prev = [], 0.0
    for k in range(1, n):
        ideal = need * k / n
        cands = [s for s in seams if prev + 4 < s["time"] < need - 4]
        if cands:
            pick = min(cands, key=lambda s: abs(s["time"] - ideal) - (1.5 if s["marker"] else 0))
            if abs(pick["time"] - ideal) <= R * 0.35:
                ideal = pick["time"]
        cuts.append(ideal)
        prev = ideal
    bounds = [0.0] + cuts + [need]
    sections = []
    for k in range(n):
        length = bounds[k + 1] - bounds[k] + (xf / 2 if k > 0 else 0) + (xf / 2 if k < n - 1 else 0)
        length = min(length, R)
        sections.append([round(r1 - length, 2), round(r1, 2)])
    return sections


def pick_track(moods: dict, role: str, theme: str, style: str, tool_dir: Path) -> dict | None:
    for t in moods.get("library", []):
        if t.get("role") == role and theme in t.get("themes", []) and style in t.get("styles", []) \
                and not t.get("derived") and (tool_dir / t["path"]).is_file():
            return t
    return None


# --------------------------------------------------------------------------
# ElevenLabs brief for a brand-new track
# --------------------------------------------------------------------------

def _mmss(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def elevenlabs_brief(a: dict, moods: dict, rec_pre: dict, rec_post: dict) -> dict:
    th = moods["themes"].get(a["theme"], moods["themes"]["general"])
    dur = a["duration"]
    post = moods["moods"][rec_post["moods"][0]["name"]]
    speech_gap = "Leave space in the 1-4 kHz range for a spoken voice; keep the melody simple under speech."
    phone = "Must be clearly audible on phone speakers from the first second: use mid-range instruments in the opening, not only sub-bass."
    secs = []
    if a["turn"]:
        pre = moods["moods"][rec_pre["moods"][0]["name"]]
        t = a["turn"]["time"]
        cta = a["cta_start"] if a["cta_start"] and a["cta_start"] > t + 8 else None
        secs.append(("Tension", 0, t - 3, [pre["description"], *pre["instruments"][:2], "restless pulse that builds steadily"],
                     ["calm resolution", "silence at the start"]))
        secs.append(("Riser into the turn", t - 3, t, ["3-second rising swell", "breath held", "lift into the downbeat"],
                     ["drum fill", "drop"]))
        end_sol = cta or dur
        secs.append(("Answer", t, end_sol, [post["description"], *post["instruments"][:2],
                                            f"swell lands exactly at {_mmss(t)}, warm and open"], ["tension pulse"]))
        if cta:
            secs.append(("Outro", cta, dur, ["soft", "breathing out", "sustained final note"], ["new melody"]))
        arc = (f"0:00-{_mmss(t - 3)} {pre['description']}, building; {_mmss(t - 3)}-{_mmss(t)} a rising swell; "
               f"exactly at {_mmss(t)} the mood turns to {post['description']} with {post['instruments'][0]}"
               + (f"; from {_mmss(cta)} soft outro" if cta else "") + ".")
        bpm = pre["bpm"]
    else:
        secs.append(("Bed", 0, dur, [post["description"], *post["instruments"][:2], "steady"], ["sudden changes"]))
        arc = f"0:00-{_mmss(dur)} {post['description']}, steady throughout, gentle lift two-thirds through."
        bpm = post["bpm"]
    lines = [
        f"Instrumental background score, exactly {round(dur)} seconds, {bpm[0]}-{bpm[1]} BPM.",
        f"Structure: {arc}",
        f"Palette: {th['palette']}.",
        speech_gap, phone,
        "Clean ending on a sustained note at the very end, no long fade tail.",
        "No vocals, no lyrics, no chanting of real mantras. Original composition; do not imitate any existing song or film score.",
    ]
    plan = {
        "positive_global_styles": [th["palette"], "instrumental", "cinematic", "background score under narration"],
        "negative_global_styles": ["vocals", "lyrics", "chanting", "harsh drums", "sub-bass-only intro"],
        "sections": [{"section_name": n, "positive_local_styles": pos, "negative_local_styles": neg,
                      "duration_ms": int(round((e - s) * 1000)), "lines": []}
                     for n, s, e, pos, neg in secs if e - s > 0.5],
    }
    return {"prompt": "\n".join(lines), "composition_plan": plan}
