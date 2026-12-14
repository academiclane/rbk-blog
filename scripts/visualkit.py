#!/usr/bin/env python3
"""Clean, drawn product visuals (mini dashboards) that stay readable at feed size.

Each visual shows what the template produces, using the template's own SAMPLE data, labelled "Sample data".
draw(img, key, box, rnd) draws a white card with the visual inside box (x0, y0, x1, y1) in pixel units of img.
Text sizes scale with the card width, so the same visual works on a pin, a LinkedIn image or a blog hero.
"""
import glob, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONTS = os.path.join(HERE, "fonts")
GOLD = (201, 169, 106)
INK = (20, 23, 28)
MUTE = (104, 110, 118)
LINE = (228, 224, 216)
PAPER = (255, 255, 255)
GREEN = (22, 120, 84)
GREEN_BG = (226, 243, 235)
RED = (176, 48, 48)
RED_BG = (250, 229, 226)
AMBER = (176, 120, 20)
AMBER_BG = (252, 240, 214)
_fc = {}
_HINT = ""


def F(name, px):
    k = (name, int(px))
    if k not in _fc:
        fn = {"serif": "DMSerifDisplay-Regular.ttf"}.get(name, f"Poppins-{name}.ttf")
        _fc[k] = ImageFont.truetype(os.path.join(FONTS, fn), max(6, int(px)))
    return _fc[k]


TONE = {"ghg": (16, 64, 54), "vsme": (22, 43, 92), "dcma": (50, 26, 74), "hse": (92, 24, 30), "iso": (24, 62, 40),
        "bundle": (30, 33, 40), "sbcc": (10, 58, 62), "gis": (14, 42, 66)}
TITLE = {"ghg": "GHG inventory, tCO2e", "vsme": "VSME disclosure tracker", "dcma": "DCMA 14-point scorecard",
         "hse": "Safety KPIs, year to date", "iso": "Aspect significance", "bundle": "The toolkit, 5 workbooks",
         "sbcc": "Business dashboard", "gis": "Map output"}


def _shadow(img, box, r, blur, alpha, dy):
    x0, y0, x1, y1 = [int(v) for v in box]
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([x0, y0 + dy, x1, y1 + dy], r, fill=alpha)
    img.paste((0, 0, 0, 255) if img.mode == "RGBA" else (0, 0, 0), (0, 0), m.filter(ImageFilter.GaussianBlur(blur)))


def chip(d, x, y, text, fg, bg, u, size=20):
    f = F("SemiBold", size * u)
    w = d.textlength(text, font=f) + 26 * u
    h = (size + 16) * u
    d.rounded_rectangle([x - w, y - h / 2, x, y + h / 2], h / 2, fill=bg)
    d.text((x - w / 2, y), text, font=f, fill=fg, anchor="mm")
    return w


def draw(img, key, box, rnd=None, dark=True, label=True, hint=""):
    global _HINT
    _HINT = (hint or "").lower()
    x0, y0, x1, y1 = [int(v) for v in box]
    W = x1 - x0
    u = W / 860.0                      # 1 unit = 1 px on an 860 px wide card
    r = int(18 * u)
    _shadow(img, box, r, int(30 * u), 150 if dark else 60, int(22 * u))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x1, y1], r, fill=PAPER)
    d.rounded_rectangle([x0, y0, x1, y1], r, outline=GOLD, width=max(2, int(2 * u)))
    tone = TONE.get(key, TONE["bundle"])
    p = 34 * u
    # card header
    d.text((x0 + p, y0 + 44 * u), TITLE.get(key, ""), font=F("SemiBold", 30 * u), fill=INK, anchor="lm")
    if label and key not in ("gis", "bundle"):
        d.text((x1 - p, y0 + 44 * u), "SAMPLE DATA", font=F("Medium", 15 * u), fill=MUTE, anchor="rm")
    d.line([x0 + p, y0 + 82 * u, x1 - p, y0 + 82 * u], fill=LINE, width=max(1, int(2 * u)))
    cx0, cy0, cx1, cy1 = x0 + p, y0 + 104 * u, x1 - p, y1 - p
    cw, ch = cx1 - cx0, cy1 - cy0
    fn = globals().get("_" + key, _bundle)
    fn(img, d, (cx0, cy0, cx1, cy1), u, tone)


