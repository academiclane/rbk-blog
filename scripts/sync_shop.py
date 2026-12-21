#!/usr/bin/env python3
"""Shop sync agent: finds products that are live on Gumroad or Payhip but not yet in the catalogue, and adds them.

Runs at the start of every daily build (and can be run by hand). For each new listing it:
  1. reads the public product page (title, description, image, price) on Gumroad and/or Payhip,
  2. pairs the same product across both shops (by title),
  3. asks Claude to write the SEO catalogue entry (title, meta description, keywords, page copy, Pinterest board,
     short name, hook) using ONLY facts from the listing,
  4. saves the shop cover image (used as the product visual in pins and site images),
  5. appends the product to content/products.json with "added": today.

From then on every agent promotes it automatically: the site gets a template page, the Pinterest pin factory gives
it a launch boost for 21 days, the blog writer prefers it for upcoming articles and LinkedIn gives it a spotlight post.
Products that do not fit the consulting brand are still promoted on Pinterest but linked straight to the shop and
kept off the website and LinkedIn.
"""
import datetime as dt, difflib, html, io, json, os, re, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import catalog  # noqa: E402

GUMROAD_STORE = os.environ.get("GUMROAD_STORE", "https://rbktoolkits.gumroad.com/")
PAYHIP_STORE = os.environ.get("PAYHIP_STORE", "https://payhip.com/RBKToolkits")
STATE = os.path.join(catalog.ROOT, "content", "shop_sync.json")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "en"}
FOOT = ("<p><em>All templates: licensed for use within the buying organisation. Templates support your work; they are not "
        "legal, audit or professional advice. Need a custom version or the work done for you? info@rasoolbuxkhoso.com</em></p>")
TONES = {"carbon-esg": [(20, 70, 60), (24, 52, 96), (12, 66, 74)], "hse-iso": [(98, 30, 26), (30, 66, 44), (104, 52, 20)],
         "planning": [(56, 30, 80), (78, 54, 20), (30, 50, 78)], "business": [(12, 60, 64), (60, 34, 70), (34, 36, 44)]}


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    data = urllib.request.urlopen(req, timeout=40).read()
    return data if binary else data.decode("utf-8", "replace")


def meta(h, name):
    m = re.search(r'<meta[^>]+(?:property|name)=["\']' + re.escape(name) + r'["\'][^>]*content=["\']([^"\']*)', h, re.I) or \
        re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*(?:property|name)=["\']' + re.escape(name) + r'["\']', h, re.I)
    return html.unescape(m.group(1)).strip() if m else ""


def page_text(h, title):
    h = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", h)
    t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)))
    i = t.find(title[:40]) if title else -1
    return t[max(0, i):max(0, i) + 5000] if i >= 0 else t[:5000]


def listing(url, shop):
    h = get(url)
    title = meta(h, "og:title") or (re.search(r"<title>([^<]+)", h) or [None, ""])[1]
    title = re.sub(r"\s*[-|]\s*(Payhip|Gumroad)\s*$", "", html.unescape(title)).strip()
    return {"shop": shop, "url": url.split("?")[0], "title": title,
            "description": meta(h, "og:description") or meta(h, "description"),
            "image": meta(h, "og:image"), "price": meta(h, "og:price:amount") or meta(h, "product:price:amount"),
            "text": page_text(h, title)}


