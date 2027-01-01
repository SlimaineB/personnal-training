#!/usr/bin/env python3
"""Construit un cours : parcours essentiel, chapitres avec détail, cours complet et sommaire."""
from __future__ import annotations

import posixpath
import re
import sys
import unicodedata
from html import escape, unescape
from pathlib import Path

from apprentissage import (
    demote_headings, level_switch_html, load_concepts, render_full_toc,
    render_lesson, split_lesson_text,
)
from catalog import COURSES
from seo import (
    SITE_URL, article_json_ld, breadcrumb_json_ld, canonical_url, course_json_ld,
    head_html, make_description, plain_summary,
)

ROOT = Path(__file__).resolve().parent


def rel_link(page_rel, target_rel):
    return posixpath.relpath(target_rel, start=posixpath.dirname(page_rel) or ".")


def asset_prefix(page_rel, course_dir_rel):
    page_dir = posixpath.dirname(page_rel) or "."
    rel = posixpath.relpath(course_dir_rel, start=page_dir)
    return "" if rel == "." else rel + "/"


def rebase_assets(html, prefix):
    if not prefix:
        return html
    return re.sub(r'(src|href)="assets/', rf'\1="{prefix}assets/', html)


def slug_for_title(title):
    if title.startswith("Avant-propos"):
        return "avant-propos", "front"
    if title.startswith("Examen"):
        return "examen", "exam"
    if title.startswith("Parcours de révision"):
        return "parcours-revision", "review"
    m = re.match(r"Module\s+(\d+)", title)
    if m:
        return f"module-{int(m.group(1)):02d}", "module"
    m = re.match(r"Annexe\s+([A-Z])", title)
    if m:
        return f"annexe-{m.group(1).lower()}", "annexe"
    text = unescape(title)
    text = re.sub(r"C/C\+\+", " c-cpp ", text)
    text = re.sub(r"C\+\+", " cpp ", text)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "chapitre", "module"


def split_card_title(title):
    for separator in (" — ", " : ", " – "):
        if separator in title:
            kicker, rest = title.split(separator, 1)
            rest = rest[:1].upper() + rest[1:]
            return kicker, rest
    return "Chapitre", title


