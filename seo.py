#!/usr/bin/env python3
"""Helpers partagés : URLs canoniques, métadonnées SEO, assets et données structurées."""
from __future__ import annotations

import hashlib
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE_URL = "https://slimaineb.github.io/personnal-training"
SITE_NAME = "Ingénierie en pratique"
SITE_DESCRIPTION = (
    "Ingénierie en pratique : plateforme de formations techniques pour ingénieurs "
    "seniors — CPU et HFT, mémoire Linux et cgroups, Rust, DevSecOps, Kubernetes "
    "Networking et CKNE, sécurité Kubernetes et CKS, performance et systèmes."
)

_ASSET_FILES = ("site.css", "site.js", "favicon.svg", "mermaid.min.js")
_ASSET_HASHES = {
    name: hashlib.sha256((ROOT / "assets" / name).read_bytes()).hexdigest()[:10]
    for name in _ASSET_FILES
}


def asset_url(prefix: str, name: str) -> str:
    return f"{prefix}assets/{name}?v={_ASSET_HASHES[name]}"


def prefix_for(rel_path: str) -> str:
    rel = rel_path.replace("\\", "/").lstrip("/")
    depth = rel.count("/")
    return "../" * depth


def canonical_url(rel_path: str) -> str:
    rel = rel_path.replace("\\", "/").lstrip("/")
    if rel == "index.html":
        return SITE_URL + "/"
    if rel.endswith("/index.html"):
        return f"{SITE_URL}/{rel[:-len('index.html')]}"
    return f"{SITE_URL}/{rel}"


def organization():
    return {
        "@type": "Organization",
        "name": SITE_NAME,
        "url": SITE_URL + "/",
        "logo": SITE_URL + "/assets/favicon.svg",
    }


def website_json_ld(description: str = SITE_DESCRIPTION):
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "url": SITE_URL + "/",
        "description": description,
        "inLanguage": "fr-FR",
        "publisher": organization(),
    }


def course_json_ld(name: str, description: str, url: str):
    return {
        "@context": "https://schema.org",
        "@type": "Course",
        "name": name,
        "description": description,
        "url": url,
        "inLanguage": "fr-FR",
        "educationalLevel": "Expert",
        "provider": organization(),
        "hasCourseInstance": {
            "@type": "CourseInstance",
            "courseMode": "online",
            "courseWorkload": "PT4H",
        },
    }


def article_json_ld(
    headline: str,
    description: str,
    url: str,
    *,
    course_name: str | None = None,
    course_url: str | None = None,
    article_type: str = "TechArticle",
):
    data = {
        "@context": "https://schema.org",
        "@type": article_type,
        "headline": headline,
        "description": description,
        "url": url,
        "inLanguage": "fr-FR",
        "publisher": organization(),
        "mainEntityOfPage": url,
    }
    if course_name and course_url:
        data["isPartOf"] = {"@type": "Course", "name": course_name, "url": course_url}
    return data


def breadcrumb_json_ld(items):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": index,
                "name": name,
                "item": url,
            }
            for index, (name, url) in enumerate(items, start=1)
        ],
    }


def _json_script(data) -> str:
    if not data:
        return ""
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f'\n<script type="application/ld+json">{payload}</script>'


def head_html(
    *,
    title: str,
    description: str,
    rel_path: str,
    json_ld=None,
    robots: str = "index, follow",
    og_type: str = "website",
) -> str:
    prefix = prefix_for(rel_path)
    url = canonical_url(rel_path)
    title_attr = escape(title)
    desc_attr = escape(description, quote=True)
    css = asset_url(prefix, "site.css")
    js = asset_url(prefix, "site.js")
    icon = asset_url(prefix, "favicon.svg")
    data = json_ld if isinstance(json_ld, list) else ([json_ld] if json_ld else [])
    ld_scripts = "".join(_json_script(item) for item in data)
    return f"""<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b1f3a">
<title>{title_attr}</title>
<meta name="description" content="{desc_attr}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{escape(url, quote=True)}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{escape(SITE_NAME, quote=True)}">
<meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{title_attr}">
<meta property="og:description" content="{desc_attr}">
<meta property="og:url" content="{escape(url, quote=True)}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{title_attr}">
<meta name="twitter:description" content="{desc_attr}">
<link rel="icon" href="{escape(icon, quote=True)}" type="image/svg+xml">
<link rel="stylesheet" href="{escape(css, quote=True)}">
<script src="{escape(js, quote=True)}" defer></script>{ld_scripts}
</head>"""


def make_description(text: str, limit: int = 158) -> str:
    clean = " ".join(text.replace("**", "").replace("*", "").split())
    if len(clean) <= limit:
        return clean
    cut = clean[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:.")
    return cut + "…"


def sitemap_xml(rel_paths) -> str:
    urls = sorted({canonical_url(path) for path in rel_paths})
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    lines.extend(f"  <url><loc>{escape(url)}</loc></url>" for url in urls)
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def robots_txt() -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {SITE_URL}/sitemap.xml\n"
    )


def not_found_html() -> str:
    description = "Page introuvable sur la plateforme de formations techniques Ingénierie en pratique."
    head = head_html(
        title="Page introuvable — Ingénierie en pratique",
        description=description,
        rel_path="404.html",
        robots="noindex, follow",
    )
    return f"""<!DOCTYPE html>
<html lang="fr">
{head}
<body id="top" class="multi">
<div class="page not-found">
  <main>
    <h1>Page introuvable</h1>
    <p>Cette adresse n'existe pas ou a été déplacée.</p>
    <p><a href="{SITE_URL}/">Revenir au catalogue des cours</a></p>
  </main>
</div>
</body>
</html>
"""


def write_crawl_files(rel_paths):
    indexable = [path for path in rel_paths if path != "404.html"]
    (ROOT / "sitemap.xml").write_text(sitemap_xml(indexable), encoding="utf-8")
    (ROOT / "robots.txt").write_text(robots_txt(), encoding="utf-8")
    (ROOT / "404.html").write_text(not_found_html(), encoding="utf-8")


def plain_summary(markdown_text: str, fallback: str = "", limit: int = 150) -> str:
    import re

    text = re.sub(r"```.*?```", "\n", markdown_text, flags=re.S)
    paragraph = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            if paragraph:
                break
            continue
        if stripped.startswith(("#", "|", ">", "- ", "* ", "+ ", "<!--")):
            if paragraph:
                break
            continue
        if re.match(r"^\d+\.\s", stripped):
            if paragraph:
                break
            continue
        paragraph.append(stripped)
    plain = " ".join(paragraph)
    plain = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", plain)
    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", plain)
    plain = re.sub(r"<[^>]+>", " ", plain)
    plain = re.sub(r"[`*_~]", "", plain)
    plain = re.sub(r"\s+", " ", plain).strip()
    if not plain:
        return make_description(fallback, limit)
    return make_description(plain, limit)
