#!/usr/bin/env python3
"""Assemble les chapitres Markdown et génère la formation HTML imprimable + le .md complet."""
from pathlib import Path
from html import escape, unescape
import json
import re
import markdown

from catalog import CATALOG, CATEGORIES, category_label, catalog_json, escape_attr, search_text

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT_HTML = ROOT / "formation-devsecops.html"
OUT_INDEX = ROOT / "index.html"
OUT_MD = ROOT / "formation-devsecops.md"
OUT_DIR = ROOT / "modules"

CSS = r"""
:root{
  --navy:#0b1f3a; --navy-2:#14375f; --teal:#0e7c86; --teal-d:#0a5b62;
  --teal-l:#eef8f8; --amber:#9a5b06; --amber-l:#fff7e8; --red:#a4261b;
  --ink:#172033; --muted:#596579; --line:#d9e0ea; --bg:#edf1f6; --code:#f4f7fb;
}
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"Segoe UI",Roboto,"Helvetica Neue",Arial,"Noto Sans",sans-serif;
  font-size:10.8pt;line-height:1.55}
.page{max-width:1060px;margin:0 auto;background:#fff;padding:44px 58px 70px;
  box-shadow:0 12px 44px rgba(10,25,50,.14)}
a{color:var(--teal-d);text-decoration:none}
a:hover{text-decoration:underline}
p{margin:.55em 0}
strong{color:#0c1b30}
code{font-family:"JetBrains Mono","DejaVu Sans Mono",Consolas,"Liberation Mono",monospace;
  font-size:.86em;background:#eef2f8;color:#8a1c2c;padding:1px 4px;border-radius:3px;
  overflow-wrap:anywhere}
pre{background:var(--code);border:1px solid var(--line);border-left:4px solid var(--navy-2);
  border-radius:6px;padding:11px 14px;margin:12px 0;overflow:auto;line-height:1.42}
pre code{background:none;color:#111d33;padding:0;font-size:8.7pt;white-space:pre;
  overflow-wrap:normal;word-break:normal}
kbd{font-family:inherit;font-size:.82em;border:1px solid #b8c2d2;border-bottom-width:2px;
  border-radius:4px;padding:1px 5px;background:#f7f9fc}
hr{border:none;border-top:1px solid var(--line);margin:26px 0}

/* Couverture */
.cover{position:relative;overflow:hidden;border-radius:14px;color:#fff;
  background:linear-gradient(140deg,#07162b 0%,#0b2547 48%,#0b5a66 100%);
  padding:58px 54px 42px;min-height:78vh;display:flex;flex-direction:column;justify-content:space-between}
.cover:before{content:"";position:absolute;right:-120px;top:-140px;width:460px;height:460px;
  border-radius:50%;background:radial-gradient(circle,rgba(38,198,208,.42),rgba(38,198,208,0) 68%)}
.cover:after{content:"";position:absolute;left:-80px;bottom:-160px;width:380px;height:380px;
  border-radius:50%;background:radial-gradient(circle,rgba(255,184,77,.20),rgba(255,184,77,0) 70%)}
.cover>*{position:relative;z-index:1}
.eyebrow{display:inline-block;font-size:8.6pt;letter-spacing:.18em;text-transform:uppercase;
  color:#9fe6ec;border:1px solid rgba(159,230,236,.45);border-radius:999px;padding:5px 12px}
.cover-title{font-size:40pt;line-height:1.02;margin:26px 0 0;font-weight:800;letter-spacing:-.02em;
  break-before:auto !important;background:none;border:none;padding:0;color:#fff;text-transform:none}
.cover-title span{color:#7fe0e8}
.cover-sub{font-size:14pt;line-height:1.35;color:#d7e6f3;max-width:680px;margin:16px 0 0;font-weight:400}
.cover-chips{display:flex;flex-wrap:wrap;gap:8px;margin:30px 0}
.chip{font-size:8.8pt;background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.22);
  border-radius:999px;padding:5px 11px;color:#eaf4fb}
.cover-bottom{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;
  border-top:1px solid rgba(255,255,255,.22);padding-top:18px;font-size:9pt;color:#d9e7f2}
.cover-bottom strong{display:block;color:#8fe4ec;text-transform:uppercase;letter-spacing:.08em;
  font-size:7.6pt;margin-bottom:3px}

/* Titres */
h1{font-size:23pt;line-height:1.16;color:#fff;margin:0 0 20px;padding:20px 24px;
  border-radius:10px;background:linear-gradient(115deg,var(--navy) 0%,var(--navy-2) 62%,#0d6a76 100%);
  letter-spacing:-.01em}
h1 .mod{display:block;font-size:8.4pt;letter-spacing:.16em;text-transform:uppercase;
  color:#93e2e9;font-weight:600;margin-bottom:6px}
h2{font-size:15pt;color:var(--navy);margin:26px 0 10px;padding-bottom:5px;
  border-bottom:2px solid #dbe5ef}
h3{font-size:11.8pt;color:var(--teal-d);margin:18px 0 6px}
h4{font-size:10.4pt;color:var(--navy-2);margin:14px 0 4px}

/* Sommaire */
.toc-page{padding-bottom:12px}
.toc-title{font-size:25pt;font-weight:800;color:var(--navy);letter-spacing:-.02em;margin:0 0 6px}
.toc-intro{color:var(--muted);font-size:9.6pt;margin:0 0 18px}
.toc-list{list-style:none;margin:0;padding:0;counter-reset:toc}
.toc-list>li{padding:9px 0 8px;border-bottom:1px solid #e7edf4}
.toc-list>li>a{font-weight:700;font-size:11.4pt;color:var(--navy)}
.toc-sub{list-style:none;margin:5px 0 0;padding:0 0 0 2px;columns:2;column-gap:30px}
.toc-sub li{font-size:9.3pt;padding:1.5px 0;break-inside:avoid}
.toc-sub a{color:#36506c}
.toc-num{display:inline-block;min-width:1.6em;color:var(--teal);font-weight:700}

/* Encadrés (blockquotes) */
blockquote{margin:14px 0;padding:9px 14px 10px;background:var(--teal-l);
  border-left:4px solid var(--teal);border-radius:0 6px 6px 0;font-size:9.9pt}
blockquote p{margin:.35em 0}
blockquote ul,blockquote ol{margin:.35em 0 .35em 0;padding-left:1.25em}
blockquote strong:first-child{display:inline-block;color:var(--teal-d);text-transform:uppercase;
  font-size:8.2pt;letter-spacing:.09em;margin-bottom:2px}
blockquote em{color:#2c4159}

/* Tableaux */
table{width:100%;border-collapse:collapse;margin:12px 0 16px;font-size:9pt;line-height:1.42}
thead th{background:var(--navy);color:#fff;text-align:left;padding:7px 8px;font-weight:600;
  font-size:8.5pt;letter-spacing:.02em}
td{border:1px solid var(--line);padding:6px 8px;vertical-align:top}
tbody tr:nth-child(even){background:#f6f9fc}
td code{font-size:8.1pt}

/* Listes */
li{margin:.22em 0}
ol,ul{padding-left:1.35em}
.checklist{list-style:none;padding-left:0}
.checklist li{padding-left:0}

/* Divers */
.small{font-size:9pt;color:var(--muted)}
.tag{display:inline-block;font-size:7.8pt;font-weight:700;text-transform:uppercase;
  letter-spacing:.06em;color:var(--teal-d);background:#e3f3f4;border-radius:4px;padding:1px 6px}
.tp{border:1px solid #cfe0e4;background:#f7fbfb;border-radius:8px;padding:2px 16px 8px;margin:16px 0}
.print-hint{font-size:8.6pt;color:var(--muted);border-top:1px solid var(--line);
  margin-top:26px;padding-top:10px}
.footer-note{font-size:8.4pt;color:var(--muted)}

/* Impression */
@page{size:A4;margin:14mm 13mm 15mm 13mm}
@media print{
  body{background:#fff;font-size:9.9pt}
  .page{max-width:none;margin:0;padding:0;box-shadow:none}
  .no-print{display:none!important}
  .cover{min-height:262mm;border-radius:0;padding:46px 40px 34px;break-after:page;page-break-after:always}
  .cover-title{font-size:38pt}
  h1{break-before:page;page-break-before:always;font-size:21pt;padding:15px 18px;margin-bottom:14px}
  h2,h3,h4{break-after:avoid;page-break-after:avoid}
  h2{font-size:13.5pt;margin-top:20px}
  h3{font-size:11pt}
  table,figure,blockquote{break-inside:avoid;page-break-inside:avoid}
  pre{break-inside:auto;page-break-inside:auto;font-size:8pt}
  pre code{font-size:8pt}
  tr{break-inside:avoid;page-break-inside:avoid}
  thead{display:table-header-group}
  table{font-size:8.5pt}
  .toc-sub{columns:2}
  a{color:inherit;text-decoration:none}
  .tp{break-inside:auto}
}
@media screen and (max-width:760px){
  .page{padding:22px 18px 40px}
  .cover{padding:34px 24px;min-height:auto}
  .cover-title{font-size:29pt}
  .cover-bottom{grid-template-columns:1fr}
  .toc-sub{columns:1}
  h1{font-size:19pt;padding:15px 16px}
}

/* En-tête collant, tiroir de sommaire, confort mobile */
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
[id]{scroll-margin-top:72px}
.topbar{position:sticky;top:0;z-index:60;display:flex;align-items:center;gap:10px;
  padding:8px 16px;background:rgba(255,255,255,.94);backdrop-filter:blur(8px);
  border-bottom:1px solid var(--line);font-size:9.4pt}
.topbar-brand{font-weight:800;color:var(--navy);letter-spacing:-.01em;white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis;flex:1;min-width:0}
.topbar-brand small{font-weight:500;color:var(--muted);margin-left:6px}
.topbar-actions{display:flex;align-items:center;gap:6px;flex-shrink:0}
.topbar button,.topbar a.btn{font:inherit;font-size:9pt;border:1px solid var(--line);
  background:#fff;color:var(--navy);border-radius:7px;padding:6px 10px;cursor:pointer;
  text-decoration:none;white-space:nowrap}
.topbar button:hover,.topbar a.btn:hover{background:var(--teal-l);border-color:var(--teal)}
.menu-btn{display:none}
.progress{position:fixed;top:0;left:0;height:3px;width:100%;z-index:70;
  background:linear-gradient(90deg,var(--teal),#26c6d0);transform:scaleX(0);transform-origin:0 50%}
.toc-box{border:1px solid var(--line);border-radius:10px;padding:8px 16px 12px;background:#fbfdff}
.toc-box>summary{cursor:pointer;font-weight:700;color:var(--navy);padding:8px 0;
  font-size:11pt;list-style-position:inside}
.toc-box[open]>summary{border-bottom:1px solid #e7edf4;margin-bottom:8px}
.table-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:12px 0 16px;border-radius:4px}
.table-wrap>table{margin:0}
.back-top{position:fixed;right:14px;bottom:16px;z-index:55;display:grid;place-items:center;
  width:42px;height:42px;border-radius:50%;background:var(--navy);color:#fff;
  font-size:17px;text-decoration:none;box-shadow:0 6px 18px rgba(10,25,50,.28);
  opacity:0;pointer-events:none;transform:translateY(8px);transition:opacity .2s,transform .2s}
.back-top.show{opacity:1;pointer-events:auto;transform:none}

.drawer-overlay{position:fixed;inset:0;background:rgba(7,22,43,.45);z-index:80;
  opacity:0;pointer-events:none;transition:opacity .2s}
.drawer-overlay.show{opacity:1;pointer-events:auto}
.toc-drawer{position:fixed;top:0;left:0;bottom:0;width:min(88vw,380px);z-index:90;
  background:#fff;box-shadow:0 0 40px rgba(7,22,43,.3);transform:translateX(-102%);
  transition:transform .22s ease;display:flex;flex-direction:column}
.toc-drawer.open{transform:none}
.drawer-head{display:flex;align-items:center;justify-content:space-between;gap:10px;
  padding:12px 16px;border-bottom:1px solid var(--line);background:var(--navy);color:#fff}
.drawer-head strong{font-size:11pt}
.drawer-head button{font:inherit;font-size:16px;line-height:1;background:rgba(255,255,255,.12);
  color:#fff;border:1px solid rgba(255,255,255,.3);border-radius:8px;padding:6px 10px;cursor:pointer}
.drawer-body{overflow-y:auto;padding:8px 16px 28px;overscroll-behavior:contain}
.drawer-body .toc-list>li{padding:6px 0}
.drawer-body .toc-list>li>a{font-size:10pt;display:block;padding:4px 0}
.drawer-body .toc-sub{display:block;columns:1;margin-top:2px}
.drawer-body .toc-sub li{font-size:9pt;padding:3px 0}
.drawer-body a{color:var(--navy)}
.drawer-body .toc-sub a{color:#36506c}
body.drawer-open{overflow:hidden}

@media screen and (max-width:900px){
  body{font-size:16px;line-height:1.62}
  .page{padding:18px 16px 56px;box-shadow:none}
  .topbar{padding:8px 12px}
  .menu-btn{display:inline-flex;align-items:center;gap:6px}
  .toc-page{padding-bottom:4px}
  .toc-sub{display:none}
  h1{font-size:24px;line-height:1.2;padding:16px 16px;margin-bottom:16px;border-radius:8px}
  h2{font-size:20px;line-height:1.25;margin:30px 0 10px}
  h3{font-size:17px;line-height:1.3;margin:22px 0 8px}
  h4{font-size:16px}
  p{margin:.75em 0}
  ul,ol{padding-left:1.25em}
  li{margin:.35em 0}
  blockquote{padding:12px 14px;margin:16px 0;font-size:15.5px}
  blockquote strong:first-child{font-size:11px}
  code{font-size:.88em;padding:2px 4px}
  pre{padding:12px;border-radius:6px}
  pre code{font-size:12.5px;line-height:1.5}
  .table-wrap{margin:14px -4px 18px;padding-bottom:4px}
  .table-wrap>table{min-width:560px;font-size:13px;line-height:1.45}
  thead th{padding:8px 9px;font-size:12px}
  td{padding:8px 9px}
  td code{font-size:12px}
  .cover{min-height:auto;padding:36px 22px 28px;border-radius:10px}
  .cover-title{font-size:34px}
  .cover-sub{font-size:15px}
  .cover-chips{gap:6px;margin:22px 0}
  .chip{font-size:12px;padding:5px 10px}
  .cover-bottom{grid-template-columns:1fr;gap:12px;font-size:13px}
  .toc-title{font-size:26px}
  .toc-box{padding:6px 14px 8px}
  .toc-box>summary{font-size:17px;padding:12px 0}
  .back-top{width:46px;height:46px;right:12px;bottom:14px;font-size:19px}
  a.btn{display:none}
}
@media screen and (max-width:900px) and (min-width:561px){
  .table-wrap>table{min-width:0}
}
@media (prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  *{transition:none!important;animation:none!important}
}
@media print{
  .topbar,.toc-drawer,.drawer-overlay,.back-top,.progress{display:none!important}
  pre code{white-space:pre-wrap;word-break:break-word;overflow-wrap:anywhere}
  .table-wrap{overflow:visible}
  .toc-box{border:none;padding:0;background:none}
  .toc-box>summary{display:none}
  .toc-sub{display:block}
  [id]{scroll-margin-top:0}
}
"""

