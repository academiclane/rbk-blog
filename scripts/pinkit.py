import re
#!/usr/bin/env python3
"""Pinterest pin designs built around REAL screenshots of the Excel templates.

render(spec, out) draws one 1000x1500 pin. spec keys:
  key      product key (ghg, vsme, dcma, hse, iso, bundle, sbcc)
  layout   window | checklist | zoom | question | steps
  title    headline (max ~70 chars)
  kicker   short label in capitals
  points   3-4 short benefit/check/step lines (max ~48 chars each)
  cta      call to action (max ~28 chars)
  seed     integer for variation (screenshot choice, palette accent, tilt)
"""
import glob, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONTS = os.path.join(HERE, "fonts")
SHOTS = os.path.join(ROOT, "content", "shots")
COVERS = os.path.join(ROOT, "content", "covers")
W, H, S = 1000, 1500, 2          # final size and supersampling factor
INK = (17, 24, 39)
MUTE = (75, 85, 99)

THEME = {   # deep, accent, soft background tint, label
    "ghg":    ((12, 74, 63), (255, 112, 67), (236, 246, 242), "CARBON ACCOUNTING"),
    "vsme":   ((30, 58, 138), (34, 197, 94), (237, 242, 252), "ESG REPORTING"),
    "dcma":   ((46, 16, 101), (255, 122, 69), (243, 239, 252), "PROJECT CONTROLS"),
    "hse":    ((127, 29, 29), (250, 204, 21), (252, 241, 238), "HEALTH & SAFETY"),
    "iso":    ((20, 83, 45), (132, 204, 22), (238, 247, 238), "ISO 14001"),
    "bundle": ((15, 23, 42), (255, 90, 31), (241, 243, 247), "ALL-IN-ONE TOOLKIT"),
    "sbcc":   ((6, 33, 38), (46, 196, 182), (234, 247, 246), "SMALL BUSINESS"),
    "gis":    ((8, 47, 73), (56, 189, 248), (236, 246, 252), "GIS & MAPPING"),
}
NAMES = {"gis": "GIS map", "ghg": "GHG Inventory Calculator", "vsme": "VSME Report Workbook", "dcma": "DCMA 14-Point Schedule Check",
         "hse": "HSE Incident Register & KPIs", "iso": "ISO 14001 Aspects & Legal Register",
         "bundle": "ESG, HSE & Planning Toolkit", "sbcc": "Small Business Command Center"}
_fc = {}


def F(weight, size):
    k = (weight, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(FONTS, f"Poppins-{weight}.ttf"), size * S)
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


def fit_title(d, text, width, max_lines, sizes=(78, 72, 66, 60, 54, 48, 44)):
    for sz in sizes:
        f = F("ExtraBold", sz)
        ls = wrap(d, text, f, width)
        if len(ls) <= max_lines:
            return f, ls, sz
    f = F("ExtraBold", sizes[-1])
    return f, wrap(d, text, f, width)[:max_lines], sizes[-1]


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


