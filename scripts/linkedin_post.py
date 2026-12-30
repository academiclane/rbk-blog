#!/usr/bin/env python3
"""Post to Rasool's personal LinkedIn profile 1-2 times a day at varying times.

The workflow runs at three daily slots (SLOT=0,1,2). For each date a seeded random plan picks
1 or 2 of those slots, so the number and timing of posts vary day to day.

Content: Claude writes a short professional post that teases rather than explains: it shares the newest
blog article not yet posted (partial answer in the post, full guide behind the tagged link), a new
template spotlight, or, only when no unshared article exists, a standalone practical tip.

Needs secrets: LINKEDIN_TOKEN (member token with w_member_social, openid, profile),
CLAUDE_CODE_OAUTH_TOKEN. Optional LINKEDIN_PERSON_URN (urn:li:person:xxxx).
Without LINKEDIN_TOKEN it exits quietly, so the workflow can exist before LinkedIn is connected.
"""
import datetime as dt, json, os, random, re, subprocess, sys, urllib.parse, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalog  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "content", "posts")
IMG = os.path.join(ROOT, "content", "img")
LOG = os.path.join(ROOT, "data", "linkedin_log.json")
BASE = "https://rasoolbuxkhoso.com"
TOKEN = os.environ.get("LINKEDIN_TOKEN", "").strip()


def _versions():
    """Recent LinkedIn API versions, newest first (YYYYMM). LinkedIn keeps roughly the last 12 active."""
    if os.environ.get("LINKEDIN_VERSION"):
        return [os.environ["LINKEDIN_VERSION"]]
    d = dt.date.today().replace(day=1)
    out = []
    for _ in range(12):
        d = (d - dt.timedelta(days=1)).replace(day=1)
        out.append(d.strftime("%Y%m"))
    return out


VERSIONS = _versions()
VERSION = VERSIONS[0]


def api(method, url, body=None, headers=None, raw=None):
    """Call the API; if LinkedIn says the version is retired or not yet active, try the next older one."""
    global VERSION
    while True:
        st, js, hd = _api(method, url, body, headers, raw)
        if st == 426 and "VERSION" in str(js) and VERSION in VERSIONS and VERSIONS.index(VERSION) + 1 < len(VERSIONS):
            VERSION = VERSIONS[VERSIONS.index(VERSION) + 1]
            print("trying LinkedIn API version", VERSION)
            continue
        return st, js, hd


def _api(method, url, body=None, headers=None, raw=None):
    h = {"Authorization": f"Bearer {TOKEN}", "X-Restli-Protocol-Version": "2.0.0", "LinkedIn-Version": VERSION}
    h.update(headers or {})
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    if body is not None:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode() or "{}"
            return r.status, (json.loads(txt) if txt.strip().startswith("{") else {}), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:800]}, {}


def person_urn():
    if os.environ.get("LINKEDIN_PERSON_URN"):
        return os.environ["LINKEDIN_PERSON_URN"].strip()
    st, js, _ = api("GET", "https://api.linkedin.com/v2/userinfo")
    if st != 200 or "sub" not in js:
        sys.exit(f"cannot read member id (status {st}): {js}")
    return f"urn:li:person:{js['sub']}"


def plan_for(day):
    rnd = random.Random(f"rbk-{day}")
    n = 2 if rnd.random() < 0.45 else 1
    return sorted(rnd.sample([0, 1, 2], n))


def load_log():
    try:
        return json.load(open(LOG))
    except Exception:
        return {"shared_slugs": [], "posts": []}


def latest_unshared(log):
    items = []
    for f in sorted(os.listdir(POSTS), reverse=True):
        s = open(os.path.join(POSTS, f), encoding="utf-8").read()
        g = lambda k: (re.search(rf"^{k}:\s*(.+)$", s, re.M) or [None, ""])[1].strip()
        if g("slug") and g("slug") not in log["shared_slugs"]:
            items.append({"slug": g("slug"), "title": g("title"), "description": g("description"),
                          "image": g("image"), "product": g("product"), "body": s.split("---", 2)[-1][:3500]})
    return items[0] if items else None


