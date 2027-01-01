#!/usr/bin/env python3
"""Génère les schémas SVG des concepts partagés."""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "concepts"

PALETTE = [
    ("#e8f1fb", "#1d4ed8"),
    ("#e8f7f1", "#047857"),
    ("#fff7e8", "#9a5b06"),
    ("#f3e8ff", "#6b21a8"),
    ("#fdecec", "#b91c1c"),
]

CONCEPTS = {
    "latence-percentiles": {
        "title": "Latence : moyenne contre distribution",
        "subtitle": "Un système peut être rapide en moyenne et catastrophique dans sa queue.",
        "boxes": [
            ("Événements", "Horodatage départ / arrivée"),
            ("Distribution", "N, fenêtre, charge, troncature"),
            ("Percentiles", "p50 · p99 · p99.9 · max"),
            ("Décision", "Budget et SLO mesurés"),
        ],
        "footer": "Boucle ouverte : comparer l'heure réelle à l'heure planifiée pour éviter l'omission coordonnée.",
    },
    "caches-cpu": {
        "title": "Hiérarchie des caches CPU",
        "subtitle": "Le processeur charge une ligne de 64 octets, pas un octet isolé.",
        "boxes": [
            ("L1", "32–64 Kio · 4–6 cycles"),
            ("L2", "0,5–2 Mio · 12–18 cycles"),
            ("L3 / LLC", "16–128 Mio · 40–80 cycles"),
            ("DRAM", "80–150 ns · local ou distant"),
        ],
        "footer": "Localité temporelle + spatiale ; false sharing quand deux variables chaudes partagent une ligne.",
    },
    "tlb-pages-geantes": {
        "title": "TLB, pagination et pages géantes",
        "subtitle": "Le TLB cache les traductions d'adresses ; les pages géantes réduisent la pression.",
        "boxes": [
            ("Adresse virtuelle", "PML4 · PUD · PMD · PTE"),
            ("TLB", "Hit ou page walk"),
            ("Page 4 Kio", "Une entrée par page"),
            ("Page 2 Mio / 1 Gio", "Beaucoup plus d'espace couvert"),
        ],
        "footer": "Mesurer les TLB misses et les page faults ; pré-toucher les buffers du chemin critique.",
    },
    "numa": {
        "title": "NUMA et placement mémoire",
        "subtitle": "La DRAM locale est rapide ; la DRAM d'un autre nœud traverse l'interconnexion.",
        "boxes": [
            ("Cœur nœud 0", "Premier toucher de la page"),
            ("DRAM locale", "Latence faible"),
            ("Cœur nœud 1", "Accès à la page du nœud 0"),
            ("DRAM distante", "Latence 1,5 à 2 fois plus élevée"),
        ],
        "footer": "Allouer, initialiser et consommer sur le même nœud ; vérifier l'affinité et les migrations.",
    },
    "cgroups-v2": {
        "title": "cgroups v2 et limites de ressources",
        "subtitle": "Le namespace décrit ce que le processus voit ; le cgroup ce qu'il peut consommer.",
        "boxes": [
            ("Processus", "Service, Pod, tâche"),
            ("Cgroup", "/sys/fs/cgroup"),
            ("Contrôleurs", "cpu · memory · io · pids"),
            ("Limites et pression", "memory.max · cpu.max · PSI"),
        ],
        "footer": "Lire memory.events et memory.pressure ; ne pas confondre RSS, page cache et comptabilité totale.",
    },
    "tcp-congestion": {
        "title": "TCP : fenêtre, BDP et congestion",
        "subtitle": "Le débit utile dépend du produit débit × RTT autant que de la bande passante.",
        "boxes": [
            ("Application", "Émission de données"),
            ("Fenêtre en vol", "BDP = débit × RTT"),
            ("Réseau", "Files, pertes, retards"),
            ("Réaction", "Retransmission et réduction"),
        ],
        "footer": "Mesurer RTT, pertes et tailles de fenêtre avant de régler ; pacing et TSQ pour la faible latence.",
    },
    "kernel-bypass": {
        "title": "Kernel bypass",
        "subtitle": "Supprimer des étapes du noyau réduit la latence et le coût par paquet.",
        "boxes": [
            ("Application", "Polling et buffers pré-alloués"),
            ("DPDK / AF_XDP / RDMA", "Chemin choisi"),
            ("NIC / DMA", "Descriptor rings et PCIe"),
            ("Plan de management", "ARP, routage, sécurité, supervision"),
        ],
        "footer": "Le gain se paie en responsabilités : NUMA, hugepages, affinité et repli doivent être prévus.",
    },
    "slo-budget-erreur": {
        "title": "SLO et budget d'erreur",
        "subtitle": "Un objectif de fiabilité se mesure et s'arbitrage comme une ressource.",
        "boxes": [
            ("SLI", "Taux de succès ou latence"),
            ("SLO", "99,9 % sur 30 jours"),
            ("Budget d'erreur", "≈ 43 min 12 s par mois"),
            ("Burn rate", "1× = 30 jours · 14,4× ≈ 50 h"),
        ],
        "footer": "Alertes multi-fenêtres ; le budget autorise la vitesse, il ne justifie pas l'inaction.",
    },
    "pki-mtls": {
        "title": "PKI, X.509 et mTLS",
        "subtitle": "Une chaîne de confiance relie une identité à une clé publique.",
        "boxes": [
            ("Racine", "Clé hors ligne, jamais déployée"),
            ("Intermédiaire", "Émission et rotation"),
            ("Certificat feuille", "SAN · usages · validité"),
            ("mTLS", "Le client et le serveur s'authentifient"),
        ],
        "footer": "Vérifier signature, chaîne, usages, révocation et horloge ; automatiser le renouvellement.",
    },
    "oidc-jwt": {
        "title": "OIDC, OAuth 2.0 et JWT",
        "subtitle": "Un JWT valide n'est acceptable que si sa signature, son audience et ses usages le sont.",
        "boxes": [
            ("Utilisateur", "Autorisation consentie"),
            ("Fournisseur OIDC", "Émet ID token et jetons"),
            ("JWT signé", "iss · aud · sub · exp"),
            ("Ressource", "Vérifie avant d'autoriser"),
        ],
        "footer": "Liste blanche d'algorithmes, clés JWKS, PKCE pour les clients publics, pas de jeton en clair dans les logs.",
    },
    "supply-chain-sbom": {
        "title": "Chaîne d'approvisionnement et SBOM",
        "subtitle": "Une carte des composants transforme une CVE en réponse mesurable.",
        "boxes": [
            ("Sources et dépendances", "Lockfile, curation, revue"),
            ("Build", "Isolation, provenance, attestation"),
            ("SBOM + signature", "Lié au digest livré"),
            ("Registre et admission", "Vérifier avant exécution"),
        ],
        "footer": "SBOM, VEX, provenance et signature répondent à des questions différentes ; aucun ne suffit seul.",
    },
    "ebpf": {
        "title": "eBPF : programmer le noyau en sécurité",
        "subtitle": "Un programme vérifié s'exécute sur des hooks et communique par des maps.",
        "boxes": [
            ("Programme eBPF", "Vérificateur + JIT"),
            ("Hooks", "kprobe · tracepoint · XDP · TC"),
            ("Maps", "hash · array · ringbuf"),
            ("Espace utilisateur", "Lecture, agrégation, alertes"),
        ],
        "footer": "Surveiller les pertes, la taille des maps et le coût en charge ; limiter les privilèges de chargement.",
    },
    "kubernetes-pod-security": {
        "title": "Sécurité des Pods Kubernetes",
        "subtitle": "La sécurité d'un Pod combine plusieurs couches indépendantes.",
        "boxes": [
            ("RBAC", "Qui peut créer quoi"),
            ("Pod Security", "Non-root · capabilities · seccomp"),
            ("Réseau et volumes", "NetworkPolicy · éviter hostPath"),
            ("Runtime", "Détection des comportements anormaux"),
        ],
        "footer": "Moindre privilège par défaut, images vérifiées, limites de ressources et journalisation.",
    },
    "policy-as-code": {
        "title": "Policy as Code",
        "subtitle": "La règle devient du code versionné, testé et exécuté à chaque porte.",
        "boxes": [
            ("Politique versionnée", "Rego ou YAML"),
            ("Tests", "Cas positifs et négatifs"),
            ("Portes", "CI · plan · admission"),
            ("Preuve et exception", "Audit, propriétaire, délai"),
        ],
        "footer": "Préférer l'autorisation explicite, passer de l'audit au blocage progressivement, documenter chaque exception.",
    },
    "rag-evaluation": {
        "title": "RAG et évaluation",
        "subtitle": "La qualité d'un système RAG se mesure à la récupération et à la fidélité, pas à la fluidité.",
        "boxes": [
            ("Documents", "Découpage et métadonnées"),
            ("Index et recherche", "Filtrage des droits avant génération"),
            ("LLM + sources", "Réponse citée ou refus"),
            ("Évaluation", "Rappel · fidélité · coût · latence"),
        ],
        "footer": "Jeu d'évaluation reproductible, cas sans réponse, garde-fous contre l'injection de prompt et les actions risquées.",
    },
}


