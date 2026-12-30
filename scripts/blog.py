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
import base64, datetime as dt, email.utils, html, json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "content", "posts")
IMG = os.path.join(ROOT, "content", "img")
OUT = os.path.join(ROOT, "site", "blog")
BASE = "https://rasoolbuxkhoso.com"
VER = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M")   # appended to image URLs so browsers and social sites fetch redrawn images

CSS = """
:root{color-scheme:light dark;--deep:#0e4a3f;--deep2:#0a3a31;--acc:#ff5a1f;
--bg:light-dark(#fbfaf7,#0b1714);--ink:light-dark(#13201c,#e8efec);--mute:light-dark(#55665f,#9fb1aa);
--line:light-dark(#e3e8e5,#24352f);--card:light-dark(#ffffff,#11211d);--link:light-dark(#0e4a3f,#8fd8c3);
--code:light-dark(#eef2f0,#1a2c27);--row:light-dark(#f4f7f5,#0e1f1a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box}html{scroll-padding-top:76px;scroll-behavior:smooth}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important;animation:none!important}}
body{margin:0;font-family:"IBM Plex Sans",system-ui,Arial,sans-serif;color:var(--ink);background:var(--bg);line-height:1.65;overflow-x:clip}
a{color:var(--link)}a:focus-visible,button:focus-visible,select:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.skip{position:absolute;inset-inline-start:16px;top:0;transform:translateY(-120%);transition:transform .15s;background:var(--acc);color:#fff;padding:10px 16px;z-index:20;border-radius:0 0 10px 0;font-weight:600}
.skip:focus{transform:none}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
nav{position:sticky;top:0;z-index:10;color:#fff;padding:0 max(5vw,16px);
background:color-mix(in srgb,var(--deep) 94%,transparent);backdrop-filter:blur(10px);
border-bottom:1px solid #ffffff1a;box-shadow:0 8px 24px -18px #000}
nav .in{max-width:1240px;margin:0 auto;display:flex;align-items:center;gap:16px;min-height:64px;flex-wrap:nowrap}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none;color:#fff;white-space:nowrap;flex:none;
font:700 16px "IBM Plex Sans Condensed",sans-serif;letter-spacing:.05em}
nav .lk{display:flex;gap:2px;margin:0 auto;padding:4px;border-radius:999px;background:#ffffff0f;border:1px solid #ffffff1c;flex-wrap:nowrap}
nav .lk a{color:#fff;text-decoration:none;padding:7px 14px;border-radius:999px;font-size:14.5px;font-weight:500;opacity:.88;white-space:nowrap;transition:background .2s,opacity .2s}
nav .lk a:hover{opacity:1;background:#ffffff1f}
nav .nr{display:flex;align-items:center;gap:8px;flex:none}
.langsel{position:relative;display:flex;align-items:center;color:#fff}
.langsel>.ico{position:absolute;inset-inline-start:10px;width:16px;height:16px;pointer-events:none;opacity:.85}
.langsel select{appearance:none;background:#ffffff14;border:1px solid #ffffff33;color:#fff;border-radius:999px;
min-height:38px;padding-block:0;padding-inline:32px 28px;font:500 14px "IBM Plex Sans",sans-serif;cursor:pointer}
.langsel select option{color:#13201c}
.langsel::after{content:"▾";position:absolute;inset-inline-end:11px;pointer-events:none;font-size:12px}
.ibtn{display:inline-grid;place-items:center;width:38px;height:38px;border-radius:999px;background:#ffffff14;
border:1px solid #ffffff33;color:#fff;cursor:pointer;padding:0;flex:none;transition:background .2s}
.ibtn:hover{background:#ffffff26}.ibtn svg{width:18px;height:18px}
#themeBtn .moon{display:none}:root.dk #themeBtn .sun{display:none}:root.dk #themeBtn .moon{display:block}
.btn{display:inline-block;background:var(--acc);color:#fff;text-decoration:none;font-weight:600;padding:10px 18px;border-radius:999px;margin:6px 8px 0 0}
.btn.b2{background:var(--deep);color:#fff}
.navcta{min-height:38px;padding:8px 16px;font-size:14.5px;white-space:nowrap;margin:0}
.mbtn{display:none}
main{max-width:860px;margin:0 auto;padding:42px 22px 60px}
h1{font-family:"IBM Plex Sans Condensed",Arial,sans-serif;font-size:2.3rem;line-height:1.15;margin:.2em 0 .4em}
h2{font-family:"IBM Plex Sans Condensed",Arial,sans-serif;font-size:1.5rem;margin:1.6em 0 .4em}
h3{margin-top:26px}.meta{color:var(--mute);font-size:.95rem}
.hero img{display:block;width:100%;height:auto;aspect-ratio:1200/630;border-radius:16px;box-shadow:0 24px 48px -28px #0008;margin:18px 0 8px}
.tw{overflow-x:auto;margin:18px 0;border:1px solid var(--line);border-radius:12px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-size:.92em}th,td{padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:var(--deep);color:#fff;font-weight:600;white-space:nowrap}tbody tr:nth-child(even){background:var(--row)}tbody tr:last-child td{border-bottom:0}
blockquote{margin:18px 0;padding:12px 18px;border-left:4px solid var(--acc);background:var(--card);border-radius:0 10px 10px 0}
code{background:var(--code);padding:1px 6px;border-radius:5px;font-size:.92em}ol,ul{padding-left:22px}li{margin:4px 0}
.pinsave{display:grid;grid-template-columns:200px 1fr;gap:22px;align-items:center;margin:2.2em 0;padding:18px;border:1px solid var(--line);border-radius:16px;background:var(--card)}
.pinsave img{width:200px;height:auto;border-radius:10px}
.cta{margin:2.2em 0;padding:22px;border-radius:16px;background:var(--card);border:1px solid var(--line)}
.list{display:grid;gap:18px;margin-top:24px}
.card{display:grid;grid-template-columns:240px 1fr;gap:20px;align-items:center;background:var(--card);border:1px solid var(--line);
border-radius:16px;padding:16px;text-decoration:none;color:inherit}
.card img{width:240px;height:auto;aspect-ratio:1200/630;object-fit:cover;border-radius:10px}.card h3{margin:.1em 0 .3em;font-size:1.2rem}
footer{border-top:1px solid var(--line);color:var(--mute);font-size:.9rem}
footer .in{max-width:1240px;margin:0 auto;padding:22px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px}
@media(max-width:1060px){nav .lk a{padding:7px 10px;font-size:14px}}
@media(max-width:900px){.mbtn{display:inline-grid}nav .lk{display:none!important}nav .nr{margin-inline-start:auto}
nav.open .lk{display:flex!important;flex-direction:column;position:absolute;top:calc(100% + 8px);inset-inline:max(5vw,16px);
margin:0;padding:8px;border-radius:18px;background:var(--deep2);border:1px solid #ffffff26;box-shadow:0 24px 48px -20px #000}
nav.open .lk a{padding:12px 14px;font-size:16px}}
@media(max-width:700px){.card,.pinsave{grid-template-columns:1fr}.card img{width:100%}.pinsave img{width:160px}h1{font-size:1.8rem}}
/* dropdown nav (Solutions / Services) — one identical panel system */
.dd{position:relative}
.dd>button{display:flex;align-items:center;gap:5px;background:none;border:0;color:#fff;cursor:pointer;
padding:7px 14px;border-radius:999px;font:500 14.5px "IBM Plex Sans",sans-serif;opacity:.88;white-space:nowrap;transition:background .2s,opacity .2s}
.dd>button:hover,.dd.open>button{opacity:1;background:#ffffff1f}
.dd>button .ch{width:11px;height:11px;transition:transform .2s}
.dd.open>button .ch{transform:rotate(180deg)}
nav .lk .ddm{position:absolute;top:calc(100% + 14px);inset-inline-start:50%;transform:translate(-50%,6px);
width:340px;max-width:calc(100vw - 24px);max-height:calc(100dvh - 96px);overflow-y:auto;overscroll-behavior:contain;
box-sizing:border-box;background:light-dark(#ffffff,#10201b);color:var(--ink);border:1px solid var(--line);border-radius:18px;
box-shadow:0 28px 56px -24px rgba(6,24,19,.45);padding:8px;opacity:0;visibility:hidden;pointer-events:none;
transition:opacity .18s,transform .18s,visibility .18s;z-index:30;
font-family:"IBM Plex Sans",system-ui,sans-serif;text-align:start}
html[dir=rtl] nav .lk .ddm{transform:translate(50%,6px)}
nav .lk .ddm::before{content:"";position:absolute;top:-18px;inset-inline:-24px;height:18px}
.dd.open .ddm{opacity:1;visibility:visible;pointer-events:auto;transform:translate(-50%,0)}
html[dir=rtl] .dd.open .ddm{transform:translate(50%,0)}
nav .lk .ddg{font:600 11px/1.4 "IBM Plex Sans",sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--acc);
padding:10px 12px 4px;margin:0}
nav .lk .ddg:first-child{padding-top:6px}
nav .lk .ddm a{display:block;box-sizing:border-box;width:100%;min-width:0;padding:9px 12px;border-radius:12px;
text-decoration:none;color:var(--ink);opacity:1;white-space:normal;font-size:14.5px;font-weight:400;line-height:1.35}
nav .lk .ddm a b{display:block;min-width:0;font:600 14.5px/1.3 "IBM Plex Sans",sans-serif;overflow-wrap:break-word}
nav .lk .ddm a small{display:block;min-width:0;font:400 12.5px/1.4 "IBM Plex Sans",sans-serif;
color:light-dark(#55665f,#9fb1aa);margin-top:1px;overflow-wrap:break-word}
nav .lk .ddm a:hover,nav .lk .ddm a:focus-visible{background:light-dark(#f0f5f2,#1a2e28);text-decoration:none}
nav .lk .ddm .sep{border-top:1px solid var(--line);margin:8px 4px 2px}
@media(max-width:1060px){.dd>button{padding:7px 10px;font-size:14px}}
@media(max-width:900px){
nav.open .lk{max-height:calc(100dvh - 92px);overflow-y:auto}
.dd>button{width:100%;justify-content:space-between;padding:12px 14px;font-size:16px;border-radius:12px}
nav .lk .ddm{position:static;transform:none!important;width:auto;max-width:none;max-height:none;overflow:visible;opacity:1;visibility:visible;pointer-events:auto;
display:none;background:#ffffff0d;border:0;box-shadow:none;color:#fff;padding:2px 6px 8px;margin:0 0 4px}
.dd.open .ddm{display:block}
nav .lk .ddm a{color:#fff;padding:10px 12px}nav .lk .ddm a small{color:#ffffffb3}
nav .lk .ddm a:hover,nav .lk .ddm a:focus-visible{background:#ffffff1a}
nav .lk .ddm .sep{border-color:#ffffff26}
}
"""

