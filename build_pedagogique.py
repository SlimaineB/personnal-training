#!/usr/bin/env python3
"""Construit les formations pédagogiques (résumés illustrés) des cours migrés.

Les sources Markdown et les SVG restent dans `<cours>/pedagogique/` ; le script
génère les pages HTML au même endroit, avec la charte du site, les liens vers
les autres versions et le rendu des diagrammes Mermaid.
"""
import re
import sys
from html import escape, unescape
from pathlib import Path

import markdown

from build import wrap_tables
from catalog import COURSES
from seo import (
    SITE_URL, article_json_ld, asset_url, breadcrumb_json_ld, canonical_url,
    head_html, make_description, prefix_for,
)

ROOT = Path(__file__).resolve().parent

MERMAID_RE = re.compile(r"^```mermaid[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)
QUOTED_FENCE_RE = re.compile(r"^> ```([^\n]*)\n(.*?)^> ```[ \t]*$", re.M | re.S)
DETAILS_RE = re.compile(r"<details(?:\s[^>]*)?>(.*?)</details>", re.S)
SUMMARY_RE = re.compile(r"^\s*<summary>(.*?)</summary>(.*)$", re.S)
ANCHOR_RE = re.compile(r'<a href="([^"]+)">(.*?)</a>', re.S)

PEDAGO_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
__HEAD__
<body id="top" class="multi">
<div class="progress" id="progress" aria-hidden="true"></div>
<nav class="topbar no-print" aria-label="Navigation du support">
  <a class="topbar-brand" href="index.html">__BRAND__ <small>formation pédagogique</small></a>
  <div class="topbar-actions">
    <button type="button" class="menu-btn" id="menuBtn" aria-controls="tocDrawer" aria-expanded="false">☰ Sommaire</button>
    <a class="btn" href="../../index.html">Tous les cours</a>
    <a class="btn" href="../index.html">Par chapitre</a>
    <a class="btn" href="../condense.html">Version condensée</a>
    <a class="btn" href="../cours-complet.html">Cours complet</a>
    <a class="btn" href="#" onclick="window.print();return false;">Imprimer</a>
  </div>
</nav>
<div class="drawer-overlay" id="drawerOverlay"></div>
<aside class="toc-drawer no-print" id="tocDrawer" aria-label="Sommaire de la formation pédagogique" aria-hidden="true">
  <div class="drawer-head">
    <strong>Formation pédagogique</strong>
    <button type="button" id="closeDrawer" aria-label="Fermer le sommaire">✕</button>
  </div>
  <div class="drawer-body" id="drawerToc">__DRAWER__</div>
</aside>
<div class="page __BODY_CLASS__">
  <main class="content chapter-page">
__BREADCRUMB__
__BODY__
__PAGER__
  </main>
  <p class="print-hint">__PRINT_HINT__</p>
</div>
<a class="back-top no-print" id="toTop" href="#top" aria-label="Retour en haut de page">↑</a>
__MERMAID_SCRIPT__
</body>
</html>
"""


def github_slugify(value, separator):
    """Slug conforme à celui utilisé par GitHub pour les liens des sources."""
    value = re.sub(r"<[^>]+>", "", unescape(value)).strip().lower()
    value = re.sub(r"[^\w\s-]", "", value, flags=re.UNICODE)
    return value.replace(" ", separator)


def make_markdown():
    return markdown.Markdown(
        extensions=["extra", "toc", "sane_lists"],
        extension_configs={
            "toc": {"toc_depth": "1-2", "permalink": False, "slugify": github_slugify},
        },
        output_format="html5",
    )


def next_token(state, kind):
    state["serial"] += 1
    return f"PEDAGO{kind}{state['serial']}END"


def render_markdown(text, state):
    """Rend un Markdown en HTML, avec details, Mermaid et ancres comprises."""
    local_quoted_fences = {}

    def quoted_fence_repl(match):
        lang = match.group(1).strip()
        lines = []
        for line in match.group(2).splitlines():
            if line.startswith(">"):
                line = line[1:]
                if line.startswith(" "):
                    line = line[1:]
            lines.append(line)
        code = "\n".join(lines).rstrip("\n")
        token = next_token(state, "QUOTEDCODE")
        class_attr = f' class="language-{escape(lang)}"' if lang else ""
        local_quoted_fences[token] = (
            f"<pre><code{class_attr}>{escape(code)}</code></pre>"
        )
        return f"\n\n{token}\n\n"

    text = QUOTED_FENCE_RE.sub(quoted_fence_repl, text)

    local_mermaids = {}

    def mermaid_repl(match):
        index = len(state["mermaids"])
        state["mermaids"].append(match.group(1).rstrip("\n"))
        token = next_token(state, "MERMAID")
        local_mermaids[token] = index
        return f"\n\n{token}\n\n"

    text = MERMAID_RE.sub(mermaid_repl, text)

    local_details = {}

    def details_repl(match):
        inner = match.group(1)
        summary_match = SUMMARY_RE.match(inner)
        if summary_match:
            summary = summary_match.group(1).strip()
            body_md = summary_match.group(2).strip()
        else:
            summary = "Voir la réponse"
            body_md = inner.strip()
        body_html, _ = render_markdown(body_md, state)
        token = next_token(state, "DETAILS")
        local_details[token] = (
            f'<details class="answer"><summary>{escape(summary)}</summary>\n'
            f"{body_html}\n</details>"
        )
        return f"\n\n{token}\n\n"

    text = DETAILS_RE.sub(details_repl, text)

    md = make_markdown()
    body_html = wrap_tables(md.convert(text))

    for token, block in local_quoted_fences.items():
        body_html = body_html.replace(f"<p>{token}</p>", block).replace(token, block)
    for token, index in local_mermaids.items():
        block = '<pre class="mermaid">' + escape(state["mermaids"][index]) + "</pre>"
        body_html = body_html.replace(f"<p>{token}</p>", block).replace(token, block)
    for token, block in local_details.items():
        body_html = body_html.replace(f"<p>{token}</p>", block).replace(token, block)

    return body_html, md.toc_tokens


def rewrite_markdown_links(body_html):
    def repl(match):
        url, label = match.group(1), match.group(2)
        if url.startswith(("http://", "https://", "mailto:", "#")):
            return match.group(0)
        path, sep, fragment = url.partition("#")
        if path == "README.md":
            path = "index.html"
        elif path.endswith(".md"):
            path = path[:-3] + ".html"
        if label.endswith(".md"):
            label = label[:-3] + ".html"
        return f'<a href="{path}{sep}{fragment}">{label}</a>'

    return ANCHOR_RE.sub(repl, body_html)


def render_page_toc(children, label="Dans cette page"):
    if not children:
        return ""
    items = "\n".join(
        f'<li><a href="#{c["id"]}">{escape(c["name"])}</a></li>'
        for c in children
    )
    return (
        f'<details class="toc-box chapter-toc" open>'
        f"<summary>{label}</summary>"
        f'<ul class="chapter-toc-list">{items}</ul>'
        "</details>"
    )


def render_drawer(pages, current_slug):
    out = ['<ol class="toc-list">']
    for page in pages:
        label = "Présentation" if page["slug"] == "index" else page["title"]
        href = "#top" if page["slug"] == current_slug else f'{page["slug"]}.html'
        out.append(f'<li><a href="{href}">{escape(label)}</a>')
        if page["children"]:
            out.append('<ul class="toc-sub">')
            for child in page["children"]:
                if page["slug"] == current_slug:
                    anchor = f'#{child["id"]}'
                else:
                    anchor = f'{page["slug"]}.html#{child["id"]}'
                out.append(f'<li><a href="{anchor}">{escape(child["name"])}</a></li>')
            out.append("</ul>")
        out.append("</li>")
    out.append("</ol>")
    return "\n".join(out)


def render_pager(chapters, index):
    prev_link = '<a class="prev" href="index.html"><small>Sommaire</small>← Formation pédagogique</a>'
    next_link = '<a class="next" href="index.html"><small>Fin de la formation</small>Retour au sommaire</a>'
    if index > 0:
        prev = chapters[index - 1]
        prev_link = (
            f'<a class="prev" href="{prev["slug"]}.html"><small>Chapitre précédent</small>'
            f'← {escape(prev["title"])}</a>'
        )
    if index < len(chapters) - 1:
        nxt = chapters[index + 1]
        next_link = (
            f'<a class="next" href="{nxt["slug"]}.html"><small>Chapitre suivant</small>'
            f'{escape(nxt["title"])} →</a>'
        )
    return f'<nav class="pager no-print" aria-label="Navigation entre chapitres">{prev_link}{next_link}</nav>'


def build_course_pedagogique(cfg):
    key = cfg["key"]
    src_dir = ROOT / key / "pedagogique"
    md_files = sorted(src_dir.glob("*.md"))
    if not (src_dir / "README.md").exists():
        raise SystemExit(f"Source pédagogique introuvable : {src_dir / 'README.md'}")
    ordered = [src_dir / "README.md"] + [p for p in md_files if p.name != "README.md"]

    pages = []
    for path in ordered:
        slug = "index" if path.name == "README.md" else path.stem
        state = {"mermaids": [], "serial": 0}
        body_html, tokens = render_markdown(path.read_text(encoding="utf-8"), state)
        body_html = rewrite_markdown_links(body_html)
        h1s = [t for t in tokens if t["level"] == 1]
        if h1s:
            title = unescape(h1s[0]["name"])
            children = [
                {**c, "name": unescape(c["name"])}
                for c in h1s[0].get("children", [])
                if c["level"] == 2
            ]
        else:
            title = path.stem
            children = []
        pages.append({
            "slug": slug,
            "path": path,
            "title": title,
            "children": children,
            "body": body_html,
            "mermaids": len(state["mermaids"]),
        })

    chapters = [p for p in pages if p["slug"] != "index"]
    course_title = unescape(cfg["title"])
    brand = cfg["brand"]
    course_url = canonical_url(f"{key}/index.html")
    pedagogique_url = canonical_url(f"{key}/pedagogique/index.html")

    for page in pages:
        slug = page["slug"]
        body = page["body"]
        toc_label = "Dans cette page" if slug == "index" else "Dans ce chapitre"
        page_toc = render_page_toc(page["children"], toc_label)
        if page_toc:
            m = re.search(r"</h1>", body)
            if m:
                body = body[: m.end()] + "\n" + page_toc + body[m.end():]
            else:
                body = page_toc + "\n" + body

        if slug == "index":
            breadcrumb = (
                '<p class="breadcrumb pedago-breadcrumb no-print">'
                '<a href="../index.html">Cours</a> › <span>Formation pédagogique</span></p>'
            )
            pager = ""
            body_class = "pedago-index"
        else:
            breadcrumb = (
                '<p class="breadcrumb pedago-breadcrumb no-print">'
                '<a href="../index.html">Cours</a> › '
                '<a href="index.html">Formation pédagogique</a> › '
                f'<span>{escape(page["title"])}</span></p>'
            )
            pager = render_pager(chapters, chapters.index(page))
            body_class = "pedago-chapter"

        out_name = "index.html" if slug == "index" else f"{slug}.html"
        rel_path = f"{key}/pedagogique/{out_name}"
        page_url = canonical_url(rel_path)
        page_title = f'{page["title"]} — Formation pédagogique {course_title}'
        page_description = make_description(
            f'{page["title"]} ({course_title}) : {cfg["description"]}'
        )
        crumbs = [
            ("Accueil", SITE_URL + "/"),
            (course_title, course_url),
        ]
        if slug != "index":
            crumbs.append(("Formation pédagogique", pedagogique_url))
        crumbs.append((page["title"], page_url))
        head = head_html(
            title=page_title,
            description=page_description,
            rel_path=rel_path,
            og_type="article",
            json_ld=[
                article_json_ld(
                    page_title,
                    page_description,
                    page_url,
                    course_name=course_title,
                    course_url=course_url,
                ),
                breadcrumb_json_ld(crumbs),
            ],
        )
        prefix = prefix_for(rel_path)
        mermaid_script = (
            f'<script src="{asset_url(prefix, "mermaid.min.js")}"></script>'
            if page["mermaids"] else ""
        )

        html_out = (
            PEDAGO_TEMPLATE
            .replace("__HEAD__", head)
            .replace("__BRAND__", brand)
            .replace("__DRAWER__", render_drawer(pages, slug))
            .replace("__BODY_CLASS__", body_class)
            .replace("__BREADCRUMB__", breadcrumb)
            .replace("__BODY__", body)
            .replace("__PAGER__", pager)
            .replace("__PRINT_HINT__", (
                f"<strong>{escape(course_title)} — Formation pédagogique.</strong> "
                "Support pédagogique : vérifiez les versions, mesures et sources primaires "
                "avant toute utilisation en production."
            ))
            .replace("__MERMAID_SCRIPT__", mermaid_script)
        )
        (src_dir / out_name).write_text(html_out, encoding="utf-8")
        print(f"{key}/pedagogique/{out_name}: {page['mermaids']} diagrammes Mermaid")

    return pages


def main():
    keys = sys.argv[1:] or [k for k, c in COURSES.items() if c.get("pedagogique_href")]
    for key in keys:
        if key not in COURSES:
            raise SystemExit(f"Cours inconnu : {key}")
        if not COURSES[key].get("pedagogique_href"):
            raise SystemExit(f"Cours sans formation pédagogique déclarée : {key}")
        build_course_pedagogique(COURSES[key])


if __name__ == "__main__":
    main()