MULTI_CSS = r"""
/* Version éclatée par chapitre */
.topbar-brand{text-decoration:none}
.home-hero{min-height:auto;padding:44px 44px 34px}
.home-hero .cover-title{font-size:34pt}
.home-hero .cover-sub{font-size:12.5pt}
.chapter-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:18px 0 22px}
.chapter-card{display:flex;flex-direction:column;gap:5px;border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:#fbfdff;color:var(--ink);transition:border-color .15s,box-shadow .15s,transform .15s}
.chapter-card:hover{border-color:var(--teal);box-shadow:0 6px 18px rgba(10,25,50,.08);text-decoration:none;transform:translateY(-1px)}
.card-kicker{font-size:8.2pt;letter-spacing:.12em;text-transform:uppercase;color:var(--teal-d);font-weight:700}
.chapter-card strong{font-size:11.5pt;line-height:1.3;color:var(--navy)}
.card-meta{font-size:8.8pt;color:var(--muted)}
.breadcrumb{font-size:9pt;color:var(--muted);margin:0 0 14px}
.breadcrumb a{color:var(--teal-d)}
.chapter-toc{margin:0 0 20px}
.chapter-toc-list{list-style:none;margin:0;padding:0;columns:2;column-gap:28px}
.chapter-toc-list li{font-size:9.2pt;padding:2px 0;break-inside:avoid}
.chapter-toc-list a{color:#36506c}
.pager{display:flex;justify-content:space-between;gap:12px;margin:34px 0 0;border-top:1px solid var(--line);padding-top:16px}
.pager a{display:flex;flex-direction:column;gap:3px;border:1px solid var(--line);border-radius:9px;padding:10px 14px;background:#fbfdff;max-width:48%;font-weight:700;color:var(--navy);font-size:10pt}
.pager a:hover{border-color:var(--teal);text-decoration:none;background:var(--teal-l)}
.pager small{font-weight:500;color:var(--muted);font-size:8pt;text-transform:uppercase;letter-spacing:.08em}
.pager .next{text-align:right;margin-left:auto}
@media screen and (max-width:760px){
  .chapter-grid{grid-template-columns:1fr}
  .chapter-toc-list{columns:1}
  .pager{flex-direction:column}
  .pager a{max-width:none}
  .pager .next{text-align:left}
}
@media screen and (max-width:900px){
  .home-hero{padding:32px 22px 26px}
  .home-hero .cover-title{font-size:30pt}
  .home-hero .cover-sub{font-size:15px}
  .chapter-card strong{font-size:16px}
  .card-kicker{font-size:11px}
  .card-meta{font-size:12.5px}
  .breadcrumb{font-size:13px}
  .chapter-toc-list li{font-size:14.5px}
  .pager a{font-size:15px}
  .pager small{font-size:11px}
}
@media print{
  .home-hero,.chapter-grid,.pager,.breadcrumb,.chapter-toc{display:none!important}
  body.multi h1{break-before:auto;page-break-before:auto}
}
.course-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:20px 0 26px}
.course-card{display:flex;flex-direction:column;gap:10px;border:1px solid var(--line);border-radius:12px;padding:20px 20px 18px;background:#fbfdff}
.course-card h3{margin:0;font-size:15pt;color:var(--navy);line-height:1.25}
.course-card p{margin:0;color:#33445c;font-size:9.8pt}
.course-tags{display:flex;flex-wrap:wrap;gap:6px;margin:2px 0}
.course-tag{font-size:8.2pt;background:var(--teal-l);color:var(--teal-d);border:1px solid #cfe0e4;border-radius:999px;padding:3px 9px;font-weight:600}
.course-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:auto;padding-top:8px}
.course-actions a{font-size:9.4pt;border:1px solid var(--line);border-radius:8px;padding:7px 11px;background:#fff;color:var(--navy);font-weight:700}
.course-actions a:hover{border-color:var(--teal);background:var(--teal-l);text-decoration:none}
.course-actions a.primary{background:var(--navy);color:#fff;border-color:var(--navy)}
.course-actions a.primary:hover{background:var(--navy-2)}
.course-note{font-size:9pt;color:var(--muted);margin-top:4px}
@media screen and (max-width:760px){.course-grid{grid-template-columns:1fr}}
@media screen and (max-width:900px){.course-card h3{font-size:20px}.course-card p{font-size:15.5px}.course-tag{font-size:12px}.course-actions a{font-size:14px;padding:9px 13px}.course-note{font-size:14px}}
"""

