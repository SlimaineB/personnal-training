#!/usr/bin/env python3
"""Migre les sources vers le format unique essentiel + détail et les six temps pédagogiques."""
from __future__ import annotations

import re
import shutil
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ESS_START = "<!-- ESSENTIEL:DEBUT -->"
ESS_END = "<!-- ESSENTIEL:FIN -->"
DETAIL_START = "<!-- DETAIL:DEBUT -->"
DETAIL_END = "<!-- DETAIL:FIN -->"

CORE_PREFIXES = ("Module ", "Préliminaires", "Les bases", "Lire du code")
IGNORED_SECTIONS = ("Parcours de révision", "Si vous ne retenez que dix choses")

DIAGRAM_MAP = {
    "hft-cpu": {
        "00-bases-indispensables": ("anatomie-latence.svg", "Échelle de latence du cycle CPU à la DRAM et au réseau"),
        "01-latence": ("anatomie-latence.svg", "Anatomie de la latence et repères chiffrés"),
        "02-microarchitecture": ("microarchitecture.svg", "Pipeline, exécution dans le désordre, ports et prédiction"),
        "03-caches": ("hierarchie-caches.svg", "Hiérarchie des caches et ligne de 64 octets"),
        "04-tlb": ("tlb-pagination.svg", "Traduction d'adresse, TLB, page walk et pages géantes"),
        "05-numa": ("numa.svg", "NUMA : mémoire locale, mémoire distante et first-touch"),
        "06-ordonnancement": ("ordonnancement.svg", "Ordonnancement, interruptions et cœur isolé"),
        "07-frequence-bios": ("frequence-energie.svg", "P-states, C-states, turbo et impact sur la latence"),
        "08-coherence": ("coherence-caches.svg", "Cohérence MESI, RFO et anneau SPSC"),
        "09-mesure": ("mesure-profiling.svg", "PMU, compteurs, traces et histogrammes"),
        "10-architecture": ("diagnostic-latence-cpu.svg", "Méthode de diagnostic en cinq étapes"),
    },
    "low-latency-network": {
        "01-fondations-latence": ("budget-latence.svg", "Budget de latence de bout en bout"),
        "02-nic-pcie-queues-irq": ("ring-rx.svg", "Ring de réception, DMA et interruptions"),
        "03-tcp-udp-tuning": ("tcp-udp.svg", "TCP, UDP, fenêtre et BDP"),
        "04-kernel-bypass": ("chemin-bypass.svg", "Chemin du noyau et kernel bypass"),
        "05-horodatage-ptp": ("ptp.svg", "Échange PTP et domaines d'horloge"),
        "06-capture-diagnostic": ("diagnostic.svg", "Du symptôme à la preuve dans le réseau"),
        "07-architecture-chemin-critique": ("architecture.svg", "Architecture d'un chemin réseau critique"),
        "08-securite-isolation": ("securite.svg", "Zones, frontières et contrôles de sécurité"),
        "09-capacite-benchmarks": ("architecture-numa.svg", "Capacité, NUMA et chemins de données"),
        "10-projet-runbook": ("architecture.svg", "Runbook et architecture exploitable"),
    },
    "memoire-cgroups": {
        "00-bases-indispensables": ("memoire-virtuelle.svg", "Mémoire virtuelle, pages et espaces d'adressage"),
        "01-modele-memoire": ("compteurs-rss-pss-uss.svg", "Compteurs RSS, PSS et USS"),
        "02-page-cache-mmap": ("page-cache-mmap.svg", "Page cache, mmap, writeback et swap"),
        "03-allocateurs-fragmentation": ("allocateurs-fragmentation.svg", "Allocateurs et fragmentation mémoire"),
        "04-cgroups-v2": ("cgroups-v2.svg", "Hiérarchie cgroups v2 et contrôleurs"),
        "05-limites-oom": ("reclaim-oom.svg", "Reclaim, pression et OOM killer"),
        "06-partage-secrets": ("partage-secrets.svg", "Mémoire partagée, tmpfs et secrets"),
        "07-conteneurs-kubernetes": ("kubernetes-memoire.svg", "Mémoire des conteneurs et Kubernetes"),
        "08-dimensionner-auditer": ("budget-alertes.svg", "Budget mémoire, alertes et audit"),
    },
    "securite-runtime-ebpf": {
        "01-fondations-ebpf": ("anatomie-ebpf.svg", "Anatomie d'un programme eBPF et de ses maps"),
        "02-observabilite-runtime": ("pipeline-observabilite.svg", "Pipeline d'observabilité runtime"),
        "03-falco": ("pipeline-falco.svg", "Pipeline de détection Falco"),
        "04-tetragon": ("cycle-tetragon.svg", "Cycle Tetragon : observer, filtrer, agir"),
        "05-cilium-securite": ("reseau-cilium.svg", "Réseau et politiques par identité avec Cilium"),
        "06-detection-reponse": ("chaine-attaque-detection.svg", "Chaîne d'attaque et points de détection"),
        "07-performance-production": ("cout-performance.svg", "Coût et performances des sondes eBPF"),
        "08-projet-plateforme": ("plateforme-multi-tenant.svg", "Plateforme eBPF multi-tenant"),
    },
    "trading-market-data": {
        "01-panorama-trading": ("chaine-valeur-trading.svg", "Chaîne de valeur du trading"),
        "02-fix-sbe-itch": ("session-fix.svg", "Session FIX et cycle de vie des messages"),
        "03-market-data-carnets": ("market-data-carnets.svg", "Market data, multicast et carnet d'ordres"),
        "04-order-entry-risk": ("order-entry-risk.svg", "Order entry et contrôles de risque"),
        "05-ticks-stockage": ("ticks-parquet-kafka.svg", "Ticks, Parquet et Kafka"),
        "06-temps-latence": ("latence-horloges.svg", "Latence de bout en bout et horloges"),
        "07-deploiement-exploitation": ("deploiement-promotion.svg", "Déploiement et promotion"),
        "08-resilience-conformite": ("resilience-incident.svg", "Résilience, incident et conformité"),
        "09-securite-trading": ("securite-trading.svg", "Sécurité des systèmes de trading"),
        "10-projet-runbook": ("cycle-vie-ordre.svg", "Cycle de vie d'un ordre et runbook"),
    },
}

