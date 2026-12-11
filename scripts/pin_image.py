#!/usr/bin/env python3
"""Draw a 1000x1500 Pinterest image for a post: brand colours, wrapped title, product line.

  python scripts/pin_image.py "Title" "Product name" out.jpg
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BOLD = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
REG = os.path.join(HERE, "fonts", "DejaVuSans.ttf")
DEEP, ACC, BG, INK = (14, 74, 63), (255, 90, 31), (251, 250, 247), (19, 32, 28)


def wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(draw, text, max_w, max_lines, start=92):
    size = start
    while size >= 28:
        font = ImageFont.truetype(BOLD, size)
        lines = wrap(draw, text, font, max_w)
        if len(lines) <= max_lines and all(draw.textlength(l, font=font) <= max_w for l in lines):
            return font, lines
        size -= 4
    font = ImageFont.truetype(BOLD, 28)
    return font, wrap(draw, text, font, max_w)[:max_lines]


def make(title, product, out):
    W, H = 1000, 1500
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 980], fill=DEEP)
    d.rounded_rectangle([70, 80, 150, 160], 18, fill=ACC)
    d.text((110, 120), "R", font=ImageFont.truetype(BOLD, 52), fill="white", anchor="mm")
    d.text((175, 120), "RBK INSIGHTS", font=ImageFont.truetype(BOLD, 34), fill="white", anchor="lm")
    font, lines = fit(d, title, W - 140, 6)
    lh = int(font.size * 1.18)
    y = 560 - (len(lines) * lh) // 2
    for l in lines:
        d.text((70, y), l, font=font, fill="white")
        y += lh
    d.rectangle([70, 900, 250, 910], fill=ACC)
    small = ImageFont.truetype(REG, 34)
    d.text((70, 1050), "Practical guide for ESG, HSE", font=small, fill=INK)
    d.text((70, 1098), "and project planning teams", font=small, fill=INK)
    if product:
        pf, pl = fit(d, "Template: " + product, W - 200, 2, start=40)
        d.rounded_rectangle([60, 1200, W - 60, 1200 + 60 + len(pl) * int(pf.size * 1.2)], 28, fill=ACC)
        yy = 1230
        for l in pl:
            d.text((100, yy), l, font=pf, fill="white")
            yy += int(pf.size * 1.2)
    d.text((W // 2, 1430), "rasoolbuxkhoso.com/blog", font=ImageFont.truetype(BOLD, 32), fill=DEEP, anchor="mm")
    im.save(out, "JPEG", quality=86, optimize=True)


if __name__ == "__main__":
    make(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "", sys.argv[3] if len(sys.argv) > 3 else "pin.jpg")
