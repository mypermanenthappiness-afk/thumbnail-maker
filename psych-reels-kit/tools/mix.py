#!/usr/bin/env python3
"""Sound for a Psych Story Reel -> <project>/renders/audio.m4a

  python3 tools/mix.py <project-dir>

Layers: the narration (words.json "audio"), the music bed (project "music"), and soft generated
sound effects at the engine's cues (cues.json: whoosh on warp cuts, pop on icons/bubbles/phones,
shimmer on threads/rings, tick on hard cuts). House style: music from 0:00 with a 1.5 s fade-in,
2.5 s fade-out, steady under the voice (no ducking). Final loudness about -14 LUFS for phones.
"""
import json, os, subprocess, sys, wave
import numpy as np

SR = 48000

def env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))

def sfx(kind, rng):
    if kind == 'whoosh':
        n = int(0.42 * SR); t = np.arange(n) / SR
        noise = rng.standard_normal(n)
        # sweep a one-pole low-pass up then down
        cut = 300 + 5200 * np.sin(np.pi * t / t[-1]) ** 2
        y = np.zeros(n); a = 0.0
        for i in range(n):
            k = 1 - np.exp(-2 * np.pi * cut[i] / SR); a += k * (noise[i] - a); y[i] = a
        return 0.55 * y * np.sin(np.pi * t / t[-1]) ** 1.5
    if kind == 'pop':
        n = int(0.09 * SR); t = np.arange(n) / SR
        f = 880 * np.exp(-t * 18) + 420
        return 0.28 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.03)
    if kind == 'tick':
        n = int(0.05 * SR); return 0.12 * rng.standard_normal(n) * env(n, 0.001, 0.006)
    if kind == 'shimmer':
        n = int(1.0 * SR); t = np.arange(n) / SR; y = np.zeros(n)
        for k, f in enumerate([1568, 2093, 2637, 3136]):
            y += np.sin(2 * np.pi * f * t + k) * env(n, 0.02 + k * 0.05, 0.35) * 0.05
        return y
    return np.zeros(1)

def write_wav(path, x):
    x = np.clip(x, -1, 1); d = (x * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())

def main():
    if len(sys.argv) < 2: print(__doc__); sys.exit(1)
    proj = os.path.abspath(sys.argv[1])
    P = json.load(open(os.path.join(proj, 'project.json')))
    W = json.load(open(os.path.join(proj, 'words.json')))
    cues_path = os.path.join(proj, 'cues.json')
    if not os.path.exists(cues_path): sys.exit('cues.json missing: run  node tools/capture.mjs <proj> cues  first')
    C = json.load(open(cues_path)); end = C['end']
    os.makedirs(os.path.join(proj, 'renders'), exist_ok=True)
    rng = np.random.default_rng(7)
    track = np.zeros(int((end + 1) * SR))
    lib = {k: sfx(k, rng) for k in ('whoosh', 'pop', 'tick', 'shimmer')}
    vol = {'whoosh': 1.0, 'pop': 1.0, 'tick': 1.0, 'shimmer': 1.0}
    vol.update(P.get('sfxVol', {}))
    for c in C['cues']:
        s = lib.get(c['type']); i = int(max(0, c['t']) * SR)
        if s is None or i >= len(track): continue
        seg = s[: len(track) - i] * vol.get(c['type'], 1.0); track[i:i + len(seg)] += seg
    sfx_path = os.path.join(proj, 'renders', 'sfx.wav'); write_wav(sfx_path, track)

    voice = W.get('audio'); voice = os.path.join(proj, voice) if voice else None
    music = P.get('music'); music = os.path.normpath(os.path.join(proj, music)) if music else None
    out = os.path.join(proj, 'renders', 'audio.m4a')
    ins, flt, mixes = [], [], []
    if voice:
        ins += ['-i', voice]; flt.append(f'[{len(ins)//2-1}:a]aresample={SR},volume=1.0,apad[v]'); mixes.append('[v]')
    if music and os.path.exists(music):
        ins += ['-stream_loop', '-1', '-ss', str(P.get('musicStart', 0)), '-i', music]
        mv = P.get('musicVol', 0.17 if voice else 0.42)
        flt.append(f'[{len(ins)//2-1 if not voice else 1}:a]aresample={SR},volume={mv},afade=t=in:st=0:d=1.5,afade=t=out:st={max(0, end - 2.5):.2f}:d=2.5[m]'); mixes.append('[m]')
    ins += ['-i', sfx_path]; si = sum(1 for x in ins if x == '-i') - 1
    flt.append(f'[{si}:a]volume={P.get("sfxGain", 0.8)}[s]'); mixes.append('[s]')
    # fix input indices (count -i flags in order)
    idx = 0; fixed = []
    for f in flt:
        fixed.append(f.replace(f.split(']')[0] + ']', f'[{idx}:a]', 1)); idx += 1
    graph = ';'.join(fixed) + f";{''.join(mixes)}amix=inputs={len(mixes)}:normalize=0:duration=longest,atrim=0:{end:.2f},loudnorm=I=-14:TP=-1.5:LRA=11[out]"
    cmd = ['ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', graph, '-map', '[out]', '-ar', str(SR), '-c:a', 'aac', '-b:a', '192k', out]
    subprocess.run(cmd, check=True)
    print(f'audio: {out}  ({end:.1f} s; voice: {"yes" if voice else "no"}, music: {os.path.basename(music) if music else "none"}, {len(C["cues"])} sfx cues)')

if __name__ == '__main__':
    main()