CONCEPT_MAP = {
    ("hft-cpu", "01-latence"): ["latence-percentiles"],
    ("hft-cpu", "03-caches"): ["caches-cpu"],
    ("hft-cpu", "04-tlb"): ["tlb-pages-geantes"],
    ("hft-cpu", "05-numa"): ["numa"],
    ("low-latency-network", "01-fondations-latence"): ["latence-percentiles"],
    ("low-latency-network", "02-nic-pcie-queues-irq"): ["numa"],
    ("low-latency-network", "03-tcp-udp-tuning"): ["tcp-congestion"],
    ("low-latency-network", "04-kernel-bypass"): ["kernel-bypass"],
    ("trading-market-data", "06-temps-latence"): ["latence-percentiles"],
    ("memoire-cgroups", "04-cgroups-v2"): ["cgroups-v2"],
    ("linux-reseau", "05-tcp-ip-sockets"): ["tcp-congestion"],
    ("linux-reseau", "06-dns-tls-http"): ["pki-mtls"],
    ("ia-aiops", "05-llm-rag-agents"): ["rag-evaluation"],
    ("ia-aiops", "09-exploitation-slo-finops"): ["slo-budget-erreur"],
    ("monitoring-sre", "01-fondations-sre-monitoring"): ["slo-budget-erreur"],
    ("python", "09-securite-supply-chain-perf"): ["supply-chain-sbom"],
    ("rust", "07-securite-supply-chain"): ["supply-chain-sbom"],
    ("cpp-hft", "04-memoire-caches-numa"): ["caches-cpu", "numa"],
    ("ckne", "04-securite-policy"): ["kubernetes-pod-security", "pki-mtls"],
    ("ckne", "05-observabilite"): ["ebpf"],
    ("cks", "03-system-hardening"): ["kubernetes-pod-security"],
    ("cks", "05-supply-chain-security"): ["supply-chain-sbom"],
    ("cks", "06-monitoring-runtime"): ["ebpf"],
    ("identites-pki", "02-pki-tls-mtls"): ["pki-mtls"],
    ("identites-pki", "06-oidc-jwt"): ["oidc-jwt"],
    ("securite-runtime-ebpf", "01-fondations-ebpf"): ["ebpf"],
    ("iac-policy", "04-securite-iac"): ["oidc-jwt"],
    ("iac-policy", "05-opa-rego"): ["policy-as-code"],
    ("devsecops", "01-identites-secrets"): ["oidc-jwt"],
    ("devsecops", "04-supply-chain"): ["supply-chain-sbom"],
    ("devsecops", "05-conteneurs-k8s"): ["kubernetes-pod-security"],
    ("devsecops", "06-cloud-iac"): ["policy-as-code"],
    ("devsecops", "08-ia"): ["rag-evaluation"],
}


