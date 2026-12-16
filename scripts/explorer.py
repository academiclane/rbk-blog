#!/usr/bin/env python3
"""RBK "Explorer" design system: the one visual style for pins, LinkedIn infographics, blog heroes and shop covers.

Look (from the reference designs the owner approved): warm cream paper with a fine grain, a navy ribbon banner with
stitching, a scalloped teal badge, a big rounded navy headline with a coral accent line, numbered step cards with
coloured borders and drawn icons, formula chips, a tagline pill and a navy footer band.

Quality rules, enforced in code (never by hope):
  * every piece of text is measured and fitted into its own box: the font shrinks within a set range, lines are
    balanced, and only as a last resort the text is shortened at a word boundary with an ellipsis;
  * every drawn text box is recorded; check() fails the image if any text leaves its container or the canvas safe
    area, or touches another text block or a decoration. Callers re-render or skip a failed image, so a broken
    image is never published.

poster(spec, out, size) draws one image. Sizes: (1000, 1500) pin, (1080, 1350) LinkedIn, (1200, 630) hero/OG,
(1000, 1000) square. spec keys (all optional except title):
  key        product or topic key (picks the product visual and the banner words)
  type       steps | checklist | points | formula | compare | showcase
  series, topic   banner words, e.g. "CARBON TOOLKIT" and "CBAM" (topic is shown in mustard)
  badge      two short words for the scalloped badge, e.g. ["Excel", "Template"]
  title      headline (best under 45 characters);  accent  coloured second line (under 26 characters)
  subtitle   one sentence under 110 characters
  steps      [{"title": under 24 chars, "text": under 70 chars}] x 3-5 (also used by checklist and points)
  formula    {"terms": [3 short terms], "ops": ["-", "="], "example": "label",
              "columns": [{"caption": "...", "lines": [["Item", "value"], ...], "result": "..."} x 3]}
  left, right  {"label": "...", "items": [...]}  for compare
  visual     true to show the product dashboard (steps/checklist get a left column with it)
  note       a handwritten note (under 70 chars);  tagline  short line for the pill (under 40 chars)
"""
import math, os, random, re
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
SS = 2                                    # drawn at 2x, then downsampled: smooth edges everywhere

CREAM = (250, 244, 228)
CARD = (255, 252, 243)
NAVY = (27, 45, 84)
NAVY_DK = (18, 31, 61)
INK = (42, 48, 66)
MUTED = (96, 102, 118)
TEAL = (28, 124, 116)
CORAL = (232, 96, 76)
MUSTARD = (230, 168, 38)
CYCLE = [TEAL, CORAL, MUSTARD, NAVY, TEAL]
FOOTER = "Rasool Bux Khoso, PhD  ·  ESG  ·  QHSE  ·  Project Controls  ·  GIS"

SERIES = {"ghg": ("CARBON TOOLKIT", "GHG"), "vsme": ("ESG TOOLKIT", "VSME"), "dcma": ("PLANNING TOOLKIT", "P6"),
          "hse": ("SAFETY TOOLKIT", "KPIs"), "iso": ("ISO TOOLKIT", "14001"), "sbcc": ("BUSINESS TOOLKIT", "KPIs"),
          "bundle": ("RBK TOOLKIT", "EXCEL"), "gis": ("GIS SERVICES", "MAPS"), "cbam": ("CARBON TOOLKIT", "CBAM"),
          "dma": ("ESG TOOLKIT", "CSRD"), "evm": ("PLANNING TOOLKIT", "EVM"), "hira": ("SAFETY TOOLKIT", "RISK")}

FONTFILE = {"title": "Fredoka-Bold.ttf", "title2": "Fredoka-SemiBold.ttf", "body": "Nunito-Medium.ttf",
            "semi": "Nunito-SemiBold.ttf", "bold": "Nunito-Bold.ttf", "xbold": "Nunito-ExtraBold.ttf",
            "hand": "PatrickHand-Regular.ttf"}
_fonts, _cmaps = {}, {}
SUBS = {"−": "-", "–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"', "₂": "2", "₃": "3", "₄": "4",
        "≥": ">=", "≤": "<=", "×": "x", "…": "...", "•": "·", "✓": "", "→": "->", "€": "EUR ", " ": " "}


class LayoutError(Exception):
    pass


def font(fam, px):
    k = (fam, int(px))
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(os.path.join(FONTS, FONTFILE[fam]), max(6, int(px)))
    return _fonts[k]


def cmap(fam):
    """Characters each font can draw. Read from fonts/cmaps.json (made once with fontTools), so the build
    servers need no extra library; falls back to fontTools, then to 'assume printable ASCII + Latin-1'."""
    if fam not in _cmaps:
        cm = None
        try:
            import json
            cm = set(json.load(open(os.path.join(FONTS, "cmaps.json")))[FONTFILE[fam]])
        except Exception:
            try:
                from fontTools.ttLib import TTFont
                cm = set(TTFont(os.path.join(FONTS, FONTFILE[fam])).getBestCmap())
            except Exception:
                cm = set(range(32, 127)) | set(range(160, 256))
        _cmaps[fam] = cm
    return _cmaps[fam]


def clean(text, fam="body"):
    t = re.sub(r"\s+", " ", re.sub(r"[*_#`>|]", "", str(text or ""))).strip()
    cm = cmap(fam)
    out = []
    for ch in t:
        if ord(ch) in cm or ch == " ":
            out.append(ch)
        elif ch in SUBS:
            out.append("".join(c for c in SUBS[ch] if ord(c) in cm or c == " "))
    return re.sub(r" {2,}", " ", "".join(out)).strip()


# ---------------------------------------------------------------- text fitting
def _wrap(d, words, f, width):
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _balanced(d, words, f, width, n):
    lo, hi = width * 0.45, width
    best = _wrap(d, words, f, width)
    for _ in range(14):
        mid = (lo + hi) / 2
        ls = _wrap(d, words, f, mid)
        if len(ls) <= n and all(d.textlength(l, font=f) <= mid + 0.5 for l in ls):
            best, hi = ls, mid
        else:
            lo = mid
    return best


class Block:
    def __init__(self, fam, px, lines, lh):
        self.fam, self.px, self.lines, self.lh = fam, px, lines, lh
        self.f = font(fam, px)
        self.h = int(round(px * lh * (len(lines) - 1) + px * 1.18)) if lines else 0


