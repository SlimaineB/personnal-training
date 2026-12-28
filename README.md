# Ingénierie en pratique — plateforme de formations techniques senior

Site : https://slimaineb.github.io/personnal-training/

Seize cours approfondis en français, chacun disponible en version complète imprimable (une page) et en version éclatée par chapitre, avec TP guidés, examen final et annexes. Le portail s'appuie sur un catalogue unique, catégorisé et recherchable, conçu pour accueillir des centaines de contenus.

## Cours disponibles

| Cours | Par chapitre | Version complète | Contenu |
|---|---|---|---|
| **CPU & HFT en pratique** | https://slimaineb.github.io/personnal-training/hft-cpu/index.html | https://slimaineb.github.io/personnal-training/hft-cpu/cours-complet.html | Avant-propos + bases + 10 modules, 6 TP, examen |
| **Low-Latency Networking & Kernel Bypass en pratique** | https://slimaineb.github.io/personnal-training/low-latency-network/index.html | https://slimaineb.github.io/personnal-training/low-latency-network/cours-complet.html | Avant-propos + 10 modules, 6 TP, examen 2 h |
| **Trading & Market Data Infrastructure en pratique** | https://slimaineb.github.io/personnal-training/trading-market-data/index.html | https://slimaineb.github.io/personnal-training/trading-market-data/cours-complet.html | Avant-propos + 10 modules, 6 TP, examen 2 h |
| **Mémoire Linux & cgroups en pratique** | https://slimaineb.github.io/personnal-training/memoire-cgroups/index.html | https://slimaineb.github.io/personnal-training/memoire-cgroups/cours-complet.html | Avant-propos + bases + 8 modules, 6 TP, examen |
| **Linux & réseau en pratique** | https://slimaineb.github.io/personnal-training/linux-reseau/index.html | https://slimaineb.github.io/personnal-training/linux-reseau/cours-complet.html | Avant-propos + 10 modules, 6 TP, examen |
| **IA & AIOps en pratique** | https://slimaineb.github.io/personnal-training/ia-aiops/index.html | https://slimaineb.github.io/personnal-training/ia-aiops/cours-complet.html | Avant-propos + 10 modules, 6 TP, examen 2 h |
| **Monitoring & SRE en pratique** | https://slimaineb.github.io/personnal-training/monitoring-sre/index.html | https://slimaineb.github.io/personnal-training/monitoring-sre/cours-complet.html | Avant-propos + 10 modules, 6 TP, examen 2 h |
| **Python moderne en pratique** | https://slimaineb.github.io/personnal-training/python/index.html | https://slimaineb.github.io/personnal-training/python/cours-complet.html | Avant-propos + bases + 10 modules, 6 TP, examen 2 h |
| **Rust en pratique pour ingénieurs systèmes** | https://slimaineb.github.io/personnal-training/rust/index.html | https://slimaineb.github.io/personnal-training/rust/cours-complet.html | Avant-propos + bases + 8 modules, 6 TP, examen |
| **C/C++ pour le HFT en pratique** | https://slimaineb.github.io/personnal-training/cpp-hft/index.html | https://slimaineb.github.io/personnal-training/cpp-hft/cours-complet.html | Avant-propos + bases C et C++ + lecture du code + 10 modules, 6 TP, examen 2 h |
| **DevSecOps en pratique** | https://slimaineb.github.io/personnal-training/modules/index.html | https://slimaineb.github.io/personnal-training/formation-devsecops.html | Avant-propos + 11 modules, 10 TP, examen |
| **Kubernetes Networking — préparation CKNE** | https://slimaineb.github.io/personnal-training/ckne/index.html | https://slimaineb.github.io/personnal-training/ckne/cours-complet.html | Avant-propos + 5 modules, 5 TP, examen blanc 2 h |
| **CKS — Kubernetes Security Specialist** | https://slimaineb.github.io/personnal-training/cks/index.html | https://slimaineb.github.io/personnal-training/cks/cours-complet.html | Avant-propos + 6 modules, 6 TP, examen blanc 2 h |
| **Identités, secrets & PKI en pratique** | https://slimaineb.github.io/personnal-training/identites-pki/index.html | https://slimaineb.github.io/personnal-training/identites-pki/cours-complet.html | Avant-propos + 8 modules, 6 TP, examen 2 h |
| **Sécurité runtime & observabilité eBPF en pratique** | https://slimaineb.github.io/personnal-training/securite-runtime-ebpf/index.html | https://slimaineb.github.io/personnal-training/securite-runtime-ebpf/cours-complet.html | Avant-propos + 8 modules, 6 TP, examen 2 h |
| **IaC & Policy as Code en pratique** | https://slimaineb.github.io/personnal-training/iac-policy/index.html | https://slimaineb.github.io/personnal-training/iac-policy/cours-complet.html | Avant-propos + 8 modules, 6 TP, examen 2 h |

Portail : https://slimaineb.github.io/personnal-training/