def core_course_keys():
    return sorted(p.name for p in ROOT.iterdir() if p.is_dir() and (p / "src").is_dir())


def course_paths(key):
    if key == "devsecops":
        return ROOT / "src", ROOT / "condense.md", ROOT
    return ROOT / key / "src", ROOT / key / "condense.md", ROOT / key


def recover_original(text):
    text = text.replace("\r\n", "\n")
    title_match = re.search(r"^#\s+(.+)$", text, re.M)
    title = title_match.group(1).strip() if title_match else "Chapitre"
    if DETAIL_START in text and DETAIL_END in text:
        detail = text.split(DETAIL_START, 1)[1].split(DETAIL_END, 1)[0].strip()
        return title, detail
    if title_match:
        return title, text[title_match.end():].strip()
    return title, text.strip()


def first_h1(text):
    match = re.search(r"^#\s+(.+)$", text, re.M)
    return match.group(1).strip() if match else ""


def is_core(title):
    return title.startswith(CORE_PREFIXES)


def strip_deep_links(text):
    def repl(match):
        label = match.group(1)
        if label.lower().startswith("approfondir"):
            return ""
        return label

    text = re.sub(
        r"\[([^\]]+)\]\((?:\.\./)?(?:cours-complet|formation-devsecops)\.html#[^)]*\)",
        repl,
        text,
    )
    lines = [line.rstrip() for line in text.splitlines()]
    cleaned = []
    for line in lines:
        if not line.strip() and cleaned and not cleaned[-1].strip():
            continue
        cleaned.append(line)
    return "\n".join(cleaned).strip()


def split_condense_sections(text):
    sections = []
    for part in re.split(r"^##\s+", text, flags=re.M)[1:]:
        heading, _, body = part.partition("\n")
        sections.append((heading.strip(), body.strip()))
    return sections


def split_h3(body):
    intro = []
    blocks = []
    in_fence = False
    current = None
    for line in body.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.startswith("### "):
            if current:
                blocks.append(current)
            current = {"heading": line[4:].strip(), "lines": []}
        elif current is None:
            intro.append(line)
        else:
            current["lines"].append(line)
    if current:
        blocks.append(current)
    return "\n".join(intro).strip(), [
        {"heading": block["heading"], "content": "\n".join(block["lines"]).strip()}
        for block in blocks
    ]


def extract_quote(text):
    match = re.search(r"(?:^> \*\*À retenir\*\*.*(?:\n>.*)*)", text, re.M)
    return match.group(0).strip() if match else ""


