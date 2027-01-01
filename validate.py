#!/usr/bin/env python3
"""Valide le site généré : SEO, liens internes, ancres, structure et données structurées."""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urldefrag

from seo import SITE_URL, canonical_url

ROOT = Path(__file__).resolve().parent
EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "tel:", "javascript:", "data:")


def generated_pages():
    pages = []
    for path in ROOT.rglob("*.html"):
        rel = path.relative_to(ROOT)
        if any(part.startswith(".") for part in rel.parts):
            continue
        pages.append(rel.as_posix())
    return sorted(pages)


class PageCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.links = []
        self.h1 = 0
        self.main = 0
        self.in_script = False
        self.script_attrs = {}
        self.script_buf = []
        self.json_ld = []
        self.style_tags = 0
        self.inline_scripts = 0
        self.meta = {}
        self.links_rel = {}
        self.title = ""
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "h1":
            self.h1 += 1
        if tag == "main":
            self.main += 1
        if tag == "style":
            self.style_tags += 1
        if tag == "script":
            self.script_attrs = attrs
            self.in_script = True
            self.script_buf = []
            if "src" not in attrs and attrs.get("type") != "application/ld+json":
                self.inline_scripts += 1
        if tag == "meta":
            key = attrs.get("name") or attrs.get("property")
            if key:
                self.meta[key] = attrs.get("content", "")
        if tag == "link":
            rel = attrs.get("rel", "")
            if rel:
                self.links_rel[rel] = attrs.get("href", "")
        if tag == "title":
            self.in_title = True
        if tag in ("a", "link") and "href" in attrs:
            self.links.append(("href", attrs["href"]))
        if tag in ("img", "script", "source") and "src" in attrs:
            self.links.append(("src", attrs["src"]))

    def handle_endtag(self, tag):
        if tag == "script" and self.in_script:
            content = "".join(self.script_buf).strip()
            if self.script_attrs.get("type") == "application/ld+json":
                self.json_ld.append(content)
            self.in_script = False
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_script:
            self.script_buf.append(data)
        if self.in_title:
            self.title += data