HEAD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<script>(function(){{try{{var t=localStorage.getItem('rbk-theme')}}catch(e){{}}var d=t?t==='dark':matchMedia('(prefers-color-scheme: dark)').matches;var r=document.documentElement;r.dataset.theme=d?'dark':'light';r.classList.toggle('dk',d)}})()</script>
<title>{title}</title><meta name="description" content="{desc}"><link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large"><meta name="twitter:card" content="summary_large_image">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:image" content="{img}"><meta property="og:type" content="{ogtype}">
<meta name="google-site-verification" content="108XiwSSbwZp71f9AGJywu5TXBrJ8lWPs7-qVxOR4Kc" />
<meta name="p:domain_verify" content="c19b42d1d86015ef30486e3b90425a99"/>
<link rel="icon" href="/favicon.ico?v=2" sizes="any"><link rel="icon" href="/favicon.svg?v=2" type="image/svg+xml"><link rel="icon" href="/favicon-32.png?v=2" type="image/png" sizes="32x32"><link rel="apple-touch-icon" href="/apple-touch-icon.png?v=2"><link rel="alternate" type="application/rss+xml" title="RBK Insights" href="{base}/blog/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Condensed:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>{css}</style>{extra}</head><body id="top">
<a class="skip" href="#main" data-l="skip">Skip to content</a>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><symbol id="logo" viewBox="0 0 40 40"><rect x="2" y="2" width="36" height="36" rx="10" fill="#ff5a1f"/><path d="M11 29V11h8a5 5 0 0 1 0 10h-8M18 21l7 8" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><circle cx="29" cy="12" r="2.6" fill="#fff"/></symbol></defs></svg>
<nav id="nav"><div class="in"><a class="brand" href="/"><svg width="34" height="34" aria-hidden="true"><use href="#logo"/></svg><span>RASOOL BUX KHOSO</span></a><div class="lk" id="navLinks"><a href="/" data-l="n_home">Home</a><div class="dd"><button type="button" aria-haspopup="true" aria-expanded="false" aria-controls="ddSol"><span data-l="n_sol">Solutions</span><svg class="ch" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button><div class="ddm" id="ddSol" role="menu"><div class="ddg" data-l="dd_by_situation">By your situation</div><a href="/supplier-esg-questionnaire/"><b data-l="dd_supplier">Supplier ESG questionnaire</b><small data-l="dd_supplier_s">Answer customer ESG questions with evidence</small></a><a href="/cbam-importer/"><b data-l="dd_cbam">CBAM importer</b><small data-l="dd_cbam_s">Embedded emissions and 2026 certificate cost</small></a><a href="/contractor-hse-p6/"><b data-l="dd_contractor">Contractor HSE + P6</b><small data-l="dd_contractor_s">Prequalification evidence and a schedule that holds up</small></a><a href="/iso-audit-ready/"><b data-l="dd_iso">ISO audit-ready</b><small data-l="dd_iso_s">Registers and evidence ready before the audit</small></a><div class="ddg" data-l="dd_tools">Tools and free resources</div><a href="/templates/"><b data-l="dd_shop">Shop</b><small data-l="dd_shop_s">Excel templates, instant download</small></a><a href="/supplier-esg-questionnaire/#free-checklist"><b data-l="dd_checklists">Free checklists</b><small data-l="dd_checklists_s">Four printable readiness checklists (PDF)</small></a><a href="/blog/"><b data-l="dd_guides">Guides</b><small data-l="dd_guides_s">Practical articles with worked examples</small></a></div></div><div class="dd"><button type="button" aria-haspopup="true" aria-expanded="false" aria-controls="ddSvc"><span data-l="n_svc">Services</span><svg class="ch" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button><div class="ddm" id="ddSvc" role="menu"><div class="ddg" data-l="dd_what">What I do</div><a href="/#svc-esg"><b data-l="g1">ESG reporting and disclosure</b><small data-l="i1_1">CSRD / ESRS readiness check</small></a><a href="/#svc-carbon"><b data-l="g2">Carbon and climate</b><small data-l="i2_1">GHG inventory, Scope 1–2</small></a><a href="/#svc-lca"><b data-l="g3">Life cycle assessment</b><small data-l="i3_1">LCA screening</small></a><a href="/#svc-esia"><b data-l="g4">EIA, ESIA and permitting</b><small data-l="i4_1">EIA / ESIA (national law, IFC PS, World Bank ESF)</small></a><a href="/#svc-gis"><b data-l="g5">Environment and GIS</b><small data-l="i5_1">GIS site screening and suitability</small></a><a href="/gis/"><b data-l="dd_gis">GIS services</b><small data-l="dd_gis_s">Maps, screening and spatial analysis</small></a><a href="/#svc-qhse"><b data-l="g6">QHSE</b><small data-l="i6_1">ISO 14001 / 45001 / 9001 gap review</small></a><a href="/#svc-epc"><b data-l="g7">Project controls (EPC)</b><small data-l="i7_1">P6 baseline schedule and WBS</small></a><a href="/#svc-prod"><b data-l="g8">Production planning and operations</b><small data-l="i8_1">Master production schedule and S&amp;OP setup</small></a><a href="/#svc-auto"><b data-l="g9">Automation and data</b><small data-l="i9_1">Incident and near-miss reporting</small></a><a href="/#svc-retainers"><b data-l="g10">Monthly retainers</b><small data-l="i10_1">ESG reporting support · 3 days</small></a></div></div><a href="/#portfolio" data-l="n_port">Portfolio</a><a href="/#about" data-l="n_about">About</a><a href="/blog/" data-l="n_blog">Blog</a></div><div class="nr"><label class="langsel"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18" fill="none" stroke="currentColor" stroke-width="1.4"/></svg><span class="vh" data-l="lang_label">Language</span><select id="lang"><option value="en">English</option><option value="it">Italiano</option><option value="zh">中文</option><option value="ar">العربية</option><option value="es">Español</option><option value="fr">Français</option><option value="de">Deutsch</option><option value="nl">Nederlands</option></select></label><button class="ibtn" id="themeBtn" type="button" aria-label="Switch light or dark mode" title="Light / dark mode"><svg class="sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.2" fill="currentColor"/><path d="M12 2.5v2.6M12 18.9v2.6M2.5 12h2.6M18.9 12h2.6M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg><svg class="moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.6A8.2 8.2 0 0 1 9.4 4a8.2 8.2 0 1 0 10.6 10.6z" fill="currentColor"/></svg></button><a class="btn navcta" href="/#contact" data-l="n_cta">Contact now</a><button class="ibtn mbtn" id="menuBtn" type="button" aria-label="Menu" aria-expanded="false" aria-controls="navLinks"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg></button></div></div></nav><main id="main" tabindex="-1">"""

FOOT = """</main><footer><div class="in"><span>© {year} Rasool Bux Khoso · <span data-l="foot_tag">ESG, QHSE &amp; planning consultant</span></span>
<span><a href="/" data-l="n_home">Home</a> · <a href="/supplier-esg-questionnaire/" data-l="f_supplier">Supplier ESG</a> · <a href="/cbam-importer/" data-l="dd_cbam">CBAM</a> · <a href="/contractor-hse-p6/" data-l="f_contractor">Contractor HSE + P6</a> · <a href="/iso-audit-ready/" data-l="dd_iso">ISO audit-ready</a> · <a href="/#solutions" data-l="n_sol">Solutions</a> · <a href="/#services" data-l="n_svc">Services</a> · <a href="/gis/">GIS</a> · <a href="/blog/" data-l="n_blog">Blog</a> · <a href="/templates/" data-l="dd_shop">Shop</a> · <a href="/privacy.html" data-l="f_privacy">Privacy</a> · <a href="mailto:info@rasoolbuxkhoso.com">info@rasoolbuxkhoso.com</a> · <a href="#top" data-l="back_top">Back to top ↑</a></span></div></footer><script id="i18n" type="application/json">{i18n}</script><script>(function(){{var r=document.documentElement,b=document.getElementById('themeBtn'),n=document.getElementById('nav'),m=document.getElementById('menuBtn');
b.addEventListener('click',function(){{var d=!r.classList.contains('dk');r.classList.toggle('dk',d);r.dataset.theme=d?'dark':'light';try{{localStorage.setItem('rbk-theme',d?'dark':'light')}}catch(e){{}}}});
function close(){{n.classList.remove('open');m.setAttribute('aria-expanded','false')}}
m.addEventListener('click',function(){{var o=n.classList.toggle('open');m.setAttribute('aria-expanded',o?'true':'false')}});
document.addEventListener('click',function(e){{if(n.classList.contains('open')&&!n.contains(e.target))close()}});
document.addEventListener('keydown',function(e){{if(e.key==='Escape')close()}});
document.querySelectorAll('#navLinks a').forEach(function(a){{a.addEventListener('click',close)}});
// Dropdown menus: JS hover-intent on fine pointers (open/close delays, no
// CSS-hover flicker or click-close mismatch), click/tap toggles, Esc/outside closes.
document.querySelectorAll('.dd').forEach(function(dd){{
var btn=dd.querySelector('button'),timer=null,suppress=false;
function set(o){{dd.classList.toggle('open',o);if(o)clamp();btn.setAttribute('aria-expanded',o?'true':'false')}}
function clamp(){{var m=dd.querySelector('.ddm');if(window.innerWidth<=900){{m.style.translate='';return}}m.style.translate='';var r=m.getBoundingClientRect(),dx=0;if(r.left<12)dx=12-r.left;else if(r.right>window.innerWidth-12)dx=window.innerWidth-12-r.right;if(dx)m.style.translate=dx+'px 0'}}
function closeOthers(){{document.querySelectorAll('.dd.open').forEach(function(o){{if(o!==dd){{o.classList.remove('open');o.querySelector('button').setAttribute('aria-expanded','false')}}}})}}
function hoverable(){{return window.innerWidth>900&&window.matchMedia('(hover:hover) and (pointer:fine)').matches}}
dd.addEventListener('mouseenter',function(){{if(!hoverable()||suppress)return;clearTimeout(timer);
timer=setTimeout(function(){{closeOthers();set(true)}},70)}});
dd.addEventListener('mouseleave',function(){{suppress=false;if(!hoverable())return;clearTimeout(timer);
timer=setTimeout(function(){{if(!dd.contains(document.activeElement))set(false)}},260)}});
btn.addEventListener('click',function(e){{e.stopPropagation();clearTimeout(timer);closeOthers();
var o=!dd.classList.contains('open');set(o);suppress=!o}});
btn.addEventListener('keydown',function(e){{if(e.key==='ArrowDown'){{e.preventDefault();suppress=false;closeOthers();set(true);
var f=dd.querySelector('.ddm a');if(f)f.focus()}}}});
dd.addEventListener('keydown',function(e){{if(e.key==='Escape'){{clearTimeout(timer);set(false);suppress=true;btn.focus()}}}});
dd.addEventListener('focusout',function(e){{if(!dd.contains(e.relatedTarget))set(false)}});
dd.querySelectorAll('.ddm a').forEach(function(a){{a.addEventListener('click',function(){{set(false)}})}});
}});
document.addEventListener('click',function(e){{if(!e.target.closest('.dd'))
document.querySelectorAll('.dd.open').forEach(function(o){{o.classList.remove('open');o.querySelector('button').setAttribute('aria-expanded','false')}})}});
// Language: identical to homepage — curated dictionary, instant, no reload, no
// external widget. Header/nav/dropdown/footer/UI strings translate; article body
// stays English. Stale Google Translate cookie is cleared once (it caused reload
// loops and banner overlays that broke scrolling/mouse on blog pages).
try{{['',';domain='+location.hostname,';domain=.'+location.hostname].forEach(function(s){{
document.cookie='googtrans=;path=/'+s+';expires=Thu, 01 Jan 1970 00:00:00 GMT'}})}}catch(e){{}}
var SUP=['en','it','es','fr','de','nl','zh','ar'],sel=document.getElementById('lang'),
I18N=JSON.parse(document.getElementById('i18n').textContent),ORIG={{}};
document.querySelectorAll('[data-l]').forEach(function(el){{if(!(el.dataset.l in ORIG))ORIG[el.dataset.l]=el.innerHTML}});
function setLang(l){{l=SUP.includes(l)?l:'en';r.lang=l==='zh'?'zh-Hans':l;r.dir=l==='ar'?'rtl':'ltr';
document.querySelectorAll('[data-l]').forEach(function(el){{var k=el.dataset.l,
v=l==='en'?ORIG[k]:((I18N[l]&&I18N[l][k])||ORIG[k]);if(v!==undefined)el.innerHTML=v}});
sel.value=l;try{{localStorage.setItem('rbk-lang',l)}}catch(e){{}}}}
sel.addEventListener('change',function(){{setLang(sel.value)}});
var start='';try{{start=localStorage.getItem('rbk-lang')||''}}catch(e){{}}
if(!start){{var nav=(navigator.languages||[navigator.language||'en']).map(function(x){{return String(x).slice(0,2).toLowerCase()}});
start=nav.find(function(x){{return SUP.includes(x)}})||'en'}}
setLang(start)}})();</script><script>(function(){{try{{var q=new URLSearchParams(location.search),H='/_hooks/t.php?e=hit',s=encodeURIComponent(q.get('utm_source')||''),r=encodeURIComponent(document.referrer);var c=(q.get('utm_content')||'').replace(/[^A-Za-z0-9_-]/g,'');new Image().src=H+'&p='+encodeURIComponent(location.pathname+(c?'v/'+c:''))+'&s='+s+'&r='+r;document.addEventListener('click',function(ev){{var a=ev.target.closest&&ev.target.closest('a[href]');if(!a)return;var u;try{{u=new URL(a.href)}}catch(x){{return}}if(u.host!==location.host&&/payhip|gumroad|linkedin|pinterest|calendly/.test(u.host)){{var b=H+'&p='+encodeURIComponent('/out/'+u.host+u.pathname)+'&s='+s+'&r='+r;if(navigator.sendBeacon){{navigator.sendBeacon(b)}}else{{new Image().src=b}}}}else if(a.protocol==='mailto:'){{navigator.sendBeacon&&navigator.sendBeacon(H+'&p=/out/mailto&s='+s+'&r='+r)}}}},true)}}catch(e){{}}}})();</script></body></html>"""


def _i18n_json():
    """Header/footer/UI dictionary for generated pages, taken from the homepage's
    single curated dictionary (home/index.html #i18n) so both stay in sync."""
    h = open(os.path.join(ROOT, "home", "index.html"), encoding="utf-8").read()
    full = json.loads(re.search(r'<script id="i18n" type="application/json">(.*?)</script>', h, re.S).group(1))
    keys = set(re.findall(r'data-l="([^"]+)"', HEAD + FOOT)) | {
        "ui_related", "ui_save", "ui_save_s", "ui_insights", "ui_insights_s",
        "ui_templates", "ui_templates_s"}
    sub = {lang: {k: v[k] for k in sorted(keys) if k in v} for lang, v in full.items()}
    return json.dumps(sub, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


I18N_JSON = _i18n_json()


def head(extra="", **kw):
    return HEAD.format(extra=extra, **kw)


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"


PERSON = {"@type": "Person", "name": "Rasool Bux Khoso", "url": "https://rasoolbuxkhoso.com/",
          "jobTitle": "ESG, QHSE and project planning consultant",
          "sameAs": ["https://www.linkedin.com/in/rasool-bux-khoso-577a67455/"]}


def md(text):
    """Small Markdown renderer: headings (##, ###), paragraphs, bullet and numbered lists,
    tables, block quotes, bold, italics, inline code and links."""
    def inline(s):
        s = html.escape(s, quote=False)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<em>\1</em>", s)
        s = re.sub(r"\[([^\]]+?)\]\((https?://[^)\s]+|mailto:[^)\s]+|/[^)\s]*)\)", r'<a href="\2">\1</a>', s)
        return s

    def cells(row):
        row = row.strip()
        if row.startswith("|"):
            row = row[1:]
        if row.endswith("|"):
            row = row[:-1]
        return [c.strip() for c in row.split("|")]

    lines = text.strip("\n").splitlines()
    out, para, i = [], [], 0

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

    while i < len(lines):
        ln = lines[i].rstrip()
        s = ln.strip()
        if not s:
            flush(); i += 1; continue
        # table: header row + separator row
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            flush()
            head = cells(s)
            aligns = []
            for c in cells(lines[i + 1]):
                aligns.append("right" if c.endswith(":") and not c.startswith(":") else "center" if c.startswith(":") and c.endswith(":") else "left")
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(cells(lines[i])); i += 1
            th = "".join(f'<th style="text-align:{aligns[k] if k < len(aligns) else "left"}">{inline(c)}</th>' for k, c in enumerate(head))
            body = "".join("<tr>" + "".join(f'<td style="text-align:{aligns[k] if k < len(aligns) else "left"}">{inline(c)}</td>'
                                             for k, c in enumerate(r)) + "</tr>" for r in rows)
            out.append(f'<div class="tw"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>')
            continue
        m = re.match(r"^(#{2,4})\s+(.*)$", s)
        if m:
            flush()
            lvl = min(len(m.group(1)), 4)
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>"); i += 1; continue
        if re.match(r"^[-*]\s+", s) or re.match(r"^\d+[.)]\s+", s):
            flush()
            ordered = bool(re.match(r"^\d+[.)]\s+", s))
            items = []
            while i < len(lines):
                x = lines[i].strip()
                mm = re.match(r"^\d+[.)]\s+(.*)$", x) if ordered else re.match(r"^[-*]\s+(.*)$", x)
                if mm:
                    items.append(mm.group(1)); i += 1
                elif x and items and lines[i].startswith(("  ", "\t")):
                    items[-1] += " " + x; i += 1
                else:
                    break
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        if s.startswith(">"):
            flush()
            q = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q.append(lines[i].strip().lstrip(">").strip()); i += 1
            out.append("<blockquote>" + inline(" ".join(q)) + "</blockquote>")
            continue
        para.append(s); i += 1
    flush()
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
        hero = p.get("hero") if p.get("hero") and os.path.exists(os.path.join(IMG, p["hero"])) else p["image"]
        img = f"{BASE}/blog/img/{hero}?v={VER}"
        cta = ('<div class="cta"><strong>Working to a deadline?</strong> Start with a free readiness checklist, '
               'or book a free 20-minute call and get a fixed written quote within one working day.<br>'
               '<a class="btn" href="/supplier-esg-questionnaire/#free-checklist">Free checklists</a>'
               '<a class="btn b2" href="/?enquiry=Free%2020-minute%20call#contact">Book the free call</a></div>')
        prod = PROD_BY_URL.get((p.get("product") or "").strip())
        if prod:
            cta = (f'<div class="cta"><strong>Want the ready-made tool?</strong> The {html.escape(p.get("product_name", "template"))} '
                   f'does this for you in Excel, with a guide sheet and example entries.<br>'
                   f'<a class="btn" href="/templates/{prod["slug"]}/">See the {html.escape(p.get("product_name", "template"))}</a>'
                   f'<a class="btn b2" href="/#contact">Need it done for you? Free 20-min call</a></div>')
        elif (p.get("product") or "").strip() == "/gis/":
            cta = ('<div class="cta"><strong>Need maps and spatial analysis like this?</strong> Site screening, EIA maps, hazard '
                   'and nature risk, route corridors and report-ready map sets.<br><a class="btn" href="/gis/">See GIS services and examples</a>'
                   '<a class="btn b2" href="/#contact">Free 20-min call</a></div>')
        elif p.get("product"):
            cta = (f'<div class="cta"><strong>Want the ready-made tool?</strong> The {html.escape(p.get("product_name", "template"))} '
                   f'does this for you in Excel, with a guide sheet and example entries.<br>'
                   f'<a class="btn" href="{p["product"]}">Get the {html.escape(p.get("product_name", "template"))}</a>'
                   f'<a class="btn b2" href="/#contact">Need it done for you? Free 20-min call</a></div>')
        related = [q for q in posts if q is not p and q.get("product") == p.get("product")][:3] or [q for q in posts if q is not p][:3]
        rel = ""
        if related:
            rel = '<h2 data-l="ui_related">Related guides</h2><ul>' + "".join(f'<li><a href="/blog/{q["slug"]}/">{html.escape(q["title"])}</a></li>' for q in related) + "</ul>"
        schema = ld({"@context": "https://schema.org", "@graph": [
            {"@type": "BlogPosting", "headline": p["title"][:110], "description": p["description"], "image": img, "url": url,
             "datePublished": p["dt"].strftime("%Y-%m-%d"), "dateModified": (p.get("updated") or p["dt"].strftime("%Y-%m-%d")).strip(),
             "author": PERSON, "publisher": PERSON, "mainEntityOfPage": url, "inLanguage": "en"},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                {"@type": "ListItem", "position": 2, "name": "Insights", "item": BASE + "/blog/"},
                {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]}]})
        page = (head(extra=schema, title=html.escape(p["title"]), desc=html.escape(p["description"]), url=url, img=img, ogtype="article", base=BASE, css=CSS)
                + f'<article><div class="hero"><p class="meta">{p["dt"].strftime("%d %B %Y")} · Rasool Bux Khoso, PhD</p>'
                f'<h1>{html.escape(p["title"])}</h1><p class="meta">{html.escape(p["description"])}</p>'
                f'<img src="/blog/img/{hero}?v={VER}" width="1200" height="630" alt="{html.escape(p["title"])}: guide by Rasool Bux Khoso"></div>'
                f'{md(p["body"])}{cta}'
                f'<div class="pinsave"><img src="/blog/img/{p["image"]}?v={VER}" width="1000" height="1500" loading="lazy" '
                f'alt="{html.escape(p["title"])} (Pinterest image)" data-pin-description="{html.escape(p["description"])}">'
                f'<div><strong data-l="ui_save">Save this guide for later.</strong><br><span data-l="ui_save_s">Pin it to your board so it is there when you need it.</span></div></div>'
                f'{rel}</article>' + FOOT.format(year=year, i18n=I18N_JSON))
        os.makedirs(os.path.join(OUT, p["slug"]), exist_ok=True)
        open(os.path.join(OUT, p["slug"], "index.html"), "w", encoding="utf-8").write(page)
    cards = "".join(
        f'<a class="card" href="/blog/{p["slug"]}/"><img src="/blog/img/{p.get("hero") if p.get("hero") and os.path.exists(os.path.join(IMG, p["hero"])) else p["image"]}?v={VER}" alt="" loading="lazy"><div>'
        f'<p class="meta">{p["dt"].strftime("%d %b %Y")}</p><h3>{html.escape(p["title"])}</h3><p>{html.escape(p["description"])}</p></div></a>'
        for p in posts)
    idx = (head(title="Insights — ESG, carbon, HSE and planning | Rasool Bux Khoso",
                       desc="Practical guides on ESG reporting, carbon footprints, HSE, ISO 14001 and project planning, with free tips and ready-made Excel templates.",
                       url=f"{BASE}/blog/", img=f"{BASE}/blog/img/{posts[0].get('hero') or posts[0]['image']}?v={VER}" if posts else "", ogtype="website", base=BASE, css=CSS)
           + '<h1 data-l="ui_insights">Insights</h1><p class="meta" data-l="ui_insights_s">Practical guides on ESG reporting, carbon, HSE, ISO 14001 and project planning.</p>'
           + '<div class="cta"><strong>Working to a deadline?</strong> Free readiness checklists for ESG questionnaires, CBAM, contractor HSE + P6 and ISO audits — or a free 20-minute call.<br>'
           + '<a class="btn" href="/supplier-esg-questionnaire/#free-checklist">Get a free checklist</a><a class="btn b2" href="/templates/">Excel templates</a>'
           + '<a class="btn b2" href="/?enquiry=Free%2020-minute%20call#contact">Book the free call</a></div>'
           + f'<div class="list">{cards}</div>' + FOOT.format(year=year, i18n=I18N_JSON))
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(idx)
    latest = [{"title": p["title"], "url": f"/blog/{p['slug']}/", "date": p["dt"].strftime("%d %b %Y"),
               "description": p["description"],
               "image": f"/blog/img/{(p.get('hero') if p.get('hero') and os.path.exists(os.path.join(IMG, p['hero'])) else p['image'])}?v={VER}"}
              for p in posts[:3]]
    open(os.path.join(OUT, "latest.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?><posts>' + "".join(
            f'<post><title>{html.escape(x["title"])}</title><url>{html.escape(x["url"])}</url><date>{x["date"]}</date>'
            f'<image>{html.escape(x["image"])}</image></post>' for x in latest) + "</posts>")
    items = []
    for p in posts[:30]:
        url = f"{BASE}/blog/{p['slug']}/"
        img = f"{BASE}/blog/img/{p['image']}?v={VER}"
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
        page = (head(title="Privacy policy | Rasool Bux Khoso", desc="How rasoolbuxkhoso.com handles personal data.",
                            url=BASE + "/privacy.html", img="", ogtype="website", base=BASE, css=CSS)
                + "<h1>Privacy policy</h1>" + md(open(pv, encoding="utf-8").read()) + FOOT.format(year=year, i18n=I18N_JSON))
        open(os.path.join(ROOT, "site", "privacy.html"), "w", encoding="utf-8").write(page)
    # favicons: SVG committed plain; PNG/ICO committed base64 (text-only pushes), decoded here
    for f in ("favicon.svg", "favicon-32.png", "apple-touch-icon.png", "favicon.ico"):
        src = os.path.join(ROOT, "content", f)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(ROOT, "site", f))
        elif os.path.exists(src + ".b64"):
            open(os.path.join(ROOT, "site", f), "wb").write(
                base64.b64decode(open(src + ".b64", encoding="utf-8").read()))
    build_templates(posts, year)
    build_gis(year)
    build_personas(posts, year)
    build_pin_feeds()
    build_sitemap(posts)
    print(f"built {len(posts)} posts -> {OUT}")


