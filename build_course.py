#!/usr/bin/env python3
"""Construit un cours autonome : page complète, chapitres éclatés et page de garde."""
import re
import sys
from html import escape, unescape
from pathlib import Path

import markdown

from build import (
    make_markdown, wrap_tables, render_page_toc,
    render_global_toc, render_toc_html, render_toc_md, demote_headings,
)
from catalog import COURSES
from seo import (
    SITE_URL, article_json_ld, breadcrumb_json_ld, canonical_url,
    course_json_ld, head_html, make_description, plain_summary,
)

ROOT = Path(__file__).resolve().parent


def split_sources(src_dir):
    chunks = []
    for path in sorted(src_dir.glob("*.md")):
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


def slug_for(title):
    if title.startswith("Avant-propos"):
        return "avant-propos", "front"
    if title.startswith("Examen"):
        return "examen", "exam"
    m = re.match(r"Module\s+(\d+)", title)
    if m:
        return f"module-{int(m.group(1)):02d}", "module"
    m = re.match(r"Annexe\s+([A-Z])", title)
    if m:
        return f"annexe-{m.group(1).lower()}", "annexe"
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "chapitre", "module"


def classify_quote(text):
    t = unescape(text).strip().lower()
    if t.startswith("à retenir") or t.startswith("a retenir"):
        return "retenir"
    if t.startswith("erreur") or t.startswith("piège") or t.startswith("piege"):
        return "piege"
    if t.startswith("en production"):
        return "pro"
    if t.startswith("à savoir expliquer"):
        return "expliquer"
    return ""


def enhance_body(body):
    def fig(m):
        alt, src = m.group(1), m.group(2)
        return (
            f'<figure class="illus"><img src="{src}" alt="{alt}" loading="lazy">'
            f"<figcaption>{alt}</figcaption></figure>"
        )
    body = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)"\s*/?></p>', fig, body)
    body = re.sub(
        r"(<h3[^>]*>Vue d'ensemble</h3>.*?)(?=<h[23][ >]|$)",
        r'<div class="clair">\1</div>',
        body, flags=re.S,
    )

    def quote(m):
        cls = classify_quote(m.group(1))
        if not cls:
            return m.group(0)
        return m.group(0).replace("<blockquote>", f'<blockquote class="{cls}">', 1)

    body = re.sub(r'<blockquote>\s*<p><strong>([^<]+)</strong>', quote, body, flags=re.S)
    return body


def render_chunk(chunk_md):
    md = make_markdown()
    body = enhance_body(wrap_tables(md.convert(chunk_md)))
    tokens = md.toc_tokens
    title = unescape(tokens[0]["name"]) if tokens else chunk_md.splitlines()[0].lstrip("# ").strip()
    children = [
        {**c, "name": unescape(c["name"])}
        for c in (tokens[0].get("children", []) if tokens else [])
        if c["level"] == 2
    ]
    slug, category = slug_for(title)
    rest = chunk_md.split("\n", 1)[1] if "\n" in chunk_md else ""
    return {
        "title": title,
        "slug": slug,
        "category": category,
        "body": body,
        "children": children,
        "summary": plain_summary(rest, fallback=title),
    }


def split_card_title(title):
    for separator in (" — ", " : ", " – "):
        if separator in title:
            kicker, rest = title.split(separator, 1)
            rest = rest[:1].upper() + rest[1:]
            return kicker, rest
    return "Chapitre", title


