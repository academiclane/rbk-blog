"""deploy/pull.php must install every section scripts/blog.py builds.

Regression guard: persona pages + checklist PDFs were built and committed
(2026-12-21) but 404'd live because pull.php's allowlist only knew
blog/templates/gis and had no .pdf extension.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _pull():
    return open(os.path.join(ROOT, "deploy", "pull.php"), encoding="utf-8").read()


def test_persona_slugs_and_checklists_allowlisted():
    src = _pull()
    personas = json.load(open(os.path.join(ROOT, "content", "personas.json"),
                              encoding="utf-8"))["personas"]
    for p in personas:
        assert p["slug"] in src, f"{p['slug']} missing from pull.php allowlist/swap"
    assert "checklists" in src
    assert "pdf|svg|ico)" in src, ".pdf extension missing from pull.php allowlist"


def test_allowlist_regex_accepts_persona_and_pdf():
    src = _pull()
    m = re.search(r"preg_match\('#(\^\(\(blog\|.+?\$)#'", src)
    assert m, "allowlist regex not found"
    rx = re.compile(m.group(1))
    for rel in ["supplier-esg-questionnaire/index.html",
                "cbam-importer/index.html",
                "contractor-hse-p6/index.html",
                "iso-audit-ready/index.html",
                "checklists/supplier-esg-questionnaire-checklist.pdf",
                "blog/index.html", "gis/index.html", "sitemap.xml",
                "favicon.svg", "favicon-32.png", "apple-touch-icon.png",
                "favicon.ico"]:
        assert rx.match(rel), rel
    for rel in ["../etc/passwd", "admin/index.html"]:
        assert not rx.match(rel), rel
    # path traversal is rejected by the separate strpos guard in pull.php
    assert "strpos($rel, '..')" in src

def test_favicon_install_step_and_extensions():
    src = _pull()
    assert "svg|ico" in src
    for f in ("favicon.svg", "favicon-32.png", "apple-touch-icon.png", "favicon.ico"):
        assert f in src, f
