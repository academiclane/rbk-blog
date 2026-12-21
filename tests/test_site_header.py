"""Shared site header: every generated page carries the homepage header bar
(logo -> /, explicit Home, full nav, 8-language select, theme toggle, mobile
menu), theme/language persistence keys match the homepage, dark palette is
light-dark()-based, no prices leak into blog pages, homepage keeps its 10% box
and gains the Home link. Run after `python scripts/blog.py`."""
import json, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")

REQUIRED = [
    '<nav id="nav">', '<a class="brand" href="/">', '<use href="#logo"/>',
    '<a href="/" data-l="n_home">Home</a>', 'aria-controls="ddSol"', 'aria-controls="ddSvc"',
    'aria-haspopup="true"', '<div class="ddm" id="ddSol" role="menu">',
    '<a href="/supplier-esg-questionnaire/">', '<a href="/cbam-importer/">',
    '<a href="/contractor-hse-p6/">', '<a href="/iso-audit-ready/">',
    '<a href="/templates/">', '<a href="/blog/">', '<a href="/gis/">',
    'href="/favicon.svg?v=2"', 'href="/favicon-32.png?v=2"',
    'href="/apple-touch-icon.png?v=2"', 'href="/favicon.ico?v=2"', '<a href="/#portfolio" data-l="n_port">Portfolio</a>',
    '<a href="/#about" data-l="n_about">About</a>', '<a href="/blog/" data-l="n_blog">Blog</a>',
    '<b data-l="dd_shop">Shop</b>', '<b data-l="dd_gis">GIS services</b>', "mouseenter", "mouseleave",
    '<script id="i18n" type="application/json">', 'data-l="dd_by_situation"', 'data-l="back_top"',
    '<select id="lang">', 'id="themeBtn"', 'id="menuBtn"',
    'aria-expanded="false"', 'aria-controls="navLinks"',
    "localStorage.getItem('rbk-theme')", "localStorage.setItem('rbk-theme'",
    "localStorage.getItem('rbk-lang')", "localStorage.setItem('rbk-lang'",
    'prefers-color-scheme: dark', 'light-dark(', 'class="skip"',
    'Back to top', 'Contact now',
]
LANGS = ["en", "it", "zh", "ar", "es", "fr", "de", "nl"]


def pages():
    out = []
    for root, _dirs, files in os.walk(SITE):
        for f in files:
            if f.endswith(".html"):
                out.append(os.path.join(root, f))
    return sorted(out)


class TestSharedHeader(unittest.TestCase):
    def test_pages_exist(self):
        self.assertGreaterEqual(len(pages()), 30)

    def test_every_page_has_shared_header(self):
        for p in pages():
            s = open(p, encoding="utf-8").read()
            for needle in REQUIRED:
                self.assertIn(needle, s, f"{needle!r} missing in {p}")
            for lang in LANGS:
                self.assertIn(f'<option value="{lang}">', s, f"lang {lang} missing in {p}")

    def test_no_top_level_shop_or_gis(self):
        for p in pages():
            s = open(p, encoding="utf-8").read()
            nav = s[s.find('id="navLinks"'):s.find('<div class="nr">')]
            self.assertNotIn('<a href="/gis/">GIS</a>', nav, p)
            self.assertNotIn('<a href="/templates/">Shop</a>', nav, p)
            self.assertIn('<a href="/templates/"><b data-l="dd_shop">Shop', nav, p)  # inside Solutions
            self.assertIn('<a href="/gis/"><b data-l="dd_gis">GIS services</b>', nav, p)  # inside menus
        h = open(os.path.join(ROOT, "home", "index.html"), encoding="utf-8").read()
        nav = h[h.find('id="navLinks"'):h.find('<div class="nr">')]
        self.assertNotIn('<a href="/gis/">GIS</a>', nav)
        self.assertNotIn('data-l="n_shop">Shop</a>', nav)

    def test_no_google_translate_anywhere(self):
        # Google Translate widget caused blog reload loops + banner overlay
        # breaking mouse/scroll. Only the one-time stale-cookie clear may
        # mention the cookie name; no widget/script/banner anywhere.
        for p in pages() + [os.path.join(ROOT, "home", "index.html")]:
            s = open(p, encoding="utf-8").read()
            for bad in ("translate.google", "google_translate", "goog-te",
                        "TranslateElement", "location.reload"):
                self.assertNotIn(bad, s, f"{bad} found in {p}")
            self.assertLessEqual(s.count("googtrans"), 1, p)
        # embedded dictionary covers every data-l key on generated pages, all 7 langs
        s = open(pages()[0], encoding="utf-8").read()
        d = json.loads(re.search(r'<script id="i18n" type="application/json">(.*?)</script>', s, re.S).group(1))
        self.assertEqual(sorted(d), ["ar", "de", "es", "fr", "it", "nl", "zh"])
        keys = set(re.findall(r'data-l="([^"]+)"', s))
        for lang, vals in d.items():
            self.assertTrue(keys <= set(vals), f"{lang} missing {keys - set(vals)}")

    def test_no_prices_in_blog_pages(self):
        price = re.compile(r"[€$£]\s?\d")
        for p in pages():
            if f"{os.sep}blog{os.sep}" not in p:
                continue
            s = re.sub(r"<style.*?</style>", "", open(p, encoding="utf-8").read(), flags=re.S)
            self.assertIsNone(price.search(s), f"price found in {p}")

    def test_internal_links_resolve(self):
        for p in pages():
            s = open(p, encoding="utf-8").read()
            for href in re.findall(r'href="(/[^"#]*)', s):
                path = href.split("?")[0]
                if path == "/":
                    continue
                cand = SITE + path
                ok = (os.path.exists(cand)
                      or os.path.exists(cand.rstrip("/") + "/index.html")
                      or os.path.exists(cand + "index.html"))
                self.assertTrue(ok, f"{path} linked from {p} does not resolve")

    def test_homepage_home_link_and_offer(self):
        h = open(os.path.join(ROOT, "home", "index.html"), encoding="utf-8").read()
        self.assertIn('<a class="brand" href="/">', h)
        self.assertIn('<a href="/" data-l="n_home">Home</a>', h)
        for needle in ('aria-controls="ddSol"', 'aria-controls="ddSvc"',
                       'href="/favicon.svg?v=2"', 'href="/apple-touch-icon.png?v=2"',
                       '/supplier-esg-questionnaire/', '/cbam-importer/',
                       '/contractor-hse-p6/', '/iso-audit-ready/',
                       'id="svc-esg"', 'id="svc-retainers"'):
            self.assertIn(needle, h, f"{needle!r} missing on homepage")
        # i18n dictionary must be valid JSON or language switching dies silently
        m = re.search(r'<script id="i18n" type="application/json">(.*?)</script>', h, re.S)
        d = json.loads(m.group(1))
        self.assertEqual(sorted(d), ["ar", "de", "es", "fr", "it", "nl", "zh"])
        # GIS only in Services menu, Shop label is just "Shop"
        sol = h.split('id="ddSol"')[1].split('id="ddSvc"')[0]
        self.assertNotIn("/gis/", sol)
        self.assertIn('<b data-l="dd_shop">Shop</b>', h)
        self.assertIn("10% off", h)
        self.assertIn("when you book two or more services", h)


if __name__ == "__main__":
    unittest.main()
