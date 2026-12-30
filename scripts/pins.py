#!/usr/bin/env python3
"""Daily Pinterest pin factory (runs in GitHub Actions, no laptop needed).

Each day it makes N pins (ramping up to PINS_TARGET, default 100) as fresh variations of the shop listings.
Every pin shows a REAL screenshot of the template (scripts/pinkit.py) in one of five layouts, with a new
headline, angle, label, checklist points and call to action. Each pin links to its product page on
rasoolbuxkhoso.com/templates/<slug>/ with utm tags, so visits per pin are measured.

Learning: before writing, it reads which products, layouts and pin variants brought visits and shop clicks
(cookieless counts from the site). Products and layouts that work get more pins; every product and layout keeps
a minimum share so new angles keep being tested.

Images are written to content/pins/img (not committed to main). The workflow publishes them on the
'pin-images' branch, and the site installer copies them to /blog/pins/img. content/pins/log.json (committed)
is what blog.py turns into the RSS feeds that Pinterest auto-publishes.
"""
import collections, csv, datetime as dt, json, os, random, re, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pinkit  # noqa: E402
import catalog  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

PRODUCTS = catalog.load()
PDIR = os.path.join(ROOT, "content", "pins")
IMG = os.path.join(PDIR, "img")
LOG = os.path.join(PDIR, "log.json")
TODAY = dt.date.today()
TARGET = int(os.environ.get("PINS_TARGET", "100"))
START, STEP = 40, 30          # short ramp for a new account, then the full daily target (100) every day
LAYOUTS = ["steps", "checklist", "formula", "compare", "showcase"]
LOG_DAYS = 45
US = ZoneInfo("America/New_York")
# When US Pinterest users scroll most (US Eastern time). Pins are released into the RSS feeds in these windows,
# so fresh pins are waiting whenever Pinterest reads the feeds. (start hour, end hour, share of the day's pins)
PEAK = {"weekday": [(6, 8, .08), (12, 14, .12), (14, 16, .15), (20, 23, .55), (23, 24, .10)],
        "weekend": [(9, 11, .20), (14, 16, .15), (20, 23, .55), (23, 24, .10)]}


