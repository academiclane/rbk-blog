#!/usr/bin/env python3
"""Premium Pinterest pin designs ("RBK Signature" style), built around REAL screenshots of the templates.

Look: jewel-tone or ivory backgrounds, champagne-gold accents, serif display headlines (DM Serif Display),
light sans body text (Poppins), fine gold hairlines, numbered points, a short hook line above every headline.

render(spec, out) draws one 1000x1500 pin. spec keys:
  key      product key (ghg, vsme, dcma, hse, iso, bundle, sbcc, gis)
  layout   window | checklist | zoom | question | steps
  hook     short scroll-stopping line shown above the headline (max ~44 chars), e.g. "Most P6 schedules fail check 5."
  title    headline (max ~64 chars)
  kicker   short label in capitals (shown in the header)
  points   3-4 short benefit/check/step lines (max ~44 chars each)
  stat     optional {"value": "14", "label": "checks scored automatically"} shown as a large gold figure
  cta      call to action (max ~26 chars)
  seed     integer for variation (screenshot choice, crop, composition)
"""
import glob, os, random, re
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONTS = os.path.join(HERE, "fonts")
SHOTS = os.path.join(ROOT, "content", "shots")
COVERS = os.path.join(ROOT, "content", "covers")
W, H, S = 1000, 1500, 2          # final size and supersampling factor

GOLD = (201, 169, 106)
GOLD_LT = (226, 203, 152)
IVORY = (246, 241, 232)
IVORY2 = (234, 226, 212)
INK = (20, 23, 28)
MUTE = (98, 104, 112)
OBSIDIAN = (11, 13, 17)

THEME = {   # jewel tone (dark backgrounds), secondary tone, label
    "ghg":    ((16, 64, 54), (8, 30, 26), "CARBON ACCOUNTING"),
    "vsme":   ((22, 43, 92), (10, 19, 44), "ESG REPORTING"),
    "dcma":   ((50, 26, 74), (20, 11, 32), "PROJECT CONTROLS"),
    "hse":    ((92, 24, 30), (36, 10, 13), "HEALTH & SAFETY"),
    "iso":    ((24, 62, 40), (10, 27, 18), "ISO 14001"),
    "bundle": ((30, 33, 40), (11, 13, 17), "THE COMPLETE TOOLKIT"),
    "sbcc":   ((10, 58, 62), (5, 24, 27), "SMALL BUSINESS"),
    "gis":    ((14, 42, 66), (6, 18, 30), "GIS & MAPPING"),
    "cbam":   ((28, 48, 72), (10, 18, 30), "CBAM & TRADE"),
    "dma":    ((12, 66, 74), (5, 26, 30), "CSRD / ESRS"),
    "evm":    ((74, 50, 18), (30, 20, 8), "PROJECT CONTROLS"),
    "hira":   ((110, 36, 14), (40, 13, 6), "HEALTH & SAFETY"),
}
NAMES = {"gis": "GIS map", "ghg": "GHG Inventory Calculator", "vsme": "VSME Report Workbook", "dcma": "DCMA 14-Point Schedule Check",
         "hse": "HSE Incident Register & KPIs", "iso": "ISO 14001 Aspects & Legal Register",
         "bundle": "ESG, HSE & Planning Toolkit", "sbcc": "Small Business Command Center",
         "cbam": "CBAM Emissions & Certificate Calculator", "dma": "Double Materiality Assessment Workbook",
         "evm": "Earned Value & S-Curve Tracker", "hira": "HSE Risk Assessment Register"}
def _load_catalog_themes():
    """Products added automatically from the shops (scripts/sync_shop.py) carry their own colours and names."""
    try:
        import catalog
        for p in catalog.load():
            if p["key"] in THEME or not p.get("tone"):
                continue
            t = tuple(int(c) for c in p["tone"][:3])
            THEME[p["key"]] = (t, tuple(int(c * 0.42) for c in t), (p.get("label") or "EXCEL TEMPLATE").upper())
            NAMES[p["key"]] = p.get("name") or p["title"][:38]
    except Exception as e:
        print("catalogue themes not loaded:", e)


_load_catalog_themes()
FONTFILE = {"serif": "DMSerifDisplay-Regular.ttf", "serif-i": "DMSerifDisplay-Italic.ttf"}
_fc = {}


def F(weight, size):
    """weight: serif | serif-i | ExtraLight | Light | Regular | Medium | SemiBold | Bold | ExtraBold."""
    k = (weight, size)
    if k not in _fc:
        fn = FONTFILE.get(weight, f"Poppins-{weight}.ttf")
        _fc[k] = ImageFont.truetype(os.path.join(FONTS, fn), int(size * S))
    return _fc[k]