def shadow(base, box, radius, blur=28, offset=(0, 18), alpha=90):
    x0, y0, x1, y1 = [int(v) for v in box]
    sh = Image.new("L", base.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([x0 + offset[0] * S, y0 + offset[1] * S, x1 + offset[0] * S, y1 + offset[1] * S],
                                         radius, fill=alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(blur * S))
    dark = Image.new("RGBA", base.size, (15, 23, 42, 255))
    base.alpha_composite(Image.composite(dark, Image.new("RGBA", base.size, (0, 0, 0, 0)), sh))


def window(base, shot_path, box, title, accent, crop_top=0.0):
    """Excel-style window with the real screenshot inside, fitted to the box width."""
    x0, y0, x1, y1 = [int(v) for v in box]
    r = 18 * S
    shadow(base, box, r)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([x0, y0, x1, y1], r, fill=(255, 255, 255, 255))
    bar = 46 * S
    d.rounded_rectangle([x0, y0, x1, y0 + bar + r], r, fill=(33, 115, 70, 255))      # Excel green title bar
    d.rectangle([x0, y0 + bar, x1, y0 + bar + r], fill=(255, 255, 255, 255))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = x0 + (24 + i * 22) * S
        d.ellipse([cx - 7 * S, y0 + bar / 2 - 7 * S, cx + 7 * S, y0 + bar / 2 + 7 * S], fill=c + (255,))
    d.text((x0 + 104 * S, y0 + bar / 2), title, font=F("SemiBold", 17), fill=(255, 255, 255, 255), anchor="lm")
    d.text((x1 - 20 * S, y0 + bar / 2), ".xlsx", font=F("Medium", 15), fill=(214, 240, 222, 255), anchor="rm")
    inner = (x0 + 10 * S, y0 + bar + 8 * S, x1 - 10 * S, y1 - 10 * S)
    iw, ih = inner[2] - inner[0], inner[3] - inner[1]
    sh = Image.open(shot_path).convert("RGB")
    scale = iw / sh.width
    sh = sh.resize((iw, max(1, int(sh.height * scale))), Image.LANCZOS)
    top = int(crop_top * max(0, sh.height - ih))
    sh = sh.crop((0, top, iw, min(sh.height, top + ih)))
    canvas = Image.new("RGB", (iw, ih), (255, 255, 255))
    canvas.paste(sh, (0, 0))
    m = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, iw, ih], 10 * S, fill=255)
    base.paste(canvas, (inner[0], inner[1]), m)
    # sheet tabs strip
    d.rectangle([inner[0], inner[3] - 26 * S, inner[2], inner[3]], fill=(243, 244, 246, 255))
    d.rectangle([inner[0] + 14 * S, inner[3] - 26 * S, inner[0] + 120 * S, inner[3]], fill=(255, 255, 255, 255))
    d.line([inner[0] + 14 * S, inner[3] - 3 * S, inner[0] + 120 * S, inner[3] - 3 * S], fill=accent + (255,), width=3 * S)
    d.text((inner[0] + 67 * S, inner[3] - 13 * S), "Dashboard", font=F("Medium", 12), fill=INK, anchor="mm")


def pill(d, x, y, text, bg, fg, size=19, pad=18, weight="Bold"):
    f = F(weight, size)
    w = d.textlength(text, font=f) + 2 * pad * S
    h = (size + 20) * S
    d.rounded_rectangle([x, y, x + w, y + h], h / 2, fill=bg)
    d.text((x + w / 2, y + h / 2), text, font=f, fill=fg, anchor="mm")
    return w, h


def brand(d, x, y, deep, light=False):
    c = (255, 255, 255, 255) if light else deep + (255,)
    d.rounded_rectangle([x, y, x + 46 * S, y + 46 * S], 12 * S, fill=(255, 90, 31, 255))
    d.text((x + 23 * S, y + 23 * S), "R", font=F("ExtraBold", 26), fill=(255, 255, 255, 255), anchor="mm")
    d.text((x + 60 * S, y + 23 * S), "RBK TOOLKITS", font=F("Bold", 20), fill=c, anchor="lm")


def check(d, x, y, col, size=26):
    d.ellipse([x, y, x + size * S, y + size * S], fill=col)
    p = [(x + size * 0.27 * S, y + size * 0.52 * S), (x + size * 0.44 * S, y + size * 0.69 * S), (x + size * 0.74 * S, y + size * 0.33 * S)]
    d.line(p, fill=(255, 255, 255, 255), width=int(3.4 * S), joint="curve")


def cta_bar(d, y, text, bg, fg, accent):
    M = 70 * S
    d.rounded_rectangle([M, y, W * S - M, y + 96 * S], 48 * S, fill=bg)
    d.text((M + 40 * S, y + 48 * S), text, font=F("Bold", 27), fill=fg, anchor="lm")
    cx = W * S - M - 48 * S
    d.ellipse([cx - 32 * S, y + 16 * S, cx + 32 * S, y + 80 * S], fill=accent + (255,))
    d.line([(cx - 13 * S, y + 48 * S), (cx + 13 * S, y + 48 * S)], fill=(255, 255, 255, 255), width=5 * S)
    d.line([(cx + 2 * S, y + 36 * S), (cx + 14 * S, y + 48 * S), (cx + 2 * S, y + 60 * S)], fill=(255, 255, 255, 255), width=5 * S)


