#!/usr/bin/env python3
"""Catalogue unique de la plateforme : source de vérité du portail, du menu et des builds."""
from html import escape

CATEGORIES = [
    {"id": "systemes", "label": "Systèmes & performance"},
    {"id": "langages", "label": "Langages & ingénierie"},
    {"id": "kubernetes", "label": "Kubernetes & réseau"},
    {"id": "securite", "label": "Sécurité & chaîne logicielle"},
]

CATALOG = [
    {
        "key": "hft-cpu",
        "builder": "course",
        "kind": "Cours",
        "title": "CPU & HFT en pratique",
        "short_title": "CPU & HFT",
        "category": "systemes",
        "level": "Senior",
        "tags": ["CPU", "HFT", "Linux", "Performance", "Latence"],
        "summary": "Latence et déterminisme, microarchitecture, caches et cohérence, TLB et huge pages, NUMA, ordonnancement, politique CPU, BIOS, mesure et architecture d'un chemin critique de trading.",
        "stats": ["10 modules", "6 TP", "Examen"],
        "href": "hft-cpu/index.html",
        "full_href": "hft-cpu/cours-complet.html",
        "brand": "CPU &amp; HFT en pratique",
        "course_title": "CPU &amp; HFT en pratique",
        "eyebrow": "Systèmes &amp; performance &middot; Niveau senior",
        "title_html": "CPU &amp; HFT<br><span>en pratique</span>",
        "subtitle": "Latence et déterminisme, microarchitecture, caches, TLB, NUMA, ordonnancement, politiques CPU, mesure et architecture d'un chemin critique de trading.",
        "chips": '<span class="chip">Avant-propos + 10 modules</span><span class="chip">6 TP guidés</span><span class="chip">Examen final</span><span class="chip">Édition décembre 2026</span>',
        "audience": "Ingénieurs systèmes, quant dev, SRE, platform et performance engineers",
        "format": "Auto-rythmé ou session intensive &middot; par chapitre ou une page",
        "prereqs": "Linux, C/C++, notion d'architecture CPU et de réseau",
        "description": "Cours avancé CPU pour le HFT : latence, caches, TLB, NUMA, cgroups et politiques CPU, BIOS, mesure et conception d'un chemin critique.",
    },
    {
        "key": "memoire-cgroups",
        "builder": "course",
        "kind": "Cours",
        "title": "Mémoire Linux & cgroups en pratique",
        "short_title": "Mémoire & cgroups",
        "category": "systemes",
        "level": "Senior",
        "tags": ["Linux", "Cgroups", "Kubernetes", "OOM", "Performance"],
        "summary": "Modèle mémoire, page cache, allocateurs, cgroups v2, comptabilité et limites, pression et reclaim, PSI, OOM killer, mémoire partagée, Kubernetes et isolation multi-tenant.",
        "stats": ["8 modules", "6 TP", "Examen"],
        "href": "memoire-cgroups/index.html",
        "full_href": "memoire-cgroups/cours-complet.html",
        "brand": "Mémoire Linux &amp; cgroups",
        "course_title": "Mémoire Linux &amp; cgroups en pratique",
        "eyebrow": "Systèmes &amp; isolation &middot; Niveau senior",
        "title_html": "Mémoire Linux<br><span>&amp; cgroups</span>",
        "subtitle": "Du fault à l'OOM : modèle mémoire, page cache, allocateurs, cgroups v2, pression et reclaim, Kubernetes, dimensionnement et isolation multi-tenant.",
        "chips": '<span class="chip">Avant-propos + 8 modules</span><span class="chip">6 TP guidés</span><span class="chip">Examen final</span><span class="chip">Édition décembre 2026</span>',
        "audience": "SRE, platform engineers, DevOps, administrateurs Linux, ingénieurs Kubernetes",
        "format": "Auto-rythmé ou session intensive &middot; par chapitre ou une page",
        "prereqs": "Linux en production, notions de virtualisation et de conteneurs",
        "description": "Cours avancé sur la mémoire Linux et les cgroups v2 : page cache, mmap, allocateurs, limites, PSI, OOM, Kubernetes et isolation.",
    },
    {
        "key": "rust",
        "builder": "course",
        "kind": "Cours",
        "title": "Rust en pratique pour ingénieurs systèmes",
        "short_title": "Rust en pratique",
        "category": "langages",
        "level": "Senior",
        "tags": ["Rust", "Systèmes", "Concurrence", "FFI", "Sécurité mémoire"],
        "summary": "Ownership, borrowing et lifetimes, abstraction zéro coût, concurrence et async, performance et allocation, unsafe et FFI, sécurité de la chaîne d'outils, patterns d'architecture et études de cas.",
        "stats": ["8 modules", "6 TP", "Examen"],
        "href": "rust/index.html",
        "full_href": "rust/cours-complet.html",
        "brand": "Rust en pratique",
        "course_title": "Rust en pratique pour ingénieurs systèmes",
        "eyebrow": "Langages &amp; systèmes &middot; Niveau senior",
        "title_html": "Rust<br><span>en pratique</span>",
        "subtitle": "Ownership, borrowing et lifetimes sans mystère, abstraction zéro coût, concurrence, unsafe et FFI, performance, sécurité de la chaîne d'outils et architecture de projets réels.",
        "chips": '<span class="chip">Avant-propos + 8 modules</span><span class="chip">6 TP guidés</span><span class="chip">Examen final</span><span class="chip">Édition décembre 2026</span>',
        "audience": "Ingénieurs C/C++, Go, systèmes, backend, sécurité et performance",
        "format": "Auto-rythmé ou session intensive &middot; par chapitre ou une page",
        "prereqs": "Programmation systèmes, notions de mémoire et de concurrence, Linux",
        "description": "Cours avancé Rust pour ingénieurs systèmes : ownership, concurrence, unsafe, FFI, performance, supply chain et patterns d'architecture.",
    },
    {
        "key": "devsecops",
        "builder": "devsecops",
        "kind": "Parcours",
        "title": "DevSecOps en pratique",
        "short_title": "DevSecOps",
        "category": "securite",
        "level": "Senior",
        "tags": ["DevSecOps", "Supply chain", "CI/CD", "Kubernetes", "Conformité"],
        "summary": "Menace supply chain, identités et secrets, code sécurisé, CI/CD durcie, SBOM/VEX/SLSA/Sigstore, Kubernetes, cloud/IaC, réponse à incident, IA et agents, CRA/NIS2/DORA/AI Act.",
        "stats": ["11 modules", "10 TP", "Examen"],
        "href": "modules/index.html",
        "full_href": "formation-devsecops.html",
        "description": "Formation DevSecOps pour ingénieurs seniors : supply chain, CI/CD, Kubernetes, cloud, IA, conformité (CRA, NIS2, DORA, AI Act).",
    },
    {
        "key": "ckne",
        "builder": "course",
        "kind": "Certification",
        "title": "Kubernetes Networking — préparation CKNE",
        "short_title": "CKNE — Kubernetes Networking",
        "category": "kubernetes",
        "level": "Senior",
        "tags": ["Kubernetes", "CKNE", "CNI", "DNS", "Gateway API", "BGP", "Observabilité"],
        "summary": "CNI et IPAM, Services et DNS, Gateway API, trafic avancé et IA, BGP, egress, multi-cluster, politiques réseau, chiffrement, mTLS, SPIFFE et observabilité pour l'examen CKNE.",
        "stats": ["5 modules", "5 TP", "Examen 2 h"],
        "href": "ckne/index.html",
        "full_href": "ckne/cours-complet.html",
        "brand": "Kubernetes Networking &amp; CKNE",
        "course_title": "Kubernetes Networking — Préparation CKNE",
        "eyebrow": "Réseau, sécurité &amp; observabilité &middot; Niveau senior",
        "title_html": "Kubernetes Networking<br><span>préparation CKNE</span>",
        "subtitle": "CNI et IPAM, Services et DNS, Gateway API, trafic avancé et IA, politiques, chiffrement, identité de charge et observabilité pour préparer l'examen CKNE.",
        "chips": '<span class="chip">Avant-propos + 5 modules</span><span class="chip">5 TP guidés</span><span class="chip">Examen final 2 h</span><span class="chip">Édition décembre 2026</span>',
        "audience": "Administrateurs Kubernetes, SRE, platform, network et security engineers",
        "format": "Auto-rythmé ou session intensive &middot; 29 h + examen blanc &middot; par chapitre ou une page",
        "prereqs": "Linux réseau, Kubernetes niveau CKA, TLS/PKI, notions BGP, HTTP et DNS",
        "description": "Cours avancé de networking Kubernetes et préparation à la certification CKNE : CNI, IPAM, Services, DNS, Gateway API, BGP, egress, multi-cluster, politiques, chiffrement, identité et observabilité.",
    },
    {
        "key": "cks",
        "builder": "course",
        "kind": "Certification",
        "title": "CKS — Kubernetes Security Specialist",
        "short_title": "CKS — Kubernetes Security Specialist",
        "category": "securite",
        "level": "Avancé",
        "tags": ["Kubernetes", "CKS", "Sécurité", "RBAC", "Pod Security", "Supply chain", "Runtime"],
        "summary": "Durcissement du cluster et des hôtes, RBAC et ServiceAccounts, Pod Security Standards, isolation, secrets, chiffrement Pod-à-Pod, chaîne logistique logicielle, audit, runtime et réponse à incident pour préparer l'examen CKS.",
        "stats": ["6 modules", "6 TP", "Examen 2 h"],
        "href": "cks/index.html",
        "full_href": "cks/cours-complet.html",
        "brand": "CKS — Kubernetes Security Specialist",
        "course_title": "CKS — Kubernetes Security Specialist en pratique",
        "eyebrow": "Sécurité Kubernetes &middot; Niveau avancé",
        "title_html": "Kubernetes Security<br><span>préparation CKS</span>",
        "subtitle": "Durcissement du cluster, RBAC et identités, isolation des charges, secrets, chiffrement, sécurité de la chaîne logistique, audit et réponse à incident pour préparer l'examen CKS.",
        "chips": '<span class="chip">Avant-propos + 6 modules</span><span class="chip">6 TP guidés</span><span class="chip">Examen final 2 h</span><span class="chip">Édition décembre 2026</span>',
        "audience": "Administrateurs Kubernetes, SRE, platform, cloud et security engineers",
        "format": "Auto-rythmé ou session intensive &middot; 32 h + examen blanc &middot; par chapitre ou une page",
        "prereqs": "CKA obligatoire pour l'examen, Linux, réseau Kubernetes, TLS/PKI, sécurité des conteneurs",
        "description": "Cours avancé de sécurité Kubernetes et préparation à la certification CKS : durcissement, RBAC, Pod Security, isolation, secrets, chaîne logistique, runtime et audit.",
    },
]

COURSES = {c["key"]: c for c in CATALOG if c.get("builder") == "course"}


def category_label(category_id):
    for category in CATEGORIES:
        if category["id"] == category_id:
            return category["label"]
    return category_id


def search_text(course):
    parts = [
        course.get("title", ""),
        course.get("short_title", ""),
        course.get("kind", ""),
        course.get("level", ""),
        category_label(course.get("category", "")),
        " ".join(course.get("tags", [])),
        course.get("summary", ""),
        course.get("description", ""),
        course.get("key", ""),
    ]
    return " ".join(parts).lower()


def escape_attr(value):
    return escape(str(value), quote=True)


def catalog_json():
    """Catalogue sérialisable pour un futur moteur de recherche ou une application cliente."""
    return [
        {
            "key": c["key"],
            "kind": c["kind"],
            "title": c["title"],
            "short_title": c["short_title"],
            "category": c["category"],
            "category_label": category_label(c["category"]),
            "level": c["level"],
            "tags": c["tags"],
            "summary": c["summary"],
            "stats": c["stats"],
            "href": c["href"],
            "full_href": c["full_href"],
            "search": search_text(c),
        }
        for c in CATALOG
    ]
