#!/usr/bin/env python3
"""Daily content review (public repo, runs in GitHub Actions).

Muse-operated queue consumer: Muse gathers the evidence itself on its own
schedule and commits a dated queue file (queue/content-review/<UTC-date>.json).
This script only validates and applies that queue: it rewrites
strategy_public.md (read by write_post.py and linkedin_post.py), may refresh
one old article's title/description, and may add new topic ideas to topics.md.

No language model is called here and there is no fallback: a missing, stale
or invalid queue fails closed (warning logged, no files changed, exit 0).
This repo is public: queue and outputs contain guidance only, never numbers,
sales, prices or names.
"""
import datetime as dt, glob, hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.datetime.now(dt.timezone.utc).date()
QUEUE_DIR = os.path.join(ROOT, "queue", "content-review")
DRY_RUN = os.environ.get("CONTENT_REVIEW_DRY_RUN") == "1"
PRICE = re.compile(r"[€$£]\s?\d|\b\d+(?:[.,]\d+)?\s*(?:eur|usd|gbp|euros?|dollars?)\b", re.I)
LEAK = re.compile(r"\d+\s*(views?|visits?|clicks?|sales?|%|visitors?|impressions?)|[€$£]\s?\d", re.I)
TOPIC = re.compile(r"[^|\n]{10,140}\|\s*(ghg|vsme|dcma|hse|iso|bundle)")


def fail(msg):
    print(f"::warning::content review queue not applied: {msg}")
    print(f"content review: FAIL CLOSED, no files changed ({msg})")
    return 0


def posts():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "content", "posts", "*.md"))):
        head = open(f, encoding="utf-8").read().split("---")[1]
        g = lambda k: (re.search(rf"^{k}:\s*(.+)$", head, re.M) or [None, ""])[1].strip()
        out.append({"slug": g("slug"), "title": g("title"), "date": g("date"), "product": g("product_name"),
                    "description": g("description"), "file": f})
    return out


def validate(env, ps, topics):
    """Return (payload, errors). Strict: any error means fail closed."""
    errs = []
    if not isinstance(env, dict):
        return None, ["queue is not a JSON object"]
    if env.get("schema_version") != 1:
        errs.append("schema_version must be 1")
    if env.get("valid_for") != str(TODAY):
        errs.append(f"valid_for {env.get('valid_for')!r} != today (UTC) {TODAY}")
    if not isinstance(env.get("idempotency_key"), str) or not env["idempotency_key"].strip():
        errs.append("idempotency_key missing")
    if not isinstance(env.get("created_at"), str) or not env["created_at"].strip():
        errs.append("created_at missing")
    payload = env.get("payload")
    if not isinstance(payload, dict):
        return None, errs + ["payload missing or not an object"]
    for key in ("strategy_md", "refresh", "new_topics"):
        if key not in payload:
            errs.append(f"payload.{key} missing")

    strat = payload.get("strategy_md")
    if not isinstance(strat, str) or not strat.strip():
        errs.append("strategy_md must be a non-empty string")
    else:
        lines = strat.strip().splitlines()
        if len(strat) >= 2000:
            errs.append("strategy_md must be under 2000 characters")
        if not lines or lines[0] != "# Content strategy (updated by the daily review)":
            errs.append("strategy_md first line must be the strategy header")
        if len(lines) < 2 or lines[1] != f"Updated: {TODAY}":
            errs.append(f"strategy_md second line must be 'Updated: {TODAY}'")

    refresh = payload.get("refresh")
    if not isinstance(refresh, list):
        errs.append("refresh must be a list of 0 or 1 objects (not a bare object)")
    elif len(refresh) > 1:
        errs.append("refresh must contain at most 1 object")
    elif refresh:
        rf = refresh[0]
        if not isinstance(rf, dict):
            errs.append("refresh[0] must be an object")
        else:
            slug, title, desc = rf.get("slug"), rf.get("title"), rf.get("description")
            if not all(isinstance(x, str) and x.strip() for x in (slug, title, desc)):
                errs.append("refresh slug/title/description must be non-empty strings")
            else:
                post = next((p for p in ps if p["slug"] == slug), None)
                if post is None:
                    errs.append(f"refresh slug {slug!r} not found in content/posts")
                else:
                    try:
                        age = (TODAY - dt.date.fromisoformat(post["date"])).days
                    except Exception:
                        age = -1
                    if age < 10:
                        errs.append(f"refresh post {slug!r} is under 10 days old")
                if len(title.strip()) > 60:
                    errs.append("refresh title over 60 characters")
                if len(desc.strip()) > 155:
                    errs.append("refresh description over 155 characters")
                if PRICE.search(title + " " + desc):
                    errs.append("refresh title/description contains a price")

    new_topics = payload.get("new_topics")
    if not isinstance(new_topics, list):
        errs.append("new_topics must be a list")
    elif len(new_topics) > 3:
        errs.append("new_topics must contain at most 3 topics")
    else:
        seen = set()
        for t in new_topics:
            if not isinstance(t, str) or not TOPIC.fullmatch(t.strip()):
                errs.append(f"new topic {t!r} does not match 'Topic title | productkey'")
                continue
            name = t.split("|")[0].strip().lower()
            if name in seen:
                errs.append(f"duplicate new topic {t!r}")
            if name in topics.lower():
                errs.append(f"new topic {t!r} already in topics.md")
            seen.add(name)
    return payload, errs


