#!/usr/bin/env python3
"""Build the static blog (rasoolbuxkhoso.com/blog/) and RSS feed from content/posts/*.md.

Post file format:
---
title: ...
slug: ...
date: 2026-12-11
description: one-line summary
image: pin_ghg.png        (file in content/img/, 2:3 ratio works best for Pinterest)
product: https://payhip.com/b/...   (optional call to action)
product_name: GHG Inventory Calculator   (optional)
---
Markdown-ish body: paragraphs, ## headings, - lists, **bold**, [links](url).

  python scripts/blog.py  ->  writes site/blog/** and site/privacy.html
"""
import datetime as dt, email.utils, html, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "content", "posts")
IMG = os.path.join(ROOT, "content", "img")
OUT = os.path.join(ROOT, "site", "blog")
BASE = "https://rasoolbuxkhoso.com"

CSS = """
:root{--deep:#0e4a3f;--acc:#ff5a1f;--ink:#13201c;--mute:#55665f;--bg:#fbfaf7;--line:#e3e8e5}
*{box-sizing:border-box}body{margin:0;font-family:"IBM Plex Sans",system-ui,Arial,sans-serif;color:var(--ink);background:var(--bg);line-height:1.65}
a{color:var(--deep)}header{background:var(--deep);color:#fff}header .in,main,footer .in{max-width:860px;margin:0 auto;padding:0 22px}
header .in{display:flex;align-items:center;justify-content:space-between;min-height:62px;gap:12px}
header a{color:#fff;text-decoration:none;font-weight:600}.brand{display:flex;align-items:center;gap:10px;letter-spacing:.08em}
.logo{width:32px;height:32px;border-radius:8px;background:var(--acc);display:grid;place-items:center;font-weight:800}
nav a{margin-left:18px;opacity:.9;font-weight:500}main{padding:42px 22px 60px}
h1{font-family:"IBM Plex Sans Condensed",Arial,sans-serif;font-size:2.3rem;line-height:1.15;margin:.2em 0 .4em}
h2{font-family:"IBM Plex Sans Condensed",Arial,sans-serif;font-size:1.5rem;margin:1.6em 0 .4em}
.meta{color:var(--mute);font-size:.95rem}.hero{display:grid;grid-template-columns:1fr 220px;gap:28px;align-items:start}
.hero img{width:100%;border-radius:14px;box-shadow:0 20px 40px -24px #0006}
.cta{margin:2.2em 0;padding:22px;border-radius:16px;background:#fff;border:1px solid var(--line)}
.btn{display:inline-block;background:var(--acc);color:#fff;text-decoration:none;font-weight:600;padding:10px 18px;border-radius:999px;margin:6px 8px 0 0}
.btn.b2{background:var(--deep)}.list{display:grid;gap:18px;margin-top:24px}
.card{display:grid;grid-template-columns:110px 1fr;gap:18px;background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px;text-decoration:none;color:inherit}
.card img{width:110px;border-radius:10px}.card h3{margin:.1em 0 .3em;font-size:1.2rem}
footer{border-top:1px solid var(--line);color:var(--mute);font-size:.9rem}footer .in{padding:22px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px}
@media(max-width:700px){.hero{grid-template-columns:1fr}.hero img{max-width:260px}h1{font-size:1.8rem}nav a{margin-left:12px}}
"""