def fit(d, text, fam, width, max_px, min_px, max_lines, max_h=None, lh=1.14, balance=False, caps=False):
    """Largest font size in [min_px, max_px] that fits width/lines/height; else ellipsis at min size."""
    text = clean(text, fam)
    if caps:
        text = text.upper()
    if not text:
        return Block(fam, int(min_px), [], lh)
    words = text.split(" ")
    px = int(max_px)
    while px >= int(min_px):
        f = font(fam, px)
        ls = _wrap(d, words, f, width)
        if len(ls) <= max_lines and all(d.textlength(l, font=f) <= width for l in ls):
            if balance and len(ls) > 1:
                ls = _balanced(d, words, f, width, len(ls))
            b = Block(fam, px, ls, lh)
            if max_h is None or b.h <= max_h:
                return b
        px -= max(1, int(px * 0.04))
    # last resort: shorten at a word boundary, at the minimum size
    px = int(min_px)
    f = font(fam, px)
    n = max(1, max_lines if max_h is None else min(max_lines, int((max_h - px * 1.18) // (px * lh)) + 1))
    for cut in range(len(words), 0, -1):
        t = " ".join(words[:cut]).rstrip(",;:-") + ("…" if cut < len(words) else "")
        ls = _wrap(d, t.split(" "), f, width)
        if len(ls) <= n and all(d.textlength(l, font=f) <= width for l in ls):
            return Block(fam, px, ls, lh)
    w0 = words[0]
    while w0 and d.textlength(w0 + "…", font=f) > width:
        w0 = w0[:-1]
    return Block(fam, px, [w0 + "…"], lh)


# ---------------------------------------------------------------- canvas with QA
class Canvas:
    def __init__(self, W, H, seed=0):
        self.W, self.H = W * SS, H * SS
        self.u = (W / 1200 if W > H * 1.3 else W / 1000) * SS
        self.rnd = random.Random(seed)
        self.img = Image.new("RGBA", (self.W, self.H), CREAM + (255,))
        self.d = ImageDraw.Draw(self.img)
        self.texts, self.decor = [], []
        self.safe = None

    def text(self, block, x, y, w, fill, align="center", container=None, tag=""):
        """Draw a fitted block; x is the left of a box of width w. Records each line's real ink box."""
        yy = y
        for line in block.lines:
            lw = self.d.textlength(line, font=block.f)
            lx = x + (w - lw) / 2 if align == "center" else (x + w - lw if align == "right" else x)
            self.d.text((lx, yy), line, font=block.f, fill=fill)
            bb = self.d.textbbox((lx, yy), line, font=block.f)
            self.texts.append((tag or line[:20], bb, container))
            yy += block.px * block.lh
        return block.h

    def add_decor(self, box, owner=""):
        self.decor.append((tuple(box), owner))

    def check(self):
        problems = []
        tol = 1.5 * SS
        sx0, sy0, sx1, sy1 = self.safe or (0, 0, self.W, self.H)
        for tag, bb, cont in self.texts:
            if bb[0] < sx0 - tol or bb[1] < sy0 - tol or bb[2] > sx1 + tol or bb[3] > sy1 + tol:
                problems.append(f"text outside safe area: {tag!r}")
            if cont and (bb[0] < cont[0] - tol or bb[1] < cont[1] - tol or bb[2] > cont[2] + tol or bb[3] > cont[3] + tol):
                problems.append(f"text outside its box: {tag!r}")
            for dx, owner in self.decor:
                if owner and tag.startswith(owner):
                    continue
                if _hit(bb, dx, -tol):
                    problems.append(f"text touches decoration: {tag!r}")
        for i in range(len(self.texts)):
            for j in range(i + 1, len(self.texts)):
                a, b = self.texts[i][1], self.texts[j][1]
                if _hit(a, b, -tol):
                    problems.append(f"text overlap: {self.texts[i][0]!r} / {self.texts[j][0]!r}")
        return problems

    def save(self, out, strict=True):
        probs = self.check()
        if probs and strict:
            raise LayoutError("; ".join(sorted(set(probs))[:6]))
        im = self.img.convert("RGB").resize((self.W // SS, self.H // SS), Image.LANCZOS)
        im.save(out, quality=93, optimize=False)
        return probs


def _hit(a, b, pad=0):
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad


# ---------------------------------------------------------------- paper and ornaments
def paper(cv):
    try:
        import numpy as np
        rng = np.random.default_rng(cv.rnd.randint(0, 1 << 30))
        n = rng.normal(0, 7, (cv.H // 4, cv.W // 4)).astype("int16")
        noise = Image.fromarray((128 + n).clip(0, 255).astype("uint8"), "L").resize((cv.W, cv.H), Image.BILINEAR)
        grain = Image.merge("RGBA", (noise, noise, noise, Image.new("L", (cv.W, cv.H), 16)))
        cv.img.alpha_composite(grain)
    except Exception:
        pass
    cv.d = ImageDraw.Draw(cv.img)


def border(cv, inset):
    u = cv.u
    cv.d.rounded_rectangle([inset, inset, cv.W - inset, cv.H - inset], int(14 * u), outline=NAVY, width=max(2, int(3.2 * u)))


def star(cv, cx, cy, r, color, filled=False, width=None):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    if filled:
        cv.d.polygon(pts, fill=color)
    cv.d.line(pts + [pts[0]], fill=color if not filled else NAVY, width=width or max(2, int(2.6 * cv.u)), joint="curve")
    cv.add_decor((cx - r, cy - r, cx + r, cy + r))


def sparks(cv, x, y, side, color=NAVY):
    """Three short hand-drawn strokes fanning out beside a headline (side -1: left of x, +1: right of x)."""
    u = cv.u
    for ang in (-42, 0, 42):
        a = math.radians(ang)
        dx, dy = math.cos(a) * side, math.sin(a)
        x0, y0 = x + dx * 16 * u, y + dy * 16 * u
        x1, y1 = x + dx * 38 * u, y + dy * 38 * u
        cv.d.line([(x0, y0), (x1, y1)], fill=color, width=max(2, int(4 * u)))
    cv.add_decor((min(x, x + side * 40 * u), y - 28 * u, max(x, x + side * 40 * u), y + 28 * u))


def tape(cv, cx, cy, w, h, angle, color):
    t = Image.new("RGBA", (int(w), int(h)), color + (150,))
    td = ImageDraw.Draw(t)
    for k in range(-int(h), int(w), int(14 * cv.u)):
        td.line([(k, h), (k + h, 0)], fill=(255, 255, 255, 46), width=max(1, int(4 * cv.u)))
    t = t.rotate(angle, expand=True, resample=Image.BICUBIC)
    cv.img.alpha_composite(t, (int(cx - t.width / 2), int(cy - t.height / 2)))
    cv.d = ImageDraw.Draw(cv.img)
    cv.add_decor((cx - t.width / 2, cy - t.height / 2, cx + t.width / 2, cy + t.height / 2))


def shadow(cv, box, r, blur, alpha, dy):
    m = Image.new("L", (cv.W, cv.H), 0)
    ImageDraw.Draw(m).rounded_rectangle([box[0], box[1] + dy, box[2], box[3] + dy], int(r), fill=alpha)
    cv.img.paste((40, 34, 20, 255), (0, 0), m.filter(ImageFilter.GaussianBlur(blur)))
    cv.d = ImageDraw.Draw(cv.img)


def dashed(cv, p0, p1, color, width, dash, gap):
    x0, y0 = p0
    x1, y1 = p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L == 0:
        return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    s = 0
    while s < L:
        e = min(L, s + dash)
        cv.d.line([(x0 + ux * s, y0 + uy * s), (x0 + ux * e, y0 + uy * e)], fill=color, width=width)
        s += dash + gap


def dashed_rect(cv, box, color, width, dash, gap):
    x0, y0, x1, y1 = box
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        dashed(cv, a, b, color, width, dash, gap)


# ---------------------------------------------------------------- icons (simple line art)
ICON_WORDS = [
    ("warning", r"\b(?:mistake|avoid|wrong|fail|miss|error|trap|myth)"),
    ("tag", r"\b(?:price|pric|cost|fee|certificat|budget|euro|cash|money|sales)"),
    ("calendar", r"\b(?:date|deadline|quarter|month|week|year|schedul|time|due|finish)"),
    ("shield", r"\b(?:risk|safe|hazard|control|incident|injur|ppe|protect)"),
    ("leaf", r"\b(?:emission|carbon|climate|scope|ghg|esg|environment|sustain|energy)"),
    ("factory", r"\b(?:import|supplier|factory|production|install|plant|site works|steel|cement)"),
    ("chart", r"\b(?:report|dashboard|kpi|score|chart|trend|curve|spi|cpi|ratio|rate|track)"),
    ("clipboard", r"\b(?:list|collect|request|checklist|evidence|document|record|register|log|data)"),
    ("magnifier", r"\b(?:review|check|audit|verif|reflect|inspect|test|assess|find)"),
    ("target", r"\b(?:goal|threshold|target|material|priorit|focus|decid)"),
    ("gear", r"\b(?:process|calculat|apply|method|formula|set up|setup|build|automat|tool)"),
    ("pin", r"\b(?:map|gis|location|spatial|area|zone)"),
    ("bulb", r"\b(?:idea|choose|plan|start|define|scope|identify|why)"),
]


def icon_for(text, k=0):
    t = (text or "").lower()
    for name, pat in ICON_WORDS:
        if re.search(pat, t):
            return name
    return ["bulb", "clipboard", "chart", "magnifier", "target"][k % 5]


def icon(cv, name, cx, cy, s, accent):
    """Line-art icon centred at (cx, cy), about s px tall, navy outline with one accent fill."""
    d, lw = cv.d, max(2, int(s * 0.055))
    r = s / 2
    N = NAVY
    if name == "bulb":
        d.ellipse([cx - r * .55, cy - r * .9, cx + r * .55, cy + r * .2], fill=MUSTARD, outline=N, width=lw)
        d.rectangle([cx - r * .25, cy + r * .2, cx + r * .25, cy + r * .55], fill=CARD, outline=N, width=lw)
        d.line([(cx - r * .25, cy + r * .38), (cx + r * .25, cy + r * .38)], fill=N, width=lw)
        for a in (-150, -110, -70, -30):
            ra = math.radians(a)
            d.line([(cx + r * .75 * math.cos(ra), cy - r * .35 + r * .75 * math.sin(ra)),
                    (cx + r * .98 * math.cos(ra), cy - r * .35 + r * .98 * math.sin(ra))], fill=N, width=lw)
    elif name == "tag":
        pts = [(cx - r * .8, cy - r * .35), (cx + r * .25, cy - r * .35), (cx + r * .8, cy + r * .1),
               (cx + r * .25, cy + r * .55), (cx - r * .8, cy + r * .55)]
        d.polygon(pts, fill=accent, outline=N)
        d.line(pts + [pts[0]], fill=N, width=lw, joint="curve")
        d.ellipse([cx + r * .12, cy - r * .02, cx + r * .32, cy + r * .18], fill=CARD, outline=N, width=lw)
        d.line([(cx + r * .22, cy - r * .02), (cx + r * .05, cy - r * .8)], fill=N, width=lw)
    elif name == "calendar":
        d.rounded_rectangle([cx - r * .75, cy - r * .6, cx + r * .75, cy + r * .75], r * .12, fill=CARD, outline=N, width=lw)
        d.rectangle([cx - r * .75, cy - r * .6, cx + r * .75, cy - r * .25], fill=accent, outline=N, width=lw)
        for dx in (-.4, .4):
            d.line([(cx + r * dx, cy - r * .8), (cx + r * dx, cy - r * .45)], fill=N, width=lw)
        for gy in (0.0, .35):
            for gx in (-.45, 0, .45):
                d.rectangle([cx + r * gx - r * .1, cy + r * gy - r * .07, cx + r * gx + r * .1, cy + r * gy + r * .13], fill=N)
    elif name == "shield":
        pts = [(cx, cy - r * .85), (cx + r * .7, cy - r * .55), (cx + r * .6, cy + r * .3), (cx, cy + r * .85),
               (cx - r * .6, cy + r * .3), (cx - r * .7, cy - r * .55)]
        d.polygon(pts, fill=accent)
        d.line(pts + [pts[0]], fill=N, width=lw, joint="curve")
        d.line([(cx - r * .3, cy), (cx - r * .05, cy + r * .28), (cx + r * .35, cy - r * .25)], fill=CARD, width=lw * 2, joint="curve")
    elif name == "leaf":
        t1, t2 = (cx - r * .7, cy + r * .7), (cx + r * .75, cy - r * .75)
        L = math.hypot(t2[0] - t1[0], t2[1] - t1[1])
        nx, ny = -(t2[1] - t1[1]) / L, (t2[0] - t1[0]) / L
        side1 = [(t1[0] + (t2[0] - t1[0]) * k / 20 + nx * math.sin(math.pi * k / 20) * r * .55,
                  t1[1] + (t2[1] - t1[1]) * k / 20 + ny * math.sin(math.pi * k / 20) * r * .55) for k in range(21)]
        side2 = [(t1[0] + (t2[0] - t1[0]) * k / 20 - nx * math.sin(math.pi * k / 20) * r * .55,
                  t1[1] + (t2[1] - t1[1]) * k / 20 - ny * math.sin(math.pi * k / 20) * r * .55) for k in range(20, -1, -1)]
        pts = side1 + side2
        d.polygon(pts, fill=accent)
        d.line(pts + [pts[0]], fill=N, width=lw, joint="curve")
        d.line([(t1[0] - r * .15, t1[1] + r * .15), (t2[0] - r * .2, t2[1] + r * .2)], fill=N, width=lw)
    elif name == "factory":
        d.polygon([(cx - r * .85, cy + r * .7), (cx - r * .85, cy - r * .05), (cx - r * .35, cy - r * .35), (cx - r * .35, cy - r * .05),
                   (cx + r * .15, cy - r * .35), (cx + r * .15, cy - r * .05), (cx + r * .85, cy - r * .05), (cx + r * .85, cy + r * .7)],
                  fill=CARD, outline=N)
        d.rectangle([cx + r * .45, cy - r * .7, cx + r * .7, cy - r * .05], fill=accent, outline=N, width=lw)
        d.line([(cx - r * .85, cy + r * .7), (cx + r * .85, cy + r * .7)], fill=N, width=lw)
        for wx in (-.55, -.05, .45):
            d.rectangle([cx + r * wx, cy + r * .18, cx + r * wx + r * .2, cy + r * .38], fill=MUSTARD, outline=N)
        d.ellipse([cx + r * .35, cy - r * 1.0, cx + r * .75, cy - r * .72], outline=N, width=lw)
    elif name == "chart":
        d.line([(cx - r * .8, cy - r * .8), (cx - r * .8, cy + r * .75), (cx + r * .85, cy + r * .75)], fill=N, width=lw)
        for k, (hh, c) in enumerate(((.45, TEAL), (.8, CORAL), (1.15, MUSTARD))):
            x0 = cx - r * .6 + k * r * .48
            d.rectangle([x0, cy + r * .75 - r * hh, x0 + r * .32, cy + r * .75], fill=c, outline=N, width=lw)
    elif name == "clipboard":
        d.rounded_rectangle([cx - r * .65, cy - r * .7, cx + r * .65, cy + r * .85], r * .1, fill=CARD, outline=N, width=lw)
        d.rounded_rectangle([cx - r * .3, cy - r * .85, cx + r * .3, cy - r * .55], r * .08, fill=accent, outline=N, width=lw)
        for k in range(3):
            yy = cy - r * .25 + k * r * .38
            d.line([(cx - r * .45, yy), (cx - r * .32, yy + r * .12), (cx - r * .12, yy - r * .12)], fill=TEAL, width=lw)
            d.line([(cx, yy), (cx + r * .45, yy)], fill=N, width=lw)
    elif name == "magnifier":
        d.ellipse([cx - r * .75, cy - r * .75, cx + r * .35, cy + r * .35], fill=CARD, outline=N, width=lw * 2)
        d.line([(cx + r * .25, cy + r * .25), (cx + r * .8, cy + r * .8)], fill=N, width=lw * 3)
        star(cv, cx - r * .2, cy - r * .2, r * .32, accent, filled=True, width=max(1, lw // 2))
        cv.decor.pop()
    elif name == "target":
        for k, c in enumerate((CORAL, CARD, CORAL, CARD)):
            rr = r * (.85 - k * .2)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=c, outline=N, width=lw)
        d.line([(cx, cy), (cx + r * .75, cy - r * .75)], fill=N, width=lw)
        d.polygon([(cx + r * .75, cy - r * .75), (cx + r * .5, cy - r * .7), (cx + r * .7, cy - r * .5)], fill=N)
    elif name == "gear":
        pts = []
        for k in range(16):
            a = k * math.pi / 8
            rr = r * (.82 if k % 2 == 0 else .62)
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        d.polygon(pts, fill=accent)
        d.line(pts + [pts[0]], fill=N, width=lw, joint="curve")
        d.ellipse([cx - r * .25, cy - r * .25, cx + r * .25, cy + r * .25], fill=CARD, outline=N, width=lw)
    elif name == "pin":
        d.pieslice([cx - r * .55, cy - r * .9, cx + r * .55, cy + r * .2], 180, 360, fill=accent, outline=N, width=lw)
        d.polygon([(cx - r * .55, cy - r * .35), (cx + r * .55, cy - r * .35), (cx, cy + r * .85)], fill=accent)
        d.line([(cx - r * .55, cy - r * .35), (cx, cy + r * .85), (cx + r * .55, cy - r * .35)], fill=N, width=lw)
        d.ellipse([cx - r * .2, cy - r * .55, cx + r * .2, cy - r * .15], fill=CARD, outline=N, width=lw)
    elif name == "warning":
        pts = [(cx, cy - r * .85), (cx + r * .9, cy + r * .7), (cx - r * .9, cy + r * .7)]
        d.polygon(pts, fill=MUSTARD)
        d.line(pts + [pts[0]], fill=N, width=lw, joint="curve")
        d.line([(cx, cy - r * .35), (cx, cy + r * .25)], fill=N, width=lw * 2)
        d.ellipse([cx - r * .08, cy + r * .4, cx + r * .08, cy + r * .56], fill=N)
    else:                                   # document
        d.polygon([(cx - r * .6, cy - r * .85), (cx + r * .3, cy - r * .85), (cx + r * .6, cy - r * .55),
                   (cx + r * .6, cy + r * .85), (cx - r * .6, cy + r * .85)], fill=CARD, outline=N)
        for k in range(4):
            d.line([(cx - r * .4, cy - r * .35 + k * r * .3), (cx + r * .4, cy - r * .35 + k * r * .3)], fill=accent if k == 0 else N, width=lw)


# ---------------------------------------------------------------- big pieces
def banner(cv, cx, y, max_w, series, topic, h):
    """Navy ribbon with folded tails and stitching; returns its bottom y."""
    u, d = cv.u, cv.d
    series, topic = clean(series, "title").upper(), clean(topic, "title").upper()
    label = series + ("  —  " + topic if topic else "")
    pad = 46 * u
    b = fit(d, label, "title", max_w - 2 * pad, h * 0.5, h * 0.3, 1)
    tw = d.textlength(b.lines[0], font=b.f) if b.lines else 0
    w = min(max_w, max(tw + 2 * pad, max_w * 0.55))
    x0, x1 = cx - w / 2, cx + w / 2
    tail = h * 0.55
    for side in (-1, 1):                       # folded tails behind the band
        ex = x0 if side < 0 else x1
        t = [(ex - side * 10 * u, y + h * .28), (ex + side * tail, y + h * .28), (ex + side * (tail - 22 * u), y + h * .28 + h * .5),
             (ex + side * tail, y + h * 1.12), (ex - side * 10 * u, y + h * 1.12)]
        d.polygon(t, fill=NAVY_DK)
        d.polygon([(ex, y + h), (ex - side * 0, y + h * 1.12), (ex + side * 18 * u, y + h)], fill=(10, 18, 38))
    d.rectangle([x0, y, x1, y + h], fill=NAVY)
    for yy in (y + 9 * u, y + h - 9 * u):
        dashed(cv, (x0 + 14 * u, yy), (x1 - 14 * u, yy), (235, 226, 205), max(1, int(2 * u)), 12 * u, 8 * u)
    cv.add_decor((x0 - tail, y, x0, y + h * 1.12))
    cv.add_decor((x1, y, x1 + tail, y + h * 1.12))
    # text: series cream, topic mustard
    if b.lines:
        line = b.lines[0]
        ty = y + (h - b.px * 1.18) / 2 + b.px * 0.04
        lx = cx - tw / 2
        cont = (x0 + 12 * u, y + 10 * u, x1 - 12 * u, y + h - 6 * u)
        if topic and "—" in line:
            left, right = line.split("—", 1)
            left += "—"
            d.text((lx, ty), left, font=b.f, fill=CREAM)
            d.text((lx + d.textlength(left, font=b.f), ty), right, font=b.f, fill=MUSTARD)
        else:
            d.text((lx, ty), line, font=b.f, fill=CREAM)
        cv.texts.append(("banner", d.textbbox((lx, ty), line, font=b.f), cont))
    return y + h * 1.12, (x0 - tail, x1 + tail)


def badge(cv, cx, cy, r, words, color=TEAL):
    d, u = cv.d, cv.u
    pts = []
    for k in range(72):
        a = k * 2 * math.pi / 72
        rr = r * (1 + 0.055 * math.cos(a * 12))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    shadow(cv, (cx - r, cy - r, cx + r, cy + r), r, 10 * u, 60, 6 * u)
    d = cv.d
    d.polygon(pts, fill=color)
    d.ellipse([cx - r * .84, cy - r * .84, cx + r * .84, cy + r * .84], outline=(255, 255, 255, 150), width=max(1, int(2 * u)))
    words = [w for w in (words or []) if w][:2]
    box_w = r * 1.25
    blocks = [fit(d, w, "title", box_w, r * 0.42, r * 0.2, 1) for w in words]
    px = min((b.px for b in blocks), default=0)
    blocks = [fit(d, w, "title", box_w, px, px, 1) for w in words]
    total = sum(b.h for b in blocks) - (len(blocks) - 1) * px * 0.12
    y = cy - total / 2
    for b in blocks:
        cv.text(b, cx - box_w / 2, y, box_w, CREAM, container=(cx - r, cy - r, cx + r, cy + r), tag="badge")
        y += b.h - px * 0.12
    cv.add_decor((cx - r * 1.06, cy - r * 1.06, cx + r * 1.06, cy + r * 1.06), owner="badge")
    return (cx - r * 1.06, cy - r * 1.06, cx + r * 1.06, cy + r * 1.06)


def footer(cv, inset, h):
    d, u = cv.d, cv.u
    y0 = cv.H - inset - h
    d.rounded_rectangle([inset, y0, cv.W - inset, cv.H - inset], int(14 * u), fill=NAVY)
    d.rectangle([inset, y0, cv.W - inset, y0 + 20 * u], fill=NAVY)
    dashed(cv, (inset + 30 * u, y0 + 10 * u), (cv.W - inset - 30 * u, y0 + 10 * u), (90, 108, 146), max(1, int(2 * u)), 10 * u, 8 * u)
    side = 70 * u
    b = fit(d, FOOTER, "semi", cv.W - 2 * inset - 2 * side, h * 0.36, h * 0.24, 1)
    cy = y0 + h / 2 + 4 * u
    cv.text(b, inset + side, cy - b.h / 2, cv.W - 2 * inset - 2 * side, CREAM, container=(inset, y0, cv.W - inset, cv.H - inset), tag="footer")
    star(cv, inset + side / 2 + 6 * u, cy, h * 0.2, MUSTARD, filled=True)
    cv.decor.pop()
    return y0


def pill(cv, cx, y, max_w, text, h):
    """Tagline ribbon: navy pill with a teal check circle."""
    d, u = cv.d, cv.u
    ic = h * 0.62
    b = fit(d, text, "title2", max_w - ic - 90 * u, h * 0.44, h * 0.3, 1)
    tw = d.textlength(b.lines[0], font=b.f) if b.lines else 0
    w = tw + ic + 90 * u
    x0 = cx - w / 2
    for side in (-1, 1):
        ex = x0 if side < 0 else x0 + w
        d.polygon([(ex, y + h * .2), (ex + side * 26 * u, y + h * .2), (ex + side * 12 * u, y + h * .5),
                   (ex + side * 26 * u, y + h * .8), (ex, y + h * .8)], fill=NAVY_DK)
    d.rounded_rectangle([x0, y, x0 + w, y + h], int(h * 0.18), fill=NAVY)
    dashed(cv, (x0 + 14 * u, y + 7 * u), (x0 + w - 14 * u, y + 7 * u), (120, 138, 176), max(1, int(1.6 * u)), 9 * u, 7 * u)
    cx0 = x0 + 30 * u + ic / 2
    d.ellipse([cx0 - ic / 2, y + h / 2 - ic / 2, cx0 + ic / 2, y + h / 2 + ic / 2], fill=TEAL, outline=CREAM, width=max(1, int(2.4 * u)))
    d.line([(cx0 - ic * .22, y + h / 2), (cx0 - ic * .04, y + h / 2 + ic * .18), (cx0 + ic * .25, y + h / 2 - ic * .2)],
           fill=CREAM, width=max(2, int(4 * u)), joint="curve")
    tx = cx0 + ic / 2 + 22 * u
    cv.text(b, tx, y + (h - b.h) / 2 + 2 * u, tw + 2, CREAM, align="left", container=(x0, y, x0 + w + 2, y + h), tag="tagline")
    cv.add_decor((x0 - 26 * u, y, x0, y + h))
    cv.add_decor((x0 + w, y, x0 + w + 26 * u, y + h))
    return y + h


def note_card(cv, box, text, angle=-2.5):
    """Handwritten note on a slightly rotated paper with tape."""
    x0, y0, x1, y1 = [int(v) for v in box]
    u = cv.u
    w, h = x1 - x0, y1 - y0
    tmp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.rectangle([0, 0, w - 1, h - 1], fill=(255, 251, 238, 255), outline=(222, 210, 180, 255), width=max(1, int(1.5 * u)))
    pad = 26 * u
    b = fit(td, text, "hand", w - 2 * pad, 40 * u, 26 * u, 3, max_h=h - 2 * pad, lh=1.08)
    yy = (h - b.h) / 2
    for line in b.lines:
        lw = td.textlength(line, font=b.f)
        td.text(((w - lw) / 2, yy), line, font=b.f, fill=NAVY)
        yy += b.px * b.lh
    rot = tmp.rotate(angle, expand=True, resample=Image.BICUBIC)
    shadow(cv, (x0 + 4 * u, y0 + 4 * u, x1 - 4 * u, y1), 6 * u, 10 * u, 55, 6 * u)
    cv.img.alpha_composite(rot, (int(x0 + (w - rot.width) / 2), int(y0 + (h - rot.height) / 2)))
    cv.d = ImageDraw.Draw(cv.img)
    tape(cv, x0 + w * 0.22, y0 + 2 * u, 90 * u, 30 * u, 12, MUSTARD)
    cv.decor.pop()
    # register the note text as one block (inside the note box, rotation is small)
    cv.texts.append(("note", (x0 + pad * .6, y0 + (h - b.h) / 2 - 2 * u, x1 - pad * .6, y0 + (h + b.h) / 2), (x0, y0, x1, y1)))


def polaroid(cv, key, box, angle=-2.0, label=True):
    """Product dashboard (visualkit) on a white photo card with tape; fits inside box; returns used box."""
    import visualkit
    visualkit.GOLD = (205, 196, 176)       # quiet frame inside the photo, matches the paper palette
    x0, y0, x1, y1 = [int(v) for v in box]
    u = cv.u
    pad = 16 * u
    maxw = x1 - x0 - 24 * u
    maxh = y1 - y0 - 24 * u
    iw = maxw - 2 * pad
    ih = visualkit.height_for(key, iw)
    if ih + 2 * pad > maxh:
        iw = (maxh - 2 * pad) * iw / ih
        ih = visualkit.height_for(key, iw)
    tw, th = int(iw + 2 * pad), int(ih + 2 * pad)
    tile = Image.new("RGBA", (tw + int(40 * u), th + int(40 * u)), (0, 0, 0, 0))
    ox, oy = int(20 * u), int(14 * u)
    ImageDraw.Draw(tile).rectangle([ox, oy, ox + tw, oy + th], fill=(255, 255, 255, 255), outline=(225, 216, 196, 255), width=max(1, int(1.5 * u)))
    visualkit.draw(tile, key, (ox + pad, oy + pad, ox + pad + iw, oy + pad + ih), random.Random(key), dark=False, label=label)
    rot = tile.rotate(angle, expand=True, resample=Image.BICUBIC)
    px = int((x0 + x1) / 2 - rot.width / 2)
    py = int((y0 + y1) / 2 - rot.height / 2)
    shadow(cv, (px + 24 * u, py + 22 * u, px + rot.width - 24 * u, py + rot.height - 10 * u), 4 * u, 16 * u, 70, 10 * u)
    cv.img.alpha_composite(rot, (px, py))
    cv.d = ImageDraw.Draw(cv.img)
    used = (px + 10 * u, py + 6 * u, px + rot.width - 10 * u, py + rot.height - 6 * u)
    tape(cv, used[0] + 40 * u, used[1] + 8 * u, 110 * u, 34 * u, 28, TEAL)
    tape(cv, used[2] - 40 * u, used[1] + 8 * u, 110 * u, 34 * u, -28, MUSTARD)
    cv.decor = cv.decor[:-2]
    cv.add_decor(used, owner="badge")
    return used


# ---------------------------------------------------------------- body layouts (measure, then draw)
def _steps(cv, box, steps, marker, s, draw=True, timeline=True):
    d, u = cv.d, cv.u
    x0, y0, x1, y1 = box
    r = 36 * u * s
    xc = x0 + r + 4 * u
    cx0 = xc + r + 22 * u * s
    gap = 18 * u * s
    pad = 20 * u * s
    iw = min(92 * u * s, (x1 - cx0) * 0.2)
    y = y0
    centres = []
    for k, st in enumerate(steps):
        col = CYCLE[k % len(CYCLE)]
        tw = x1 - cx0 - 2 * pad - iw - 12 * u * s
        tb = fit(d, st.get("title", ""), "xbold", tw, 38 * u * s, 24 * u * s, 2, lh=1.08)
        bb = fit(d, st.get("text", ""), "semi", tw, 30 * u * s, 21 * u * s, 3, lh=1.16) if st.get("text") else None
        inner = tb.h + ((8 * u * s + bb.h) if bb else 0)
        h = max(inner + 2 * pad, iw + 2 * pad * .7, 2 * r + 10 * u * s)
        if draw:
            card = (cx0, y, x1, y + h)
            cv.d.rounded_rectangle(card, int(16 * u * s), fill=CARD, outline=col, width=max(2, int(3.2 * u * s)))
            ty = y + (h - inner) / 2
            cv.text(tb, cx0 + pad, ty, tw, col if col != MUSTARD else (186, 124, 10), align="left", container=card, tag=f"step{k}t")
            if bb:
                cv.text(bb, cx0 + pad, ty + tb.h + 8 * u * s, tw, INK, align="left", container=card, tag=f"step{k}b")
            icon(cv, st.get("icon") or icon_for(st.get("title", "") + " " + st.get("text", ""), k),
                 x1 - pad - iw / 2, y + h / 2, iw * 0.9, col)
            centres.append((xc, y + h / 2, col, k))
        y += h + gap
    total = y - gap - y0
    if draw:
        if timeline and len(centres) > 1:
            dashed(cv, (xc, centres[0][1]), (xc, centres[-1][1] + r + 30 * u * s), NAVY, max(2, int(3 * u * s)), 10 * u * s, 9 * u * s)
            ay = centres[-1][1] + r + 30 * u * s
            cv.d.polygon([(xc - 10 * u * s, ay - 12 * u * s), (xc + 10 * u * s, ay - 12 * u * s), (xc, ay + 4 * u * s)], fill=NAVY)
        for cxx, cyy, col, k in centres:
            cv.d.ellipse([cxx - r - 5 * u, cyy - r - 5 * u, cxx + r + 5 * u, cyy + r + 5 * u], fill=CREAM)
            cv.d.ellipse([cxx - r, cyy - r, cxx + r, cyy + r], fill=col, outline=CARD, width=max(2, int(4 * u * s)))
            if marker == "check":
                cv.d.line([(cxx - r * .4, cyy), (cxx - r * .1, cyy + r * .3), (cxx + r * .42, cyy - r * .32)], fill=CREAM, width=max(3, int(7 * u * s)), joint="curve")
            else:
                nb = fit(cv.d, str(k + 1), "title", r * 1.4, r * 1.1, r * .6, 1)
                cv.text(nb, cxx - r * .7, cyy - nb.h / 2 - r * 0.04, r * 1.4, CREAM, container=(cxx - r, cyy - r, cxx + r, cyy + r), tag=f"num{k}")
    return total + (r + 34 * u * s if timeline and len(steps) > 1 else 0) * 0.3


def _formula(cv, box, fm, s, draw=True):
    d, u = cv.d, cv.u
    x0, y0, x1, y1 = box
    terms = [t for t in (fm.get("terms") or []) if t][:3]
    ops = (fm.get("ops") or ["-", "="])[:max(0, len(terms) - 1)]
    cols = (fm.get("columns") or [])[:3]
    y = y0
    # formula strip
    fh = 132 * u * s
    if draw:
        cv.d.rounded_rectangle([x0, y, x1, y + fh], int(14 * u), fill=CARD, outline=NAVY, width=max(2, int(3 * u)))
        for gx in range(int(x0 + 20 * u), int(x1), int(26 * u)):
            cv.d.line([(gx, y + 4 * u), (gx, y + fh - 4 * u)], fill=(236, 230, 214), width=1)
        for gy in range(int(y + 20 * u), int(y + fh), int(26 * u)):
            cv.d.line([(x0 + 4 * u, gy), (x1 - 4 * u, gy)], fill=(236, 230, 214), width=1)
    opw = 54 * u * s
    n = max(1, len(terms))
    cw = (x1 - x0 - 2 * 18 * u - opw * (n - 1)) / n
    cx = x0 + 18 * u
    for k, t in enumerate(terms):
        col = CYCLE[k]
        chip = (cx, y + 20 * u * s, cx + cw, y + fh - 20 * u * s)
        tb = fit(d, t, "title", cw - 26 * u, 40 * u * s, 22 * u * s, 2, max_h=chip[3] - chip[1] - 14 * u, lh=1.0, caps=True)
        if draw:
            cv.d.rounded_rectangle(chip, int(12 * u), fill=col)
            dashed_rect(cv, (chip[0] + 6 * u, chip[1] + 6 * u, chip[2] - 6 * u, chip[3] - 6 * u), (255, 255, 255, 120), max(1, int(1.6 * u)), 8 * u, 6 * u)
            cv.text(tb, chip[0] + 13 * u, (chip[1] + chip[3]) / 2 - tb.h / 2, cw - 26 * u, CREAM, container=chip, tag=f"term{k}")
        cx += cw
        if k < len(ops):
            ob = fit(d, {"-": "−", "+": "+", "=": "=", "x": "×", "*": "×", "/": "÷"}.get(ops[k], ops[k]), "title", opw, 64 * u * s, 30 * u * s, 1)
            if draw:
                cv.text(ob, cx, y + fh / 2 - ob.h / 2, opw, CORAL if ops[k] in ("-", "−") else NAVY, container=(cx, y, cx + opw, y + fh), tag=f"op{k}")
            cx += opw
    y += fh
    if not cols:
        return y - y0
    # example ribbon
    y += 26 * u * s
    rh = 54 * u * s
    rb = fit(d, "•  EXAMPLE: " + clean(fm.get("example") or "", "title2") + "  •", "title2", (x1 - x0) * 0.8, 28 * u * s, 18 * u * s, 1, caps=True)
    rw = (d.textlength(rb.lines[0], font=rb.f) if rb.lines else 200) + 70 * u
    if draw:
        rx0 = (x0 + x1) / 2 - rw / 2
        for side in (-1, 1):
            ex = rx0 if side < 0 else rx0 + rw
            cv.d.polygon([(ex, y), (ex + side * 22 * u, y), (ex + side * 10 * u, y + rh / 2), (ex + side * 22 * u, y + rh), (ex, y + rh)], fill=(20, 98, 92))
        cv.d.rectangle([rx0, y, rx0 + rw, y + rh], fill=TEAL)
        cv.text(rb, rx0, y + (rh - rb.h) / 2 + 2 * u, rw, CREAM, container=(rx0, y, rx0 + rw, y + rh), tag="example")
        for side in (-1, 1):
            ex = rx0 - 40 * u if side < 0 else rx0 + rw + 40 * u
            for k in (-1, 1):
                cv.d.line([(ex, y + rh / 2 + k * 10 * u), (ex + side * 16 * u, y + rh / 2 + k * 18 * u)], fill=NAVY, width=max(2, int(2.6 * u)))
    y += rh + 26 * u * s
    # three columns
    g = 22 * u * s
    n = len(cols)
    w = (x1 - x0 - g * (n - 1)) / n
    pad = 16 * u * s
    heights = []
    plans = []
    for k, c in enumerate(cols):
        head = fit(d, terms[k] if k < len(terms) else "", "title2", w - 2 * pad - 44 * u * s, 26 * u * s, 16 * u * s, 1, caps=True)
        cap = fit(d, c.get("caption", ""), "semi", w - 2 * pad, 23 * u * s, 17 * u * s, 2, lh=1.12)
        lines = [(clean(a, "semi"), clean(b, "bold")) for a, b in [(l + ["", ""])[:2] if isinstance(l, list) else (str(l), "") for l in (c.get("lines") or [])][:4]]
        lf = font("semi", int(20 * u * s))
        res = fit(d, c.get("result", ""), "title", w - 2 * pad - 20 * u, 46 * u * s, 22 * u * s, 1)
        ic = 96 * u * s
        lh = 30 * u * s
        h = 58 * u * s + cap.h + 12 * u * s + ic + 14 * u * s + len(lines) * lh + 12 * u * s + res.h + 34 * u * s + pad
        heights.append(h)
        plans.append((head, cap, lines, lf, res, ic, lh))
    H = max(heights)
    if draw:
        for k, (head, cap, lines, lf, res, ic, lh) in enumerate(plans):
            col = CYCLE[k]
            cx0 = x0 + k * (w + g)
            card = (cx0, y, cx0 + w, y + H)
            cv.d.rounded_rectangle(card, int(14 * u), fill=CARD, outline=col, width=max(2, int(3 * u * s)))
            hb = (cx0 + pad * .6, y + 12 * u * s, cx0 + w - pad * .6, y + 52 * u * s)
            cv.d.rounded_rectangle(hb, int(8 * u), fill=col)
            nr = 15 * u * s
            cv.d.ellipse([hb[0] + 8 * u, (hb[1] + hb[3]) / 2 - nr, hb[0] + 8 * u + 2 * nr, (hb[1] + hb[3]) / 2 + nr], fill=CREAM)
            nb = fit(d, str(k + 1), "title", 2 * nr, 22 * u * s, 14 * u * s, 1)
            cv.text(nb, hb[0] + 8 * u, (hb[1] + hb[3]) / 2 - nb.h / 2, 2 * nr, col, container=hb, tag=f"cn{k}")
            hx = hb[0] + 8 * u + 2 * nr + 8 * u
            cv.text(head, hx, (hb[1] + hb[3]) / 2 - head.h / 2, hb[2] - hx - 8 * u, CREAM, container=hb, tag=f"ch{k}")
            yy = y + 62 * u * s
            cv.text(cap, cx0 + pad, yy, w - 2 * pad, INK, container=card, tag=f"cc{k}")
            yy += cap.h + 12 * u * s
            icon(cv, icon_for(" ".join(a for a, _ in lines) + " " + (terms[k] if k < len(terms) else ""), k), cx0 + w / 2, yy + ic / 2, ic, col)
            yy += ic + 14 * u * s
            for a, b in lines:
                bw = d.textlength(b, font=lf)
                aw = w - 2 * pad - bw - 18 * u
                ab = fit(d, a, "semi", aw, 20 * u * s, 15 * u * s, 1)
                cv.text(ab, cx0 + pad, yy, aw, INK, align="left", container=card, tag=f"la{k}")
                ax = cx0 + pad + d.textlength(ab.lines[0], font=ab.f) + 6 * u if ab.lines else cx0 + pad
                bx = cx0 + w - pad - bw
                dashed(cv, (ax, yy + ab.px * .95), (bx - 6 * u, yy + ab.px * .95), MUTED, max(1, int(1.6 * u)), 3 * u, 5 * u)
                if b:
                    bb = Block("bold", int(20 * u * s), [b], 1.1)
                    cv.text(bb, bx, yy, bw + 1, INK, align="left", container=card, tag=f"lb{k}")
                yy += lh
            rb = (cx0 + pad, y + H - pad - res.h - 22 * u * s, cx0 + w - pad, y + H - pad)
            dashed_rect(cv, rb, col, max(1, int(2 * u)), 8 * u, 6 * u)
            cv.text(res, rb[0] + 10 * u, rb[1] + (rb[3] - rb[1] - res.h) / 2 + 2 * u, rb[2] - rb[0] - 20 * u,
                    col if col != MUSTARD else (186, 124, 10), container=rb, tag=f"res{k}")
    return y + H - y0


def _compare(cv, box, L, R, s, draw=True):
    d, u = cv.d, cv.u
    x0, y0, x1, y1 = box
    g = 26 * u * s
    w = (x1 - x0 - g) / 2
    pad = 22 * u * s
    plans = []
    for k, side in enumerate((L or {}, R or {})):
        lab = fit(d, side.get("label") or ("The mistake" if k == 0 else "The fix"), "title2", w - 2 * pad, 30 * u * s, 18 * u * s, 1, caps=True)
        its = [fit(d, i, "semi", w - 2 * pad - 46 * u * s, 26 * u * s, 18 * u * s, 3, lh=1.15) for i in (side.get("items") or [])[:4] if clean(i)]
        h = 76 * u * s + sum(b.h + 22 * u * s for b in its) + pad
        plans.append((lab, its, h))
    H = max(p[2] for p in plans)
    if draw:
        for k, (lab, its, _) in enumerate(plans):
            col = CORAL if k == 0 else TEAL
            cx0 = x0 + k * (w + g)
            card = (cx0, y0, cx0 + w, y0 + H)
            cv.d.rounded_rectangle(card, int(16 * u), fill=CARD, outline=col, width=max(2, int(3.2 * u * s)))
            hb = (cx0, y0, cx0 + w, y0 + 60 * u * s)
            cv.d.rounded_rectangle(hb, int(16 * u), fill=col)
            cv.d.rectangle([cx0, y0 + 30 * u * s, cx0 + w, y0 + 60 * u * s], fill=col)
            cv.text(lab, cx0 + pad, y0 + (60 * u * s - lab.h) / 2 + 2 * u, w - 2 * pad, CREAM, container=hb, tag=f"cmp{k}")
            yy = y0 + 76 * u * s
            for j, b in enumerate(its):
                mx, my, mr = cx0 + pad + 15 * u * s, yy + 16 * u * s, 15 * u * s
                cv.d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=col)
                if k == 0:
                    for a in ((-1, -1), (-1, 1)):
                        cv.d.line([(mx - mr * .4, my + a[1] * mr * .4), (mx + mr * .4, my - a[1] * mr * .4)], fill=CREAM, width=max(2, int(4 * u * s)))
                else:
                    cv.d.line([(mx - mr * .45, my), (mx - mr * .1, my + mr * .35), (mx + mr * .45, my - mr * .35)], fill=CREAM, width=max(2, int(4 * u * s)), joint="curve")
                cv.text(b, cx0 + pad + 46 * u * s, yy, w - 2 * pad - 46 * u * s, INK, align="left", container=card, tag=f"cmp{k}i{j}")
                yy += b.h + 22 * u * s
    return H


def _showcase(cv, box, key, points, s, draw=True):
    d, u = cv.d, cv.u
    x0, y0, x1, y1 = box
    pts = [p for p in points if clean(p)][:3]
    g = 18 * u
    n = max(1, len(pts))
    cw = (x1 - x0 - g * (n - 1)) / n
    blocks = [fit(d, p, "bold", cw - 70 * u, 25 * u * s, 17 * u * s, 3, lh=1.12) for p in pts]
    ch = max((b.h for b in blocks), default=0) + 40 * u * s if pts else 0
    vis_h = (y1 - y0) - ch - (28 * u if pts else 0)
    if not draw:
        return y1 - y0 if vis_h > 200 * u else 10 ** 9
    polaroid(cv, key, (x0 + 30 * u, y0, x1 - 30 * u, y0 + vis_h))
    yy = y1 - ch
    for k, b in enumerate(blocks):
        col = CYCLE[k]
        cx0 = x0 + k * (cw + g)
        card = (cx0, yy, cx0 + cw, yy + ch)
        cv.d.rounded_rectangle(card, int(14 * u), fill=CARD, outline=col, width=max(2, int(3 * u)))
        mx, my, mr = cx0 + 32 * u, yy + ch / 2, 15 * u
        cv.d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=col)
        cv.d.line([(mx - mr * .45, my), (mx - mr * .1, my + mr * .35), (mx + mr * .45, my - mr * .35)], fill=CREAM, width=max(2, int(4 * u)), joint="curve")
        cv.text(b, cx0 + 56 * u, yy + (ch - b.h) / 2, cw - 70 * u, INK, align="left", container=card, tag=f"sc{k}")
    return y1 - y0


def _fit_body(cv, box, fn):
    """Largest scale (1.0 down to 0.62) at which the body fits the box height; returns (scale, height)."""
    hbox = box[3] - box[1]
    s = 1.0
    while s >= 0.62:
        h = fn(s, False)
        if h <= hbox:
            return s, h
        s -= 0.04
    raise LayoutError("body does not fit")


# ---------------------------------------------------------------- portrait poster
def _portrait(cv, spec):
    d, u, W, H = cv.d, cv.u, cv.W, cv.H
    key = spec.get("key") or "bundle"
    inset = 22 * u
    m = 52 * u
    cv.safe = (inset + 6 * u, inset + 6 * u, W - inset - 6 * u, H - inset - 6 * u)
    border(cv, inset)
    tape(cv, inset + 70 * u, inset + 34 * u, 150 * u, 42 * u, 22, TEAL)
    # badge (top right) and banner (centred in the space left of it)
    wide = W / H > 0.74                                # LinkedIn 4:5 is shorter than a 2:3 pin
    br = (72 if wide else 82) * u
    bcx, bcy = W - m - br + 6 * u, (66 + 39 + (0 if wide else 22)) * u
    badge_box = badge(cv, bcx, bcy, br, spec.get("badge") or ["Excel", "Template"])
    series, topic = spec.get("series"), spec.get("topic")
    if not series:
        series, topic = SERIES.get(key, (spec.get("label") or "RBK TOOLKIT", ""))
    left = inset + 150 * u
    right = badge_box[0] - 24 * u
    bh = 78 * u
    by = 66 * u
    bottom, _ = banner(cv, (left + right) / 2, by, right - left - 2 * bh * 0.55, series, topic, bh)
    # headline
    y = max(bottom + 30 * u, badge_box[3] - (40 * u if wide else 0))
    tx0, tx1 = m + 58 * u, W - m - 58 * u
    budget = H * (0.29 if wide else 0.33) - (y - 60 * u) * 0.25          # the headline area never takes more than about a third
    tmax = 108 * u
    while True:
        title = fit(d, spec.get("title", ""), "title", tx1 - tx0, tmax, 60 * u, 2 if wide else 3, lh=1.02, balance=True)
        ac = fit(d, spec["accent"], "title2", tx1 - tx0, min(84 * u, title.px * 0.82), 44 * u, 1) if spec.get("accent") else None
        sb = fit(d, spec["subtitle"], "semi", W - 2 * m - 120 * u, 34 * u, 26 * u, 2, lh=1.22, balance=True) if spec.get("subtitle") else None
        need = title.h + (ac.h + 10 * u if ac else 0) + (sb.h + 40 * u if sb else 0)
        if need <= budget or tmax <= 62 * u:
            break
        tmax -= 6 * u
    cv.text(title, tx0, y, tx1 - tx0, NAVY, tag="title")
    if title.lines:
        l0 = d.textlength(title.lines[0], font=title.f)
        cy0 = y + title.px * 0.6
        if (W - l0) / 2 - 50 * u > m:
            sparks(cv, (W - l0) / 2 - 16 * u, cy0, -1)
            sparks(cv, (W + l0) / 2 + 16 * u, cy0, 1)
    y += title.h + 6 * u
    if ac:
        cv.text(ac, tx0, y, tx1 - tx0, CORAL, tag="accent")
        y += ac.h + 4 * u
    y += 14 * u
    if sb:
        cv.text(sb, m + 60 * u, y, W - 2 * m - 120 * u, INK, tag="subtitle")
        y += sb.h
        lw = d.textlength(sb.lines[-1], font=sb.f) if sb.lines else 0
        uy = y + 6 * u
        d.line([((W - lw * .7) / 2, uy), ((W + lw * .7) / 2, uy + 2 * u)], fill=MUSTARD, width=max(3, int(6 * u)))
        cv.add_decor(((W - lw * .7) / 2, uy - 4 * u, (W + lw * .7) / 2, uy + 6 * u))
        y += 26 * u
    # footer and tagline
    fy = footer(cv, inset, 74 * u)
    typ = spec.get("type") or "steps"
    with_visual = bool(spec.get("visual")) and typ in ("steps", "checklist", "points")
    tag = spec.get("tagline")
    bot = fy - 26 * u
    if tag and not with_visual:
        ph = 70 * u
        pill(cv, W / 2, bot - ph, W - 2 * m - 120 * u, tag, ph)
        star(cv, inset + 40 * u, bot - ph / 2, 16 * u, CORAL)
        star(cv, W - inset - 40 * u, bot - ph / 2 - 6 * u, 14 * u, MUSTARD)
        bot -= ph + 28 * u
    body = (m, y + 18 * u, W - m, bot)
    if wide and tag and spec.get("note"):
        spec = dict(spec, note="")                    # one closing element on the shorter LinkedIn canvas
    if spec.get("note") and not with_visual and typ != "formula":
        nh = (112 if wide else 132) * u
        body = (m, y + 18 * u, W - m, bot - nh - 22 * u)
    _body(cv, body, spec, with_visual)
    if spec.get("note") and not with_visual and typ != "formula":
        note_card(cv, (W / 2 - 300 * u, bot - nh, W / 2 + 300 * u, bot), spec["note"])


def _body(cv, box, spec, with_visual=False):
    u = cv.u
    typ = spec.get("type") or "steps"
    steps = _norm_steps(spec)
    x0, y0, x1, y1 = box
    if with_visual:
        split = x0 + (x1 - x0) * 0.40
        lc = (x0, y0, split - 16 * u, y1)
        _visual_column(cv, lc, spec)
        sb = (split + 4 * u, y0, x1, y1)
        s, h = _fit_body(cv, sb, lambda s, dr: _steps(cv, sb, steps, "check" if typ == "checklist" else "num", s, False, typ == "steps"))
        top = y0 + (y1 - y0 - h) / 2
        _steps(cv, (sb[0], top, sb[2], top + h), steps, "check" if typ == "checklist" else "num", s, True, typ == "steps")
        return
    if typ == "formula" and spec.get("formula"):
        s, h = _fit_body(cv, box, lambda s, dr: _formula(cv, box, spec["formula"], s, False))
        top = y0 + (y1 - y0 - h) / 2
        _formula(cv, (x0, top, x1, top + h), spec["formula"], s, True)
    elif typ == "compare":
        s, h = _fit_body(cv, box, lambda s, dr: _compare(cv, box, spec.get("left"), spec.get("right"), s, False))
        top = y0 + (y1 - y0 - h) / 2
        _compare(cv, (x0, top, x1, top + h), spec.get("left"), spec.get("right"), s, True)
    elif typ == "showcase":
        _showcase(cv, box, spec.get("key") or "bundle", [st.get("title", "") for st in steps], 1.0, True)
    else:
        mk = "check" if typ == "checklist" else "num"
        tl = typ == "steps"
        s, h = _fit_body(cv, box, lambda s, dr: _steps(cv, box, steps, mk, s, False, tl))
        top = y0 + (y1 - y0 - h) / 2
        _steps(cv, (x0, top, x1, top + h), steps, mk, s, True, tl)


def _visual_column(cv, box, spec):
    d, u = cv.d, cv.u
    x0, y0, x1, y1 = box
    w = x1 - x0
    # label tag: "EXAMPLE" style
    name = spec.get("name") or spec.get("topic") or ""
    lab_h = 0
    if name:
        lb_cap = fit(d, spec.get("label_kicker") or "THE TEMPLATE", "xbold", w - 60 * u, 22 * u, 16 * u, 1, caps=True)
        lb_name = fit(d, name, "hand", w - 60 * u, 44 * u, 28 * u, 2, lh=1.0)
        lab_h = 24 * u + lb_cap.h + 4 * u + lb_name.h + 20 * u
        lbx = (x0, y0, x0 + w * 0.94, y0 + lab_h)
        cv.d.rounded_rectangle(lbx, int(8 * u), fill=TEAL)
        cv.text(lb_cap, lbx[0] + 24 * u, lbx[1] + 20 * u, lbx[2] - lbx[0] - 48 * u, MUSTARD, align="left", container=lbx, tag="labcap")
        cv.text(lb_name, lbx[0] + 24 * u, lbx[1] + 24 * u + lb_cap.h, lbx[2] - lbx[0] - 48 * u, CREAM, align="left", container=lbx, tag="labname")
    note = spec.get("note") or spec.get("tagline") or ""
    nh = 170 * u if note else 0
    vb = (x0, y0 + lab_h + 18 * u, x1, y1 - nh - (24 * u if note else 0))
    if vb[3] - vb[1] > 160 * u:
        polaroid(cv, spec.get("key") or "bundle", vb, angle=-2.2)
    if note:
        note_card(cv, (x0 + 10 * u, y1 - nh, x1 - 6 * u, y1), note)


def trim(text, n):
    """Shorten at a word boundary (never mid-word), with an ellipsis when something was cut."""
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(t) <= n:
        return t
    cut = t[:n + 1].rsplit(" ", 1)[0].rstrip(",;:-–(")
    return cut + "…"


def _norm_steps(spec):
    out = []
    for st in (spec.get("steps") or [])[:5]:
        if isinstance(st, dict):
            out.append({"title": trim(st.get("title", ""), 60), "text": trim(st.get("text", ""), 140), "icon": st.get("icon")})
        elif clean(st):
            out.append({"title": trim(st, 80), "text": ""})
    return out or [{"title": spec.get("title", ""), "text": spec.get("subtitle", "")}]


# ---------------------------------------------------------------- landscape and square
def _landscape(cv, spec):
    d, u, W, H = cv.d, cv.u, cv.W, cv.H
    key = spec.get("key") or "bundle"
    inset = 16 * u
    cv.safe = (inset + 4 * u, inset + 4 * u, W - inset - 4 * u, H - inset - 4 * u)
    border(cv, inset)
    fy = footer(cv, inset, 62 * u)
    lx0, lx1 = inset + 64 * u, W * 0.545
    series, topic = spec.get("series"), spec.get("topic")
    if not series:
        series, topic = SERIES.get(key, (spec.get("label") or "RBK TOOLKIT", ""))
    bh = 62 * u
    bottom, _ = banner(cv, (lx0 + lx1) / 2, 44 * u, lx1 - lx0 - 70 * u, series, topic, bh)
    avail = fy - 24 * u - (bottom + 22 * u)
    sub = spec.get("subtitle")
    acc = spec.get("accent")
    for k in range(10):
        tmax = 96 * u * (1 - k * 0.06)
        title = fit(d, spec.get("title", ""), "title", lx1 - lx0, tmax, 46 * u, 3, lh=1.03, balance=True)
        ac = fit(d, acc, "title2", lx1 - lx0, min(72 * u, title.px * .85), 34 * u, 1) if acc else None
        sb = fit(d, sub, "semi", lx1 - lx0, 30 * u, 22 * u, 2, lh=1.2, balance=True) if sub else None
        total = title.h + (ac.h + 6 * u if ac else 0) + (sb.h + 18 * u if sb else 0)
        if total <= avail:
            break
    y = bottom + 22 * u + (avail - total) / 2
    cv.text(title, lx0, y, lx1 - lx0, NAVY, tag="title")
    y += title.h + 6 * u
    if ac:
        cv.text(ac, lx0, y, lx1 - lx0, CORAL, tag="accent")
        y += ac.h
    if sb:
        y += 18 * u
        cv.text(sb, lx0, y, lx1 - lx0, INK, tag="subtitle")
    rx0, rx1 = W * 0.575, W - inset - 40 * u
    vb = (rx0, 50 * u, rx1, fy - 26 * u)
    used = polaroid(cv, key, vb, angle=2.0)
    br = 64 * u
    bx, byy = min(used[2] - 10 * u, W - inset - br - 14 * u), max(used[1] + 30 * u, inset + br + 14 * u)
    badge(cv, bx, byy, br, spec.get("badge") or ["Excel", "Template"], CORAL if spec.get("badge_coral") else TEAL)


def _square(cv, spec):
    d, u, W, H = cv.d, cv.u, cv.W, cv.H
    key = spec.get("key") or "bundle"
    inset = 20 * u
    cv.safe = (inset + 5 * u, inset + 5 * u, W - inset - 5 * u, H - inset - 5 * u)
    border(cv, inset)
    fy = footer(cv, inset, 66 * u)
    series, topic = spec.get("series"), spec.get("topic")
    if not series:
        series, topic = SERIES.get(key, (spec.get("label") or "RBK TOOLKIT", ""))
    br = 70 * u
    badge_box = badge(cv, W - inset - br - 28 * u, inset + br + 30 * u, br, spec.get("badge") or ["Excel", "Template"])
    left, right = inset + 70 * u, badge_box[0] - 16 * u
    bottom, _ = banner(cv, (left + right) / 2, 56 * u, right - left - 70 * u, series, topic, 66 * u)
    y = max(bottom + 26 * u, badge_box[3] + 2 * u)
    title = fit(d, spec.get("title", ""), "title", W - 2 * 90 * u, 92 * u, 52 * u, 2, lh=1.02, balance=True)
    cv.text(title, 90 * u, y, W - 180 * u, NAVY, tag="title")
    y += title.h + 4 * u
    if spec.get("accent"):
        ac = fit(d, spec["accent"], "title2", W - 180 * u, min(66 * u, title.px * .8), 36 * u, 1)
        cv.text(ac, 90 * u, y, W - 180 * u, CORAL, tag="accent")
        y += ac.h
    polaroid(cv, key, (90 * u, y + 20 * u, W - 90 * u, fy - 24 * u), angle=-1.6)


def poster(spec, out, size=(1000, 1500), strict=True):
    W, H = size
    cv = Canvas(W, H, seed=hash(str(spec.get("title"))) & 0xFFFF)
    paper(cv)
    if W > H * 1.3:
        _landscape(cv, spec)
    elif abs(W - H) < 60:
        _square(cv, spec)
    else:
        _portrait(cv, spec)
    return cv.save(out, strict=strict)


def safe_poster(spec, out, size=(1000, 1500)):
    """Render; if the QA check fails, retry with simpler content; never publish a broken image."""
    tries = [spec,
             dict(spec, note="", subtitle=(spec.get("subtitle") or "")[:80]),
             dict(spec, note="", subtitle="", tagline="", steps=_norm_steps(spec)[:3], visual=False if spec.get("type") != "showcase" else True),
             {"key": spec.get("key"), "type": "showcase", "title": spec.get("title", ""), "badge": spec.get("badge"),
              "series": spec.get("series"), "topic": spec.get("topic"), "steps": [s.get("title", "") for s in _norm_steps(spec)][:3]}]
    last = None
    for t in tries:
        try:
            poster(t, out, size, strict=True)
            return True
        except LayoutError as e:
            last = e
    raise LayoutError(f"could not lay out cleanly: {last}")
