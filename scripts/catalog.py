"""One place that knows the shop catalogue (content/products.json).

Every agent (blog writer, Pinterest pins, LinkedIn, site build) reads products from here, so a product added
to Gumroad or Payhip and picked up by sync_shop.py is promoted everywhere without code changes.
"""
import datetime as dt, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "content", "products.json")
COVERS = os.path.join(ROOT, "content", "shop_covers")
LAUNCH_DAYS = 21          # a new product gets extra promotion for three weeks

# Pinterest board (RSS feed) for the hand-built products; auto-added products carry their own "board"
STATIC_BOARD = {"ghg": "carbon-esg", "vsme": "carbon-esg", "cbam": "carbon-esg", "dma": "carbon-esg",
                "hse": "hse-iso", "iso": "hse-iso", "hira": "hse-iso",
                "dcma": "planning", "evm": "planning", "bundle": "planning", "sbcc": "business"}
BOARD_NAMES = ["carbon-esg", "hse-iso", "planning", "business"]


def load():
    try:
        return json.load(open(FILE, encoding="utf-8"))
    except Exception:
        return []


def save(products):
    json.dump(products, open(FILE, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def shop_url(p):
    return p.get("payhip") or p.get("gumroad") or ""


def board(p):
    b = p.get("board") or STATIC_BOARD.get(p["key"], "business")
    return b if b in BOARD_NAMES else "business"


def boards(products=None):
    out = {b: [] for b in BOARD_NAMES}
    for p in products if products is not None else load():
        out[board(p)].append(p["key"])
    return out


def url_key_map(products=None):
    """Map every shop id or slug that can appear in a URL (Payhip /b/<id>, Gumroad /l/<slug>) to the product key."""
    m = {}
    for p in products if products is not None else load():
        for u in (p.get("payhip"), p.get("gumroad")):
            if u:
                m[u.rstrip("/").rsplit("/", 1)[-1]] = p["key"]
    return m


def key_for_url(url, products=None, default="bundle"):
    url = url or ""
    for k, v in sorted(url_key_map(products).items(), key=lambda kv: -len(kv[0])):
        if re.search(r"/(?:b|l)/" + re.escape(k) + r"(?:[/?#]|$)", url):
            return v
    return default


def is_launch(p, today=None):
    if not p.get("added"):
        return False
    today = today or dt.date.today()
    try:
        return (today - dt.date.fromisoformat(p["added"])).days < LAUNCH_DAYS
    except ValueError:
        return False


def launches(products=None):
    return [p for p in (products if products is not None else load()) if is_launch(p)]


def cover_path(key):
    f = os.path.join(COVERS, f"{key}.jpg")
    return f if os.path.exists(f) else None