PROD_FILE = os.path.join(ROOT, "content", "products.json")
ALL_PRODUCTS = json.load(open(PROD_FILE, encoding="utf-8")) if os.path.exists(PROD_FILE) else []
# products that do not fit the consulting brand (sync_shop.py sets "site": false) are promoted on Pinterest only
PRODUCTS = [p for p in ALL_PRODUCTS if p.get("site", True)]
PROD_BY_URL = {u: p for p in PRODUCTS for u in (p.get("payhip"), p.get("gumroad")) if u}
TPL = os.path.join(ROOT, "site", "templates")
FAQ = [
    ("What do I receive?", "An Excel workbook (.xlsx) delivered as an instant download, with a guide sheet and example entries."),
    ("Does it work in Google Sheets?", "It is built and tested for Microsoft Excel. Most sheets open in Google Sheets, but some formatting, validation or charts may not carry over."),
    ("Can you set it up or do the work for us?", "Yes. Book a free 20-minute call and you get a fixed written quote within one working day."),
]


TPL_HOOK = {"ghg": "Scope 1, 2 and 3 totals from your own data.", "vsme": "The SME sustainability report, organised.",
            "dcma": "Score your P6 schedule against 14 checks.", "hse": "Incidents in. LTIFR and TRIR out.",
            "iso": "Aspects, significance and legal duties.", "bundle": "Five field-tested workbooks, one download.",
            "sbcc": "Sales, cash and KPIs on one dashboard.",
            "cbam": "Budget the 2026 CBAM cost now.", "dma": "Material means it changes decisions.",
            "evm": "SPI and CPI tell the truth early.", "hira": "Rate it before work starts."}