def cards_html(chunks, prefix=""):
    def card(ch):
        kicker, rest = split_card_title(ch["title"])
        count = len(ch["children"])
        meta = f"{count} sections" if count else "1 page"
        return (
            f'<a class="chapter-card" href="{prefix}{ch["slug"]}.html">'
            f'<span class="card-kicker">{escape(kicker)}</span>'
            f'<strong>{escape(rest)}</strong>'
            f'<span class="card-meta">{meta}</span></a>'
        )
    groups = [
        ("Avant-propos et modules", [c for c in chunks if c["category"] in ("front", "module", "exam")]),
        ("Annexes", [c for c in chunks if c["category"] == "annexe"]),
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


def drawer_toc(chunks, prefix="", current_slug=None):
    out = ['<ol class="toc-list">']
    for ch in chunks:
        if current_slug == ch["slug"]:
            href = "#top"
        else:
            href = f'{prefix}{ch["slug"]}.html'
        out.append(f'<li><a href="{href}">{escape(ch["title"])}</a>')
        if ch["children"]:
            out.append('<ul class="toc-sub">')
            for c in ch["children"]:
                if current_slug == ch["slug"]:
                    anchor = f'#{c["id"]}'
                else:
                    anchor = f'{prefix}{ch["slug"]}.html#{c["id"]}'
                out.append(f'<li><a href="{anchor}">{escape(c["name"])}</a></li>')
            out.append('</ul>')
        out.append('</li>')
    out.append('</ol>')
    return "\n".join(out)


def pager(chunks, index, landing="../index.html"):
    prev_link = f'<a class="prev" href="{landing}"><small>Sommaire</small>← Tous les chapitres</a>'
    next_link = f'<a class="next" href="{landing}"><small>Fin du cours</small>Retour au sommaire</a>'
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


MULTI_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="multi">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="../../index.html">__BRAND__ <small>édition 2026</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
    <a class="btn" href="../../index.html">Tous les cours</a>
    <a class="btn" href="../condense.html">Version condensée</a>
    <a class="btn" href="../cours-complet.html">Version complète</a>
    __PEDAGOGIQUE_BTN_UP__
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
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="../index.html">__BRAND__ <small>édition 2026</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
    <a class="btn" href="../index.html">Tous les cours</a>
    <a class="btn" href="condense.html">Version condensée (2-4 h)</a>
    <a class="btn" href="cours-complet.html">Cours complet (une page)</a>
    __PEDAGOGIQUE_BTN__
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
      <span class="eyebrow">__EYEBROW__</span>
      <h1 class="cover-title">__TITLE_HTML__</h1>
      <p class="cover-sub">__SUBTITLE__</p>
      <div class="cover-chips">__CHIPS__</div>
    </div>
    <div class="cover-bottom">
      <div><strong>Public</strong>__AUDIENCE__</div>
      <div><strong>Format</strong>__FORMAT__</div>
      <div><strong>Versions</strong><a href="condense.html" style="color:#8fe4ec">Condensée (2-4 h)</a> &middot; <a href="cours-complet.html" style="color:#8fe4ec">Complète (une page)</a>__PEDAGOGIQUE_VERSION__</div>
    </div>
  </header>
  <section>
    <p class="small" style="margin-top:20px">Pour une première lecture, commencez par la <a href="condense.html">version condensée</a> : chaque chapitre renvoie aux sections correspondantes du cours complet. Un chapitre par page, avec navigation précédent/suivant et sommaire complet dans le tiroir. Pour imprimer l'ensemble, utilisez la version complète.</p>
    __CARDS__
  </section>
  <p class="print-hint"><strong>__COURSE_TITLE__ &mdash; édition décembre 2026.</strong> Support pédagogique : vérifiez les versions, mesures et sources primaires avant toute utilisation en production.</p>
</main>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
</body>
</html>
"""


FULL_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="full">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="../index.html">__BRAND__ <small>édition 2026</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
    <a class="btn" href="../index.html">Tous les cours</a>
    <a class="btn" href="condense.html">Version condensée</a>
    <a class="btn" href="index.html">Par chapitre</a>
    __PEDAGOGIQUE_BTN__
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
    <p class="toc-intro">Les liens sont cliquables à l'écran comme dans le PDF exporté. Sur mobile, le bouton «&nbsp;Sommaire&nbsp;» ouvre le plan en tiroir. Pour imprimer : format A4, marges par défaut, cocher «&nbsp;Imprimer les arrière-plans&nbsp;» (Chrome/Edge) ou activer les couleurs d'arrière-plan (Firefox). Version condensée : <a href="condense.html">parcours essentiel en 2 à 4 heures</a> ; version éclatée par chapitre : <a href="index.html">sommaire par module</a>.</p>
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



CONDENSED_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="multi">
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="../index.html">__BRAND__ <small>édition 2026</small></a>
  <div class="topbar-actions">
    <a class="btn" href="../index.html">Tous les cours</a>
    <a class="btn" href="index.html">Par chapitre</a>
    <a class="btn" href="cours-complet.html">Cours complet</a>
    __PEDAGOGIQUE_BTN__
    <a class="btn" href="#" onclick="window.print();return false;">Imprimer</a>
  </div>
</nav>
<div class="page">
  <main class="content chapter-page">
__BODY__
  </main>
  <p class="print-hint"><strong>__COURSE_TITLE__ &mdash; édition décembre 2026.</strong> Version condensée : chaque chapitre renvoie aux sections correspondantes du cours complet.</p>
</div>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
</body>
</html>
"""

def build_course(cfg):
    key = cfg["key"]
    src_dir = ROOT / key / "src"
    out_dir = ROOT / key
    pages_dir = out_dir / "modules"
    pages_dir.mkdir(parents=True, exist_ok=True)
    for old in pages_dir.glob("*.html"):
        old.unlink()

    raw_chunks = split_sources(src_dir)
    chunks = [render_chunk(text) for text in raw_chunks]
    if not chunks:
        raise SystemExit(f"Aucun contenu dans {src_dir}")

    course_title_plain = unescape(cfg["course_title"])
    course_url = canonical_url(f"{key}/index.html")
    pedagogique = bool(cfg.get("pedagogique_href"))
    common = {
        "__BRAND__": cfg["brand"],
        "__COURSE_TITLE__": cfg["course_title"],
        "__EYEBROW__": cfg["eyebrow"],
        "__TITLE_HTML__": cfg["title_html"],
        "__SUBTITLE__": cfg["subtitle"],
        "__CHIPS__": cfg["chips"],
        "__AUDIENCE__": cfg["audience"],
        "__FORMAT__": cfg["format"],
        "__PEDAGOGIQUE_BTN__": (
            '<a class="btn" href="pedagogique/index.html">Formation pédagogique</a>'
            if pedagogique else ""
        ),
        "__PEDAGOGIQUE_BTN_UP__": (
            '<a class="btn" href="../pedagogique/index.html">Formation pédagogique</a>'
            if pedagogique else ""
        ),
        "__PEDAGOGIQUE_VERSION__": (
            ' &middot; <a href="pedagogique/index.html" style="color:#8fe4ec">Formation pédagogique</a>'
            if pedagogique else ""
        ),
    }

    for index, ch in enumerate(chunks):
        toc = render_page_toc(ch["children"])
        body = ch["body"]
        body = body.replace('src="assets/', 'src="../assets/').replace('href="assets/', 'href="../assets/')
        if toc:
            m = re.search(r"</h1>", body)
            if m:
                body = body[:m.end()] + "\n" + toc + body[m.end():]
            else:
                body = toc + "\n" + body
        breadcrumb = (
            f'<p class="breadcrumb no-print"><a href="../index.html">Sommaire du cours</a> '
            f'&rsaquo; <span>{escape(ch["title"])}</span></p>'
        )
        rel_path = f"{key}/modules/{ch['slug']}.html"
        page_url = canonical_url(rel_path)
        title = f'{ch["title"]} | {course_title_plain}'
        description = make_description(f'{ch["title"]} ({course_title_plain}) : {ch["summary"]}')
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
                    course_name=course_title_plain,
                    course_url=course_url,
                ),
                breadcrumb_json_ld([
                    ("Accueil", SITE_URL + "/"),
                    (course_title_plain, course_url),
                    (ch["title"], page_url),
                ]),
            ],
        )
        html = (MULTI_TEMPLATE
                .replace("__HEAD__", head)
                .replace("__DRAWER_TOC__", drawer_toc(chunks, "", ch["slug"]))
                .replace("__BODY__", breadcrumb + "\n" + body)
                .replace("__PAGER__", pager(chunks, index)))
        for k, v in common.items():
            html = html.replace(k, v)
        (pages_dir / f'{ch["slug"]}.html').write_text(html, encoding="utf-8")

    landing_rel = f"{key}/index.html"
    landing_head = head_html(
        title=f"{course_title_plain} : sommaire par chapitre",
        description=cfg["description"],
        rel_path=landing_rel,
        json_ld=[
            course_json_ld(course_title_plain, cfg["description"], course_url),
            breadcrumb_json_ld([
                ("Accueil", SITE_URL + "/"),
                (course_title_plain, course_url),
            ]),
        ],
    )
    landing = (LANDING_TEMPLATE
               .replace("__HEAD__", landing_head)
               .replace("__DRAWER_TOC__", drawer_toc(chunks, "modules/"))
               .replace("__CARDS__", cards_html(chunks, "modules/")))
    for k, v in common.items():
        landing = landing.replace(k, v)
    (out_dir / "index.html").write_text(landing, encoding="utf-8")

    assembled = "\n\n".join(raw_chunks) + "\n"
    md = make_markdown()
    full_body = demote_headings(enhance_body(wrap_tables(md.convert(assembled))))
    toc_html = render_toc_html(md.toc_tokens)
    toc_md = render_toc_md(md.toc_tokens)
    full_rel = f"{key}/cours-complet.html"
    full_description = make_description(f"Cours complet {course_title_plain} : {cfg['description']}")
    full_head = head_html(
        title=f"{course_title_plain} : cours complet",
        description=full_description,
        rel_path=full_rel,
        og_type="article",
        json_ld=[
            article_json_ld(
                f"{course_title_plain} : cours complet",
                full_description,
                canonical_url(full_rel),
                course_name=course_title_plain,
                course_url=course_url,
            ),
            breadcrumb_json_ld([
                ("Accueil", SITE_URL + "/"),
                (course_title_plain, course_url),
                ("Cours complet", canonical_url(full_rel)),
            ]),
        ],
    )
    full = (FULL_TEMPLATE
            .replace("__HEAD__", full_head)
            .replace("__TOC__", toc_html)
            .replace("__BODY__", full_body)
            .replace("__PREREQS__", cfg.get("prereqs", cfg["audience"])))
    for k, v in common.items():
        full = full.replace(k, v)
    (out_dir / "cours-complet.html").write_text(full, encoding="utf-8")
    condense_path = ROOT / key / "condense.md"
    if condense_path.exists():
        md_condensed = make_markdown()
        condensed_body = enhance_body(wrap_tables(md_condensed.convert(condense_path.read_text(encoding="utf-8").strip())))
        condensed_rel = f"{key}/condense.html"
        condensed_description = (
            f"Version condensée de {course_title_plain} : parcours essentiel de 2 à 4 heures, "
            "chapitres résumés et liens vers le cours complet."
        )
        condensed_head = head_html(
            title=f"{course_title_plain} : version condensée (2 à 4 h)",
            description=condensed_description,
            rel_path=condensed_rel,
            og_type="article",
            json_ld=[
                article_json_ld(
                    f"{course_title_plain} : version condensée",
                    condensed_description,
                    canonical_url(condensed_rel),
                    course_name=course_title_plain,
                    course_url=course_url,
                ),
                breadcrumb_json_ld([
                    ("Accueil", SITE_URL + "/"),
                    (course_title_plain, course_url),
                    ("Version condensée", canonical_url(condensed_rel)),
                ]),
            ],
        )
        condensed = (CONDENSED_TEMPLATE
                     .replace("__HEAD__", condensed_head)
                     .replace("__BODY__", condensed_body))
        for k, v in common.items():
            condensed = condensed.replace(k, v)
        (out_dir / "condense.html").write_text(condensed, encoding="utf-8")
    (out_dir / "cours-complet.md").write_text(
        assembled.replace("<!-- TOC -->", toc_md, 1), encoding="utf-8"
    )

    text_only = re.sub(r"<[^>]+>", " ", full_body)
    words = len(re.findall(r"\b[\wÀ-ÿ'-]+\b", text_only))
    print(f'{key}: {len(chunks)} chapitres + index, {words} mots, {len(full)//1024} Ko (complet)')
    return chunks


if __name__ == "__main__":
    names = sys.argv[1:] or list(COURSES)
    for name in names:
        if name not in COURSES:
            raise SystemExit(f"Cours inconnu : {name}")
        build_course(COURSES[name])
