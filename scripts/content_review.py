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



def gsc_data(days=28):
    """Real Google Search data (Search Console API) when GSC_TOKEN is set by the keyless Google sign-in step."""
    tok = os.environ.get("GSC_TOKEN", "")
    if not tok:
        return {"note": "Search Console not connected"}
    import urllib.parse as up
    site = up.quote("https://rasoolbuxkhoso.com/", safe="")
    end = dt.date.today() - dt.timedelta(days=2)
    start = end - dt.timedelta(days=days)

    def q(dims, limit):
        body = json.dumps({"startDate": str(start), "endDate": str(end), "dimensions": dims, "rowLimit": limit}).encode()
        req = urllib.request.Request(f"https://www.googleapis.com/webmasters/v3/sites/{site}/searchAnalytics/query", data=body,
                                     method="POST", headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode()).get("rows", [])

    try:
        tot = q([], 1)
        out = {"period": f"{start}..{end}",
               "totals": {k: round(tot[0][k], 2) for k in ("clicks", "impressions", "ctr", "position")} if tot else {},
               "top_queries": [{"query": r["keys"][0], "clicks": r["clicks"], "impressions": r["impressions"],
                                "position": round(r["position"], 1)} for r in q(["query"], 40)],
               "pages": [{"page": r["keys"][0].replace("https://rasoolbuxkhoso.com", ""), "clicks": r["clicks"],
                          "impressions": r["impressions"], "position": round(r["position"], 1)} for r in q(["page"], 40)]}
        out["near_page_one"] = [x for x in out["top_queries"] if 8 < x["position"] <= 25][:15]
        return out
    except Exception as e:
        return {"note": f"Search Console query failed: {e}"}


def posts():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "content", "posts", "*.md"))):
        head = open(f, encoding="utf-8").read().split("---")[1]
        g = lambda k: (re.search(rf"^{k}:\s*(.+)$", head, re.M) or [None, ""])[1].strip()
        out.append({"slug": g("slug"), "title": g("title"), "date": g("date"), "product": g("product_name"),
                    "description": g("description"), "file": f})
    return out


def main():
    notes = []
    per_page, per_source, clicks = collections.Counter(), collections.Counter(), collections.Counter()
    search_page = collections.Counter()
    try:
        for r in csv.DictReader(get(HITS).splitlines(), delimiter="\t"):
            n = int(r["views"])
            if r["path"].startswith("/out/"):
                clicks[f"{r['path'][5:]} from {r['source']}"] += n
            else:
                per_page[r["path"]] += n
                per_source[r["source"]] += n
                if r["source"] == "search":
                    search_page[r["path"]] += n
    except Exception as e:
        notes.append(f"visit statistics unavailable: {e}")
    try:
        log = json.load(open(os.path.join(ROOT, "data", "linkedin_log.json"), encoding="utf-8"))
        log = log if isinstance(log, list) else log.get("posts", [])
    except Exception:
        log = []
    ps = posts()
    data = {
        "articles": [{**p, "views_30d": per_page.get(f"/blog/{p['slug']}/", 0),
                      "search_visits_30d": search_page.get(f"/blog/{p['slug']}/", 0),
                      "age_days": (TODAY - dt.date.fromisoformat(p["date"])).days if p["date"] else None} for p in ps[-40:]],
        "template_pages_30d": {k: v for k, v in per_page.items() if k.startswith("/templates/")},
        "views_by_source_30d": dict(per_source), "homepage_views_30d": per_page.get("/", 0),
        "outbound_clicks_30d": dict(clicks.most_common(15)),
        "linkedin_posts_recent": [{"date": p.get("date"), "kind": p.get("kind"), "slug": p.get("slug"),
                                   "opening": (p.get("text") or "")[:140]} for p in log[-14:]],
        "google_search_console": gsc_data(),
        "notes": notes,
    }
    cur = open(os.path.join(ROOT, "strategy_public.md"), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, "strategy_public.md")) else ""
    topics = open(os.path.join(ROOT, "topics.md"), encoding="utf-8").read()

    prompt = f"""You are the SEO and content lead of a one-person ESG / carbon / HSE / Primavera P6 consultancy (rasoolbuxkhoso.com).
A daily blog article is written automatically and pinned to Pinterest; 1-2 LinkedIn posts go out daily. Goal: consulting
enquiries and Excel template sales. The business compounds: each day, learn from the evidence and adjust a little.
If the data is thin (new site), say what you will test and keep changes small. Today: {TODAY}.
Goal: page-one Google rankings for long-tail searches of this niche (ESG/VSME/CSRD for SMEs, Scope 1-3, ISO 14001/45001,
HSE KPIs, Primavera P6/DCMA). Google Search Console data (real queries, impressions, positions) is in the evidence when connected: prioritise queries
ranking on positions 8-25 ("near_page_one") by strengthening or retitling the page that ranks for them, and write new
articles around queries that get impressions but have no dedicated page. Use web search to see what currently ranks and which questions people ask, and pick
topics where a small expert site can win (specific, practical, under-served).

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
  counts, no names of people or companies, no prices. Calls to action must follow platform rules: on LinkedIn never ask
  people to comment a keyword, like, tag or share (engagement bait); the matching template or article link is added on
  its own line automatically, so the CTA is simply to open it or send a message.
"refresh": [] or ONE object {{"slug": "...", "title": "...", "description": "..."}} for an article at least 10 days old that gets
  no search visits: a better title (max 60 chars) and meta description (max 155 chars) matching what people search, based on a
  quick web search of the topic (what ranks, People also ask). Keep the topic; never invent facts.
"new_topics": up to 3 new topic lines in the exact pool format "Topic title | productkey" (productkey one of ghg, vsme, dcma,
  hse, iso, bundle), chosen because the evidence suggests they will perform; [] if none.
"""
    r = subprocess.run(["claude", "-p", prompt, "--output-format", "text", "--allowedTools", "WebSearch,WebFetch"],
                       capture_output=True, text=True, timeout=1200)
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

    for rf in (res.get("refresh") or [])[:1]:
        p = next((p for p in ps if p["slug"] == rf.get("slug")), None)
        nt, nd = str(rf.get("title", "")).strip()[:70], str(rf.get("description", "")).strip()[:160]
        if p and nt and nd and not re.search(r"[€$£]\s?\d", nt + nd):
            raw = open(p["file"], encoding="utf-8").read()
            head, body = raw.split("---", 2)[1], raw.split("---", 2)[2]
            head = re.sub(r"^title:.*$", "title: " + nt.replace("\n", " "), head, flags=re.M)
            head = re.sub(r"^description:.*$", "description: " + nd.replace("\n", " "), head, flags=re.M)
            head = re.sub(r"^updated:.*\n?", "", head, flags=re.M).rstrip("\n") + f"\nupdated: {TODAY}\n"
            open(p["file"], "w", encoding="utf-8").write("---" + head + "---" + body)
            print("refreshed", p["slug"], "->", nt)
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
