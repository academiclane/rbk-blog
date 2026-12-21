#!/usr/bin/env python3
"""Funnel check: every catalogue product should be buyable on both shops.

Phase 1 audit (2026-12-21): the CEO review reported an empty Gumroad product list while
content/products.json held 12 products. Root cause was a silent-empty read in the CEO
script (private repo), not missing products. This check guards the catalogue side: it
reports, per product, whether Gumroad and Payhip links exist and look well-formed, so a
missing shop link is a visible gap instead of a silent one.

  python scripts/funnel_check.py            # report; exit 1 if an on-site product lacks a shop link
  python scripts/funnel_check.py --json     # machine-readable

No network calls, no secrets: links are checked for presence and shape only. Whether a
listing is live/published can only be confirmed in the shop accounts (owner) or with the
shop API tokens in GitHub Actions.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import catalog  # noqa: E402

SHAPES = {"gumroad": re.compile(r"^https://rbktoolkits\.gumroad\.com/l/[A-Za-z0-9_-]+$"),
          "payhip": re.compile(r"^https://payhip\.com/b/[A-Za-z0-9]+$")}


def check(products):
    rows, problems = [], []
    seen_slugs = set()
    for p in products:
        row = {"key": p.get("key", "?"), "title": p.get("title", ""), "on_site": bool(p.get("site", True))}
        for shop, shape in SHAPES.items():
            url = (p.get(shop) or "").strip()
            row[shop] = url
            row[shop + "_ok"] = bool(shape.match(url))
            if not url:
                problems.append(f"{row['key']}: missing {shop} link")
            elif not row[shop + "_ok"]:
                problems.append(f"{row['key']}: malformed {shop} link: {url}")
        if p.get("slug") in seen_slugs:
            problems.append(f"{row['key']}: duplicate slug {p.get('slug')}")
        seen_slugs.add(p.get("slug"))
        rows.append(row)
    return rows, problems


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    rows, problems = check(catalog.load())
    blocking = [p for p in problems
                if any(r["key"] == p.split(":")[0] and r["on_site"] for r in rows)]
    if "--json" in argv:
        print(json.dumps({"products": rows, "problems": problems, "blocking": blocking}, indent=1))
    else:
        for r in rows:
            print(f"{r['key']:<9} site={'yes' if r['on_site'] else 'no '} "
                  f"gumroad={'ok ' if r['gumroad_ok'] else 'GAP'} payhip={'ok ' if r['payhip_ok'] else 'GAP'}  {r['title']}")
        for p in problems:
            print(("BLOCKING " if p in blocking else "note     ") + p)
        print(f"funnel check: {len(rows)} products, {len(problems)} gap(s), {len(blocking)} blocking")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