def tpl_covers():
    """Draw a 1200x630 cover per template in the site's design (no cropping anywhere: cards and pages use this ratio)."""
    import pinkit
    os.makedirs(os.path.join(TPL, "img"), exist_ok=True)
    for p in PRODUCTS:
        pinkit.hero_image(pinkit.NAMES.get(p["key"], p["title"]), p["key"], os.path.join(TPL, "img", f"tpl_{p['key']}.jpg"),
                          hook=TPL_HOOK.get(p["key"]) or p.get("hook", ""), kicker="EXCEL TEMPLATE")


def build_templates(posts, year):
    if os.path.exists(TPL):
        shutil.rmtree(TPL)
    os.makedirs(TPL)
    covers = os.path.join(ROOT, "content", "covers")
    tpl_covers()
    for p in PRODUCTS:
        url = f"{BASE}/templates/{p['slug']}/"
        img = f"{BASE}/templates/img/tpl_{p['key']}.jpg?v={VER}"
        guides = [q for q in posts if PROD_BY_URL.get((q.get("product") or "").strip(), {}).get("key") == p["key"]][:6]
        gl = ("<h2>Free guides on this topic</h2><ul>" + "".join(f'<li><a href="/blog/{q["slug"]}/">{html.escape(q["title"])}</a></li>' for q in guides) + "</ul>") if guides else ""
        btns = "".join(f'<a class="btn{c}" href="{u}">{lab}</a>' for u, lab, c in
                       ((p.get("payhip"), "Get it on Payhip", ""), (p.get("gumroad"), "Get it on Gumroad", " b2")) if u)
        faq = "".join(f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" for q, a in FAQ)
        others = "".join(f'<li><a href="/templates/{o["slug"]}/">{html.escape(o["title"])}</a></li>' for o in PRODUCTS if o is not p)
        # Offer ladder next step: named bundle + fixed-scope diagnostic on the persona page(s)
        # this template belongs to (content/personas.json). No prices here; shop pages carry those.
        nxt = ""
        for per in load_personas():
            bnd = per.get("bundle") or {}
            if p["key"] in per.get("products", []) or p["key"] in bnd.get("products", []):
                nxt += (f'<li><a href="/{per["slug"]}/#bundle">{html.escape(bnd.get("name", "Matching templates"))}</a>'
                        f' — the templates that work together for this situation, then the '
                        f'<a href="/{per["slug"]}/#diagnostic">{html.escape(per["diagnostic"]["name"])}</a>'
                        f' if you want your draft checked before a deadline.</li>')
        if p["key"] == "bundle":
            nxt = "".join(
                f'<li><a href="/{per["slug"]}/">{html.escape(per["title"])}</a> — free checklist, '
                f'{html.escape((per.get("bundle") or {}).get("name", "matching templates"))} and the '
                f'<a href="/{per["slug"]}/#diagnostic">{html.escape(per["diagnostic"]["name"])}</a>.</li>'
                for per in load_personas())
        nxt = ("<h2>Next step: bundle and diagnostic</h2><p>A template does the calculation; "
               "the matching bundle covers the whole job, and a fixed-scope diagnostic checks your "
               "draft before you send it.</p><ul>" + nxt + "</ul>") if nxt else ""
        schema = ld({"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "name": p["title"], "description": p["description"], "url": url, "author": PERSON,
             "primaryImageOfPage": img or None, "inLanguage": "en"},
            {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                {"@type": "ListItem", "position": 2, "name": "Templates", "item": BASE + "/templates/"},
                {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]}]})
        page = (head(extra=schema, title=html.escape(p["title"]) + " | RBK Toolkits", desc=html.escape(p["description"]), url=url, img=img,
                     ogtype="product", base=BASE, css=CSS)
                + f'<article><p class="meta"><a href="/templates/">Templates</a> · Excel</p><h1>{html.escape(p["title"])}</h1>'
                + f'<p class="meta">{html.escape(p["description"])}</p>'
                + f'<img src="/templates/img/tpl_{p["key"]}.jpg?v={VER}" width="1200" height="630" alt="{html.escape(p["title"])}" style="display:block;width:100%;height:auto;aspect-ratio:1200/630;border-radius:14px;margin:12px 0">'
                + f'<div class="cta">{btns}<a class="btn b2" href="/#contact">Need it customised? Free 20-min call</a></div>'
                + p["body_html"] + nxt + gl + "<h2>Questions</h2>" + faq + "<h2>Other templates</h2><ul>" + others + "</ul></article>"
                + FOOT.format(year=year, i18n=I18N_JSON))
        os.makedirs(os.path.join(TPL, p["slug"]), exist_ok=True)
        open(os.path.join(TPL, p["slug"], "index.html"), "w", encoding="utf-8").write(page)
    if os.path.isdir(covers):
        os.makedirs(os.path.join(TPL, "img"), exist_ok=True)
        for f in os.listdir(covers):
            shutil.copy(os.path.join(covers, f), os.path.join(TPL, "img", f))
    cards = "".join(f'<a class="card" href="/templates/{p["slug"]}/">'
                    + f'<img src="/templates/img/tpl_{p["key"]}.jpg?v={VER}" width="1200" height="630" alt="{html.escape(p["title"])}" loading="lazy">'
                    + f'<div><h3>{html.escape(p["title"])}</h3><p>{html.escape(p["description"])}</p></div></a>' for p in PRODUCTS)
    idx = (head(title="Excel templates for ESG, carbon, HSE, ISO 14001 and project controls | RBK Toolkits",
                desc="Ready-to-use Excel templates: GHG Scope 1-3 calculator, VSME report workbook, DCMA 14-point schedule check, HSE incident register, ISO 14001 registers.",
                url=f"{BASE}/templates/", img=f"{BASE}/templates/img/tpl_bundle.jpg?v={VER}", ogtype="website", base=BASE, css=CSS)
           + '<h1 data-l="ui_templates">Excel templates</h1><p class="meta" data-l="ui_templates_s">Built by a practising ESG, HSE and project-controls consultant. Instant download.</p>'
           + '<div class="cta"><strong>Not sure which template fits?</strong> Start with a free readiness checklist, or tell me your deadline on a free 20-minute call.<br>'
           + '<a class="btn" href="/supplier-esg-questionnaire/#free-checklist">Get a free checklist</a>'
           + '<a class="btn b2" href="/?enquiry=Template%20advice#contact">Ask which template fits</a></div>'
           + '<p>Not sure where to start? Work the ladder: take the <strong>free checklist</strong> for your situation, '
             'use the matching <strong>template or named bundle</strong> below, then book the named '
             '<strong>fixed-scope diagnostic</strong> on that page if you want your draft checked before a deadline. '
             'Start from your situation at the foot of this page.</p>' 
           + f'<div class="list">{cards}</div>'
           + ("<h2>Start from your situation</h2><ul>" + "".join(
               f'<li><a href="/{p["slug"]}/">{html.escape(p["title"])}</a></li>' for p in load_personas()) + "</ul>"
              if load_personas() else "")
           + FOOT.format(year=year, i18n=I18N_JSON))
    open(os.path.join(TPL, "index.html"), "w", encoding="utf-8").write(idx)


