#!/usr/bin/env python3
"""Turn a character image on a plain background into a transparent PNG sprite.

  python3 tools/cutout.py in.png out.png [--tol 38] [--crop]

Flood-fills the background from the image border (any flat colour: white, cream, green...),
so dark hair or a black shirt touching nothing on the border is kept. --crop trims to the figure
with the feet on the bottom edge, which is what the engine expects (sprite origin = feet).
"""
import sys
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

def main():
    a = sys.argv[1:]
    if len(a) < 2: print(__doc__); sys.exit(1)
    tol = float(a[a.index('--tol') + 1]) if '--tol' in a else 38.0
    im = Image.open(a[0]).convert('RGB'); px = np.asarray(im).astype(np.int16); h, w, _ = px.shape
    border = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    bg = np.median(border, axis=0)
    close = np.sqrt(((px - bg) ** 2).sum(-1)) < tol
    mask = np.zeros((h, w), bool); q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if close[y, x] and not mask[y, x]: mask[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if close[y, x] and not mask[y, x]: mask[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and close[ny, nx] and not mask[ny, nx]: mask[ny, nx] = True; q.append((ny, nx))
    alpha = Image.fromarray(np.where(mask, 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    out = im.convert('RGBA'); out.putalpha(alpha)
    if '--crop' in a:
        bb = alpha.point(lambda v: 255 if v > 20 else 0).getbbox()
        if bb: out = out.crop(bb)
    out.save(a[1]); print(f'{a[1]}  {out.size[0]}x{out.size[1]}  (background {tuple(int(v) for v in bg)} removed, tol {tol})')

if __name__ == '__main__':
    main()