def _rows(d, box, u, rows, size=26):
    cx0, cy0, cx1, cy1 = box
    n = len(rows)
    rh = min(74 * u, (cy1 - cy0) / n)
    for i, (name, val, status) in enumerate(rows):
        y = cy0 + i * rh + rh / 2
        d.text((cx0, y), name, font=F("Medium", size * u), fill=INK, anchor="lm")
        if status:
            fg, bg = {"PASS": (GREEN, GREEN_BG), "FAIL": (RED, RED_BG)}.get(status, (AMBER, AMBER_BG))
            w = chip(d, cx1, y, status, fg, bg, u, size=19)
            d.text((cx1 - w - 22 * u, y), val, font=F("SemiBold", size * u), fill=INK, anchor="rm")
        else:
            d.text((cx1, y), val, font=F("SemiBold", size * u), fill=INK, anchor="rm")
        if i < n - 1:
            d.line([cx0, y + rh / 2, cx1, y + rh / 2], fill=LINE, width=max(1, int(1.5 * u)))


def _dcma(img, d, box, u, tone):
    rows = [("Missing logic", "8%", "FAIL"), ("Leads", "1", "FAIL"), ("High float", "23%", "FAIL"),
            ("Critical path test", "", "PASS"), ("CPLI", "0.97", "PASS"), ("BEI", "0.50", "FAIL")]
    cx0, cy0, cx1, cy1 = box
    if cy1 - cy0 < 300 * u:
        rows = rows[:3] + rows[4:5]
    _rows(d, box, u, rows)


def _ghg(img, d, box, u, tone):
    cx0, cy0, cx1, cy1 = box
    data = [("Scope 1", 75.0), ("Scope 2", 414.0), ("Scope 3", 7.2)]
    h = cy1 - cy0
    big = h > 300 * u
    if big:
        d.text((cx0, cy0 + 30 * u), "496.2", font=F("serif", 78 * u), fill=tone, anchor="lm")
        d.text((cx0 + d.textlength("496.2", font=F("serif", 78 * u)) + 16 * u, cy0 + 40 * u), "tCO2e total",
               font=F("Medium", 24 * u), fill=MUTE, anchor="lm")
        cy0 += 92 * u
    rh = (cy1 - cy0) / 3
    lw = 150 * u
    mx = max(v for _, v in data)
    for i, (n, v) in enumerate(data):
        y = cy0 + i * rh + rh / 2
        d.text((cx0, y), n, font=F("Medium", 26 * u), fill=INK, anchor="lm")
        bw = (cx1 - cx0 - lw - 120 * u) * v / mx
        bh = min(34 * u, rh * 0.5)
        d.rounded_rectangle([cx0 + lw, y - bh / 2, cx0 + lw + max(bw, 6 * u), y + bh / 2], int(6 * u),
                            fill=tone if i != 1 else GOLD)
        d.text((cx1, y), f"{v:,.1f}", font=F("SemiBold", 26 * u), fill=INK, anchor="rm")


