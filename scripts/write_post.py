#!/usr/bin/env python3
"""Write one new blog post with Claude Code (`claude -p`), draw its Pinterest image, save it to content/.

Needs the CLAUDE_CODE_OAUTH_TOKEN secret in the environment. Skips quietly if a post for today exists.
"""
import datetime as dt, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "content", "posts")
IMG = os.path.join(ROOT, "content", "img")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from visuals import pin  # noqa: E402

import catalog  # noqa: E402

# every product in the shop catalogue (new Gumroad/Payhip listings are added by sync_shop.py), plus the GIS service
CATALOG = [p for p in catalog.load() if p.get("site", True)]
PRODUCTS = {p["key"]: (p.get("name") or p["title"], catalog.shop_url(p)) for p in CATALOG}
PRODUCTS["gis"] = ("GIS mapping and spatial analysis services", "/gis/")


def launch_note():
    """New products get articles first: the writer is asked to cover one that has no article yet."""
    covered = set()
    for f in os.listdir(POSTS):
        m = re.search(r"^product:\s*(.+)$", open(os.path.join(POSTS, f), encoding="utf-8").read(), re.M)
        if m:
            covered.add(m.group(1).strip())
    new = [p for p in CATALOG if catalog.is_launch(p) and catalog.shop_url(p) not in covered]
    if not new:
        return ""
    lines = "\n".join(f"- {p['key']}: {p['title']} | {p['description']} | idea: {p.get('topic', '')}" for p in new)
    return ("\n\nNEW PRODUCTS just launched in the shop with no article yet. Write today's article for one of these "
            "(a real search-intent topic the product helps with), unless the strategy note says otherwise:\n" + lines)


def existing_titles():
    out = []
    for f in sorted(os.listdir(POSTS)):
        m = re.search(r"^title:\s*(.+)$", open(os.path.join(POSTS, f), encoding="utf-8").read(), re.M)
        if m:
            out.append(m.group(1).strip())
    return out



def strategy_note():
    p = os.path.join(ROOT, "strategy_public.md")
    if not os.path.exists(p):
        return ""
    s = open(p, encoding="utf-8").read().strip()[:2500]
    return "\n\nCurrent content strategy from the daily analytics review (follow it where it fits, never invent numbers):\n" + s if s else ""

def main():
    today = dt.date.today().isoformat()
    if not os.environ.get("FORCE_POST") and any(f.startswith(today) for f in os.listdir(POSTS)):
        print("post for today already exists")
        return
    prompt = f"""You write the daily article for the blog of Rasool Bux Khoso, an ESG, QHSE and project-planning consultant.

About the author:
{open(os.path.join(ROOT, 'author.md'), encoding='utf-8').read()}

Topic pool (topic | product key):
{open(os.path.join(ROOT, 'topics.md'), encoding='utf-8').read()}

All product keys you can link (key: name): {json.dumps({k: v[0] for k, v in PRODUCTS.items()}, ensure_ascii=False)}

Titles already published (do NOT repeat or closely duplicate):
{json.dumps(existing_titles(), ensure_ascii=False)}

Published slugs (for internal links): {json.dumps(sorted(f[11:-3] for f in os.listdir(POSTS) if f.endswith(".md")))}

Write ONE new practical article (650-900 words, English, plain and concrete, for small and mid-size companies and project teams).
Pick an unused topic from the pool, or a close new variation fitting one of the product keys.
Rules: factual and careful; no invented statistics, quotes, client stories or legal claims; name real standards correctly;
use '## ' headings, short paragraphs, '- ' lists and **bold** sparingly; no H1; end with a short paragraph on how the matching template helps (no price).
This article is the destination that LinkedIn posts, pins and Shorts tease towards with a partial answer, so it
must answer fully and never withhold: the complete checklist, the full worked example and every step a social
post promised the reader would find here. Where the topic matches a buyer, link once to that persona checklist
page (supplier ESG questionnaire: /supplier-esg-questionnaire/; CBAM importer: /cbam-importer/; contractor
HSE/P6: /contractor-hse-p6/; ISO audit-ready: /iso-audit-ready/).
SEO (the site must rank on Google, so write for search intent, not for search engines):
- Choose ONE main long-tail keyword people actually search (check it with a quick web search: look at what ranks and
  what "People also ask"), put it naturally in the title (max 60 chars), the slug, the first 100 words and one heading.
- Answer the searcher's question in the first paragraph, then go deeper than the pages that currently rank: a worked
  example, a checklist, the common mistakes.
- Add a '## Frequently asked questions' section with 3 short Q&As taken from real searcher questions.
- Link to 1-2 earlier articles where relevant using markdown links to /blog/<slug>/ (slugs: see the published list),
  and once to the matching template page /templates/ (no price).

Return ONLY a JSON object, no code fence:
{{"title": "...", "slug": "lowercase-words-with-hyphens", "description": "one sentence, max 160 chars",
"hook": "a short expert line shown above the title on the article images (max 44 chars): a sharp insight or stake, not clickbait, not a question",
"product": "<product key>", "body": "markdown body"}}"""
    prompt += launch_note() + strategy_note()
    res = subprocess.run(["claude", "-p", prompt, "--output-format", "text", "--allowedTools", "WebSearch,WebFetch"], capture_output=True, text=True, timeout=1200)
    if res.returncode != 0:
        sys.exit("claude failed: " + res.stderr[-2000:])
    txt = res.stdout.strip()
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        sys.exit("no JSON in reply: " + txt[:500])
    post = json.loads(m.group(0))
    slug = re.sub(r"[^a-z0-9-]+", "-", post["slug"].lower()).strip("-")[:70]
    key = post.get("product") if post.get("product") in PRODUCTS else "bundle"
    pname, purl = PRODUCTS[key]
    img = f"pin_{slug}.jpg"
    hook = re.sub(r"\s+", " ", str(post.get("hook", ""))).strip()[:60]
    hero = f"hero_{slug}.jpg"
    from pinkit import article_pin, hero_image
    article_pin(post["title"], key, os.path.join(IMG, img), post["body"], hook=hook)
    hero_image(post["title"], key, os.path.join(IMG, hero), hook=hook)
    fm = (f"---\ntitle: {post['title'].strip()}\nslug: {slug}\ndate: {today}\n"
          f"description: {post['description'].strip()}\nhook: {hook}\nimage: {img}\nhero: {hero}\nproduct: {purl}\nproduct_name: {pname}\n---\n")
    with open(os.path.join(POSTS, f"{today}-{slug}.md"), "w", encoding="utf-8") as f:
        f.write(fm + post["body"].strip() + "\n")
    print("wrote", slug)


if __name__ == "__main__":
    main()