CATALOG_CSS = r"""
[hidden]{display:none!important}
.catalog-tools{display:flex;flex-direction:column;gap:12px;margin:20px 0 18px}
.catalog-search{display:flex;align-items:center;gap:8px;border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:#fff;max-width:620px}
.catalog-search:focus-within{border-color:var(--teal);box-shadow:0 0 0 3px rgba(14,124,134,.12)}
.catalog-search svg{flex:0 0 auto;width:18px;height:18px;color:var(--muted)}
.catalog-search input{width:100%;border:0;outline:0;font:inherit;font-size:9.6pt;color:var(--ink);background:transparent}
.catalog-search input::placeholder{color:#7a8799}
.filter-chips{display:flex;flex-wrap:wrap;gap:7px}
.filter-chip{font:inherit;font-size:8.6pt;font-weight:700;border:1px solid var(--line);border-radius:999px;padding:6px 11px;background:#fff;color:var(--navy);cursor:pointer;display:inline-flex;align-items:center;gap:6px}
.filter-chip:hover{border-color:var(--teal);background:var(--teal-l)}
.filter-chip.active{background:var(--navy);border-color:var(--navy);color:#fff}
.filter-chip span{font-weight:600;opacity:.72}
.catalog-count{font-size:8.8pt;color:var(--muted);margin:0}
.catalog-empty{font-size:10pt;color:var(--muted);border:1px dashed var(--line);border-radius:10px;padding:22px;text-align:center}
.catalog-search-label{font-size:8.6pt;font-weight:700;color:var(--navy);margin-bottom:2px;display:block}
.menu-search-wrap{padding:12px 14px 10px;border-bottom:1px solid var(--line);background:#fbfdff}
.menu-search{width:100%;border:1px solid var(--line);border-radius:8px;padding:8px 10px;font:inherit;font-size:9.2pt;color:var(--ink);background:#fff;outline:0}
.menu-search:focus{border-color:var(--teal);box-shadow:0 0 0 3px rgba(14,124,134,.1)}
.menu-group{border-bottom:1px solid var(--line);padding:0}
.menu-group summary{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:11px 14px;font-size:9.2pt;font-weight:800;color:var(--navy);cursor:pointer;list-style:none}
.menu-group summary::-webkit-details-marker{display:none}
.menu-group summary:before{content:"+";display:inline-block;width:12px;font-weight:700;color:var(--teal)}
.menu-group[open] summary:before{content:"−"}
.menu-group summary span:first-child{flex:1}
.menu-count{font-size:8pt;font-weight:600;color:var(--muted);background:#eef3f8;border-radius:999px;padding:2px 8px}
.menu-list{list-style:none;margin:0;padding:0 0 8px}
.menu-list li{display:flex;align-items:baseline;justify-content:space-between;gap:8px;padding:0}
.menu-list a{display:block;flex:1;padding:7px 14px 7px 28px;font-size:9pt;line-height:1.3;color:var(--ink);border-left:2px solid transparent}
.menu-list a:hover{background:var(--teal-l);color:var(--teal-d);text-decoration:none;border-left-color:var(--teal)}
.menu-kind{font-size:7.8pt;color:var(--muted);padding-right:14px;white-space:nowrap}
.menu-empty{padding:18px 14px;font-size:9pt;color:var(--muted)}
@media screen and (max-width:900px){
  .catalog-search input{font-size:15px}
  .filter-chip{font-size:12px;padding:7px 12px}
  .catalog-count{font-size:13px}
  .catalog-search-label{font-size:12px}
  .menu-search{font-size:14px;padding:10px}
  .menu-group summary{font-size:13px;padding:12px 14px}
  .menu-list a{font-size:13px;padding:9px 14px 9px 28px}
  .menu-kind{font-size:11px}
  .menu-count{font-size:11px}
}
"""

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b1f3a">
<meta name="description" content="Formation DevSecOps pour ingénieurs seniors — édition décembre 2026 : supply chain, CI/CD, Kubernetes, cloud, IA, conformité (CRA, NIS2, DORA, AI Act).">
<title>Formation DevSecOps Senior — Édition 2026-2027</title>
<style>__CSS__</style>
</head>
<body id="top">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="index.html">DevSecOps en pratique <small>édition 2026</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
    <a class="btn" href="index.html">Tous les cours</a>
    <a class="btn" href="formation-devsecops-condense.html">Version condensée</a>
    <a class="btn" href="modules/index.html">Par chapitre</a>
    <a class="btn" href="#" onclick="window.print();return false;">Imprimer</a>
  </div>