def strategy_note():
    p = os.path.join(ROOT, "strategy_public.md")
    if not os.path.exists(p):
        return ""
    s = open(p, encoding="utf-8").read().strip()[:2500]
    return "\n\nCurrent content strategy from the daily analytics review (follow it where it fits, never invent numbers):\n" + s if s else ""


def claude(prompt):
    prompt += strategy_note()
    r = subprocess.run(["claude", "-p", prompt, "--output-format", "text"], capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        sys.exit("claude failed: " + r.stderr[-1500:])
    return r.stdout.strip()


def write_post(article, recent):
    about = open(os.path.join(ROOT, "author.md"), encoding="utf-8").read()
    rules = """Rules: first person, professional and warm, no hype, no emojis except at most one, no invented statistics,
clients, results or quotes; 90-170 words; first line is a short hook naming the buyer and the deadline or approval
at stake; short paragraphs; end with 3 relevant hashtags on the last line (never more than 3). Do not start with
'I'm excited'. Tease, do not explain: give a partial answer only (two of the checks, one worked step, or one
mistake and its fix) and never the complete method, checklist or worked example; the reader must open the linked
page for the rest, and what you withhold must really be on that page. No clickbait, false urgency or invented
numbers. LinkedIn platform rules: no engagement bait (never ask people to like, comment a keyword, tag or share),
no tagging of people, no URLs in your text, no misleading claims, no prices. Return only the post text."""
    recent_txt = "\n---\n".join(recent[-5:])
    if article:
        return claude(f"""You write LinkedIn posts for this professional:\n{about}\n
Write a post that teases this article: name who it is for and what is at stake, give two of its checks or one
worked step from it, then one line naming what the full guide adds (the remaining checks, the complete worked
example or the FAQ). Do not summarise the whole article. End the text (before the hashtags) with one genuine
practitioner question, then one short line such as "The full guide, with the remaining checks:" - the link is
added on the next line automatically (never write a URL).
Article title: {article['title']}\nArticle summary: {article['description']}\nArticle text:\n{article['body']}\n
Recent posts (do not repeat their hooks or angles):\n{recent_txt}\n{rules}""")
    topics = open(os.path.join(ROOT, "topics.md"), encoding="utf-8").read()
    return claude(f"""You write LinkedIn posts for this professional:\n{about}\n
Write a standalone practical tip post on ONE topic from this list (pick one not covered recently):\n{topics}\n
No links, so tease towards a follow instead: give two checks or one worked step only, name what a full checklist for this topic would also cover, and end with one genuine practitioner question and a short line such as 'Follow for one practical check like this every day.' Recent posts (avoid repeating):\n{recent_txt}\n{rules}""")




def next_spotlight(log):
    """A product added to the shop in the last 3 weeks that has not had its LinkedIn spotlight yet."""
    done = set(log.get("spotlighted", []))
    for p in catalog.launches():
        if p.get("linkedin", True) and p.get("site", True) and p["key"] not in done:
            return p
    return None


def add_link(text, url):
    """Put the link on its own line just above the hashtag line. (This LinkedIn app may not comment on posts, so the
    link cannot go in a first comment: LinkedIn answers 403 for socialActions.)"""
    lines = text.rstrip().split("\n")
    if lines and lines[-1].lstrip().startswith("#"):
        return "\n".join(lines[:-1]).rstrip() + "\n" + url + "\n\n" + lines[-1]
    return text.rstrip() + "\n" + url


def little(text):
    """LinkedIn 'little text': reserved characters must be escaped or the post can be cut short. Hashtags stay."""
    return re.sub(r"([\\|{}@\[\]()<>*_~])", r"\\\1", text)


def write_spotlight(p, recent):
    about = open(os.path.join(ROOT, "author.md"), encoding="utf-8").read()
    details = re.sub("<[^>]+>", " ", p["body_html"])[:1500]
    recent_txt = "\n---\n".join(recent[-5:])
    return claude(f"""You write LinkedIn posts for this professional:\n{about}\n
He has just released a new Excel template. Write a post that teases, not explains: open with the real problem
practitioners face (a sharp, specific insight a senior practitioner would know), give two of the checks or one
worked step in short lines, then one or two sentences naming what the template does with the rest (the complete
checklist, the calculations, the register). Never list everything it contains. End (before the hashtags) with
one genuine practitioner question, then a short line such as "See the full checklist in the template:" - the
link is added on the next line automatically (never write a URL yourself). No price, no discount, no hard sell,
no clickbait or invented numbers.
Template: {p['title']}\nWhat it does: {p['description']}\nDetails (only use these facts): {details}\n
Recent posts (do not repeat their hooks or angles):\n{recent_txt}\n
Rules: first person, professional and warm, no hype, no emojis except at most one, no invented statistics or client
stories, 120-220 words, short paragraphs, end with 3 relevant hashtags on the last line (never more than 3).
LinkedIn platform rules: no engagement bait, no tagging, no misleading claims, no prices.
Return only the post text.""")


def make_visual(text, article):
    """Ask Claude for an infographic spec that shows what the post says, then draw it (scripts/postcard.py)."""
    import postcard
    key = None
    if article:
        key = catalog.key_for_url(article.get("product", ""), default=None)
    raw = claude(f"""Turn this LinkedIn post into ONE infographic that shows its core idea visually.
Post:\n{text}\n
The design is fixed (cream paper, navy ribbon banner, big rounded navy headline, coral accent line, numbered cards with
icons, navy footer). Write SHORT, clear text that reads on a phone, in an expert and friendly tone.
Return ONLY JSON: {{"type": one of steps|checklist|points|formula|compare,
"title": headline 3-7 words, max 42 chars (same idea as the post, not its first line),
"accent": short coloured second line max 24 chars (e.g. "Step by Step", "4 Checks", "Mistake vs Fix"),
"subtitle": one sentence max 95 chars,
"steps": for steps/checklist/points: 3 objects {{"title": max 22 chars, "text": max 62 chars}}: the first two are the checks named in the post, the last is the open loop (title "Full list" or "The rest", text naming where the remaining checks live, e.g. "Remaining checks in the guide"), never the complete set,
"formula": for formula only (when the post has a real calculation): {{"terms": [3 terms max 16 chars], "ops": ["-" or "+" or "x", "="],
  "example": max 30 chars, "columns": [3 x {{"caption": max 32 chars, "lines": [["label max 14", "value max 8"], ...max 3], "result": max 10 chars}}]}},
"left"/"right": for compare only: {{"label": max 18 chars, "items": [3 lines max 44 chars]}},
"note": one expert takeaway, handwritten style, max 60 chars, or "",
"tagline": max 32 chars, e.g. "Check it before you submit.",
"key": the topic area, one of ghg (carbon/GHG), vsme (ESG reporting/CSRD), dcma (P6/scheduling), hse (safety), iso (ISO 14001/45001), gis (GIS/mapping), cbam, dma, evm, hira, bundle (other)}}
Use only facts and numbers that are in the post. The visual teases like the post: it must not complete the checklist or method. No prices.""")
    try:
        spec = json.loads(re.search(r"\{.*\}", raw, re.S).group(0), strict=False)
    except Exception as e:
        print("visual spec failed:", e)
        return None
    if key:
        spec["key"] = key
    out = "/tmp/li_visual.jpg"
    try:
        postcard.render(spec, out)
    except Exception as e:
        print("visual render failed:", e)
        return None
    parts = [spec.get("title", "")]
    if spec.get("type") in ("comparison", "mistake_fix", "compare"):
        for side in ("left", "right"):
            sd = spec.get(side) or {}
            parts.append(f"{sd.get('label', '')}: " + "; ".join(map(str, sd.get("items", []))))
    else:
        parts.append("; ".join((s.get("title", "") if isinstance(s, dict) else str(s)) for s in (spec.get("steps") or spec.get("items") or [])))
    if spec.get("note"):
        parts.append(str(spec["note"]))
    alt = ("Infographic by Rasool Bux Khoso. " + ". ".join(p for p in parts if p))[:300]
    return out, spec.get("title", ""), alt


def upload_image(urn, path):
    st, js, _ = api("POST", "https://api.linkedin.com/rest/images?action=initializeUpload",
                    {"initializeUploadRequest": {"owner": urn}})
    if st != 200:
        print("image init failed", st, js)
        return None
    up = js["value"]["uploadUrl"]
    img = js["value"]["image"]
    data = open(path, "rb").read()
    req = urllib.request.Request(up, data=data, method="PUT",
                                 headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "image/jpeg"})
    try:
        urllib.request.urlopen(req, timeout=120)
    except urllib.error.HTTPError as e:
        print("image upload failed", e.code)
        return None
    return img