def remove_quote(text, quote):
    if not quote:
        return text
    return text.replace(quote, "").strip()


def images_in(text):
    return re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", text)


def slide_paragraphs(text, count=1):
    paragraphs = []
    for block in re.split(r"\n\s*\n", text.strip()):
        block = block.strip()
        if not block or block.startswith(("#", "|", "```", "<!--", ">")):
            continue
        if block.startswith(("**Durée**", "**Prérequis**", "---")):
            continue
        paragraphs.append(block)
        if len(paragraphs) >= count:
            break
    return paragraphs


def source_info(title, rest):
    objectives = []
    obj_match = re.search(
        r">\s*\*\*Objectifs\*\*\s*\n((?:>.*\n?)*?)(?=\n\n|\Z)", rest
    )
    if obj_match:
        for line in obj_match.group(1).splitlines():
            line = re.sub(r"^>\s*", "", line).strip()
            if line.startswith(("-", "*")):
                objectives.append(line.lstrip("-* ").strip())
    if not objectives:
        objs = re.findall(r"(?:^|\n)\*\*Objectifs?\*\*\s*:\s*(.+?)(?=\n|$)", rest)
        objectives.extend(o.strip() for o in objs if o.strip())
    if not objectives:
        objs = re.findall(r"(?:^|\n)\*\*Objectif\*\*\s*:\s*(.+?)(?=\n|$)", rest)
        objectives.extend(o.strip() for o in objs if o.strip())

    tp_sections = []
    matches = list(re.finditer(r"^##\s+(.+)$", rest, re.M))
    for index, match in enumerate(matches):
        heading = match.group(1).strip()
        if re.search(r"\bTP\b|Travaux pratiques|Atelier|Projet final", heading, re.I):
            start = match.end()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(rest)
            content = rest[start:end].strip()
            objective = ""
            obj_line = re.search(r"(?:^|\n)\*\*Objectif\*\*\s*:\s*(.+?)(?=\n|$)", content)
            if obj_line:
                objective = obj_line.group(1).strip()
            elif objectives:
                objective = objectives[0]
            steps = [
                h.strip()
                for h in re.findall(r"^###\s+(.+)$", content, re.M)
                if not re.search(r"lecture pas à pas|dépannage", h, re.I)
            ][:4]
            tp_sections.append({"heading": heading, "objective": objective, "steps": steps})

    quiz = ""
    quiz_match = re.search(
        r"^##\s+.*(?:Quiz|Vérifiez votre compréhension|Auto-évaluation).*$",
        rest,
        re.M | re.I,
    )
    if quiz_match:
        start = quiz_match.end()
        next_match = re.search(r"^##\s+", rest[start:], re.M)
        end = start + next_match.start() if next_match else len(rest)
        quiz = rest[start:end].strip()
    return objectives, tp_sections, quiz


def render_quiz(quiz, objectives):
    if not quiz:
        questions = []
        for idx, obj in enumerate(objectives[:6], start=1):
            prompt = obj.rstrip(".")
            questions.append(f"{idx}. Expliquez sans notes : {prompt}.")
        if not questions:
            questions = [
                "1. Reformulez le problème traité par ce chapitre en trois phrases.",
                "2. Donnez un exemple chiffré qui montre le mécanisme principal.",
                "3. Citez deux pièges ou limites et la manière de les vérifier.",
            ]
        return "\n".join(questions)
    marker = "**Éléments de réponse**"
    if marker in quiz:
        questions, answers = quiz.split(marker, 1)
        answers = answers.strip()
        return (
            questions.strip()
            + "\n\n<details>\n<summary>Réponses</summary>\n\n"
            + answers
            + "\n\n</details>"
        )
    return quiz.strip()