def main():
    queue_path = os.path.join(QUEUE_DIR, f"{TODAY}.json")
    marker_path = os.path.join(QUEUE_DIR, "consumed", f"{TODAY}.json")
    if not os.path.exists(queue_path):
        return fail(f"missing queue file queue/content-review/{TODAY}.json")
    raw = open(queue_path, "rb").read()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        env = json.loads(raw.decode("utf-8"))
    except Exception as e:
        return fail(f"queue is not valid JSON: {e}")

    if os.path.exists(marker_path):
        try:
            marker = json.load(open(marker_path, encoding="utf-8"))
        except Exception:
            marker = {}
        if marker.get("idempotency_key") == env.get("idempotency_key") and marker.get("sha256") == digest:
            print(f"content review: queue for {TODAY} already consumed, no-op")
            return 0
        return fail(f"queue for {TODAY} already consumed with different content")

    ps = posts()
    topics = open(os.path.join(ROOT, "topics.md"), encoding="utf-8").read()
    payload, errs = validate(env, ps, topics)
    if errs:
        return fail("; ".join(errs))

    # Public repo: drop any line that leaks figures (existing filter).
    strat_lines = payload["strategy_md"].strip().splitlines()
    kept = [l for l in strat_lines if not LEAK.search(l)]
    stripped = len(strat_lines) - len(kept)
    strat = "\n".join(kept).strip()
    if not strat.startswith("# Content strategy (updated by the daily review)"):
        return fail("strategy header lost after leak filter")

    refresh = payload["refresh"]
    added = [t.strip() for t in payload["new_topics"]]
    if DRY_RUN:
        print(f"content review DRY RUN: would apply queue {TODAY} "
              f"(leak lines stripped: {stripped}, refresh: {[r['slug'] for r in refresh]}, new topics: {added})")
        print(strat)
        return 0

    open(os.path.join(ROOT, "strategy_public.md"), "w", encoding="utf-8").write(strat + "\n")

    for rf in refresh:
        p = next(p for p in ps if p["slug"] == rf["slug"])
        nt, nd = rf["title"].strip(), rf["description"].strip()
        raw_post = open(p["file"], encoding="utf-8").read()
        head, body = raw_post.split("---", 2)[1], raw_post.split("---", 2)[2]
        head = re.sub(r"^title:.*$", "title: " + nt.replace("\n", " "), head, flags=re.M)
        head = re.sub(r"^description:.*$", "description: " + nd.replace("\n", " "), head, flags=re.M)
        head = re.sub(r"^updated:.*\n?", "", head, flags=re.M).rstrip("\n") + f"\nupdated: {TODAY}\n"
        open(p["file"], "w", encoding="utf-8").write("---" + head + "---" + body)
        print("refreshed", p["slug"], "->", nt)

    if added:
        with open(os.path.join(ROOT, "topics.md"), "a", encoding="utf-8") as f:
            if "## Added by the daily review" not in topics:
                f.write("\n## Added by the daily review\n")
            for t in added:
                f.write(f"- {t}\n")

    os.makedirs(os.path.dirname(marker_path), exist_ok=True)
    marker = {"valid_for": str(TODAY), "idempotency_key": env["idempotency_key"], "sha256": digest,
              "consumed_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    open(marker_path, "w", encoding="utf-8").write(json.dumps(marker, indent=1) + "\n")

    print(f"content review: applied queue {TODAY} (leak lines stripped: {stripped})")
    print(strat)
    print("new topics:", added)
    return 0


if __name__ == "__main__":
    sys.exit(main())
