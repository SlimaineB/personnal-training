#!/usr/bin/env python3
"""Construit le portail, la page des concepts et l'ensemble des formations."""
from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path

from apprentissage import concept_usage, load_concepts, render_markdown
from catalog import (
    CATALOG, CATEGORIES, category_label, catalog_json, escape_attr, search_text,
)
from seo import (
    SITE_DESCRIPTION, SITE_NAME, SITE_URL, article_json_ld, breadcrumb_json_ld,
    canonical_url, head_html, website_json_ld, write_crawl_files,
)

ROOT = Path(__file__).resolve().parent


PLATFORM_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="multi">
<nav class="topbar no-print" aria-label="Navigation du site">
  <a class="topbar-brand" href="index.html">Ingénierie en pratique <small>plateforme de formation</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Catalogue</button>
    <a class="btn" href="concepts.html">Concepts</a>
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
      <p class="cover-sub">Des cours approfondis pour ingénieurs seniors : comprendre les mécanismes, mesurer, expérimenter et produire des preuves. Chaque cours propose un parcours essentiel complet, un détail à la demande et une version une page imprimable.</p>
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
      <div><strong>Format</strong>Auto-rythmé ou sessions intensives &middot; essentiel, chapitres ou une page</div>
      <div><strong>Principe</strong>Problème, intuition, construction, mécanisme, application, vérification</div>
    </div>
  </header>
  <section id="catalogue">
    <h2>Cours et parcours</h2>
    <p class="course-note">Le catalogue est généré depuis un index unique. Chaque cours commence par sa <strong>version essentielle</strong> (toutes les informations clés, sans le détail), puis propose le détail par chapitre et une version complète imprimable. Les notions communes sont regroupées dans les <a href="concepts.html">concepts transversaux</a>.</p>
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
  </section>
  <p class="print-hint"><strong>Ingénierie en pratique &mdash; édition décembre 2026.</strong> Supports pédagogiques : les versions, mesures et échéances évoluent, vérifiez toujours les sources primaires avant une utilisation en production.</p>
