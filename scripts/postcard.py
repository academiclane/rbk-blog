#!/usr/bin/env python3
"""Infographic image for each LinkedIn post (1200x1500, 4:5 portrait, the format LinkedIn shows largest).

spec (written by Claude from the post text):
  type      checklist | steps | comparison | mistake_fix | formula | key_points
  title     short headline (max ~60 chars)
  subtitle  optional one-line context
  items     list of short lines (checklist/steps/key_points: 3-5; formula: lines of the calculation)
  left, right            for comparison / mistake_fix: {"label": "...", "items": [...]}
  key       optional product theme (ghg, vsme, dcma, hse, iso, bundle, sbcc) for colours and a template screenshot
"""
import re
import os, random, sys
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pinkit import F, THEME, INK, MUTE, S, wrap, shots_for, window, check, brand  # noqa: E402

W, H = 1200, 1500


def _txt(d, x, y, text, font, fill, width, lh, max_lines=3):
    for k, line in enumerate(wrap(d, text, font, width)[:max_lines]):
        d.text((x, y + k * lh), line, font=font, fill=fill)
    return min(len(wrap(d, text, font, width)), max_lines) * lh


def render(spec, out, author="Rasool Bux Khoso · ESG, QHSE & Project Planning"):
    key = spec.get("key") if spec.get("key") in THEME else "bundle"
    deep, acc, soft, label = THEME[key]
    rnd = random.Random(spec.get("title", ""))
    typ = spec.get("type", "key_points")
    M = 80 * S
    img = Image.new("RGBA", (W * S, H * S), soft + (255,))
    # header band
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W * S, 470 * S], fill=deep + (255,))
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W * S * 0.55, -200 * S, W * S * 1.25, 520 * S], fill=acc + (70,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(80 * S)))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 470 * S, W * S, H * S], fill=soft + (255,))
    brand(d, M, 60 * S, deep, light=True)
    tag = {"checklist": "CHECKLIST", "steps": "HOW TO", "comparison": "COMPARE", "mistake_fix": "MISTAKE VS FIX",
           "formula": "WORKED EXAMPLE", "key_points": "KEY POINTS"}.get(typ, "KEY POINTS")
    f = F("Bold", 18)
    tw = d.textlength(tag, font=f) + 36 * S
    d.rounded_rectangle([M, 136 * S, M + tw, 176 * S], 20 * S, fill=acc + (255,))
    d.text((M + tw / 2, 156 * S), tag, font=f, fill=(255, 255, 255, 255) if key != "hse" else INK + (255,), anchor="mm")
    title = spec.get("title", "")[:90]
    for sz in (64, 58, 52, 48, 44):
        tf = F("ExtraBold", sz)
        ls = wrap(d, title, tf, W * S - 2 * M)
        if len(ls) <= 3:
            break
    y = 205 * S
    for l in ls[:3]:
        d.text((M, y), l, font=tf, fill=(255, 255, 255, 255)); y += int(sz * 1.17 * S)
    if spec.get("subtitle"):
        d.text((M, y + 8 * S), spec["subtitle"][:90], font=F("Medium", 24), fill=(255, 255, 255, 215))
    body_top = 520 * S
    card = [M - 20 * S, body_top, W * S - M + 20 * S, (H - 150) * S]
    d.rounded_rectangle(card, 30 * S, fill=(255, 255, 255, 255))
    cx0, cy = card[0] + 50 * S, card[1] + 50 * S
    cw = card[2] - card[0] - 100 * S
    items = [str(i)[:110] for i in (spec.get("items") or [])][:5]
    if typ in ("steps", "checklist", "key_points"):
        items = [re.sub(r"^\s*(?:\d+[.)]|[-*\u2022\u2713])\s*", "", i) for i in items]

    if typ in ("comparison", "mistake_fix"):
        L, R = spec.get("left") or {}, spec.get("right") or {}
        colw = (cw - 40 * S) / 2
        for k, side in enumerate((L, R)):
            x = cx0 + k * (colw + 40 * S)
            good = k == 1
            col = (22, 163, 74) if (good and typ == "mistake_fix") else (220, 38, 38) if typ == "mistake_fix" else (deep if k == 0 else acc)
            d.rounded_rectangle([x, cy, x + colw, cy + 70 * S], 16 * S, fill=tuple(col) + (255,))
            d.text((x + colw / 2, cy + 35 * S), str(side.get("label", "Before" if k == 0 else "After"))[:24],
                   font=F("Bold", 26), fill=(255, 255, 255, 255), anchor="mm")
            yy = cy + 104 * S
            for it in [str(i)[:90] for i in side.get("items", [])][:4]:
                if good or typ == "comparison":
                    check(d, x, yy, tuple(col) + (255,), size=34)
                else:
                    d.ellipse([x, yy, x + 34 * S, yy + 34 * S], fill=tuple(col) + (255,))
                    d.line([(x + 11 * S, yy + 11 * S), (x + 23 * S, yy + 23 * S)], fill=(255, 255, 255, 255), width=4 * S)
                    d.line([(x + 23 * S, yy + 11 * S), (x + 11 * S, yy + 23 * S)], fill=(255, 255, 255, 255), width=4 * S)
                h = _txt(d, x + 50 * S, yy - 2 * S, it, F("SemiBold", 30), INK + (255,), colw - 55 * S, 40 * S, 4)
                yy += max(h, 44 * S) + 30 * S
            colbottom = max(locals().get("colbottom", 0), yy)
        bottom = colbottom

    elif typ == "formula":
        yy = cy
        for k, it in enumerate(items):
            last = k == len(items) - 1
            box_h = 104 * S
            d.rounded_rectangle([cx0, yy, cx0 + cw, yy + box_h], 18 * S, fill=(acc if last else soft) + (255,))
            fnt = F("Bold" if last else "SemiBold", 38 if last else 32)
            d.text((cx0 + 30 * S, yy + box_h / 2), it[:70], font=fnt, fill=(255, 255, 255, 255) if last and key != "hse" else INK + (255,), anchor="lm")
            yy += box_h + 22 * S
        bottom = yy

    else:
        yy = cy
        for k, it in enumerate(items, 1):
            if typ == "steps":
                d.ellipse([cx0, yy, cx0 + 58 * S, yy + 58 * S], fill=acc + (255,))
                d.text((cx0 + 29 * S, yy + 29 * S), str(k), font=F("ExtraBold", 28), fill=(255, 255, 255, 255), anchor="mm")
            elif typ == "checklist":
                check(d, cx0 + 6 * S, yy + 8 * S, (22, 163, 74, 255), size=44)
            else:
                d.rounded_rectangle([cx0 + 18 * S, yy + 6 * S, cx0 + 30 * S, yy + 52 * S], 6 * S, fill=acc + (255,))
            h = _txt(d, cx0 + 84 * S, yy + 4 * S, it, F("SemiBold", 34), INK + (255,), cw - 90 * S, 46 * S, 3)
            yy += max(h, 60 * S) + 40 * S
            if k < len(items):
                d.line([cx0 + 84 * S, yy - 18 * S, cx0 + cw, yy - 18 * S], fill=(229, 231, 235, 255), width=2 * S)
        bottom = yy

    # template screenshot in the remaining space, when the post is about a product area
    space = card[3] - 40 * S - bottom
    shots = shots_for(spec["key"]) if spec.get("key") in THEME else []
    if shots and space > 260 * S:
        sh = shots[rnd.randrange(len(shots))]
        window(img, sh, (cx0 + 40 * S, bottom + 10 * S, cx0 + cw - 40 * S, min(card[3] - 40 * S, bottom + 10 * S + 420 * S)),
               "Excel template", acc)
        d = ImageDraw.Draw(img)
    # footer
    d.text((M - 20 * S, (H - 88) * S), author, font=F("SemiBold", 24), fill=deep + (255,))
    d.text((M - 20 * S, (H - 52) * S), "rasoolbuxkhoso.com", font=F("Medium", 22), fill=MUTE + (255,))
    d.rounded_rectangle([W * S - M - 200 * S + 20 * S, (H - 96) * S, W * S - M + 20 * S, (H - 40) * S], 28 * S, fill=acc + (255,))
    d.text((W * S - M - 80 * S + 20 * S, (H - 68) * S), "Save this", font=F("Bold", 22),
           fill=(255, 255, 255, 255) if key != "hse" else INK + (255,), anchor="mm")
    img.convert("RGB").resize((W, H), Image.LANCZOS).save(out, "JPEG", quality=90, optimize=True)


