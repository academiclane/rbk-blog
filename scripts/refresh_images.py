#!/usr/bin/env python3
"""Redraw the Pinterest image of every post with the current design (scripts/pinkit.py).

Sets each post's `image:` to pin_<slug>.jpg and draws it with the palette of the linked product.
Runs on every build, so design changes apply to all posts.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from pinkit import article_pin  # noqa: E402

KEYS = {"2vCKd": "ghg", "Sp3Fa": "vsme", "B7fAa": "dcma", "S9IRP": "hse", "TYISD": "iso", "xLKG4": "bundle"}
POSTS = os.path.join(ROOT, "content", "posts")
IMG = os.path.join(ROOT, "content", "img")

for f in sorted(os.listdir(POSTS)):
    p = os.path.join(POSTS, f)
    s = open(p, encoding="utf-8").read()
    title = re.search(r"^title:\s*(.+)$", s, re.M).group(1).strip()
    slug = re.search(r"^slug:\s*(.+)$", s, re.M).group(1).strip()
    prod = (re.search(r"^product:\s*(.+)$", s, re.M) or [None, ""])[1]
    key = "gis" if "/gis/" in prod else next((v for k, v in KEYS.items() if k in prod), "bundle")
    img = f"pin_{slug}.jpg"
    article_pin(title, key, os.path.join(IMG, img), s.split("---", 2)[-1])
    s2 = re.sub(r"^image:.*$", f"image: {img}", s, count=1, flags=re.M)
    if s2 != s:
        open(p, "w", encoding="utf-8").write(s2)
    print("drew", img)