def load_lessons(src_dir):
    lessons = []
    for path in sorted(src_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title_match = re.search(r"^#\s+(.+)$", text, re.M)
        title = unescape(title_match.group(1).strip()) if title_match else path.stem
        slug, category = slug_for_title(title)
        lessons.append(
            {
                "path": path,
                "text": text,
                "title": title,
                "slug": slug,
                "category": category,
            }
        )
    order = {"front": 0, "module": 0, "exam": 0, "annexe": 1, "review": 2}
    lessons.sort(key=lambda item: (order.get(item["category"], 0), item["path"].name))
    return lessons


def course_paths(cfg):
    key = cfg["key"]
    if key == "devsecops":
        return {
            "course_dir_rel": ".",
            "src_dir": ROOT / "src",
            "out_dir": ROOT,
            "modules_dir_rel": "modules",
            "landing_rel": "modules/index.html",
            "essential_rel": "formation-devsecops-essentiel.html",
            "full_rel": "formation-devsecops.html",
            "md_rel": "formation-devsecops.md",
        }
    return {
        "course_dir_rel": key,
        "src_dir": ROOT / key / "src",
        "out_dir": ROOT / key,
        "modules_dir_rel": f"{key}/modules",
        "landing_rel": f"{key}/index.html",
        "essential_rel": f"{key}/essentiel.html",
        "full_rel": f"{key}/cours-complet.html",
        "md_rel": f"{key}/cours-complet.md",
    }


def course_meta(cfg):
    if cfg["key"] == "devsecops":
        return {
            "brand": "DevSecOps",
            "course_title": "Formation DevSecOps Senior",
            "eyebrow": "Formation technique &middot; Niveau senior",
            "title_html": "DevSecOps",
            "subtitle": "Sécuriser la chaîne de valeur logicielle, du commit à la production &mdash; et au-delà. Menaces 2026, pipelines durcis, provenance, Kubernetes, cloud, IA et conformité européenne.",
            "chips": '<span class="chip">11 modules</span><span class="chip">10 travaux pratiques</span><span class="chip">Examen final</span><span class="chip">Checklists &amp; modèles</span><span class="chip">Édition décembre 2026</span>',
            "audience": "DevOps, SRE, platform &amp; security engineers seniors, tech leads, architectes",
            "format": "Auto-rythmé ou 6 jours en présentiel &middot; ~46 h",
            "prereqs": "Git, CI/CD, conteneurs, Linux et notions cloud",
            "description": cfg["description"],
        }
    return {
        "brand": cfg["brand"],
        "course_title": cfg["course_title"],
        "eyebrow": cfg["eyebrow"],
        "title_html": cfg["title_html"],
        "subtitle": cfg["subtitle"],
        "chips": cfg["chips"],
        "audience": cfg["audience"],
        "format": cfg["format"],
        "prereqs": cfg.get("prereqs", cfg["audience"]),
        "description": cfg["description"],
    }


def page_nav(cfg, page_rel, paths, meta):
    return {
        "__PLATFORM__": rel_link(page_rel, "index.html"),
        "__CONCEPTS__": rel_link(page_rel, "concepts.html"),
        "__LANDING__": rel_link(page_rel, paths["landing_rel"]),
        "__ESSENTIAL__": rel_link(page_rel, paths["essential_rel"]),
        "__FULL__": rel_link(page_rel, paths["full_rel"]),
        "__BRAND__": meta["brand"],
        "__COURSE_TITLE__": meta["course_title"],
        "__EYEBROW__": meta["eyebrow"],
        "__TITLE_HTML__": meta["title_html"],
        "__SUBTITLE__": meta["subtitle"],
        "__CHIPS__": meta["chips"],
        "__AUDIENCE__": meta["audience"],
        "__FORMAT__": meta["format"],
        "__PREREQS__": meta["prereqs"],
    }


def apply_replacements(html, replacements):
    for key, value in replacements.items():
        html = html.replace(key, value)
    return html


COURSE_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="full" data-depth="maitriser">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="__PLATFORM__">__BRAND__ <small>édition 2026</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
    <a class="btn" href="__PLATFORM__">Tous les cours</a>
    <a class="btn" href="__ESSENTIAL__">Essentiel</a>
    <a class="btn" href="__LANDING__">Par chapitre</a>
    <a class="btn" href="__FULL__">Cours complet</a>
    <a class="btn" href="__CONCEPTS__">Concepts</a>
    <a class="btn" href="#" onclick="window.print();return false;">Imprimer</a>
  </div>
</nav>
<div class="drawer-overlay" id="drawerOverlay"></div>
<aside class="toc-drawer no-print" id="tocDrawer" aria-label="Sommaire" aria-hidden="true">
  <div class="drawer-head">
    <strong>Sommaire</strong>
    <button type="button" id="closeDrawer" aria-label="Fermer le sommaire">✕</button>
  </div>
  <div class="drawer-body" id="drawerToc">__DRAWER_TOC__</div>
</aside>
<div class="page">
  <header class="cover">
    <div>
      <span class="eyebrow">__EYEBROW__</span>
      <h1 class="cover-title">__TITLE_HTML__</h1>
      <p class="cover-sub">__SUBTITLE__</p>
      <div class="cover-chips">__CHIPS__</div>
    </div>
    <div class="cover-bottom">
      <div><strong>Public</strong>__AUDIENCE__</div>
      <div><strong>Format</strong>__FORMAT__</div>
      <div><strong>Prérequis</strong>__PREREQS__</div>
    </div>
  </header>

  <section class="toc-page">
    <div class="toc-title">Sommaire</div>
    <p class="toc-intro">__TOC_INTRO__</p>
    <div class="level-bar no-print">__LEVEL_SWITCH__</div>
    <details class="toc-box" open>
      <summary>Sommaire complet</summary>
      __TOC__
    </details>
  </section>

  <main class="content">
__BODY__
  </main>

  <p class="print-hint"><strong>__COURSE_TITLE__ &mdash; édition décembre 2026.</strong> Support pédagogique : vérifiez les versions, mesures et sources primaires avant toute utilisation en production.</p>
</div>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
</body>
</html>
"""


CHAPTER_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="multi" data-depth="maitriser">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="__PLATFORM__">__BRAND__ <small>édition 2026</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
    <a class="btn" href="__PLATFORM__">Tous les cours</a>
    <a class="btn" href="__ESSENTIAL__">Essentiel</a>
    <a class="btn" href="__LANDING__">Par chapitre</a>
    <a class="btn" href="__FULL__">Cours complet</a>
    <a class="btn" href="__CONCEPTS__">Concepts</a>
    <a class="btn" href="#" onclick="window.print();return false;">Imprimer</a>
  </div>
</nav>
<div class="drawer-overlay" id="drawerOverlay"></div>
<aside class="toc-drawer no-print" id="tocDrawer" aria-label="Sommaire du cours" aria-hidden="true">
  <div class="drawer-head">
    <strong>Sommaire du cours</strong>
    <button type="button" id="closeDrawer" aria-label="Fermer le sommaire">✕</button>
  </div>
  <div class="drawer-body" id="drawerToc">__DRAWER_TOC__</div>
</aside>
<div class="page">
  <main class="content chapter-page">
    <p class="breadcrumb no-print"><a href="__LANDING__">Sommaire du cours</a> &rsaquo; <span>__CHAPTER_TITLE__</span></p>
    <h1>__CHAPTER_TITLE__</h1>
    <div class="level-bar no-print">__LEVEL_SWITCH__</div>
    __TOC__
    __BODY__
    __PAGER__
  </main>
  <p class="print-hint"><strong>__COURSE_TITLE__ &mdash; édition décembre 2026.</strong> Support pédagogique : vérifiez les versions, mesures et sources primaires avant toute utilisation en production.</p>
</div>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
</body>
</html>
"""


LANDING_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="multi">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="__PLATFORM__">__BRAND__ <small>édition 2026</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
    <a class="btn" href="__PLATFORM__">Tous les cours</a>
    <a class="btn" href="__ESSENTIAL__">Essentiel</a>
    <a class="btn" href="__FULL__">Cours complet</a>
    <a class="btn" href="__CONCEPTS__">Concepts</a>
  </div>
</nav>
<div class="drawer-overlay" id="drawerOverlay"></div>
<aside class="toc-drawer no-print" id="tocDrawer" aria-label="Sommaire du cours" aria-hidden="true">
  <div class="drawer-head">
    <strong>Sommaire du cours</strong>
    <button type="button" id="closeDrawer" aria-label="Fermer le sommaire">✕</button>
  </div>
  <div class="drawer-body" id="drawerToc">__DRAWER_TOC__</div>
</aside>
<main class="page">
  <header class="cover home-hero">
    <div>
      <span class="eyebrow">__EYEBROW__</span>
      <h1 class="cover-title">__TITLE_HTML__</h1>
      <p class="cover-sub">__SUBTITLE__</p>
      <div class="cover-chips">__CHIPS__</div>
    </div>
    <div class="cover-bottom">
      <div><strong>Public</strong>__AUDIENCE__</div>
      <div><strong>Format</strong>__FORMAT__</div>
      <div><strong>Versions</strong><a href="__ESSENTIAL__" style="color:#8fe4ec">Parcours essentiel</a> &middot; <a href="__FULL__" style="color:#8fe4ec">Cours complet (une page)</a></div>
    </div>
  </header>
  <section>
    <p class="small" style="margin-top:20px">Commencez par le <a href="__ESSENTIAL__">parcours essentiel</a> : il reprend toutes les informations clés des six temps pédagogiques, sans le détail avancé. Chaque chapitre s'ouvre ensuite avec son propre niveau <strong>Approfondir</strong>, et le <a href="__FULL__">cours complet</a> rassemble le tout en une page imprimable. Les notions communes sont expliquées dans les <a href="__CONCEPTS__">concepts transversaux</a>.</p>
    __CARDS__
  </section>
  <p class="print-hint"><strong>__COURSE_TITLE__ &mdash; édition décembre 2026.</strong> Support pédagogique : vérifiez les versions, mesures et sources primaires avant toute utilisation en production.</p>
</main>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
</body>
</html>
"""


def chapter_cards(chunks, landing_rel, modules_dir_rel):
    def card(ch):
        kicker, rest = split_card_title(ch["title"])
        count = len(ch["steps"])
        meta = f"{count} sections" if count else "1 page"
        href = rel_link(landing_rel, posixpath.join(modules_dir_rel, ch["slug"] + ".html"))
        return (
            f'<a class="chapter-card" href="{escape(href)}">'
            f'<span class="card-kicker">{escape(kicker)}</span>'
            f'<strong>{escape(rest)}</strong>'
            f'<span class="card-meta">{meta}</span></a>'
        )
    groups = [
        ("Avant-propos et chapitres", [c for c in chunks if c["category"] in ("front", "module", "exam")]),
        ("Annexes et révision", [c for c in chunks if c["category"] in ("annexe", "review")]),
    ]
    out = []
    for heading, items in groups:
        if not items:
            continue
        out.append(f"<h2>{heading}</h2>")
        out.append('<div class="chapter-grid">')
        out.extend(card(c) for c in items)
        out.append("</div>")
    return "\n".join(out)


def drawer_toc(chunks, page_rel, modules_dir_rel, current_slug=None):
    out = ['<ol class="toc-list">']
    for ch in chunks:
        target_rel = posixpath.join(modules_dir_rel, ch["slug"] + ".html")
        target_href = rel_link(page_rel, target_rel)
        if current_slug == ch["slug"]:
            href = "#top"
        else:
            href = target_href
        out.append(f'<li><a href="{escape(href)}">{escape(ch["title"])}</a>')
        if ch.get("steps"):
            out.append('<ul class="toc-sub">')
            for step in ch["steps"]:
                anchor = f'#{escape(step["id"])}' if current_slug == ch["slug"] else f'{escape(target_href)}#{escape(step["id"])}'
                out.append(f'<li><a href="{anchor}">{escape(step["name"])}</a></li>')
            out.append("</ul>")
        out.append("</li>")
    out.append("</ol>")
    return "\n".join(out)


def page_toc(steps):
    if not steps:
        return ""
    items = "\n".join(
        f'<li><a href="#{escape(step["id"])}">{escape(step["name"])}</a></li>'
        for step in steps
    )
    return (
        '<details class="toc-box chapter-toc" open>'
        '<summary>Dans ce chapitre</summary>'
        f'<ul class="chapter-toc-list">{items}</ul>'
        '</details>'
    )


def pager(chunks, index, page_rel, landing_rel):
    landing_href = rel_link(page_rel, landing_rel)
    prev_link = f'<a class="prev" href="{escape(landing_href)}"><small>Sommaire</small>← Tous les chapitres</a>'
    next_link = f'<a class="next" href="{escape(landing_href)}"><small>Fin du cours</small>Retour au sommaire</a>'
    page_dir = posixpath.dirname(page_rel)
    if index > 0:
        prev = chunks[index - 1]
        href = rel_link(page_rel, posixpath.join(page_dir, prev["slug"] + ".html"))
        prev_link = (
            f'<a class="prev" href="{escape(href)}"><small>Chapitre précédent</small>'
            f'← {escape(prev["title"])}</a>'
        )
    if index < len(chunks) - 1:
        nxt = chunks[index + 1]
        href = rel_link(page_rel, posixpath.join(page_dir, nxt["slug"] + ".html"))
        next_link = (
            f'<a class="next" href="{escape(href)}"><small>Chapitre suivant</small>'
            f'{escape(nxt["title"])} →</a>'
        )
    return f'<nav class="pager no-print" aria-label="Navigation entre chapitres">{prev_link}{next_link}</nav>'


def head_for(rel_path, title, description, json_ld):
    return head_html(
        title=title,
        description=description,
        rel_path=rel_path,
        og_type="article",
        json_ld=json_ld,
    )


def course_breadcrumb(plain_title, course_url, page_title, page_url):
    items = [("Accueil", SITE_URL + "/"), (plain_title, course_url)]
    if page_title:
        items.append((page_title, page_url))
    return breadcrumb_json_ld(items)


def render_aggregate_lesson(text, slug, concepts, title, mode, chapter_href):
    lesson = render_lesson(text, slug, concepts, mode=mode)
    body = lesson["essential_html"]
    if mode == "complet":
        body = lesson["body_full"]
    body = demote_headings(body)
    detail_link = ""
    if mode == "essentiel":
        detail_link = (
            f'<p class="lesson-detail-link no-print"><a href="{escape(chapter_href)}">'
            f'Ouvrir le chapitre et son niveau Approfondir</a></p>'
        )
    elif mode == "complet":
        detail_link = (
            f'<p class="lesson-detail-link no-print"><a href="{escape(chapter_href)}">'
            f'Ouvrir ce chapitre seul</a></p>'
        )
    section = (
        f'<section class="lesson-block" id="{escape(slug)}">'
        f'<h2>{escape(title)}</h2>'
        f"{body}{detail_link}</section>"
    )
    return section, lesson["steps"], lesson


def full_markdown_export(lessons, md_path):
    parts = []
    for lesson in lessons:
        data = split_lesson_text(lesson["text"])
        body = data["detail"] if data["detail"] else data["essential"]
        parts.append(f"# {lesson['title']}\n\n{body.strip()}")
    md_path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def build_course(cfg):
    key = cfg["key"]
    paths = course_paths(cfg)
    src_dir = paths["src_dir"]
    out_dir = paths["out_dir"]
    modules_dir_rel = paths["modules_dir_rel"]
    page_dir = ROOT / modules_dir_rel
    page_dir.mkdir(parents=True, exist_ok=True)
    for old in page_dir.glob("*.html"):
        old.unlink()

    meta = course_meta(cfg)
    plain_title = unescape(meta["course_title"])
    lessons = load_lessons(src_dir)
    if not lessons:
        raise SystemExit(f"Aucun contenu dans {src_dir}")
    concepts = load_concepts()

    course_url = canonical_url(paths["landing_rel"])

    # Chapitres (essentiel + détail replié)
    chunks = []
    chapter_pages = []
    for index, lesson in enumerate(lessons):
        slug = lesson["slug"]
        title = lesson["title"]
        lesson_mode = render_lesson(lesson["text"], slug, concepts, mode="chapitre")
        steps = lesson_mode["steps"]
        chunks.append({"title": title, "slug": slug, "category": lesson["category"], "steps": steps})
        chapter_pages.append((index, lesson, lesson_mode, steps))

    landing_rel = paths["landing_rel"]
    module_prefix = asset_prefix(posixpath.join(modules_dir_rel, "x.html"), paths["course_dir_rel"])

    for index, lesson, rendered, steps in chapter_pages:
        slug = lesson["slug"]
        title = lesson["title"]
        page_rel = posixpath.join(modules_dir_rel, slug + ".html")
        page_url = canonical_url(page_rel)
        summary = plain_summary(lesson["text"], fallback=title)
        description = make_description(f"{title} ({plain_title}) : {summary}")
        head = head_for(
            page_rel,
            f"{title} | {plain_title}",
            description,
            [
                article_json_ld(title, description, page_url, course_name=plain_title, course_url=course_url),
                course_breadcrumb(plain_title, course_url, title, page_url),
            ],
        )
        body = rebase_assets(rendered["essential_html"] + rendered["detail_details"], module_prefix)
        replacements = page_nav(cfg, page_rel, paths, meta)
        replacements.update({
            "__HEAD__": head,
            "__CHAPTER_TITLE__": escape(title),
            "__LEVEL_SWITCH__": level_switch_html(),
            "__TOC__": page_toc(steps),
            "__BODY__": body,
            "__PAGER__": pager(chunks, index, page_rel, landing_rel),
            "__DRAWER_TOC__": drawer_toc(chunks, page_rel, modules_dir_rel, slug),
        })
        html = apply_replacements(CHAPTER_TEMPLATE, replacements)
        (ROOT / page_rel).write_text(html, encoding="utf-8")

    # Parcours essentiel
    ess_chunks = []
    ess_sections = []
    for lesson in lessons:
        page_rel = paths["essential_rel"]
        chapter_rel = posixpath.join(modules_dir_rel, lesson["slug"] + ".html")
        chapter_href = rel_link(page_rel, chapter_rel)
        section, steps, _ = render_aggregate_lesson(
            lesson["text"], lesson["slug"], concepts, lesson["title"], "essentiel", chapter_href
        )
        ess_sections.append(section)
        ess_chunks.append({"title": lesson["title"], "slug": lesson["slug"], "steps": steps})
    ess_toc = render_full_toc(ess_chunks)
    ess_body = "\n".join(ess_sections)
    ess_rel = paths["essential_rel"]
    ess_url = canonical_url(ess_rel)
    ess_description = make_description(
        f"Parcours essentiel de {plain_title} : les six temps pédagogiques de chaque chapitre, sans le détail avancé."
    )
    ess_head = head_for(
        ess_rel,
        f"{plain_title} : parcours essentiel",
        ess_description,
        [
            article_json_ld(
                f"{plain_title} : parcours essentiel", ess_description, ess_url,
                course_name=plain_title, course_url=course_url,
            ),
            course_breadcrumb(plain_title, course_url, "Parcours essentiel", ess_url),
        ],
    )
    ess_replacements = page_nav(cfg, ess_rel, paths, meta)
    ess_replacements.update({
        "__HEAD__": ess_head,
        "__TOC__": ess_toc,
        "__DRAWER_TOC__": ess_toc,
        "__TOC_INTRO__": (
            "Cette page rassemble le <strong>parcours essentiel</strong> de tous les chapitres : "
            "problème, intuition, construction mentale, mécanisme réel, application et vérification. "
            "Le détail avancé reste disponible dans chaque chapitre et dans le "
            f'<a href="{escape(rel_link(ess_rel, paths["full_rel"]))}">cours complet</a>.'
        ),
        "__LEVEL_SWITCH__": level_switch_html(),
        "__BODY__": ess_body,
    })
    # Apply persona-specific replacements before generic ones.
    ess_html = apply_replacements(COURSE_TEMPLATE, ess_replacements)
    (ROOT / ess_rel).write_text(ess_html, encoding="utf-8")

    # Cours complet (essentiel + approfondir en clair)
    full_chunks = []
    full_sections = []
    for lesson in lessons:
        page_rel = paths["full_rel"]
        chapter_rel = posixpath.join(modules_dir_rel, lesson["slug"] + ".html")
        chapter_href = rel_link(page_rel, chapter_rel)
        section, steps, _ = render_aggregate_lesson(
            lesson["text"], lesson["slug"], concepts, lesson["title"], "complet", chapter_href
        )
        full_sections.append(section)
        full_chunks.append({"title": lesson["title"], "slug": lesson["slug"], "steps": steps})
    full_toc = render_full_toc(full_chunks)
    full_body = "\n".join(full_sections)
    full_rel = paths["full_rel"]
    full_url = canonical_url(full_rel)
    full_description = make_description(
        f"Cours complet {plain_title} : parcours essentiel et niveau Approfondir de chaque chapitre en une page imprimable."
    )
    full_head = head_for(
        full_rel,
        f"{plain_title} : cours complet",
        full_description,
        [
            article_json_ld(
                f"{plain_title} : cours complet", full_description, full_url,
                course_name=plain_title, course_url=course_url,
            ),
            course_breadcrumb(plain_title, course_url, "Cours complet", full_url),
        ],
    )
    full_replacements = page_nav(cfg, full_rel, paths, meta)
    full_replacements.update({
        "__HEAD__": full_head,
        "__TOC__": full_toc,
        "__DRAWER_TOC__": full_toc,
        "__TOC_INTRO__": (
            "Cette page contient tout le cours : parcours essentiel et détail <strong>Approfondir</strong> "
            "de chaque chapitre. Utilisez le sélecteur de profondeur pour masquer le détail, ou le "
            f'<a href="{escape(rel_link(full_rel, paths["essential_rel"]))}">parcours essentiel</a> pour une lecture allégée.'
        ),
        "__LEVEL_SWITCH__": level_switch_html(),
        "__BODY__": full_body,
    })
    full_html = apply_replacements(COURSE_TEMPLATE, full_replacements)
    (ROOT / full_rel).write_text(full_html, encoding="utf-8")

    # Sommaire du cours (landing)
    landing_rel = paths["landing_rel"]
    landing_url = canonical_url(landing_rel)
    landing_description = make_description(cfg["description"])
    landing_head = head_for(
        landing_rel,
        f"{plain_title} : sommaire par chapitre",
        landing_description,
        [
            course_json_ld(plain_title, landing_description, landing_url),
            course_breadcrumb(plain_title, landing_url, None, None),
        ],
    )
    landing_replacements = page_nav(cfg, landing_rel, paths, meta)
    landing_replacements.update({
        "__HEAD__": landing_head,
        "__DRAWER_TOC__": drawer_toc(chunks, landing_rel, modules_dir_rel),
        "__CARDS__": chapter_cards(chunks, landing_rel, modules_dir_rel),
    })
    landing_html = apply_replacements(LANDING_TEMPLATE, landing_replacements)
    (ROOT / landing_rel).write_text(landing_html, encoding="utf-8")

    full_markdown_export(lessons, ROOT / paths["md_rel"])

    words = sum(len(re.findall(r"\b[\wÀ-ÿ'-]+\b", re.sub(r"<[^>]+>", " ", s))) for s in full_sections)
    print(f"{key}: {len(chunks)} chapitres, {words} mots, essentiel + complet + sommaire")
    return chunks


if __name__ == "__main__":
    from catalog import CATALOG
    all_cfg = {c["key"]: c for c in CATALOG}
    names = sys.argv[1:] or list(all_cfg)
    for name in names:
        if name not in all_cfg:
            raise SystemExit(f"Cours inconnu : {name}")
        build_course(all_cfg[name])