</nav>
<div class="drawer-overlay" id="drawerOverlay"></div>
<aside class="toc-drawer no-print" id="tocDrawer" aria-label="Sommaire" aria-hidden="true">
  <div class="drawer-head">
    <strong>Sommaire</strong>
    <button type="button" id="closeDrawer" aria-label="Fermer le sommaire">✕</button>
  </div>
  <div class="drawer-body" id="drawerToc"></div>
</aside>
<div class="page">
  <header class="cover">
    <div>
      <span class="eyebrow">Formation technique &middot; Niveau senior</span>
      <h1 class="cover-title">DevSecOps<br><span>en pratique</span></h1>
      <p class="cover-sub">Sécuriser la chaîne de valeur logicielle, du commit à la production &mdash; et au-delà. Menaces 2026, pipelines durcis, provenance, Kubernetes, cloud, IA et conformité européenne.</p>
      <div class="cover-chips">
        <span class="chip">11 modules</span>
        <span class="chip">10 travaux pratiques</span>
        <span class="chip">Examen final</span>
        <span class="chip">Checklists &amp; modèles</span>
        <span class="chip">Édition décembre 2026</span>
      </div>
    </div>
    <div class="cover-bottom">
      <div><strong>Public</strong>DevOps, SRE, platform &amp; security engineers seniors, tech leads, architectes</div>
      <div><strong>Format</strong>Auto-rythmé ou 6 jours en présentiel &middot; ~46 h</div>
      <div><strong>Prérequis</strong>Git, CI/CD, conteneurs, Linux et notions cloud</div>
    </div>
  </header>

  <section class="toc-page">
    <div class="toc-title">Sommaire</div>
    <p class="toc-intro">Les liens sont cliquables à l'écran comme dans le PDF exporté. Sur mobile, le bouton «&nbsp;Sommaire&nbsp;» ouvre le plan en tiroir. Pour imprimer : format A4, marges par défaut, cocher «&nbsp;Imprimer les arrière-plans&nbsp;» (Chrome/Edge) ou activer les couleurs d'arrière-plan (Firefox). Version condensée : <a href="formation-devsecops-condense.html">parcours essentiel en 2 à 4 heures</a> ; version éclatée par chapitre : <a href="modules/index.html">sommaire par module</a>.</p>
    <details class="toc-box" open>
      <summary>Sommaire complet</summary>
      __TOC__
    </details>
  </section>

  <main class="content">
__BODY__
  </main>

  <p class="print-hint"><strong>Formation DevSecOps Senior &mdash; édition décembre 2026.</strong> Les outils, versions et échéances réglementaires évoluent vite : chaque chapitre indique les sources de référence à vérifier avant une utilisation en production ou en audit. Ce document est un support pédagogique, pas un avis juridique.</p>