def release_times(n, day=None):
    """n release moments (UTC, ISO) spread over today's US peak scrolling windows."""
    day = day or TODAY
    wins = PEAK["weekend" if day.weekday() >= 5 else "weekday"]
    counts = [int(n * w) for _, _, w in wins]
    i = 0
    while sum(counts) < n:
        counts[[3, 2, 0, 1][i % 4] if len(wins) == 4 else [3, 2, 1, 4, 0][i % 5]] += 1
        i += 1
    out = []
    for (a, b, _), c in zip(wins, counts):
        for k in range(c):
            t = dt.datetime.combine(day, dt.time(0), US) + dt.timedelta(minutes=a * 60 + (b - a) * 60 * (k + 0.5) / max(c, 1))
            out.append(t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return sorted(out)[:n]


def load_log():
    return json.load(open(LOG, encoding="utf-8")) if os.path.exists(LOG) else []


def todays_count(log):
    days = sorted({l["date"] for l in log if l["date"] < str(TODAY)})
    n = START + STEP * len(days[-30:])
    return min(TARGET, n) if not os.environ.get("PINS_PER_DAY") else int(os.environ["PINS_PER_DAY"])


def performance(log):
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
                    if (p["payhip"] and p["payhip"].endswith(m2.group(2))) or p["gumroad"].endswith(m2.group(2)):
                        clicks[p["key"]] += n
    except Exception as e:
        print("no performance data:", e)
    lay = collections.Counter()
    by_id = {l["id"]: l for l in log}
    for vid, n in var.items():
        if vid in by_id:
            lay[by_id[vid].get("layout", "window")] += n
    return prod, var, clicks, lay


def allocate(n, weights, floor=1):
    keys = list(weights)
    alloc = {k: floor for k in keys}
    rest = max(0, n - floor * len(keys))
    tot = sum(weights.values())
    for k in keys:
        alloc[k] += int(rest * weights[k] / tot)
    order = sorted(keys, key=lambda k: -weights[k])
    i = 0
    while sum(alloc.values()) < n:
        alloc[order[i % len(order)]] += 1
        i += 1
    return alloc


def write_batch(alloc, log, var, batch_no):
    recent = [f"{l['key']}: {l['title']}" for l in log[-300:]]
    best = sorted(((var[l["id"]], f"{l['key']} [{l.get('layout', '?')}]: {l['title']}") for l in log if var.get(l["id"])), reverse=True)[:15]
    prods = [{k: p[k] for k in ("key", "title", "description", "keywords")} | {"details": re.sub("<[^>]+>", " ", p["body_html"])[:700]}
             for p in PRODUCTS if p["key"] in alloc]
    n = sum(alloc.values())
    prompt = f"""You are the Pinterest marketing lead for RBK Toolkits (Excel templates by an ESG, HSE and project-controls consultant).
Write {n} NEW Pinterest pins (batch {batch_no}) as variations of these shop listings. Pins per product: {json.dumps(alloc)}.

PRODUCTS:
{json.dumps(prods, ensure_ascii=False)}

RECENT PIN TITLES (never repeat or closely paraphrase any of these):
{chr(10).join(recent[-150:]) or '(none yet)'}

BEST PERFORMING PINS SO FAR (learn from their angle and wording, do not copy):
{chr(10).join(t for _, t in best) or '(no data yet: test varied angles)'}

Each pin must use a different angle: pain point, outcome, how-to, checklist, mistake to avoid, who it is for, audit or deadline,
comparison, step-by-step, myth vs fact, quick win, simple formula. Titles use words people type into Pinterest and Google.
TEASE, DO NOT EXPLAIN: a pin never shows the complete method. Show two or three checks only (for steps/checklist
layouts the last card is the open loop, e.g. title "Full list", text "Remaining checks on the template page"), or
one worked step of a formula, and say plainly that the complete checklist or template is on the linked page. The
withheld material must really be on that page: no clickbait, false urgency or invented numbers.
DESIGN (fixed brand style: cream paper, navy ribbon banner, big rounded navy headline, coral accent line, numbered
cards with icons): write SHORT text so it reads on a phone. Tone: clear, friendly, expert. Only claim what the product
details say. No prices, discounts, fake numbers or testimonials.
Return ONLY a JSON array of objects:
{{"key": product key,
"type": one of {LAYOUTS}: steps (how-to, 4-5 steps), checklist (4-5 checks), formula (only when the product details
  give a real calculation with true example numbers), compare (mistake vs fix, before vs after), showcase (show the sheet),
"title": headline, 3-7 words, max 42 chars (e.g. "From Import Log to CBAM Cost"),
"accent": short coloured second line, max 24 chars, signalling the partial answer where honest (e.g. "2 of 5 Checks", "First Checks", "Mistake vs Fix"),
"subtitle": one sentence, max 95 chars, saying who it helps and the outcome,
"steps": for steps/checklist/showcase: 3-4 objects {{"title": max 22 chars, "text": max 62 chars}}: two or three real checks, then a final open-loop card pointing to the full list on the linked page (showcase: 2 benefits plus that card, text ""), never the complete set,
"formula": for formula only: {{"terms": [3 terms max 16 chars], "ops": ["-" or "+" or "x", "="], "example": max 30 chars,
  "columns": [3 x {{"caption": max 32 chars, "lines": [["label max 14", "value max 8"], ... max 3], "result": max 10 chars}}]}},
"left"/"right": for compare only: {{"label": max 18 chars, "items": [3 lines max 44 chars]}},
"tagline": max 32 chars (e.g. "Track it. Budget it early."), "note": optional handwritten note max 60 chars or "",
"description": 200-400 characters with 3-5 relevant keywords in natural sentences: who it helps, the checks shown on the pin, then what the complete checklist or template on the linked page adds, ending with a specific call to action to open that page (no hashtag lists),
"alt": image alt text that describes what the pin shows (max 120 chars)}}
Pinterest rules: no misleading or exaggerated claims, no clickbait, no fake urgency, no prices, the pin must match the page it links to."""
    r = subprocess.run(["claude", "-p", prompt, "--output-format", "text"], capture_output=True, text=True, timeout=1200)
    m = re.search(r"\[.*\]", r.stdout or "", re.S)
    if r.returncode != 0 or not m:
        print("pin writer failed: " + (r.stderr or r.stdout)[-800:])
        return []
    try:
        items = json.loads(m.group(0), strict=False)
    except Exception as e:
        print("bad JSON from pin writer:", e)
        return []
    keys = {p["key"] for p in PRODUCTS}
    seen = {l["title"].lower() for l in log}
    out = []
    for it in items:
        t = str(it.get("title", "")).strip()
        if it.get("key") not in keys or not t or t.lower() in seen:
            continue
        if re.search(r"[€$£]\s?\d|\d+\s?%\s?off|discount", t + str(it.get("description", "")), re.I):
            continue
        seen.add(t.lower())
        out.append(it)
    return out


def main():
    os.makedirs(IMG, exist_ok=True)
    log = load_log()
    if any(l["date"] == str(TODAY) for l in log) and not os.environ.get("FORCE_PINS"):
        print("pins already made today")
        return
    n = todays_count(log)
    prod, var, clicks, lay = performance(log)
    # new products (added to Gumroad/Payhip in the last 3 weeks) get a launch boost and a bigger minimum share
    weights = {p["key"]: (1 + prod[p["key"]] + 5 * clicks[p["key"]]) * (4 if catalog.is_launch(p) else 1) for p in PRODUCTS}
    alloc = allocate(n, weights, floor=max(1, n // 25))
    for p in PRODUCTS:
        if catalog.is_launch(p) and alloc[p["key"]] < n // 12:
            top = max(alloc, key=alloc.get)
            give = min(n // 12 - alloc[p["key"]], alloc[top] - 1)
            alloc[top] -= give
            alloc[p["key"]] += give
    launched = [p["key"] for p in PRODUCTS if catalog.is_launch(p)]
    if launched:
        print("launch boost for new products:", launched)
    print(f"making {n} pins; allocation:", alloc)
    # batches of about 25 pins keep the writing quality high
    items, batch, bno = [], {}, 1
    for k, c in alloc.items():
        while c > 0:
            take = min(c, 25 - sum(batch.values()))
            batch[k] = batch.get(k, 0) + take
            c -= take
            if sum(batch.values()) >= 25:
                items += write_batch(batch, log + [{"id": "", "key": i["key"], "title": i["title"]} for i in items], var, bno)
                batch, bno = {}, bno + 1
    if batch:
        items += write_batch(batch, log + [{"id": "", "key": i["key"], "title": i["title"]} for i in items], var, bno)
    if not items:
        sys.exit("no pins written")
    # layout learning: keep every layout in play, favour what drives visits
    lw = {l: 1 + lay[l] for l in LAYOUTS}
    rnd = random.Random(str(TODAY))
    made = 0
    rel = release_times(min(n, len(items)))
    for i, it in enumerate(items[:n]):
        layout = it.get("type") if it.get("type") in LAYOUTS else "steps"     # the writer picks the type that fits the content
        pid = f"{TODAY:%y%m%d}{i:03d}"
        fn = f"{TODAY}-{i:03d}-{it['key']}.jpg"
        try:
            spec = {k: it.get(k) for k in ("key", "title", "accent", "subtitle", "steps", "formula", "left", "right", "tagline", "note")}
            spec["type"] = layout
            pinkit.render(spec, os.path.join(IMG, fn))
        except Exception as e:
            print("render failed:", e)
            continue
        slug = next((q["slug"] for q in PRODUCTS if q["key"] == it["key"]), "")
        log.append({"id": pid, "date": str(TODAY), "key": it["key"], "layout": layout, "title": it["title"][:100],
                    "kicker": str(it.get("accent", ""))[:40], "hook": str(it.get("subtitle", ""))[:100], "description": str(it.get("description", ""))[:480],
                    "alt": str(it.get("alt", ""))[:120], "image": fn, "release": rel[made] if made < len(rel) else rel[-1],
                    "destination": f"/templates/{slug}/" if slug else None,
                    "utm_source": "pinterest", "utm_medium": "pin", "utm_content": pid})
        made += 1
    cutoff = str(TODAY - dt.timedelta(days=LOG_DAYS))
    log = [l for l in log if l["date"] >= cutoff]
    json.dump(log, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"made {made} pins")


if __name__ == "__main__":
    main()
