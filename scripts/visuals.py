#!/usr/bin/env python3
"""RBK visual system: Pinterest pins, blog images and shop covers drawn with Pillow.

Each product has its own palette and illustration (charts, Gantt, report, KPI tiles, register, toolkit fan).
Everything is drawn at 2x and downsampled for smooth edges.

  python scripts/visuals.py pin "Title" ghg out.jpg
  python scripts/visuals.py cover ghg out.png        (1280x720)
  python scripts/visuals.py square ghg out.png       (1000x1000)
"""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
F = lambda w: os.path.join(HERE, "fonts", f"Poppins-{w}.ttf")
S = 2  # supersampling

THEMES = {
    "ghg":    dict(bg=("#03241d", "#0a5a47"), glow="#2fe39b", acc="#3ddc97", acc2="#ffd166", tag="CARBON ACCOUNTING",
                   name="GHG Inventory Calculator", sub="Scope 1, 2 & 3 emissions in Excel", chips=["Scope 1-3", "DEFRA factors", "Auto charts"]),
    "vsme":   dict(bg=("#071a33", "#124a84"), glow="#3fb6ff", acc="#5ec8ff", acc2="#ffb347", tag="ESG REPORTING",
                   name="VSME Sustainability Report", sub="EFRAG VSME workbook for SMEs", chips=["Basic module", "Comprehensive", "Data checklist"]),
    "dcma":   dict(bg=("#150c2e", "#3b1d72"), glow="#9b6bff", acc="#ff7a45", acc2="#8be9fd", tag="PROJECT CONTROLS",
                   name="Schedule Health Check", sub="DCMA 14-point test for P6 exports", chips=["14 checks", "P6 / XER data", "Pass / fail"]),
    "hse":    dict(bg=("#240707", "#7a1d12"), glow="#ff8a3d", acc="#ffb703", acc2="#ff6b6b", tag="HEALTH & SAFETY",
                   name="HSE Incident Register", sub="Incident log with KPI dashboard", chips=["LTIFR / TRIR", "Root causes", "Monthly KPIs"]),
    "iso":    dict(bg=("#04231a", "#1b5e3b"), glow="#9be15d", acc="#a7e163", acc2="#f4d35e", tag="ISO 14001",
                   name="ISO 14001 Aspects & Legal Register", sub="Significance scoring and compliance tracking", chips=["Aspects", "Legal register", "Audit ready"]),
    "sbcc":   dict(bg=("#062126", "#0f5560"), glow="#2ec4b6", acc="#2ec4b6", acc2="#ffbf69", tag="SMALL BUSINESS",
                   name="Small Business Command Center", sub="Finance, cash flow and KPIs in Excel", chips=["Cash flow", "Budget vs actual", "KPI dashboard"]),
    "bundle": dict(bg=("#0d1020", "#2e2a7a"), glow="#ff5a1f", acc="#ff5a1f", acc2="#fbbf24", tag="COMPLETE TOOLKIT",
                   name="Compliance & Planning Toolkit", sub="All 5 Excel templates in one bundle", chips=["5 templates", "ESG + HSE + P6", "One download"]),
}


def hx(c, a=255):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def mix(c, a):
    r, g, b, _ = hx(c)
    return (int(255 + (r - 255) * a), int(255 + (g - 255) * a), int(255 + (b - 255) * a), 255)


def font(w, size):
    return ImageFont.truetype(F(w), int(size * S))