</div>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
</body>
</html>
"""


CONCEPTS_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="multi">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du site">
  <a class="topbar-brand" href="index.html">Ingénierie en pratique <small>plateforme de formation</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Concepts</button>
    <a class="btn" href="index.html">Tous les cours</a>
    <a class="btn" href="#" onclick="window.print();return false;">Imprimer</a>
  </div>
</nav>
<div class="drawer-overlay" id="drawerOverlay"></div>
<aside class="toc-drawer no-print" id="tocDrawer" aria-label="Sommaire des concepts" aria-hidden="true">
  <div class="drawer-head">
    <strong>Concepts transversaux</strong>
    <button type="button" id="closeDrawer" aria-label="Fermer le sommaire">✕</button>
  </div>
  <div class="drawer-body" id="drawerToc">__DRAWER_TOC__</div>
</aside>
<div class="page">
  <header class="cover">
    <div>
      <span class="eyebrow">Bibliothèque pédagogique &middot; Concepts partagés</span>
      <h1 class="cover-title">Concepts<br><span>transversaux</span></h1>
      <p class="cover-sub">Les notions qui reviennent dans plusieurs formations, expliquées une seule fois à trois profondeurs : comprendre, maîtriser, approfondir. Chaque concept renvoie aux cours qui l'utilisent.</p>
      <div class="cover-chips">
        <span class="chip">__CONCEPT_COUNT__ concepts</span>
        <span class="chip">3 niveaux de lecture</span>
        <span class="chip">Schémas SVG</span>
        <span class="chip">Édition décembre 2026</span>
      </div>
    </div>
  </header>
  <section class="toc-page">
    <div class="toc-title">Sommaire des concepts</div>
    <details class="toc-box" open>
      <summary>Liste des concepts</summary>
      __TOC__
    </details>
  </section>
  <main class="content concept-library">
__BODY__
  </main>
  <p class="print-hint"><strong>Concepts transversaux &mdash; édition décembre 2026.</strong> Support pédagogique : vérifiez les versions, mesures et sources primaires avant toute utilisation en production.</p>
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
        out.append(
            f'<article class="course-card" data-category="{category}" data-search="{search}">'
            f'<span class="tag">{kind} &middot; {label}</span>'
            f'<h3>{escape(course["title"])}</h3>'
            f'<p>{escape(course["summary"])}</p>'
            f'<div class="course-tags">{stats}</div>'
            f'<div class="course-actions">'
            f'<a class="primary" href="{escape_attr(course["essential_href"])}">Parcours essentiel</a>'
            f'<a href="{escape_attr(course["href"])}">Ouvrir le sommaire</a>'
            f'<a href="{escape_attr(course["full_href"])}">Cours complet (une page)</a>'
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
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    (ROOT / "catalog.json").write_text(
        json.dumps({"categories": CATEGORIES, "items": catalog_json()}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def build_concepts_page():
    concepts = load_concepts()
    usage = concept_usage()
    titles = {course["key"]: course["short_title"] for course in CATALOG}
    toc_items = []
    articles = []
    for slug, concept in concepts.items():
        title = concept["title"]
        toc_items.append(f'<li><a href="#concept-{escape(slug)}">{escape(title)}</a></li>')
        used = usage.get(slug, [])
        used_html = ""
        if used:
            links = ", ".join(
                f'<a href="{escape_attr(next(c["href"] for c in CATALOG if c["key"] == key))}">'
                f'{escape(titles.get(key, key))}</a>'
                for key in used
            )
            used_html = f'<p class="concept-usage"><strong>Utilisé dans :</strong> {links}</p>'
        state = {"mermaids": [], "serial": 0}
        levels = []
        for level, label in (("comprendre", "Comprendre"), ("maitriser", "Maîtriser"), ("approfondir", "Approfondir")):
            body_md = concept["levels"][level]
            if level == "comprendre":
                body_md = f"![Schéma du concept : {title}](assets/concepts/{slug}.svg)\n\n" + body_md
            body_html, _ = render_markdown(body_md, state=state, concepts=None, mode="complet")
            levels.append(
                f'<div class="concept-level" data-niveau="{level}">'
                f'<div class="concept-level-label">{label}</div>{body_html}</div>'
            )
        articles.append(
            f'<article class="concept-card" id="concept-{escape(slug)}">'
            f'<h2>{escape(title)}</h2>{used_html}' + "".join(levels) + '</article>'
        )
    toc = '<ol class="toc-list">' + "".join(toc_items) + "</ol>"
    rel_path = "concepts.html"
    description = (
        "Concepts transversaux des formations : caches CPU, TLB, NUMA, cgroups, TCP, kernel bypass, "
        "SLO, PKI, mTLS, OIDC, JWT, SBOM, eBPF, sécurité Kubernetes, policy as code et RAG."
    )
    head = head_html(
        title="Concepts transversaux | Ingénierie en pratique",
        description=description,
        rel_path=rel_path,
        og_type="article",
        json_ld=[
            article_json_ld(
                "Concepts transversaux",
                description,
                canonical_url(rel_path),
            ),
            breadcrumb_json_ld([
                ("Accueil", SITE_URL + "/"),
                ("Concepts transversaux", canonical_url(rel_path)),
            ]),
        ],
    )
    html = (CONCEPTS_TEMPLATE
            .replace("__HEAD__", head)
            .replace("__DRAWER_TOC__", toc)
            .replace("__TOC__", toc)
            .replace("__CONCEPT_COUNT__", str(len(concepts)))
            .replace("__BODY__", "\n".join(articles)))
    (ROOT / "concepts.html").write_text(html, encoding="utf-8")


def main():
    build_platform()
    build_concepts_page()
    from build_course import build_course
    for cfg in CATALOG:
        build_course(cfg)
    from validate import generated_pages, validate_site
    write_crawl_files(generated_pages())
    errors = validate_site()
    if errors:
        raise SystemExit(f"Validation échouée : {len(errors)} erreur(s)")
    print(f"PLATEFORME: {ROOT / 'index.html'}")
    print(f"CONCEPTS: {ROOT / 'concepts.html'}")
    print("SEO: sitemap.xml, robots.txt, 404.html")


if __name__ == "__main__":
    main()
