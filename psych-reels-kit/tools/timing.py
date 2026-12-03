#!/usr/bin/env python3
"""Word timings for a Psych Story Reel -> <project>/words.json

  python3 tools/timing.py <project-dir>                 voice file if present, else an estimate
  python3 tools/timing.py <project-dir> --audio v.m4a   use this narration (mp's own recording or a TTS file)
  python3 tools/timing.py <project-dir> --estimate      ignore audio, estimate at project "wpm" (default 140)

With a voice: uses faster-whisper or openai-whisper word timestamps when installed (aligned back to the
script's words, so captions keep the script's spelling); otherwise spreads the words over the speech
span found by ffmpeg (about +/-0.2 s per word: fine for a preview, install whisper for the final).
"""
import difflib, json, os, re, subprocess, sys

def clean(w): return re.sub(r"[^a-z0-9']", "", w.lower())

def syll(w):
    w = clean(w) or "a"
    if w.isdigit(): return 2 * len(w)
    n = len(re.findall(r"[aeiouy]+", w)); n -= 1 if w.endswith("e") and n > 1 else 0
    return max(1, n)

def script_words(P):
    out = []
    for i, line in enumerate(P["lines"]):
        for w in line.split():
            out.append({"w": w, "line": i})
    return out

def pause_after(w, last_in_line):
    if re.search(r"[.!?…]$", w): return 0.34
    if re.search(r"[,;:—-]$", w): return 0.16
    return 0.06 if last_in_line else 0.0

def estimate(SW, wpm=140, start=0.25, span=None):
    per = 60.0 / wpm / 1.45  # seconds per syllable at this pace
    dur = [syll(x["w"]) * per for x in SW]
    gaps = [pause_after(x["w"], k + 1 == len(SW) or SW[k + 1]["line"] != x["line"]) for k, x in enumerate(SW)]
    total = sum(dur) + sum(gaps[:-1])
    k = (span / total) if span else 1.0
    t = start
    for x, d, g in zip(SW, dur, gaps):
        x["s"] = round(t, 3); t += d * k; x["e"] = round(t, 3); t += g * k
    return SW

def speech_span(audio):
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio]).decode().strip())
    log = subprocess.run(["ffmpeg", "-i", audio, "-af", "silencedetect=n=-38dB:d=0.25", "-f", "null", "-"], capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    a = ends[0] if starts and starts[0] < 0.05 and ends else 0.0
    b = starts[-1] if starts and (not ends or starts[-1] > ends[-1]) else dur
    return a, b, dur

def whisper_words(audio):
    try:
        from faster_whisper import WhisperModel
        m = WhisperModel(os.environ.get("WHISPER_MODEL", "small.en"), compute_type="int8")
        segs, _ = m.transcribe(audio, word_timestamps=True)
        return [{"w": w.word.strip(), "s": w.start, "e": w.end} for s in segs for w in s.words]
    except ImportError:
        pass
    try:
        import whisper
        m = whisper.load_model(os.environ.get("WHISPER_MODEL", "small.en"))
        r = m.transcribe(audio, word_timestamps=True)
        return [{"w": w["word"].strip(), "s": w["start"], "e": w["end"]} for s in r["segments"] for w in s["words"]]
    except ImportError:
        return None

def align(SW, HW):
    a = [clean(x["w"]) for x in SW]; b = [clean(x["w"]) for x in HW]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for i, j, n in sm.get_matching_blocks():
        for k in range(n):
            SW[i + k]["s"], SW[i + k]["e"] = round(HW[j + k]["s"], 3), round(HW[j + k]["e"], 3)
    # interpolate the unmatched ones
    known = [k for k, x in enumerate(SW) if "s" in x]
    for k, x in enumerate(SW):
        if "s" in x: continue
        prv = max([q for q in known if q < k], default=None); nxt = min([q for q in known if q > k], default=None)
        t0 = SW[prv]["e"] if prv is not None else 0.2
        t1 = SW[nxt]["s"] if nxt is not None else t0 + 0.4 * (k - (prv or 0))
        lo = prv if prv is not None else -1; hi = nxt if nxt is not None else len(SW)
        f0 = (k - lo) / (hi - lo); f1 = (k - lo + 1) / (hi - lo) - 0.02
        x["s"], x["e"] = round(t0 + (t1 - t0) * f0, 3), round(t0 + (t1 - t0) * f1, 3)
    return SW

def main():
    if len(sys.argv) < 2: print(__doc__); sys.exit(1)
    proj = os.path.abspath(sys.argv[1]); args = sys.argv[2:]
    P = json.load(open(os.path.join(proj, "project.json")))
    SW = script_words(P)
    audio = None
    if "--audio" in args: audio = os.path.abspath(args[args.index("--audio") + 1])
    elif "--estimate" not in args:
        for name in [P.get("voice")] + [f"voice.{e}" for e in ("wav", "mp3", "m4a", "aac")]:
            if name and os.path.exists(os.path.join(proj, name)): audio = os.path.join(proj, name); break
    if audio:
        HW = whisper_words(audio)
        if HW:
            SW = align(SW, HW); src = "whisper"
        else:
            a, b, _ = speech_span(audio); SW = estimate(SW, start=a, span=b - a); src = "audio-span estimate (install faster-whisper for exact timing)"
        P["voice"] = os.path.relpath(audio, proj)
    else:
        SW = estimate(SW, wpm=P.get("wpm", 140)); src = f"estimate at {P.get('wpm', 140)} wpm (no voice)"
    json.dump({"source": src, "audio": os.path.relpath(audio, proj) if audio else None, "words": SW}, open(os.path.join(proj, "words.json"), "w"), indent=1)
    print(f"words.json: {len(SW)} words, ends {SW[-1]['e']:.2f} s, source: {src}")

if __name__ == "__main__":
    main()