def validate_site(verbose=True):
    errors = []
    warnings = []
    pages = generated_pages()
    parsed = {}
    titles = {}
    descriptions = {}
    canonicals = {}
    for rel in pages:
        text = (ROOT / rel).read_text(encoding="utf-8")
        template_placeholder = re.search(
            r"__(?:HEAD|CSS|SCRIPT|TITLE|DESCRIPTION|BODY|TOC|DRAWER_TOC|PAGER|CARDS|"
            r"SITE_MENU|CATEGORY_CHIPS|CATALOG_CARDS|CATALOG_COUNT_LABEL|COURSE_COUNT|"
            r"MODULE_COUNT|TP_COUNT|EXAM_COUNT|BRAND|COURSE_TITLE|EYEBROW|TITLE_HTML|"
            r"SUBTITLE|CHIPS|AUDIENCE|FORMAT|PREREQS|PLATFORM|CONCEPTS|LANDING|"
            r"ESSENTIAL|FULL|CHAPTER_TITLE|TOC_INTRO|LEVEL_SWITCH|CONCEPT_COUNT)__",
            text,
        )
        if template_placeholder:
            errors.append(f"{rel}: placeholder non remplacé ({template_placeholder.group(0)})")
        parser = PageCollector()
        parser.feed(text)
        parsed[rel] = parser
        title = unescape(parser.title.strip())
        description = parser.meta.get("description", "").strip()
        canonical = parser.links_rel.get("canonical", "").strip()
        if not title:
            errors.append(f"{rel}: <title> manquant")
        if not description:
            errors.append(f"{rel}: meta description manquante")
        if rel != "404.html":
            if not canonical:
                errors.append(f"{rel}: canonical manquant")
            elif canonical != canonical_url(rel):
                errors.append(f"{rel}: canonical {canonical} != {canonical_url(rel)}")
            if parser.meta.get("robots", "").startswith("noindex"):
                errors.append(f"{rel}: page indexable marquée noindex")
        else:
            if not parser.meta.get("robots", "").startswith("noindex"):
                errors.append("404.html: doit être noindex")
        if parser.h1 != 1:
            errors.append(f"{rel}: {parser.h1} balise(s) <h1> (attendu 1)")
        if parser.main != 1:
            errors.append(f"{rel}: {parser.main} balise(s) <main> (attendu 1)")
        if parser.style_tags:
            errors.append(f"{rel}: {parser.style_tags} bloc(s) <style> inline")
        if parser.inline_scripts:
            errors.append(f"{rel}: {parser.inline_scripts} script(s) inline")
        if parser.meta.get("og:title") != title:
            warnings.append(f"{rel}: og:title différent du title")
        if parser.meta.get("og:description") != description:
            warnings.append(f"{rel}: og:description différente de la description")
        if rel != "404.html":
            titles.setdefault(title, []).append(rel)
            descriptions.setdefault(description, []).append(rel)
            canonicals.setdefault(canonical, []).append(rel)
        ids = parser.ids
        if len(ids) != len(set(ids)):
            dup = sorted({i for i in ids if ids.count(i) > 1})
            errors.append(f"{rel}: id(s) dupliqué(s) : {', '.join(dup[:5])}")
        for raw in parser.json_ld:
            try:
                json.loads(raw)
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: JSON-LD invalide ({exc})")

    for label, mapping in (("title", titles), ("description", descriptions), ("canonical", canonicals)):
        for value, files in mapping.items():
            if len(files) > 1:
                errors.append(f"{label} dupliqué ({value[:70]}...) : {', '.join(files)}")

    # Liens internes et ancres
    page_ids = {rel: set(p.ids) for rel, p in parsed.items()}
    for rel, parser in parsed.items():
        base_dir = (ROOT / rel).parent
        for kind, raw_link in parser.links:
            link = raw_link.strip()
            if not link or link.startswith("#") or link.startswith(EXTERNAL_PREFIXES):
                continue
            if link.startswith("//"):
                continue
            link_no_query = unquote(link.split("?", 1)[0])
            path_part, _, frag = link_no_query.partition("#")
            if not path_part:
                continue
            target = (base_dir / path_part).resolve()
            try:
                target_rel = target.relative_to(ROOT).as_posix()
            except ValueError:
                errors.append(f"{rel}: lien sort du dépôt : {raw_link}")
                continue
            if not target.exists():
                errors.append(f"{rel}: lien cassé : {raw_link}")
                continue
            if frag and target.suffix == ".html":
                if target_rel not in page_ids:
                    errors.append(f"{rel}: ancre vers page non indexée : {raw_link}")
                elif unquote(frag) not in page_ids[target_rel]:
                    errors.append(f"{rel}: ancre introuvable : {raw_link}")

    # Sitemap, robots, 404
    sitemap_path = ROOT / "sitemap.xml"
    robots_path = ROOT / "robots.txt"
    if not sitemap_path.exists():
        errors.append("sitemap.xml: absent")
    else:
        try:
            tree = ET.parse(sitemap_path)
            locs = {el.text for el in tree.getroot().iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
        except ET.ParseError as exc:
            errors.append(f"sitemap.xml: XML invalide ({exc})")
            locs = set()
        expected = {canonical_url(rel) for rel in pages if rel != "404.html"}
        missing = expected - locs
        extra = locs - expected
        if missing:
            errors.append(f"sitemap.xml: {len(missing)} URL(s) manquante(s) (ex. {sorted(missing)[0]})")
        if extra:
            errors.append(f"sitemap.xml: {len(extra)} URL(s) en trop (ex. {sorted(extra)[0]})")
    if not robots_path.exists():
        errors.append("robots.txt: absent")
    elif f"{SITE_URL}/sitemap.xml" not in robots_path.read_text(encoding="utf-8"):
        errors.append("robots.txt: ne référence pas le sitemap")
    if not (ROOT / "404.html").exists():
        errors.append("404.html: absent")

    if verbose:
        print(f"Validation : {len(pages)} pages HTML, {len(errors)} erreur(s), {len(warnings)} avertissement(s)")
        for warning in warnings[:10]:
            print(f"  avertissement : {warning}")
        for error in errors[:40]:
            print(f"  erreur : {error}")
        if len(errors) > 40:
            print(f"  ... et {len(errors) - 40} autre(s) erreur(s)")
    return errors


if __name__ == "__main__":
    failures = validate_site()
    sys.exit(1 if failures else 0)