def wrap(text, max_chars=26):
    words = text.split()
    lines = []
    line = ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if len(candidate) > max_chars and line:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def svg(slug, spec):
    width, height = 960, 300
    top = 96
    box_w, box_h, gap = 196, 104, 28
    start_x = 32
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t-{slug} d-{slug}">',
        f'<title id="t-{slug}">{escape(spec["title"])}</title>',
        f'<desc id="d-{slug}">{escape(spec["subtitle"])}</desc>',
        '<rect width="960" height="300" rx="18" fill="#f8fafc"/>',
        f'<text x="32" y="40" font-family="system-ui, sans-serif" font-size="24" font-weight="700" fill="#0f172a">{escape(spec["title"])}</text>',
        f'<text x="32" y="68" font-family="system-ui, sans-serif" font-size="14" fill="#475569">{escape(spec["subtitle"])}</text>',
    ]
    for index, (title, detail) in enumerate(spec["boxes"]):
        x = start_x + index * (box_w + gap)
        fill, stroke = PALETTE[index % len(PALETTE)]
        parts.append(f'<rect x="{x}" y="{top}" width="{box_w}" height="{box_h}" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        parts.append(f'<text x="{x + 16}" y="{top + 31}" font-family="system-ui, sans-serif" font-size="16" font-weight="700" fill="{stroke}">{escape(title)}</text>')
        for line_index, line in enumerate(wrap(detail, 24)[:3]):
            parts.append(
                f'<text x="{x + 16}" y="{top + 56 + line_index * 18}" '
                f'font-family="system-ui, sans-serif" font-size="13" fill="#334155">{escape(line)}</text>'
            )
        if index < len(spec["boxes"]) - 1:
            ax = x + box_w + 4
            ay = top + box_h / 2
            parts.append(
                f'<path d="M {ax} {ay} H {ax + gap - 8} M {ax + gap - 14} {ay - 6} L {ax + gap - 8} {ay} '
                f'L {ax + gap - 14} {ay + 6}" fill="none" stroke="#64748b" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
            )
    parts.append(
        f'<text x="32" y="262" font-family="system-ui, sans-serif" font-size="13" fill="#475569">{escape(spec["footer"])}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for slug, spec in CONCEPTS.items():
        (OUT / f"{slug}.svg").write_text(svg(slug, spec), encoding="utf-8")
    print(f"{len(CONCEPTS)} SVG générés dans {OUT}")


if __name__ == "__main__":
    main()