def footer(d, light):
    d.text((W * S / 2, (H - 38) * S), "rasoolbuxkhoso.com/templates", font=F("Medium", 21),
           fill=(255, 255, 255, 210) if light else MUTE + (255,), anchor="mm")


def render(spec, out):
    key = spec.get("key", "bundle")
    deep, acc, soft, label = THEME.get(key, THEME["bundle"])
    rnd = random.Random(spec.get("seed", 0))
    layout = spec.get("layout") or rnd.choice(["window", "checklist", "zoom", "question", "steps"])
    shots = shots_for(key)
    shot = shots[rnd.randrange(len(shots))]
    title = (spec.get("title") or NAMES[key]).strip()
    kicker = (spec.get("kicker") or label).upper()[:26]
    pts = [re.sub(r"^\s*(?:\d+[.)]|[-*\u2022\u2713])\s*", "", p).strip()[:60] for p in (spec.get("points") or []) if p.strip()][:4] or \
          ["Ready-made Excel workbook", "Formulas and checks built in", "Example rows show the format"]
    cta = (spec.get("cta") or "See the Excel template")[:30]
    M = 70 * S
    dark_bg = layout in ("checklist", "steps")
    img = Image.new("RGBA", (W * S, H * S), (deep if dark_bg else soft) + (255,))
    d = ImageDraw.Draw(img)
    # background accents
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gx = rnd.choice([0.85, 0.15])
    gd.ellipse([W * S * (gx - 0.45), -H * S * 0.12, W * S * (gx + 0.45), H * S * 0.33], fill=acc + (60 if dark_bg else 45,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90 * S)))
    d = ImageDraw.Draw(img)
    txt = (255, 255, 255, 255) if dark_bg else INK + (255,)
    brand(d, M, 56 * S, deep, light=dark_bg)
    kw, _ = pill(d, M, 128 * S, kicker, acc + (255,), (255, 255, 255, 255) if key not in ("hse",) else INK + (255,), size=17)

    if layout == "window":
        f, ls, sz = fit_title(d, title, W * S - 2 * M, 3)
        y = 200 * S
        for l in ls:
            d.text((M, y), l, font=f, fill=txt); y += int(sz * 1.18 * S)
        d.rounded_rectangle([M, y + 10 * S, M + 90 * S, y + 18 * S], 4 * S, fill=acc + (255,))
        wy = y + 60 * S
        window(img, shot, (M - 10 * S, wy, W * S - M + 10 * S, wy + 560 * S), NAMES[key], acc, crop_top=rnd.random() * 0.3)
        d = ImageDraw.Draw(img)
        py = wy + 600 * S
        for p in pts[:3]:
            check(d, M, py, acc + (255,))
            d.text((M + 44 * S, py + 13 * S), p, font=F("SemiBold", 25), fill=INK + (255,), anchor="lm")
            py += 50 * S
        cta_bar(d, (H - 160) * S, cta, deep + (255,), (255, 255, 255, 255), acc)
        footer(d, False)

    elif layout == "checklist":
        f, ls, sz = fit_title(d, title, W * S - 2 * M, 3, sizes=(70, 64, 58, 52, 48, 44))
        y = 200 * S
        for l in ls:
            d.text((M, y), l, font=f, fill=txt); y += int(sz * 1.18 * S)
        cy = y + 40 * S
        ch = (70 + 78 * len(pts)) * S
        d.rounded_rectangle([M, cy, W * S - M, cy + ch], 28 * S, fill=(255, 255, 255, 255))
        d.text((M + 36 * S, cy + 46 * S), "CHECKLIST", font=F("Bold", 18), fill=deep + (255,), anchor="lm")
        iy = cy + 86 * S
        for p in pts:
            check(d, M + 36 * S, iy - 4 * S, acc + (255,), size=32)
            for k, line in enumerate(wrap(d, p, F("SemiBold", 25), W * S - 2 * M - 120 * S)[:2]):
                d.text((M + 86 * S, iy + 12 * S + k * 32 * S), line, font=F("SemiBold", 25), fill=INK + (255,), anchor="lm")
            iy += 78 * S
        wy = cy + ch + 40 * S
        wh = (H - 190) * S - wy
        if wh > 220 * S:
            window(img, shot, (M + 40 * S, wy, W * S - M - 40 * S, wy + wh), NAMES[key], acc, crop_top=0)
            d = ImageDraw.Draw(img)
        cta_bar(d, (H - 160) * S, cta, (255, 255, 255, 255), deep + (255,), acc)
        footer(d, True)

    elif layout == "zoom":
        # large screenshot first, magnified detail, headline below
        wy = 205 * S
        window(img, shot, (M - 10 * S, wy, W * S - M + 10 * S, wy + 620 * S), NAMES[key], acc, crop_top=0)
        d = ImageDraw.Draw(img)
        sh = Image.open(shot).convert("RGB")
        zw = int(sh.width * 0.36)
        zx, zy = int(sh.width * rnd.uniform(0.0, 0.06)), int(sh.height * rnd.uniform(0.02, 0.08))
        det = sh.crop((zx, zy, zx + zw, zy + int(zw * 0.62))).resize((440 * S, int(440 * 0.62 * S)), Image.LANCZOS)
        bx, by = W * S - M - 460 * S, wy + 430 * S
        box = (bx, by, bx + det.width, by + det.height)
        shadow(img, box, 20 * S, blur=20)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([bx - 8 * S, by - 8 * S, box[2] + 8 * S, box[3] + 8 * S], 22 * S, fill=acc + (255,))
        mk = Image.new("L", det.size, 0)
        ImageDraw.Draw(mk).rounded_rectangle([0, 0, det.width, det.height], 16 * S, fill=255)
        img.paste(det, (bx, by), mk)
        d = ImageDraw.Draw(img)
        f, ls, sz = fit_title(d, title, W * S - 2 * M, 3, sizes=(66, 60, 54, 50, 46, 42))
        y = box[3] + 50 * S
        for l in ls:
            d.text((M, y), l, font=f, fill=INK + (255,)); y += int(sz * 1.18 * S)
        y += 14 * S
        for p in pts[:2]:
            if y > (H - 230) * S:
                break
            check(d, M, y, acc + (255,))
            d.text((M + 44 * S, y + 13 * S), p, font=F("SemiBold", 24), fill=MUTE + (255,), anchor="lm")
            y += 46 * S
        cta_bar(d, (H - 160) * S, cta, deep + (255,), (255, 255, 255, 255), acc)
        footer(d, False)

    elif layout == "question":
        f, ls, sz = fit_title(d, title, W * S - 2 * M, 4, sizes=(84, 76, 70, 64, 58, 52))
        y = 210 * S
        for l in ls:
            d.text((M, y), l, font=f, fill=deep + (255,)); y += int(sz * 1.16 * S)
        y += 30 * S
        d.text((M, y), "Inside the template", font=F("Bold", 22), fill=acc + (255,)); y += 50 * S
        for p in pts[:3]:
            d.rounded_rectangle([M, y, M + 10 * S, y + 34 * S], 5 * S, fill=acc + (255,))
            for k, line in enumerate(wrap(d, p, F("SemiBold", 26), W * S - 2 * M - 40 * S)[:2]):
                d.text((M + 30 * S, y + 17 * S + k * 34 * S), line, font=F("SemiBold", 26), fill=INK + (255,), anchor="lm")
            y += 70 * S
        wy = y + 20 * S
        wh = (H - 200) * S - wy
        if wh > 200 * S:
            window(img, shot, (M - 10 * S, wy, W * S - M + 10 * S, wy + wh), NAMES[key], acc, crop_top=0)
            d = ImageDraw.Draw(img)
        cta_bar(d, (H - 160) * S, cta, deep + (255,), (255, 255, 255, 255), acc)
        footer(d, False)

    else:  # steps
        f, ls, sz = fit_title(d, title, W * S - 2 * M, 3, sizes=(68, 62, 56, 50, 46))
        y = 200 * S
        for l in ls:
            d.text((M, y), l, font=f, fill=txt); y += int(sz * 1.18 * S)
        y += 36 * S
        for i, p in enumerate(pts[:3], 1):
            d.ellipse([M, y, M + 64 * S, y + 64 * S], fill=acc + (255,))
            d.text((M + 32 * S, y + 32 * S), str(i), font=F("ExtraBold", 30), fill=(255, 255, 255, 255), anchor="mm")
            for k, line in enumerate(wrap(d, p, F("SemiBold", 27), W * S - 2 * M - 100 * S)[:2]):
                d.text((M + 92 * S, y + 32 * S + k * 36 * S), line, font=F("SemiBold", 27), fill=(255, 255, 255, 255), anchor="lm")
            if i < len(pts[:3]):
                d.line([M + 32 * S, y + 72 * S, M + 32 * S, y + 112 * S], fill=acc + (160,), width=4 * S)
            y += 120 * S
        wy = y + 10 * S
        wh = (H - 200) * S - wy
        if wh > 200 * S:
            window(img, shot, (M + 30 * S, wy, W * S - M - 30 * S, wy + wh), NAMES[key], acc, crop_top=0)
            d = ImageDraw.Draw(img)
        cta_bar(d, (H - 160) * S, cta, (255, 255, 255, 255), deep + (255,), acc)
        footer(d, True)

    img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    img.save(out, "JPEG", quality=84, optimize=True, progressive=True)
    return layout


