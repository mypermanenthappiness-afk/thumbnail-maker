#!/usr/bin/env python3
"""EP05 build (Happy Alone, Gita 2.55 / 5.21): slow Ken Burns stills (mp style) + voice + word-synced captions -> MP4.

Usage: python3 build.py            (full render to renders/ep05-happy-alone.mp4)
       python3 build.py --preview  (contact sheet only, after a render)
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "assets")
OUT = os.path.join(HERE, "renders")
TMP = os.path.join(OUT, "tmp")
os.makedirs(TMP, exist_ok=True)

TEMPO = 1.06      # speed the voice slightly (62.7 s -> ~59 s)
XF = 0.35         # crossfade
MUSIC_START = 9.0 # bansuri track offset (s): swell lands on the turn
LEAD = 0.12       # start each fade just before its first word
FPS = 30
TAIL = 2.6        # hold after the last word
W, H = 1080, 1920

words = json.load(open(os.path.join(A, "audio/words.json")))["words"]
words = [w for w in words if w["type"] == "word"]
# mp 2026-12-04: no comment / share ask at the end; stop on the closing line
CUT_AT = "If"
VO_CUT = None
for _i in range(len(words) - 1, -1, -1):
    if words[_i]["text"].strip() == CUT_AT:
        VO_CUT = (words[_i]["start"] - 0.08) / TEMPO   # voice is muted from here
        words = words[:_i]; break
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
    ("s01", None,                  0.55, 0.25),   # hook: alone on the sofa, party story on the phone
    ("s02", "and you're watching", 0.55, 0.45),   # the party story (Meera laughing)
    ("s03", "You put the",         0.50, 0.25),   # ghost copies reaching for the phone, 11:55
    ("s04", "Here's what nobody",  0.55, 0.45),   # small and alone in a huge dark room
    ("s05", "You're lonely because your", 0.50, 0.30),  # heart held by hands from phones
    ("s06", "They notice you",     0.45, 0.30),   # see-saw of notification hearts
    ("s07", "Krishna describes",   0.45, 0.25),   # TURN: Krishna in the golden doorway
    ("s08", "Bhagavad Gita",       0.50, 0.30),   # Krishna teaching Arjuna (2.55)
    ("s09", "Not by likes",        0.50, 0.35),   # meditating, diya glowing in his chest
    ("s10", "And in chapter",      0.50, 0.30),   # Krishna + Minesh on the balcony, sunrise (5.21)
    ("s11", "So start tonight",    0.45, 0.30),   # step 1: chai stall alone
    ("s12", "Two one hour",        0.45, 0.40),   # step 2: phone down, journaling
    ("s13", "Three do one",        0.50, 0.35),   # step 3: guitar on the rooftop
    ("s14", "Alone isn't empty",   0.45, 0.40),   # hilltop sunrise, Krishna's light
]

starts = []
for img, cue, fx, fy in SHOTS:
    starts.append(0.0 if cue is None else max(0.0, find(cue, (starts[-1] if starts else 0) * TEMPO) - LEAD))

# ---------- titles (top) ----------
TITLES = [  # (from cue, until cue/None=end, small line, big line)
    (None, "Krishna describes", "", "HOW TO BE\\NHAPPY ALONE"),
    ("Bhagavad Gita", "Not by likes", "BHAGAVAD GITA 2.55", "CONTENT WITHIN"),
    ("So start tonight", "Two one hour", "STEP 1", "GO OUT ALONE"),
    ("Two one hour", "Three do one", "STEP 2", "ONE HOUR, NO SCROLL"),
    ("Three do one", "Alone isn't empty", "STEP 3", "DO WHAT YOU LOVE"),
]

def ts(t):
    t = max(0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

KEY = {"alone.", "hands.", "self.", "within...", "out.", "watching.", "yourself."}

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
        if frm in ("Bhagavad Gita", "If you needed"):   # keep Krishna's face clear: verse title sits over his shawl, not his face
            ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Small,,0,0,0,,{{\\fad(250,200)\\an8\\pos(540,1560)}}{small}")
            ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Big,,0,0,0,,{{\\fad(250,200)\\an8\\pos(540,1610)}}{big}")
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
    voice = os.path.join(A, "audio/vo.mp3")
    music = os.path.join(HERE, "..", "music/gita-bansuri-89s.mp3")
    n = len(clips)
    vcut = f"atrim=0:{VO_CUT:.2f},afade=t=out:st={VO_CUT-0.15:.2f}:d=0.15," if VO_CUT else ""
    fc.append(f"[{n}:a]atempo={TEMPO},{vcut}apad,atrim=0:{END:.2f},loudnorm=I=-16:TP=-1.5:LRA=11,apad[vo]")
    # phone-audible: the track's sparse opening sits ~22 LU under the voice above 200 Hz at 0.16,
    # so lift it (0.45) until the flute swell, then glide to the EP02 level (0.16) by 20 s.
    vol = "if(lt(t,17),0.45,if(lt(t,20),0.45-(t-17)/3*0.29,0.16))"
    fc.append(f"[{n+1}:a]atrim=0:{END:.2f},volume='{vol}':eval=frame,"
              f"afade=t=in:d=1.5,afade=t=out:st={END-2.5:.2f}:d=2.5[bed]")
    fc.append("[vo][bed]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.95[aout]")
    final = os.path.join(OUT, "ep05-happy-alone.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-i", voice, "-stream_loop", "-1", "-ss", str(MUSIC_START), "-i", music,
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
    final = os.path.join(OUT, "ep05-happy-alone.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", final, "-vf",
         "fps=1/2,scale=270:-2,tile=8x7", "-frames:v", "1", os.path.join(TMP, "sheet.jpg")])
    print("sheet", os.path.join(TMP, "sheet.jpg"))