Total : 16 cours, 142 modules, 99 TP, 16 examens finaux.

Chaque cours comporte une fiche « À retenir » : un résumé autonome et explicatif des notions essentielles, avec définitions en langage clair, analogies, modèle mental, gestes réflexes, erreurs fréquentes, questions d'oral et mini-scénario.

Le portail propose une recherche plein texte, des filtres par catégorie et un menu latéral groupé et recherchable. Le catalogue est exporté dans `catalog.json`.

## Structure du dépôt

- `catalog.py` : source de vérité du catalogue (cours, catégories, métadonnées du portail, configs de build, recherche et export JSON). Ajouter un contenu ici le publie dans les cartes, filtres et menus.
- `index.html` : portail de la plateforme (généré).
- `catalog.json` : export JSON du catalogue (généré).
- `build.py` : génère le cours DevSecOps (`formation-devsecops.html`, `formation-devsecops.md`, `modules/`), le portail `index.html` et `catalog.json`.
- `build_course.py` : génère les cours multi-chapitres déclarés dans `catalog.py` (`hft-cpu`, `low-latency-network`, `trading-market-data`, `memoire-cgroups`, `linux-reseau`, `ia-aiops`, `monitoring-sre`, `python`, `rust`, `cpp-hft`, `ckne`, `cks`, `identites-pki`, `securite-runtime-ebpf`, `iac-policy`) : page d'accueil, pages par chapitre et version complète.
- `<cours>/src/*.md` : sources Markdown, un H1 par fichier (avant-propos, module, fiche « À retenir », examen ou annexe).
- `<cours>/modules/*.html` : pages générées par chapitre.
- `<cours>/cours-complet.html` et `.md` : version complète générée.
- `src/` : sources DevSecOps (assemblage historique, plusieurs H1 par fichier).
- `README.md` : ce fichier.

## Construire localement

Prérequis : Python 3, module `markdown` (`pip install markdown`), Node.js pour vérifier le JavaScript généré.

```bash
python3 build_course.py                 # reconstruit tous les cours déclarés dans catalog.py
python3 build_course.py cks             # reconstruit un seul cours
python3 build.py                        # reconstruit DevSecOps, le portail et catalog.json
```

Sorties attendues (édition décembre 2026) :

```text
hft-cpu: 19 chapitres + index, 85019 mots, 681 Ko (complet)
low-latency-network: 18 chapitres + index, 55198 mots, 464 Ko (complet)
trading-market-data: 18 chapitres + index, 54123 mots, 469 Ko (complet)
memoire-cgroups: 17 chapitres + index, 77178 mots, 642 Ko (complet)
linux-reseau: 18 chapitres + index, 47969 mots, 423 Ko (complet)
ia-aiops: 18 chapitres + index, 59073 mots, 479 Ko (complet)
monitoring-sre: 18 chapitres + index, 47496 mots, 408 Ko (complet)
python: 19 chapitres + index, 70284 mots, 611 Ko (complet)
rust: 17 chapitres + index, 58805 mots, 504 Ko (complet)
cpp-hft: 21 chapitres + index, 60110 mots, 523 Ko (complet)
ckne: 13 chapitres + index, 42747 mots, 366 Ko (complet)
cks: 14 chapitres + index, 50721 mots, 445 Ko (complet)
identites-pki: 16 chapitres + index, 61863 mots, 537 Ko (complet)
securite-runtime-ebpf: 16 chapitres + index, 72420 mots, 635 Ko (complet)
iac-policy: 16 chapitres + index, 49311 mots, 445 Ko (complet)
PAGES: modules/ (20 chapitres + index)
PLATEFORME: index.html
HTML : formation-devsecops.html (767 Ko)
MD   : formation-devsecops.md (636 Ko)
```

## Vérifications

- `python3 -m py_compile build.py build_course.py catalog.py`
- Vérifier que chaque page HTML n'a pas d'ID dupliqué, de lien local cassé, d'ancre manquante, de balise non équilibrée ni de fence Markdown brute.
- Extraire chaque bloc `<script>` inline et le valider avec `node --check`.
- Vérifier les sources : un seul H1 par fichier pour les cours `hft-cpu`, `low-latency-network`, `trading-market-data`, `memoire-cgroups`, `linux-reseau`, `ia-aiops`, `monitoring-sre`, `python`, `rust`, `cpp-hft`, `ckne`, `cks`, `identites-pki`, `securite-runtime-ebpf`, `iac-policy`, fences équilibrées, pas de caractères CJK parasites.
- Vérifier `catalog.json` et le portail : compteurs, cartes, filtres, recherche et absence de placeholders `__...__`.

## Publication

Le site est publié par GitHub Pages depuis la branche `main`. Après reconstruction et validation :

```bash
git add -A
git commit -m "..."
git push origin main
```

Ne jamais committer de secrets (la protection push de GitHub bloque certains préfixes de clés). Vérifier les versions des outils et des sources primaires avant toute utilisation en production : les mesures, commandes et recommandations évoluent.