def gradient(w, h, c1, c2, angle=35):
    a, b = hx(c1), hx(c2)
    base = Image.new("RGBA", (w, h))
    px = base.load()
    rad = math.radians(angle)
    dx, dy = math.cos(rad), math.sin(rad)
    span = abs(w * dx) + abs(h * dy)
    # draw on a small image and scale (fast)
    sw, sh = max(2, w // 8), max(2, h // 8)
    small = Image.new("RGBA", (sw, sh))
    sp = small.load()
    for y in range(sh):
        for x in range(sw):
            t = ((x * 8) * dx + (y * 8) * dy) / span
            t = min(1, max(0, t))
            sp[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(4))
    return small.resize((w, h), Image.BICUBIC)


def glow(img, xy, r, color, alpha=120):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, y = xy
    d.ellipse([x - r, y - r, x + r, y + r], fill=hx(color, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.55))
    img.alpha_composite(layer)


def dot_grid(img, step, color=(255, 255, 255, 34), box=None):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box or (0, 0, img.width, img.height)
    rr = max(1, S * 1.6)
    for y in range(y0, y1, step):
        for x in range(x0, x1, step):
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=color)
    img.alpha_composite(layer)


def shadow_card(img, box, radius, fill=(255, 255, 255, 255), blur=28, offset=18, opacity=110):
    x0, y0, x1, y1 = box
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + offset, x1, y1 + offset], radius, fill=(0, 0, 0, opacity))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(img).rounded_rectangle(box, radius, fill=fill)


def wrap(d, text, f, max_w):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_text(d, text, weight, max_w, max_lines, start, minimum=20):
    size = start
    while size >= minimum:
        f = font(weight, size)
        lines = wrap(d, text, f, max_w)
        if len(lines) <= max_lines and all(d.textlength(l, font=f) <= max_w for l in lines):
            return f, lines
        size -= 2
    f = font(weight, minimum)
    return f, wrap(d, text, f, max_w)[:max_lines]


