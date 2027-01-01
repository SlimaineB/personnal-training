#!/usr/bin/env python3
"""Nettoie les marqueurs d'écriture répétitifs dans les sources Markdown.

Usage :
    python3 tools/clean_markers.py            # applique les remplacements ciblés
    python3 tools/clean_markers.py --report   # rapport seul, sans modification
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from apprentissage import make_markdown  # noqa: E402
from catalog import COURSES  # noqa: E402

HEADING_RE = re.compile(r"^(#{1,6}) (.*)$")
ANCHOR_LINK_RE = re.compile(r"(\]\([^)\s]*#)([A-Za-z0-9_.-]+)(\))")

HEADING_REPLACEMENTS = {
    "En clair, avant les détails": "Vue d'ensemble",
    "Anneau SPSC en pratique": "Anneau SPSC : implémentation",
    "Tokio en pratique": "Tokio : utilisation",
    "HTTP en pratique : versions, proxy et timeouts": "HTTP : versions, proxy et timeouts",
    "Mettre PromQL en pratique et éviter les pièges": "Utiliser PromQL et éviter les pièges",
    "MCS API en pratique": "MCS API : utilisation",
    "Ce que « sans NAT » veut dire en pratique": "Ce que « sans NAT » veut dire concrètement",
    "Où la redaction et l'isolation échouent en pratique": "Où la rédaction et l'isolation échouent",
    "SMT en pratique": "SMT : mise en œuvre",
}


def transform_heading(line: str) -> str:
    newline = "\n" if line.endswith("\n") else ""
    match = HEADING_RE.match(line.rstrip("\n"))
    if not match:
        return line
    level = len(match.group(1))
    text = match.group(2)
    text = text.replace(" — ", " : ").replace(" – ", " : ")
    for old, new in HEADING_REPLACEMENTS.items():
        text = text.replace(old, new)
    if level == 1:
        text = text.replace(" en pratique pour ", " pour ")
        text = re.sub(r" en pratique$", "", text)
    else:
        text = text.replace(" en pratique :", " :")
        text = re.sub(r" en pratique$", "", text)
    return f"{'#' * level} {text}{newline}"


def _transform_segment(segment: str) -> str:
    # Étiquettes en gras : « **Piège — ...** » -> « **Piège : ...** »
    for _ in range(2):
        segment = re.sub(
            r"\*\*([^*\n]*?) — ([^*\n]*?)\*\*",
            r"**\1 : \2**",
            segment,
        )
    # Tirets cadratins en incise : « mot — précision — suite » -> « mot (précision) suite »
    for _ in range(20):
        new = re.sub(
            r"(?<=\S) — ([^—\n.!?]+?) —([,.;:!?])?",
            lambda m: f" ({m.group(1)}){m.group(2) or ' '}",
            segment,
        )
        if new == segment:
            break
        segment = new
    # Tirets cadratins isolés : deux-points si la suite commence par une majuscule,
    # un chiffre, une citation ou du code ; virgule sinon.
    segment = re.sub(
        r" — (.)",
        lambda m: (" : " if (m.group(1).isupper() or m.group(1).isdigit() or m.group(1) in "«`[(") else ", ") + m.group(1),
        segment,
    )
    segment = segment.replace(" —,", ",").replace(" —;", ";").replace(" —.", ".")
    segment = segment.replace(" —)", ")").replace("(— ", "(").replace(" —", ",")
    # Marqueurs de discours
    segment = re.sub(
        r"(^|[.;!?]\s+)De plus, (\w)",
        lambda m: m.group(1) + m.group(2).upper(),
        segment,
    )
    segment = segment.replace("; de plus, ", "; ")
    segment = segment.replace("En résumé :", "À retenir :")
    segment = segment.replace("En clair, avant les détails", "Vue d'ensemble")
    segment = re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", segment)
    return segment


def transform_line(line: str, in_fence: bool) -> str:
    if in_fence or line.lstrip().startswith("```"):
        return line
    if line.startswith("#"):
        return transform_heading(line)
    if line.lstrip().startswith("|"):
        cells = line.split("|")
        out = []
        for cell in cells:
            if cell.strip() == "—":
                out.append(cell)
            else:
                out.append(_transform_segment(cell))
        return "|".join(out)
    parts = re.split(r"(`[^`\n]*`)", line)
    return "".join(part if part.startswith("`") else _transform_segment(part) for part in parts)


def transform_text(text: str) -> str:
    out = []
    in_fence = False
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        out.append(transform_line(line, in_fence))
    return "".join(out)


def flatten_tokens(tokens):
    result = []
    for token in tokens:
        result.append(token)
        result.extend(flatten_tokens(token.get("children", [])))
    return result


def toc_ids(assembled: str):
    md = make_markdown()
    md.convert(assembled)
    return [token["id"] for token in flatten_tokens(md.toc_tokens)]


def course_sets():
    sets = []
    for key in COURSES:
        files = sorted((ROOT / key / "src").glob("*.md"))
        if files:
            sets.append({"name": key, "src": files, "condense": ROOT / key / "condense.md"})
    sets.append({
        "name": "devsecops",
        "src": sorted((ROOT / "src").glob("*.md")),
        "condense": ROOT / "condense.md",
    })
    return sets


def build_anchor_mapping(src_files, transformed):
    old_assembled = "\n\n".join(path.read_text(encoding="utf-8").strip() for path in src_files) + "\n"
    new_assembled = "\n\n".join(content.strip() for content in transformed) + "\n"
    old_ids = toc_ids(old_assembled)
    new_ids = toc_ids(new_assembled)
    mapping = {}
    if len(old_ids) == len(new_ids):
        for old, new in zip(old_ids, new_ids):
            if old != new:
                mapping[old] = new
    else:
        print(f"  attention : {len(old_ids)} ancres avant, {len(new_ids)} après ; mapping partiel")
    return mapping


def apply_anchor_mapping(text: str, mapping) -> str:
    if not mapping:
        return text
    return ANCHOR_LINK_RE.sub(
        lambda m: f"{m.group(1)}{mapping.get(m.group(2), m.group(2))}{m.group(3)}",
        text,
    )


SOFT_MARKERS = [
    "robuste", "essentiel", "levier", "pilier", "conçu pour", "transformez",
    "maîtrisez", "comprenez", "notamment", "permet de", "scalable", "véritable",
    "au cœur", "en pratique", "De plus", "En clair", "—",
]


def write_report(source_files):
    lines = ["# Marqueurs restants à relire", ""]
    totals = Counter()
    by_file = {}
    for path in source_files:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT).as_posix()
        for marker in SOFT_MARKERS:
            count = len(re.findall(re.escape(marker), text, re.I if marker.isalpha() else 0))
            if count:
                totals[marker] += count
                by_file.setdefault(marker, []).append((rel, count))
    lines.append("## Comptes par marqueur")
    for marker, count in totals.most_common():
        lines.append(f"- {marker} : {count}")
    lines.append("")
    lines.append("## Fichiers concernés (marqueurs de fond)")
    for marker in ("en pratique", "De plus", "En clair", "—"):
        if marker in by_file:
            lines.append(f"### {marker}")
            for rel, count in sorted(by_file[marker], key=lambda item: -item[1])[:15]:
                lines.append(f"- {rel} : {count}")
    lines.append("")
    lines.append("## Exemples à relire")
    hard_words = ("robuste", "essentiel", "levier", "pilier", "conçu pour", "transformez", "maîtrisez", "comprenez")
    for marker in hard_words:
        if marker not in by_file:
            continue
        lines.append(f"### {marker}")
        shown = 0
        for path in source_files:
            text = path.read_text(encoding="utf-8")
            for match in re.finditer(re.escape(marker), text, re.I):
                context = text[max(0, match.start() - 60): match.end() + 70].replace("\n", " ")
                lines.append(f"- {path.relative_to(ROOT).as_posix()} : …{context}…")
                shown += 1
                break
            if shown >= 5:
                break
    lines.append("")
    (ROOT / "review-marqueurs.txt").write_text("\n".join(lines), encoding="utf-8")


def main(report_only=False):
    sets = course_sets()
    all_sources = []
    heading_changes = 0
    for group in sets:
        src_files = group["src"]
        condense = group["condense"]
        originals = [path.read_text(encoding="utf-8") for path in src_files]
        transformed = [transform_text(text) for text in originals]
        mapping = build_anchor_mapping(src_files, transformed)
        if condense.exists():
            condense_text = transform_text(condense.read_text(encoding="utf-8"))
            condense_text = apply_anchor_mapping(condense_text, mapping)
        else:
            condense_text = None
        for path, old, new in zip(src_files, originals, transformed):
            new = apply_anchor_mapping(new, mapping)
            if old != new:
                heading_changes += sum(1 for a, b in zip(old.splitlines(), new.splitlines()) if a != b)
                all_sources.append(path)
                if not report_only:
                    path.write_text(new, encoding="utf-8")
        if condense.exists():
            old_condense = condense.read_text(encoding="utf-8")
            if old_condense != condense_text:
                all_sources.append(condense)
                if not report_only:
                    condense.write_text(condense_text, encoding="utf-8")
        print(f"{group['name']}: {len(mapping)} ancre(s) mise(s) à jour")
    if report_only:
        all_files = [p for group in sets for p in group["src"]]
        all_files += [group["condense"] for group in sets if group["condense"].exists()]
        write_report(all_files)
        print("Rapport écrit : review-marqueurs.txt")
    else:
        all_files = [p for group in sets for p in group["src"]]
        all_files += [group["condense"] for group in sets if group["condense"].exists()]
        write_report(all_files)
        print(f"{len(set(all_sources))} fichier(s) modifié(s), rapport : review-marqueurs.txt")


if __name__ == "__main__":
    main(report_only="--report" in sys.argv)
