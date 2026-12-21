#!/usr/bin/env python3
"""Assemble les chapitres Markdown et génère la formation HTML imprimable + le .md complet."""
from pathlib import Path
import re
import markdown

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT_HTML = ROOT / "formation-devsecops.html"
OUT_INDEX = ROOT / "index.html"
OUT_MD = ROOT / "formation-devsecops.md"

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
  <div class="topbar-brand">DevSecOps en pratique <small>édition 2026</small></div>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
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
      <div><strong>Format</strong>Auto-rythmé ou 3 jours en présentiel &middot; ~24 h</div>
      <div><strong>Prérequis</strong>Git, CI/CD, conteneurs, Linux et notions cloud</div>
    </div>
  </header>

  <section class="toc-page">
    <div class="toc-title">Sommaire</div>
    <p class="toc-intro">Les liens sont cliquables à l'écran comme dans le PDF exporté. Sur mobile, le bouton «&nbsp;Sommaire&nbsp;» ouvre le plan en tiroir. Pour imprimer : format A4, marges par défaut, cocher «&nbsp;Imprimer les arrière-plans&nbsp;» (Chrome/Edge) ou activer les couleurs d'arrière-plan (Firefox).</p>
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
<script>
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
  if (src && target) target.appendChild(src.cloneNode(true));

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
</script>
</body>
</html>
"""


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


def main():
    parts = []
    for path in sorted(SRC.glob("*.md")):
        parts.append(path.read_text(encoding="utf-8").strip())
    assembled = "\n\n".join(parts) + "\n"

    md = markdown.Markdown(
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
    body = md.convert(assembled).replace("<!-- TOC -->", "", 1)
    body = re.sub(
        r"<table>(.*?)</table>",
        r'<div class="table-wrap"><table>\1</table></div>',
        body,
        flags=re.S,
    )
    toc_html = render_toc_html(md.toc_tokens)
    toc_md = render_toc_md(md.toc_tokens)

    html = (HTML_TEMPLATE
            .replace("__CSS__", CSS)
            .replace("__TOC__", toc_html)
            .replace("__BODY__", body))
    OUT_HTML.write_text(html, encoding="utf-8")
    OUT_INDEX.write_text(html, encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")

    md_toc_marker = "<!-- TOC -->"
    md_out = assembled.replace(md_toc_marker, toc_md, 1)
    OUT_MD.write_text(md_out, encoding="utf-8")

    # Métriques simples
    text_only = re.sub(r"<[^>]+>", " ", body)
    words = len(re.findall(r"\b[\wÀ-ÿ'-]+\b", text_only))
    print(f"HTML : {OUT_HTML} ({OUT_HTML.stat().st_size/1024:.0f} Ko)")
    print(f"INDEX: {OUT_INDEX} (copie pour GitHub Pages)")
    print(f"MD   : {OUT_MD} ({OUT_MD.stat().st_size/1024:.0f} Ko)")
    print(f"Mots (rendu HTML) : ~{words}")


if __name__ == "__main__":
    main()
