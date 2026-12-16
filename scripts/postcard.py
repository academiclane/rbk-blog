#!/usr/bin/env python3
"""Expert infographic for each LinkedIn post: 1080x1350 (4:5 portrait, LinkedIn's recommended size, shown largest in the feed).
Text is sized for a phone feed (body >= 38 px on 1080), one idea per image, no screenshots, a credibility footer.
Same "RBK Signature" look as the pins: jewel or ivory background, champagne gold, serif headlines, fine hairlines.

spec (written by Claude from the post text):
  type      checklist | steps | comparison | mistake_fix | formula | key_points
  hook      short scroll-stopping line above the headline (max ~48 chars)
  title     headline (max ~60 chars)
  subtitle  optional one-line context
  items     list of short lines (checklist/steps/key_points: 3-5; formula: lines of the calculation, last = result)
  left, right            for comparison / mistake_fix: {"label": "...", "items": [...]}
  note      optional one-line expert takeaway shown in a gold-ruled box
  key       optional theme (ghg, vsme, dcma, hse, iso, bundle, sbcc, gis) for colour (and a drawn sample visual when space allows)
"""
import os, random, sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pinkit  # noqa: E402
from pinkit import F, THEME, S, GOLD, GOLD_LT, IVORY, INK, MUTE, wrap, spaced, clean, shots_for  # noqa: E402

W, H = 1080, 1350
TAGS = {"checklist": "THE CHECKLIST", "steps": "HOW TO", "comparison": "SIDE BY SIDE", "mistake_fix": "MISTAKE · FIX",
        "formula": "WORKED EXAMPLE", "key_points": "KEY POINTS"}


def _bg(key, dark, rnd):
    pw, ph = pinkit.W, pinkit.H
    pinkit.W, pinkit.H = W, H
    try:
        img = pinkit.background(key, dark, rnd)
    finally:
        pinkit.W, pinkit.H = pw, ph
    return img


def _para(d, x, y, text, font, fill, width, lh, max_lines=3):
    ls = wrap(d, text, font, width)[:max_lines]
    for k, l in enumerate(ls):
        d.text((x, y + k * lh), l, font=font, fill=fill)
    return len(ls) * lh