def render_application(objectives, tp_sections):
    lines = []
    if objectives:
        lines.append("**Objectifs du chapitre**")
        lines.append("")
        lines.extend(f"- {obj}" for obj in objectives)
        lines.append("")
    if tp_sections:
        lines.append("**Mise en pratique guidée**")
        lines.append("")
        for tp in tp_sections:
            line = f"- **{tp['heading']}**"
            if tp["objective"]:
                line += f" — {tp['objective']}"
            lines.append(line)
            if tp["steps"]:
                lines.append("  - Étapes : " + " · ".join(tp["steps"]))
        lines.append("")
    if not tp_sections:
        lines.append(
            "Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre."
        )
    return "\n".join(lines).strip()


def render_parcours_svg(title, stem):
    def wrap(value, limit=20):
        words = value.split()
        lines, current = [], ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if len(candidate) > limit and current:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        return lines[:2]

    short_title = re.sub(r"^(Module\s+\d+\s*:\s*|Préliminaires\s*:\s*|Les bases[^:]*:\s*|Lire du code[^:]*:\s*)", "", title).strip()
    steps = [
        ("Problème", "Pourquoi la notion existe"),
        ("Intuition", "Une image avant les détails"),
        ("Construction", "Le chemin des idées"),
        ("Mécanisme", "Comment cela fonctionne"),
        ("Application", "TP, commandes et mesures"),
        ("Vérification", "Questions et preuves"),
    ]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 240" role="img" aria-labelledby="pt">',
        f'<title id="pt">Carte du chapitre : {escape(title)}</title>',
        '<rect width="960" height="240" rx="18" fill="#f8fafc"/>',
        f'<text x="28" y="36" font-family="system-ui, sans-serif" font-size="14" font-weight="700" fill="#0e7c86">CARTE DU CHAPITRE</text>',
    ]
    for idx, line in enumerate(wrap(short_title, 48)):
        parts.append(
            f'<text x="28" y="{62 + idx * 24}" font-family="system-ui, sans-serif" font-size="20" font-weight="700" fill="#0f172a">{escape(line)}</text>'
        )
    colors = [("#e8f1fb", "#1d4ed8"), ("#e8f7f1", "#047857"), ("#fff7e8", "#9a5b06"), ("#f3e8ff", "#6b21a8"), ("#fdecec", "#b91c1c"), ("#e8f1fb", "#0e7c86")]
    box_w, gap, top = 138, 14, 126
    for idx, (name, detail) in enumerate(steps):
        x = 28 + idx * (box_w + gap)
        fill, stroke = colors[idx]
        parts.append(f'<rect x="{x}" y="{top}" width="{box_w}" height="76" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        parts.append(f'<text x="{x + 10}" y="{top + 26}" font-family="system-ui, sans-serif" font-size="14" font-weight="700" fill="{stroke}">{idx + 1}. {name}</text>')
        for lidx, line in enumerate(wrap(detail, 18)[:2]):
            parts.append(f'<text x="{x + 10}" y="{top + 46 + lidx * 16}" font-family="system-ui, sans-serif" font-size="11" fill="#334155">{escape(line)}</text>')
        if idx < len(steps) - 1:
            ax = x + box_w + 2
            ay = top + 38
            parts.append(f'<path d="M {ax} {ay} H {ax + gap - 4} M {ax + gap - 8} {ay - 4} L {ax + gap - 4} {ay} L {ax + gap - 8} {ay + 4}" fill="none" stroke="#64748b" stroke-width="1.8"/>')
    parts.append("</svg>\n")
    return "\n".join(parts)


def build_essential(course_key, stem, section_body, source_rest, title, diagram, concept_slugs):
    cleaned = strip_deep_links(section_body)
    objectives, tp_sections, quiz = source_info(title, source_rest)

    if not re.search(r"^### ", cleaned, re.M):
        intro = slide_paragraphs(cleaned, 1)
        problem = intro[0] if intro else f"Pourquoi {title.lower()} mérite-t-il une lecture attentive avant les manipulations ?"
        imgs = images_in(cleaned)
        intuition = "Chaque flèche du trajet est une file d'attente potentielle : le temps total est la somme du temps de service et des temps d'attente."
        construction = []
        if imgs:
            alt, src = imgs[0]
            construction.append(f"![{alt}]({src})")
        construction.extend(
            [
                "Suivez ce parcours avant d'entrer dans les manipulations :",
                "",
                "1. DMA, rings et descripteurs",
                "2. RSS/RETA, files et IRQ MSI-X",
                "3. NAPI, coalescing et busy polling",
                "4. Pages, TLB, hugepages, NUMA et IOMMU",
                "5. Unités, débit, BDP et familles de kernel bypass",
            ]
        )
        mechanism = cleaned
        for alt, src in imgs:
            mechanism = mechanism.replace(f"![{alt}]({src})", "")
        mechanism = re.sub(r"\n{3,}", "\n\n", mechanism).strip()
        essential = "\n\n".join(
            [
                "## 1. Le problème",
                problem,
                "## 2. L'intuition",
                intuition,
                "## 3. La construction mentale",
                "\n".join(construction),
                "## 4. Le mécanisme réel",
                mechanism,
                "## 5. L'application",
                render_application(objectives, tp_sections),
                "## 6. La vérification",
                render_quiz(quiz, objectives),
            ]
        )
        if concept_slugs:
            marker = "\n\n".join(f"<!-- CONCEPT:{slug} -->" for slug in concept_slugs)
            essential = essential.replace("## 4. Le mécanisme réel\n\n", f"## 4. Le mécanisme réel\n\n{marker}\n\n", 1)
        return essential

    intro, blocks = split_h3(cleaned)
    vue_blocks = [b for b in blocks if b["heading"].lower().startswith("vue d'ensemble")]
    other_blocks = [b for b in blocks if b not in vue_blocks]
    quote = extract_quote(cleaned)
    if vue_blocks:
        intuition = "\n\n".join(b["content"] for b in vue_blocks).strip()
    elif quote:
        intuition = quote
        for block in other_blocks:
            block["content"] = remove_quote(block["content"], quote)
    else:
        intuition = "Ce chapitre se comprend en suivant d'abord le rôle de chaque notion, puis en vérifiant chaque affirmation par une mesure."

    intro_clean = strip_deep_links(intro)
    if not intro_clean:
        intro_clean = f"Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?"
    if not intuition:
        intuition = "Ce chapitre se comprend en suivant d'abord le rôle de chaque notion, puis en vérifiant chaque affirmation par une mesure."

    construction = []
    if diagram:
        alt, src = diagram
        construction.append(f"![{alt}]({src})")
        construction.append("")
    headings = [b["heading"] for b in other_blocks if b["content"].strip()]
    if headings:
        construction.append("**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.")
        construction.append("")
        construction.extend(f"- **{heading}**" for heading in headings)
    elif not construction:
        construction.append("Suivez les notions dans l'ordre du mécanisme, puis vérifiez-les par les questions.")

    mechanism_parts = []
    for block in other_blocks:
        content = block["content"].strip()
        if not content:
            continue
        mechanism_parts.append(f"### {block['heading']}\n\n{content}")
    mechanism = "\n\n".join(mechanism_parts).strip()

    application = render_application(objectives, tp_sections)
    verification = render_quiz(quiz, objectives)

    essential = "\n\n".join(
        [
            "## 1. Le problème",
            intro_clean,
            "## 2. L'intuition",
            intuition,
            "## 3. La construction mentale",
            "\n".join(construction).strip(),
            "## 4. Le mécanisme réel",
            mechanism,
            "## 5. L'application",
            application,
            "## 6. La vérification",
            verification,
        ]
    )
    if concept_slugs:
        marker = "\n\n".join(f"<!-- CONCEPT:{slug} -->" for slug in concept_slugs)
        essential = essential.replace("## 4. Le mécanisme réel\n\n", f"## 4. Le mécanisme réel\n\n{marker}\n\n", 1)
    return essential


def summarize_non_core(title, rest, extra=""):
    excerpt = " ".join(slide_paragraphs(rest, 2)).strip()
    if not excerpt:
        excerpt = f"Ce chapitre ({title}) complète le cours : il précise le cadre, les règles ou les ressources utiles."
    headings = []
    matches = list(re.finditer(r"^##\s+(.+)$", rest, re.M))
    for match in matches:
        heading = match.group(1).strip()
        if heading.lower() in ("sommaire", "table des matières"):
            continue
        headings.append(heading)
    parts = [extra.strip()] if extra.strip() else []
    parts.extend(["## En bref", excerpt, "## Parcours du chapitre"])
    if headings:
        parts.append("\n".join(f"- {escape(h)}" if False else f"- {h}" for h in headings))
    else:
        parts.append("- Lisez le détail ci-dessous pour les exemples, les tableaux et les références.")
    return "\n\n".join(parts).strip()


def build_review_essential(course_title, revision_body, ten_body):
    revision = strip_deep_links(revision_body)
    ten = strip_deep_links(ten_body)
    quote = extract_quote(ten)
    ten_main = remove_quote(ten, quote)
    if not quote:
        quote = "Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient."
    items = re.findall(r"^\d+\.\s+(.+)$", ten_main, re.M)
    checks = []
    for idx, item in enumerate(items, start=1):
        bold = re.match(r"\*\*(.+?)\*\*", item)
        label = bold.group(1) if bold else item[:90].rstrip(".")
        checks.append(f"- [ ] Je peux expliquer sans notes : **{label}**.")
    if not checks:
        checks = [
            "- [ ] Je peux expliquer les dix idées clés et donner un exemple chiffré pour chacune.",
            "- [ ] Je peux refaire les TP et justifier chaque réglage par une mesure.",
        ]
    return "\n\n".join(
        [
            "## 1. Le problème",
            "Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?",
            "## 2. L'intuition",
            quote,
            "## 3. La construction mentale",
            ten_main,
            "## 4. Le mécanisme réel",
            revision,
            "## 5. L'application",
            "- Refaire les TP et les ateliers du cours en cachant les corrigés.\n- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.\n- Répondre aux quiz des chapitres puis à l'examen final sans relire.",
            "## 6. La vérification",
            "\n".join(checks),
        ]
    ).strip()


def write_source(path, title, essential, detail):
    content = [f"# {title}", "", ESS_START, essential.strip(), ESS_END, ""]
    content.extend([DETAIL_START, detail.strip(), DETAIL_END, ""])
    path.write_text("\n".join(content), encoding="utf-8")


def migrate_course(key):
    src_dir, condense_path, out_dir = course_paths(key)
    if not condense_path.exists():
        print(f"  ! condensé absent : {condense_path}")
        return
    condense_text = condense_path.read_text(encoding="utf-8")
    sections = split_condense_sections(condense_text)

    core_files = []
    non_core_files = []
    for path in sorted(src_dir.glob("*.md")):
        original = path.read_text(encoding="utf-8")
        title, _ = recover_original(original)
        if is_core(title):
            core_files.append((path, title))
        else:
            non_core_files.append((path, title))

    numbered = [(h, b) for h, b in sections if re.match(r"^\d+\.\s", h)]
    revisions = {h: b for h, b in sections if h.startswith("Parcours de révision")}
    ten_things = {h: b for h, b in sections if h.startswith("Si vous ne retenez")}
    extras = {h: b for h, b in sections if h not in [x[0] for x in numbered] and h not in revisions and h not in ten_things}
    if len(numbered) != len(core_files):
        raise SystemExit(f"{key}: {len(numbered)} sections numérotées pour {len(core_files)} chapitres cœur")

    diagrams = DIAGRAM_MAP.get(key, {})
    if (ROOT / key / "pedagogique" / "diagrams").is_dir():
        target = out_dir / "assets" / "diagrams"
        target.mkdir(parents=True, exist_ok=True)
        for svg in (ROOT / key / "pedagogique" / "diagrams").glob("*.svg"):
            shutil.copy2(svg, target / svg.name)

    concepts_target = out_dir / "assets" / "concepts"
    concepts_target.mkdir(parents=True, exist_ok=True)
    for svg in (ROOT / "assets" / "concepts").glob("*.svg"):
        destination = concepts_target / svg.name
        if svg.resolve() != destination.resolve():
            shutil.copy2(svg, destination)

    for (path, title), (heading, section_body) in zip(core_files, numbered):
        original = path.read_text(encoding="utf-8")
        _, original_rest = recover_original(original)
        diagram = None
        if key in DIAGRAM_MAP and path.stem in diagrams:
            svg_name, alt = diagrams[path.stem]
            diagram = (alt, f"assets/diagrams/{svg_name}")
        elif key == "low-latency-network" and path.stem == "00-bases-indispensables":
            diagram = None
        else:
            alt = f"Carte du chapitre : {title}"
            parcours_dir = out_dir / "assets" / "parcours"
            parcours_dir.mkdir(parents=True, exist_ok=True)
            svg_path = parcours_dir / f"{path.stem}.svg"
            svg_path.write_text(render_parcours_svg(title, path.stem), encoding="utf-8")
            diagram = (alt, f"assets/parcours/{path.stem}.svg")

        if key == "low-latency-network" and path.stem == "00-bases-indispensables":
            section_body = section_body
            diagram = None

        concepts = CONCEPT_MAP.get((key, path.stem), [])
        essential = build_essential(key, path.stem, section_body, original_rest, title, diagram, concepts)
        write_source(path, title, essential, original_rest)

    extra_text = ""
    for heading, body in extras.items():
        if key == "low-latency-network" and heading.startswith("Avant de commencer"):
            extra_text = f"## {heading}\n\n{strip_deep_links(body)}"
        else:
            print(f"  ! section non mappée ignorée dans {key}: {heading}")

    for path, title in non_core_files:
        original = path.read_text(encoding="utf-8")
        _, original_rest = recover_original(original)
        extra = extra_text if "Avant-propos" in title else ""
        essential = summarize_non_core(title, original_rest, extra)
        write_source(path, title, essential, original_rest)

    if revisions or ten_things:
        course_title = key
        try:
            from catalog import COURSES
            cfg = COURSES.get(key)
            if cfg:
                from html import unescape
                course_title = unescape(cfg["course_title"])
        except Exception:
            pass
        revision_body = next(iter(revisions.values()), "")
        ten_body = next(iter(ten_things.values()), "")
        essential = build_review_essential(course_title, revision_body, ten_body)
        title = f"Parcours de révision : {course_title}"
        write_source(src_dir / "99-parcours-revision.md", title, essential, "")

    if condense_path.exists():
        condense_path.unlink()
    condense_html = out_dir / ("formation-devsecops-condense.html" if key == "devsecops" else "condense.html")
    if condense_html.exists():
        condense_html.unlink()
    if key != "devsecops":
        old_pedago = out_dir / "pedagogique"
        if old_pedago.exists():
            shutil.rmtree(old_pedago)
    print(f"{key}: {len(numbered)} chapitres cœur migrés, {len(non_core_files)} chapitres annexes, concepts={sum(1 for (k, _) in CONCEPT_MAP if k == key)}")


def main():
    keys = ["devsecops"] + core_course_keys()
    for key in keys:
        migrate_course(key)
    old_builder = ROOT / "build_pedagogique.py"
    if old_builder.exists():
        old_builder.unlink()
    print("Migration terminée.")


if __name__ == "__main__":
    main()
