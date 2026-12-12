#!/usr/bin/env python3
"""Daily content review (public repo, runs in GitHub Actions).

Reads which articles and sources bring visitors and shop clicks (cookieless aggregate counts from
rasoolbuxkhoso.com/_hooks/t.php?e=hits) and the LinkedIn post log, then rewrites strategy_public.md
(read by write_post.py and linkedin_post.py) and may add new topic ideas to topics.md.
This repo is public: the files it writes contain guidance only, never numbers, sales or names.
"""
import collections, csv, datetime as dt, glob, json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today()
HITS = "https://rasoolbuxkhoso.com/_hooks/t.php?e=hits&d=" + str(TODAY - dt.timedelta(days=30))


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "rbk-content-review/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def posts():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "content", "posts", "*.md"))):
        head = open(f, encoding="utf-8").read().split("---")[1]
        g = lambda k: (re.search(rf"^{k}:\s*(.+)$", head, re.M) or [None, ""])[1].strip()
        out.append({"slug": g("slug"), "title": g("title"), "date": g("date"), "product": g("product_name")})
    return out


def main():
    notes = []
    per_page, per_source, clicks = collections.Counter(), collections.Counter(), collections.Counter()
    try:
        for r in csv.DictReader(get(HITS).splitlines(), delimiter="\t"):
            n = int(r["views"])
            if r["path"].startswith("/out/"):
                clicks[f"{r['path'][5:]} from {r['source']}"] += n
            else:
                per_page[r["path"]] += n
                per_source[r["source"]] += n
    except Exception as e:
        notes.append(f"visit statistics unavailable: {e}")
    try:
        log = json.load(open(os.path.join(ROOT, "data", "linkedin_log.json"), encoding="utf-8"))
        log = log if isinstance(log, list) else log.get("posts", [])
    except Exception:
        log = []
    ps = posts()
    data = {
        "articles": [{**p, "views_30d": per_page.get(f"/blog/{p['slug']}/", 0)} for p in ps[-30:]],
        "views_by_source_30d": dict(per_source), "homepage_views_30d": per_page.get("/", 0),
        "outbound_clicks_30d": dict(clicks.most_common(15)),
        "linkedin_posts_recent": [{"date": p.get("date"), "kind": p.get("kind"), "slug": p.get("slug"),
                                   "opening": (p.get("text") or "")[:140]} for p in log[-14:]],
        "notes": notes,
    }
    cur = open(os.path.join(ROOT, "strategy_public.md"), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, "strategy_public.md")) else ""
    topics = open(os.path.join(ROOT, "topics.md"), encoding="utf-8").read()

    prompt = f"""You steer the content of a one-person ESG / carbon / HSE / Primavera P6 consultancy (rasoolbuxkhoso.com).
A daily blog article is written automatically and pinned to Pinterest; 1-2 LinkedIn posts go out daily. Goal: consulting
enquiries and Excel template sales. The business compounds: each day, learn from the evidence and adjust a little.
If the data is thin (new site), say what you will test and keep changes small. Today: {TODAY}.

EVIDENCE (last 30 days):
{json.dumps(data, ensure_ascii=False, indent=1)[:9000]}

CURRENT CONTENT STRATEGY:
{cur[:2500]}

TOPIC POOL:
{topics[:4000]}

Return ONLY a JSON object:
"strategy_md": full new strategy_public.md, under 2,000 characters. First line "# Content strategy (updated by the daily review)",
  second line "Updated: {TODAY}". It is published in a PUBLIC repository: write guidance only (themes to double down on,
  formats, hooks, calls to action, which product to point to, what to test next). NO numbers of any kind, no sales, no visitor
  counts, no names of people or companies, no prices.
"new_topics": up to 3 new topic lines in the exact pool format "Topic title | productkey" (productkey one of ghg, vsme, dcma,
  hse, iso, bundle), chosen because the evidence suggests they will perform; [] if none.
"""
    r = subprocess.run(["claude", "-p", prompt, "--output-format", "text"], capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        sys.exit("claude failed: " + r.stderr[-1500:])
    m = re.search(r"\{.*\}", r.stdout, re.S)
    try:
        res = json.loads(m.group(0), strict=False)
        strat = res["strategy_md"].strip()
    except Exception:
        sys.exit("could not parse: " + r.stdout[:1500])
    # public repo: drop any line that leaks figures
    strat = "\n".join(l for l in strat.splitlines()
                      if not re.search(r"\d+\s*(views?|visits?|clicks?|sales?|%|visitors?|impressions?)|[€$£]\s?\d", l, re.I))
    open(os.path.join(ROOT, "strategy_public.md"), "w", encoding="utf-8").write(strat + "\n")

    added = []
    for t in res.get("new_topics") or []:
        t = str(t).strip().lstrip("- ").strip()
        if re.fullmatch(r"[^|\n]{10,140}\|\s*(ghg|vsme|dcma|hse|iso|bundle)", t) and t.split("|")[0].strip().lower() not in topics.lower():
            added.append(t)
    if added:
        with open(os.path.join(ROOT, "topics.md"), "a", encoding="utf-8") as f:
            if "## Added by the daily review" not in topics:
                f.write("\n## Added by the daily review\n")
            for t in added:
                f.write(f"- {t}\n")
    print(strat)
    print("new topics:", added)


if __name__ == "__main__":
    main()