def build_gis(year):
    spec_f = os.path.join(ROOT, "content", "gis_services.json")
    if not os.path.exists(spec_f):
        return
    g = json.load(open(spec_f, encoding="utf-8"))
    out = os.path.join(ROOT, "site", "gis")
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "img"))
    src = os.path.join(ROOT, "content", "gis")
    for f in os.listdir(src) if os.path.isdir(src) else []:
        shutil.copy(os.path.join(src, f), os.path.join(out, "img", f))
    url = BASE + "/gis/"
    gal = "".join(f'<figure><a href="/gis/img/{k}.jpg"><img src="/gis/img/{k}.jpg" alt="{html.escape(c)}" loading="lazy"></a>'
                  f'<figcaption>{html.escape(c)}</figcaption></figure>' for k, c in g["gallery"])
    groups = "".join(f'<h2>{html.escape(gr["name"])}</h2><div class="svc">' + "".join(
        f'<div class="sv"><h3>{html.escape(a)}</h3><p>{html.escape(b)}</p></div>' for a, b in gr["items"]) + "</div>" for gr in g["groups"])
    faq = [("What do I receive?", "Maps as high-resolution images and PDF, the GIS data (GeoPackage or shapefile), the tables behind the maps and a short method note with sources."),
           ("Which software do you use?", g["tools"] + "."),
           ("Can you work with our data and standards?", "Yes: your CAD, survey and site data, your coordinate system and your report template."),
           ("How do we start?", "A free 20-minute call, then a fixed written quote within one working day.")]
    schema = ld({"@context": "https://schema.org", "@graph": [
        {"@type": "Service", "name": g["title"], "serviceType": "GIS mapping and spatial analysis", "description": g["description"],
         "provider": PERSON, "areaServed": "Worldwide", "url": url},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                                                        {"@type": "ListItem", "position": 2, "name": "GIS services", "item": url}]}]})
    css = ('<style>.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px;margin:22px 0}'
           '.gal figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden}'
           '.gal img{width:100%;display:block}.gal figcaption{padding:10px 12px;font-size:.9em;font-weight:600;color:var(--link)}'
           '.svc{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px;margin:12px 0 8px}'
           '.sv{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}.sv h3{margin:0 0 6px;font-size:1.02em;color:var(--link)}'
           '.sv p{margin:0;font-size:.93em;color:var(--mute)}main{max-width:1100px}</style>')
    page = (head(extra=schema + css, title=html.escape(g["title"]) + " | Rasool Bux Khoso", desc=html.escape(g["description"]), url=url,
                 img=f"{BASE}/gis/img/{g['gallery'][0][0]}.jpg", ogtype="website", base=BASE, css=CSS)
            + f'<article><p class="meta">Services · GIS</p><h1>{html.escape(g["title"])}</h1><p>{html.escape(g["intro"])}</p>'
            + '<div class="cta"><a class="btn" href="/#contact">Free 20-min call</a><a class="btn b2" href="mailto:info@rasoolbuxkhoso.com?subject=GIS%20project">Email your project</a></div>'
            + '<h2>Recent examples</h2><p class="meta">Click a map to open it full size. Examples marked as method demonstrations use synthetic layers; boundaries and public datasets are real.</p>'
            + f'<div class="gal">{gal}</div>' + groups
            + f'<h2>Tools and data</h2><p>{html.escape(g["tools"])}.</p><h2>Questions</h2>'
            + "".join(f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" for q, a in faq)
            + '<div class="cta"><strong>Have a site, a route or a portfolio to map?</strong> Send the location and the question you need answered; '
            + 'you get a fixed written quote within one working day.<br><a class="btn" href="/#contact">Start with a free call</a></div></article>'
            + FOOT.format(year=year, i18n=I18N_JSON))
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page)


