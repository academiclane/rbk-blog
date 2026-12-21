#!/usr/bin/env python3
"""Phase 1 tranche A tests: funnel check, sync_shop silent-empty guard, persona pages.
No network, no secrets: shop reads are stubbed.
Run: python3 -m pytest tests/test_phase1_funnel_personas.py  (or plain python3, see __main__)"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import funnel_check  # noqa: E402
import sync_shop  # noqa: E402

PRICE = re.compile(r"(€|\$|£)\s?\d|\b\d+[.,]\d{2}\b|\bprice\b", re.I)


def test_funnel_check_real_catalogue():
    rows, problems = funnel_check.check(json.load(open(os.path.join(ROOT, "content", "products.json"))))
    assert len(rows) == 12
    assert all(r["gumroad_ok"] for r in rows), "every product must have a Gumroad link"
    gaps = {r["key"] for r in rows if not r["payhip_ok"]}
    assert gaps == {"sbcc", "kidsfin"}, gaps  # known Payhip gaps, 2026-12-21 audit


def test_funnel_check_flags_missing_and_malformed():
    rows, problems = funnel_check.check([
        {"key": "a", "slug": "a", "title": "A", "gumroad": "", "payhip": "https://payhip.com/b/Ab1"},
        {"key": "b", "slug": "a", "title": "B", "gumroad": "https://example.com/l/x", "payhip": ""}])
    assert any("a: missing gumroad" in p for p in problems)
    assert any("b: malformed gumroad" in p for p in problems)
    assert any("duplicate slug" in p for p in problems)


def _stub_get(pages):
    def get(url, binary=False):
        for needle, page in pages.items():
            if needle in url:
                if isinstance(page, Exception):
                    raise page
                return page
        raise AssertionError(url)
    return get


def test_store_links_empty_is_error_not_success(monkeypatch=None):
    orig = sync_shop.get
    try:
        sync_shop.get = _stub_get({"gumroad": "<html>no links</html>", "payhip": "<html>none</html>"})
        found, errors = sync_shop.store_links()
        assert found == [] and set(errors) == {"gumroad", "payhip"}
        sync_shop.get = _stub_get({"gumroad": RuntimeError("boom"),
                                   "payhip": '<a href="https://payhip.com/b/Ab1">x</a>'})
        found, errors = sync_shop.store_links()
        assert found == [("payhip", "https://payhip.com/b/Ab1", "Ab1")] and set(errors) == {"gumroad"}
        sync_shop.get = _stub_get({"gumroad": '<a href="https://rbktoolkits.gumroad.com/l/abc">x</a>',
                                   "payhip": '<a href="https://payhip.com/b/Ab1">x</a>'})
        found, errors = sync_shop.store_links()
        assert len(found) == 2 and errors == {}
    finally:
        sync_shop.get = orig


def test_personas_valid_and_price_free():
    data = json.load(open(os.path.join(ROOT, "content", "personas.json")))
    personas = data["personas"]
    assert [p["slug"] for p in personas] == ["supplier-esg-questionnaire", "cbam-importer",
                                             "contractor-hse-p6", "iso-audit-ready"]
    prod_keys = {p["key"] for p in json.load(open(os.path.join(ROOT, "content", "products.json")))}
    post_slugs = set()
    for f in os.listdir(os.path.join(ROOT, "content", "posts")):
        m = re.search(r"^slug:\s*(.+)$", open(os.path.join(ROOT, "content", "posts", f)).read(), re.M)
        post_slugs.add(m.group(1).strip())
    for p in personas:
        assert p["products"] and set(p["products"]) <= prod_keys, p["slug"]
        assert set(p["guides"]) <= post_slugs, p["slug"]
        assert p["diagnostic"]["name"] and p["checklist"] and p["lead_magnet"]["href"]
        href = p["lead_magnet"]["href"]
        assert href.startswith("/checklists/") and href.endswith(".pdf"), href
        pdf = os.path.join(ROOT, "content", href.lstrip("/"))
        assert os.path.getsize(pdf) > 10000, f"checklist PDF missing/small: {pdf}"
        assert not PRICE.search(json.dumps(p)), f"price-like text on {p['slug']}"


if __name__ == "__main__":
    test_funnel_check_real_catalogue()
    test_funnel_check_flags_missing_and_malformed()
    test_store_links_empty_is_error_not_success()
    test_personas_valid_and_price_free()
    print("phase1 tests: 4 passed")
