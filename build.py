#!/usr/bin/env python3
"""Assemble les chapitres Markdown et génère la formation HTML imprimable + le .md complet."""
from pathlib import Path
from html import escape, unescape
import json
import re
import markdown

from catalog import CATALOG, CATEGORIES, COURSES, category_label, catalog_json, escape_attr, search_text
from seo import (
    SITE_DESCRIPTION, SITE_NAME, SITE_URL, article_json_ld, breadcrumb_json_ld,
    canonical_url, course_json_ld, head_html, plain_summary, website_json_ld,
    write_crawl_files,
)

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT_HTML = ROOT / "formation-devsecops.html"
OUT_INDEX = ROOT / "index.html"
OUT_MD = ROOT / "formation-devsecops.md"
OUT_DIR = ROOT / "modules"

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="full">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="index.html">DevSecOps <small>édition 2026</small></a>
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
      <h1 class="cover-title">DevSecOps</h1>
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
</body>
</html>
"""


MULTI_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="multi">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="../index.html">DevSecOps <small>édition 2026</small></a>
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
</body>
</html>
"""


MULTI_LANDING_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="multi">
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="index.html">DevSecOps <small>édition 2026</small></a>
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
<main class="page">
  <header class="cover home-hero">
    <div>
      <span class="eyebrow">Formation technique &middot; Niveau senior</span>
      <h1 class="cover-title">DevSecOps</h1>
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
</main>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
</body>
</html>
"""


CONDENSED_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="multi">
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="index.html">DevSecOps <small>édition 2026</small></a>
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
__HEAD__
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
<main class="page">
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
</body>
</html>
"""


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
    catalog_list = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Catalogue des cours",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": index,
                "url": canonical_url(course["href"]),
                "name": course["title"],
            }
            for index, course in enumerate(CATALOG, start=1)
        ],
    }
    head = head_html(
        title="Ingénierie en pratique | Formations techniques senior",
        description=SITE_DESCRIPTION,
        rel_path="index.html",
        json_ld=[website_json_ld(), catalog_list],
    )
    html = (PLATFORM_TEMPLATE
            .replace("__HEAD__", head)
            .replace("__SITE_MENU__", render_site_menu())
            .replace("__CATEGORY_CHIPS__", render_category_chips())
            .replace("__CATALOG_CARDS__", render_catalog_cards())
            .replace("__CATALOG_COUNT_LABEL__", f"{len(CATALOG)} contenus")
            .replace("__COURSE_COUNT__", str(course_count))
            .replace("__MODULE_COUNT__", str(module_count))
            .replace("__TP_COUNT__", str(tp_count))
            .replace("__EXAM_COUNT__", str(exam_count)))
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
    rest = chunk_md.split("\n", 1)[1] if "\n" in chunk_md else ""
    return {
        "title": title,
        "slug": slug,
        "category": category,
        "body": body,
        "children": children,
        "summary": plain_summary(rest, fallback=title),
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
    for separator in (" — ", " : ", " – "):
        if separator in title:
            kicker, rest = title.split(separator, 1)
            rest = rest[:1].upper() + rest[1:]
            return kicker, rest
    return "Chapitre", title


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
    rel_path = "formation-devsecops-condense.html"
    course_url = canonical_url("modules/index.html")
    title = "Formation DevSecOps Senior : version condensée (2 à 4 h)"
    description = (
        "Version condensée de la formation DevSecOps Senior : parcours essentiel de "
        "2 à 4 heures, chapitres résumés et liens vers le cours complet."
    )
    head = head_html(
        title=title,
        description=description,
        rel_path=rel_path,
        og_type="article",
        json_ld=[
            article_json_ld(
                "Formation DevSecOps Senior : version condensée",
                description,
                canonical_url(rel_path),
                course_name="Formation DevSecOps Senior",
                course_url=course_url,
            ),
            breadcrumb_json_ld([
                ("Accueil", SITE_URL + "/"),
                ("Formation DevSecOps Senior", course_url),
                ("Version condensée", canonical_url(rel_path)),
            ]),
        ],
    )
    html = CONDENSED_TEMPLATE.replace("__HEAD__", head).replace("__BODY__", body)
    (ROOT / "formation-devsecops-condense.html").write_text(html, encoding="utf-8")


def build_multipage():
    chunks = [render_chunk(text) for text in split_h1_chunks()]
    OUT_DIR.mkdir(exist_ok=True)
    for old in OUT_DIR.glob("*.html"):
        old.unlink()

    course_url = canonical_url("modules/index.html")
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
        rel_path = f"modules/{ch['slug']}.html"
        page_url = canonical_url(rel_path)
        title = f'{ch["title"]} | Formation DevSecOps Senior'
        description = ch.get("summary") or f'{ch["title"]} : chapitre de la formation DevSecOps Senior.'
        head = head_html(
            title=title,
            description=description,
            rel_path=rel_path,
            og_type="article",
            json_ld=[
                article_json_ld(
                    ch["title"],
                    description,
                    page_url,
                    course_name="Formation DevSecOps Senior",
                    course_url=course_url,
                ),
                breadcrumb_json_ld([
                    ("Accueil", SITE_URL + "/"),
                    ("Formation DevSecOps Senior", course_url),
                    (ch["title"], page_url),
                ]),
            ],
        )
        html = (MULTI_TEMPLATE
                .replace("__HEAD__", head)
                .replace("__DRAWER_TOC__", render_global_toc(chunks, ch["slug"]))
                .replace("__BODY__", page_body)
                .replace("__PAGER__", render_pager(chunks, index)))
        (OUT_DIR / f'{ch["slug"]}.html').write_text(html, encoding="utf-8")

    landing_rel = "modules/index.html"
    landing_description = (
        "Formation DevSecOps pour ingénieurs seniors : sommaire par chapitre — supply chain, "
        "CI/CD, Kubernetes, cloud, IA et conformité européenne."
    )
    landing_head = head_html(
        title="Formation DevSecOps Senior : sommaire par chapitre",
        description=landing_description,
        rel_path=landing_rel,
        json_ld=[
            course_json_ld(
                "Formation DevSecOps Senior",
                landing_description,
                course_url,
            ),
            breadcrumb_json_ld([
                ("Accueil", SITE_URL + "/"),
                ("Formation DevSecOps Senior", course_url),
            ]),
        ],
    )
    landing = (MULTI_LANDING_TEMPLATE
               .replace("__HEAD__", landing_head)
               .replace("__DRAWER_TOC__", render_global_toc(chunks))
               .replace("__CARDS__", render_cards(chunks)))
    (OUT_DIR / "index.html").write_text(landing, encoding="utf-8")
    return chunks


def demote_headings(body):
    return re.sub(
        r"<h([1-4])(\b[^>]*)>(.*?)</h\1>",
        lambda m: f"<h{int(m.group(1)) + 1}{m.group(2)}>{m.group(3)}</h{int(m.group(1)) + 1}>",
        body,
        flags=re.S,
    )


def main():
    parts = []
    for path in sorted(SRC.glob("*.md")):
        parts.append(path.read_text(encoding="utf-8").strip())
    assembled = "\n\n".join(parts) + "\n"

    md = make_markdown()
    raw_body = md.convert(assembled).replace("<!-- TOC -->", "", 1)
    body = demote_headings(wrap_tables(raw_body))
    toc_html = render_toc_html(md.toc_tokens)
    toc_md = render_toc_md(md.toc_tokens)

    course_url = canonical_url("modules/index.html")
    full_rel = "formation-devsecops.html"
    full_title = "Formation DevSecOps Senior : cours complet"
    full_description = (
        "Cours complet DevSecOps Senior en une page : sécurité de la chaîne logicielle, "
        "CI/CD, Kubernetes, cloud, IA et conformité (CRA, NIS2, DORA, AI Act)."
    )
    full_head = head_html(
        title=full_title + " | Ingénierie en pratique",
        description=full_description,
        rel_path=full_rel,
        og_type="article",
        json_ld=[
            article_json_ld(
                "Formation DevSecOps Senior",
                full_description,
                canonical_url(full_rel),
                course_name="Formation DevSecOps Senior",
                course_url=course_url,
            ),
            breadcrumb_json_ld([
                ("Accueil", SITE_URL + "/"),
                ("Formation DevSecOps Senior", course_url),
                ("Cours complet", canonical_url(full_rel)),
            ]),
        ],
    )
    html = (HTML_TEMPLATE
            .replace("__HEAD__", full_head)
            .replace("__TOC__", toc_html)
            .replace("__BODY__", body))
    OUT_HTML.write_text(html, encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")

    md_toc_marker = "<!-- TOC -->"
    md_out = assembled.replace(md_toc_marker, toc_md, 1)
    OUT_MD.write_text(md_out, encoding="utf-8")

    chunks = build_multipage()
    build_condensed()
    from build_course import build_course
    for course in COURSES.values():
        build_course(course)
    from build_pedagogique import build_course_pedagogique
    for course in COURSES.values():
        if course.get("pedagogique_href"):
            build_course_pedagogique(course)
    build_platform()

    from validate import generated_pages, validate_site
    write_crawl_files(generated_pages())
    errors = validate_site()
    if errors:
        raise SystemExit(f"Validation échouée : {len(errors)} erreur(s)")
    print(f"PAGES: {OUT_DIR}/ ({len(chunks)} chapitres + index)")
    print(f"PLATEFORME: {OUT_INDEX}")
    print("SEO: sitemap.xml, robots.txt, 404.html")

    # Métriques simples
    text_only = re.sub(r"<[^>]+>", " ", body)
    words = len(re.findall(r"\b[\wÀ-ÿ'-]+\b", text_only))
    print(f"HTML : {OUT_HTML} ({OUT_HTML.stat().st_size/1024:.0f} Ko)")
    print(f"MD   : {OUT_MD} ({OUT_MD.stat().st_size/1024:.0f} Ko)")
    print(f"Mots (rendu HTML) : ~{words}")


if __name__ == "__main__":
    main()