PERSONA_FILE = os.path.join(ROOT, "content", "personas.json")


def load_personas():
    if not os.path.exists(PERSONA_FILE):
        return []
    return json.load(open(PERSONA_FILE, encoding="utf-8")).get("personas", [])


def build_personas(posts, year):
    """Persona landing pages (content/personas.json -> site/<slug>/): problem/deadline, free
    checklist, matching templates from products.json, named diagnostic, enquiry CTA.
    No prices on these pages, same rule as blog/pins/LinkedIn."""
    personas = load_personas()
    # free checklist PDFs: content/checklists/*.pdf -> site/checklists/
    src = os.path.join(ROOT, "content", "checklists")
    if os.path.isdir(src):
        dst = os.path.join(ROOT, "site", "checklists")
        os.makedirs(dst, exist_ok=True)
        for f in os.listdir(src):
            if f.endswith(".pdf"):
                shutil.copy(os.path.join(src, f), os.path.join(dst, f))
            elif f.endswith(".pdf.b64"):
                # PDFs are committed base64-encoded (text-only pushes); decode at build.
                raw = base64.b64decode(open(os.path.join(src, f), encoding="utf-8").read())
                open(os.path.join(dst, f[:-4]), "wb").write(raw)
    by_key = {p["key"]: p for p in PRODUCTS}
    post_by_slug = {p["slug"]: p for p in posts}
    for per in personas:
        slug = per["slug"]
        url = f"{BASE}/{slug}/"
        prods = [by_key[k] for k in per.get("products", []) if k in by_key]
        img = f"{BASE}/templates/img/tpl_{prods[0]['key']}.jpg?v={VER}" if prods else ""
        cards = "".join(f'<a class="card" href="/templates/{p["slug"]}/">'
                        + f'<img src="/templates/img/tpl_{p["key"]}.jpg?v={VER}" width="1200" height="630" alt="{html.escape(p["title"])}" loading="lazy">'
                        + f'<div><h3>{html.escape(p["title"])}</h3><p>{html.escape(p["description"])}</p></div></a>' for p in prods)
        guides = [post_by_slug[g] for g in per.get("guides", []) if g in post_by_slug]
        gl = ("<h2>Free guides</h2><ul>" + "".join(
            f'<li><a href="/blog/{q["slug"]}/">{html.escape(q["title"])}</a></li>' for q in guides) + "</ul>") if guides else ""
        others = "".join(f'<li><a href="/{o["slug"]}/">{html.escape(o["title"])}</a></li>'
                         for o in personas if o["slug"] != slug)
        subj = html.escape(per.get("enquiry_subject", "Enquiry").replace(" ", "%20"))
        chk_subj = html.escape(("Checklist: " + per.get("enquiry_subject", "Enquiry")).replace(" ", "%20"))
        body = html.escape("Deadline:%0D%0AWhat I have so far:%0D%0AWhat I need:")
        diag = per["diagnostic"]
        bnd = per.get("bundle") or {}
        bprods = [by_key[k] for k in bnd.get("products", []) if k in by_key]
        bundle_html = ""
        if bnd.get("name") and bprods:
            links = " + ".join(f'<a href="/templates/{bp["slug"]}/">{html.escape(bp["title"])}</a>' for bp in bprods)
            bundle_html = (f'<h2 id="bundle">Step 2b — {html.escape(bnd["name"])}</h2>'
                           f'<p>{links}</p><p>{html.escape(bnd.get("text", ""))}</p>')
        schema = ld({"@context": "https://schema.org", "@graph": [
            {"@type": "Service", "name": diag["name"], "description": per["description"],
             "provider": PERSON, "areaServed": "Worldwide", "url": url},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                {"@type": "ListItem", "position": 2, "name": per["title"], "item": url}]}]})
        page = (head(extra=schema, title=html.escape(per["title"]) + " | Rasool Bux Khoso",
                     desc=html.escape(per["description"]), url=url, img=img, ogtype="website", base=BASE, css=CSS)
                + f'<article><p class="meta">{html.escape(per["kicker"])}</p><h1>{html.escape(per["title"])}</h1>'
                + "".join(f"<p>{html.escape(t)}</p>" for t in per["problem"])
                + f'<h2>The deadline</h2><p>{html.escape(per["deadline"])}</p>'
                + f'<div class="cta" id="free-checklist"><strong>Step 1 — {html.escape(per["checklist_title"])}</strong><ul>'
                + "".join(f"<li>{html.escape(c)}</li>" for c in per["checklist"]) + "</ul>"
                + f'<a class="btn" href="{html.escape(per["lead_magnet"]["href"])}">{html.escape(per["lead_magnet"]["label"])}</a>'
                + f'<a class="btn b2" href="mailto:info@rasoolbuxkhoso.com?subject={chk_subj}&body={body}">Ask about this checklist</a></div>'
                + f'<h2>Step 2 — Templates that do the heavy lifting</h2><div class="list">{cards}</div>'
                + bundle_html
                + f'<h2 id="diagnostic">Step 3 — {html.escape(diag["name"])} (fixed-scope diagnostic)</h2><p>{html.escape(diag["text"])}</p>'
                + '<p class="meta">Every deliverable is traceable: sources cited, formulas visible, assumptions written down. '
                  'See <a href="/#portfolio">nine example deliverables you can try live</a> before you enquire.</p>'
                + '<div class="cta"><strong>Start with a free 20-minute call.</strong> '
                + 'You get a fixed written quote within one working day if you want the work done for you.<br>'
                + f'<a class="btn" href="/?enquiry={subj}#contact">Book the free call</a>'
                + f'<a class="btn b2" href="mailto:info@rasoolbuxkhoso.com?subject={subj}&body={body}">Email your enquiry</a></div>'
                + gl + f"<h2>Other situations I help with</h2><ul>{others}</ul></article>"
                + FOOT.format(year=year, i18n=I18N_JSON))
        out = os.path.join(ROOT, "site", slug)
        os.makedirs(out, exist_ok=True)
        open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page)
    if personas:
        print(f"built {len(personas)} persona pages")


