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

PRODUCTS = {
    "ghg": ("GHG Inventory Calculator", "https://payhip.com/b/2vCKd"),
    "vsme": ("VSME Sustainability Report Workbook", "https://payhip.com/b/Sp3Fa"),
    "dcma": ("Schedule Health Check (DCMA 14-point)", "https://payhip.com/b/B7fAa"),
    "hse": ("HSE Incident Register & KPI Dashboard", "https://payhip.com/b/S9IRP"),
    "iso": ("ISO 14001 Aspects & Legal Register", "https://payhip.com/b/TYISD"),
    "bundle": ("Compliance & Planning Toolkit (all 5)", "https://payhip.com/b/xLKG4"),
}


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

Titles already published (do NOT repeat or closely duplicate):
{json.dumps(existing_titles(), ensure_ascii=False)}

Write ONE new practical article (650-900 words, English, plain and concrete, for small and mid-size companies and project teams).
Pick an unused topic from the pool, or a close new variation fitting one of the product keys.
Rules: factual and careful; no invented statistics, quotes, client stories or legal claims; name real standards correctly;
use '## ' headings, short paragraphs, '- ' lists and **bold** sparingly; no H1; end with a short paragraph on how the matching template helps (no price).

Return ONLY a JSON object, no code fence:
{{"title": "...", "slug": "lowercase-words-with-hyphens", "description": "one sentence, max 160 chars", "product": "<product key>", "body": "markdown body"}}"""
    prompt += strategy_note()
    res = subprocess.run(["claude", "-p", prompt, "--output-format", "text"], capture_output=True, text=True, timeout=900)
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
    pin(post["title"], key, os.path.join(IMG, img))
    fm = (f"---\ntitle: {post['title'].strip()}\nslug: {slug}\ndate: {today}\n"
          f"description: {post['description'].strip()}\nimage: {img}\nproduct: {purl}\nproduct_name: {pname}\n---\n")
    with open(os.path.join(POSTS, f"{today}-{slug}.md"), "w", encoding="utf-8") as f:
        f.write(fm + post["body"].strip() + "\n")
    print("wrote", slug)


if __name__ == "__main__":
    main()
