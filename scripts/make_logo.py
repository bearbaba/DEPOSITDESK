#!/usr/bin/env python3
"""Generate the DEPOSITDESK square logo (house + keyhole motif)."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
S = 512
img = Image.new("RGB", (S, S), (13, 20, 38))
d = ImageDraw.Draw(img)
# rounded panel
d.rounded_rectangle([24, 24, S - 24, S - 24], radius=64, outline=(140, 200, 255), width=6)
# roof
d.polygon([(96, 210), (256, 96), (416, 210)], fill=(255, 220, 120))
# house body
d.rectangle([136, 210, 376, 400], fill=(232, 238, 252))
# door
d.rounded_rectangle([216, 280, 296, 400], radius=18, fill=(13, 20, 38))
# keyhole
d.ellipse([240, 306, 272, 338], fill=(150, 240, 170))
d.polygon([(248, 330), (264, 330), (270, 366), (242, 366)], fill=(150, 240, 170))
# wordmark
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
except Exception:
    f = ImageFont.load_default()
text = "DEPOSITDESK"
w = d.textlength(text, font=f)
d.text(((S - w) / 2, 428), text, font=f, fill=(232, 238, 252))
out = os.path.join(ROOT, "depositdesk-logo.png")
img.save(out)
print("logo:", out, img.size)