def _hse(img, d, box, u, tone):
    cx0, cy0, cx1, cy1 = box
    tiles = [("LTIFR", "4.88"), ("TRIR", "2.44"), ("Near misses", "1")]
    gap = 16 * u
    tw = (cx1 - cx0 - 2 * gap) / 3
    th = min(150 * u, (cy1 - cy0) * 0.55)
    for i, (k, v) in enumerate(tiles):
        x = cx0 + i * (tw + gap)
        d.rounded_rectangle([x, cy0, x + tw, cy0 + th], int(12 * u), fill=(247, 244, 238))
        d.text((x + 18 * u, cy0 + 30 * u), k, font=F("Medium", 20 * u), fill=MUTE, anchor="lm")
        d.text((x + 18 * u, cy0 + th - 18 * u), v, font=F("serif", 60 * u), fill=tone, anchor="ls")
    by0 = cy0 + th + 30 * u
    if cy1 - by0 > 90 * u:
        months = "JFMAMJJASOND"
        vals = [0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0]
        nm = [0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
        bw = (cx1 - cx0) / 12
        base = cy1 - 30 * u
        top = by0 + 10 * u
        d.line([cx0, base, cx1, base], fill=LINE, width=max(1, int(2 * u)))
        for i in range(12):
            x = cx0 + i * bw + bw / 2
            if vals[i]:
                d.rounded_rectangle([x - bw * 0.22, top, x + bw * 0.22, base], int(4 * u), fill=tone)
            if nm[i]:
                d.rounded_rectangle([x - bw * 0.22, (top + base) / 2, x + bw * 0.22, base], int(4 * u), fill=GOLD)
            d.text((x, base + 16 * u), months[i], font=F("Medium", 17 * u), fill=MUTE, anchor="mm")


def _iso(img, d, box, u, tone):
    cx0, cy0, cx1, cy1 = box
    gw = min(cy1 - cy0 - 40 * u, (cx1 - cx0) * 0.5)
    cell = gw / 3
    gx, gy = cx0, cy0
    cols = [[(231, 243, 236), (252, 240, 214), (250, 229, 226)],
            [(252, 240, 214), (250, 229, 226), (244, 196, 190)],
            [(250, 229, 226), (244, 196, 190), (230, 160, 150)]]
    for r in range(3):
        for c in range(3):
            d.rectangle([gx + c * cell, gy + (2 - r) * cell, gx + (c + 1) * cell - 3 * u, gy + (3 - r) * cell - 3 * u], fill=cols[r][c])
            sc = (r + 1) * (c + 1) * 1
            d.text((gx + c * cell + cell / 2, gy + (2 - r) * cell + cell / 2), str(sc), font=F("SemiBold", 22 * u), fill=INK, anchor="mm")
    d.text((gx, gy + gw + 22 * u), "Severity x frequency = score", font=F("Medium", 17 * u), fill=MUTE, anchor="lm")
    tx = gx + gw + 40 * u
    rows = [("Aspects assessed", "4"), ("Significant", "3"), ("Legal requirements", "3"), ("Reviews overdue", "2")]
    _rows(d, (tx, cy0, cx1, cy0 + gw), u, [(a, b, None) for a, b in rows], size=22)


def _vsme(img, d, box, u, tone):
    cx0, cy0, cx1, cy1 = box
    codes = [f"B{i}" for i in range(1, 12)] + [f"C{i}" for i in range(1, 10)]
    done = set(codes[:14])
    cols = 5
    gap = 12 * u
    cw = (cx1 - cx0 - (cols - 1) * gap) / cols
    rows = (len(codes) + cols - 1) // cols
    chh = min(62 * u, (cy1 - cy0 - 70 * u - (rows - 1) * gap) / rows)
    for i, c in enumerate(codes):
        x = cx0 + (i % cols) * (cw + gap)
        y = cy0 + (i // cols) * (chh + gap)
        ok = c in done
        d.rounded_rectangle([x, y, x + cw, y + chh], int(10 * u), fill=GREEN_BG if ok else (244, 242, 238))
        d.text((x + cw / 2, y + chh / 2), c + ("  ✓" if False else ""), font=F("SemiBold", 22 * u), fill=GREEN if ok else MUTE, anchor="mm")
    y = cy0 + rows * (chh + gap) + 18 * u
    if y + 30 * u < cy1:
        d.rounded_rectangle([cx0, y, cx1, y + 18 * u], int(9 * u), fill=(240, 236, 228))
        d.rounded_rectangle([cx0, y, cx0 + (cx1 - cx0) * 14 / 20, y + 18 * u], int(9 * u), fill=tone)
        d.text((cx1, y + 44 * u), "14 of 20 disclosures ready", font=F("Medium", 20 * u), fill=MUTE, anchor="rm")


def _sbcc(img, d, box, u, tone):
    cx0, cy0, cx1, cy1 = box
    tiles = [("Revenue vs last month", "+12%"), ("Gross margin", "38%"), ("Cash runway", "7 mo")]
    gap = 16 * u
    tw = (cx1 - cx0 - 2 * gap) / 3
    th = min(150 * u, (cy1 - cy0) * 0.5)
    for i, (k, v) in enumerate(tiles):
        x = cx0 + i * (tw + gap)
        d.rounded_rectangle([x, cy0, x + tw, cy0 + th], int(12 * u), fill=(247, 244, 238))
        d.text((x + 16 * u, cy0 + 28 * u), k, font=F("Medium", 17 * u), fill=MUTE, anchor="lm")
        d.text((x + 16 * u, cy0 + th - 16 * u), v, font=F("serif", 54 * u), fill=tone, anchor="ls")
    by0, base = cy0 + th + 30 * u, cy1 - 10 * u
    if base - by0 > 80 * u:
        vals = [42, 48, 45, 55, 60, 58, 66, 71]
        bw = (cx1 - cx0) / len(vals)
        for i, v in enumerate(vals):
            x = cx0 + i * bw + bw * 0.2
            top = base - (base - by0) * v / 75
            d.rounded_rectangle([x, top, x + bw * 0.6, base], int(5 * u), fill=GOLD if i == len(vals) - 1 else tone)


def _bundle(img, d, box, u, tone):
    items = [("GHG Inventory Calculator", "Scope 1, 2, 3"), ("VSME Report Workbook", "B1 to C9"),
             ("DCMA 14-Point Check", "Primavera P6"), ("HSE Register & KPIs", "LTIFR, TRIR"),
             ("ISO 14001 Registers", "Aspects, legal")]
    cx0, cy0, cx1, cy1 = box
    rh = (cy1 - cy0) / len(items)
    for i, (a, b) in enumerate(items):
        y = cy0 + i * rh + rh / 2
        d.text((cx0, y), f"{i + 1:02d}", font=F("serif", 34 * u), fill=GOLD, anchor="lm")
        d.text((cx0 + 70 * u, y), a, font=F("SemiBold", 26 * u), fill=INK, anchor="lm")
        d.text((cx1, y), b, font=F("Medium", 20 * u), fill=MUTE, anchor="rm")
        if i < len(items) - 1:
            d.line([cx0 + 70 * u, y + rh / 2, cx1, y + rh / 2], fill=LINE, width=max(1, int(1.5 * u)))


def _gis(img, d, box, u, tone, _cache={}):
    cx0, cy0, cx1, cy1 = [int(v) for v in box]
    maps = sorted(glob.glob(os.path.join(ROOT, "content", "gis", "*.jpg")))
    if not maps:
        return _bundle(img, d, box, u, tone)
    words = {"solar": "solar", "suitab": "solar", "flood": "flood", "landslide": "flood", "buffer": "buffer",
             "eia": "buffer", "route": "route", "corridor": "route", "pipeline": "route", "biodivers": "biodiversity",
             "habitat": "biodiversity", "co2": "co2", "carbon": "co2", "emission": "co2"}
    want = next((v for k, v in words.items() if k in _HINT), None)
    pick = [m for m in maps if want and want in os.path.basename(m)]
    m = Image.open(pick[0] if pick else maps[int(cx0 + cy0) % len(maps)]).convert("RGB")
    m = m.crop((0, int(m.height * 0.08), int(m.width * 0.64), int(m.height * 0.92)))   # the map itself, not the legend panel
    w, h = cx1 - cx0, cy1 - cy0
    s = max(w / m.width, h / m.height)
    m = m.resize((int(m.width * s) + 1, int(m.height * s) + 1), Image.LANCZOS)
    m = m.crop(((m.width - w) // 2, (m.height - h) // 2, (m.width - w) // 2 + w, (m.height - h) // 2 + h))
    img.paste(m, (cx0, cy0))


def height_for(key, width):
    """Natural card height for a visual at this card width."""
    u = width / 860.0
    return int({"dcma": 560, "ghg": 470, "hse": 520, "iso": 440, "vsme": 520, "sbcc": 480, "bundle": 520, "gis": 560}.get(key, 500) * u)
