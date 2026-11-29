#!/usr/bin/env python3
"""EP02 build: slow Ken Burns stills (mp style) + voice + word-synced captions -> MP4.

Usage: python3 build.py            (full render to renders/ep02.mp4)
       python3 build.py --preview  (contact sheet only, after a render)
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "assets")
OUT = os.path.join(HERE, "renders")
TMP = os.path.join(OUT, "tmp")
os.makedirs(TMP, exist_ok=True)

TEMPO = 1.06      # speed the voice slightly (101 s -> ~96 s, ~158 wpm)
XF = 0.35         # crossfade
LEAD = 0.12       # start each fade just before its first word
FPS = 30
TAIL = 1.6        # hold after the last word
W, H = 1080, 1920

words = json.load(open(os.path.join(A, "audio/words.json")))["words"]
words = [w for w in words if w["type"] == "word"]
for w in words:
    w["start"] /= TEMPO
    w["end"] /= TEMPO
END = words[-1]["end"] + TAIL

def at(i):  # start time of word index i (scaled)
    return words[i]["start"]

def find(seq, after=0.0):
    """time of first word of the phrase `seq` occurring after `after` (unscaled sec)."""
    toks = seq.lower().split()
    clean = lambda s: "".join(c for c in s.lower() if c.isalnum() or c == "'")
    for i in range(len(words) - len(toks) + 1):
        if words[i]["start"] * TEMPO < after:
            continue
        if all(clean(words[i + k]["text"]) == clean(toks[k]) for k in range(len(toks))):
            return words[i]["start"]
    raise SystemExit(f"phrase not found: {seq}")

# (image, cue phrase, focal x, focal y)   direction alternates in / out
SHOTS = [
    ("s01", None,                    0.50, 0.24),   # hook: fire around Aarav
    ("s02", "It's fuel",             0.50, 0.32),   # staircase of 8
    ("s03", "Stage one",             0.50, 0.24),   # the itch
    ("s04", "You think",             0.66, 0.30),   # hollow reflection
    ("s05", "Stage two",             0.45, 0.30),   # the chase
    ("s06", "Every hit",             0.42, 0.25),   # treadmill
    ("s07", "Stage three",           0.45, 0.22),   # rooftop
    ("s08", "That question is",      0.66, 0.25),   # Krishna in the door
    ("s09", "Stage four",            0.55, 0.32),   # witness by the river
    ("s10", "Just watch",            0.50, 0.50),   # red smoke -> gold
    ("s11", "Stage five",            0.50, 0.50),   # breath up the spine
    ("s11", "so give it",            0.50, 0.24),   #   second zoom on face
    ("s12", "real sleep",            0.45, 0.38),   # create
    ("s13", "Stage six",             0.50, 0.30),   # love
    ("s14", "Stage seven",           0.55, 0.48),   # giver
    ("s15", "And stage eight",       0.45, 0.22),   # ocean + Krishna
    ("s15", "Peace comes",           0.50, 0.55),   #   second zoom on still water
    ("s16", "The fire that",         0.45, 0.28),   # lamp
    ("s02", "Be honest",             0.50, 0.30),   # back to the staircase (loop)
]

starts = []
for img, cue, fx, fy in SHOTS:
    starts.append(0.0 if cue is None else max(0.0, find(cue, (starts[-1] if starts else 0) * TEMPO) - LEAD))

# ---------- titles (top) ----------
TITLES = [  # (from cue, until cue/None=end, small line, big line)
    (None, "Stage one", "", "8 STAGES\\NFROM DESIRE TO PEACE"),
    ("Stage one", "Stage two", "STAGE 1", "THE ITCH"),
    ("Stage two", "Stage three", "STAGE 2", "THE CHASE"),
    ("Stage three", "Stage four", "STAGE 3", "THE QUESTION"),
    ("Stage four", "Stage five", "STAGE 4", "THE WITNESS"),
    ("Stage five", "Stage six", "STAGE 5", "THE FUEL"),
    ("Stage six", "Stage seven", "STAGE 6", "LOVE"),
    ("Stage seven", "And stage eight", "STAGE 7", "THE GIVER"),
    ("And stage eight", "The fire that", "STAGE 8 · BHAGAVAD GITA 2.70", "THE OCEAN"),
    ("Be honest", None, "", "WHICH STAGE\\NARE YOU ON?"),
]

def ts(t):
    t = max(0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

KEY = {"fire", "enemy.", "fuel,", "whole.", "louder.", "treadmill.", "empty?\"", "door.", "inward.",
       "watch", "grip.", "job.", "create.", "own", "understand", "giver.", "else's.", "ocean.",
       "still.", "peace", "desire.", "way.", "stage", "honest."}

def chunks():
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        t = w["text"]
        nxt_gap = words[i + 1]["start"] - w["end"] if i + 1 < len(words) else 9
        if len(cur) == 3 or t[-1] in ".,?!:\"" or nxt_gap > 0.35:
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def ass():
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Display Black,88,&H00FFFFFF,&H00FFFFFF,&H00100A05,&H96000000,0,0,0,0,100,100,0,0,1,7,3,2,70,70,500,1
Style: Big,Inter Display Black,82,&H0063D8FF,&H00FFFFFF,&H00100A05,&H96000000,0,0,0,0,100,100,2,0,1,6,3,8,60,60,150,1
Style: Small,Inter Display ExtraBold,40,&H00FFFFFF,&H00FFFFFF,&H00100A05,&H96000000,0,0,0,0,100,100,6,0,1,4,2,8,60,60,100,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    cs = chunks()
    for ci, c in enumerate(cs):
        c_end = words[cs[ci + 1][0]]["start"] if ci + 1 < len(cs) else END
        c_end = min(c_end, words[c[-1]]["end"] + 0.6)
        for k, wi in enumerate(c):
            s = words[wi]["start"]
            e = words[c[k + 1]]["start"] if k + 1 < len(c) else c_end
            parts = []
            for wj in c:
                txt = words[wj]["text"].upper().replace('"', "")
                if wj == wi:
                    col = "&H0063D8FF&" if words[wj]["text"].lower() in KEY else "&H0063D8FF&"
                    parts.append("{\\c" + col + "\\fscx108\\fscy108}" + txt + "{\\c&HFFFFFF&\\fscx100\\fscy100}")
                else:
                    parts.append(txt)
            fad = "{\\fad(60,0)}" if k == 0 else ""
            ev.append(f"Dialogue: 1,{ts(s)},{ts(e)},Cap,,0,0,0,," + fad + " ".join(parts))
    for frm, til, small, big in TITLES:
        s = 0.0 if frm is None else find(frm) - LEAD
        e = END if til is None else find(til) - LEAD
        if frm == "And stage eight":   # keep Krishna's face clear: title sits over the still water
            ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Small,,0,0,0,,{{\\fad(250,200)\\an8\\pos(540,1080)}}{small}")
            ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Big,,0,0,0,,{{\\fad(250,200)\\an8\\pos(540,1130)}}{big}")
        elif small:
            ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Small,,0,0,0,,{{\\fad(250,200)}}{small}")
            ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Big,,0,0,0,,{{\\fad(250,200)}}{big}")
        else:
            ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Big,,0,0,0,,{{\\fad(250,200)\\pos(540,70)\\an8}}{big}")
    return hdr + "\n".join(ev) + "\n"

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:]); raise SystemExit(1)

def render():
    # 1. shots (Ken Burns, alternate in/out, zoom toward focal point)
    clips = []
    for i, (img, cue, fx, fy) in enumerate(SHOTS):
        s = starts[i]
        e = starts[i + 1] if i + 1 < len(SHOTS) else END
        dur = e - s + (XF if i + 1 < len(SHOTS) else 0)
        D = max(2, round(dur * FPS))
        z = f"1+0.15*on/({D}-1)" if i % 2 == 0 else f"1.15-0.15*on/({D}-1)"
        out = os.path.join(TMP, f"c{i:02d}.mp4")
        vf = (f"scale=3240:-2,zoompan=z='{z}':x='(iw-iw/zoom)*{fx}':y='(ih-ih/zoom)*{fy}'"
              f":d={D}:s={W}x{H}:fps={FPS},format=yuv420p")
        run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-loop", "1",
             "-t", f"{dur + 1:.3f}", "-i", os.path.join(A, "scenes", img + ".jpg"),
             "-vf", vf, "-frames:v", str(D), "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", out])
        clips.append((out, D / FPS))
        print(f"shot {i:02d} {img} {s:6.2f}s +{dur:5.2f}s")
    # 2. crossfade chain
    inputs, fc, prev, acc = [], [], "[0:v]", 0.0
    for c, _ in clips:
        inputs += ["-i", c]
    for i in range(1, len(clips)):
        acc += clips[i - 1][1] - XF if i > 1 else clips[0][1] - XF
        lab = f"[v{i}]"
        fc.append(f"{prev}[{i}:v]xfade=transition=fade:duration={XF}:offset={acc:.3f}{lab}")
        prev = lab
    sub = os.path.join(TMP, "caps.ass")
    open(sub, "w").write(ass())
    fc.append(f"{prev}subtitles={sub}[vout]")
    # 3. audio: voice (sped up) + bansuri bed looped, ducked
    voice = os.path.join(A, "audio/vo-take2.mp3")
    music = os.path.join(HERE, "..", "ep01-lust-vs-love/assets/audio/music-bansuri-89s.mp3")
    n = len(clips)
    fc.append(f"[{n}:a]atempo={TEMPO},apad,atrim=0:{END:.2f},loudnorm=I=-16:TP=-1.5:LRA=11[vo]")
    fc.append(f"[{n+1}:a]atrim=0:{END:.2f},volume=0.16,"
              f"afade=t=in:d=1.5,afade=t=out:st={END-2.5:.2f}:d=2.5[bed]")
    fc.append("[vo][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]")
    final = os.path.join(OUT, "ep02-desire-to-peace.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-i", voice, "-stream_loop", "-1", "-i", music,
         "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
         "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{END:.2f}", final])
    print("wrote", final, f"{END:.1f}s")
    open(os.path.join(OUT, "captions.srt"), "w").write(srt())

def srt():
    lines, n = [], 0
    for c in chunks():
        n += 1
        s, e = words[c[0]]["start"], words[c[-1]]["end"] + 0.2
        f = lambda t: f"{int(t//3600):02d}:{int(t%3600//60):02d}:{int(t%60):02d},{int(t*1000)%1000:03d}"
        lines.append(f"{n}\n{f(s)} --> {f(e)}\n" + " ".join(words[i]["text"] for i in c) + "\n")
    return "\n".join(lines)

if __name__ == "__main__":
    if "--preview" not in sys.argv:
        render()
    final = os.path.join(OUT, "ep02-desire-to-peace.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", final, "-vf",
         "fps=1/2,scale=270:-2,tile=8x7", "-frames:v", "1", os.path.join(TMP, "sheet.jpg")])
    print("sheet", os.path.join(TMP, "sheet.jpg"))