def pill(d, x, y, text, bg, fg, size=17, weight="SemiBold", padx=18, pady=9, img=None):
    f = font(weight, size)
    w = d.textlength(text, font=f)
    h = f.size
    if img is not None and bg[3] < 255:
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle([x, y, x + w + 2 * padx * S, y + h + 2 * pady * S], (h + 2 * pady * S) // 2, fill=bg)
        img.alpha_composite(layer)
        d = ImageDraw.Draw(img)
        d.text((x + padx * S, y + pady * S + h * 0.48), text, font=f, fill=fg, anchor="lm")
        return x + w + 2 * padx * S
    d.rounded_rectangle([x, y, x + w + 2 * padx * S, y + h + 2 * pady * S], (h + 2 * pady * S) // 2, fill=bg)
    d.text((x + padx * S, y + pady * S + h * 0.48), text, font=f, fill=fg, anchor="lm")
    return x + w + 2 * padx * S


def brand(d, x, y, th, light=True, size=1.0):
    s = int(46 * S * size)
    d.rounded_rectangle([x, y, x + s, y + s], int(12 * S * size), fill=hx(th["acc"]))
    d.text((x + s / 2, y + s / 2 + 1), "R", font=font("ExtraBold", 28 * size), fill="white", anchor="mm")
    d.text((x + s + 14 * S, y + s / 2), "RBK TOOLKITS", font=font("Bold", 21 * size),
           fill=(255, 255, 255, 235) if light else (20, 24, 30, 255), anchor="lm")


# ---------------------------------------------------------------- illustrations
INK, MUTE, LINE, SOFT = (22, 30, 40, 255), (120, 132, 145, 255), (226, 232, 238, 255), (244, 247, 250, 255)


def _header(d, x0, y0, x1, title, th):
    d.text((x0 + 26 * S, y0 + 30 * S), title, font=font("Bold", 17), fill=INK, anchor="lm")
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        cx = x1 - (26 + i * 18) * S
        d.ellipse([cx - 5 * S, y0 + 25 * S, cx + 5 * S, y0 + 35 * S], fill=hx(c))
    d.line([x0, y0 + 58 * S, x1, y0 + 58 * S], fill=LINE, width=S * 2)


def ill_ghg(d, b, th):
    x0, y0, x1, y1 = b
    _header(d, x0, y0, x1, "Emissions by scope  ·  tCO2e", th)
    cols = [hx(th["bg"][1]), hx(th["acc"]), hx(th["acc2"])]
    # donut
    cx, cy, r = x0 + (x1 - x0) * 0.27, y0 + (y1 - y0) * 0.58, (y1 - y0) * 0.27
    start = -90
    for frac, c in zip([0.22, 0.31, 0.47], cols):
        d.pieslice([cx - r, cy - r, cx + r, cy + r], start, start + frac * 360, fill=c)
        start += frac * 360
    d.ellipse([cx - r * 0.58, cy - r * 0.58, cx + r * 0.58, cy + r * 0.58], fill="white")
    d.text((cx, cy - 8 * S), "1,284", font=font("ExtraBold", 26), fill=INK, anchor="mm")
    d.text((cx, cy + 20 * S), "tCO2e total", font=font("Medium", 12), fill=MUTE, anchor="mm")
    # bars
    bx0, bx1 = x0 + (x1 - x0) * 0.55, x1 - 30 * S
    base = y1 - 60 * S
    top = y0 + 95 * S
    vals = [0.35, 0.55, 0.48, 0.72, 0.62, 0.9]
    bw = (bx1 - bx0) / len(vals)
    for i, v in enumerate(vals):
        h = (base - top) * v
        x = bx0 + i * bw + bw * 0.18
        d.rounded_rectangle([x, base - h, x + bw * 0.64, base], 6 * S, fill=cols[i % 3])
    d.line([bx0, base, bx1, base], fill=LINE, width=S * 2)
    for i, (lab, c) in enumerate(zip(["Scope 1", "Scope 2", "Scope 3"], cols)):
        lx = x0 + 26 * S + i * 120 * S
        d.rounded_rectangle([lx, y1 - 36 * S, lx + 14 * S, y1 - 22 * S], 4 * S, fill=c)
        d.text((lx + 22 * S, y1 - 29 * S), lab, font=font("Medium", 12), fill=MUTE, anchor="lm")


def ill_vsme(d, b, th):
    x0, y0, x1, y1 = b
    _header(d, x0, y0, x1, "VSME report  ·  readiness", th)
    rows = [("Environment", 0.86), ("Social", 0.72), ("Governance", 0.94), ("Climate risk", 0.58), ("Energy & GHG", 0.8)]
    y = y0 + 88 * S
    rh = (y1 - y - 40 * S) / len(rows)
    for i, (lab, v) in enumerate(rows):
        cy = y + i * rh + rh / 2
        done = v > 0.7
        cc = hx(th["acc"]) if done else hx(th["acc2"])
        d.ellipse([x0 + 26 * S, cy - 13 * S, x0 + 52 * S, cy + 13 * S], fill=cc)
        if done:
            d.line([x0 + 32 * S, cy, x0 + 38 * S, cy + 6 * S, x0 + 47 * S, cy - 6 * S], fill="white", width=4 * S)
        d.text((x0 + 66 * S, cy), lab, font=font("SemiBold", 15), fill=INK, anchor="lm")
        px0, px1 = x0 + (x1 - x0) * 0.47, x1 - 80 * S
        d.rounded_rectangle([px0, cy - 7 * S, px1, cy + 7 * S], 7 * S, fill=SOFT)
        d.rounded_rectangle([px0, cy - 7 * S, px0 + (px1 - px0) * v, cy + 7 * S], 7 * S, fill=cc)
        d.text((x1 - 28 * S, cy), f"{int(v*100)}%", font=font("Bold", 14), fill=INK, anchor="rm")


def ill_dcma(d, b, th):
    x0, y0, x1, y1 = b
    _header(d, x0, y0, x1, "Schedule health  ·  14 / 14 checks", th)
    rnd = random.Random(7)
    lx = x0 + 150 * S
    rows = 7
    top = y0 + 80 * S
    rh = (y1 - top - 30 * S) / rows
    for k in range(6):
        gx = lx + k * (x1 - 30 * S - lx) / 6
        d.line([gx, top - 6 * S, gx, y1 - 26 * S], fill=SOFT, width=S * 2)
    start = 0.0
    names = ["Mobilise", "Design", "Procure", "Civil works", "MEP install", "Testing", "Handover"]
    for i in range(rows):
        cy = top + i * rh + rh / 2
        d.text((x0 + 24 * S, cy), names[i], font=font("Medium", 13), fill=MUTE, anchor="lm")
        ln = rnd.uniform(0.18, 0.32)
        crit = i in (0, 2, 4, 6)
        span = x1 - 120 * S - lx
        bx = lx + span * start
        bx2 = min(x1 - 120 * S, bx + span * ln)
        d.rounded_rectangle([bx, cy - 11 * S, bx2, cy + 11 * S], 6 * S, fill=hx(th["acc"]) if crit else hx(th["bg"][1]))
        start = min(0.8, start + ln * rnd.uniform(0.45, 0.8))
    # badge
    bx, by = x1 - 64 * S, y1 - 64 * S
    d.ellipse([bx - 34 * S, by - 34 * S, bx + 34 * S, by + 34 * S], fill=hx("#22c55e"))
    d.line([bx - 14 * S, by, bx - 3 * S, by + 11 * S, bx + 16 * S, by - 12 * S], fill="white", width=6 * S)


def ill_hse(d, b, th):
    x0, y0, x1, y1 = b
    _header(d, x0, y0, x1, "HSE dashboard  ·  last 12 months", th)
    tiles = [("LTIFR", "0.42", "-38%"), ("TRIR", "1.9", "-21%"), ("Near misses", "146", "+64%")]
    tw = (x1 - x0 - 26 * S * 4) / 3
    ty = y0 + 80 * S
    for i, (lab, val, ch) in enumerate(tiles):
        tx = x0 + 26 * S + i * (tw + 26 * S)
        d.rounded_rectangle([tx, ty, tx + tw, ty + 96 * S], 14 * S, fill=SOFT)
        d.text((tx + 16 * S, ty + 24 * S), lab, font=font("Medium", 12), fill=MUTE, anchor="lm")
        d.text((tx + 16 * S, ty + 60 * S), val, font=font("ExtraBold", 28), fill=INK, anchor="lm")
        d.text((tx + tw - 14 * S, ty + 62 * S), ch, font=font("Bold", 12), fill=hx("#16a34a"), anchor="rm")
    # line chart
    cx0, cx1, cy0, cy1 = x0 + 30 * S, x1 - 30 * S, ty + 125 * S, y1 - 30 * S
    pts = [0.82, 0.74, 0.78, 0.6, 0.55, 0.58, 0.44, 0.4, 0.33, 0.36, 0.25, 0.2]
    xy = [(cx0 + (cx1 - cx0) * i / (len(pts) - 1), cy1 - (cy1 - cy0) * p) for i, p in enumerate(pts)]
    poly = xy + [(cx1, cy1), (cx0, cy1)]
    d.polygon(poly, fill=mix(th["acc"], 0.25))
    d.line(xy, fill=hx(th["acc2"]), width=5 * S, joint="curve")
    for p in xy[::3] + [xy[-1]]:
        d.ellipse([p[0] - 6 * S, p[1] - 6 * S, p[0] + 6 * S, p[1] + 6 * S], fill="white", outline=hx(th["acc2"]), width=3 * S)


def ill_iso(d, b, th):
    x0, y0, x1, y1 = b
    _header(d, x0, y0, x1, "Aspects register  ·  significance", th)
    rows = [("Diesel generator emissions", "High", "#ef4444"), ("Waste oil storage", "High", "#ef4444"),
            ("Office electricity", "Medium", "#f59e0b"), ("Packaging waste", "Medium", "#f59e0b"),
            ("Water use, wash bay", "Low", "#22c55e"), ("Noise at boundary", "Low", "#22c55e")]
    top = y0 + 78 * S
    rh = (y1 - top - 20 * S) / len(rows)
    for i, (lab, lvl, c) in enumerate(rows):
        cy = top + i * rh + rh / 2
        if i % 2 == 0:
            d.rounded_rectangle([x0 + 14 * S, cy - rh / 2 + 3 * S, x1 - 14 * S, cy + rh / 2 - 3 * S], 10 * S, fill=SOFT)
        d.text((x0 + 30 * S, cy), lab, font=font("Medium", 14), fill=INK, anchor="lm")
        f = font("Bold", 12)
        w = d.textlength(lvl, font=f)
        d.rounded_rectangle([x1 - 40 * S - w - 24 * S, cy - 14 * S, x1 - 40 * S, cy + 14 * S], 14 * S, fill=mix(c, 0.16))
        d.text((x1 - 40 * S - 12 * S - w / 2, cy), lvl, font=f, fill=hx(c), anchor="mm")


def ill_bundle(d, b, th, img=None):
    x0, y0, x1, y1 = b
    _header(d, x0, y0, x1, "Toolkit  ·  5 Excel templates", th)
    items = [("GHG", THEMES["ghg"]), ("VSME", THEMES["vsme"]), ("DCMA", THEMES["dcma"]), ("HSE", THEMES["hse"]), ("ISO", THEMES["iso"])]
    n = len(items)
    gap = 16 * S
    tw = (x1 - x0 - 2 * 26 * S - gap * (n - 1)) / n
    ty0, ty1 = y0 + 86 * S, y1 - 30 * S
    for i, (lab, t) in enumerate(items):
        tx = x0 + 26 * S + i * (tw + gap)
        d.rounded_rectangle([tx, ty0, tx + tw, ty1], 16 * S, fill=hx(t["bg"][1]))
        d.rounded_rectangle([tx, ty0, tx + tw, ty0 + 10 * S], 5 * S, fill=hx(t["acc"]))
        # mini bars
        for k, v in enumerate([0.4, 0.7, 0.55, 0.85]):
            bh = (ty1 - ty0) * 0.38 * v
            bx = tx + tw * 0.18 + k * tw * 0.17
            d.rounded_rectangle([bx, ty1 - 56 * S - bh, bx + tw * 0.11, ty1 - 56 * S], 3 * S, fill=hx(t["acc"], 230))
        d.text((tx + tw / 2, ty1 - 28 * S), lab, font=font("Bold", 15), fill="white", anchor="mm")


def ill_sbcc(d, b, th):
    x0, y0, x1, y1 = b
    _header(d, x0, y0, x1, "Business dashboard  ·  monthly", th)
    tiles = [("Revenue", "+12%"), ("Net margin", "18%"), ("Cash runway", "7 mo")]
    tw = (x1 - x0 - 2 * 26 * S - 2 * 14 * S) / 3
    ty = y0 + 84 * S
    for i, (lab, val) in enumerate(tiles):
        tx = x0 + 26 * S + i * (tw + 14 * S)
        d.rounded_rectangle([tx, ty, tx + tw, ty + 86 * S], 14 * S, fill=SOFT)
        d.text((tx + 16 * S, ty + 26 * S), lab, font=font("Medium", 12), fill=INK, anchor="lm")
        d.text((tx + 16 * S, ty + 60 * S), val, font=font("ExtraBold", 22), fill=hx(th["acc"]) if i != 2 else hx(th["acc2"]), anchor="lm")
    vals = [0.42, 0.55, 0.48, 0.66, 0.6, 0.74, 0.7, 0.86]
    cx0, cy1 = x0 + 30 * S, y1 - 36 * S
    cy0 = ty + 120 * S
    bw = (x1 - x0 - 60 * S) / len(vals)
    for i, v in enumerate(vals):
        bx = cx0 + i * bw
        top = cy1 - (cy1 - cy0) * v
        d.rounded_rectangle([bx + bw * 0.18, top, bx + bw * 0.82, cy1], 6 * S, fill=hx(th["acc"]) if i % 2 else hx(th["acc2"]))


ILL = dict(ghg=ill_ghg, vsme=ill_vsme, dcma=ill_dcma, hse=ill_hse, iso=ill_iso, bundle=ill_bundle, sbcc=ill_sbcc)


def card(img, box, key, angle=0):
    """Draw the product illustration on a white card, optionally rotated, with shadow."""
    th = THEMES[key]
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = x1 - x0, y1 - y0
    pad = 80 * S
    layer = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 24 * S, pad + w, pad + h + 24 * S], 26 * S, fill=(0, 0, 0, 120))
    layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30 * S)))
    cd = ImageDraw.Draw(layer)
    cd.rounded_rectangle([pad, pad, pad + w, pad + h], 26 * S, fill="white")
    ILL[key](cd, (pad, pad, pad + w, pad + h), th)
    if angle:
        layer = layer.rotate(angle, resample=Image.BICUBIC, expand=False)
    img.alpha_composite(layer, (x0 - pad, y0 - pad))