def article_pin(title, key, out, body=""):
    """Cover image for a blog article: real template screenshot (or GIS map) + the article's main sections."""
    import re as _re
    heads = [h.strip() for h in _re.findall(r"^##\s+(.+)$", body, _re.M)
             if not _re.match(r"(?i)(frequently asked|faq|conclusion|summary|next step)", h.strip())]
    pts = [(_re.sub(r"^(step\s*\d+[:.]\s*)", "", h, flags=_re.I))[:44] for h in heads][:3]
    return render({"key": key if key in THEME else "bundle", "layout": "window", "title": title, "kicker": "FREE GUIDE",
                   "points": pts, "cta": "Read the free guide", "seed": sum(map(ord, title))}, out)


if __name__ == "__main__":
    import sys
    os.makedirs("/tmp/pk", exist_ok=True)
    demo = [
        dict(key="dcma", layout="window", title="Run the DCMA 14-Point Check on Your P6 Schedule", kicker="Primavera P6",
             points=["14 checks scored automatically", "Pass / fail against DCMA thresholds", "Paste your XER export"], cta="See the DCMA template"),
        dict(key="hse", layout="checklist", title="Monthly HSE Report: What Clients Expect to See",
             points=["LTIFR and TRIR on the right hours base", "Near misses logged, not just injuries", "Overdue corrective actions flagged", "Trend by month and by site"], cta="Get the HSE dashboard"),
        dict(key="ghg", layout="zoom", title="Scope 1, 2 and 3 Totals From Your Invoices, in Excel",
             points=["Emission factor library included", "Location- and market-based Scope 2"], cta="See the GHG calculator"),
        dict(key="iso", layout="question", title="ISO 14001 Audit Next Month?",
             points=["Aspects scored for significance", "Legal register with evaluation dates", "Dashboard of overdue reviews"], cta="See the ISO registers"),
        dict(key="vsme", layout="steps", title="Your First VSME Report in 3 Steps",
             points=["Enter company basics and data", "Metrics calculate automatically", "Track every B1-B11 disclosure"], cta="See the VSME workbook"),
        dict(key="bundle", layout="window", title="5 Excel Templates for ESG, HSE and P6", points=["GHG, VSME, DCMA, HSE, ISO 14001", "One download", "Built by a practising consultant"], cta="See the toolkit"),
    ]
    for i, s in enumerate(demo):
        s["seed"] = i * 7 + 3
        render(s, f"/tmp/pk/{i}.jpg")
    ims = [Image.open(f"/tmp/pk/{i}.jpg").resize((400, 600)) for i in range(len(demo))]
    o = Image.new("RGB", (1200, 1200), "white")
    for i, im in enumerate(ims):
        o.paste(im, ((i % 3) * 400, (i // 3) * 600))
    o.save("/tmp/pk/sheet.jpg")
