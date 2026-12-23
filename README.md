# Ingénierie en pratique — plateforme de formations techniques senior

Site : https://slimaineb.github.io/personnal-training/

Quatre cours approfondis en français, chacun disponible en version complète imprimable (une page) et en version éclatée par chapitre, avec TP guidés, examen final et annexes.

## Cours disponibles

| Cours | Par chapitre | Version complète | Contenu |
|---|---|---|---|
| **CPU & HFT en pratique** | https://slimaineb.github.io/personnal-training/hft-cpu/index.html | https://slimaineb.github.io/personnal-training/hft-cpu/cours-complet.html | Avant-propos + 10 modules, 6 TP, examen |
| **Mémoire Linux & cgroups en pratique** | https://slimaineb.github.io/personnal-training/memoire-cgroups/index.html | https://slimaineb.github.io/personnal-training/memoire-cgroups/cours-complet.html | Avant-propos + 8 modules, 6 TP, examen |
| **Rust en pratique pour ingénieurs systèmes** | https://slimaineb.github.io/personnal-training/rust/index.html | https://slimaineb.github.io/personnal-training/rust/cours-complet.html | Avant-propos + 8 modules, 6 TP, examen |
| **DevSecOps en pratique** | https://slimaineb.github.io/personnal-training/modules/index.html | https://slimaineb.github.io/personnal-training/formation-devsecops.html | Avant-propos + 11 modules, 10 TP, examen |

Portail : https://slimaineb.github.io/personnal-training/

## Structure du dépôt

- `index.html` : portail de la plateforme (généré).
- `build.py` : génère le cours DevSecOps (`formation-devsecops.html`, `formation-devsecops.md`, `modules/`) et le portail `index.html`.
- `build_course.py` : génère les cours multi-chapitres (`hft-cpu`, `memoire-cgroups`, `rust`) : page d'accueil, pages par chapitre et version complète.
- `<cours>/src/*.md` : sources Markdown, un H1 par fichier (module, examen ou annexe).
- `<cours>/modules/*.html` : pages générées par chapitre.
- `<cours>/cours-complet.html` et `.md` : version complète générée.
- `src/` : sources DevSecOps (assemblage historique, plusieurs H1 par fichier).
- `README.md` : ce fichier.

## Construire localement

Prérequis : Python 3, module `markdown` (`pip install markdown`), Node.js pour vérifier le JavaScript généré.

```bash
python3 build_course.py                 # reconstruit hft-cpu, memoire-cgroups et rust
python3 build_course.py rust            # reconstruit un seul cours
python3 build.py                        # reconstruit DevSecOps et le portail
```

Sorties attendues (édition décembre 2026) :

```text
hft-cpu: 17 chapitres + index, 35569 mots, 320 Ko (complet)
memoire-cgroups: 15 chapitres + index, 23914 mots, 233 Ko (complet)
rust: 15 chapitres + index, 22978 mots, 229 Ko (complet)
PAGES: modules/ (19 chapitres + index)
PLATEFORME: index.html
HTML : formation-devsecops.html (598 Ko)
MD   : formation-devsecops.md (487 Ko)
```

## Vérifications

- `python3 -m py_compile build.py build_course.py`
- Vérifier que chaque page HTML n'a pas d'ID dupliqué, de lien local cassé, d'ancre manquante, de balise non équilibrée ni de fence Markdown brute.
- Extraire chaque bloc `<script>` inline et le valider avec `node --check`.
- Vérifier les sources : un seul H1 par fichier pour les cours `hft-cpu`, `memoire-cgroups`, `rust`, fences équilibrées, pas de caractères CJK parasites.

## Publication

Le site est publié par GitHub Pages depuis la branche `main`. Après reconstruction et validation :

```bash
git add -A
git commit -m "..."
git push origin main
```

Ne jamais committer de secrets (la protection push de GitHub bloque certains préfixes de clés). Vérifier les versions des outils et des sources primaires avant toute utilisation en production : les mesures, commandes et recommandations évoluent.