def background(W, H, key, seed=1):
    th = THEMES[key]
    rnd = random.Random(seed)
    v = seed not in (1, 3) and seed is not None
    img = gradient(W, H, th["bg"][0], th["bg"][1], angle=rnd.choice([35, 60, 120, 150]) if v else 60)
    gx, gy = (rnd.uniform(0.6, 0.95), rnd.uniform(0.05, 0.3)) if v else (0.85, 0.12)
    glow(img, (int(W * gx), int(H * gy)), int(W * 0.42), th["glow"], 110)
    glow(img, (int(W * (rnd.uniform(0.0, 0.3) if v else 0.05)), int(H * (rnd.uniform(0.6, 0.9) if v else 0.78))), int(W * 0.38), th["acc2"], 55)
    dot_grid(img, 34 * S, box=(int(W * 0.55), 0, W, int(H * 0.35)))
    # thin rings
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for r in (0.30, 0.44):
        rr = W * r
        cx, cy = W * 1.02, H * 0.08
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 255, 255, 40), width=2 * S)
    img.alpha_composite(layer)
    return img


def save(img, out, size):
    im = img.resize(size, Image.LANCZOS).convert("RGB")
    if out.lower().endswith((".jpg", ".jpeg")):
        im.save(out, "JPEG", quality=88, optimize=True, progressive=True)
    else:
        im.save(out, "PNG", optimize=True)


