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
}
NAMES = {"gis": "GIS map", "ghg": "GHG Inventory Calculator", "vsme": "VSME Report Workbook", "dcma": "DCMA 14-Point Schedule Check",
         "hse": "HSE Incident Register & KPIs", "iso": "ISO 14001 Aspects & Legal Register",
         "bundle": "ESG, HSE & Planning Toolkit", "sbcc": "Small Business Command Center"}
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
    spaced(d, (x + 54 * S, y), "RASOOL BUX KHOSO", F("Medium", 14), col + (235,), track=4)
    spaced(d, (W * S - 70 * S, y), kicker[:28], F("Medium", 13), GOLD + (255,), track=4, anchor="r")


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
    lf = F("Light" if dark else "Regular", 27)
    ls = wrap(d, lab, lf, W * S - x * 2 - vw - 60 * S)[:2]
    ly = y + 17 * S - (len(ls) - 1) * 19 * S
    for k, l in enumerate(ls):
        d.text((x + vw + 52 * S, ly + k * 38 * S), l, font=lf, fill=(IVORY if dark else INK) + (235,), anchor="lm")
    return y + 120 * S


def cta(d, y, text, dark):
    """Gold pill on dark; ink pill with gold text on ivory. Text letter-spaced, with an arrow."""
    text = text.upper()[:26]
    f = F("SemiBold", 17)
    tw = sum(d.textlength(c, font=f) for c in text) + 3 * S * (len(text) - 1)
    w, h = tw + 120 * S, 74 * S
    x = (W * S - w) / 2
    bg, fg = (GOLD, INK) if dark else (INK, GOLD_LT)
    d.rounded_rectangle([x, y, x + w, y + h], h / 2, fill=bg + (255,))
    spaced(d, (x + 44 * S, y + h / 2), text, f, fg + (255,), track=3)
    ax = x + w - 46 * S
    d.line([(ax - 14 * S, y + h / 2), (ax + 8 * S, y + h / 2)], fill=fg + (255,), width=2 * S)
    d.line([(ax, y + h / 2 - 8 * S), (ax + 8 * S, y + h / 2), (ax, y + h / 2 + 8 * S)], fill=fg + (255,), width=2 * S)
    spaced(d, (W * S / 2, y + h + 40 * S), "RASOOLBUXKHOSO.COM", F("Regular", 13),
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


def render(spec, out):
    key = spec.get("key", "bundle")
    key = key if key in THEME else "bundle"
    label = THEME[key][2]
    rnd = random.Random(spec.get("seed", 0))
    layout = spec.get("layout") if spec.get("layout") in LAYOUTS else rnd.choice(LAYOUTS)
    shots = shots_for(key) or shots_for("bundle")
    shot = shots[rnd.randrange(len(shots))]
    title = (spec.get("title") or NAMES[key]).strip()
    hook = clean(spec.get("hook") or "")[:60]
    kicker = (spec.get("kicker") or label).upper()
    pts = [clean(p)[:60] for p in (spec.get("points") or []) if clean(p)][:4] or \
          ["Ready-made Excel workbook", "Formulas and checks built in", "Example rows show the format"]
    stat = spec.get("stat") if isinstance(spec.get("stat"), dict) else None
    cta_t = (spec.get("cta") or "See the template")[:26]
    dark = layout in ("window", "zoom", "steps")
    if layout == "checklist":
        dark = rnd.random() < 0.35
    img = background(key, dark, rnd)
    d = ImageDraw.Draw(img)
    frame(d, dark)
    header(d, kicker, dark)
    M = 70 * S
    CW = W * S - 2 * M
    col = IVORY if dark else INK
    y = 150 * S

    if layout == "window":
        y = hook_line(d, M, y, hook, dark, CW)
        f, ls, sz = fit(d, title, CW, 3, sizes=(74, 68, 62, 56, 52, 48))
        y = lines_text(d, M, y, ls, f, col + (255,), int(sz * 1.08 * S)) + 34 * S
        ch = min(470 * S, card_h(shot, CW))
        card(img, shot, (M, y, W * S - M, y + ch), dark, crop_top=rnd.random() * 0.2)
        d = ImageDraw.Draw(img)
        y += ch + 56 * S
        if stat and y < (H - 420) * S:
            y = stat_block(d, M, y + 20 * S, stat, dark)
            pts = [p for p in pts if str(stat.get("value", "")) not in p] or pts
        room = (H - 230) * S - y
        n = max(1, min(3, int(room // (78 * S))))
        numbered(d, M, y, pts[:n], dark, CW, size=24, gap=20, max_lines=1)

    elif layout == "checklist":
        y = hook_line(d, M, y, hook, dark, CW)
        f, ls, sz = fit(d, title, CW, 3, sizes=(72, 66, 60, 54, 50, 46))
        y = lines_text(d, M, y, ls, f, col + (255,), int(sz * 1.08 * S)) + 40 * S
        for p in pts:
            bx = 34 * S
            d.rectangle([M, y, M + bx, y + bx], outline=GOLD + (255,), width=2 * S)
            d.line([(M + 8 * S, y + 18 * S), (M + 15 * S, y + 25 * S), (M + 28 * S, y + 9 * S)], fill=GOLD + (255,), width=3 * S)
            fz = F("Light" if dark else "Regular", 26)
            ls2 = wrap(d, p, fz, CW - 60 * S)[:2]
            for k, l in enumerate(ls2):
                d.text((M + 58 * S, y - 2 * S + k * 36 * S), l, font=fz, fill=col + (240,))
            y += max(54 * S, len(ls2) * 36 * S) + 18 * S
            d.line([M, y - 10 * S, W * S - M, y - 10 * S], fill=GOLD + (60 if dark else 90,), width=max(1, S))
        y += 22 * S
        ch = (H - 250) * S - y
        if ch > 230 * S:
            place(img, shot, M + 50 * S, y, W * S - M - 50 * S, ch, dark)
            d = ImageDraw.Draw(img)

    elif layout == "zoom":
        y = hook_line(d, M, y, hook, dark, CW)
        ch = max(380 * S, min(540 * S, card_h(shot, CW - 60 * S)))
        card(img, shot, (M, y, W * S - M - 60 * S, y + ch), dark)
        loupe(img, shot, (W * S - M - 120 * S, y + ch - 40 * S), 150 * S, rnd)
        d = ImageDraw.Draw(img)
        y += ch + 150 * S
        f, ls, sz = fit(d, title, CW, 3, sizes=(66, 60, 56, 52, 48, 44))
        y = lines_text(d, M, y, ls, f, col + (255,), int(sz * 1.08 * S)) + 26 * S
        room = (H - 240) * S - y
        n = max(0, min(2, int(room // (72 * S))))
        if n:
            numbered(d, M, y, pts[:n], dark, CW, size=23, gap=16, max_lines=1)

    elif layout == "question":
        f, ls, sz = fit(d, title, CW - 40 * S, 4, sizes=(88, 80, 72, 66, 60, 54))
        y = lines_text(d, M, y + 10 * S, ls, f, col + (255,), int(sz * 1.06 * S)) + 26 * S
        y = hook_line(d, M, y, hook or "The answer fits in one workbook.", dark, CW) + 6 * S
        y = numbered(d, M, y, pts[:3], dark, CW, size=24, gap=18, max_lines=1) + 6 * S
        ch = (H - 250) * S - y
        if ch > 220 * S:
            place(img, shot, M, y, W * S - M, ch, dark)
            d = ImageDraw.Draw(img)

    else:  # steps
        y = hook_line(d, M, y, hook, dark, CW)
        f, ls, sz = fit(d, title, CW, 3, sizes=(70, 64, 58, 54, 50, 46))
        y = lines_text(d, M, y, ls, f, col + (255,), int(sz * 1.08 * S)) + 40 * S
        for i, p in enumerate(pts[:3], 1):
            d.text((M, y - 18 * S), f"{i:02d}", font=F("serif", 76), fill=GOLD + (255,))
            fz = F("Light", 27)
            ls2 = wrap(d, p, fz, CW - 150 * S)[:2]
            ty = y + (2 - len(ls2)) * 18 * S
            for k, l in enumerate(ls2):
                d.text((M + 140 * S, ty + k * 38 * S), l, font=fz, fill=IVORY + (245,))
            y += 112 * S
            if i < len(pts[:3]):
                d.line([M + 140 * S, y - 20 * S, W * S - M, y - 20 * S], fill=GOLD + (80,), width=max(1, S))
        y += 10 * S
        ch = (H - 250) * S - y
        if ch > 220 * S:
            place(img, shot, M + 40 * S, y, W * S - M - 40 * S, ch, dark)
            d = ImageDraw.Draw(img)

    cta(d, (H - 200) * S, cta_t, dark)
    img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    img.save(out, "JPEG", quality=88, progressive=True)
    return layout


def article_pin(title, key, out, body=""):
    """Cover image for a blog article: real template screenshot (or GIS map) + the article's main sections."""
    heads = [h.strip() for h in re.findall(r"^##\s+(.+)$", body, re.M)
             if not re.match(r"(?i)(frequently asked|faq|conclusion|summary|next step)", h.strip())]
    pts = [(re.sub(r"^(step\s*\d+[:.]\s*)", "", h, flags=re.I))[:44] for h in heads][:3]
    return render({"key": key if key in THEME else "bundle", "layout": "window", "title": title, "kicker": "FREE GUIDE",
                   "hook": "A practical guide, with a worked example.", "points": pts, "cta": "Read the guide",
                   "seed": sum(map(ord, title))}, out)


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
