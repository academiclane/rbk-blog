#!/usr/bin/env python3
"""Offer-ladder tests (2026-12-30): every persona names a bundle of existing
templates and a fixed-scope diagnostic; no prices or bundle-discount claims.
Run: python3 tests/test_offer_ladder.py"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICE = re.compile(r"(€|\$|£)\s?\d|\b\d+[.,]\d{2}\b|\bprice\b|discount|% off", re.I)


def test_offer_ladder():
    personas = json.load(open(os.path.join(ROOT, "content", "personas.json")))["personas"]
    products = {p["key"]: p for p in json.load(open(os.path.join(ROOT, "content", "products.json")))}
    assert len(personas) == 4
    for per in personas:
        bnd = per["bundle"]
        assert bnd["name"].endswith("Bundle"), per["slug"]
        assert len(bnd["products"]) >= 2 and set(bnd["products"]) <= set(products), per["slug"]
        assert set(bnd["products"]) <= set(per["products"]), per["slug"]
        # honesty: no bundle listing exists yet, so copy must say templates are separate
        assert "available separately" in bnd["text"], per["slug"]
        assert per["diagnostic"]["name"] and per["enquiry_subject"] == per["diagnostic"]["name"]
        assert not PRICE.search(json.dumps(per)), f"price/discount claim on {per['slug']}"
    # free checklist must not collide with the unlisted paid Answer Pack name
    supplier = personas[0]
    assert "answer pack" not in supplier["checklist_title"].lower()


if __name__ == "__main__":
    test_offer_ladder()
    print("offer ladder tests: 1 passed")