def render(spec, out, author="Rasool Bux Khoso, PhD", role="ESG · QHSE · PROJECT CONTROLS · GIS"):
    key = spec.get("key") if spec.get("key") in THEME else "bundle"
    typ = spec.get("type", "key_points")
    rnd = random.Random(spec.get("title", ""))
    dark = typ not in ("checklist",) or rnd.random() < 0.4
    img = _bg(key, dark, rnd)
    d = ImageDraw.Draw(img)
    col = IVORY if dark else INK
    soft = (IVORY if dark else INK) + (225,)
    hair = GOLD + (80 if dark else 110,)
    M = 76 * S
    CW = W * S - 2 * M
    # frame + header
    m = 26 * S
    d.rectangle([m, m, W * S - m, H * S - m], outline=GOLD + (150,), width=max(2, int(1.1 * S)))
    y0 = 86 * S
    d.rectangle([M, y0 - 20 * S, M + 40 * S, y0 + 20 * S], outline=GOLD + (255,), width=2 * S)
    d.text((M + 20 * S, y0 + 1 * S), "R", font=F("serif", 28), fill=GOLD + (255,), anchor="mm")
    spaced(d, (M + 58 * S, y0), "RASOOL BUX KHOSO", F("Medium", 18), col + (240,), track=4)
    spaced(d, (W * S - M, y0), TAGS.get(typ, "KEY POINTS"), F("SemiBold", 17), GOLD + (255,), track=4, anchor="r")

    y = 160 * S
    hook = clean(spec.get("hook") or "")[:64]
    if hook:
        d.line([M, y + 28 * S, M + 50 * S, y + 28 * S], fill=GOLD + (255,), width=2 * S)
        hf = F("serif-i", 44)
        for k, l in enumerate(wrap(d, hook, hf, CW - 70 * S)[:2]):
            d.text((M + 68 * S, y + k * 54 * S), l, font=hf, fill=(GOLD_LT if dark else (150, 116, 56)) + (255,))
        y += len(wrap(d, hook, hf, CW - 70 * S)[:2]) * 54 * S + 26 * S
    title = clean(spec.get("title", ""))[:90]
    for sz in (90, 84, 78, 72, 66, 60):
        tf = F("serif", sz)
        ls = wrap(d, title, tf, CW)
        if len(ls) <= 3:
            break
    for l in ls[:3]:
        d.text((M, y), l, font=tf, fill=col + (255,))
        y += int(sz * 1.08 * S)
    if spec.get("subtitle"):
        y += 6 * S
        y += _para(d, M, y, clean(spec["subtitle"])[:90], F("Regular", 32), soft, CW, 42 * S, 2)
    y += 36 * S
    d.line([M, y, W * S - M, y], fill=GOLD + (170,), width=max(2, S))
    y += 44 * S
    top_body = y
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))     # body is drawn on a layer, then centred in the free space
    d = ImageDraw.Draw(layer)

    items = [clean(i)[:90] for i in (spec.get("items") or []) if clean(i)][:4]
    body_f = F("Regular", 39)
    lh = 52 * S

    if typ in ("comparison", "mistake_fix"):
        L, R = spec.get("left") or {}, spec.get("right") or {}
        gap = 70 * S
        colw = (CW - gap) / 2
        d.line([M + colw + gap / 2, y, M + colw + gap / 2, y + 520 * S], fill=hair, width=max(1, S))
        bottom = y
        for k, side in enumerate((L, R)):
            x = M + k * (colw + gap)
            good = k == 1
            lab = str(side.get("label", "Before" if k == 0 else "After"))[:22]
            spaced(d, (x, y + 14 * S), lab.upper(), F("SemiBold", 21), (GOLD if good else ((200, 170, 160) if dark else (150, 70, 60))) + (255,), track=4)
            yy = y + 66 * S
            for it in [clean(i)[:90] for i in side.get("items", [])][:4]:
                if good or typ == "comparison":
                    d.rectangle([x, yy + 4 * S, x + 30 * S, yy + 34 * S], outline=GOLD + (255,), width=2 * S)
                    d.line([(x + 7 * S, yy + 20 * S), (x + 13 * S, yy + 27 * S), (x + 24 * S, yy + 11 * S)], fill=GOLD + (255,), width=3 * S)
                else:
                    c = (200, 170, 160, 255) if dark else (150, 70, 60, 255)
                    d.line([(x + 6 * S, yy + 10 * S), (x + 24 * S, yy + 28 * S)], fill=c, width=3 * S)
                    d.line([(x + 24 * S, yy + 10 * S), (x + 6 * S, yy + 28 * S)], fill=c, width=3 * S)
                h = _para(d, x + 50 * S, yy, it, F("Regular", 35), soft if not good else col + (245,), colw - 54 * S, 46 * S, 4)
                yy += max(h, 44 * S) + 34 * S
            bottom = max(bottom, yy)

    elif typ == "formula":
        yy = y
        for k, it in enumerate(items):
            last = k == len(items) - 1 and len(items) > 1
            if last:
                yy += 10 * S
                d.line([M, yy, W * S - M, yy], fill=GOLD + (255,), width=max(2, S))
                d.line([M, yy + 8 * S, W * S - M, yy + 8 * S], fill=GOLD + (255,), width=max(2, S))
                yy += 40 * S
                d.text((M, yy), it[:40], font=F("serif", 84), fill=GOLD + (255,))
                yy += 100 * S
            else:
                d.text((M, yy), f"{k + 1:02d}", font=F("serif", 30), fill=GOLD + (255,))
                d.text((M + 80 * S, yy), it[:60], font=F("Regular", 40), fill=col + (245,))
                yy += 74 * S
                d.line([M + 80 * S, yy - 14 * S, W * S - M, yy - 14 * S], fill=hair, width=max(1, S))
        bottom = yy

    elif typ == "steps":
        yy = y
        for k, it in enumerate(items[:4], 1):
            d.text((M, yy - 22 * S), f"{k:02d}", font=F("serif", 84), fill=GOLD + (255,))
            h = _para(d, M + 150 * S, yy + 4 * S, it, body_f, col + (245,), CW - 150 * S, lh, 2)
            yy += max(h, 70 * S) + 50 * S
            if k < len(items[:4]):
                d.line([M + 150 * S, yy - 26 * S, W * S - M, yy - 26 * S], fill=hair, width=max(1, S))
        bottom = yy

    elif typ == "checklist":
        yy = y
        for k, it in enumerate(items, 1):
            d.rectangle([M, yy + 2 * S, M + 38 * S, yy + 40 * S], outline=GOLD + (255,), width=2 * S)
            d.line([(M + 9 * S, yy + 22 * S), (M + 17 * S, yy + 31 * S), (M + 31 * S, yy + 12 * S)], fill=GOLD + (255,), width=3 * S)
            h = _para(d, M + 66 * S, yy, it, body_f, col + (245,), CW - 66 * S, lh, 2)
            yy += max(h, 46 * S) + 36 * S
            if k < len(items):
                d.line([M + 66 * S, yy - 18 * S, W * S - M, yy - 18 * S], fill=hair, width=max(1, S))
        bottom = yy

    else:  # key_points
        yy = y
        for k, it in enumerate(items, 1):
            d.text((M, yy - 6 * S), f"{k:02d}", font=F("serif", 40), fill=GOLD + (255,))
            h = _para(d, M + 86 * S, yy, it, body_f, col + (245,), CW - 86 * S, lh, 2)
            yy += max(h, 46 * S) + 36 * S
            if k < len(items):
                d.line([M + 86 * S, yy - 18 * S, W * S - M, yy - 18 * S], fill=hair, width=max(1, S))
        bottom = yy

    # expert takeaway
    foot = (H - 150) * S
    note = clean(spec.get("note") or "")[:150]
    y = bottom + 10 * S
    if note and foot - y > 170 * S:
        nf = F("serif-i", 36)
        ls = wrap(d, note, nf, CW - 60 * S)[:3]
        bh = len(ls) * 48 * S + 56 * S
        d.rectangle([M, y, M + 6 * S, y + bh], fill=GOLD + (255,))
        spaced(d, (M + 34 * S, y + 22 * S), "EXPERT NOTE", F("SemiBold", 16), GOLD + (255,), track=4)
        for k, l in enumerate(ls):
            d.text((M + 34 * S, y + 44 * S + k * 48 * S), l, font=nf, fill=col + (245,))
        y += bh + 40 * S
    free = foot - y
    if key in THEME and free > 380 * S:                 # room for a drawn sample of the related tool
        img.alpha_composite(layer)
        import visualkit
        vh = min(free - 40 * S, visualkit.height_for(key, CW - 120 * S))
        visualkit.draw(img, key, (M + 60 * S, y, W * S - M - 60 * S, y + vh), rnd, dark=dark, hint=title)
    else:
        img.alpha_composite(layer, (0, int(max(0, min(free - 30 * S, 160 * S)) // 2)))
    d = ImageDraw.Draw(img)
    # footer: signature + save cue
    fy = (H - 120) * S
    d.line([M, fy - 22 * S, W * S - M, fy - 22 * S], fill=GOLD + (120,), width=max(1, S))
    d.text((M, fy + 18 * S), author, font=F("serif", 38), fill=col + (255,), anchor="lm")
    spaced(d, (M, fy + 62 * S), role, F("Medium", 15), (GOLD_LT if dark else MUTE) + (235,), track=3)
    t = "SAVE THIS"
    f = F("SemiBold", 18)
    tw = sum(d.textlength(c, font=f) for c in t) + 3 * S * (len(t) - 1)
    bx1 = W * S - M
    bx0 = bx1 - tw - 60 * S
    d.rounded_rectangle([bx0, fy + 4 * S, bx1, fy + 66 * S], 31 * S, fill=GOLD + (255,) if dark else INK + (255,))
    spaced(d, (bx0 + 30 * S, fy + 35 * S), t, f, (INK if dark else GOLD_LT) + (255,), track=3)
    img.convert("RGB").resize((W, H), Image.LANCZOS).save(out, "JPEG", quality=90, progressive=True)


if __name__ == "__main__":
    os.makedirs("/tmp/pc", exist_ok=True)
    demos = [
        dict(type="mistake_fix", key="dcma", hook="Most planners delete the warning.", title="Negative float is a message, not an error",
             left={"label": "The mistake", "items": ["Deleting the constraint to hide it", "Ignoring it until the next update"]},
             right={"label": "The fix", "items": ["Trace the driving path", "Re-sequence or add resources", "Tell the client early"]}),
        dict(type="formula", key="hse", hook="Your client will check this number.", title="LTIFR in 30 seconds", subtitle="Rate base: 1,000,000 hours worked",
             items=["Lost-time injuries: 2", "Hours worked: 409,920", "2 × 1,000,000 ÷ 409,920", "LTIFR = 4.88"]),
        dict(type="checklist", key="iso", hook="Auditors start here.", title="Before your ISO 14001 audit", note="If an aspect is significant, an objective or control must point to it.",
             items=["Aspects scored with written criteria", "Abnormal and emergency conditions covered", "Legal register evaluated on time", "Objectives linked to significant aspects"]),
        dict(type="steps", key="ghg", hook="Skipping Scope 3 is not an option.", title="Scope 3 data gaps: fill them, don't skip them",
             items=["List the categories that matter", "Use spend data where you lack activity data", "Flag data quality and improve next year"]),
    ]
    for i, s in enumerate(demos):
        render(s, f"/tmp/pc/{i}.jpg")
    ims = [Image.open(f"/tmp/pc/{i}.jpg").resize((480, 600)) for i in range(4)]
    Image.open("/tmp/pc/0.jpg").resize((540, 675)).save("/tmp/pc/feed.jpg")
    o = Image.new("RGB", (1920, 600), "white")
    for i, im in enumerate(ims):
        o.paste(im, (i * 480, 0))
    o.save("/tmp/pc/sheet.jpg")



# ---------------------------------------------------------------- Explorer design (Dec 2026)
# LinkedIn infographics now use scripts/explorer.py (the approved design for every platform), 1080x1350.
import explorer as _X  # noqa: E402

_TYPES = {"checklist": "checklist", "steps": "steps", "comparison": "compare", "mistake_fix": "compare",
          "compare": "compare", "formula": "formula", "key_points": "points", "points": "points"}


def render(spec, out, author="Rasool Bux Khoso, PhD", role="ESG · QHSE · PROJECT CONTROLS · GIS"):
    key = spec.get("key") if spec.get("key") in _X.SERIES else "bundle"
    typ = _TYPES.get(spec.get("type"), "points")
    steps = (spec.get("steps") or [{"title": i, "text": ""} for i in (spec.get("items") or []) if i])[:4]
    ex = {"key": key, "type": typ, "title": spec.get("title", ""), "accent": spec.get("accent", ""),
          "subtitle": spec.get("subtitle") or spec.get("hook", ""), "steps": steps, "formula": spec.get("formula"),
          "left": spec.get("left"), "right": spec.get("right"), "note": spec.get("note", ""),
          "tagline": spec.get("tagline", ""), "badge": spec.get("badge") or ["Save", "This"], "visual": False}
    if typ == "formula" and not (spec.get("formula") or {}).get("terms"):
        ex["type"] = "points"
    _X.safe_poster(ex, out, (1080, 1350))