def store_links():
    """Return (found, errors). An unreadable store or a store page with zero product links is
    an error, never silently the same as "no new products": that silent-empty failure is how
    the CEO review reported an empty Gumroad list while products.json held 12 products
    (2026-12-19/20). Callers must surface errors instead of treating empty as success."""
    found, errors = [], {}
    try:
        h = get(GUMROAD_STORE)
        host = re.escape(GUMROAD_STORE.split("//")[1].strip("/"))
        links = [("gumroad", f"https://{GUMROAD_STORE.split('//')[1].strip('/')}/l/{s}", s)
                 for s in dict.fromkeys(re.findall(r"https://" + host + r"/l/([A-Za-z0-9_-]+)", h))]
        if links:
            found += links
        else:
            errors["gumroad"] = "store page read but no product links found (empty list is not success)"
    except Exception as e:
        errors["gumroad"] = f"store not readable: {e}"
    try:
        h = get(PAYHIP_STORE)
        links = [("payhip", f"https://payhip.com/b/{s}", s)
                 for s in dict.fromkeys(re.findall(r"payhip\.com/b/([A-Za-z0-9]+)", h))]
        if links:
            found += links
        else:
            errors["payhip"] = "store page read but no product links found (empty list is not success)"
    except Exception as e:
        errors["payhip"] = f"store not readable: {e}"
    return found, errors


def norm(t):
    return re.sub(r"[^a-z0-9 ]+", " ", t.lower()).strip()


def pair(items):
    groups = []
    for it in items:
        for g in groups:
            if all(x["shop"] != it["shop"] for x in g) and \
                    difflib.SequenceMatcher(None, norm(g[0]["title"]), norm(it["title"])).ratio() >= 0.72:
                g.append(it)
                break
        else:
            groups.append([it])
    return groups


def write_entry(group, products):
    keys = sorted(p["key"] for p in products)
    src = [{k: it[k] for k in ("shop", "title", "description", "price")} | {"page_text": it["text"][:3500]} for it in group]
    prompt = f"""You are the e-commerce SEO lead for RBK Toolkits, the shop of Rasool Bux Khoso (ESG, QHSE, project planning
and GIS consultant). A new product went live on the shop. Write its catalogue entry for the website and marketing agents.

LISTING (from the live shop page; use ONLY these facts, never invent features, numbers, standards or results):
{json.dumps(src, ensure_ascii=False)}

Existing product keys (yours must be new): {keys}

Return ONLY a JSON object:
{{"key": "2-8 lowercase letters, unique, e.g. a short code for the product",
"slug": "seo-url-slug-with-the-main-search-phrase (max 60 chars)",
"title": "SEO page title with the main keyword people search, max 70 chars",
"name": "short product name for images, max 38 chars",
"label": "2-3 word category label in capitals for images, e.g. CARBON ACCOUNTING",
"hook": "short expert line for the product image, max 44 chars, not a question, no price",
"description": "meta description, max 158 chars, says what it does and for whom",
"keywords": ["4-6 real search phrases"],
"body_html": "product page copy in simple HTML (<p>, <h3>, <ul><li>, <strong>): what it does, who it is for, what is inside, format. Only listing facts. No prices.",
"board": one of "carbon-esg" (carbon, ESG, CSRD, sustainability), "hse-iso" (health and safety, ISO, environment registers), "planning" (project planning, controls, scheduling, construction), "business" (anything else),
"on_brand": true if it fits a professional ESG/QHSE/project-controls/GIS consulting brand (shown on the website and LinkedIn), false otherwise (still promoted on Pinterest, linking straight to the shop),
"topic": "one blog topic people search for that this product helps with (one line)"}}"""
    r = subprocess.run(["claude", "-p", prompt, "--output-format", "text"], capture_output=True, text=True, timeout=600)
    m = re.search(r"\{.*\}", r.stdout or "", re.S)
    try:
        e = json.loads(m.group(0), strict=False)
    except Exception:
        print("catalogue writer failed, using the listing text as is:", (r.stderr or r.stdout or "")[-300:])
        t = group[0]
        words = re.findall(r"[A-Za-z]+", t["title"])
        short = re.split(r"[:(|-]", t["title"])[0].strip()
        e = {"key": "".join(w[0] for w in words[:6]).lower(), "title": t["title"][:70],
             "name": short if len(short) <= 38 else short[:38].rsplit(" ", 1)[0], "description": t["description"][:158],
             "body_html": "<p>" + html.escape(t["description"]) + "</p>", "keywords": [], "board": "business",
             "on_brand": False, "label": "TEMPLATE", "hook": ""}
    key = re.sub(r"[^a-z]", "", str(e.get("key", "")).lower())[:8] or "p"
    base, n = key, 2
    while key in keys or key in catalog.STATIC_BOARD:
        key, n = f"{base}{n}", n + 1
    slug = re.sub(r"[^a-z0-9-]+", "-", str(e.get("slug") or e.get("title", key)).lower()).strip("-")[:60] or key
    while any(p["slug"] == slug for p in products):
        slug += "-x"
    board = e.get("board") if e.get("board") in catalog.BOARD_NAMES else "business"
    tone = TONES[board][len([p for p in products if catalog.board(p) == board]) % 3]
    body = re.sub(r"(?is)<(script|style|iframe)[^>]*>.*?</\1>", "", str(e.get("body_html", "")))
    by = {it["shop"]: it for it in group}
    return {"key": key, "slug": slug, "title": str(e.get("title", ""))[:80], "description": str(e.get("description", ""))[:160],
            "keywords": [str(k) for k in (e.get("keywords") or [])][:6], "body_html": body + FOOT,
            "payhip": by.get("payhip", {}).get("url", ""), "gumroad": by.get("gumroad", {}).get("url", ""),
            "added": str(dt.date.today()), "auto": True, "board": board, "site": bool(e.get("on_brand", True)),
            "linkedin": bool(e.get("on_brand", True)), "name": str(e.get("name", ""))[:40],
            "label": str(e.get("label", "TEMPLATE")).upper()[:28], "hook": str(e.get("hook", ""))[:60],
            "tone": list(tone), "topic": str(e.get("topic", ""))[:160]}, group[0].get("image") or (group[-1].get("image"))


