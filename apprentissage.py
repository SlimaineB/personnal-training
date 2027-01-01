#!/usr/bin/env python3
"""Moteur pédagogique commun : sources uniques, niveaux de lecture et concepts réutilisables.

Une leçon est un seul fichier Markdown contenant :
- un bloc `ESSENTIEL` structuré en six temps (problème, intuition, construction
  mentale, mécanisme réel, application, vérification) ;
- un bloc `DETAIL` optionnel, affiché à la demande comme niveau « Approfondir ».

Les concepts partagés vivent dans `concepts/*.md` et sont injectés dans les leçons
par le marqueur `<!-- CONCEPT:slug -->`. Le même contenu de base est ainsi réutilisé
dans plusieurs formations au lieu d'être dupliqué.
"""
from __future__ import annotations

import re
from functools import lru_cache
from html import escape, unescape
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
CONCEPTS_DIR = ROOT / "concepts"

ESS_START = "<!-- ESSENTIEL:DEBUT -->"
ESS_END = "<!-- ESSENTIEL:FIN -->"
DETAIL_START = "<!-- DETAIL:DEBUT -->"
DETAIL_END = "<!-- DETAIL:FIN -->"

MERMAID_RE = re.compile(r"^```mermaid[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)
QUOTED_FENCE_RE = re.compile(r"^> ```([^\n]*)\n(.*?)^> ```[ \t]*$", re.M | re.S)
DETAILS_RE = re.compile(r"<details(?:\s[^>]*)?>(.*?)</details>", re.S)
SUMMARY_RE = re.compile(r"^\s*<summary>(.*?)</summary>(.*)$", re.S)
CONCEPT_RE = re.compile(r"<!--\s*CONCEPT\s*:\s*([a-z0-9-]+)\s*-->")
ANCHOR_RE = re.compile(r'<a href="([^"]+)">(.*?)</a>', re.S)


def github_slugify(value, separator):
    value = re.sub(r"<[^>]+>", "", unescape(value)).strip().lower()
    value = re.sub(r"[^\w\s-]", "", value, flags=re.UNICODE)
    return value.replace(" ", separator)


def make_markdown():
    return markdown.Markdown(
        extensions=["extra", "toc", "sane_lists"],
        extension_configs={
            "toc": {"toc_depth": "1-4", "permalink": False, "slugify": github_slugify},
        },
        output_format="html5",
    )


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
    def fig(match):
        alt, src = match.group(1), match.group(2)
        return (
            f'<figure class="illus"><img src="{src}" alt="{alt}" loading="lazy">'
            f"<figcaption>{alt}</figcaption></figure>"
        )

    body = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)"\s*/?></p>', fig, body)
    body = re.sub(
        r"(<h3[^>]*>Vue d'ensemble</h3>.*?)(?=<h[23][ >]|$)",
        r'<div class="clair">\1</div>',
        body,
        flags=re.S,
    )

    def quote(match):
        cls = classify_quote(match.group(1))
        if not cls:
            return match.group(0)
        return match.group(0).replace("<blockquote>", f'<blockquote class="{cls}">', 1)

    return re.sub(r"<blockquote>\s*<p><strong>([^<]+)</strong>", quote, body, flags=re.S)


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


def _next_token(state, kind):
    state["serial"] += 1
    return f"PEDAGO{kind}{state['serial']}END"