def wrap(d, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(d, text, width, max_lines, weight="serif", sizes=(80, 74, 68, 62, 56, 52, 48, 44)):
    for sz in sizes:
        f = F(weight, sz)
        ls = wrap(d, text, f, width)
        if len(ls) <= max_lines:
            return f, ls, sz
    f = F(weight, sizes[-1])
    return f, wrap(d, text, f, width)[:max_lines], sizes[-1]


def spaced(d, xy, text, font, fill, track=3, anchor="l"):
    """Letter-spaced text (small caps look). anchor l | r | m on the x position; y is the vertical middle."""
    x, y = xy
    tw = sum(d.textlength(c, font=font) for c in text) + track * S * (len(text) - 1)
    if anchor == "r":
        x -= tw
    elif anchor == "m":
        x -= tw / 2
    for c in text:
        d.text((x, y), c, font=font, fill=fill, anchor="lm")
        x += d.textlength(c, font=font) + track * S
    return tw


def lines_text(d, x, y, ls, font, fill, lh):
    for l in ls:
        d.text((x, y), l, font=font, fill=fill)
        y += lh
    return y


def clean(p):
    return re.sub(r"^\s*(?:\d+[.)]|[-*•✓])\s*", "", str(p)).strip()


# ---------- screenshots ----------
def shots_for(key):
    if key == "gis":
        return sorted(glob.glob(os.path.join(ROOT, "content", "gis", "*.jpg")))
    keys = ["ghg", "vsme", "dcma", "hse", "iso"] if key == "bundle" else [key]
    out = []
    for k in keys:
        out += sorted(glob.glob(os.path.join(SHOTS, f"{k}_*.jpg")))
    if not out and os.path.exists(os.path.join(COVERS, f"{key}.jpg")):
        out = [os.path.join(COVERS, f"{key}.jpg")]
    return out


def trimmed(path):
    """Screenshot cropped to the area that actually has content (drops empty input rows and blank margins)."""
    im = Image.open(path).convert("RGB")
    if "/gis/" in path.replace("\\", "/"):
        return im
    g = im.convert("L").point(lambda v: 255 if v < 135 else 0)
    rows = list(g.resize((1, im.height), Image.BOX).tobytes())
    cols = list(g.resize((im.width, 1), Image.BOX).tobytes())
    rr = [i for i, v in enumerate(rows) if v > 2]
    cc = [i for i, v in enumerate(cols) if v > 2]
    if not rr or not cc:
        return im
    pad = 14
    box = (max(0, cc[0] - pad), max(0, rr[0] - pad), min(im.width, cc[-1] + pad), min(im.height, rr[-1] + pad))
    return im.crop(box)


def shadow(base, box, radius, blur=34, offset=(0, 26), alpha=150):
    x0, y0, x1, y1 = [int(v) for v in box]
    sh = Image.new("L", base.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([x0 + offset[0] * S, y0 + offset[1] * S, x1 + offset[0] * S, y1 + offset[1] * S],
                                         radius, fill=alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(blur * S))
    base.paste((0, 0, 0, 255), (0, 0), sh)


def card_h(shot_path, width):
    """Card height that shows the whole (trimmed) screenshot at this card width."""
    sh = trimmed(shot_path)
    iw = width - 32 * S
    return int(38 * S + 4 * S + iw * sh.height / sh.width + 16 * S)


def place(base, shot_path, x0, y, x1, avail, dark, crop_top=0.0):
    """Card in a region: shrink to the screenshot's height and centre it in the free space."""
    ch = min(avail, card_h(shot_path, x1 - x0))
    yy = y + (avail - ch) // 2
    card(base, shot_path, (x0, yy, x1, yy + ch), dark, crop_top=crop_top)
    return yy, ch


def card(base, shot_path, box, dark, label=None, crop_top=0.0):
    """Gallery-style card: real screenshot on white, fine gold border, soft deep shadow, small caption."""
    x0, y0, x1, y1 = [int(v) for v in box]
    label = label or ("PROJECT EXAMPLE" if "/gis/" in shot_path.replace("\\", "/") else "INSIDE THE TEMPLATE")
    r = 16 * S
    shadow(base, box, r, alpha=170 if dark else 70)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([x0, y0, x1, y1], r, fill=(255, 255, 255, 255))
    pad = 16 * S
    cap = 38 * S
    spaced(d, (x0 + pad + 4 * S, y0 + cap / 2 + 4 * S), label, F("Medium", 11), MUTE + (255,), track=3)
    d.ellipse([x1 - pad - 10 * S, y0 + cap / 2 - 1 * S, x1 - pad - 2 * S, y0 + cap / 2 + 7 * S], fill=GOLD + (255,))
    inner = (x0 + pad, y0 + cap + 4 * S, x1 - pad, y1 - pad)
    iw, ih = inner[2] - inner[0], inner[3] - inner[1]
    sh = trimmed(shot_path)
    # fit: fill the width, but never upscale tiny crops too much; centre vertically if short
    scale = iw / sh.width
    sh = sh.resize((max(1, int(sh.width * scale)), max(1, int(sh.height * scale))), Image.LANCZOS)
    top = int(crop_top * max(0, sh.height - ih))
    sh = sh.crop((0, top, iw, min(sh.height, top + ih)))
    canvas = Image.new("RGB", (iw, ih), (255, 255, 255))
    canvas.paste(sh, (0, max(0, (ih - sh.height) // 3)))
    # soft fade at the bottom edge so cut-off rows look intentional
    fade = Image.linear_gradient("L").resize((iw, int(ih * 0.18)))
    canvas.paste((255, 255, 255), (0, ih - fade.height), fade)
    m = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, iw, ih], 8 * S, fill=255)
    base.paste(canvas, (inner[0], inner[1]), m)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([x0, y0, x1, y1], r, outline=GOLD + (255,), width=max(2, int(1.2 * S)))


# ---------- backgrounds and chrome ----------
def background(key, dark, rnd):
    tone, deep, _ = THEME.get(key, THEME["bundle"])
    if dark:
        top, bot = tone, deep
    else:
        top, bot = IVORY, IVORY2
    g = Image.linear_gradient("L").resize((W * S, H * S))
    img = Image.composite(Image.new("RGB", g.size, bot), Image.new("RGB", g.size, top), g).convert("RGBA")
    # soft light pools (gold) for depth
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gx = rnd.choice([0.92, 0.08])
    gd.ellipse([W * S * (gx - 0.5), -H * S * 0.18, W * S * (gx + 0.5), H * S * 0.32], fill=GOLD + (34 if dark else 40,))
    gd.ellipse([W * S * (1 - gx - 0.45), H * S * 0.72, W * S * (1 - gx + 0.45), H * S * 1.15], fill=(tone if not dark else GOLD) + (16,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120 * S)))
    # fine grain for a printed, tactile feel
    n = Image.effect_noise((W * S // 2, H * S // 2), 28).resize(img.size)
    n = n.point(lambda v: max(0, min(255, v - 128 + 8)) if dark else 0)
    if dark:
        img.alpha_composite(Image.merge("RGBA", (n, n, n, n.point(lambda v: min(v, 10)))))
    return img


def frame(d, dark):
    m = 26 * S
    d.rectangle([m, m, W * S - m, H * S - m], outline=GOLD + (150 if dark else 190,), width=max(2, int(1.1 * S)))


def header(d, kicker, dark):
    y = 78 * S
    x = 70 * S
    col = IVORY if dark else INK
    # monogram
    d.rectangle([x, y - 19 * S, x + 38 * S, y + 19 * S], outline=GOLD + (255,), width=2 * S)
    d.text((x + 19 * S, y + 1 * S), "R", font=F("serif", 26), fill=GOLD + (255,), anchor="mm")
    spaced(d, (x + 54 * S, y), "RASOOL BUX KHOSO", F("Medium", 17), col + (240,), track=4)
    spaced(d, (W * S - 70 * S, y), kicker[:24], F("SemiBold", 16), GOLD + (255,), track=4, anchor="r")


def hook_line(d, x, y, text, dark, width):
    if not text:
        return y
    d.line([x, y + 26 * S, x + 44 * S, y + 26 * S], fill=GOLD + (255,), width=2 * S)
    f = F("serif-i", 34)
    ls = wrap(d, text, f, width - 60 * S)[:2]
    for i, l in enumerate(ls):
        d.text((x + 60 * S, y + i * 44 * S), l, font=f, fill=(GOLD_LT if dark else (150, 116, 56)) + (255,))
    return y + len(ls) * 44 * S + 26 * S


def numbered(d, x, y, items, dark, width, size=25, gap=26, max_lines=2):
    col = IVORY if dark else INK
    for i, p in enumerate(items, 1):
        d.text((x, y - 6 * S), f"{i:02d}", font=F("serif", 34), fill=GOLD + (255,))
        f = F("Light" if dark else "Regular", size)
        ls = wrap(d, p, f, width - 78 * S)[:max_lines]
        for k, l in enumerate(ls):
            d.text((x + 74 * S, y + k * int(size * 1.4 * S)), l, font=f, fill=col + (240,))
        h = max(44 * S, len(ls) * int(size * 1.4 * S))
        y += h + gap * S
        if i < len(items):
            d.line([x, y - gap * S / 2, x + width, y - gap * S / 2], fill=GOLD + (70 if dark else 110,), width=max(1, S))
    return y


def stat_block(d, x, y, stat, dark):
    v, lab = str(stat.get("value", ""))[:8], str(stat.get("label", ""))[:48]
    if not v:
        return y
    f = F("serif", 124)
    d.text((x, y + 70 * S), v, font=f, fill=GOLD + (255,), anchor="ls")
    vw = d.textlength(v, font=f)
    d.line([x + vw + 26 * S, y - 30 * S, x + vw + 26 * S, y + 64 * S], fill=GOLD + (140,), width=max(1, S))
    lf = F("Regular", 32)
    ls = wrap(d, lab, lf, W * S - x * 2 - vw - 60 * S)[:2]
    ly = y + 17 * S - (len(ls) - 1) * 19 * S
    for k, l in enumerate(ls):
        d.text((x + vw + 52 * S, ly + k * 38 * S), l, font=lf, fill=(IVORY if dark else INK) + (235,), anchor="lm")
    return y + 120 * S


def cta(d, y, text, dark):
    """Gold pill on dark; ink pill with gold text on ivory. Text letter-spaced, with an arrow."""
    text = text.upper()[:26]
    f = F("SemiBold", 21)
    tw = sum(d.textlength(c, font=f) for c in text) + 3 * S * (len(text) - 1)
    w, h = tw + 130 * S, 84 * S
    x = (W * S - w) / 2
    bg, fg = (GOLD, INK) if dark else (INK, GOLD_LT)
    d.rounded_rectangle([x, y, x + w, y + h], h / 2, fill=bg + (255,))
    spaced(d, (x + 44 * S, y + h / 2), text, f, fg + (255,), track=3)
    ax = x + w - 46 * S
    d.line([(ax - 14 * S, y + h / 2), (ax + 8 * S, y + h / 2)], fill=fg + (255,), width=2 * S)
    d.line([(ax, y + h / 2 - 8 * S), (ax + 8 * S, y + h / 2), (ax, y + h / 2 + 8 * S)], fill=fg + (255,), width=2 * S)
    spaced(d, (W * S / 2, y + h + 42 * S), "RASOOLBUXKHOSO.COM", F("Medium", 16),
           (IVORY if dark else MUTE) + (190,), track=5, anchor="m")


def loupe(base, shot_path, centre, radius, rnd):
    """Magnifier circle showing a detail of the sheet, with a gold ring."""
    sh = trimmed(shot_path)
    zw = int(min(sh.width, sh.height) * 0.42)
    zx = int((sh.width - zw) * rnd.uniform(0.0, 0.35))
    zy = int((sh.height - zw) * rnd.uniform(0.0, 0.25))
    det = sh.crop((zx, zy, zx + zw, zy + zw)).resize((2 * radius, 2 * radius), Image.LANCZOS)
    cx, cy = centre
    box = (cx - radius, cy - radius, cx + radius, cy + radius)
    shadow(base, box, radius, blur=26, offset=(0, 18), alpha=170)
    m = Image.new("L", det.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, det.width, det.height], fill=255)
    base.paste(det, (int(box[0]), int(box[1])), m)
    d = ImageDraw.Draw(base)
    d.ellipse(box, outline=GOLD + (255,), width=6 * S)
    d.ellipse([box[0] - 10 * S, box[1] - 10 * S, box[2] + 10 * S, box[3] + 10 * S], outline=GOLD + (110,), width=max(1, S))


# ---------- render ----------
LAYOUTS = ["window", "checklist", "zoom", "question", "steps"]


def _visual(img, key, x0, y, x1, avail, dark, rnd, hint=""):
    import visualkit
    h = min(avail, visualkit.height_for(key, x1 - x0))
    if h < 260 * S:
        return y
    yy = y + min((avail - h) // 2, 30 * S)
    visualkit.draw(img, key, (x0, yy, x1, yy + h), rnd, dark=dark, hint=hint)
    return yy + h


def _points(d, x, y, items, dark, width, size=34, gap=22):
    col = IVORY if dark else INK
    for i, p in enumerate(items, 1):
        d.text((x, y + 2 * S), f"{i:02d}", font=F("serif", size + 6), fill=GOLD + (255,))
        f = F("Regular", size)
        ls = wrap(d, p, f, width - 86 * S)[:2]
        for k, l in enumerate(ls):
            d.text((x + 84 * S, y + k * int(size * 1.3 * S)), l, font=f, fill=col + (250,))
        y += max(int(size * 1.35 * S), len(ls) * int(size * 1.3 * S)) + gap * S
        if i < len(items):
            d.line([x + 84 * S, y - gap * S / 2, x + width, y - gap * S / 2], fill=GOLD + (80 if dark else 120,), width=max(1, S))
    return y


def _hook(d, x, y, text, dark, width, size=40):
    if not text:
        return y
    f = F("serif-i", size)
    ls = wrap(d, text, f, width)[:2]
    for i, l in enumerate(ls):
        d.text((x, y + i * int(size * 1.22 * S)), l, font=f, fill=(GOLD_LT if dark else (140, 106, 46)) + (255,))
    return y + len(ls) * int(size * 1.22 * S) + 22 * S


def render(spec, out):
    """Pin, 1000x1500 (2:3, Pinterest's recommended ratio). Big serif headline readable in the grid,
    a hook line, a clean drawn visual of the product output, 2-3 short points and one call to action."""
    key = spec.get("key", "bundle")
    key = key if key in THEME else "bundle"
    label = THEME[key][2]
    rnd = random.Random(spec.get("seed", 0))
    layout = spec.get("layout") if spec.get("layout") in LAYOUTS else rnd.choice(LAYOUTS)
    title = clean(spec.get("title") or NAMES[key])
    hook = clean(spec.get("hook") or "")[:60]
    kicker = (spec.get("kicker") or label).upper()
    pts = [clean(p)[:48] for p in (spec.get("points") or []) if clean(p)][:3] or \
          ["Ready-made Excel workbook", "Formulas and checks built in", "Example rows show the format"]
    stat = spec.get("stat") if isinstance(spec.get("stat"), dict) else None
    cta_t = (spec.get("cta") or "See the template")[:24]
    dark = layout in ("window", "zoom", "steps") or (layout == "checklist" and rnd.random() < 0.4)
    img = background(key, dark, rnd)
    d = ImageDraw.Draw(img)
    frame(d, dark)
    header(d, kicker, dark)
    M = 68 * S
    CW = W * S - 2 * M
    col = IVORY if dark else INK
    y = 140 * S
    bottom = (H - 215) * S             # top of the call-to-action area

    def head(y, sizes=(96, 90, 84, 78, 72, 66), lines=3):
        f, ls, sz = fit(d, title, CW, lines, sizes=sizes)
        return lines_text(d, M, y, ls, f, col + (255,), int(sz * 1.04 * S)) + 26 * S

    if layout == "zoom":                     # visual first, then headline
        y = _hook(d, M, y, hook, dark, CW)
        y = _visual(img, key, M, y, W * S - M, 560 * S, dark, rnd, title) + 50 * S
        d = ImageDraw.Draw(img)
        y = head(y, sizes=(84, 78, 72, 66, 60))
        if bottom - y > 90 * S:
            _points(d, M, y, pts[:1], dark, CW, size=32)
    elif layout == "question":
        y = head(y + 10 * S, sizes=(104, 96, 90, 84, 78, 72), lines=4)
        y = _hook(d, M, y, hook or "The answer fits in one workbook.", dark, CW)
        y = _visual(img, key, M, y + 6 * S, W * S - M, min(500 * S, bottom - y - 220 * S), dark, rnd, title) + 50 * S
        d = ImageDraw.Draw(img)
        if bottom - y > 80 * S:
            _points(d, M, y, pts[:max(1, min(3, int((bottom - y) // (76 * S))))], dark, CW, size=32, gap=16)
    elif layout == "steps":
        y = _hook(d, M, y, hook, dark, CW)
        y = head(y) + 10 * S
        for i, p in enumerate(pts[:3], 1):
            d.text((M, y - 16 * S), f"{i:02d}", font=F("serif", 88), fill=GOLD + (255,))
            fz = F("Regular", 36)
            ls2 = wrap(d, p, fz, CW - 150 * S)[:2]
            for k, l in enumerate(ls2):
                d.text((M + 150 * S, y + 10 * S + k * 46 * S), l, font=fz, fill=IVORY + (250,))
            y += max(118 * S, len(ls2) * 46 * S + 40 * S)
            if i < len(pts[:3]):
                d.line([M + 150 * S, y - 22 * S, W * S - M, y - 22 * S], fill=GOLD + (90,), width=max(1, S))
        if bottom - y > 300 * S:
            _visual(img, key, M + 40 * S, y + 10 * S, W * S - M - 40 * S, bottom - y - 50 * S, dark, rnd, title)
    elif layout == "checklist":
        y = _hook(d, M, y, hook, dark, CW)
        y = head(y) + 10 * S
        for p in pts[:3]:
            bx = 42 * S
            d.rectangle([M, y + 4 * S, M + bx, y + 4 * S + bx], outline=GOLD + (255,), width=3 * S)
            d.line([(M + 10 * S, y + 26 * S), (M + 19 * S, y + 36 * S), (M + 34 * S, y + 14 * S)], fill=GOLD + (255,), width=4 * S)
            fz = F("Regular", 36)
            ls2 = wrap(d, p, fz, CW - 70 * S)[:2]
            for k, l in enumerate(ls2):
                d.text((M + 70 * S, y + k * 46 * S), l, font=fz, fill=col + (250,))
            y += max(64 * S, len(ls2) * 46 * S) + 26 * S
        if bottom - y > 300 * S:
            _visual(img, key, M + 30 * S, y + 6 * S, W * S - M - 30 * S, bottom - y - 40 * S, dark, rnd, title)
    else:  # window: hook, headline, visual, stat or points
        y = _hook(d, M, y, hook, dark, CW)
        y = head(y)
        room = bottom - y
        vh = min(520 * S, room - (150 * S if (stat or pts) else 0))
        y = _visual(img, key, M, y, W * S - M, vh, dark, rnd, title) + 44 * S
        d = ImageDraw.Draw(img)
        if stat and bottom - y > 120 * S:
            stat_block(d, M, y, stat, dark)
        elif bottom - y > 80 * S:
            n = max(1, min(2, int((bottom - y) // (70 * S))))
            _points(d, M, y, pts[:n], dark, CW, size=32, gap=16)

    cta(d, (H - 190) * S, cta_t, dark)
    img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    img.save(out, "JPEG", quality=88, progressive=True)
    return layout


HOOKS = {   # honest, expert fallback hooks when a post has no hook of its own
    "ghg": ["Every tonne should trace back to an invoice.", "Scope 2 has two answers. Report both.", "Carbon numbers that survive an audit."],
    "vsme": ["What banks and buyers will ask you for.", "The SME ESG report, without the jargon.", "Basic module first. Then Comprehensive."],
    "dcma": ["What a schedule reviewer checks first.", "Most P6 schedules fail on logic.", "A schedule is only as good as its logic."],
    "hse": ["The numbers your client reads first.", "Same injuries, different hours, new rate.", "Leading indicators prevent the next one."],
    "iso": ["What the auditor will ask to see.", "Significance needs written criteria.", "A register is evidence, not paperwork."],
    "bundle": ["Practical, audit-ready, built in the field.", "Tools a practising consultant uses.", "Less formatting. More decisions."],
    "sbcc": ["Know your numbers every Monday.", "Cash runway beats revenue as a signal.", "One sheet. Every number that matters."],
    "gis": ["Answer the site question before you buy.", "A map that supports a decision.", "Constraints first. Then the design."],
    "cbam": ["Imports now carry a carbon price.", "Actual data usually beats defaults.", "Budget the 2026 CBAM cost now."],
    "dma": ["Material means it changes decisions.", "Score impacts and risks separately.", "Your auditor will ask how you scored."],
    "evm": ["Percent complete is not progress.", "SPI and CPI tell the truth early.", "Forecast the finish before the client does."],
    "hira": ["PPE is the last line, not the first.", "Rate it before work starts.", "Residual risk is what you sign off."],
}


def pick_hook(key, seed_text):
    hs = HOOKS.get(key, HOOKS["bundle"])
    return hs[sum(map(ord, seed_text)) % len(hs)]


def article_pin(title, key, out, body="", hook=""):
    """Pinterest image for a blog article (1000x1500): hook, headline, drawn visual, the article's main sections."""
    heads = [h.strip() for h in re.findall(r"^##\s+(.+)$", body, re.M)
             if not re.match(r"(?i)(frequently asked|faq|conclusion|summary|next step)", h.strip())]
    pts = [(re.sub(r"^(step\s*\d+[:.]\s*)", "", h, flags=re.I))[:44] for h in heads][:3]
    key = key if key in THEME else "bundle"
    return render({"key": key, "layout": "window", "title": title, "kicker": "FREE GUIDE",
                   "hook": hook or pick_hook(key, title), "points": pts, "cta": "Read the guide",
                   "seed": sum(map(ord, title))}, out)


def hero_image(title, key, out, hook="", kicker="FREE GUIDE", size=(1200, 630)):
    """Blog hero and social share image, 1200x630 (1.91:1, the Open Graph size used by LinkedIn, Facebook and X).
    Left: hook, headline, author; right: drawn visual. Headline stays readable in a 550 px wide link preview."""
    global W, H
    key = key if key in THEME else "bundle"
    hook = hook or pick_hook(key, title)
    pw, ph = W, H
    W, H = size
    try:
        rnd = random.Random(sum(map(ord, title)))
        img = background(key, True, rnd)
    finally:
        W, H = pw, ph
    w, h = size[0] * S, size[1] * S
    d = ImageDraw.Draw(img)
    m = 22 * S
    d.rectangle([m, m, w - m, h - m], outline=GOLD + (150,), width=max(2, int(1.1 * S)))
    M = 64 * S
    tw = int(640 * S * size[0] / 1200)
    y = 70 * S
    d.rectangle([M, y - 17 * S, M + 34 * S, y + 17 * S], outline=GOLD + (255,), width=2 * S)
    d.text((M + 17 * S, y + 1 * S), "R", font=F("serif", 22), fill=GOLD + (255,), anchor="mm")
    spaced(d, (M + 48 * S, y), "RASOOL BUX KHOSO", F("Medium", 15), IVORY + (240,), track=4)
    spaced(d, (M + 48 * S + 290 * S, y), "·  " + kicker.upper(), F("SemiBold", 14), GOLD + (255,), track=4)
    y = 130 * S
    hf = F("serif-i", 30)
    for l in wrap(d, hook, hf, tw)[:1]:
        d.text((M, y), l, font=hf, fill=GOLD_LT + (255,))
    y += 56 * S
    f, ls, sz = fit(d, title, tw, 4, sizes=(62, 58, 54, 50, 46, 42))
    y = lines_text(d, M, y, ls, f, IVORY + (255,), int(sz * 1.08 * S))
    d.text((M, h - 70 * S), "Rasool Bux Khoso, PhD", font=F("serif", 26), fill=IVORY + (255,), anchor="ls")
    spaced(d, (M, h - 46 * S), "ESG · QHSE · PROJECT CONTROLS · GIS", F("Medium", 13), GOLD_LT + (230,), track=3)
    import visualkit
    vx0, vx1 = M + tw + 40 * S, w - 56 * S
    vh = min(h - 120 * S, visualkit.height_for(key, vx1 - vx0))
    vy = (h - vh) // 2
    visualkit.draw(img, key, (vx0, vy, vx1, vy + vh), rnd, dark=True, hint=title)
    img.convert("RGB").resize(size, Image.LANCZOS).save(out, "JPEG", quality=88, progressive=True)


def square_image(title, key, out, hook="", kicker="EXCEL TEMPLATE", size=1000):
    """Square product thumbnail (shop grids: Gumroad, Payhip). Hook, headline, drawn visual."""
    global W, H
    key = key if key in THEME else "bundle"
    hook = hook or pick_hook(key, title)
    pw, ph = W, H
    W, H = size, size
    try:
        rnd = random.Random(sum(map(ord, title)))
        img = background(key, True, rnd)
        d = ImageDraw.Draw(img)
        frame(d, True)
        header(d, kicker, True)
        M = 68 * S
        CW = W * S - 2 * M
        y = _hook(d, M, 140 * S, hook, True, CW, size=34)
        f, ls, sz = fit(d, title, CW, 3, sizes=(78, 72, 66, 60, 54))
        y = lines_text(d, M, y, ls, f, IVORY + (255,), int(sz * 1.04 * S)) + 30 * S
        import visualkit
        vh = min(H * S - 60 * S - y, visualkit.height_for(key, CW))
        visualkit.draw(img, key, (M, y, W * S - M, y + vh), rnd, dark=True, hint=title)
    finally:
        W, H = pw, ph
    img.convert("RGB").resize((size, size), Image.LANCZOS).save(out, "JPEG", quality=90, progressive=True)


# compatibility helpers used by older callers
def brand(d, x, y, deep=None, light=False):
    header(d, "", light)


def window(base, shot_path, box, title="", accent=None, crop_top=0.0):
    card(base, shot_path, box, True, crop_top=crop_top)


def check(d, x, y, col, size=26):
    d.rectangle([x, y, x + size * S, y + size * S], outline=GOLD + (255,), width=2 * S)
    d.line([(x + size * 0.25 * S, y + size * 0.52 * S), (x + size * 0.44 * S, y + size * 0.7 * S), (x + size * 0.8 * S, y + size * 0.28 * S)],
           fill=GOLD + (255,), width=3 * S)


if __name__ == "__main__":
    os.makedirs("/tmp/pk", exist_ok=True)
    for k, t in (("iso", "Environmental Aspects and Impacts Register: Worked Example"), ("hse", "How to Calculate LTIFR and TRIR Correctly"),
                 ("dcma", "Negative Float in Primavera P6: Causes and Fixes"), ("gis", "Solar Site Suitability Mapping With GIS")):
        hero_image(t, k, f"/tmp/pk/hero_{k}.jpg")
    demo = [
        dict(key="dcma", layout="window", hook="Most P6 schedules fail check five.", title="Run the DCMA 14-Point Check on Your P6 Schedule",
             kicker="Primavera P6", points=["14 checks scored automatically", "Pass or fail against DCMA thresholds", "Paste your XER export"],
             stat={"value": "14", "label": "checks scored in seconds"}, cta="See the DCMA check"),
        dict(key="hse", layout="checklist", hook="Clients read this page first.", title="What a Monthly HSE Report Must Show",
             points=["LTIFR and TRIR on the right hours base", "Near misses logged, not just injuries", "Overdue corrective actions flagged", "Trend by month and by site"], cta="Get the HSE dashboard"),
        dict(key="ghg", layout="zoom", hook="Your invoices already hold the answer.", title="Scope 1, 2 and 3 Totals in One Excel File",
             points=["Emission factor library included", "Location- and market-based Scope 2"], cta="See the GHG calculator"),
        dict(key="iso", layout="question", hook="Be ready before the auditor asks.", title="ISO 14001 Audit Next Month?",
             points=["Aspects scored for significance", "Legal register with review dates", "Overdue reviews flagged"], cta="See the ISO registers"),
        dict(key="vsme", layout="steps", hook="No consultant needed for this part.", title="Your First VSME Report in Three Steps",
             points=["Enter company basics and data", "Metrics calculate automatically", "Track every B1 to B11 disclosure"], cta="See the VSME workbook"),
        dict(key="gis", layout="window", hook="Know the risk before you buy the land.", title="Solar Site Suitability, Mapped in Days",
             points=["Slope, grid distance and land use", "Weighted overlay scoring", "Report-ready maps"], cta="See GIS services"),
    ]
    for i, s in enumerate(demo):
        s["seed"] = i * 7 + 3
        render(s, f"/tmp/pk/{i}.jpg")
    ims = [Image.open(f"/tmp/pk/{i}.jpg").resize((400, 600)) for i in range(len(demo))]
    o = Image.new("RGB", (1200, 1200), "white")
    for i, im in enumerate(ims):
        o.paste(im, ((i % 3) * 400, (i // 3) * 600))
    o.save("/tmp/pk/sheet.jpg")


# =====================================================================================================
# Explorer design (approved by the owner, Dec 2026): every image is now drawn by scripts/explorer.py.
# The functions below replace the older ones with the same names and signatures, so every caller
# (pins.py, write_post.py, refresh_images.py, blog.py) switches to the new design automatically.
# explorer.safe_poster() checks every image: text inside its box, nothing overlapping, else re-layout.
# =====================================================================================================
import explorer as _X  # noqa: E402

_LEGACY = {"window": "showcase", "zoom": "showcase", "question": "steps"}


def _badge_words(kicker, default):
    w = [x for x in re.split(r"\s+", clean(kicker or "")) if x][:2]
    return [x.capitalize() for x in w] if len(w) == 2 else default


def _ex_spec(spec):
    """Accept both the new Explorer spec and the older pin spec (layout/points/hook/stat)."""
    key = spec.get("key") if spec.get("key") in THEME else "bundle"
    typ = spec.get("type") or _LEGACY.get(spec.get("layout"), spec.get("layout")) or "steps"
    if typ not in ("steps", "checklist", "points", "formula", "compare", "showcase"):
        typ = "steps"
    steps = spec.get("steps")
    if not steps:
        steps = [{"title": p, "text": ""} for p in (spec.get("points") or []) if p]
    out = {"key": key, "type": typ, "title": spec.get("title", ""), "accent": spec.get("accent", ""),
           "subtitle": spec.get("subtitle") or spec.get("hook", ""), "steps": steps, "formula": spec.get("formula"),
           "left": spec.get("left"), "right": spec.get("right"), "tagline": spec.get("tagline") or "",
           "note": spec.get("note") or "", "badge": spec.get("badge") or ["Excel", "Template"],
           "name": NAMES.get(key, ""), "visual": typ in ("steps", "checklist", "points") and spec.get("visual", True),
           "series": spec.get("series"), "topic": spec.get("topic")}
    if typ == "formula" and not (spec.get("formula") or {}).get("terms"):
        out["type"] = "steps"
    if typ == "compare" and not (spec.get("left") and spec.get("right")):
        out["type"] = "checklist"
    if not out["series"]:
        out["series"], out["topic"] = _X.SERIES.get(key, (THEME[key][2] if key in THEME else "RBK TOOLKIT", ""))
    return out


def render(spec, out):
    _X.safe_poster(_ex_spec(spec), out, (1000, 1500))


def _article_steps(body):
    steps = []
    for m in re.finditer(r"^##\s+(.+)$\n+((?:(?!^#).*\n?)*)", body or "", re.M):
        head = re.sub(r"^\d+[.)]\s*", "", m.group(1)).strip()
        para = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", m.group(2))                 # links -> text
        para = re.sub(r"(?m)^\s*(?:[-*+]|\d+[.)])\s+", "", para)                    # list markers
        para = re.sub(r"\s+", " ", re.sub(r"[|*_`>#]", "", para)).strip()
        first = re.split(r"(?<=[.!?])\s", para)[0] if para else ""
        if head and not re.match(r"(?i)(faq|frequently|sources|references|conclusion|get the template)", head):
            steps.append({"title": _X.trim(head, 60), "text": _X.trim(first, 95)})
    return steps[:4]


def article_pin(title, key, out, body="", hook=""):
    key = key if key in THEME else "bundle"
    steps = _article_steps(body)
    spec = _ex_spec({"key": key, "type": "steps" if len(steps) >= 3 else "showcase", "title": title,
                     "subtitle": hook or pick_hook(key, title), "steps": steps, "tagline": "Full guide on the blog"})
    spec.update({"badge": ["Free", "Guide"], "visual": False})
    _X.safe_poster(spec, out, (1000, 1500))


def hero_image(title, key, out, hook="", kicker="FREE GUIDE", size=(1200, 630)):
    key = key if key in THEME else "bundle"
    spec = _ex_spec({"key": key, "title": title, "subtitle": hook, "badge": _badge_words(kicker, ["Free", "Guide"])})
    _X.safe_poster(spec, out, size)


def square_image(title, key, out, hook="", kicker="EXCEL TEMPLATE", size=1000):
    key = key if key in THEME else "bundle"
    spec = _ex_spec({"key": key, "title": title, "accent": hook if len(hook or "") <= 28 else "",
                     "badge": _badge_words(kicker, ["Excel", "Template"])})
    _X.safe_poster(spec, out, (size, size))