if __name__ == "__main__":
    os.makedirs("/tmp/pc", exist_ok=True)
    demos = [
        dict(type="mistake_fix", key="dcma", title="Negative float is a message, not an error",
             left={"label": "Mistake", "items": ["Deleting the constraint to hide it", "Ignoring it until the next update"]},
             right={"label": "Fix", "items": ["Trace the driving path", "Re-sequence or add resources", "Tell the client early"]}),
        dict(type="formula", key="hse", title="LTIFR in 30 seconds", subtitle="Rate base: 1,000,000 hours",
             items=["Lost-time injuries: 2", "Hours worked: 409,920", "2 × 1,000,000 ÷ 409,920", "LTIFR = 4.88"]),
        dict(type="checklist", key="iso", title="Before your ISO 14001 audit",
             items=["Aspects scored with written criteria", "Abnormal and emergency conditions covered", "Legal register evaluated on time", "Objectives linked to significant aspects"]),
        dict(type="steps", key="ghg", title="Scope 3 data gaps: fill them, don't skip them",
             items=["List the categories that matter", "Use spend data where you lack activity data", "Flag data quality and improve next year"]),
    ]
    for i, s in enumerate(demos):
        render(s, f"/tmp/pc/{i}.jpg")
    ims = [Image.open(f"/tmp/pc/{i}.jpg").resize((480, 600)) for i in range(4)]
    o = Image.new("RGB", (1920, 600), "white")
    for i, im in enumerate(ims):
        o.paste(im, (i * 480, 0))
    o.save("/tmp/pc/sheet.jpg")