HEAD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:image" content="{img}"><meta property="og:type" content="{ogtype}">
<meta name="p:domain_verify" content="c19b42d1d86015ef30486e3b90425a99"/>
<link rel="alternate" type="application/rss+xml" title="RBK Insights" href="{base}/blog/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Condensed:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>{css}</style></head><body>
<header><div class="in"><a class="brand" href="/"><span class="logo">R</span>RASOOL BUX KHOSO</a>
<nav><a href="/blog/">Insights</a><a href="https://payhip.com/RBKToolkits">Shop</a><a href="/#contact">Contact</a></nav></div></header><main>"""

FOOT = """</main><footer><div class="in"><span>© {year} Rasool Bux Khoso · ESG, QHSE &amp; planning consultant</span>
<span><a href="/">Home</a> · <a href="/blog/">Insights</a> · <a href="/privacy.html">Privacy</a> · <a href="mailto:info@rasoolbuxkhoso.com">info@rasoolbuxkhoso.com</a></span></div></footer><script>(function(){{try{{var q=new URLSearchParams(location.search),H='/_hooks/t.php?e=hit',s=encodeURIComponent(q.get('utm_source')||''),r=encodeURIComponent(document.referrer);new Image().src=H+'&p='+encodeURIComponent(location.pathname)+'&s='+s+'&r='+r;document.addEventListener('click',function(ev){{var a=ev.target.closest&&ev.target.closest('a[href]');if(!a)return;var u;try{{u=new URL(a.href)}}catch(x){{return}}if(u.host!==location.host&&/payhip|gumroad|linkedin|pinterest|calendly/.test(u.host)){{var b=H+'&p='+encodeURIComponent('/out/'+u.host+u.pathname)+'&s='+s+'&r='+r;if(navigator.sendBeacon){{navigator.sendBeacon(b)}}else{{new Image().src=b}}}}else if(a.protocol==='mailto:'){{navigator.sendBeacon&&navigator.sendBeacon(H+'&p=/out/mailto&s='+s+'&r='+r)}}}},true)}}catch(e){{}}}})();</script></body></html>"""


def md(text):
    out, lst = [], False
    def inline(t):
        t = html.escape(t, quote=False)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        t = re.sub(r"\[(.+?)\]\((https?://[^)\s]+|/[^)\s]*)\)", r'<a href="\2">\1</a>', t)
        return t
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.strip().splitlines()
        if all(l.strip().startswith("- ") for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(l.strip()[2:])}</li>" for l in lines) + "</ul>")
        elif lines[0].startswith("## "):
            out.append(f"<h2>{inline(lines[0][3:])}</h2>")
            if lines[1:]:
                out.append(f"<p>{inline(' '.join(lines[1:]))}</p>")
        else:
            out.append(f"<p>{inline(' '.join(l.strip() for l in lines))}</p>")
    return "\n".join(out)


def load():
    posts = []
    for f in sorted(os.listdir(POSTS)):
        if not f.endswith(".md"):
            continue
        raw = open(os.path.join(POSTS, f), encoding="utf-8").read()
        m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
        meta = dict(re.findall(r"^(\w+):\s*(.*)$", m.group(1), re.M))
        meta["body"] = m.group(2)
        meta["dt"] = dt.datetime.strptime(meta["date"].strip(), "%Y-%m-%d")
        posts.append(meta)
    return sorted(posts, key=lambda p: p["dt"], reverse=True)


def build():
    posts = load()
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "img"))
    for f in os.listdir(IMG):
        shutil.copy(os.path.join(IMG, f), os.path.join(OUT, "img", f))
    year = dt.date.today().year
    for p in posts:
        url = f"{BASE}/blog/{p['slug']}/"
        img = f"{BASE}/blog/img/{p['image']}"
        cta = ""
        if p.get("product"):
            cta = (f'<div class="cta"><strong>Want the ready-made tool?</strong> The {html.escape(p.get("product_name", "template"))} '
                   f'does this for you in Excel, with a guide sheet and example entries.<br>'
                   f'<a class="btn" href="{p["product"]}">Get the {html.escape(p.get("product_name", "template"))}</a>'
                   f'<a class="btn b2" href="/#contact">Need it done for you? Free 20-min call</a></div>')
        page = (HEAD.format(title=html.escape(p["title"]), desc=html.escape(p["description"]), url=url, img=img, ogtype="article", base=BASE, css=CSS)
                + f'<article><div class="hero"><div><p class="meta">{p["dt"].strftime("%d %B %Y")} · Rasool Bux Khoso</p>'
                f'<h1>{html.escape(p["title"])}</h1><p class="meta">{html.escape(p["description"])}</p></div>'
                f'<img src="/blog/img/{p["image"]}" alt="{html.escape(p["title"])}"></div>'
                f'{md(p["body"])}{cta}</article>' + FOOT.format(year=year))
        os.makedirs(os.path.join(OUT, p["slug"]), exist_ok=True)
        open(os.path.join(OUT, p["slug"], "index.html"), "w", encoding="utf-8").write(page)
    cards = "".join(
        f'<a class="card" href="/blog/{p["slug"]}/"><img src="/blog/img/{p["image"]}" alt=""><div>'
        f'<p class="meta">{p["dt"].strftime("%d %b %Y")}</p><h3>{html.escape(p["title"])}</h3><p>{html.escape(p["description"])}</p></div></a>'
        for p in posts)
    idx = (HEAD.format(title="Insights — ESG, carbon, HSE and planning | Rasool Bux Khoso",
                       desc="Practical guides on ESG reporting, carbon footprints, HSE, ISO 14001 and project planning, with free tips and ready-made Excel templates.",
                       url=f"{BASE}/blog/", img=f"{BASE}/blog/img/{posts[0]['image']}" if posts else "", ogtype="website", base=BASE, css=CSS)
           + '<h1>Insights</h1><p class="meta">Practical guides on ESG reporting, carbon, HSE, ISO 14001 and project planning.</p>'
           + f'<div class="list">{cards}</div>' + FOOT.format(year=year))
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(idx)
    items = []
    for p in posts[:30]:
        url = f"{BASE}/blog/{p['slug']}/"
        img = f"{BASE}/blog/img/{p['image']}"
        desc = html.escape(f'<img src="{img}" alt="{p["title"]}"/><p>{p["description"]}</p>')
        items.append(f"<item><title>{html.escape(p['title'])}</title><link>{url}</link><guid isPermaLink=\"true\">{url}</guid>"
                     f"<pubDate>{email.utils.format_datetime(p['dt'].replace(hour=8, tzinfo=dt.timezone.utc))}</pubDate>"
                     f"<description>{desc}</description><media:content url=\"{img}\" medium=\"image\" type=\"image/jpeg\"/>"
                     f"<enclosure url=\"{img}\" type=\"image/jpeg\" length=\"0\"/></item>")
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f'<title>RBK Insights</title><link>{BASE}/blog/</link><description>Practical ESG, carbon, HSE and planning guides by Rasool Bux Khoso</description>'
            f'<language>en</language><atom:link href="{BASE}/blog/feed.xml" rel="self" type="application/rss+xml"/>'
            + "".join(items) + "</channel></rss>")
    open(os.path.join(OUT, "feed.xml"), "w", encoding="utf-8").write(feed)
    pv = os.path.join(ROOT, "content", "privacy.md")
    if os.path.exists(pv):
        page = (HEAD.format(title="Privacy policy | Rasool Bux Khoso", desc="How rasoolbuxkhoso.com handles personal data.",
                            url=BASE + "/privacy.html", img="", ogtype="website", base=BASE, css=CSS)
                + "<h1>Privacy policy</h1>" + md(open(pv, encoding="utf-8").read()) + FOOT.format(year=year))
        open(os.path.join(ROOT, "site", "privacy.html"), "w", encoding="utf-8").write(page)
    print(f"built {len(posts)} posts -> {OUT}")


if __name__ == "__main__":
    build()