# ---------------------------------------------------------------- formats
def pin(title, key, out, kicker=None, cta="Free guide + Excel template", footer="rasoolbuxkhoso.com/blog", seed=None, style="dark"):
    th = THEMES.get(key, THEMES["bundle"])
    key = key if key in THEMES else "bundle"
    W, H = 1000 * S, 1500 * S
    light = style == "light"
    if light:
        img = gradient(W, H, "#ffffff", "#%02x%02x%02x" % mix(th["acc"], 0.18)[:3], angle=random.Random(seed).choice([60, 120]))
        glow(img, (int(W * 0.9), int(H * 0.1)), int(W * 0.4), th["acc"], 60)
    else:
        img = background(W, H, key, seed=seed if seed is not None else len(title))
    d = ImageDraw.Draw(img)
    M = 70 * S
    tc = INK if light else "white"
    brand(d, M, 64 * S, th, light=not light)
    pill(d, M, 150 * S, kicker or th["tag"], hx(th["acc"]), (12, 16, 22, 255), size=17, weight="Bold")
    f, lines = fit_text(d, title, "ExtraBold", W - 2 * M, 5, 78, 44)
    lh = f.size * 1.12
    y = 236 * S
    for i, l in enumerate(lines):
        d.text((M, y), l, font=f, fill=tc)
        y += lh
    d.rounded_rectangle([M, y + 18 * S, M + 120 * S, y + 28 * S], 5 * S, fill=hx(th["acc"]))
    cy0 = y + 120 * S
    cy1 = min(cy0 + 520 * S, H - 230 * S)
    card(img, (M + 10 * S, cy0, W - M - 10 * S, cy1), key, angle=random.Random(seed).choice([-3, -2, 2, 3]) if seed is not None else -3)
    d = ImageDraw.Draw(img)
    # CTA bar
    by = H - 150 * S
    d.rounded_rectangle([M, by, W - M, by + 92 * S], 46 * S, fill=hx(th["bg"][0]) if light else (255, 255, 255, 245))
    d.text((M + 36 * S, by + 46 * S), cta, font=font("Bold", 24), fill="white" if light else INK, anchor="lm")
    ax = W - M - 46 * S
    d.ellipse([ax - 30 * S, by + 16 * S, ax + 30 * S, by + 76 * S], fill=hx(th["acc"]))
    cy_ = by + 46 * S
    d.line([ax - 13 * S, cy_, ax + 11 * S, cy_], fill="white", width=5 * S)
    d.line([ax + 1 * S, cy_ - 11 * S, ax + 13 * S, cy_, ax + 1 * S, cy_ + 11 * S], fill="white", width=5 * S, joint="curve")
    d.text((W / 2, H - 34 * S), footer, font=font("Medium", 20), fill=(60, 70, 80, 220) if light else (255, 255, 255, 200), anchor="mm")
    save(img, out, (1000, 1500))