def build_pin_feeds():
    """Pinterest RSS feeds: scripts/pin_feeds.py (pins appear in the feeds at their US peak release times)."""
    import pin_feeds
    print("pins listed in feeds:", pin_feeds.build())


def build_sitemap(posts):
    urls = [(BASE + "/", None, "1.0"), (BASE + "/blog/", posts[0]["dt"].strftime("%Y-%m-%d") if posts else None, "0.8"),
            (BASE + "/templates/", None, "0.9")]
    urls += [(f"{BASE}/templates/{p['slug']}/", None, "0.9") for p in PRODUCTS]
    urls += [(BASE + "/gis/", None, "0.9")]
    urls += [(f"{BASE}/{p['slug']}/", None, "0.9") for p in load_personas()]
    urls += [(f"{BASE}/blog/{p['slug']}/", (p.get("updated") or p["dt"].strftime("%Y-%m-%d")).strip(), "0.7") for p in posts]
    urls += [(BASE + "/privacy.html", None, "0.2")]
    today = dt.date.today().isoformat()
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
           + "".join(f"<url><loc>{u}</loc><lastmod>{m or today}</lastmod><priority>{pr}</priority></url>" for u, m, pr in urls)
           + "</urlset>")
    open(os.path.join(ROOT, "site", "sitemap.xml"), "w", encoding="utf-8").write(xml)
    open(os.path.join(ROOT, "site", "robots.txt"), "w", encoding="utf-8").write(
        "User-agent: *\nDisallow: /_deploy/\nDisallow: /_hooks/\nAllow: /\n\nSitemap: " + BASE + "/sitemap.xml\n")


if __name__ == "__main__":
    build()
