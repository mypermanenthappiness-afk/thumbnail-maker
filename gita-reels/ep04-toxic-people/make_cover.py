#!/usr/bin/env python3
"""Cover / thumbnail for EP04 (1080x1920; text kept inside the 4:5 grid crop, y 285-1635)."""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
F = "/usr/share/fonts/opentype/inter/"
def font(name, size):
    for n in (name, "Inter-Black.otf"):
        p = os.path.join(F, n)
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.truetype(os.path.join(HERE, "../../psych-reels-kit/engine/fonts/Inter-Black.otf"), size)
img = Image.open(os.path.join(HERE, "assets/scenes/s01.jpg")).convert("RGB").resize((1080, 1920), Image.LANCZOS)
# darken the lower part so the text reads
grad = Image.new("L", (1080, 1920), 0)
gd = ImageDraw.Draw(grad)
for y in range(1050, 1920):
    gd.line([(0, y), (1080, y)], fill=int(200 * min(1, (y - 1050) / 450)))
img = Image.composite(Image.new("RGB", img.size, (8, 10, 30)), img, grad)
d = ImageDraw.Draw(img)
SAFF, WHITE, INK = (255, 200, 60), (255, 255, 255), (16, 10, 5)
def line(text, y, size, col, fn="InterDisplay-Black.otf"):
    f = font(fn, size)
    w = d.textlength(text, font=f)
    d.text(((1080 - w) / 2, y), text, font=f, fill=col, stroke_width=max(4, size // 14), stroke_fill=INK)
line("HOW TO DEAL WITH", 1215, 100, WHITE)
line("TOXIC PEOPLE", 1335, 150, SAFF)
f = font("InterDisplay-ExtraBold.otf", 40)
t = "WHAT KRISHNA SAYS  ·  GITA 12.15"
w = d.textlength(t, font=f)
d.rounded_rectangle([(1080 - w) / 2 - 28, 1530, (1080 + w) / 2 + 28, 1592], 31, fill=(255, 200, 60))
d.text(((1080 - w) / 2, 1538), t, font=f, fill=INK)
os.makedirs(os.path.join(HERE, "renders"), exist_ok=True)
img.save(os.path.join(HERE, "renders/cover.jpg"), quality=92)
img.crop((0, 285, 1080, 1635)).save(os.path.join(HERE, "renders/cover-grid-4x5.jpg"), quality=92)
print("cover written")
