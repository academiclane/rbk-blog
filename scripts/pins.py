#!/usr/bin/env python3
"""Daily Pinterest pin factory (runs in GitHub Actions, no laptop needed).

Makes PINS_PER_DAY new pins (default 15) as fresh variations of the shop listings: new headline, angle,
kicker, call to action, description and design (dark or light, varied background). Each pin links to the
product page on rasoolbuxkhoso.com/templates/<slug>/ with utm tags, so visits per pin variant are measured.

Learning: before writing, it reads which products and which pin variants brought visits and shop clicks
(cookieless counts from the site) and gives more pins to what works, while every product keeps at least one
pin a day so new angles keep being tested.

Output: content/pins/img/*.jpg and content/pins/log.json. blog.py turns the log into the RSS feeds
/blog/pins/<board>.xml that Pinterest auto-publishes (each feed to its own board).
"""
import collections, csv, datetime as dt, json, os, random, re, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import visuals  # noqa: E402

PRODUCTS = json.load(open(os.path.join(ROOT, "content", "products.json"), encoding="utf-8"))
PDIR = os.path.join(ROOT, "content", "pins")
IMG = os.path.join(PDIR, "img")
LOG = os.path.join(PDIR, "log.json")
N = int(os.environ.get("PINS_PER_DAY", "15"))
TODAY = dt.date.today()
KEEP_DAYS = 30


def load_log():
    return json.load(open(LOG, encoding="utf-8")) if os.path.exists(LOG) else []


def performance():
    """visits per product page and per pin variant over 30 days (source = pinterest preferred)."""
    url = "https://rasoolbuxkhoso.com/_hooks/t.php?e=hits&d=" + str(TODAY - dt.timedelta(days=30))
    prod, var, clicks = collections.Counter(), collections.Counter(), collections.Counter()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "rbk-pins/1.0"})
        rows = csv.DictReader(urllib.request.urlopen(req, timeout=30).read().decode().splitlines(), delimiter="\t")
        slug2key = {p["slug"]: p["key"] for p in PRODUCTS}
        for r in rows:
            n = int(r["views"])
            m = re.match(r"^/templates/([^/]+)/(?:v/([A-Za-z0-9_-]+))?", r["path"])
            if m and m.group(1) in slug2key:
                prod[slug2key[m.group(1)]] += n
                if m.group(2):
                    var[m.group(2)] += n
            m2 = re.match(r"^/out/(payhip\.com|rbktoolkits\.gumroad\.com)(.*)$", r["path"])
            if m2:
                for p in PRODUCTS:
                    if p["payhip"].endswith(m2.group(2)) or p["gumroad"].endswith(m2.group(2)):
                        clicks[p["key"]] += n
    except Exception as e:
        print("no performance data:", e)
    return prod, var, clicks


def allocate(prod, clicks):
    keys = [p["key"] for p in PRODUCTS]
    alloc = {k: 1 for k in keys}  # exploration floor
    rest = N - len(keys)
    score = {k: 1 + prod[k] + 5 * clicks[k] for k in keys}
    tot = sum(score.values())
    for k in keys:
        alloc[k] += int(rest * score[k] / tot)
    k_sorted = sorted(keys, key=lambda k: -score[k])
    i = 0
    while sum(alloc.values()) < N:
        alloc[k_sorted[i % len(k_sorted)]] += 1
        i += 1
    return alloc