</div>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
__SCRIPT__
</body>
</html>
"""


SCRIPT = """<script>
(function () {
  var doc = document.documentElement;
  var bar = document.getElementById('progress');
  var toTop = document.getElementById('toTop');
  function onScroll() {
    var max = doc.scrollHeight - doc.clientHeight;
    var p = max > 0 ? Math.min(1, Math.max(0, doc.scrollTop / max)) : 0;
    if (bar) bar.style.transform = 'scaleX(' + p + ')';
    if (toTop) toTop.classList.toggle('show', doc.scrollTop > 650);
  }
  window.addEventListener('scroll', onScroll, {passive: true});
  onScroll();

  var box = document.querySelector('.toc-box');
  if (box && window.matchMedia('(max-width: 900px)').matches) box.open = false;

  var btn = document.getElementById('menuBtn');
  var drawer = document.getElementById('tocDrawer');
  var overlay = document.getElementById('drawerOverlay');
  var closeBtn = document.getElementById('closeDrawer');
  var target = document.getElementById('drawerToc');
  var src = document.querySelector('.toc-box .toc-list');
  if (src && target && !target.children.length) target.appendChild(src.cloneNode(true));

  function openDrawer() {
    if (!drawer) return;
    drawer.classList.add('open');
    drawer.setAttribute('aria-hidden', 'false');
    if (overlay) overlay.classList.add('show');
    if (btn) btn.setAttribute('aria-expanded', 'true');
    document.body.classList.add('drawer-open');
  }
  function closeDrawer() {
    if (!drawer) return;
    drawer.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
    if (overlay) overlay.classList.remove('show');
    if (btn) btn.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('drawer-open');
  }
  if (btn) btn.addEventListener('click', openDrawer);
  if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
  if (overlay) overlay.addEventListener('click', closeDrawer);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeDrawer();
  });
  if (target) target.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('a')) closeDrawer();
  });
  window.addEventListener('resize', function () {
    if (window.innerWidth > 900) closeDrawer();
  });
})();
</script>"""


MULTI_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b1f3a">
<meta name="description" content="__DESCRIPTION__">
<title>__TITLE__</title>
<style>__CSS__</style>
</head>
<body id="top" class="multi">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="../index.html">DevSecOps en pratique <small>édition 2026</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
    <a class="btn" href="../index.html">Tous les cours</a>
    <a class="btn" href="../formation-devsecops-condense.html">Version condensée</a>
    <a class="btn" href="../formation-devsecops.html">Version complète</a>
    <a class="btn" href="#" onclick="window.print();return false;">Imprimer</a>
  </div>
</nav>
<div class="drawer-overlay" id="drawerOverlay"></div>
<aside class="toc-drawer no-print" id="tocDrawer" aria-label="Sommaire" aria-hidden="true">
  <div class="drawer-head">
    <strong>Sommaire du cours</strong>
    <button type="button" id="closeDrawer" aria-label="Fermer le sommaire">✕</button>
  </div>
  <div class="drawer-body" id="drawerToc">__DRAWER_TOC__</div>
</aside>
<div class="page">
  <main class="content chapter-page">
__BODY__
__PAGER__
  </main>
  <p class="print-hint"><strong>Formation DevSecOps Senior &mdash; édition décembre 2026.</strong> Support pédagogique, pas un avis juridique. Vérifiez les sources primaires avant toute utilisation en production ou en audit.</p>
</div>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
__SCRIPT__
</body>
</html>
"""


MULTI_LANDING_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b1f3a">
<meta name="description" content="Formation DevSecOps pour ingénieurs seniors — édition décembre 2026 : sommaire par chapitre (supply chain, CI/CD, Kubernetes, cloud, IA, conformité).">
<title>Formation DevSecOps Senior — Sommaire par chapitre</title>
<style>__CSS__</style>
</head>
<body id="top" class="multi">
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="index.html">DevSecOps en pratique <small>édition 2026</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
    <a class="btn" href="../index.html">Tous les cours</a>
    <a class="btn" href="../formation-devsecops-condense.html">Version condensée (2-4 h)</a>
    <a class="btn" href="../formation-devsecops.html">Version complète (une page)</a>
  </div>
</nav>
<div class="drawer-overlay" id="drawerOverlay"></div>
<aside class="toc-drawer no-print" id="tocDrawer" aria-label="Sommaire" aria-hidden="true">
  <div class="drawer-head">
    <strong>Sommaire du cours</strong>
    <button type="button" id="closeDrawer" aria-label="Fermer le sommaire">✕</button>
  </div>
  <div class="drawer-body" id="drawerToc">__DRAWER_TOC__</div>
</aside>
<div class="page">
  <header class="cover home-hero">
    <div>
      <span class="eyebrow">Formation technique &middot; Niveau senior</span>
      <h1 class="cover-title">DevSecOps<br><span>en pratique</span></h1>
      <p class="cover-sub">Sécuriser la chaîne de valeur logicielle, du commit à la production &mdash; et au-delà. Commencez par la version condensée, choisissez un chapitre ci-dessous, ou parcourez la version complète en une seule page.</p>
      <div class="cover-chips">
        <span class="chip">11 modules</span>
        <span class="chip">10 travaux pratiques</span>
        <span class="chip">Examen final</span>
        <span class="chip">Annexes A-G</span>
        <span class="chip">Édition décembre 2026</span>
      </div>
    </div>
    <div class="cover-bottom">
      <div><strong>Public</strong>DevOps, SRE, platform &amp; security engineers seniors, tech leads, architectes</div>
      <div><strong>Format</strong>6 jours en présentiel ou auto-rythmé &middot; ~46 h</div>
      <div><strong>Versions</strong><a href="../formation-devsecops-condense.html" style="color:#8fe4ec">Condensée (2-4 h)</a> &middot; <a href="../formation-devsecops.html" style="color:#8fe4ec">Complète (une page)</a></div>
    </div>
  </header>
  <section>
    <p class="small" style="margin-top:20px">Pour une première lecture, commencez par la <a href="../formation-devsecops-condense.html">version condensée</a> : chaque chapitre renvoie aux sections correspondantes du cours complet. Un chapitre par page, avec navigation précédent/suivant et sommaire complet dans le tiroir. Pour imprimer l'ensemble, utilisez la version complète.</p>
    __CARDS__
  </section>
</div>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
__SCRIPT__
</body>
</html>
"""


CONDENSED_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b1f3a">
<meta name="description" content="__DESCRIPTION__">
<title>__TITLE__</title>
<style>__CSS__</style>
</head>
<body id="top" class="multi">
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="index.html">DevSecOps en pratique <small>édition 2026</small></a>
  <div class="topbar-actions">
    <a class="btn" href="index.html">Tous les cours</a>
    <a class="btn" href="modules/index.html">Par chapitre</a>
    <a class="btn" href="formation-devsecops.html">Cours complet</a>
    <a class="btn" href="#" onclick="window.print();return false;">Imprimer</a>
  </div>
</nav>
<div class="page">
  <main class="content chapter-page">
__BODY__
  </main>
  <p class="print-hint"><strong>Formation DevSecOps Senior &mdash; édition décembre 2026.</strong> Version condensée : chaque chapitre renvoie aux sections correspondantes du cours complet.</p>
</div>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
</body>
</html>
"""


PLATFORM_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b1f3a">
<meta name="description" content="Ingénierie en pratique — plateforme de formations techniques pour ingénieurs seniors : CPU et HFT, mémoire Linux et cgroups, Rust, DevSecOps, Kubernetes Networking et CKNE, sécurité Kubernetes et CKS, performance et systèmes.">
<title>Ingénierie en pratique — Formations techniques senior</title>
<style>__CSS__</style>
</head>
<body id="top" class="multi">
<nav class="topbar no-print" aria-label="Navigation du site">
  <a class="topbar-brand" href="index.html">Ingénierie en pratique <small>plateforme de formation</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Catalogue</button>
  </div>
