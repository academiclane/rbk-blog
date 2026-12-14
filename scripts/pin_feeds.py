#!/usr/bin/env python3
"""Build the Pinterest RSS feeds (one per board) from content/pins/log.json.

Each pin has a "release" time (UTC) in the US peak scrolling windows (see pins.py). A pin is only listed in its
feed once that time has passed, so new pins appear through the US afternoon and evening instead of all at once.
The hourly pin-release workflow runs this, commits the feeds when they change and installs them on the site.
Pinterest reads the feeds on its own schedule (within 24 hours, oldest first, max 200 pins a day).

Products that are not on the website (catalog "site": false) link straight to their shop page.
Standard library only, so it runs without installing anything.
"""
import datetime as dt, email.utils, html, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import catalog  # noqa: E402

ROOT = catalog.ROOT
BASE = "https://rasoolbuxkhoso.com"
OUT = os.path.join(ROOT, "site", "blog", "pins")
LOG = os.path.join(ROOT, "content", "pins", "log.json")
PIN_IMG_BASE = os.environ.get("PIN_IMG_BASE", BASE + "/blog/pins/img")


def released(pin, now):
    r = pin.get("release")
    if not r:
        return True
    return dt.datetime.strptime(r, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc) <= now


def build(now=None):
    if not os.path.exists(LOG):
        return 0
    now = now or dt.datetime.now(dt.timezone.utc)
    log = json.load(open(LOG, encoding="utf-8"))
    products = catalog.load()
    by_key = {p["key"]: p for p in products}
    os.makedirs(OUT, exist_ok=True)
    # images live on the 'pin-images' branch for today and yesterday only; list only pins whose image is published
    recent = str(dt.date.today() - dt.timedelta(days=1))
    total = 0
    for board, keys in catalog.boards(products).items():
        items = []
        for l in [l for l in log if l["key"] in keys and l.get("image") and l["date"] >= recent and released(l, now)][-150:]:
            p = by_key[l["key"]]
            utm = f"utm_source=pinterest&utm_medium=pin&utm_content={l['id']}"
            if p.get("site", True):
                link = f"{BASE}/templates/{p['slug']}/?{utm}"
            else:
                u = catalog.shop_url(p)
                link = u + ("&" if "?" in u else "?") + utm
            img = f"{PIN_IMG_BASE}/{l['image']}"
            if l.get("release"):
                when = dt.datetime.strptime(l["release"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
            else:
                when = dt.datetime.strptime(l["date"], "%Y-%m-%d").replace(hour=7, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=(int(l["id"][6:]) * 13) % 900)
            desc = html.escape(f'<img src="{img}" alt="{html.escape(l.get("alt") or l["title"])}"/><p>{html.escape(l.get("description") or l["title"])}</p>')
            items.append((when, f"<item><title>{html.escape(l['title'])}</title><link>{html.escape(link)}</link>"
                                f"<guid isPermaLink=\"false\">rbk-pin-{l['id']}</guid>"
                                f"<pubDate>{email.utils.format_datetime(when)}</pubDate><description>{desc}</description>"
                                f"<media:content url=\"{img}\" medium=\"image\" type=\"image/jpeg\"/>"
                                f"<enclosure url=\"{img}\" type=\"image/jpeg\" length=\"0\"/></item>"))
        items.sort(key=lambda x: x[0], reverse=True)
        total += len(items)
        feed = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
                f'<title>RBK Toolkits pins: {board}</title><link>{BASE}/templates/</link><description>Excel templates by Rasool Bux Khoso</description>'
                f'<language>en</language><atom:link href="{BASE}/blog/pins/{board}.xml" rel="self" type="application/rss+xml"/>'
                + "".join(x for _, x in items) + "</channel></rss>")
        open(os.path.join(OUT, f"{board}.xml"), "w", encoding="utf-8").write(feed)
    return total


if __name__ == "__main__":
    print("pins listed in feeds:", build())