def cover(key, out, square=False):
    th = THEMES[key]
    if square:
        W, H = 1000 * S, 1000 * S
    else:
        W, H = 1280 * S, 720 * S
    img = background(W, H, key, seed=3)
    d = ImageDraw.Draw(img)
    M = 64 * S
    brand(d, M, 52 * S, th, size=0.95)
    if square:
        pill(d, M, 128 * S, th["tag"], hx(th["acc"]), (12, 16, 22, 255), size=16, weight="Bold")
        f, lines = fit_text(d, th["name"], "ExtraBold", W - 2 * M, 2, 64, 36)
        y = 196 * S
        for l in lines:
            d.text((M, y), l, font=f, fill="white"); y += f.size * 1.1
        d.text((M, y + 8 * S), th["sub"], font=font("Medium", 24), fill=(255, 255, 255, 215))
        card(img, (M + 20 * S, 520 * S, W - M - 20 * S, 900 * S), key, angle=-2.5)
    else:
        tw = W * 0.47
        pill(d, M, 140 * S, th["tag"], hx(th["acc"]), (12, 16, 22, 255), size=15, weight="Bold")
        f, lines = fit_text(d, th["name"], "ExtraBold", tw - M, 3, 58, 34)
        y = 200 * S
        for l in lines:
            d.text((M, y), l, font=f, fill="white"); y += f.size * 1.1
        sf, sl = fit_text(d, th["sub"], "Medium", tw - M, 2, 22, 16)
        y += 10 * S
        for l in sl:
            d.text((M, y), l, font=sf, fill=(255, 255, 255, 215)); y += sf.size * 1.3
        x = M
        y = max(y + 26 * S, H - 150 * S)
        for c in th["chips"]:
            x = pill(d, x, y, c, (255, 255, 255, 34), (255, 255, 255, 245), size=14, weight="SemiBold", padx=14, pady=8, img=img) + 10 * S
            d = ImageDraw.Draw(img)
        d.text((M, H - 50 * S), "Excel · formulas included · instant download", font=font("Medium", 15), fill=(255, 255, 255, 170), anchor="lm")
        card(img, (W * 0.52, H * 0.17, W - M + 10 * S, H * 0.86), key, angle=-4)
    save(img, out, (W // S, H // S))


if __name__ == "__main__":
    kind = sys.argv[1]
    if kind == "pin":
        pin(sys.argv[2], sys.argv[3], sys.argv[4])
    elif kind == "cover":
        cover(sys.argv[2], sys.argv[3])
    elif kind == "square":
        cover(sys.argv[2], sys.argv[3], square=True)