</nav>
<div class="drawer-overlay" id="drawerOverlay"></div>
<aside class="toc-drawer no-print" id="tocDrawer" aria-label="Sommaire des cours" aria-hidden="true">
  <div class="drawer-head">
    <strong>Les cours</strong>
    <button type="button" id="closeDrawer" aria-label="Fermer le sommaire">✕</button>
  </div>
  <div class="drawer-body" id="drawerToc">__SITE_MENU__</div>
</aside>
<div class="page">
  <header class="cover home-hero">
    <div>
      <span class="eyebrow">Plateforme de formation &middot; Niveau senior</span>
      <h1 class="cover-title">Ingénierie<br><span>en pratique</span></h1>
      <p class="cover-sub">Des cours approfondis pour ingénieurs seniors : comprendre les mécanismes, mesurer, expérimenter et produire des preuves. Chaque cours est disponible par chapitre ou en une seule page imprimable.</p>
      <div class="cover-chips">
        <span class="chip">__COURSE_COUNT__ cours</span>
        <span class="chip">__MODULE_COUNT__ modules</span>
        <span class="chip">__TP_COUNT__ travaux pratiques</span>
        <span class="chip">__EXAM_COUNT__ examens finaux</span>
        <span class="chip">Édition décembre 2026</span>
      </div>
    </div>
    <div class="cover-bottom">
      <div><strong>Public</strong>Ingénieurs seniors, SRE, plateforme, sécurité, performance, quant dev</div>
      <div><strong>Format</strong>Auto-rythmé ou sessions intensives &middot; par chapitre ou en une page</div>
      <div><strong>Principe</strong>Mécanismes expliqués, mesures reproductibles, preuves avant l'opinion</div>
    </div>
  </header>
  <section id="catalogue">
    <h2>Cours et parcours</h2>
    <p class="course-note">Le catalogue est généré depuis un index unique : ajouter un cours ou un tutoriel au catalogue suffit pour l'afficher ici, dans le menu et dans la recherche.</p>
    <div class="catalog-tools">
      <label class="catalog-search-label" for="catalogSearch">Rechercher dans le catalogue</label>
      <div class="catalog-search">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-3.5-3.5"></path></svg>
        <input id="catalogSearch" type="search" placeholder="Titre, thème, outil, certification, tag…" autocomplete="off">
      </div>
      <div class="filter-chips" id="categoryFilters" role="group" aria-label="Filtrer par catégorie">__CATEGORY_CHIPS__</div>
      <p class="catalog-count" id="catalogCount" aria-live="polite">__CATALOG_COUNT_LABEL__</p>
    </div>
    <div class="course-grid" id="courseGrid">__CATALOG_CARDS__</div>
    <p class="catalog-empty" id="catalogEmpty" hidden>Aucun cours ne correspond à ces critères. Essayez un autre mot-clé ou une autre catégorie.</p>
    <p class="course-note">La plateforme est conçue pour accueillir des centaines de contenus : chaque formation reste autonome (sources Markdown, chapitres HTML, page complète imprimable) et le menu s'appuie sur un catalogue catégorisé et recherchable.</p>
  </section>
  <p class="print-hint"><strong>Ingénierie en pratique &mdash; édition décembre 2026.</strong> Supports pédagogiques : les versions, mesures et échéances évoluent, vérifiez toujours les sources primaires avant une utilisation en production.</p>