@lru_cache(maxsize=1)
def load_concepts():
    concepts = {}
    if not CONCEPTS_DIR.is_dir():
        return concepts
    for path in sorted(CONCEPTS_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title_match = re.search(r"^#\s+(.+)$", text, re.M)
        title = title_match.group(1).strip() if title_match else path.stem
        levels = {"comprendre": "", "maitriser": "", "approfondir": ""}
        sections = re.split(r"^##\s+(.+)$", text, flags=re.M)
        for index in range(1, len(sections), 2):
            heading = unescape(sections[index]).strip().lower()
            body = sections[index + 1].strip()
            if heading.startswith("comprendre"):
                levels["comprendre"] = body
            elif heading.startswith("maîtriser") or heading.startswith("maitriser"):
                levels["maitriser"] = body
            elif heading.startswith("approfondir"):
                levels["approfondir"] = body
        concepts[path.stem] = {
            "slug": path.stem,
            "title": title,
            "levels": levels,
        }
    return concepts


def render_markdown(text, state=None, concepts=None, mode="chapitre", prefix=""):
    """Rend Markdown avec details, blocs de code cités et concepts partagés."""
    if state is None:
        state = {"mermaids": [], "serial": 0}
    concepts = concepts or {}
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
        token = _next_token(state, "QUOTEDCODE")
        class_attr = f' class="language-{escape(lang)}"' if lang else ""
        local_quoted_fences[token] = f"<pre><code{class_attr}>{escape(code)}</code></pre>"
        return f"\n\n{token}\n\n"

    text = QUOTED_FENCE_RE.sub(quoted_fence_repl, text)

    local_mermaids = {}

    def mermaid_repl(match):
        index = len(state["mermaids"])
        state["mermaids"].append(match.group(1).rstrip("\n"))
        token = _next_token(state, "MERMAID")
        local_mermaids[token] = index
        return f"\n\n{token}\n\n"

    text = MERMAID_RE.sub(mermaid_repl, text)

    local_concepts = {}

    def concept_repl(match):
        slug = match.group(1)
        token = _next_token(state, "CONCEPT")
        local_concepts[token] = render_concept_inline(
            slug, concepts, mode=mode, prefix=prefix
        )
        return f"\n\n{token}\n\n"

    text = CONCEPT_RE.sub(concept_repl, text)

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
        body_html, _ = render_markdown(
            body_md, state=state, concepts=concepts, mode=mode, prefix=prefix
        )
        token = _next_token(state, "DETAILS")
        local_details[token] = (
            f'<details class="answer"><summary>{escape(summary)}</summary>\n'
            f"{body_html}\n</details>"
        )
        return f"\n\n{token}\n\n"

    text = DETAILS_RE.sub(details_repl, text)

    md = make_markdown()
    body_html = md.convert(text)
    tokens = md.toc_tokens
    body_html = enhance_body(body_html)

    for token, block in local_quoted_fences.items():
        body_html = body_html.replace(f"<p>{token}</p>", block).replace(token, block)
    for token, index in local_mermaids.items():
        block = '<pre class="mermaid">' + escape(state["mermaids"][index]) + "</pre>"
        body_html = body_html.replace(f"<p>{token}</p>", block).replace(token, block)
    for token, block in local_concepts.items():
        body_html = body_html.replace(f"<p>{token}</p>", block).replace(token, block)
    for token, block in local_details.items():
        body_html = body_html.replace(f"<p>{token}</p>", block).replace(token, block)

    return body_html, tokens


def _walk_tokens(tokens):
    for token in tokens:
        yield token
        yield from _walk_tokens(token.get("children", []))


def _concept_image(slug, title):
    return f"![Schéma du concept : {title}](assets/concepts/{slug}.svg)"


def render_concept_inline(slug, concepts, mode="chapitre", prefix=""):
    concept = concepts.get(slug)
    if not concept:
        return (
            f'<aside class="concept-inline concept-missing"><p>'
            f"Concept partagé introuvable : {escape(slug)}.</p></aside>"
        )
    levels = concept["levels"]
    state = {"mermaids": [], "serial": 0}
    comprendre_md = _concept_image(slug, concept["title"]) + "\n\n" + levels["comprendre"]
    comprendre_html, _ = render_markdown(comprendre_md, state=state, concepts=None, mode="complet")
    maitriser_html, _ = render_markdown(levels["maitriser"], state=state, concepts=None, mode="complet")
    approfondir_html, _ = render_markdown(levels["approfondir"], state=state, concepts=None, mode="complet")
    out = [
        f'<aside class="concept-inline" id="concept-{escape(slug)}">',
        '<div class="concept-head"><span class="concept-kicker">Concept partagé</span> '
        f'<strong>{escape(concept["title"])}</strong></div>',
        '<div class="concept-level" data-niveau="comprendre">'
        '<div class="concept-level-label">Comprendre</div>'
        f"{comprendre_html}</div>",
        '<div class="concept-level" data-niveau="maitriser">'
        '<div class="concept-level-label">Maîtriser</div>'
        f"{maitriser_html}</div>",
    ]
    if mode == "essentiel":
        out.append(
            '<p class="concept-more">Niveau 3 disponible dans le chapitre (Approfondir).</p>'
        )
    elif mode == "complet":
        out.append(
            '<div class="concept-level" data-niveau="approfondir">'
            '<div class="concept-level-label">Approfondir</div>'
            f"{approfondir_html}</div>"
        )
    else:
        out.append(
            '<details class="concept-approfondir niveau-detail" data-niveau="approfondir">'
            '<summary>Approfondir ce concept</summary>'
            f"{approfondir_html}</details>"
        )
    out.append("</aside>")
    return "\n".join(out)


def split_lesson_text(text):
    """Extrait titre, bloc essentiel et bloc détail d'une source de leçon."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    title_match = re.search(r"^#\s+(.+)$", text, re.M)
    title = unescape(title_match.group(1).strip()) if title_match else "Leçon"
    if title_match:
        text = text[title_match.end():]
    if ESS_START in text and ESS_END in text:
        before, rest = text.split(ESS_START, 1)
        essential, rest = rest.split(ESS_END, 1)
        detail = ""
        if DETAIL_START in rest and DETAIL_END in rest:
            detail = rest.split(DETAIL_START, 1)[1].split(DETAIL_END, 1)[0]
        else:
            detail = rest.strip()
        return {
            "title": title,
            "essential": essential.strip(),
            "detail": detail.strip(),
            "marked": True,
        }
    return {"title": title, "essential": text.strip(), "detail": "", "marked": False}


def tag_lesson_levels(html):
    """Ajoute un niveau de lecture aux sections H2 de la leçon."""
    parts = re.split(r"(<h2\b[^>]*>.*?</h2>)", html, flags=re.S)
    out = []
    if parts and parts[0].strip():
        out.append(parts[0])
    for index in range(1, len(parts), 2):
        heading = parts[index]
        content = parts[index + 1] if index + 1 < len(parts) else ""
        heading_text = unescape(re.sub(r"<[^>]+>", "", heading)).strip().lower()
        level = None
        if any(key in heading_text for key in ("problème", "intuition", "construction mentale")):
            level = "comprendre"
        elif any(key in heading_text for key in ("mécanisme réel", "application", "vérification")):
            level = "maitriser"
        block = heading + content
        if level:
            out.append(
                f'<section class="lecon-section niveau-{level}" data-niveau="{level}">'
                f"{block}</section>"
            )
        else:
            out.append(block)
    return "".join(out)


def demote_headings(body):
    return re.sub(
        r"<h([1-4])(\b[^>]*)>(.*?)</h\1>",
        lambda m: f"<h{int(m.group(1)) + 1}{m.group(2)}>{m.group(3)}</h{int(m.group(1)) + 1}>",
        body,
        flags=re.S,
    )


def prefix_ids(html, prefix):
    def id_repl(match):
        value = match.group(1)
        if value.startswith(prefix + "--"):
            return match.group(0)
        return f'id="{prefix}--{value}"'

    def href_repl(match):
        value = match.group(1)
        if value.startswith(prefix + "--"):
            return match.group(0)
        return f'href="#{prefix}--{value}"'

    html = re.sub(r'id="([^"]+)"', id_repl, html)
    return re.sub(r'href="#([^"]+)"', href_repl, html)


def render_lesson(text, slug, concepts=None, mode="chapitre"):
    """Rend une leçon source unique en ses vues essentielles et détaillées."""
    concepts = concepts or {}
    data = split_lesson_text(text)
    state = {"mermaids": [], "serial": 0}
    essential_html, tokens = render_markdown(
        data["essential"], state=state, concepts=concepts, mode=mode
    )
    essential_html = tag_lesson_levels(essential_html)
    detail_html = ""
    if data["detail"]:
        detail_state = {"mermaids": [], "serial": 0}
        detail_html, _ = render_markdown(
            data["detail"], state=detail_state, concepts=concepts, mode="complet"
        )
        detail_html = demote_headings(detail_html)
    essential_html = prefix_ids(essential_html, slug)
    detail_html = prefix_ids(detail_html, f"{slug}--detail")
    steps = []
    for token in _walk_tokens(tokens):
        if token.get("level") == 2:
            steps.append(
                {
                    "id": f"{slug}--{token['id']}",
                    "name": unescape(token["name"]),
                }
            )
    detail_details = ""
    detail_plain = ""
    if detail_html:
        detail_details = (
            '<details class="niveau-detail" data-niveau="approfondir">'
            "<summary>Approfondir : le mécanisme complet, les TP et les mesures</summary>"
            f"{detail_html}</details>"
        )
        detail_plain = (
            '<section class="niveau-approfondir" data-niveau="approfondir">'
            f"{detail_html}</section>"
        )
    return {
        "title": data["title"],
        "marked": data["marked"],
        "essential_html": essential_html,
        "detail_html": detail_html,
        "detail_details": detail_details,
        "detail_plain": detail_plain,
        "body_chapter": essential_html + detail_details,
        "body_full": essential_html + detail_plain,
        "steps": steps,
        "has_mermaid": bool(state["mermaids"]),
    }


def render_full_toc(chunks):
    out = ['<ol class="toc-list">']
    for ch in chunks:
        out.append(f'<li><a href="#{escape(ch["slug"])}">{escape(ch["title"])}</a>')
        if ch["steps"]:
            out.append('<ul class="toc-sub">')
            for step in ch["steps"]:
                out.append(f'<li><a href="#{escape(step["id"])}">{escape(step["name"])}</a></li>')
            out.append("</ul>")
        out.append("</li>")
    out.append("</ol>")
    return "\n".join(out)


def level_switch_html():
    return (
        '<div class="niveau-switch no-print" role="group" aria-label="Niveau de lecture">'
        '<span class="niveau-switch-label">Profondeur :</span>'
        '<button type="button" data-level="comprendre">Comprendre</button>'
        '<button type="button" data-level="maitriser" class="active" aria-pressed="true">Maîtriser</button>'
        '<button type="button" data-level="approfondir">Approfondir</button>'
        "</div>"
    )


def concept_usage():
    """Associe chaque concept aux formations qui le référencent."""
    usage = {}
    for source in list(ROOT.glob("*/src/*.md")) + list((ROOT / "src").glob("*.md")):
        text = source.read_text(encoding="utf-8", errors="ignore")
        slugs = CONCEPT_RE.findall(text)
        if not slugs:
            continue
        if source.parent.name == "src" and source.parent.parent == ROOT:
            key = "devsecops"
        else:
            key = source.parent.parent.name
        for slug in slugs:
            usage.setdefault(slug, set()).add(key)
    return {slug: sorted(keys) for slug, keys in usage.items()}