def write_variants(alloc, log, var):
    recent = [f"{l['key']}: {l['title']}" for l in log[-120:]]
    best = [f"{l['key']}: {l['title']} -> {var[l['id']]} visits" for l in log if var.get(l["id"])]
    best = sorted(best, key=lambda s: -int(s.rsplit("-> ", 1)[1].split()[0]))[:15]
    prods = [{k: p[k] for k in ("key", "title", "description", "keywords")} | {"details": re.sub("<[^>]+>", " ", p["body_html"])[:700]}
             for p in PRODUCTS]
    prompt = f"""You are the Pinterest marketing lead for RBK Toolkits (Excel templates by an ESG, HSE and project-controls consultant).
Write {N} NEW Pinterest pins as variations of these shop listings. Pins per product: {json.dumps(alloc)}.

PRODUCTS:
{json.dumps(prods, ensure_ascii=False)}

RECENT PIN TITLES (do not repeat or closely paraphrase):
{chr(10).join(recent[-80:]) or '(none yet)'}

BEST PERFORMING PIN TITLES SO FAR (learn from their angle and wording, do not copy):
{chr(10).join(best) or '(no data yet: test varied angles)'}

Rules: each pin a different angle (pain point, outcome, how-to, checklist, mistake to avoid, who it is for, time saved,
audit/deadline, comparison, question). Titles 6-12 words, concrete, searchable keywords people type on Pinterest and Google.
Only claim what the product details say. No prices, no discounts, no fake numbers or testimonials.
Return ONLY a JSON array of objects: {{"key": product key, "title": pin headline (max 70 chars),
"kicker": 1-3 word label in capitals, "cta": call to action max 28 chars (e.g. "See the Excel template"),
"description": 200-400 characters, natural language with 3-5 relevant keywords, ending with a soft call to action,
"alt": short image alt text}}"""
    r = subprocess.run(["claude", "-p", prompt, "--output-format", "text"], capture_output=True, text=True, timeout=900)
    m = re.search(r"\[.*\]", r.stdout or "", re.S)
    if r.returncode != 0 or not m:
        sys.exit("pin writer failed: " + (r.stderr or r.stdout)[-1200:])
    items = json.loads(m.group(0), strict=False)
    keys = {p["key"] for p in PRODUCTS}
    clean = []
    for it in items:
        if it.get("key") in keys and it.get("title"):
            if re.search(r"[€$£]\s?\d|\d+\s?%\s?off|discount", (it.get("title", "") + it.get("description", "")), re.I):
                continue
            clean.append(it)
    return clean[:N]


def main():
    os.makedirs(IMG, exist_ok=True)
    log = load_log()
    if any(l["date"] == str(TODAY) for l in log) and not os.environ.get("FORCE_PINS"):
        print("pins already made today")
        return
    prod, var, clicks = performance()
    alloc = allocate(prod, clicks)
    print("allocation:", alloc)
    items = write_variants(alloc, log, var)
    rnd = random.Random(str(TODAY))
    base = len(log)
    for i, it in enumerate(items):
        pid = f"{TODAY:%y%m%d}{i:02d}"
        fn = f"{TODAY}-{i:02d}-{it['key']}.jpg"
        style = "light" if rnd.random() < 0.45 else "dark"
        visuals.pin(it["title"][:90], it["key"], os.path.join(IMG, fn), kicker=(it.get("kicker") or "")[:24].upper() or None,
                    cta=(it.get("cta") or "See the Excel template")[:30], footer="rasoolbuxkhoso.com/templates",
                    seed=base + i + 17, style=style)
        from PIL import Image
        Image.open(os.path.join(IMG, fn)).save(os.path.join(IMG, fn), "JPEG", quality=80, optimize=True, progressive=True)
        log.append({"id": pid, "date": str(TODAY), "key": it["key"], "title": it["title"][:100], "kicker": it.get("kicker", ""),
                    "description": it.get("description", "")[:480], "alt": it.get("alt", "")[:120], "image": fn, "style": style})
    # keep a month of images in the repo (Pinterest keeps its own copy once the pin is created)
    cutoff = str(TODAY - dt.timedelta(days=KEEP_DAYS))
    for l in log:
        if l["date"] < cutoff and l.get("image") and os.path.exists(os.path.join(IMG, l["image"])):
            os.remove(os.path.join(IMG, l["image"]))
            l["image"] = ""
    json.dump(log, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"made {len(items)} pins")


if __name__ == "__main__":
    main()