</div>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
__SCRIPT__
</body>
</html>
"""


PORTAL_SCRIPT = """<script>
(function () {
  function norm(value) {
    return String(value || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }

  var grid = document.getElementById('courseGrid');
  if (grid) {
    var cards = Array.prototype.slice.call(grid.querySelectorAll('.course-card'));
    var search = document.getElementById('catalogSearch');
    var count = document.getElementById('catalogCount');
    var empty = document.getElementById('catalogEmpty');
    var chips = Array.prototype.slice.call(document.querySelectorAll('#categoryFilters .filter-chip'));
    var active = 'all';
    function applyCatalog() {
      var terms = norm(search ? search.value : '').trim().split(/\s+/).filter(Boolean);
      var visible = 0;
      cards.forEach(function (card) {
        var haystack = norm(card.getAttribute('data-search') || '');
        var categoryOk = active === 'all' || card.getAttribute('data-category') === active;
        var queryOk = terms.every(function (term) { return haystack.indexOf(term) !== -1; });
        var show = categoryOk && queryOk;
        card.hidden = !show;
        if (show) visible += 1;
      });
      if (count) count.textContent = visible === cards.length
        ? visible + ' contenus'
        : visible + ' contenus sur ' + cards.length;
      if (empty) empty.hidden = visible !== 0;
    }
    chips.forEach(function (chip) {
      chip.addEventListener('click', function () {
        active = chip.getAttribute('data-filter') || 'all';
        chips.forEach(function (other) {
          var on = other === chip;
          other.classList.toggle('active', on);
          other.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        applyCatalog();
      });
    });
    if (search) search.addEventListener('input', applyCatalog);
    applyCatalog();
  }

  var menuSearch = document.getElementById('menuSearch');
  if (menuSearch) {
    var groups = Array.prototype.slice.call(document.querySelectorAll('#siteMenu .menu-group'));
    var menuEmpty = document.getElementById('menuEmpty');
    menuSearch.addEventListener('input', function () {
      var terms = norm(menuSearch.value).trim().split(/\s+/).filter(Boolean);
      var anyGroup = false;
      groups.forEach(function (group) {
        var items = Array.prototype.slice.call(group.querySelectorAll('li[data-search]'));
        var visible = 0;
        items.forEach(function (item) {
          var haystack = norm(item.getAttribute('data-search') || '');
          var ok = terms.every(function (term) { return haystack.indexOf(term) !== -1; });
          item.hidden = !ok;
          if (ok) visible += 1;
        });
        group.hidden = visible === 0;
        if (visible > 0) {
          anyGroup = true;
          if (terms.length) group.open = true;
        }
      });
      if (menuEmpty) menuEmpty.hidden = anyGroup;
    });
  }
})();
</script>"""


def catalog_totals():
    modules = tps = 0
    for course in CATALOG:
        for stat in course["stats"]:
            m = re.match(r"(\d+)\s+modules?", stat)
            if m:
                modules += int(m.group(1))
            m = re.match(r"(\d+)\s+TP", stat)
            if m:
                tps += int(m.group(1))
    exams = sum(1 for course in CATALOG if any("Examen" in s for s in course["stats"]))
    return len(CATALOG), modules, tps, exams


def render_category_chips():
    out = [
        f'<button type="button" class="filter-chip active" data-filter="all" aria-pressed="true">'
        f'Tous <span>{len(CATALOG)}</span></button>'
    ]
    for category in CATEGORIES:
        count = sum(1 for course in CATALOG if course["category"] == category["id"])
        if not count:
            continue
        out.append(
            f'<button type="button" class="filter-chip" data-filter="{escape_attr(category["id"])}" '
            f'aria-pressed="false">{escape(category["label"])} <span>{count}</span></button>'
        )
    return "\n".join(out)


def render_catalog_cards():
    out = []
    for course in CATALOG:
        search = escape_attr(search_text(course))
        category = escape_attr(course["category"])
        kind = escape(course["kind"])
        label = escape(category_label(course["category"]))
        stats = "".join(f'<span class="course-tag">{escape(s)}</span>' for s in course["stats"])
        pedagogique = (
            f'<a href="{escape_attr(course["pedagogique_href"])}">Formation pédagogique</a>'
            if course.get("pedagogique_href") else ""
        )
        out.append(
            f'<article class="course-card" data-category="{category}" data-search="{search}">'
            f'<span class="tag">{kind} &middot; {label}</span>'
            f'<h3>{escape(course["title"])}</h3>'
            f'<p>{escape(course["summary"])}</p>'
            f'<div class="course-tags">{stats}</div>'
            f'<div class="course-actions">'
            f'<a class="primary" href="{escape_attr(course["condensed_href"])}">Version condensée (2-4 h)</a>'
            f'<a href="{escape_attr(course["href"])}">Ouvrir le sommaire</a>'
            f'<a href="{escape_attr(course["full_href"])}">Cours complet (une page)</a>'
            f'{pedagogique}'
            f'</div></article>'
        )
    return "\n".join(out)


def render_site_menu():
    out = [
        '<div class="menu-search-wrap">'
        '<label class="catalog-search-label" for="menuSearch">Rechercher dans le catalogue</label>'
        '<input class="menu-search" id="menuSearch" type="search" placeholder="Cours, tag, certification…" autocomplete="off">'
        '</div>',
        '<div id="siteMenu">',
    ]
    for category in CATEGORIES:
        items = [c for c in CATALOG if c["category"] == category["id"]]
        if not items:
            continue
        out.append('<details class="menu-group" open>')
        out.append(
            f'<summary><span>{escape(category["label"])}</span>'
            f'<span class="menu-count">{len(items)}</span></summary>'
        )
        out.append('<ul class="menu-list">')
        for course in items:
            out.append(
                f'<li data-search="{escape_attr(search_text(course))}">'
                f'<a href="{escape_attr(course["href"])}">{escape(course["short_title"])}</a>'
                f'<span class="menu-kind">{escape(course["kind"])}</span></li>'
            )
        out.append('</ul></details>')
    out.append('</div>')
    out.append('<p class="menu-empty" id="menuEmpty" hidden>Aucun résultat dans le catalogue.</p>')
    return "\n".join(out)


def build_platform():
    course_count, module_count, tp_count, exam_count = catalog_totals()
    html = (PLATFORM_TEMPLATE
            .replace("__CSS__", CSS + MULTI_CSS + CATALOG_CSS)
            .replace("__SITE_MENU__", render_site_menu())
            .replace("__CATEGORY_CHIPS__", render_category_chips())
            .replace("__CATALOG_CARDS__", render_catalog_cards())
            .replace("__CATALOG_COUNT_LABEL__", f"{len(CATALOG)} contenus")
            .replace("__COURSE_COUNT__", str(course_count))
            .replace("__MODULE_COUNT__", str(module_count))
            .replace("__TP_COUNT__", str(tp_count))
            .replace("__EXAM_COUNT__", str(exam_count))
            .replace("__SCRIPT__", SCRIPT + PORTAL_SCRIPT))
    OUT_INDEX.write_text(html, encoding="utf-8")
    (ROOT / "catalog.json").write_text(
        json.dumps({"categories": CATEGORIES, "items": catalog_json()}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def render_toc_html(tokens):
    out = ['<ol class="toc-list">']
    for t in tokens:
        if t["level"] != 1:
            continue
        out.append(f'<li><a href="#{t["id"]}">{t["name"]}</a>')
        children = [c for c in t.get("children", []) if c["level"] == 2]
        if children:
            out.append('<ul class="toc-sub">')
            for c in children:
                out.append(f'<li><a href="#{c["id"]}">{c["name"]}</a></li>')
            out.append('</ul>')
        out.append('</li>')
    out.append('</ol>')
    return "\n".join(out)


def render_toc_md(tokens):
    out = []
    for t in tokens:
        if t["level"] != 1:
            continue
        out.append(f'- [{t["name"]}](#{t["id"]})')
        for c in t.get("children", []):
            if c["level"] == 2:
                out.append(f'  - [{c["name"]}](#{c["id"]})')
    return "\n".join(out)


def make_markdown():
    return markdown.Markdown(
        extensions=[
            "extra",
            "toc",
            "sane_lists",
        ],
        extension_configs={
            "toc": {"toc_depth": "1-2", "permalink": False},
        },
        output_format="html5",
    )


def wrap_tables(body):
    return re.sub(
        r"<table>(.*?)</table>",
        r'<div class="table-wrap"><table>\1</table></div>',
        body,
        flags=re.S,
    )


def split_h1_chunks():
    chunks = []
    for path in sorted(SRC.glob("*.md")):
        lines = [
            line for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() != "<!-- TOC -->"
        ]
        current = []
        in_fence = False
        for line in lines:
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
            if not in_fence and line.startswith("# "):
                if current:
                    text = "\n".join(current).strip()
                    if text:
                        chunks.append(text)
                current = [line]
            else:
                current.append(line)
        if current:
            text = "\n".join(current).strip()
            if text:
                chunks.append(text)
    return chunks


def slug_for_title(title):
    if title.startswith("Avant-propos"):
        return "avant-propos", "front"
    m = re.match(r"Module\s+(\d+)", title)
    if m:
        return f"module-{int(m.group(1)):02d}", "module"
    m = re.match(r"Annexe\s+([A-Z])", title)
    if m:
        return f"annexe-{m.group(1).lower()}", "annexe"
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "chapitre", "module"


def render_chunk(chunk_md):
    md = make_markdown()
    body = wrap_tables(md.convert(chunk_md))
    tokens = md.toc_tokens
    title = unescape(tokens[0]["name"]) if tokens else chunk_md.splitlines()[0].lstrip("# ").strip()
    children = [
        {**c, "name": unescape(c["name"])}
        for c in (tokens[0].get("children", []) if tokens else [])
        if c["level"] == 2
    ]
    slug, category = slug_for_title(title)
    return {
        "title": title,
        "slug": slug,
        "category": category,
        "body": body,
        "children": children,
    }


def render_global_toc(chunks, current_slug=None):
    out = ['<ol class="toc-list">']
    for ch in chunks:
        href = "#top" if current_slug == ch["slug"] else f'{ch["slug"]}.html'
        out.append(f'<li><a href="{href}">{escape(ch["title"])}</a>')
        if ch["children"]:
            out.append('<ul class="toc-sub">')
            for c in ch["children"]:
                anchor = f'#{c["id"]}' if current_slug == ch["slug"] else f'{ch["slug"]}.html#{c["id"]}'
                out.append(f'<li><a href="{anchor}">{escape(c["name"])}</a></li>')
            out.append('</ul>')
        out.append('</li>')
    out.append('</ol>')
    return "\n".join(out)


def render_page_toc(children):
    if not children:
        return ""
    items = "\n".join(
        f'<li><a href="#{c["id"]}">{escape(c["name"])}</a></li>'
        for c in children
    )
    return (
        '<details class="toc-box chapter-toc" open>'
        '<summary>Dans ce chapitre</summary>'
        f'<ul class="chapter-toc-list">{items}</ul>'
        '</details>'
    )


def render_pager(chunks, index):
    prev_link = '<a class="prev" href="index.html"><small>Sommaire</small>← Tous les chapitres</a>'
    next_link = '<a class="next" href="index.html"><small>Fin du cours</small>Retour au sommaire</a>'
    if index > 0:
        prev = chunks[index - 1]
        prev_link = (
            f'<a class="prev" href="{prev["slug"]}.html"><small>Chapitre précédent</small>'
            f'← {escape(prev["title"])}</a>'
        )
    if index < len(chunks) - 1:
        nxt = chunks[index + 1]
        next_link = (
            f'<a class="next" href="{nxt["slug"]}.html"><small>Chapitre suivant</small>'
            f'{escape(nxt["title"])} →</a>'
        )
    return f'<nav class="pager no-print" aria-label="Navigation entre chapitres">{prev_link}{next_link}</nav>'


def split_card_title(title):
    if " — " in title:
        kicker, rest = title.split(" — ", 1)
        rest = rest[:1].upper() + rest[1:]
    else:
        kicker, rest = "Chapitre", title
    return kicker, rest


def render_cards(chunks):
    def card(ch):
        kicker, rest = split_card_title(ch["title"])
        count = len(ch["children"])
        meta = f'{count} sections' if count else "1 page"
        return (
            f'<a class="chapter-card" href="{ch["slug"]}.html">'
            f'<span class="card-kicker">{escape(kicker)}</span>'
            f'<strong>{escape(rest)}</strong>'
            f'<span class="card-meta">{meta}</span></a>'
        )
    front_modules = [c for c in chunks if c["category"] in ("front", "module")]
    annexes = [c for c in chunks if c["category"] == "annexe"]
    out = []
    if front_modules:
        out.append('<h2>Avant-propos et modules</h2>')
        out.append('<div class="chapter-grid">')
        out.extend(card(c) for c in front_modules)
        out.append('</div>')
    if annexes:
        out.append('<h2>Annexes</h2>')
        out.append('<div class="chapter-grid">')
        out.extend(card(c) for c in annexes)
        out.append('</div>')
    return "\n".join(out)


def build_condensed():
    path = ROOT / "condense.md"
    if not path.exists():
        return
    md = make_markdown()
    body = wrap_tables(md.convert(path.read_text(encoding="utf-8").strip()))
    html = (CONDENSED_TEMPLATE
            .replace("__CSS__", CSS + MULTI_CSS)
            .replace("__DESCRIPTION__", escape("Version condensée de la formation DevSecOps, édition décembre 2026."))
            .replace("__TITLE__", escape("Version condensée — DevSecOps en pratique"))
            .replace("__BODY__", body))
    (ROOT / "formation-devsecops-condense.html").write_text(html, encoding="utf-8")


def build_multipage():
    chunks = [render_chunk(text) for text in split_h1_chunks()]
    OUT_DIR.mkdir(exist_ok=True)
    for old in OUT_DIR.glob("*.html"):
        old.unlink()

    for index, ch in enumerate(chunks):
        toc = render_page_toc(ch["children"])
        body = ch["body"]
        if toc:
            m = re.search(r"</h1>", body)
            if m:
                body = body[:m.end()] + "\n" + toc + body[m.end():]
            else:
                body = toc + "\n" + body
        breadcrumb = (
            f'<p class="breadcrumb no-print"><a href="index.html">Sommaire</a> '
            f'&rsaquo; <span>{escape(ch["title"])}</span></p>'
        )
        page_body = breadcrumb + "\n" + body
        html = (MULTI_TEMPLATE
                .replace("__CSS__", CSS + MULTI_CSS)
                .replace("__DESCRIPTION__", escape(f'{ch["title"]} — Formation DevSecOps Senior, édition décembre 2026.'))
                .replace("__TITLE__", escape(f'{ch["title"]} — Formation DevSecOps'))
                .replace("__DRAWER_TOC__", render_global_toc(chunks, ch["slug"]))
                .replace("__BODY__", page_body)
                .replace("__PAGER__", render_pager(chunks, index))
                .replace("__SCRIPT__", SCRIPT))
        (OUT_DIR / f'{ch["slug"]}.html').write_text(html, encoding="utf-8")

    landing = (MULTI_LANDING_TEMPLATE
               .replace("__CSS__", CSS + MULTI_CSS)
               .replace("__DRAWER_TOC__", render_global_toc(chunks))
               .replace("__CARDS__", render_cards(chunks))
               .replace("__SCRIPT__", SCRIPT))
    (OUT_DIR / "index.html").write_text(landing, encoding="utf-8")
    return chunks


def main():
    parts = []
    for path in sorted(SRC.glob("*.md")):
        parts.append(path.read_text(encoding="utf-8").strip())
    assembled = "\n\n".join(parts) + "\n"

    md = make_markdown()
    body = md.convert(assembled).replace("<!-- TOC -->", "", 1)
    body = wrap_tables(body)
    toc_html = render_toc_html(md.toc_tokens)
    toc_md = render_toc_md(md.toc_tokens)

    html = (HTML_TEMPLATE
            .replace("__CSS__", CSS)
            .replace("__TOC__", toc_html)
            .replace("__BODY__", body)
            .replace("__SCRIPT__", SCRIPT))
    OUT_HTML.write_text(html, encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")

    md_toc_marker = "<!-- TOC -->"
    md_out = assembled.replace(md_toc_marker, toc_md, 1)
    OUT_MD.write_text(md_out, encoding="utf-8")

    chunks = build_multipage()
    build_condensed()
    build_platform()
    print(f"PAGES: {OUT_DIR}/ ({len(chunks)} chapitres + index)")
    print(f"PLATEFORME: {OUT_INDEX}")

    # Métriques simples
    text_only = re.sub(r"<[^>]+>", " ", body)
    words = len(re.findall(r"\b[\wÀ-ÿ'-]+\b", text_only))
    print(f"HTML : {OUT_HTML} ({OUT_HTML.stat().st_size/1024:.0f} Ko)")
    print(f"MD   : {OUT_MD} ({OUT_MD.stat().st_size/1024:.0f} Ko)")
    print(f"Mots (rendu HTML) : ~{words}")


if __name__ == "__main__":
    main()