def main():
    if not TOKEN:
        print("LINKEDIN_TOKEN not set; LinkedIn posting is waiting to be connected.")
        return
    today = dt.date.today().isoformat()
    slot = int(os.environ.get("SLOT", "0"))
    force = os.environ.get("FORCE") == "1"
    if not force and slot not in plan_for(today):
        print(f"slot {slot} not planned today ({plan_for(today)})")
        return
    log = load_log()
    if not force and any(p["date"] == today and p["slot"] == slot for p in log["posts"]):
        print("already posted in this slot")
        return
    urn = person_urn()
    rnd = random.Random(f"{today}-{slot}")
    # a newly launched product gets one spotlight post (at most one spotlight a day), otherwise article or tip
    spot = next_spotlight(log)
    if spot and any(p["date"] == today and p.get("spotlight") for p in log["posts"]):
        spot = None
    if spot:
        article = None
        text = write_spotlight(spot, [p["text"] for p in log["posts"]])
    else:
        # tease direction: an unshared article always wins, so the post can send readers to the full guide;
        # the linkless tip is only the fallback when nothing is left to share
        article = latest_unshared(log)
        text = write_post(article, [p["text"] for p in log["posts"]])
    utm_content = spot["key"] if spot else article["slug"] if article else ""
    link = (f"{BASE}/templates/{spot['slug']}/?utm_source=linkedin&utm_medium=post&utm_content={utm_content}" if spot else
            f"{BASE}/blog/{article['slug']}/?utm_source=linkedin&utm_medium=post&utm_content={utm_content}" if article else "")
    if link:
        text = add_link(text, link)
    body = {"author": urn, "commentary": little(text), "visibility": "PUBLIC",
            "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [], "thirdPartyDistributionChannels": []},
            "lifecycleState": "PUBLISHED", "isReshareDisabledByAuthor": False}
    vis = make_visual(text, article or ({"product": catalog.shop_url(spot)} if spot else None))
    if vis:
        img = upload_image(urn, vis[0])
        if img:
            body["content"] = {"media": {"id": img, "title": (vis[1] or (article or {}).get("title", ""))[:200],
                                         "altText": vis[2]}}
    elif article and article["image"] and os.path.exists(os.path.join(IMG, article["image"])):
        img = upload_image(urn, os.path.join(IMG, article["image"]))
        if img:
            body["content"] = {"media": {"id": img, "title": article["title"][:200], "altText": article["title"][:300]}}
    st, js, hd = api("POST", "https://api.linkedin.com/rest/posts", body)
    if st not in (200, 201):
        sys.exit(f"post failed ({st}): {js}")
    pid = hd.get("x-restli-id") or hd.get("X-RestLi-Id") or ""
    print("posted", pid)
    log["posts"].append({"date": today, "slot": slot, "id": pid, "slug": article["slug"] if article else None, "text": text,
                         "spotlight": spot["key"] if spot else None,
                         "destination": link.split("?")[0] if link else None,
                         "utm_source": "linkedin" if link else None,
                         "utm_medium": "post" if link else None,
                         "utm_content": utm_content or None})
    if spot:
        log.setdefault("spotlighted", []).append(spot["key"])
    log["posts"] = log["posts"][-60:]
    if article:
        log["shared_slugs"].append(article["slug"])
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    json.dump(log, open(LOG, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