def save_cover(key, url):
    if not url:
        return
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(get(url, binary=True))).convert("RGB")
        os.makedirs(catalog.COVERS, exist_ok=True)
        im.thumbnail((1600, 1600))
        im.save(os.path.join(catalog.COVERS, f"{key}.jpg"), quality=90)
    except Exception as e:
        print("cover not saved:", e)


def main():
    products = catalog.load()
    known = catalog.url_key_map(products)
    state = json.load(open(STATE)) if os.path.exists(STATE) else {"ignored": []}
    links, errors = store_links()
    for shop, msg in sorted(errors.items()):
        print(f"WARNING shop sync: {shop} {msg}")
    if len(errors) == 2:
        # Both shops unreadable/empty: fail loudly, touch nothing. Never report this as
        # "no new products" and never let an empty read look like an empty shop.
        print("ERROR shop sync: neither Gumroad nor Payhip could be read; catalogue left unchanged")
        return 2
    new = [(shop, url, sid) for shop, url, sid in links if sid not in known and sid not in state.get("ignored", [])]
    if not new:
        print("shop sync: no new products" + (" (one shop unreadable, see warning above)" if errors else ""))
        return 0
    items = []
    for shop, url, sid in new:
        try:
            items.append(listing(url, shop))
        except Exception as e:
            print("could not read", url, e)
    # a listing whose twin is already in the catalogue (same title) only fills the missing shop link
    for it in list(items):
        for p in products:
            if difflib.SequenceMatcher(None, norm(p["title"]), norm(it["title"])).ratio() >= 0.8 and not p.get(it["shop"]):
                p[it["shop"]] = it["url"]
                items.remove(it)
                print(f"linked {it['url']} to existing product {p['key']}")
                break
    added = []
    for g in pair(items):
        entry, img = write_entry(g, products)
        products.append(entry)
        save_cover(entry["key"], img)
        added.append(entry["key"])
        print(f"added {entry['key']}: {entry['title']} ({entry['payhip'] or '-'} | {entry['gumroad'] or '-'}) board={entry['board']} site={entry['site']}")
    products.sort(key=lambda p: p["key"] == "bundle")
    catalog.save(products)
    state["last_added"] = {"date": str(dt.date.today()), "keys": added}
    json.dump(state, open(STATE, "w"), indent=1)


if __name__ == "__main__":
    sys.exit(main() or 0)
