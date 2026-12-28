# Avant-propos — mode d'emploi

Ce cours s'adresse aux développeurs, data engineers, SRE/DevOps et ingénieurs backend qui veulent passer d'un code « qui marche » à un **projet maintenable, typé, testé, packagé, sécurisé et reproductible**. Il met l'accent sur les bonnes pratiques de développement modernes : projet `uv`, typage statique, dataclasses, validation de frontières avec **Pydantic v2**, manipulation de données avec **pandas** (et alternatives comme Polars ou DuckDB), structure de code, gestion d'erreurs, configuration, tests, qualité, CI/CD, sécurité de la chaîne d'outils et performance.

Si vous découvrez Python, commencez par le chapitre **Les bases de Python — premiers pas** placé juste après cet avant-propos : il couvre l'exécution d'un script, les types, les collections, les fonctions, les modules, les erreurs, les fichiers et les classes avec des exercices corrigés. Vous pouvez ensuite enchaîner sur le module 1 sans prérequis de syntaxe implicite. Si vous écrivez déjà du Python, parcourez rapidement ce chapitre pour vérifier les pièges (mutabilité, valeurs par défaut, encodage, exceptions) puis attaquez directement le module 1.

Le fil rouge est un **projet de traitement de commandes** : des fichiers et événements JSON arrivent de plusieurs sources, doivent être validés, transformés, agrégés, stockés au format Parquet et exposés via une CLI. Chaque module ajoute une couche de qualité et explique pourquoi elle existe, quels pièges elle évite et comment la vérifier. Les exemples sont exécutables avec Python 3.10 ou plus récent ; les recommandations visent Python 3.12/3.13 et les versions actuelles de l'écosystème (Pydantic 2.x, pandas 2.x, uv 0.7+). Vérifiez toujours la documentation de votre version.

> **Avertissement**
> Les commandes de ce cours créent des environnements virtuels, téléchargent des dépendances, modifient des fichiers de projet, exécutent des tests et parfois des conteneurs. Travaillez dans un dépôt de formation, lisez un `pyproject.toml` avant de l'exécuter, épinglez vos dépendances avec un fichier de verrouillage et n'installez jamais un paquet sur un interpréteur système de production. Les exemples de sécurité offensifs sont limités aux tests locaux et à des données fictives.

**Durée** : environ 40 heures de contenu structuré, TP inclus, plus 6 à 8 heures pour les préliminaires si vous débutez, plus 2 heures d'examen blanc. **Niveau** : débutant à avancé. **Prérequis** : aucune connaissance préalable de Python si vous suivez le chapitre « Les bases de Python » ; sinon, syntaxe Python, fonctions, classes, modules et exceptions. Dans les deux cas, savoir utiliser la ligne de commande et Git, et avoir des notions de JSON et de SQL, est utile. Aucune expérience préalable de Pydantic, d'uv ou de pandas avancé n'est nécessaire.

## Parcours et travaux pratiques

| Module | Contenu | TP / atelier |
|---|---|---|
| **Préliminaires — Les bases de Python** | Interpréteur, variables et types, chaînes, collections, conditions, boucles, fonctions, modules, import, erreurs, fichiers/JSON, classes, pièges et exercices corrigés | Exercices guidés et corrigés |
| **1 — Projet Python moderne et uv** | Environnements, `pyproject.toml`, `uv init/add/sync/lock/run`, groupes de dépendances, workspaces, scripts, build, outillage | TP 1 : initialiser un projet uv et une CLI minimale |
| **2 — Typage statique et contrats** | Annotations, `Optional`/`Union`, génériques, `Protocol`, `TypedDict`, `Literal`, `Annotated`, `NewType`, mypy/pyright, frontières | TP 2 : contrats typés et protocoles |
| **3 — Dataclasses et modèles de domaine** | `@dataclass`, `frozen`, `slots`, `kw_only`, `field`, `__post_init__`, invariants, immutabilité, comparaison avec Pydantic | TP 3 : domaine commande et lignes de commande |
| **4 — Pydantic v2 aux frontières** | `BaseModel`, `Field`, validateurs, types contraints, unions discriminées, sérialisation, JSON Schema, erreurs, settings | TP 4 : valider des événements JSON et rapporter les erreurs |
| **5 — Données avec pandas (et alternatives)** | Types, index, copies/views, nettoyage, jointures, agrégations, temps, Parquet/Arrow, contrats de données, qualité | TP 5 : ETL pandas + validation Pydantic + Parquet |
| **6 — Structure, config, CLI, erreurs, logs** | Layout `src`, import cycles, injection de dépendances, hiérarchie d'exceptions, `pathlib`, config `pydantic-settings`, CLI, logs structurés | Atelier : CLI configurée et journalisée |
| **7 — Async, I/O et concurrence** | `asyncio`, `async`/`await`, annulation, timeouts, files, backpressure, threads/processus, GIL, retries, clients HTTP | Atelier : téléchargement concurrent avec limites et timeouts |
| **8 — Tests, qualité et CI/CD** | `unittest`/pytest, fixtures, paramétrage, mocks, couverture, ruff, mypy/pyright, pre-commit, CI matrice, lockfile, versioning | TP 6 : suite de tests, configuration qualité et CI |
| **9 — Sécurité, supply chain, performance** | Validation/sanitization, injection, secrets, `pickle`/`yaml`, sous-processus, audit des dépendances, SBOM, profils, benchmarks | Atelier : durcir les dépendances et profiler un pipeline |
| **10 — Projet réel et revue de code** | Architecture d'un pipeline de données, migration legacy, documentation, packaging, déploiement, observabilité, revue et dette | Atelier final : revue complète et plan de mise en production |

Les corrigés des TP, ateliers et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie de sources primaires (C) et un aide-mémoire de commandes et de code (D).

## Les principes directeurs

1. **Valider aux frontières, faire confiance à l'intérieur.** Les données externes (JSON, CSV, API, variables d'environnement) passent par un modèle Pydantic ou un parseur strict ; le cœur métier manipule des objets typés et invariants.
2. **Un projet reproductible se déclare, se verrouille et se construit.** `pyproject.toml` décrit les dépendances et les outils ; `uv.lock` fige les versions ; la CI installe depuis le lock et exécute les mêmes commandes que le développeur.
3. **Les types sont une documentation exécutable.** Les annotations servent au lecteur, à l'IDE et à l'analyse statique. Activez un mode strict progressivement, en commençant par les modules critiques et les frontières.
4. **Les dataclasses pour le domaine, Pydantic pour les frontières.** Une dataclass décrit une valeur interne avec des invariants simples et peu de coût ; Pydantic parse, valide, normalise et sérialise des données non fiables.
5. **Les données ont un schéma et un contrat.** Type, unité, plage, clé primaire, gestion des valeurs manquantes, fraîcheur et propriétaire doivent être explicites. Un DataFrame sans schéma est une dette silencieuse.
6. **Les erreurs font partie de l'API.** Distinguez erreurs attendues (validation, saisie, ressource absente) et erreurs inattendues ; ne masquez pas les causes avec `except Exception: pass` ; ajoutez du contexte et préservez la chaîne d'exceptions.
7. **Tester les comportements, pas l'implémentation.** Les tests couvrent les invariants, les cas limites, les erreurs et les scénarios de données réels ; les mocks remplacent les frontières lentes ou non déterministes, pas toute l'architecture.
8. **La sécurité est une propriété du projet.** Pas de secrets dans Git, pas de `eval` sur des entrées, pas de `pickle` non fiable, pas de `shell=True` avec des chaînes construites, dépendances auditées et versions verrouillées.
9. **La performance se mesure.** Profilez avant d'optimiser ; privilégiez les structures et algorithmes adaptés, la vectorisation et les générateurs avant les micro-optimisations illisibles.
10. **Le code se maintient à plusieurs.** Nommage explicite, fonctions courtes, modules cohérents, documentation des décisions, revue bienveillante et outillage automatique qui libère l'attention pour la conception.

## Outils et périmètre

Le cours utilise **uv** pour l'environnement et les dépendances, **ruff** pour le lint et le formatage, **pyright** ou **mypy** pour le typage, **pytest** ou `unittest` pour les tests, **Pydantic v2** et **pydantic-settings** pour la validation et la configuration, **pandas** (avec mention de **Polars** et **DuckDB**) pour les données, **PyArrow/Parquet** pour le stockage colonnaire, et les outils standards de la bibliothèque Python (`dataclasses`, `argparse`, `logging`, `asyncio`, `pathlib`, `json`, `csv`). Les scripts fournis sont volontairement compatibles Python 3.10 pour être exécutables largement ; les recommandations signalent les fonctionnalités plus récentes (Python 3.11/3.12/3.13) et les compromis de compatibilité.

À la fin du cours, vous devez être capable de créer un dépôt Python propre depuis zéro, de choisir entre dataclass et modèle Pydantic, d'écrire des types et des tests utiles, de construire un pipeline de données robuste, de sécuriser et packager le projet, et de conduire une revue de code exigeante mais pragmatique.

# Les bases de Python — premiers pas

> **Objectifs**
>
> - Installer un interpréteur et exécuter du code dans un terminal ou dans un script.
> - Comprendre les variables, les types, les collections, les conditions, les boucles et les fonctions.
> - Lire et écrire des fichiers, manipuler du JSON, organiser du code en modules et gérer les erreurs.
> - Reconnaître les pièges fréquents sans découvrir les bonnes pratiques une par une par accident.
> - Savoir où enchaîner avec le module 1 pour passer d'exemples isolés à un projet maintenable.

**Durée** : 6 à 8 heures en prenant le temps de taper et modifier les exemples. **Public** : débutant en Python, avec l'habitude d'utiliser un terminal. **Prérequis** : savoir créer un dossier, lancer une commande et éditer un fichier texte. Aucune connaissance préalable de Python n'est nécessaire.

Ce chapitre est volontairement autonome. Il ne remplace pas les modules avancés sur `uv`, le typage, Pydantic, les données ou l'asyncio, mais il donne les fondations nécessaires pour les lire sans sauter des lignes. Le fil rouge reste le même que dans le reste du cours : des commandes clients, des montants en centimes et des fichiers JSON à valider.

### Prérequis et vocabulaire

**Prérequis** : savoir créer un dossier, ouvrir un terminal, se déplacer dans une arborescence, lancer une commande et éditer un fichier texte. Aucune connaissance préalable de Python n'est nécessaire ; si un mot ci-dessous n'est pas clair, revenez-y au fil de la lecture.

- **Interpréteur** : programme qui lit votre fichier source Python et l'exécute (le plus souvent `python3`, l'interpréteur CPython). Vous n'avez pas d'étape de compilation séparée à lancer vous-même.
- **Script / REPL** : un script est un fichier `.py` exécuté en entier ; le REPL est la session interactive obtenue en lançant `python3` sans fichier, où chaque expression est évaluée immédiatement. Le REPL sert à explorer, le fichier à conserver.
- **Expression / instruction / bloc** : une expression produit une valeur (`2 + 3`, `"bonjour"`) ; une instruction est une ligne d'action (`x = 10`, `if`, `for`, `import`) ; un bloc est un ensemble d'instructions regroupé par l'indentation (quatre espaces par niveau). En Python, l'indentation fait partie de la syntaxe.
- **Variable / type** : une variable est un nom qui pointe vers une valeur ; le type appartient à la valeur, pas au nom. Les types de base sont `int`, `float`, `bool`, `str`, `None`, puis les collections `list`, `tuple`, `dict`, `set`.
- **Fonction / argument / retour** : une fonction regroupe des instructions réutilisables ; les arguments sont les valeurs reçues, `return` renvoie un résultat. Une fonction sans `return` renvoie `None`.
- **Module / import** : un module est un fichier `.py` (ou un paquet de fichiers) que l'on peut importer pour réutiliser ses fonctions et classes. `if __name__ == "__main__":` distingue l'exécution directe d'un script de son import.
- **Exception / traceback** : une exception est une erreur signalée à l'exécution (`ValueError`, `TypeError`, `FileNotFoundError`) ; le traceback est la pile d'appels affichée quand elle n'est pas gérée. Lire le traceback de bas en haut permet de trouver la ligne fautive.
- **Environnement virtuel** : dossier isolé contenant un interpréteur et ses paquets pour un projet, afin de ne pas modifier l'installation système.
- **`None` / vérité booléenne** : `None` représente l'absence de valeur ; en condition, `False`, `0`, `""`, `[]`, `{}` et `None` sont considérés faux, les autres valeurs vraies. Cette souplesse est pratique mais peut masquer une chaîne vide ou un zéro légitime.
- **Immutabilité / mutabilité** : un entier, une chaîne ou un tuple ne peut pas être modifié sur place (on crée une nouvelle valeur) ; une liste, un dictionnaire ou un ensemble peut être muté. Cette distinction explique les copies et les erreurs de partage.

**Méthode de lecture** : pour chaque exemple, tapez-le ou copiez-le dans un fichier, exécutez-le, puis modifiez **une seule chose** à la fois (un nombre, un type, une condition) et prédisez le résultat avant de relancer. Les exercices du chapitre sont conçus pour être tapés, pas seulement lus. Quand une erreur apparaît, lisez la dernière ligne du traceback (le type et le message), puis remontez à la ligne du fichier concerné dans votre code. En cas de doute sur un type ou une valeur, `print(type(x), repr(x))` affiche les deux sans ambiguïté.

```text
 fichier .py ──▶ lecture ──▶ analyse/indentation ──▶ bytecode ──▶ exécution
                                            │
                                     erreur de syntaxe (SyntaxError)
                                            │
                                     valeurs et types ──▶ exception (TypeError, ValueError...)
```

## P.1 Comment Python s'exécute

Python est un **langage interprété** : vous écrivez un fichier `.py`, puis un interpréteur (le plus souvent CPython, lancé par la commande `python3`) le lit, le compile en bytecode et exécute ce bytecode sur une machine virtuelle. Le bytecode n'est pas le code machine du processeur ; c'est un format intermédiaire que CPython interprète. Vous n'avez donc pas d'étape de compilation séparée comme en C ou en Rust, mais le code est tout de même analysé et compilé avant de tourner.

Trois conséquences pratiques :

- **L'indentation fait partie de la syntaxe.** Quatre espaces par niveau sont la convention, et un mélange tabulations/espaces provoque une erreur ou un comportement difficile à lire. Utilisez un éditeur qui affiche les espaces.
- **Les variables ne sont pas déclarées avec un type.** `x = 10` crée un nom qui pointe vers un entier ; plus tard, `x = "dix"` pointe vers une chaîne. Le type appartient à la valeur, pas au nom.
- **Le typage est dynamique mais fort.** Une chaîne `"10"` et un entier `10` ne s'additionnent pas implicitement : `"10" + 1` lève une `TypeError`. Il faut convertir explicitement avec `int(...)`, `str(...)`, etc.

Pour exécuter un script, enregistrez par exemple `bonjour.py` :

```python
def main():
    print("Bonjour, Python")
    print(2 + 3)


if __name__ == "__main__":
    main()
```

Puis lancez `python3 bonjour.py`. La condition `if __name__ == "__main__":` exécute `main()` seulement lorsque le fichier est lancé directement. Si le fichier est importé par un autre module, il expose ses fonctions et classes sans lancer le traitement principal. C'est une convention utile pour garder un module testable.

Le **REPL** (read-eval-print loop) s'obtient avec `python3` sans argument : chaque expression est évaluée et affichée immédiatement. Il est pratique pour tester une expression courte, mais un script devient rapidement plus lisible qu'une longue session interactive. Utilisez le REPL pour explorer, et le fichier pour conserver et relire.

### Environnement et paquets

Pour un projet, évitez d'installer des paquets dans l'interpréteur système. Créez un environnement virtuel : un dossier isolé qui contient sa propre copie de Python et ses propres paquets. Les commandes minimales sont :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install pydantic
python3 mon_script.py
deactivate
```

Sous Windows, l'activation se fait avec `.venv\Scripts\activate`. Le module 1 montre comment `uv` remplace avantageusement cette suite de commandes avec `pyproject.toml`, `uv.lock` et des commandes reproductibles. Pour l'instant, retenez la règle : **un projet, un environnement ; pas de paquets installés globalement par accident**.

## P.2 Variables, types et opérateurs

Les types de base à connaître sont `int` (entiers), `float` (nombres à virgule flottante), `bool` (`True`/`False`), `str` (chaînes de caractères) et `None` (absence de valeur). Les collections (`list`, `tuple`, `dict`, `set`) sont présentées juste après.

```python
age = 42
prix = 19.99
actif = True
nom = "Ada"
rien = None

print(type(age).__name__, type(prix).__name__, type(actif).__name__, type(nom).__name__, rien)
print(7 / 2, 7 // 2, 7 % 2, 2 ** 10)
print(0.1 + 0.2, 0.1 + 0.2 == 0.3, round(0.1 + 0.2, 2))

a = [1, 2]
b = a
b.append(3)
print(a, a is b)
```

Points importants :

- `/` produit toujours un `float` (`7 / 2` vaut `3.5`), `//` est la division entière, `%` le reste et `**` la puissance.
- Les nombres `float` respectent la norme binaire et ne représentent pas exactement `0.1` ou `0.2`. Pour comparer des montants, utilisez des **entiers en centimes** ou le module `decimal`, jamais `==` sur des calculs flottants.
- `a = [1, 2]` ne copie pas la liste : `b = a` crée un second nom qui pointe vers le même objet. Modifier `b` modifie donc `a`. On verra comment copier plus bas.
- `==` compare les valeurs ; `is` compare les identités d'objets. `is` sert surtout à comparer avec `None` (`x is None`), pas à comparer des nombres ou des chaînes.
- Une valeur possède une **vérité** : `0`, `0.0`, `""`, `[]`, `{}`, `None` et `False` sont faux ; presque tout le reste est vrai. Écrivez `if not liste:` plutôt que `if len(liste) == 0:` quand le sens est clair.

L'assignation multiple et l'échange de valeurs sont pratiques :

```python
x, y = 1, 2
x, y = y, x
print(x, y)

valeurs = [1, 2, 3]
premier, *reste = valeurs
print(premier, reste)
```

Les noms doivent être descriptifs et suivre `snake_case` pour les variables et fonctions (`total_cents`, `parser_commande`), `PascalCase` pour les classes (`CommandeClient`) et `MAJUSCULES` pour les constantes. Un nom court comme `x` est acceptable dans une formule locale, pas pour un paramètre métier.

## P.3 Chaînes de caractères et formatage

Une chaîne `str` est une séquence **immuable** de caractères Unicode. On ne modifie pas une chaîne en place : toute opération qui semble la modifier renvoie une nouvelle chaîne. Les méthodes les plus utiles sont `strip()`, `lower()`, `upper()`, `split()`, `join()`, `replace()`, `startswith()`, `endswith()` et `find()`.

```python
s = "  Bonjour, Python  "
print(repr(s))
print(s.strip(), s.strip().lower(), len(s))
print(s[2:9], s[::-1])
print("un,deux,trois".split(","), "-".join(["a", "b", "c"]))
print(" 42 ".strip().isdigit())
```

L'**indexation** commence à zéro : `s[0]` est le premier caractère, `s[-1]` le dernier. Le découpage `s[debut:fin]` inclut `debut` et exclut `fin` ; `s[::-1]` inverse la chaîne. Une chaîne vide est fausse, ce qui permet `if not nom:` pour tester une saisie absente.

Les **f-strings** sont la façon recommandée de formater un texte : elles sont lisibles et gardent les expressions près du texte.

```python
nom = "Ada"
version = "3.13"
montant_cents = 1290
print(f"{nom} utilise Python {version}")
print(f"Montant : {montant_cents / 100:.2f} EUR")
print(f"Nom entre guillemets : {nom!r}")
print(f"Expression : {2 + 3 = }")
```

Trois règles évitent des bugs fréquents :

- Pour un fichier ou un réseau, précisez toujours l'**encodage** : `open(..., encoding="utf-8")`. La valeur par défaut dépend du système et peut différer entre votre poste et le serveur.
- N'utilisez pas la concaténation dans une boucle pour construire un long texte ; accumulatez dans une liste puis faites `"".join(morceaux)`.
- Pour comparer des chaînes destinées à un identifiant, normalisez explicitement (`strip()`, `lower()` ou une bibliothèque de normalisation) et documentez la règle. `café` et `cafe\u0301` ne sont pas la même suite de codes Unicode.

## P.4 Collections : listes, tuples, dictionnaires et ensembles

Python fournit quatre collections fondamentales. Choisir la bonne est souvent plus important que d'optimiser une boucle.

- **`list`** : séquence ordonnée et **mutable**. `append`, `extend`, `insert`, `pop`, `remove`, tri, parcours par index.
- **`tuple`** : séquence ordonnée et **immuable**. Pratique pour une coordonnée, une clé composite ou un retour multiple de fonction.
- **`dict`** : table associative clé → valeur, ordonnée par ordre d'insertion depuis Python 3.7. Les clés doivent être hashables (entiers, chaînes, tuples d'éléments hashables).
- **`set`** : ensemble non ordonné d'éléments uniques. Utile pour les appartenances et les opérations d'union, d'intersection et de différence.

```python
commandes = ["cmd-1", "cmd-2"]
commandes.append("cmd-3")
print(commandes, commandes[0], commandes[-1], len(commandes))
print(sorted(commandes), "cmd-2" in commandes)

coordonnees = (48.85, 2.35)
print(coordonnees[0])

stock = {"pomme": 3, "banane": 5}
stock["pomme"] += 1
print(stock.get("cerise", 0), list(stock.items()))
for nom, quantite in stock.items():
    print(nom, quantite)

tags = {"urgent", "client", "urgent"}
print(len(tags), "urgent" in tags)
print(tags | {"nouveau"}, tags & {"client"})
```

### Mutable, immuable et copies

La mutabilité explique beaucoup de bugs débutants. Une liste, un dictionnaire ou un ensemble peut être modifié après création ; un tuple, une chaîne ou un entier ne le peut pas. Un tuple peut contenir une liste mutable : l'immuabilité du tuple protège les **références**, pas le contenu des objets référencés.

```python
original = [[1, 2], [3]]
copie_superficielle = original.copy()
copie_superficielle[0].append(99)
print(original)

from copy import deepcopy
original2 = [[1, 2], [3]]
copie_profonde = deepcopy(original2)
copie_profonde[0].append(99)
print(original2, copie_profonde)
```

`.copy()` (ou `list(original)`) crée une **copie superficielle** : la nouvelle liste contient les mêmes références vers les sous-listes. `deepcopy` copie récursivement. Pour un dictionnaire de valeurs immuables, `.copy()` suffit ; pour un dictionnaire de listes, décidez si vous voulez partager ou copier les listes.

Pour transformer une séquence, préférez les compréhensions de liste, plus lisibles qu'une boucle avec `append` :

```python
prix_cents = [1200, 500, 2300, 90]
ttc = [round(p * 1.20) for p in prix_cents]
gros = [p for p in prix_cents if p >= 1000]
print(ttc, gros)

# Générateur : ne matérialise pas toute la liste en mémoire
somme = sum(p * 2 for p in prix_cents if p > 0)
print(somme)
```

Un générateur (`(expression for ...)`) est utile pour un flux volumineux ou un calcul intermédiaire. Une compréhension de liste matérialise le résultat ; un générateur le produit à la demande. Ne transformez pas tout en compréhension : dès qu'il y a plusieurs conditions imbriquées ou des effets de bord, une boucle avec un nom explicite est plus maintenable.

## P.5 Conditions, boucles et pattern matching

Les conditions utilisent `if`, `elif` et `else`. Contrairement à certains langages, il n'y a pas de `switch` historique ; depuis Python 3.10, `match`/`case` permet le **pattern matching structurel**. Il peut décomposer des tuples, des listes, des dictionnaires et des classes.

```python
montant = 1290
if montant <= 0:
    categorie = "invalide"
elif montant < 1000:
    categorie = "petit"
elif montant < 10000:
    categorie = "moyen"
else:
    categorie = "grand"
print(categorie)

for i in range(1, 4):
    print("tour", i)

for index, commande in enumerate(["a", "b"], start=1):
    print(index, commande)

for nom, quantite in zip(["pomme", "banane"], [2, 3]):
    print(nom, quantite)

n = 0
while n < 3:
    n += 1
    if n == 2:
        continue
    print(n)

statut = "ok"
match statut:
    case "ok":
        print("succès")
    case "erreur":
        print("échec")
    case _:
        print("inconnu")
```

`range(debut, fin, pas)` exclut `fin`. `enumerate` fournit l'indice et l'élément sans gérer un compteur à la main. `zip` parcourt plusieurs séquences en parallèle ; depuis Python 3.10, `zip(..., strict=True)` lève une erreur si les longueurs diffèrent, ce qui évite de tronquer silencieusement.

Une boucle `for` peut avoir un `else` exécuté si elle se termine sans `break`. C'est rarement nécessaire ; un booléen ou une fonction avec `return` est souvent plus clair. Évitez de modifier une liste pendant que vous la parcourez (`for x in liste: liste.remove(x)` saute des éléments) ; construisez une nouvelle liste ou parcourez une copie.

`match` n'est pas un `switch` qui compare seulement des valeurs : il peut capturer et décomposer.

```python
def decrire(reponse):
    match reponse:
        case {"ok": True, "data": data}:
            return f"succès: {data}"
        case {"ok": False, "error": message}:
            return f"échec: {message}"
        case [premier, *reste]:
            return f"liste: {premier} + {len(reste)} autre(s)"
        case _:
            return "format inconnu"


print(decrire({"ok": True, "data": 42}))
print(decrire({"ok": False, "error": "timeout"}))
print(decrire([1, 2, 3]))
```

Un motif `case` capture large : l'ordre des cas compte. Placez les cas les plus spécifiques avant le cas générique `_`. Le pattern matching reste une construction de contrôle de flux ; pour valider des données externes, un modèle Pydantic avec messages d'erreur structurés sera souvent préférable (module 4).

## P.6 Fonctions et portée

Une fonction se définit avec `def`, reçoit des paramètres et renvoie une valeur avec `return`. Sans `return`, elle renvoie `None`. Les paramètres peuvent avoir une valeur par défaut, être nommés à l'appel, ou être variables.

```python
def prix_ttc(prix_ht, tva=0.20):
    return round(prix_ht * (1 + tva), 2)


def total(*montants, remise=0.0, **options):
    resultat = sum(montants) * (1 - remise)
    if options.get("arrondi") == "centimes":
        return round(resultat)
    return resultat


print(prix_ttc(100))
print(prix_ttc(100, tva=0.055))
print(total(10, 20, remise=0.1, arrondi="centimes"))
```

`*montants` collecte les arguments positionnels restants dans un tuple ; `**options` collecte les arguments nommés inconnus dans un dictionnaire. Utilisez-les avec parcimonie : une signature explicite est plus facile à découvrir et à vérifier par les outils de typage. En particulier, un `**options` fourre-tout masque les fautes de frappe (`remis=0.1` au lieu de `remise=0.1`) et complique la documentation.

Les paramètres **keyword-only** se placent après `*` et obligent l'appelant à les nommer :

```python
def appliquer_remise(prix, *, pourcentage, arrondir=True):
    resultat = prix * (1 - pourcentage / 100)
    return round(resultat) if arrondir else resultat


print(appliquer_remise(1000, pourcentage=10))
```

### Portée et piège des valeurs par défaut mutables

Une variable créée dans une fonction est **locale** sauf si elle est déclarée `global` ou `nonlocal`. Une fonction peut lire une variable globale, mais la modifier avec une assignation crée une variable locale. Évitez les variables globales mutables : passez les dépendances en paramètres et retournez un résultat.

Le piège classique est la valeur par défaut mutable :

```python
def ajouter_mauvais(element, liste=[]):
    liste.append(element)
    return liste


def ajouter_bon(element, liste=None):
    if liste is None:
        liste = []
    liste.append(element)
    return liste


print(ajouter_mauvais("a"), ajouter_mauvais("b"))
print(ajouter_bon("a"), ajouter_bon("b"))
```

La liste par défaut est créée **une seule fois**, à la définition de la fonction, et partagée entre tous les appels. Utilisez `None` comme sentinelle et créez la liste dans le corps. Le même piège existe pour un dictionnaire ou un ensemble.

### Fonctions anonymes et fonctions comme valeurs

`lambda` crée une fonction anonyme courte. Elle est pratique pour une clé de tri, pas pour contenir une logique métier.

```python
commandes = [
    {"id": "c1", "total": 1200},
    {"id": "c2", "total": 450},
    {"id": "c3", "total": 900},
]
commandes_triees = sorted(commandes, key=lambda c: c["total"], reverse=True)
print([c["id"] for c in commandes_triees])
```

Depuis Python 3.10, vous pouvez annoter les fonctions (`def prix_ttc(prix_ht: float, tva: float = 0.20) -> float:`). Les annotations ne sont pas vérifiées à l'exécution par Python ; elles servent aux lecteurs, aux éditeurs et aux analyseurs comme mypy ou pyright. Le module 2 montre comment les exploiter sérieusement, notamment avec `Protocol`, `TypedDict` et les types génériques.

## P.7 Modules, imports et organisation

Un fichier `.py` est un **module**. Un dossier contenant des modules devient un **paquet** ; les imports permettent de réutiliser du code sans copier-coller. Les formes courantes sont :

```python
import math
from pathlib import Path
from datetime import date
import json as json_module

print(math.sqrt(16))
print(Path(".").is_dir())
print(date(2026, 12, 25).isoformat())
print(json_module.dumps({"ok": True}))
```

Évitez `from module import *` : il pollue l'espace de noms et rend l'origine des symboles difficile à retrouver. Préférez des imports explicites. Les imports sont exécutés à l'importation du module ; évitez donc de lancer un traitement long, d'ouvrir une connexion réseau ou de lire un secret au niveau supérieur d'un fichier. Mettez ces effets dans une fonction et appelez-la depuis `main()` ou depuis le point d'entrée de l'application.

Pour un petit projet, une structure lisible est :

```text
mon_projet/
├── pyproject.toml
├── src/
│   └── mon_projet/
│       ├── __init__.py
│       ├── cli.py
│       ├── modele.py
│       └── stockage.py
└── tests/
    └── test_modele.py
```

Le dossier `src/` évite d'importer accidentellement le dossier courant au lieu du paquet installé. Le module 1 détaille `pyproject.toml`, `uv`, les groupes de dépendances, les scripts, le build et les workspaces. Pour les exercices de ce chapitre, un ou deux fichiers dans un dossier suffisent.

Quelques règles pour les imports :

- Importez d'abord la bibliothèque standard, puis les bibliothèques tierces, puis les modules du projet, avec une ligne vide entre les groupes.
- Utilisez des imports absolus (`from mon_projet.modele import Commande`) plutôt que des imports relatifs obscurs. Les imports relatifs sont réservés aux paquets et doivent rester explicites (`from .modele import Commande`).
- Ne mettez pas de code exécutable dans `__init__.py` ; il doit rester léger et exposer l'API publique du paquet.
- Si deux modules s'importent mutuellement, déplacez les éléments partagés dans un troisième module ou utilisez une importation locale. Un cycle d'imports est souvent le signe d'une mauvaise séparation des responsabilités.

## P.8 Erreurs, exceptions et validation

Une erreur non gérée affiche une **traceback** qui remonte la pile d'appels. Lisez-la de bas en haut : la dernière ligne donne le type et le message, les lignes au-dessus montrent le chemin. Pour gérer un cas attendu, utilisez `try`/`except` ; pour signaler un problème à l'appelant, levez une exception avec `raise`.

```python
def parse_age(valeur):
    try:
        age = int(valeur)
    except ValueError as exc:
        raise ValueError(f"âge invalide : {valeur!r}") from exc
    if age < 0:
        raise ValueError("âge négatif")
    return age


for valeur in ["42", "abc", "-1"]:
    try:
        print(parse_age(valeur))
    except ValueError as erreur:
        print("erreur :", erreur)
```

`from exc` préserve la cause d'origine dans la chaîne d'exceptions, ce qui facilite le diagnostic. Une exception personnalisée se définit en héritant d'`Exception` :

```python
class ErreurValidation(ValueError):
    pass


def valider_montant(montant_cents):
    if not isinstance(montant_cents, int):
        raise ErreurValidation("le montant doit être un entier")
    if montant_cents <= 0:
        raise ErreurValidation("le montant doit être positif")
    return montant_cents


try:
    valider_montant(-10)
except ErreurValidation as erreur:
    print("validation :", erreur)
```

Les règles de base :

- **N'attrapez pas tout** avec `except Exception: pass`. Vous masquez les bugs et perdez le contexte. Attrapez le type d'exception que vous savez traiter, et laissez remonter le reste.
- Utilisez `else` pour le code qui doit s'exécuter seulement si aucune exception n'a été levée, et `finally` pour le nettoyage (fermeture de fichier, libération de verrou). Le gestionnaire de contexte `with` fait souvent mieux.
- Ne transformez pas une erreur de programmation en message silencieux. Une `KeyError` ou une `TypeError` sur un bug interne doit rester visible ; une entrée utilisateur invalide doit produire un message clair et, si nécessaire, un code de sortie non nul.
- Validez aux frontières (fichier, API, ligne de commande, variable d'environnement). À l'intérieur, faites confiance aux objets déjà validés.

Le module 4 montre Pydantic pour valider et normaliser des données externes avec des erreurs détaillées. En attendant, une fonction de parsing qui lève `ValueError` avec un message précis est déjà une bonne frontière.

## P.9 Fichiers, JSON et chemins

`open()` ouvre un fichier, mais il faut le fermer. Le mot-clé `with` garantit la fermeture même en cas d'exception. Utilisez `pathlib.Path` pour les chemins : il gère les séparateurs, les jointures et les opérations courantes sans concaténer des chaînes.

```python
import json
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as dossier:
    chemin = Path(dossier) / "commandes.json"
    commandes = [{"id": "cmd-1", "total_cents": 1290}]
    chemin.write_text(json.dumps(commandes, ensure_ascii=False), encoding="utf-8")
    lues = json.loads(chemin.read_text(encoding="utf-8"))
    print(lues[0]["id"], chemin.suffix, chemin.exists())
```

Pour un fichier texte, `chemin.read_text(encoding="utf-8")` et `chemin.write_text(..., encoding="utf-8")` suffisent pour les petits fichiers. Pour un gros fichier, ouvrez-le en mode ligne par ligne et n'accumulez pas tout en mémoire :

```python
from pathlib import Path
import tempfile

with tempfile.TemporaryDirectory() as dossier:
    chemin = Path(dossier) / "lignes.txt"
    chemin.write_text("alpha\nbeta\n", encoding="utf-8")
    with chemin.open("r", encoding="utf-8") as fichier:
        for numero, ligne in enumerate(fichier, start=1):
            print(numero, ligne.rstrip("\n"))
```

Pour écrire un fichier de façon robuste, écrivez dans un fichier temporaire du même dossier puis renommez-le atomiquement (`chemin_tmp.replace(chemin_cible)`). Cela évite de laisser un fichier tronqué si le processus s'arrête pendant l'écriture. Pour les CSV, utilisez le module `csv` et ses lecteurs/écrivains plutôt que `split(",")`, qui casse dès qu'un champ contient une virgule ou un guillemet. Le module 5 traite pandas, Polars, DuckDB et Parquet pour les volumes plus importants.

## P.10 Classes, objets et dataclasses (survol)

Une classe regroupe des données et des comportements. `__init__` initialise une instance, `self` représente l'instance courante, et `__repr__` produit une représentation utile pour le débogage.

```python
class Commande:
    def __init__(self, identifiant, total_cents):
        self.identifiant = identifiant
        self.total_cents = total_cents

    def total_eur(self):
        return self.total_cents / 100

    def __repr__(self):
        return f"Commande({self.identifiant!r}, {self.total_cents})"


commande = Commande("cmd-1", 1290)
print(commande, commande.total_eur())
```

Pour une classe qui porte surtout des données, une **dataclass** évite le code répétitif de `__init__`, `__repr__` et `__eq__`. Le module 3 montre `frozen`, `slots`, `kw_only`, les invariants dans `__post_init__` et la comparaison avec Pydantic.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class LigneCommande:
    produit: str
    quantite: int
    prix_unitaire_cents: int

    @property
    def total_cents(self):
        return self.quantite * self.prix_unitaire_cents


ligne = LigneCommande("pomme", 3, 150)
print(ligne, ligne.total_cents)
```

Retenez la distinction : une classe ou une dataclass décrit un objet interne déjà valide ; Pydantic décrit une frontière qui reçoit des données non fiables et doit les valider, les normaliser et produire des erreurs. Les deux peuvent cohabiter dans un même projet.

## P.11 Pièges fréquents et bonnes habitudes

- **Indentation et deux-points.** Chaque bloc `if`, `for`, `while`, `def`, `class`, `try` se termine par `:` et son corps est indenté. Un mélange d'espaces et de tabulations est une source d'erreurs difficiles à voir.
- **Valeurs par défaut mutables.** `def f(x, cache={})` partage le même dictionnaire entre les appels. Utilisez `None` et créez l'objet dans la fonction.
- **Copie superficielle.** `b = a` et `a.copy()` ne se comportent pas comme une copie profonde. Pour des structures imbriquées, utilisez `deepcopy` ou concevez des objets immuables.
- **Comparaison de flottants.** Ne comparez pas des montants calculés avec `==`. Utilisez des centimes entiers ou `Decimal`.
- **`except` trop large.** `except Exception: pass` cache les bugs. Attrapez le type attendu, ajoutez du contexte et laissez remonter le reste.
- **Encodage implicite.** Précisez `encoding="utf-8"` pour les fichiers texte, et normalisez les chaînes qui viennent de l'extérieur.
- **`is` au lieu de `==`.** `is` compare l'identité, pas la valeur. Réservez-le à `None` et aux sentinelles.
- **`eval`, `exec`, `pickle` sur des entrées non fiables.** Un contenu externe ne doit jamais être exécuté ou désérialisé avec un format qui peut exécuter du code. Préférez JSON et une validation explicite.
- **Mutation pendant l'itération.** Supprimer ou ajouter des éléments dans une liste en la parcourant produit des sauts ou des comportements inattendus. Parcourez une copie ou construisez une nouvelle collection.
- **Code au niveau supérieur d'un module.** Un import ne doit pas déclencher un traitement, un appel réseau ou une lecture de secret. Mettez l'effet dans une fonction et utilisez `if __name__ == "__main__":`.
- **Secrets dans le code.** Ne mettez jamais un mot de passe ou une clé dans un fichier versionné ; utilisez une variable d'environnement ou un coffre, et ne journalisez pas les valeurs sensibles.

> **Erreur de débutant** : écrire `def ajouter(item, items=[])` puis s'étonner que les appels partagent la même liste, comparer des chaînes ou des entiers avec `is` au lieu de `==`, ou attraper `except Exception: pass` pour faire disparaître un traceback. Utilisez `None` puis créez la liste dans la fonction, réservez `is` à `None`/`True`/`False` et aux objets dont vous voulez tester l'identité, et laissez l'exception remonter ou traitez un type précis.

> **En production / DevOps** : un script utile se comporte comme un outil : il a un point d'entrée `main()`, écrit les résultats sur `stdout` et les diagnostics sur `stderr`, retourne un code de sortie non nul en cas d'échec, valide les fichiers et le JSON à la frontière, et ne journalise jamais de secret. Utilisez `pathlib.Path` pour les chemins et des écritures atomiques (fichier temporaire puis remplacement) pour ne pas laisser de sortie tronquée.

> **À savoir expliquer** : la différence entre identité (`is`) et égalité (`==`), pourquoi un défaut mutable est partagé entre les appels, comment lire un traceback de bas en haut, et pourquoi `if __name__ == "__main__":` permet à la fois d'exécuter un fichier et de l'importer dans un test.

## P.12 Exercices guidés

Les exercices utilisent uniquement la bibliothèque standard. Tapez-les, exécutez-les, puis modifiez-les pour tester les cas limites.

### Exercice 1 — Total par client

Écrivez une fonction `total_par_client(commandes)` qui reçoit une liste de dictionnaires `{"client": ..., "montant_cents": ...}` et renvoie un dictionnaire `client -> total_cents`. Les montants négatifs ou les clients absents doivent être ignorés, sans faire échouer tout le traitement.

### Exercice 2 — Compter les mots

Écrivez une fonction `compter_mots(texte)` qui renvoie un dictionnaire des mots normalisés en minuscules et débarrassés de la ponctuation simple, trié par fréquence décroissante puis par ordre alphabétique. Testez avec `"Bonjour, le monde ! Le monde est grand."`.

### Exercice 3 — Lire des lignes JSON avec erreurs

Écrivez une fonction `lire_commandes(lignes)` qui reçoit une liste de chaînes JSON. Chaque ligne valide doit devenir un dictionnaire ; une ligne invalide doit être ignorée et son numéro ajouté à une liste d'erreurs. La fonction renvoie `(commandes_valides, numeros_en_erreur)`.

### Exercice 4 — Modèle de domaine

Définissez une dataclass gelée `Commande` avec `identifiant`, `client`, `montant_cents`. Ajoutez une méthode `montant_eur()` et vérifiez qu'une commande ne peut pas être modifiée après création. Ajoutez une fonction `valider(commandes)` qui lève `ValueError` si un identifiant est vide ou si un montant est négatif.

## P.13 Corrigés des exercices

### Corrigé 1 — Total par client

```python
def total_par_client(commandes):
    totaux = {}
    for commande in commandes:
        client = (commande.get("client") or "").strip()
        montant = commande.get("montant_cents")
        if not client or not isinstance(montant, int) or montant < 0:
            continue
        totaux[client] = totaux.get(client, 0) + montant
    return totaux


assert total_par_client([
    {"client": "alice", "montant_cents": 1200},
    {"client": " bob ", "montant_cents": 500},
    {"client": "alice", "montant_cents": 800},
    {"client": "", "montant_cents": 999},
    {"client": "bob", "montant_cents": -1},
]) == {"alice": 2000, "bob": 500}
print("exercice 1 ok")
```

- Le nettoyage de `client` est fait à la frontière : une chaîne vide ou absente est ignorée.
- `isinstance(montant, int)` refuse aussi les booléens ? En Python, `bool` est une sous-classe de `int` ; si vous voulez refuser `True`, ajoutez `type(montant) is int`. Le choix dépend du contrat ; l'important est de l'écrire et de le tester.
- `totaux.get(client, 0)` évite un `KeyError` au premier passage.

### Corrigé 2 — Compter les mots

```python
import re
from collections import Counter


def compter_mots(texte):
    mots = re.findall(r"[a-zàâçéèêëîïôûùüÿñæœ]+", texte.lower())
    compteur = Counter(mots)
    return dict(sorted(compteur.items(), key=lambda item: (-item[1], item[0])))


resultat = compter_mots("Bonjour, le monde ! Le monde est grand.")
assert resultat == {"le": 2, "monde": 2, "bonjour": 1, "est": 1, "grand": 1}
print("exercice 2 ok")
```

- L'expression régulière garde les lettres accentuées courantes et ignore la ponctuation. Pour un traitement multilingue sérieux, utilisez une bibliothèque de tokenisation ou `unicodedata` pour normaliser.
- `Counter` est un dictionnaire spécialisé pour compter.
- Le tri `(-frequence, mot)` donne fréquence décroissante puis ordre alphabétique. Un tri par fréquence seule ne serait pas stable pour les ex æquo si l'ordre d'insertion changeait.

### Corrigé 3 — Lignes JSON

```python
import json


def lire_commandes(lignes):
    valides = []
    erreurs = []
    for numero, ligne in enumerate(lignes, start=1):
        try:
            valeur = json.loads(ligne)
        except json.JSONDecodeError:
            erreurs.append(numero)
            continue
        if isinstance(valeur, dict) and "id" in valeur:
            valides.append(valeur)
        else:
            erreurs.append(numero)
    return valides, erreurs


valides, erreurs = lire_commandes([
    '{"id": "cmd-1", "total_cents": 1200}',
    '{pas du json}',
    '["pas", "un", "objet"]',
    '{"id": "cmd-2", "total_cents": 500}',
])
assert [v["id"] for v in valides] == ["cmd-1", "cmd-2"]
assert erreurs == [2, 3]
print("exercice 3 ok")
```

- On attrape `JSONDecodeError`, pas `Exception` : une erreur de programmation dans le reste de la boucle doit rester visible.
- La validation de forme (`dict` avec `id`) est séparée de la lecture JSON. Dans un vrai projet, Pydantic ou une dataclass validée irait plus loin (types, champs obligatoires, bornes).
- Conserver le numéro de ligne permet de rapporter l'erreur à l'utilisateur sans tout arrêter.

### Corrigé 4 — Modèle de domaine

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Commande:
    identifiant: str
    client: str
    montant_cents: int

    def montant_eur(self):
        return self.montant_cents / 100


def valider(commandes):
    for commande in commandes:
        if not commande.identifiant.strip():
            raise ValueError("identifiant vide")
        if not isinstance(commande.montant_cents, int) or commande.montant_cents < 0:
            raise ValueError(f"montant invalide pour {commande.identifiant}")
    return commandes


commandes = valider([Commande("cmd-1", "alice", 1290)])
assert commandes[0].montant_eur() == 12.9
assert commandes[0].identifiant == "cmd-1"
try:
    commandes[0].identifiant = "cmd-2"
except Exception as erreur:
    print(type(erreur).__name__)
print("exercice 4 ok")
```

- `frozen=True` empêche la réaffectation des attributs après construction. Cela ne rend pas les objets imbriqués immuables : si un champ est une liste, elle reste modifiable.
- La validation est une fonction séparée ; on pourrait aussi la placer dans `__post_init__`, mais il faut alors décider si l'objet peut exister dans un état invalide. Le module 3 discute ce compromis.
- Le prix est stocké en centimes entiers et converti en euros seulement à l'affichage, ce qui évite les erreurs d'arrondi des flottants.

## P.14 Où continuer

Vous savez maintenant écrire un script Python lisible, manipuler les types et collections de base, organiser quelques fonctions, gérer les erreurs et lire/écrire des fichiers. Le module 1 reprend ces bases dans un cadre de projet réel : `uv`, `pyproject.toml`, `uv.lock`, groupes de dépendances, scripts et build. Le module 2 ajoute le typage statique, le module 3 les dataclasses et invariants, le module 4 Pydantic pour les frontières, puis les modules suivants traitent les données, la structure, l'asyncio, les tests, la sécurité et la performance.

Si vous débutez, ne sautez pas le module 1 sous prétexte que « ça marche » avec un script isolé : la reproductibilité, le verrouillage des dépendances et les tests sont ce qui distingue un exemple d'un outil que quelqu'un d'autre peut maintenir. Si vous connaissez déjà un autre langage, lisez rapidement les sections sur les collections, la mutabilité, les valeurs par défaut et les exceptions : ce sont les endroits où les habitudes d'un autre langage se transposent le moins directement.

> **À retenir**
>
> - Un nom Python pointe vers une valeur typée ; l'indentation et la lisibilité font partie du langage.
> - Listes et dictionnaires sont mutables ; une copie superficielle ne copie pas les objets imbriqués.
> - Préférez des fonctions courtes, des noms explicites, des erreurs typées et des valeurs par défaut non mutables.
> - Validez aux frontières, écrivez des tests pour les cas limites et laissez remonter les erreurs que vous ne savez pas traiter.
> - Un projet réel commence par un environnement isolé et un fichier de dépendances verrouillé : voir module 1.

# Module 1 — Projet Python moderne et uv

> **Objectifs**
>
> - Créer un projet Python reproductible avec `pyproject.toml`, un environnement virtuel et un fichier de verrouillage.
> - Utiliser `uv` au quotidien : `init`, `add`, `remove`, `sync`, `lock`, `run`, `build`, groupes de dépendances et outils.
> - Structurer un dépôt avec le layout `src/`, des modules clairs et des points d'entrée déclarés.
> - Configurer ruff, mypy/pyright, pre-commit et une CI qui exécute les mêmes commandes que le poste de développement.
> - Réaliser le TP 1 : initialiser un projet uv et une CLI minimale typée.

**Durée** : 4 h · **Prérequis** : Python de base, terminal, Git · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir ouvrir un terminal, se déplacer avec `cd`, créer un dossier et lancer une commande ; connaître la notion de variable d'environnement et de fichier caché ; avoir déjà écrit un petit script Python (fonction, `import`, `if __name__ == "__main__"`) et savoir ce qu'est un dépôt Git. Aucune connaissance préalable d'`uv` n'est nécessaire.

Avant de manipuler des commandes, fixez ces mots :

- **Dépendance directe / transitive** : une dépendance directe est un paquet que votre code importe ou déclare (`pydantic`) ; une transitive est un paquet dont dépend une dépendance directe (`pydantic-core`, `annotated-types`). Vous ne les écrivez pas dans `pyproject.toml`, mais elles atterrissent quand même dans l'environnement.
- **Résolution** : phase qui part des contraintes (`pydantic>=2.8,<3`) et choisit une version précise pour chaque paquet direct et transitif. Si deux contraintes sont incompatibles, la résolution échoue **avant** d'installer quoi que ce soit.
- **Lockfile** (`uv.lock`) : résultat figé de la résolution, avec versions exactes, provenance, hashes et marqueurs de plateforme. Il permet à deux machines et à la CI d'installer le même graphe.
- **Wheel / sdist** : une wheel (`*.whl`) est une archive précompilée prête à installer ; un sdist (`*.tar.gz`) contient les sources et exige un backend de build pour produire une wheel. Une wheel n'existe pas pour toutes les plateformes.
- **Environnement virtuel** (`.venv`) : un dossier contenant un interpréteur lié et ses paquets isolés. Il ne décrit pas les dépendances : il les contient après synchronisation.
- **Layout `src/`** : placer le paquet dans `src/<nom_paquet>/` plutôt qu'à la racine. Cela évite que le dossier courant masque le paquet installé et force une installation correcte pour les tests.
- **Point d'entrée** : déclaration `[project.scripts]` qui crée une commande exécutable appelant une fonction Python, par exemple `task-cli = "task_cli.cli:main"`.
- **CI** : serveur qui rejoue dans un environnement neuf l'installation, le lint, le typage, les tests et le build à chaque modification.

**Analogie** : `pyproject.toml` est la recette et la liste des ingrédients avec leurs tolérances ; `uv.lock` est le ticket de livraison figé avec les lots exacts et leurs empreintes ; `.venv` est la cuisine préparée à partir de ce ticket ; `uv run` est le fait de cuisiner et servir dans cette cuisine précise.

```text
pyproject.toml          uv.lock
(contraintes)  ──résolution──▶  (versions + hashes)
      │                              │
      └────────── uv sync ───────────┘
                     │
                     ▼
                  .venv  ──uv run──▶  python / pytest / task-cli
```

Un **environnement virtuel** isole les dépendances d'un projet de celles du système et des autres projets. Sans lui, deux applications qui exigent des versions incompatibles de la même bibliothèque finissent par casser l'une ou l'autre, et `pip install` global modifie un interpréteur que d'autres outils utilisent. Un environnement virtuel n'est pas un fichier de dépendances : il contient les paquets installés, tandis que le projet doit déclarer ce qu'il attend dans un fichier versionné.

Le **projet** Python moderne est décrit par `pyproject.toml` : nom, version, version de Python requise, dépendances, points d'entrée, configuration des outils et backend de build. Le **fichier de verrouillage** (`uv.lock` avec uv) enregistre les versions exactes résolues de toutes les dépendances directes et transitives. Cette séparation est essentielle : `pyproject.toml` exprime les contraintes et l'intention, `uv.lock` garantit que deux machines (et la CI) installent exactement les mêmes versions. Un build reproductible combine les deux, un cache ou un index contrôlé, et des versions de Python maîtrisées.

`uv` est un gestionnaire de projets, d'environnements, de dépendances, d'outils et de versions de Python, écrit en Rust. Il remplace confortablement une combinaison `pip` + `venv` + `pip-tools` + `pyenv` + `twine` pour la plupart des flux, tout en restant compatible avec les standards Python (`pyproject.toml`, index PyPI, wheels, sdist, PEP 517/518). Le gain n'est pas seulement la vitesse : c'est un **workflow unique** du poste de développement à la CI, avec un seul fichier de vérité et des commandes déterministes.

## 1.1 Le workflow uv de base

Créer un projet applicatif :

```bash
uv init --app --python 3.12 order-pipeline
cd order-pipeline
uv add pydantic pandas pyarrow
uv add --dev pytest ruff pyright
uv run python -m order_pipeline
uv run pytest
uv lock --check
uv build
```

`uv init --app` crée un projet avec `pyproject.toml`, `README.md`, un module ou un layout `src/`, un `.python-version` et, selon la configuration, un dépôt Git. `uv add` résout et ajoute les dépendances, met à jour `pyproject.toml` et `uv.lock`, puis synchronise l'environnement. `uv add --dev` place les outils de développement dans le groupe `dev` (par défaut avec les versions récentes) ; `uv remove` retire une dépendance et met à jour le lock. `uv sync` recrée l'environnement à partir du lock ; `uv run` exécute une commande dans l'environnement du projet en synchronisant si nécessaire. `uv build` produit une wheel et une archive source dans `dist/`.

**Lecture pas à pas des commandes.** Chaque ligne modifie un état précis ; après chacune, sachez quoi vérifier :

1. `uv init --app --python 3.12 order-pipeline` : crée le dossier et les fichiers de base. Attendu : `pyproject.toml`, `README.md`, `src/order_pipeline/__init__.py`, `.python-version`. Piège : le nom du projet avec tirets devient `order_pipeline` (underscores) pour le module Python.
2. `cd order-pipeline` : toutes les commandes suivantes doivent partir de la racine du projet ; sinon `uv` peut créer un autre `.venv` ou ne pas trouver `pyproject.toml`.
3. `uv add pydantic pandas pyarrow` : ajoute les trois dépendances dans `[project].dependencies`, met à jour `uv.lock` et installe dans `.venv`. Attendu : les trois paquets apparaissent dans `uv tree` et `uv.lock` est modifié.
4. `uv add --dev pytest ruff pyright` : même mécanique, mais dans `[dependency-groups].dev`. Le piège est de confondre `--dev` (outils de développement) avec les extras (`[project.optional-dependencies]`) destinés aux utilisateurs.
5. `uv run python -m order_pipeline` : synchronise si nécessaire, puis exécute le module avec l'interpréteur du `.venv`. Si vous voyez un `ModuleNotFoundError`, vérifiez le layout `src/` et `uv sync`.
6. `uv run pytest` : lance les tests dans le même environnement. Pour ne rien modifier au lock, ajoutez `--frozen` ; pour détecter un lock désynchronisé, utilisez `--locked`.
7. `uv lock --check` : ne résout rien, vérifie seulement que `uv.lock` correspond à `pyproject.toml`. Code de sortie non nul = vous avez modifié une contrainte sans relancer `uv lock` ; corrigez avec `uv lock`.
8. `uv build` : construit `dist/*.whl` et `dist/*.tar.gz`. Attendu : des fichiers non vides dans `dist/`. Piège : un build vert ne prouve pas que le paquet installé fonctionne ; testez la wheel dans un `.venv` neuf.

**Déboguer** : commencez par `uv run python -c "import sys; print(sys.executable, sys.prefix)"` pour vérifier l'interpréteur, puis `uv tree` pour l'origine des versions, et `uv sync -v` pour voir les étapes de résolution/synchronisation. Ne corrigez jamais un échec de lock en supprimant `uv.lock` sans comprendre le conflit.

Un `pyproject.toml` typique d'application :

```toml
[project]
name = "order-pipeline"
version = "0.1.0"
description = "Pipeline de commandes robuste"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
  "pydantic>=2.8,<3",
  "pandas>=2.2,<3",
  "pyarrow>=17",
]

[project.scripts]
order-pipeline = "order_pipeline.cli:main"

[dependency-groups]
dev = [
  "pytest>=8",
  "ruff>=0.6",
  "pyright>=1.1",
]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF"]

[tool.pyright]
pythonVersion = "3.11"
typeCheckingMode = "standard"
include = ["src", "tests"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

Quelques commandes utiles à connaître :

| Commande | Rôle |
|---|---|
| `uv python install 3.12` | Installe un interpréteur Python géré par uv |
| `uv venv` | Crée un environnement virtuel dans `.venv` |
| `uv sync --frozen` | Synchronise sans modifier le lock (mode CI) |
| `uv lock --check` | Vérifie que le lock correspond au `pyproject.toml` |
| `uv run --frozen pytest` | Exécute une commande sans mettre à jour le lock |
| `uv add --group docs mkdocs` | Ajoute une dépendance dans un groupe nommé |
| `uv add --optional s3 boto3` | Ajoute une dépendance optionnelle (extra) |
| `uv tool install ruff` | Installe un outil isolé, hors du projet |
| `uv export --format requirements-txt` | Exporte un `requirements.txt` verrouillé |
| `uv cache clean` | Vide le cache en cas de corruption ou d'espace disque |

Pour les bibliothèques, utilisez `uv init --lib` et le layout `src/`. Pour un script jetable, `uv init --script` et les dépendances inline (PEP 723) permettent un fichier autonome avec un en-tête `# /// script`. Pour un monorepo, les **workspaces** uv déclarent plusieurs paquets dans un même lock : `[tool.uv.workspace] members = ["packages/*"]`, puis `uv sync --all-packages`. Les workspaces réduisent les versions divergentes mais ajoutent de la complexité : ne les adoptez que lorsque plusieurs paquets partagent réellement des dépendances et un cycle de release.

### 1.1.1 Ce que `uv sync` fait réellement et comment diagnostiquer une résolution

La résolution et la synchronisation sont deux phases distinctes qu'il faut savoir séparer mentalement. La **résolution** part des contraintes de `pyproject.toml`, interroge les métadonnées de l'index, choisit une version pour chaque paquet direct et transitif, puis écrit le résultat dans `uv.lock`. Si deux contraintes sont incompatibles (par exemple `pydantic>=2.8,<3` dans votre projet et une bibliothèque qui exige `pydantic<2.7`), la résolution échoue avant toute installation avec un graphe de dépendances expliquant le conflit. La **synchronisation** lit le lock et rend `.venv` conforme : elle crée ou met à jour `pyvenv.cfg`, relie l'interpréteur de base, installe les wheels dans `site-packages` en réutilisant le cache (souvent par lien physique ou reflink) et retire les paquets qui ne sont plus dans le lock.

Le lock enregistre la source, les hashes des archives et des wheels, et des marqueurs (`sys_platform`, version de Python) qui donnent le même graphe sur Linux, macOS et Windows ; il peut donc contenir plusieurs entrées pour un même paquet. `uv sync --locked` échoue si le lock n'est pas cohérent avec `pyproject.toml`, `--frozen` l'utilise tel quel sans le vérifier et `uv run` synchronise implicitement par défaut. En CI, `--locked` détecte un `pyproject.toml` modifié sans `uv lock` au lieu de le corriger silencieusement ; `--no-sync` est réservé à un environnement déjà synchronisé.

Pour diagnostiquer, affichez l'arbre effectif avec `uv tree`, vérifiez la cohérence avec `uv lock --check`, puis exécutez une commande sans resynchroniser pour confirmer l'environnement courant.

```bash
uv tree
uv lock --check
uv sync --locked --no-dev
uv run --no-sync python -c "import sys, pydantic; print(sys.prefix, pydantic.__version__)"
uv cache dir
```

Sous `uv run`, `sys.prefix` pointe vers le `.venv` du projet et `sys.base_prefix` vers l'interpréteur qui a servi à le créer ; hors environnement virtuel, les deux valeurs sont égales. Ce détail permet de distinguer un vrai problème de dépendance d'un simple lancement avec le mauvais interpréteur, cause fréquente de « ça marche dans mon terminal mais pas dans le job CI ». Le script suivant montre les trois informations à relever avant tout diagnostic : interpréteur, préfixes et chemins `site-packages` effectivement utilisés.

```python
import sys
from pathlib import Path

print(f"executable={Path(sys.executable).name}")
print(f"prefix={Path(sys.prefix).name}")
print(f"base_prefix={Path(sys.base_prefix).name}")
print(f"venv_actif={sys.prefix != sys.base_prefix}")
print(f"site_packages={[p for p in sys.path if 'site-packages' in p or 'dist-packages' in p][:2]}")
```

## 1.2 Dépendances, versions et reproductibilité

Déclarez des bornes raisonnables (`pydantic>=2.8,<3`) plutôt que des versions exactes dans `pyproject.toml`, et laissez le lock fixer les versions exactes. Pour une application déployée, le lock est la référence ; pour une bibliothèque publiée, des bornes larges mais testées évitent de bloquer les utilisateurs. Les extras (`[project.optional-dependencies]`) séparent les fonctionnalités optionnelles (par exemple `s3`, `dev`, `docs`), tandis que les groupes de dépendances (`[dependency-groups]`) sont destinés au développement et ne sont pas installés par les utilisateurs de la bibliothèque.

Attention aux pièges classiques : installer un paquet avec `pip` dans le `.venv` géré par uv sans mettre à jour le lock ; modifier `pyproject.toml` à la main puis oublier `uv lock` ; committer `.venv/` ; utiliser `--no-sync` en CI et tester avec des versions différentes ; dépendre d'un index privé sans le déclarer dans `[[tool.uv.index]]` ; ou accepter une dépendance transitives sans licence compatible. Vérifiez les licences et les vulnérabilités dans la CI, et épinglez les versions de Python dans `.python-version` et dans la CI.

Pour la CI, une séquence robuste :

```bash
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
uv build
```

En Docker, copiez d'abord `pyproject.toml` et `uv.lock`, installez uv, exécutez `uv sync --frozen --no-install-project`, copiez le code, puis `uv sync --frozen`. Cette séparation exploite le cache de couches et garantit que les dépendances ne changent pas entre deux builds. Adaptez les options (`--no-group dev`, `--no-editable`, utilisateur non root, image distroless ou slim) à votre base et vérifiez que l'image ne contient ni secrets ni outils de développement inutiles.

### 1.2.1 Pourquoi les wheels et les hashes rendent le build reproductible

Un lock reproductible ne fixe pas seulement des numéros de version : il fixe aussi la provenance et l'intégrité des artefacts. Une **wheel** (`*.whl`) est une archive précompilée dont le nom encode l'implémentation Python, la version, l'ABI et la plateforme (`cp312-cp312-manylinux_2_17_x86_64`) ; son installation est rapide et ne nécessite pas de compilateur. Un **sdist** (`*.tar.gz`) contient les sources ; s'il n'existe pas de wheel compatible, uv le télécharge puis tente un build local, ce qui exige un compilateur, des en-têtes système et peut échouer ou produire un binaire différent selon la machine. C'est pour cette raison qu'un pipeline qui fonctionne sur un poste avec gcc peut échouer dans une image Docker minimale : le problème n'est pas Python mais l'absence de wheel pour la plateforme cible.

Les hashes détectent une archive modifiée ou une réponse d'index inattendue ; ils ne garantissent ni l'absence de vulnérabilité, ni la qualité du paquet. Déclarez un index de confiance explicite et ne mélangez pas les sources sans règles de priorité claires. En cas de cache suspect, comparez `uv cache dir`, videz le cache concerné et relancez `uv sync --locked` ; ne désactivez pas le lock pour « que ça passe ».

## 1.3 Outillage intégré et conventions de dépôt

Un dépôt sain contient au minimum : `pyproject.toml`, `uv.lock`, `.python-version`, `README.md`, un `.gitignore` excluant `.venv/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `dist/` et les secrets locaux ; un dossier `src/<paquet>/` ; un dossier `tests/` ; un fichier de configuration de pré-commit ou des hooks CI. Les noms de paquets sont en `snake_case`, les modules aussi ; les classes en `PascalCase`, les fonctions et variables en `snake_case`, les constantes en `MAJ_CASE`. Évitez les modules fourre-tout (`utils.py`), les imports circulaires et les effets de bord à l'import.

**ruff** remplace flake8, isort, pyupgrade et une partie de pylint : lint rapide et formatage cohérent. **pyright** (ou mypy) vérifie les types ; commencez en mode standard sur `src/`, puis durcissez les modules critiques avec `strict`. **pre-commit** exécute lint, format, vérification de secrets et tests rapides avant chaque commit ; en CI, exécutez les mêmes outils pour ne pas dépendre de la discipline locale. **pytest** reste le standard de test, mais `unittest` de la bibliothèque suffit pour des scripts sans dépendance.

Un point d'entrée déclaré dans `[project.scripts]` permet d'installer une commande (`order-pipeline`) qui appelle une fonction `main()`. La fonction `main()` doit être mince : parser les arguments, charger la configuration, appeler la logique métier, gérer les erreurs et retourner un code de sortie. Le module `cli.py` ne contient pas la logique de calcul ; il l'orchestre. Cette séparation facilite les tests et permet de réutiliser le pipeline depuis une API, un job ou un notebook.

### 1.3.1 Ce que fait l'interpréteur au moment d'un import

Un `import` n'ouvre pas le fichier à chaque fois : Python cherche d'abord le nom dans `sys.modules`, un cache de modules déjà chargés. S'il n'y est pas, il parcourt `sys.meta_path` (dont le `PathFinder` standard), inspecte `sys.path` dans l'ordre, puis exécute le module une seule fois et l'inscrit dans `sys.modules`. C'est pour cela qu'un module qui lit une variable d'environnement ou ouvre une connexion au niveau supérieur ne le fait qu'une fois par processus, et que modifier un fichier pendant l'exécution ne change pas l'objet déjà importé sans `importlib.reload`. En contrepartie, un import circulaire ou un effet de bord à l'import crée des états partiels difficiles à reproduire en test. Le layout `src/` protège aussi de la collision entre le dossier courant et le paquet installé : sans lui, `python` peut importer un dossier local homonyme au lieu de la distribution. Les fichiers `__pycache__/*.pyc` contiennent du bytecode indexé par version de Python et invalidé selon la date et la taille de la source ; ne les versionnez pas et ne les copiez pas entre environnements.

Le script suivant matérialise le cache `sys.modules` : après modification du fichier sur disque, un nouvel `import` renvoie le même objet, et seul un `reload` relit la source. Il montre aussi l'origine résolue par l'importeur, information précieuse quand un paquet installé masque un module local.

```python
import importlib
import importlib.util
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    pkg = root / "demo_pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("VERSION = 'v1'\n", encoding="utf-8")
    (pkg / "mod.py").write_text("VALUE = 1\n", encoding="utf-8")
    sys.path.insert(0, str(root))
    try:
        first = importlib.import_module("demo_pkg.mod")
        spec = importlib.util.find_spec("demo_pkg.mod")
        assert spec is not None and spec.origin is not None
        origin = Path(spec.origin).relative_to(root).as_posix()
        (pkg / "mod.py").write_text("VALUE = 2\n", encoding="utf-8")
        cached = importlib.import_module("demo_pkg.mod")
        valeur_cachee = cached.VALUE
        reloaded = importlib.reload(cached)
        print(f"origine={origin} meme_objet={first is cached}")
        print(f"valeur_cachee={valeur_cachee} apres_reload={reloaded.VALUE}")
    finally:
        sys.path.remove(str(root))
        sys.modules.pop("demo_pkg.mod", None)
        sys.modules.pop("demo_pkg", None)
```

En cas de conflit d'import, `python -c "import module; print(module.__file__)"` et `sys.path` disent immédiatement quel fichier est chargé ; un paquet installé en mode éditable pointe vers `src/` via un fichier `.pth` ou un finder PEP 660, donc après ajout d'un nouveau module il faut parfois relancer l'outil ou invalider les caches.

### 1.3.2 Du build backend à la wheel : vérifier l'artefact réel

`uv build` ne compile pas votre code Python en binaire : il crée un environnement de build isolé, installe le backend déclaré dans `[build-system]` (par exemple `hatchling`), puis lui demande de produire une **wheel** et un **sdist**. La wheel est une archive ZIP contenant les modules du paquet, les métadonnées `*.dist-info/METADATA`, les dépendances, le `RECORD` avec les hashes et les points d'entrée générés depuis `[project.scripts]`. Le sdist contient les sources et doit pouvoir être reconstruit dans un environnement propre ; c'est lui qui vérifie que les fichiers non Python (templates, SQL, données) sont bien déclarés dans le paquet. Un backend qui n'inclut pas un dossier de données produit une wheel qui passe les tests depuis le dépôt mais échoue une fois installée : testez toujours `uv build` puis `uv pip install dist/*.whl` dans un `.venv` neuf.

Les métadonnées de version et de compatibilité comptent autant que le code. `requires-python = ">=3.11"` empêche `uv sync` d'installer le projet sur Python 3.10 ; une dépendance qui n'a pas de wheel pour la plateforme cible déclenche un build source, source d'échecs en CI. `version` doit être statique ou dérivée d'un fichier unique avec le plugin de version du backend, jamais recopiée à la main dans plusieurs fichiers. Pour un monorepo, chaque paquet du workspace produit sa propre wheel et ses versions doivent rester cohérentes. Enfin, vérifiez le contenu de l'artefact (`unzip -l dist/*.whl`) avant publication : un fichier `*.pyc`, un `.env` ou un secret embarqué dans le paquet ne se répare pas après publication, il faut révoquer le secret et publier une nouvelle version.

> **Erreur de débutant** : lancer `pip install` directement dans le `.venv` au lieu de déclarer la dépendance avec `uv add`, supprimer `uv.lock` dès qu'une résolution échoue, ou committer `.venv/`. Le lockfile est un résultat à relire, pas un fichier à éditer à la main ; un conflit se règle en comprenant les contraintes et en relançant `uv lock`.

> **En production / DevOps** : la CI installe avec `uv sync --frozen` (ou `--locked`), vérifie `uv lock --check`, met en cache le répertoire uv avec une clé qui inclut `uv.lock`, puis construit la wheel une seule fois avant de la promouvoir. Les commandes locales et la CI doivent être identiques ; ne mettez aucun secret dans `pyproject.toml`, les tests ou les caches.

> **À savoir expliquer** : ce que décrivent respectivement `pyproject.toml`, `uv.lock` et `.venv`, pourquoi `uv lock --check` échoue après une modification de contrainte, et pourquoi il faut tester la wheel dans un environnement neuf plutôt que de se contenter d'un build vert.

## 1.4 TP 1 — Initialiser un projet uv et une CLI minimale

**Objectif** : créer un projet `task-cli`, ajouter une commande, comprendre le lock et exécuter un premier script typé.

**Étape 1 — commandes** :

```bash
uv init --app --python 3.12 task-cli
cd task-cli
uv add --dev ruff pyright pytest
uv lock --check
uv run python -c "import sys; print(sys.version)"
```

**Étape 2 — configuration** : ajoutez dans `pyproject.toml` un script `task-cli = "task_cli.cli:main"`, activez ruff et pyright, puis créez `src/task_cli/__init__.py` et `src/task_cli/cli.py`.

**Étape 3 — script minimal** : le code suivant crée une tâche immuable, la sérialise en JSON et illustre le parsing d'arguments. Dans un vrai projet, `main()` lit `sys.argv` ; ici, une démo par défaut s'exécute si aucun argument n'est fourni.

```python
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from typing import Sequence


@dataclass(frozen=True, slots=True)
class Task:
    title: str
    priority: int = 2
    done: bool = False


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="task-cli")
    parser.add_argument("title", help="Titre de la tâche")
    parser.add_argument("--priority", type=int, choices=[1, 2, 3], default=2)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    task = Task(title=args.title.strip(), priority=args.priority)
    if not task.title:
        raise SystemExit("Le titre ne peut pas être vide")
    print(json.dumps(asdict(task), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import sys

    cli_args = sys.argv[1:] or ["relire le code", "--priority", "1"]
    raise SystemExit(main(cli_args))
```

**Étape 4 — vérifications** :

```bash
uv run python src/task_cli/cli.py
uv run python src/task_cli/cli.py "ecrire les tests" --priority 3
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run task-cli "verifier le lock" --priority 2
```

**Ce que chaque étape cherche à démontrer et ce qu'il faut observer** :

- **Étape 1** : montre qu'`uv` gère à la fois le projet, l'environnement et le lock. Observez les fichiers créés (`pyproject.toml`, `src/task_cli/`, `uv.lock` après le premier `add`) et le code de sortie de `uv lock --check`. Si `uv lock --check` échoue juste après `uv init`, lisez le message : il indique généralement qu'il faut lancer `uv lock` une première fois.
- **Étape 2** : relie le nom de commande `task-cli` au module `task_cli.cli` et à la fonction `main`. Observez que le paquet et le nom de commande diffèrent (`underscore` vs tiret) : c'est normal. Testez `uv run task-cli --help` avant de tester le code : si la commande n'existe pas, le problème est dans `[project.scripts]` ou dans le réinstallé (`uv sync`).
- **Étape 3** : lit le code de haut en bas comme trois responsabilités séparées. `Task` décrit la donnée et reste immuable ; `build_parser()` décrit uniquement les arguments et les valeurs acceptées ; `main()` orchestre parsing → construction → validation métier → sérialisation JSON → code de sortie. Le `if __name__ == "__main__"` permet d'exécuter le script directement tout en important `main` depuis un test sans effet de bord. Piège : `title.strip()` n'est fait que dans `main`, donc `Task` pourrait contenir une chaîne vide si on l'instancie autrement ; c'est acceptable pour un exercice, mais en TP 3 l'invariant ira dans `__post_init__`.
- **Étape 4** : observez d'abord la sortie JSON, puis les outils. `uv run ruff check .` cherche des problèmes de style/qualité ; `uv run ruff format --check .` vérifie le formatage sans modifier ; `uv run pyright` vérifie les types ; `uv run task-cli ...` vérifie le point d'entrée installé. Un résultat différent entre `python src/task_cli/cli.py` et `uv run task-cli` signale souvent un problème d'import ou d'installation, pas un bug de logique.

**Résultat attendu** : `{"title": "relire le code", "priority": 1, "done": false}`, puis `{"title": "ecrire les tests", "priority": 3, "done": false}`. Vérifiez que `uv.lock` existe, que `.venv/` n'est pas versionné et que `uv lock --check` retourne 0. Si `uv run task-cli` échoue, vérifiez que `[project.scripts]` pointe vers le bon module et que le paquet est bien installé en mode éditable (`uv sync`).

### Dépannage

- **`No module named task_cli`** : le layout `src/` exige que le projet soit installé ou que `PYTHONPATH=src` soit défini ; `uv sync` et le backend de build s'en chargent.
- **Le lock change à chaque `uv run`** : une dépendance n'est pas déclarée ou une contrainte est trop large ; lancez `uv lock` puis `uv lock --check` en CI.
- **Version de Python différente** : vérifiez `.python-version`, `requires-python` et la version utilisée par la CI ; `uv python pin 3.12` met à jour le fichier.

## 1.5 Quiz

1. Quelle différence entre `pyproject.toml` et `uv.lock` ?
2. Pourquoi `uv sync --frozen` est-il préférable en CI ?
3. À quoi servent les groupes de dépendances par rapport aux extras ?
4. Pourquoi éviter `pip install` dans un projet géré par uv ?
5. Que doit contenir une fonction `main()` de CLI et que ne doit-elle pas contenir ?

> **À retenir**
> Un projet Python moderne est **déclaré** (`pyproject.toml`), **verrouillé** (`uv.lock`), **isolé** (`.venv`) et **outillé** (ruff, typage, tests, CI). `uv` rend ces étapes rapides et cohérentes ; la discipline consiste à ne jamais contourner le lock ni mélanger les environnements.

# Module 2 — Typage statique et contrats

> **Objectifs**
>
> - Utiliser les annotations modernes sans les confondre avec une validation à l'exécution.
> - Choisir entre types intégrés, `Literal`, `NewType`, `Annotated`, génériques, `Protocol` et `TypedDict`.
> - Écrire des contrats lisibles aux frontières et faire progresser un projet vers un typage strict.
> - Configurer mypy ou pyright, interpréter les erreurs et limiter les échappatoires (`Any`, `cast`, `# type: ignore`).
> - Réaliser le TP 2 : modéliser des commandes avec des types et des protocoles, puis vérifier le contrat à l'exécution.

**Durée** : 4 h · **Prérequis** : module 1, classes et fonctions Python · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 1 complété ; savoir définir une classe, une fonction avec paramètres nommés et valeurs par défaut, importer un module, et lire une trace d'exécution (`TypeError`, `AttributeError`, `KeyError`). Vous devez aussi avoir déjà écrit un test simple ou au moins une vérification `assert` ; le module ne suppose pas que vous maîtrisez mypy ou pyright.

Le vocabulaire minimal à distinguer :

- **Annotation** : écriture `x: int` ou `-> bool` attachée à une variable, un paramètre ou un retour. C'est une métadonnée décrivant l'intention ; Python ne l'utilise pas pour refuser une valeur à l'exécution.
- **Vérificateur statique** : outil (mypy, pyright) qui analyse le code sans l'exécuter et signale les incompatibilités de types. Il peut se tromper sur du code dynamique, d'où les échappatoires contrôlées.
- **Inférence** : déduction automatique d'un type à partir de la valeur ou du flux (`x = 3` → `int`). Le vérificateur infère aussi après un test (`if x is not None`).
- **Rétrécissement** (*narrowing*) : dans une branche, un type union devient plus précis après un test compris par l'outil (`isinstance`, `is not None`, `== "paid"` avec un littéral).
- **Générique / `TypeVar`** : code paramétré par un type, qui préserve la relation entre entrée et sortie (`first(list[int]) -> int`).
- **Protocole** : contrat structurel ; un objet est compatible s'il expose les méthodes attendues, sans hériter d'une classe commune. C'est le « duck typing » rendu vérifiable.
- **Type riche / type fantôme** : type qui porte une intention métier (`OrderId`, `Status`) sans coût runtime. `NewType` est statique ; `Annotated` ajoute des métadonnées ; `Literal` limite les valeurs ; `TypedDict` décrit un dictionnaire à clés fixes.
- **`Any` / `object`** : `Any` désactive la vérification et se propage ; `object` est sûr mais oblige à tester avant d'utiliser. **`cast` / `# type: ignore`** sont des affirmations au vérificateur, pas des contrôles.

**Analogie** : l'annotation est l'étiquette sur un colis (« fragile », « liquide »), le vérificateur est le contrôleur qui compare les étiquettes le long du trajet, et le test runtime est l'ouverture du colis pour vérifier qu'il contient vraiment ce qui est annoncé. Une étiquette juste ne remplace ni un emballage correct ni un contrôle à la réception.

```text
source Python ──▶ mypy / pyright ──▶ erreurs de types avant exécution
      │
      └──▶ exécution réelle : types concrets, valeurs, invariants
JSON / env / API ──▶ données non fiables (Any ou object)
                         │ validation runtime (Pydantic ou parseur)
                         ▼
                  types riches internes (OrderId, Status, Order)
```

Un **contrat** est l'ensemble des promesses d'une fonction ou d'un objet : types acceptés, types retournés, invariants, erreurs possibles et effets de bord. Les annotations couvrent une partie du contrat ; les tests, les validateurs et la documentation couvrent le reste. Le but n'est pas de « plaire au vérificateur » avec des `cast` partout, mais de rendre explicites les hypothèses pour que le compilateur, l'IDE et le relecteur puissent les vérifier.

## 2.1 Annotations essentielles et types riches

Depuis Python 3.9/3.10, on écrit `list[int]`, `dict[str, float]`, `tuple[int, str]` et `X | None` (union) directement. Ajoutez `from __future__ import annotations` pour que les annotations soient évaluées plus tardivement (références circulaires, performances d'import) ; c'est courant dans les projets 3.10+, mais vérifiez la compatibilité avec les bibliothèques qui introspectent les annotations à l'exécution (Pydantic, FastAPI, attrs, etc.).

```python
from __future__ import annotations

from typing import Annotated, Final, Literal, NewType, TypedDict

OrderId = NewType("OrderId", str)
Cents = Annotated[int, "montant en centimes, positif"]
Status = Literal["pending", "paid", "cancelled"]
MAX_ITEMS: Final = 100


class OrderRow(TypedDict):
    id: OrderId
    amount_cents: Cents
    status: Status


def parse_status(raw: str) -> Status:
    if raw in ("pending", "paid", "cancelled"):
        return raw  # type: ignore[return-value] si le vérificateur ne rétrécit pas
    raise ValueError(f"statut inconnu: {raw!r}")
```

- **`Literal`** restreint les valeurs possibles ; très utile pour les statuts, modes, noms de colonnes. Le vérificateur contrôle les affectations, mais `str` ne devient pas `Literal` automatiquement : il faut valider à l'exécution.
- **`NewType`** crée un type distinct au niveau statique (`OrderId` n'est pas n'importe quel `str`) sans coût à l'exécution. Parfait pour éviter d'échanger un identifiant et un nom de client.
- **`Annotated`** attache une métadonnée (unité, contrainte, documentation) ; Pydantic et d'autres outils l'exploitent pour la validation.
- **`TypedDict`** décrit un dictionnaire à clés fixes et types connus, utile pour les lignes JSON/CSV ou les dictionnaires de configuration.
- **`Final`** indique qu'une variable ou un attribut ne doit pas être réassigné ; le vérificateur le contrôle.

Pour les structures de données, distinguez `tuple[int, str]` (hétérogène, longueur fixe), `tuple[int, ...]` (homogène), `list[int]` (mutable) et `Sequence[int]` (interface de lecture). Préférez `Sequence`, `Iterable`, `Mapping` dans les paramètres quand vous ne modifiez pas la collection : l'appelant peut passer une liste, un tuple ou une vue, et le contrat exprime mieux l'intention.

**Lecture pas à pas du premier bloc.** Lisez chaque ligne en vous demandant « quel contrat est déclaré ? » :

1. `OrderId = NewType("OrderId", str)` : crée un type distinct pour le vérificateur, mais à l'exécution `OrderId("x")` est juste `"x"`. Il empêche par exemple de passer un nom de client à la place d'un identifiant, pas de passer un identifiant vide.
2. `Cents = Annotated[int, "montant en centimes, positif"]` : le type sous-jacent reste `int`. La chaîne est une métadonnée ; elle n'est pas vérifiée par Python. Un outil comme Pydantic peut la lire, ou un commentaire/contrainte externe peut s'y appuyer.
3. `Status = Literal["pending", "paid", "cancelled"]` : seules ces trois valeurs sont permises au niveau du type. Attention : une variable `raw: str` ne devient pas `Status` automatiquement ; il faut la valider puis retourner une valeur reconnue.
4. `MAX_ITEMS: Final = 100` : `Final` exprime l'absence de réassignation, pas l'absence de mutation d'un objet. Pour une constante vraie, utilisez un type immuable et ne l'exposez pas comme état modifiable.
5. `class OrderRow(TypedDict)` : décrit la forme d'un `dict` destiné au code interne. Ce n'est pas une classe instanciable avec validation ; un dictionnaire incomplet peut exister à l'exécution.
6. `def parse_status(raw: str) -> Status:` : le retour annoncé est plus précis que le paramètre. Le `raise` couvre le cas non valide, ce qui rend le contrat total aux yeux de l'appelant. Le `# type: ignore[return-value]` n'est acceptable que si le vérificateur ne sait pas utiliser le test d'appartenance pour rétrécir ; si vous pouvez écrire une série de `if raw == "pending": return "pending"`, préférez-le, car le code n'a alors besoin d'aucune échappatoire.

### 2.1.1 Ce que le vérificateur déduit vraiment, et ce qui échappe aux annotations

Le vérificateur propage les types à partir des annotations et des opérations qu'il comprend. Le **rétrécissement** (*narrowing*) intervient après `if value is not None:`, `if isinstance(raw, str):` ou un `match` sur un littéral : dans la branche vraie le type est restreint, dans la branche fausse il sort de l'union. Un test sur le contenu (`if raw:`) ne change pas le type statique d'un `str`, seulement sa vérité à l'exécution. Un `dict[str, int]` reste typé `int` à l'accès même après `if key in mapping:` : `mapping[key]` peut toujours lever `KeyError`, et `mapping.get(key)` renvoie `int | None`. Le typage ne remplace donc jamais la validation de présence et de valeur.

Une valeur `Any` désactive localement la vérification dans les deux sens : elle est compatible avec tous les types à l'entrée comme à la sortie. Une fonction qui retourne `Any` (par exemple après `json.loads`) contamine toutes les variables qu'elle alimente ; les erreurs réapparaissent alors à l'exécution, loin de la frontière. À l'inverse, `object` est le type le plus large mais sûr : on ne peut presque rien faire dessus sans `isinstance` ou un protocole, ce qui force le rétrécissement. Quand vous hésitez entre `Any` et `object` pour une entrée inconnue, choisissez `object` puis validez explicitement ; vous transformerez une erreur silencieuse en erreur localisée. Pour inspecter ce que le vérificateur croit savoir, mypy et pyright reconnaissent `reveal_type(x)` (qui n'est pas exécutable tel quel) et `typing_extensions.assert_type` sert d'assertion statique dans les tests de typage.

Les annotations restent des métadonnées à l'exécution : sans `from __future__ import annotations`, elles sont évaluées à la définition ; avec l'import futur, elles deviennent des chaînes et `typing.get_type_hints` résout les noms à la demande. C'est ce mécanisme qui permet les références circulaires et que Pydantic utilise pour reconstruire les types lors de la validation. Le script ci-dessous montre les deux visages : des annotations résolues par `get_type_hints`, et une fonction annotée `int` qui accepte pourtant une chaîne au runtime.

```python
from __future__ import annotations

from typing import Literal, get_type_hints

Status = Literal["pending", "paid"]


def double(x: int) -> int:
    return x * 2


def parse_status(raw: str) -> Status:
    if raw in ("pending", "paid"):
        return raw  # type: ignore[return-value]
    raise ValueError(f"statut inconnu: {raw!r}")


print(f"annotations_brutes={double.__annotations__}")
print(f"annotations_resolues={get_type_hints(double)}")
print(f"sans_controle_runtime={double('3')!r}")
print(f"statut={parse_status('paid')}")
```

### 2.1.2 NewType et TypedDict : des contrats statiques sans validation runtime

Deux types riches donnent une fausse impression de sécurité s'ils sont mal compris. `NewType("OrderId", str)` ne crée pas une classe ni un validateur : à l'exécution, `OrderId(x)` renvoie `x` tel quel, et `OrderId` est une fonction d'identité avec des métadonnées. Le gain est purement statique : mypy refusera de passer un `str` quelconque là où un `OrderId` est attendu, mais le constructeur n'interdit ni chaîne vide ni format invalide. Placez donc la validation dans une vraie fabrique (`parse_order_id(raw: str) -> OrderId`) qui vérifie le format puis retourne `NewType` ; sinon la garantie s'arrête au premier `cast` ou import non typé.

`TypedDict` n'est pas une classe validante non plus : à l'exécution, une valeur annotée `OrderRow` reste un `dict` ordinaire. Un dictionnaire sans la clé obligatoire se construit sans erreur ; l'oubli se manifeste plus tard par un `KeyError`. Ses métadonnées `__required_keys__` et `__total__` servent surtout aux outils et aux générateurs de schéma. Pour des données venant d'un fichier ou d'une API, validez la présence et le type des clés explicitement, ou passez par Pydantic ; gardez `TypedDict` pour décrire un dictionnaire construit et maîtrisé à l'intérieur du programme.

```python
from typing import NewType, TypedDict

OrderId = NewType("OrderId", str)


class OrderRow(TypedDict):
    id: str
    amount_cents: int


raw = "o-1"
order_id = OrderId(raw)
incomplete: OrderRow = {"id": "o-1"}  # le vérificateur signale la clé manquante
print(f"identite_runtime={order_id is raw} type={type(order_id).__name__}")
print(f"cles_obligatoires={sorted(OrderRow.__required_keys__)}")
print(f"cle_absente_runtime={'amount_cents' in incomplete}")
```

## 2.2 Génériques, protocoles et fonctions surchargées

Un **générique** factorise un code sur des types tout en conservant l'information : `def first(items: Sequence[T]) -> T`. Un **`TypeVar`** déclare le type variable ; avec `from __future__ import annotations`, il peut être utilisé dans les annotations. Un **`Protocol`** définit un type structurel : tout objet qui possède les méthodes/attributs requis est compatible, sans héritage explicite. C'est idéal pour découpler la logique d'une implémentation concrète (lecteur de fichier, client HTTP, dépôt de données) et pour les tests.

```python
from __future__ import annotations

from typing import Generic, Iterable, Protocol, TypeVar

T = TypeVar("T")


class SupportsClose(Protocol):
    def close(self) -> None: ...


class Repository(Protocol[T]):
    def get(self, key: str) -> T | None: ...
    def save(self, key: str, value: T) -> None: ...


class InMemoryRepository(Generic[T]):
    def __init__(self) -> None:
        self._items: dict[str, T] = {}

    def get(self, key: str) -> T | None:
        return self._items.get(key)

    def save(self, key: str, value: T) -> None:
        self._items[key] = value


def load_all(repo: Repository[T], keys: Iterable[str]) -> list[T]:
    result: list[T] = []
    for key in keys:
        value = repo.get(key)
        if value is not None:
            result.append(value)
    return result
```

`@overload` sert quand le type de retour dépend du type d'entrée (par exemple `parse(x: str) -> int` et `parse(x: bytes) -> int` ou un retour `None` selon un littéral booléen). Utilisez-le avec parcimonie : une fonction qui nécessite cinq surcharges est souvent le signe d'une API à repenser. Pour les unions, préférez un **type discriminé** (`{"kind": "card", ...}` avec `Literal`) à des unions ambiguës ; Pydantic et les `match`/`case` Python 3.10+ rendent ce style très lisible.

La **variance** explique pourquoi `list[int]` n'est pas un `list[object]` (une liste mutable peut être modifiée), alors que `Sequence[int]` est compatible avec `Sequence[object]` (lecture seule). En pratique, utilisez des types immuables ou des interfaces de lecture dans les paramètres pour éviter les erreurs subtiles ; ne marquez `TypeVar(..., covariant=True)` que lorsque vous maîtrisez le contrat.

### 2.2.1 Protocoles : structure statique, vérification runtime incomplète

Un `Protocol` décrit une interface par sa forme : un objet est compatible s'il possède les méthodes et attributs annoncés, avec des signatures compatibles. C'est du **typage structurel** ; l'implémentation n'a pas besoin d'hériter du protocole, ce qui permet d'adapter des classes existantes ou des objets de test sans les modifier. Le vérificateur contrôle les signatures et la variance des paramètres de méthode, mais Python ne le fait pas à l'exécution. Décorer un protocole avec `@runtime_checkable` autorise `isinstance` et `issubclass` (pour les protocoles sans membres de données), mais cette vérification ne contrôle que la **présence** de l'attribut : une méthode `close(self, force: bool)` satisfait un `SupportsClose.close(self)` aux yeux de `isinstance`, même si l'appel échouera ou se comportera mal. N'utilisez donc `runtime_checkable` que pour un filtrage grossier, jamais comme validation de schéma ; pour une vérification runtime complète, préférez une classe abstraite (`ABC`) ou une validation explicite des entrées. Un protocole ne s'instancie pas et ne doit pas contenir de logique ; les méthodes par défaut y sont possibles mais compliquent le contrat, préférez les placer dans une classe de base ou un helpers.

```python
from typing import Protocol, runtime_checkable


@runtime_checkable
class SupportsClose(Protocol):
    def close(self) -> None: ...


class Socket:
    def close(self) -> None:
        print("fermeture socket")


class Broken:
    def close(self, force: bool) -> None:
        print("fermeture forcee", force)


socket, broken = Socket(), Broken()
print(f"socket_compatible={isinstance(socket, SupportsClose)}")
print(f"broken_compatible_runtime={isinstance(broken, SupportsClose)}")
print(f"appel_broken={broken.close(True)}")
```

Le second `isinstance` renvoie `True` alors que la signature diffère : c'est au vérificateur statique de refuser l'affectation, pas à Python à l'exécution. Autre conséquence de la variance des callbacks : un paramètre `Callable[[Dog], None]` n'accepte pas une fonction `Callable[[Animal], None]` selon les règles de contravariance ; les vérificateurs appliquent ces règles pour éviter qu'une fonction supposant un animal précis reçoive un autre animal.

### 2.2.2 ParamSpec et TypeGuard : outils pour les décorateurs et le rétrécissement

Les génériques classiques préservent le type de retour mais pas la **signature** d'une fonction décorée : un décorateur naïf `(Callable[..., R] -> Callable[..., R])` efface les paramètres et empêche le vérificateur de détecter un mauvais argument. `ParamSpec` (Python 3.10+) capture la liste complète des paramètres positionnels et nommés, de sorte que le décorateur renvoyé conserve les noms et types d'origine ; `Concatenate` ajoute des paramètres fixes en tête. `TypeGuard[T]` (3.10+) annote une fonction booléenne qui rétrécit le type dans la branche vraie ; c'est le même mécanisme que `isinstance`, mais sans magie : la fonction doit réellement effectuer le contrôle annoncé, car à l'exécution `TypeGuard` n'existe plus et un `return True` mensonger ferait confiance au vérificateur pour un objet qui n'a pas le bon type. `TypeIs` (Python 3.13) est plus strict que `TypeGuard` car il rétrécit aussi la branche fausse et vérifie la cohérence des deux types.

```python
from typing import Callable, ParamSpec, TypeGuard, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


def traced(fn: Callable[P, R]) -> Callable[P, R]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return fn(*args, **kwargs)

    return wrapper


@traced
def add(a: int, b: int) -> int:
    return a + b


def is_str_list(items: list[object]) -> TypeGuard[list[str]]:
    return all(isinstance(item, str) for item in items)


print(f"signature_conservee={add(2, 3) is add(a=2, b=3)} resultat={add(2, 3)}")
print(f"liste_valide={is_str_list(['a', 'b'])} liste_invalide={is_str_list(['a', 1])}")
```

En pratique, les erreurs de typage les plus coûteuses se concentrent aux entrées : `Any` venant de `json.loads`, de `os.environ` ou d'un stub manquant. Annotez ces frontières avec `object` ou un type explicite, validez avec Pydantic ou une fabrique, puis laissez les types riches circuler. Les outils comme `pyright --strict` détectent aussi les génériques nus, les overrides incompatibles et les attributs covariants ; activez-les d'abord sur les modules de domaine où leur valeur est maximale.

## 2.3 Configurer et faire progresser le typage

Pour pyright, un fichier `pyrightconfig.json` ou la section `[tool.pyright]` définit `include`, `exclude`, `pythonVersion`, `typeCheckingMode` (`off`, `basic`, `standard`, `strict`), `reportMissingTypeStubs`, etc. Pour mypy, `[tool.mypy]` avec `python_version`, `strict = true`, `warn_unused_ignores`, `disallow_untyped_defs`, `plugins` éventuels. Commencez par `src/`, laissez `tests/` moins strict au début, puis augmentez progressivement. En CI, exécutez le vérificateur sur tout le dépôt et faites échouer le build sur les nouvelles erreurs ; pour une migration legacy, utilisez une liste d'exclusions temporaire et un objectif de réduction.

Politique des échappatoires : `Any` est autorisé aux frontières explicites et dans les tests de compatibilité, jamais comme solution de confort. `cast(T, value)` affirme un type au vérificateur sans vérification à l'exécution : à réserver aux endroits où une validation runtime a déjà eu lieu, avec un commentaire. `# type: ignore[...]` doit citer le code d'erreur et une raison ; `warn_unused_ignores` détecte les commentaires devenus inutiles. `TYPE_CHECKING` permet d'importer des types uniquement pour le vérificateur et d'éviter des cycles à l'exécution.

Les tests de typage existent : `pytest --mypy` (plugin), `pyright --verifytypes`, ou des fichiers `typing_extensions.assert_type` / `reveal_type`. Le plus utile reste un petit module de tests qui appelle les fonctions avec des cas valides et invalides et vérifie les erreurs attendues. Le typage statique ne remplace pas les tests d'exécution, mais il réduit fortement la classe d'erreurs « mauvais type » avant même de lancer la suite.

### 2.3.1 Faire progresser un dépôt legacy sans le bloquer

Sur un dépôt existant, activer `strict = true` partout du jour au lendemain produit des milliers d'erreurs et pousse à ajouter des `# type: ignore` en masse. Procédez par paliers mesurables : mode `basic` ou `standard` sur `src/`, nombre d'erreurs de référence publié, puis réduction module par module en commençant par les frontières et le domaine. Des règles progressives par chemin sont possibles : `[[tool.mypy.overrides]]` avec `strict = true` sur une liste de modules, ou `executionEnvironments` avec pyright. En CI, échouer sur les nouvelles erreurs ou comparer au compteur précédent empêche la régression sans grand soir.

Les exceptions doivent être traitées comme des dettes datées : un `cast(T, value)` n'est acceptable qu'après un contrôle runtime ou auprès d'une bibliothèque dont le stub est faux, avec un commentaire qui explique l'invariant ; un `# type: ignore[code]` doit nommer le code et sa raison. Activez `warn_unused_ignores` pour supprimer les exceptions devenues inutiles, et évitez les configurations globales qui excluent tout un dossier sans plan de sortie. Mesurez aussi la qualité des annotations : un dépôt dont 40 % des fonctions sont non annotées donne une fausse sensation de sécurité, car les appels à ces fonctions retombent en `Any` implicite.

> **Erreur de débutant** : croire qu'une annotation `x: int` refuse `"3"` à l'exécution, puis parsemer le code de `Any`, `cast` et `# type: ignore` pour faire taire l'outil. Une annotation est un contrat statique : les données externes (JSON, environnement, HTTP) doivent être validées par un parseur ou Pydantic, et chaque échappatoire doit être locale et justifiée par un commentaire.

> **En production / DevOps** : faites progresser le typage module par module en CI (`mypy` ou `pyright` sur les nouveaux paquets, dette legacy listée), publiez `py.typed` pour vos bibliothèques et évitez `Any` dans les signatures publiques. Les types `NewType` et `Literal` clarifient le domaine sans coût runtime, mais ne remplacent jamais la validation aux frontières.

> **À savoir expliquer** : la différence entre `Literal`, `NewType`, `Annotated`, `TypedDict` et `Protocol`, pourquoi `Any` est contagieux alors qu'`object` oblige à vérifier, et pourquoi le rétrécissement (`isinstance`, `is not None`) ne fonctionne que sur les tests compris par le vérificateur.

## 2.4 TP 2 — Contrats typés et protocoles

**Objectif** : modéliser une commande, un statut et un dépôt avec des types précis, puis vérifier le comportement à l'exécution.

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Iterable, Literal, NewType, Protocol, TypeVar

OrderId = NewType("OrderId", str)
Status = Literal["pending", "paid", "cancelled"]
T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Order:
    id: OrderId
    amount_cents: int
    status: Status

    def __post_init__(self) -> None:
        if self.amount_cents <= 0:
            raise ValueError("amount_cents doit être positif")


class Repository(Protocol[T]):
    def save(self, key: str, value: T) -> None: ...
    def get(self, key: str) -> T | None: ...


class MemoryRepository(Generic[T]):
    def __init__(self) -> None:
        self._data: dict[str, T] = {}

    def save(self, key: str, value: T) -> None:
        self._data[key] = value

    def get(self, key: str) -> T | None:
        return self._data.get(key)


def parse_status(raw: object) -> Status:
    if raw == "pending":
        return "pending"
    if raw == "paid":
        return "paid"
    if raw == "cancelled":
        return "cancelled"
    raise ValueError("status invalide")


def parse_order(raw: dict[str, object]) -> Order:
    raw_id = raw.get("id")
    raw_amount = raw.get("amount_cents")
    if not isinstance(raw_id, str) or not raw_id:
        raise ValueError("id invalide")
    if not isinstance(raw_amount, int) or isinstance(raw_amount, bool):
        raise ValueError("amount_cents invalide")
    return Order(OrderId(raw_id), raw_amount, parse_status(raw.get("status")))


def total_by_status(
    orders: Iterable[Order],
) -> dict[Status, int]:
    totals: dict[Status, int] = {"pending": 0, "paid": 0, "cancelled": 0}
    for order in orders:
        totals[order.status] += order.amount_cents
    return totals


repo: Repository[Order] = MemoryRepository[Order]()
parsed = [
    parse_order({"id": "o-1", "amount_cents": 1290, "status": "paid"}),
    parse_order({"id": "o-2", "amount_cents": 450, "status": "pending"}),
    parse_order({"id": "o-3", "amount_cents": 990, "status": "paid"}),
]
for order in parsed:
    repo.save(order.id, order)

stored = [o for o in (repo.get(o.id) for o in parsed) if o is not None]
print(f"total={sum(o.amount_cents for o in stored)}")
print("par_statut=" + str(total_by_status(stored)))
try:
    parse_order({"id": "o-4", "amount_cents": 0, "status": "paid"})
except ValueError as exc:
    print(f"erreur_attendue={exc}")
```

**Lecture pas à pas du TP et ce qu'il faut observer** :

- **Types et modèle** : `OrderId`, `Status` et `Order` séparent l'identité, l'énumération de statuts et l'invariant métier (`amount_cents > 0`) dans `__post_init__`. Remarquez que `Order` est gelé : une modification passe par `replace`, ce que le TP 3 approfondit.
- **Dépôt générique** : `Repository(Protocol[T])` dit seulement « il existe `save` et `get` ». `MemoryRepository(Generic[T])` ne l'hérite pas ; il est compatible par sa forme. `repo: Repository[Order] = MemoryRepository[Order]()` est donc accepté, et vous pouvez plus tard injecter un dépôt fichier ou un double de test.
- **Parsing défensif** : `parse_order(raw: dict[str, object])` traite l'entrée comme non fiable. Chaque champ est testé avant conversion ; le test `isinstance(raw_amount, bool)` évite le piège où `bool` est une sous-classe d'`int`. `parse_status` retourne un `Literal` seulement après avoir vérifié la valeur. Sans ces contrôles, `Order` pourrait recevoir un mauvais type ou un montant booléen.
- **Agrégation** : `total_by_status` initialise les trois clés pour que le résultat soit stable même si un statut n'apparaît pas. `dict[Status, int]` permet au vérificateur de contrôler les clés.
- **Exécution** : les trois commandes valides sont stockées puis relues via `get` (retour `Order | None`, d'où le filtre). La commande à `0` déclenche `ValueError` dans `Order.__post_init__`, et le message montre que le typeur ne vérifie pas que `amount_cents > 0` : seul le contrôle runtime le fait.
- **Ce que le typeur aurait refusé** : passer une `str` là où `OrderId` est attendu, oublier de traiter `None` après `get`, ou affecter `"unknown"` à une variable `Status` dans une branche non validée. Essayez volontairement ces variantes après avoir obtenu le résultat attendu, puis lisez le diagnostic.

**Travail demandé** :

1. Lancez `uv run pyright` (ou mypy) : corrigez les erreurs sans utiliser `cast` ni `Any`.
2. Ajoutez une fonction `apply_discount(order: Order, percent: int) -> Order` qui retourne une nouvelle commande immuable et valide `0 <= percent <= 100`.
3. Ajoutez un second dépôt (`FileRepository`) qui respecte le `Protocol` sans hériter de `MemoryRepository` ; vérifiez que `Repository[Order]` l'accepte.
4. Modifiez `parse_order` pour retourner un `TypedDict` ou une dataclass `ParseError` au lieu de lever une exception, puis discutez du compromis pour l'appelant.
5. Écrivez trois cas de test : un cas valide, un montant négatif, un statut inconnu. Que vérifie le typeur, que vérifie le test ?

**Résultat attendu** : `total=2730`, `par_statut={'pending': 450, 'paid': 2280, 'cancelled': 0}`, `erreur_attendue=amount_cents doit être positif`. Le typeur vérifie la cohérence des annotations ; le test vérifie que l'invariant et le parsing refusent bien les données invalides.

### Dépannage

- Si pyright signale que `raw_status` est `object`, c'est normal : le `in` ne rétrécit pas toujours le type ; ajoutez une variable annotée `status: Status` après la validation ou utilisez `typing.cast` **après** le contrôle runtime, avec un commentaire.
- `isinstance(True, int)` vaut `True` en Python : pour un entier métier, excluez explicitement `bool` si nécessaire.
- Un `# type: ignore` sans code masque aussi les futures erreurs ; utilisez `# type: ignore[code]` et activez `warn_unused_ignores`.

## 2.5 Quiz

1. Une annotation `x: int` empêche-t-elle de passer une chaîne à l'exécution ?
2. Quelle différence entre `NewType("OrderId", str)` et `Annotated[str, "id"]` ?
3. Pourquoi préférer `Sequence[T]` à `list[T]` dans un paramètre ?
4. À quoi sert `Protocol` et comment un objet l'implémente-t-il ?
5. Pourquoi `cast` est-il dangereux et quand est-il acceptable ?

> **À retenir**
> Les types sont un **outil de conception** autant qu'un outil de vérification. Des types précis aux frontières, des structures immuables et des protocoles réduisent les erreurs avant l'exécution ; les tests et la validation runtime restent indispensables pour les valeurs, les invariants et les données externes.

# Module 3 — Dataclasses et modèles de domaine

> **Objectifs**
>
> - Écrire des dataclasses lisibles, immuables et économes en mémoire avec `frozen`, `slots` et `kw_only`.
> - Garantir les invariants du domaine dans `__post_init__` et utiliser `replace`, `field` et `default_factory` à bon escient.
> - Éviter les pièges des valeurs par défaut mutables, de l'héritage et de l'ordre des champs.
> - Choisir entre dataclass, `NamedTuple`, `attrs` et Pydantic selon la couche applicative.
> - Réaliser le TP 3 : modéliser des commandes, lignes et remises avec des objets immuables validés.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, classes Python · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 et 2 ; savoir écrire une classe avec `__init__`, distinguer une classe d'une instance, lire une annotation `x: int`, et comprendre la différence entre égalité (`==`) et identité (`is`). Savoir ce qu'est une exception et pourquoi on la lève (`raise ValueError`) est nécessaire pour les invariants.

Vocabulaire à fixer avant d'écrire une dataclass :

- **Champ** : attribut déclaré par une annotation dans le corps de la classe, par exemple `quantity: int`. Le décorateur lit les champs dans l'ordre de déclaration.
- **Dataclass** : classe dont le décorateur génère `__init__`, `__repr__` et `__eq__` à partir des champs. Ce n'est ni un validateur ni un objet de base de données.
- **`frozen=True`** : interdit la réaffectation d'attribut (`order.id = ...` lève `FrozenInstanceError`). Ce n'est pas une immutabilité profonde : une liste ou un objet contenu peut encore être modifié.
- **`slots=True`** : supprime le dictionnaire `__dict__` par instance et stocke les champs dans des emplacements fixes. Gain mémoire et d'accès, au prix de l'ajout dynamique d'attributs.
- **`kw_only=True`** : impose de passer les champs par mot-clé (`RetryPolicy(attempts=4)`), ce qui évite les inversions de paramètres et les conflits d'ordre en héritage.
- **`replace(obj, **changes)`** : crée une nouvelle instance en recopiant les champs et en remplaçant ceux indiqués. Sur un objet gelé, c'est la façon normale de « modifier » une valeur.
- **`field(default_factory=...)`** : produit une nouvelle valeur par défaut à chaque instance pour les valeurs mutables ; `field(default=...)` convient aux valeurs immuables.
- **`__post_init__`** : méthode appelée par l'`__init__` généré après affectation des champs ; lieu des invariants (`quantity > 0`) et de certaines normalisations.
- **Invariant** : propriété qui doit rester vraie pour toute instance valide (`end >= start`, pas de SKU en double). Si l'objet ne peut pas la garantir, il doit refuser de se construire.
- **Valeur / DTO / entité** : une valeur (`Money`, `Interval`) est définie par ses champs et souvent immuable ; un DTO transporte des données entre couches ; une entité a une identité (`Order.id`) et souvent un cycle de vie. Une dataclass sert surtout les valeurs et DTO simples.

**Analogie** : une dataclass est un **formulaire pré-imprimé** : le décorateur imprime les cases dans l'ordre et génère la façon de les remplir, de les afficher et de comparer deux formulaires. Il ne vérifie pas que les cases ont un sens : `__post_init__` est le contrôle qualité à la sortie du formulaire, et Pydantic est le guichet qui refuse un formulaire venu de l'extérieur avant même de le convertir.

```text
@dataclass(frozen=True, slots=True, kw_only=True)
             │
             ├─ lit les annotations dans l'ordre
             ├─ génère __init__(*, champs...) / __repr__ / __eq__
             └─ renforce frozen + supprime __dict__
                          │
                          ▼
              instance construite ──▶ __post_init__ (invariants)
                          │
              modification ? ──▶ replace(instance, ...) ──▶ nouvelle instance
                          │
              sérialisation ? ──▶ fonction explicite ou modèle Pydantic dédié
```

Une **dataclass** est une classe dont le rôle principal est de porter des données : elle génère `__init__`, `__repr__`, `__eq__` (et éventuellement `__lt__`, `__hash__`) à partir des annotations de champs. Elle ne remplace pas une classe métier qui a un comportement riche, mais elle excelle pour les **valeurs**, les **DTO**, les **configurations** et les **modèles de domaine** simples. Le gain est moins de code répétitif, une meilleure lisibilité et une représentation uniforme dans les logs et le débogueur.

Le point crucial est que les dataclasses **ne valident pas** les données par défaut : `OrderLine(quantity=-3, unit_price_cents=0)` se construit sans erreur. Pour un objet interne, on peut garantir les invariants dans `__post_init__` et lever `ValueError` ; pour des données externes (JSON, CSV, formulaire, API), il faut d'abord un parseur ou un modèle Pydantic qui vérifie types et contraintes. Mélanger les deux responsabilités conduit soit à des objets internes qui contiennent des valeurs incohérentes, soit à des objets de domaine lourds chargés de la sérialisation et de la validation de protocole.

L'**immutabilité** (`frozen=True`) est un outil de conception puissant : un objet immuable est plus facile à raisonner, à partager entre threads, à utiliser comme clé de dictionnaire ou d'ensemble (si tous ses champs sont hachables) et à tester. Elle a un coût : chaque modification crée un nouvel objet via `dataclasses.replace`. Pour les valeurs métier (argent, identifiant, intervalle, ligne de commande), ce compromis est souvent excellent. Pour de grands objets mutés en boucle, une structure mutable bien encapsulée peut être plus adaptée.

`slots=True` génère des `__slots__` : les instances n'ont plus de `__dict__`, ce qui réduit la mémoire et accélère légèrement l'accès aux attributs. En contrepartie, on ne peut plus ajouter d'attributs dynamiques et certains mécanismes (pickle, héritage multiple, introspection) demandent de la vigilance. `kw_only=True` force l'utilisation de mots-clés à la construction, ce qui évite les erreurs d'ordre et facilite l'ajout de champs ; c'est particulièrement utile pour les dataclasses d'héritage ou les objets à nombreux paramètres. Ces options sont disponibles à partir de Python 3.10.

## 3.1 Syntaxe, options et pièges

```python
from __future__ import annotations

from dataclasses import dataclass, field, fields, replace


@dataclass(frozen=True, slots=True, kw_only=True)
class RetryPolicy:
    attempts: int = 3
    backoff_seconds: tuple[float, ...] = field(default_factory=lambda: (0.5, 1.0, 2.0))
    jitter: bool = True

    def __post_init__(self) -> None:
        if self.attempts < 1:
            raise ValueError("attempts doit être >= 1")
        if any(delay < 0 for delay in self.backoff_seconds):
            raise ValueError("les délais doivent être positifs")


policy = RetryPolicy(attempts=4)
slower = replace(policy, attempts=5, jitter=False)
print(repr(slower))
print([f.name for f in fields(RetryPolicy)])
```

**Lecture pas à pas du premier bloc.** Cet exemple tient en une classe et deux lignes d'exécution :

1. `@dataclass(frozen=True, slots=True, kw_only=True)` : les trois options se combinent. `kw_only` change la signature en `RetryPolicy(*, attempts=..., backoff_seconds=..., jitter=...)` ; `frozen` supprime la réaffectation ; `slots` supprime `__dict__`. Les options sont lues à la définition de la classe, pas à chaque instance.
2. `attempts: int = 3` : un champ simple avec valeur par défaut immuable. L'ordre de déclaration détermine l'ordre de `__repr__`, d'éventuelles comparaisons et l'ordre de `fields()`.
3. `backoff_seconds: tuple[float, ...] = field(default_factory=...)` : la lambda est appelée à chaque construction, donc chaque instance reçoit son propre tuple. Même si le tuple est immuable, `default_factory` est la forme correcte dès que la valeur est construite. Le type `tuple[...]` plutôt que `list[...]` renforce l'immuabilité.
4. `def __post_init__(self)` : s'exécute après que `__init__` a posé `attempts`, `backoff_seconds` et `jitter`. Comme l'objet est `frozen`, il ne faut pas réaffecter `self.attempts = ...` ici ; on valide, ou on utilise `object.__setattr__` avec parcimonie si une normalisation est vraiment nécessaire.
5. `policy = RetryPolicy(attempts=4)` : les autres champs prennent leurs valeurs par défaut ; le tuple par défaut est créé par la fabrique, et `__post_init__` vérifie `attempts >= 1` et la positivité des délais.
6. `slower = replace(policy, attempts=5, jitter=False)` : copie les champs de `policy`, remplace les deux indiqués et construit une nouvelle instance. Les deux objets sont indépendants pour leurs attributs directs, mais un champ mutable contenu resterait partagé : `replace` n'est pas une copie profonde.
7. `repr(slower)` : montre `RetryPolicy(attempts=5, backoff_seconds=(0.5, 1.0, 2.0), jitter=False)`. L'ordre des champs dans le `repr` suit la déclaration, pas l'ordre des arguments de `replace`.
8. `[f.name for f in fields(RetryPolicy)]` : `fields()` lit les métadonnées de la classe ; c'est la même source d'information que le décorateur a utilisée pour générer le protocole. Utile pour un sérialiseur générique ou un débogage, pas pour valider des données externes.

**À observer dans les pièges** : essayez `RetryPolicy(0)` : le `kw_only` doit produire un `TypeError` avant même l'appel ; essayez `RetryPolicy(attempts=0)` : l'erreur doit venir de `__post_init__` avec le message métier. Essayez ensuite `policy.attempts = 10` : l'erreur `FrozenInstanceError` prouve que `frozen` agit sur la réaffectation d'attribut. Enfin, essayez `RetryPolicy(attempts=2).backoff_seconds += (1.0,)` : le tuple étant immuable, l'opération crée un nouveau tuple puis la réaffectation est refusée par `frozen` ; avec une `list`, le `append` aurait été accepté malgré `frozen`.

Les options principales :

| Option | Effet | Quand l'utiliser |
|---|---|---|
| `frozen=True` | Interdit la réaffectation des champs | Valeurs métier, clés, objets partagés |
| `slots=True` | Supprime `__dict__` par instance | Beaucoup d'instances, mémoire maîtrisée |
| `kw_only=True` | Construction uniquement par mots-clés | Héritage, paramètres nombreux, lisibilité |
| `order=True` | Génère les comparaisons d'ordre | Tri simple de valeurs ; attention à la cohérence |
| `eq=False` | Désactive l'égalité générée | Identité d'objet ou égalité personnalisée |
| `unsafe_hash=True` | Génère un hash sans `frozen` | À éviter sauf besoin précis et maîtrisé |

Les **pièges classiques** :

- **Valeur par défaut mutable** : `items: list[str] = []` lève une erreur à la définition ; utilisez `field(default_factory=list)`. Pour un objet immuable, préférez `tuple` plutôt que `list`.
- **Champs mutables dans un objet `frozen`** : `frozen=True` empêche de réassigner l'attribut, pas de modifier une liste contenue. Pour une vraie immutabilité, utilisez des types immuables (`tuple`, `frozenset`, `MappingProxyType` ou une copie défensive).
- **Héritage et ordre des champs** : les champs sans valeur par défaut ne peuvent pas suivre un champ avec valeur par défaut dans la même classe. `kw_only=True` réduit ce problème ; sinon, déclarez les champs requis d'abord ou utilisez `field(default=...)` avec discernement.
- **`__post_init__` et `frozen`** : pour normaliser un champ dans un objet gelé, utilisez `object.__setattr__(self, "name", value)` avec parcimonie, ou préférez un `classmethod` de construction qui calcule les valeurs avant l'instanciation.
- **`asdict` profond** : `dataclasses.asdict` copie récursivement les objets ; sur de gros graphes ou des objets non-dataclass, il peut être coûteux ou surprenant. Écrivez une sérialisation explicite pour les API et les logs.

### 3.1.1 Ce que le décorateur génère à l'exécution

`@dataclass` lit les annotations de la classe dans l'ordre de déclaration, crée un objet `Field` par attribut, puis ajoute des méthodes à la classe selon les options. L'ordre des champs est celui des annotations, pas celui de l'alphabétisation ni celui de l'héritage ; cet ordre détermine la signature de `__init__`, l'ordre de comparaison quand `order=True`, et le contenu de `__repr__`. En héritage, les champs de la classe mère précèdent ceux de la fille, ce qui explique les erreurs d'argument non par défaut après argument par défaut et justifie souvent `kw_only=True`. `InitVar` participe à `__init__` et à `__post_init__` mais n'est pas stocké ; `ClassVar` reste un attribut de classe et sort complètement du protocole généré.

Les méthodes générées ont des conséquences précises. `__eq__` compare les tuples de champs marqués `compare=True` et exige le même type de classe ; `order=True` compare ces tuples dans l'ordre de déclaration, ce qui peut produire un ordre métier absurde si `id` précède `amount` (par exemple trier des commandes par identifiant avant le montant). `frozen=True` remplace `__setattr__` et `__delattr__` pour lever `FrozenInstanceError`, et comme l'égalité reste définie, Python autohash la classe à partir des champs gelés : deux instances égales ont le même hash et peuvent servir de clés. À l'inverse, une dataclass mutable avec `eq=True` a `__hash__ = None` et est volontairement non hachable, car modifier un champ après insertion casserait la table de hachage. Le script suivant vérifie ces propriétés à l'exécution : égalité et hash cohérents pour une valeur gelée, hash désactivé pour la version mutable, et unicité dans un ensemble.

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Point:
    x: int
    y: int


@dataclass
class MutablePoint:
    x: int
    y: int


p1, p2 = Point(1, 2), Point(1, 2)
print(f"egal={p1 == p2} hash_egal={hash(p1) == hash(p2)}")
print(f"hash_mutable={MutablePoint.__hash__}")
print(f"taille_set={len({p1, p2})}")
print(f"slots={Point.__slots__} dict_point={hasattr(p1, '__dict__')}")
```

`slots=True` génère `__slots__` à partir des champs : l'instance n'a plus de dictionnaire par objet, seulement un emplacement par champ, ce qui économise des dizaines à une centaine d'octets par instance ; sur un million d'objets, cela pèse des dizaines de mégaoctets et améliore la localité mémoire. Le prix est qu'on ne peut plus ajouter d'attribut dynamique, que les références faibles exigent `weakref_slot=True` et que certaines bibliothèques supposent un `__dict__`. Mesurez avec `tracemalloc` avant de généraliser.

`__post_init__` s'exécute à la fin de l'`__init__` généré, après les affectations ; c'est le bon endroit pour normaliser puis valider, et il est rappelé sur chaque `replace`. Une normalisation dans un objet `frozen` exige `object.__setattr__` ; si la transformation est non triviale, calculez la valeur avant l'instanciation dans une `classmethod` dédiée. Un champ `init=False` ou une `property` évite aussi de stocker des valeurs dérivées.

### 3.1.2 Mémoire réelle d'une dataclass : ce que `slots=True` supprime

Sans `slots`, chaque instance possède un dictionnaire `__dict__` qui associe les noms d'attributs à leurs valeurs. Ce dictionnaire est un objet Python à part entière, souvent plus volumineux que les champs eux-mêmes pour une petite valeur comme `Point(x, y)`, et il ajoute un niveau d'indirection à chaque accès. Avec `slots=True`, le décodeur crée des descripteurs de type `member_descriptor` stockés dans un tableau fixe sur l'instance : plus de `__dict__`, un accès direct à un emplacement, et une empreinte réduite d'un facteur typiquement 3 à 7 pour une classe de deux à cinq champs. Le gain en mémoire est mesurable, le gain CPU est réel mais secondaire face au choix algorithme/données. Le coût est structurel : impossible d'ajouter un attribut après construction, les bibliothèques qui inspectent `vars(obj)` ou copient via `__dict__` peuvent échouer, et l'héritage d'une classe sans `__slots__` recrée un `__dict__` chez l'enfant. `weakref_slot=True` ajoute un emplacement pour `weakref` (sinon une instance à slots n'est pas référençable faiblement) ; `pickle` et copie fonctionnent avec les slots générés, mais les champs à descripteurs personnalisés demandent un test.

```python
from dataclasses import dataclass
from sys import getsizeof


@dataclass
class PointDict:
    x: int
    y: int


@dataclass(slots=True)
class PointSlots:
    x: int
    y: int


with_dict = PointDict(1, 2)
with_slots = PointSlots(1, 2)
bytes_dict = getsizeof(with_dict) + getsizeof(with_dict.__dict__)
bytes_slots = getsizeof(with_slots)
print(f"dict_octets={bytes_dict} slots_octets={bytes_slots} ratio={bytes_dict / bytes_slots:.1f}")
print(f"slots_sans_dict={not hasattr(with_slots, '__dict__')}")
with_dict.z = 3
try:
    with_slots.z = 3
except AttributeError as exc:
    print(f"attribut_dynamique_refuse={type(exc).__name__}")
```

**Lecture pas à pas du bloc mémoire.** L'objectif n'est pas de mémoriser des tailles, mais de relier une ligne de code à une structure en mémoire :

1. `class PointDict:` avec `@dataclass` sans `slots` : chaque instance contient un pointeur vers un objet `dict` (`__dict__`), qui associe `"x"` et `"y"` à deux objets `int`. `getsizeof(with_dict)` ne compte que l'enveloppe de l'instance, pas le dictionnaire séparé : c'est pourquoi le script ajoute `getsizeof(with_dict.__dict__)`.
2. `class PointSlots:` avec `slots=True` : le décorateur ajoute `__slots__ = ("x", "y")` et des descripteurs. L'instance stocke directement les deux références ; `hasattr(with_slots, "__dict__")` vaut `False`. Il n'y a plus de table de hachage par instance à parcourir pour trouver un champ.
3. `with_dict.z = 3` : accepté, car un dictionnaire peut recevoir une clé arbitraire. `with_slots.z = 3` : refusé (`AttributeError`), car l'ensemble des emplacements est fixé par la classe. C'est un changement de contrat : les bibliothèques qui ajoutent des attributs dynamiques ou utilisent `vars(obj)` peuvent échouer.
4. `ratio = bytes_dict / bytes_slots` : le rapport dépend de la version de Python, du nombre de champs et des objets contenus. Le chiffre à retenir est qualitatif : l'économie est de l'ordre de quelques dizaines à quelques centaines d'octets par petite instance. Pour un objet qui contient déjà un gros `dict` ou une grosse liste, le gain relatif devient faible.
5. `slots=True` interagit avec l'héritage : si une classe mère n'a pas de slots, l'enfant hérite malgré tout d'un `__dict__`. Testez l'héritage et les références faibles avant de généraliser. `pickle` et `copy` fonctionnent avec les slots générés, mais les champs personnalisés et les descripteurs demandent un test ciblé.

Sur un million d'instances, passer de 300 à 56 octets économise environ 244 Mo, sans compter la pression sur le ramasse-miettes et la meilleure localité lors d'un parcours. Mesurez votre cas réel avec `tracemalloc` ou `sys.getsizeof` avant de généraliser, car une classe qui contient déjà de gros objets ne doit son gain qu'aux quelques dizaines d'octets de l'enveloppe.

## 3.2 Invariants, validation et comportement

Une dataclass de domaine doit garantir ce qu'elle affirme. Si `Order` possède des lignes, elle ne doit pas pouvoir exister avec une liste vide ; si `Quantity` est un entier, elle ne doit pas accepter `-1` ; si un intervalle a un début et une fin, le début doit précéder la fin. Ces règles vont dans `__post_init__` ou dans des types dédiés (`Quantity`, `Money`, `DateRange`) qui centralisent la validation et rendent le domaine plus expressif.

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Interval:
    start: int
    end: int

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError("end doit être >= start")

    @property
    def length(self) -> int:
        return self.end - self.start

    def overlaps(self, other: Interval) -> bool:
        return self.start < other.end and other.start < self.end


a = Interval(1, 5)
b = Interval(4, 8)
print(f"length={a.length} overlaps={a.overlaps(b)}")
```

Les méthodes et propriétés ajoutent du comportement sans transformer l'objet en fourre-tout : `length`, `overlaps`, `total_cents` sont des dérivations naturelles des champs. En revanche, une méthode qui appelle une base de données, écrit un fichier ou fait un appel HTTP ne devrait pas vivre dans une dataclass de domaine : elle appartient à un service ou à un adaptateur. Cette séparation rend les objets testables et indépendants de l'infrastructure.

Pour la sérialisation, distinguez les besoins : un log ou un debug peut utiliser un `dict` explicite ; une API externe doit avoir un schéma stable et versionné ; un stockage interne peut préférer un format binaire ou colonnaire. `asdict` est pratique pour un debug rapide, mais pour une API, écrivez `to_dict()` avec les noms de champs publics et ne sérialisez pas les champs internes. À l'inverse, ne mettez pas de `from_dict` tolérant dans la dataclass si les données viennent de l'extérieur : faites valider par Pydantic, puis convertissez en dataclass de domaine.

`InitVar` permet de passer un paramètre d'initialisation non stocké, utile pour une validation contextuelle (par exemple un `clock` ou une liste de devises autorisées). Utilisez-le rarement : un paramètre qui n'est pas un état de l'objet est souvent le signe qu'il faut une fonction de construction ou un service. Les `ClassVar` ne sont pas des champs d'instance et ne participent pas à `__init__`, `__eq__` ou `asdict`.

### 3.2.1 Représenter l'argent et arrondir sans dérive binaire

Un `float` IEEE-754 est un binaire à 53 bits de signification : `0.1` n'a pas de représentation exacte, comme `1/3` en décimal. Additionner cent fois `19.99` accumule donc une erreur d'arrondi, et comparer `total == 1999.00` peut échouer de façon incompréhensible ; en revanche, multiplier des centimes entiers (`1999 * 100`) est exact. Pour les montants, choisissez une unité entière documentée (centimes, micro-unités) ou `Decimal` avec un contexte et un mode d'arrondi explicites ; jamais `float` pour une comptabilité. `Decimal("0.1")` construit exactement le décimal demandé, mais reste un décimal *fini* : il faut définir combien de chiffres après la virgule sont conservés et comment les demi-centimes sont arrondis. Le mode par défaut `ROUND_HALF_EVEN` (arrondi bancaire) transforme `2.5` en `2` et `3.5` en `4`, tandis que le monde commercial utilise souvent `ROUND_HALF_UP`. Le choix n'est pas cosmétique : sur un million de lignes, une différence d'arrondi d'un centime représente 10 000 centimes d'écart.

```python
from decimal import Decimal, ROUND_HALF_UP

float_total = sum([19.99] * 100)
decimal_total = sum([Decimal("19.99")] * 100)
cents_total = 1999 * 100
print(f"float={float_total!r} egal_attendu={float_total == 1999.0}")
print(f"decimal={decimal_total} cents={cents_total}")

print(f"round_python_2_5={round(2.5)} round_python_3_5={round(3.5)}")
half_up = Decimal("2.5").quantize(Decimal("1"), rounding=ROUND_HALF_UP)
half_even = Decimal("2.5").quantize(Decimal("1"))
print(f"half_up={half_up} half_even={half_even}")
```

Pour une remise, l'arrondi au centime le plus proche avec les demi-centimes vers le haut s'écrit sur des entiers positifs `(amount_cents * (100 - percent) + 50) // 100` ; pour les montants négatifs (avoirs), cette formule n'est plus symétrique et il faut décider d'une convention métier. Testez les bornes `percent = 0` et `100` (le total doit rester positif ou nul), vérifiez qu'une remise ne crée pas de montant négatif, et documentez si l'arrondi s'applique par ligne ou sur le total : les deux donnent des résultats différents. Un type de domaine `Money` avec devise et centimes entiers, ou un constructeur validant, évite de faire circuler des nombres nus dont l'unité change entre couches.

## 3.3 Dataclass, NamedTuple, attrs, Pydantic : lequel choisir ?

| Outil | Points forts | Limites | Usage typique |
|---|---|---|---|
| **dataclass** | Standard, lisible, options `frozen/slots/kw_only`, peu de magie | Pas de validation ni parsing intégrés, pas de JSON Schema | Domaine, DTO internes, configuration, résultats |
| **NamedTuple** | Immuable, tuple, compatible avec le déballage et l'indexation | Moins flexible pour les méthodes, champs moins explicites, égalité avec tuple | Petites valeurs retournées, compatibilité tuple |
| **attrs** | Très riche (validators, converters, slots, frozen), mature | Dépendance externe, API plus large | Bibliothèques, projets qui veulent des validateurs légers |
| **Pydantic** | Parsing/validation, coercition contrôlée, JSON Schema, sérialisation, erreurs détaillées | Plus lourd, coercition à connaître, orienté frontières | Entrées API, fichiers, env, événements, configuration |

La règle pratique : **Pydantic à l'extérieur, dataclasses à l'intérieur**. Un événement JSON devient un modèle Pydantic validé, puis est converti en dataclass de domaine (ou en objets métier) pour le traitement. Les résultats internes, les options de calcul et les valeurs métier sont des dataclasses. Si le projet est petit et que les frontières sont peu nombreuses, Pydantic partout peut être pragmatique ; si le domaine est riche et testé intensivement, les dataclasses immuables sont plus légères et plus explicites. Documentez la convention dans le projet pour éviter que chaque module invente la sienne.

### 3.3.1 Convertir sans perdre les types ni les invariants

Le passage de Pydantic au domaine n'est pas un simple `MyDataclass(**model.model_dump())` : cette écriture recrée les valeurs brutes sans validation et peut réintroduire des `str` à la place de `datetime`, des `dict` au lieu d'objets imbriqués ou des `None` interdits. Écrivez un convertisseur explicite, par exemple `to_domain(event: OrderEvent) -> Order`, qui construit les types riches (`OrderId`, centimes, dates UTC) et laisse `__post_init__` vérifier les invariants. Convertissez chaque enfant, une seule fois à la frontière du lot, puis travaillez avec les dataclasses.

`replace` ne fait pas de copie profonde : un champ contenant une `list` resterait partagé entre l'ancienne et la nouvelle instance ; stockez des collections immuables si l'immutabilité profonde est un invariant. Pour sérialiser vers Pydantic, activez `from_attributes=True` et préférez un modèle de réponse dédié qui contrôle les champs exposés.

> **Erreur de débutant** : déclarer `lignes: list[str] = []` dans une dataclass (la même liste est partagée par toutes les instances), ou croire que `frozen=True` rend une liste interne immuable. Utilisez `field(default_factory=list)` et, pour une valeur gelée, préférez un tuple ou une structure réellement immuable ; les invariants se vérifient dans `__post_init__`.

> **En production / DevOps** : réservez les dataclasses au domaine interne et aux valeurs simples ; validez les JSON/CSV à la frontière avec Pydantic avant de construire l'objet métier. `frozen=True` et `slots=True` simplifient le partage entre threads et réduisent la mémoire, mais un objet gelé qui contient une liste reste mutable : documentez et testez les invariants plutôt que de supposer que le type suffit.

> **À savoir expliquer** : ce que le décorateur génère (`__init__`, `__repr__`, `__eq__`), ce que `slots=True` supprime, pourquoi `frozen=True` est une immutabilité superficielle, et quand choisir `replace`, `NamedTuple`, `attrs` ou Pydantic.

## 3.4 TP 3 — Domaine commande et lignes de commande

**Objectif** : modéliser une commande immuable avec lignes, invariants, total et remise, sans dépendance externe.

```python
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if not self.sku:
            raise ValueError("sku requis")
        if self.quantity <= 0:
            raise ValueError("quantite doit etre positive")
        if self.unit_price_cents < 0:
            raise ValueError("prix negatif interdit")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


@dataclass(frozen=True, slots=True)
class Order:
    id: str
    lines: tuple[OrderLine, ...]
    coupon: str | None = None

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("id requis")
        if not self.lines:
            raise ValueError("une commande doit avoir au moins une ligne")
        skus = [line.sku for line in self.lines]
        if len(skus) != len(set(skus)):
            raise ValueError("sku en double")

    @property
    def total_cents(self) -> int:
        return sum(line.total_cents for line in self.lines)

    def with_discount(self, percent: int) -> Order:
        if not 0 <= percent <= 100:
            raise ValueError("remise hors bornes")
        discounted = tuple(
            replace(
                line,
                unit_price_cents=(line.unit_price_cents * (100 - percent) + 50) // 100,
            )
            for line in self.lines
        )
        return replace(self, lines=discounted, coupon=f"pct-{percent}")


order = Order(
    id="cmd-1042",
    lines=(
        OrderLine("SKU-A", 2, 1290),
        OrderLine("SKU-B", 1, 450),
        OrderLine("SKU-C", 3, 990),
    ),
)
reduced = order.with_discount(10)
print(f"total={order.total_cents} lignes={len(order.lines)}")
print(f"total_remise={reduced.total_cents} coupon={reduced.coupon}")
print(f"origine_inchangee={order.total_cents == 6000 and order.coupon is None}")
try:
    OrderLine("SKU-X", 0, 100)
except ValueError as exc:
    print(f"erreur_attendue={exc}")
```

**Lecture pas à pas du TP et ce qu'il faut observer** :

- **`OrderLine`** : trois champs simples et deux invariants de valeur (`sku` non vide, `quantity > 0`, prix positif ou nul). Le total n'est pas stocké : il est calculé par une `@property`, donc il ne peut pas devenir incohérent avec `quantity * unit_price_cents`. En `frozen`, une ligne ne peut pas être modifiée après construction ; la remise ci-dessous en crée une nouvelle.
- **`Order`** : `lines` est un `tuple[OrderLine, ...]`, pas une liste. Le tuple empêche d'ajouter une ligne après coup et rend le champ lui-même immuable. `__post_init__` vérifie que la commande a au moins une ligne et que les SKU sont uniques : c'est un invariant croisé que la dataclass ne peut pas déduire des types.
- **`with_discount(percent)`** : valide d'abord la borne `0 <= percent <= 100` sur la nouvelle valeur, puis construit un nouveau tuple de lignes via `replace(line, ...)`, puis un nouvel `Order` via `replace(self, ...)`. `self` et ses lignes restent inchangés : c'est ce que démontre `origine_inchangee`. Le calcul `(unit_price_cents * (100 - percent) + 50) // 100` arrondit au centime le plus proche par ligne ; changer l'ordre (total d'abord, remise ensuite) change le résultat. Le coupon est un champ dérivé du contexte de remise, voilà pourquoi il change.
- **Erreur attendue** : `OrderLine("SKU-X", 0, 100)` construit les arguments puis appelle `__post_init__`, qui lève `ValueError`. Le message est destiné à l'appelant; aucun objet invalide n'est retourné. **Piège** : si vous utilisez `OrderLine.__new__` ou `object.__new__`, vous contournez l'`__init__` et donc l'invariant ; ne le faites pas dans le code métier.
- **Ce que le TP demande de prolonger** : `add_line` doit construire un nouveau tuple et un nouvel `Order` ; `summary` est une méthode de lecture sans effet de bord ; remplacer le calcul de remise par un objet `Discount` déplace la validation dans `Discount.__post_init__` et rend le calcul explicite selon `kind`. La validation de `coupon` commence par `min_length=1` ; `max_length=10` n'est pas une borne exprimée par défaut dans ce script, l'observable `coupon=""` suffit à guider la modification.

**Travail demandé** :

1. Expliquez pourquoi `order` reste inchangée après `with_discount` et pourquoi `coupon` change.
2. Ajoutez une méthode `add_line(line: OrderLine) -> Order` qui refuse un SKU déjà présent et retourne une nouvelle commande.
3. Ajoutez une propriété `quantity_total` et une méthode `summary() -> str` lisible.
4. Remplacez le calcul de remise par un objet `Discount` (`kind: Literal["percent", "fixed"]`) sans casser l'immutabilité. Où placez-vous la validation ?
5. Discutez : faut-il convertir `Order` en modèle Pydantic pour l'envoyer à une API ? Proposez une fonction de sérialisation explicite et un schéma de réponse.

**Résultat attendu** : `total=6000 lignes=3`, `total_remise=5400 coupon=pct-10`, `origine_inchangee=True`, `erreur_attendue=quantite doit etre positive`. Le calcul de remise arrondit au centime le plus proche par ligne ; selon la règle métier, une remise peut s'appliquer au total ou par ligne : documentez le choix et testez les arrondis.

### Dépannage

- **`ValueError: mutable default <class 'list'> for field ...`** : remplacez `= []` par `field(default_factory=list)`, ou utilisez un `tuple` immuable.
- **`TypeError: non-default argument follows default argument`** : ordonnez les champs ou activez `kw_only=True`.
- **`FrozenInstanceError`** : vous essayez de réaffecter un champ d'un objet gelé ; créez une copie avec `replace` ou revoyez la conception.

## 3.5 Quiz

1. Pourquoi une dataclass `frozen=True` n'est-elle pas forcément immuable en profondeur ?
2. Quelle différence entre `default=[]` et `default_factory=list` ?
3. Quand utiliser `slots=True` et quels effets secondaires peut-il avoir ?
4. Pourquoi préférer Pydantic à la dataclass pour un JSON entrant ?
5. Que génère `order=True` et quels risques cela pose-t-il ?

> **À retenir**
> La dataclass est l'outil idéal pour un **modèle de domaine léger, lisible et immuable**. Mettez les invariants dans `__post_init__`, les types riches dans des valeurs dédiées, et gardez la validation de données externes à la frontière avec Pydantic. `replace` et `frozen` rendent les transformations explicites et sûres.

# Module 4 — Pydantic v2 aux frontières

> **Objectifs**
>
> - Valider, normaliser et sérialiser des données externes avec Pydantic v2.
> - Utiliser `Field`, `ConfigDict`, `field_validator`, `model_validator`, `Annotated` et les types contraints.
> - Modéliser des unions discriminées, des objets imbriqués et des erreurs de validation exploitables.
> - Configurer les applications avec `pydantic-settings` et protéger les secrets.
> - Réaliser le TP 4 : valider des événements JSON de commande et rapporter précisément les erreurs.

**Durée** : 4 h 30 · **Prérequis** : modules 2 et 3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 2 et 3 ; savoir manipuler un `dict`, lire une chaîne JSON avec `json.loads`, écrire une classe avec annotations, et comprendre pourquoi une valeur `Any` ou `dict[str, Any]` ne prouve rien sur son contenu. Vous devez aussi savoir lancer une commande avec `uv run` et lire une `ValidationError` sans paniquer.

Vocabulaire minimal pour ce module :

- **Frontière de confiance** : point d'entrée où des données viennent de l'extérieur (HTTP, fichier, ligne CSV, message, variable d'environnement). Le type annoncé n'est pas une garantie tant que la donnée n'a pas été validée.
- **Modèle** : classe Pydantic qui déclare des champs et des contraintes ; `model_validate(data)` ou `model_validate_json(text)` construit une instance validée ou lève `ValidationError`.
- **Schéma / JSON Schema** : description formelle des champs, types et contraintes générée par `model_json_schema()`. Le schéma documente le contrat ; il ne remplace pas la validation runtime.
- **Coercition** : conversion automatique d'une valeur vers le type attendu (`"12"` → `12`, `"true"` → `True`). Le mode laxiste l'autorise ; `strict=True` la refuse. Les règles exactes dépendent du type et de l'entrée Python ou JSON.
- **Validateur `before` / `after`** : `before` reçoit la valeur brute avant conversion et peut la normaliser ; `after` reçoit la valeur déjà convertie et vérifie le métier. Un `model_validator(mode="after")` s'exécute quand tous les champs sont valides et vérifie les invariants croisés.
- **Union discriminée** : union (`Union[A, B]`) où chaque variante possède un champ `Literal` commun (`kind`). Pydantic choisit la variante à partir de ce discriminant et produit des erreurs précises au lieu d'essayer toutes les combinaisons au hasard.
- **`TypeAdapter`** : outil pour valider un type sans créer de classe autour (`TypeAdapter(list[Item])`, union, `Annotated`). Utile pour les types réutilisables et les schémas locaux.
- **`model_dump` / `model_dump_json`** : sérialisation d'une instance vers un `dict` Python ou une chaîne JSON. `model_dump(mode="json")` convertit les types riches (`date`, `Decimal`) en valeurs JSON. Un modèle de réponse distinct évite d'exposer les champs internes.
- **`SecretStr`** : emballage qui masque un secret dans `repr`, `str` et la sérialisation par défaut. Ce n'est pas un coffre : `get_secret_value()` rend la valeur en clair et les erreurs de validation peuvent contenir l'entrée.
- **`BaseSettings` / `pydantic-settings`** : modèle de configuration qui lit l'environnement et `.env`, valide au démarrage et expose des erreurs claires. Les erreurs de configuration doivent bloquer le démarrage, pas apparaître au milieu d'une requête.

**Analogie** : un modèle Pydantic est un **guichet de douane** à l'entrée du pays. Le passeport brut (JSON, CSV, variable d'environnement) est contrôlé, normalisé et refusé s'il ne correspond pas au formulaire ; à l'intérieur, les services circulent avec des objets de domaine plus légers (dataclasses) dont les invariants sont garantis. Le guichet ne doit ni appeler le réseau ni lire une base : il contrôle et oriente, il ne fait pas le travail métier.

```text
JSON / HTTP / CSV / env
        │  (données non fiables, object/Any)
        ▼
 BaseModel.model_validate / model_validate_json
        │ before : normalisation (strip, upper, alias)
        │ type   : conversion + contraintes Field
        │ after  : validateurs de champ et de modèle
        ▼
 modèle validé ──▶ conversion explicite ──▶ dataclass / valeur domaine
        │
        └─▶ modèle de réponse dédié ──▶ JSON (sans champs internes ni secrets)
```

`ValidationError.errors()` renvoie une liste d'entrées avec `loc` (emplacement), `type` (code stable), `msg` et `input`. Pilotez une API sur `type` et `loc`, pas sur `msg`, et ne recopiez pas `input` dans une réponse ou un journal public.

Pydantic v2 est une réécriture profonde : le cœur de validation est en Rust, les performances sont nettement meilleures, et les API ont changé. Les habitudes v1 (`parse_obj`, `.dict()`, `@validator`, `class Config`) ne doivent plus être utilisées dans du code neuf. En v2, on utilise `model_validate`, `model_validate_json`, `model_dump`, `model_dump_json`, `@field_validator`, `@model_validator`, `model_config = ConfigDict(...)`, `TypeAdapter`, `Annotated` et les types `pydantic` dédiés. Vérifiez la documentation de votre version : les détails de coercition et les options de sérialisation évoluent.

Pydantic ne remplace pas les dataclasses ni le typage statique : il **complète** le typage à l'exécution pour les données externes. Un modèle Pydantic est mutable par défaut (sauf `frozen=True`) et orienté parsing/sérialisation ; une dataclass gelée est légère et orientée domaine. Le flux recommandé est : `JSON -> Pydantic (valider/normaliser) -> dataclass/objet domaine (traiter) -> Pydantic (schéma de réponse) ou sérialisation explicite`. Dans les petits projets, on peut garder Pydantic jusqu'au bout, mais documentez la convention.

## 4.1 Modèles, champs et configuration

```python
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Sku = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: Sku
    quantity: int = Field(gt=0, le=100)
    unit_price_cents: int = Field(ge=0)

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


class Order(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    event_id: str = Field(min_length=1)
    order_id: str = Field(min_length=1)
    currency: Literal["EUR", "USD"]
    items: list[LineItem] = Field(min_length=1)
    status: Literal["created", "paid", "cancelled"] = "created"
    total_cents: int = Field(ge=0)
```

**Lecture pas à pas du premier bloc de modèles.** Le code construit deux niveaux de contrat :

1. `Sku = Annotated[str, StringConstraints(...)]` : le type réutilisable décrit à la fois le type de base (`str`) et les contraintes de nettoyage/longueur. `strip_whitespace=True` normalise avant la vérification de longueur ; `min_length=1` refuse alors une chaîne vide ou composée seulement d'espaces. Ce n'est pas un type runtime distinct : c'est une métadonnée lue par Pydantic.
2. `class LineItem(BaseModel)` : un modèle imbriqué. `model_config = ConfigDict(extra="forbid")` fait échouer une ligne qui contient un champ inconnu ; c'est un choix de contrat strict, à opposer à `extra="ignore"` pour un flux évolutif. `quantity` est un entier contraint (`gt=0`, `le=100`) et `unit_price_cents` un entier positif ou nul (`ge=0`).
3. `total_cents` en `@property` : calcul dérivé non stocké. Pydantic ne l'expose pas dans `model_dump()` par défaut ; pour l'inclure au schéma et à la sérialisation, il faudrait `@computed_field`. Le modèle reste cohérent parce que le total ne peut pas diverger des deux champs.
4. `class Order(BaseModel)` : `event_id` et `order_id` sont des chaînes non vides ; `currency` est un `Literal` à deux valeurs ; `items` est une liste de `LineItem` avec au moins un élément ; `status` a une valeur par défaut (`"created"`). `extra="forbid"` au niveau de la commande protège contre les champs non prévus, et `extra="forbid"` sur `LineItem` protège aussi les éléments imbriqués : un parent strict ne rend pas ses enfants stricts automatiquement.
5. **Ordre de validation** : Pydantic valide d'abord les champs simples et les éléments de la liste, puis construit `Order`. Une erreur dans `items[0].quantity` est localisée par `loc = ("items", 0, "quantity")`, pas par un simple message « commande invalide ». C'est ce qui rend les erreurs exploitables par un client ou un rapport de ligne.
6. **À essayer** : `Order.model_validate({"event_id": "e1", "order_id": "o1", "currency": "EUR", "items": [], "total_cents": 12})`. Une liste vide viole `min_length=1`, `total_cents` est un champ inconnu et doit être refusé par `extra="forbid"`. Retirez ensuite `extra="forbid"` et observez que le champ inconnu est simplement ignoré : c'est le comportement qui fait perdre des données sans bruit.

`ConfigDict` remplace la classe `Config` de v1. Options utiles : `extra="forbid"` pour refuser les champs inconnus (souvent souhaitable pour un contrat d'API), `extra="ignore"` pour tolérer des champs supplémentaires (utile pour un flux évolutif), `str_strip_whitespace=True`, `strict=True` pour désactiver la coercition implicite, `frozen=True` pour rendre l'instance immuable, `from_attributes=True` pour construire depuis un objet (ORM, dataclass), `populate_by_name=True` pour accepter noms de champs et alias, `validate_assignment=True` pour valider aussi les mutations.

`Field` porte les contraintes et les métadonnées : `gt`, `ge`, `lt`, `le`, `min_length`, `max_length`, `pattern`, `description`, `examples`, `alias`, `validation_alias`, `serialization_alias`, `exclude=True`. Les contraintes peuvent aussi s'exprimer avec `Annotated` et des types comme `StringConstraints`, `conint`, `condecimal` ou `Field` dans un alias de type ; `Annotated` est souvent plus réutilisable et plus lisible pour un type métier partagé. Pour les types spéciaux, Pydantic fournit `EmailStr`, `AnyUrl`, `IPvAnyAddress`, `SecretStr`, `HttpUrl`, `PaymentCardNumber`, etc. ; certains exigent des dépendances optionnelles (`EmailStr` nécessite `email-validator`), donc vérifiez vos dépendances et vos besoins de réseau.

La **coercition** est le point à connaître : par défaut, Pydantic convertit certaines valeurs (`"12"` vers `12`, `"2026-12-24"` vers `datetime`, `"true"` vers `True` selon le mode). C'est pratique pour les formulaires et les CSV, mais dangereux pour un contrat strict où `1` et `"1"` ont des sens différents. Utilisez `strict=True` sur les modèles critiques ou des validateurs explicites pour refuser les conversions non voulues. En mode JSON, les dates ISO sont acceptées ; en mode Python strict, elles peuvent être refusées. Testez les deux chemins (`model_validate` et `model_validate_json`).

### 4.1.1 Coercition : ce que le mode laxiste accepte silencieusement

Le tableau ci-dessous résume les conversions les plus fréquentes entre `model_validate` laxiste et strict ; vérifiez-les sur votre version de Pydantic. Un formulaire ou un import CSV peut vouloir la coercition ; un contrat d'API ou un événement financier gagne à être strict pour éviter qu'un booléen devienne un entier ou qu'une chaîne numérique masque un bug de schéma.

| Type déclaré | Valeur entrante | Mode Python laxiste | Mode Python strict |
|---|---|---|---|
| `int` | `"2"` | `2` | erreur `int_type` |
| `int` | `2.0` / `2.5` | `2` / erreur `int_from_float` | erreur `int_type` |
| `int` | `True` | `1` | erreur `int_type` |
| `bool` | `"true"` | `True` | erreur `bool_type` |
| `str` | `2` | erreur `string_type` | erreur `string_type` |
| `date` | `"2026-12-24"` | `date(2026, 12, 24)` | erreur `date_type` |

Deux subtilités expliquent l'essentiel. `bool` étant une sous-classe de `int`, `True` alimente un champ `int` en mode laxiste (`1`), alors que le mode strict refuse. Et comme JSON n'a pas de type date natif, une chaîne ISO est parsée en `date` même avec `strict=True` dans `model_validate_json`, alors que `model_validate` strict la refuse : testez les deux chemins. Le script suivant illustre la conversion laxiste et l'erreur structurée du mode strict.

```python
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Lax(BaseModel):
    quantity: int = Field(gt=0)
    flag: bool = False


class Strict(BaseModel):
    model_config = ConfigDict(strict=True)
    quantity: int = Field(gt=0)


lax = Lax.model_validate({"quantity": "2", "flag": "true"})
print(f"lax={lax.model_dump()}")
try:
    Strict.model_validate({"quantity": "2"})
except ValidationError as exc:
    error = exc.errors()[0]
    print(f"strict_type={error['type']} loc={error['loc']} input={error['input']!r}")
```

## 4.2 Validateurs, unions discriminées et typage avancé

Les **validateurs de champ** s'exécutent sur un champ ; `mode="before"` reçoit la valeur brute, `mode="after"` la valeur déjà validée. Les **validateurs de modèle** s'exécutent après validation de tous les champs et peuvent vérifier des invariants croisés (`mode="after"`) ou prétraiter l'ensemble (`mode="before"`). Les validateurs doivent être des `classmethod` (sauf cas particuliers) et lever `ValueError` ou `PydanticCustomError` ; Pydantic transforme l'erreur en `ValidationError` avec un emplacement (`loc`) et un message.

```python
from __future__ import annotations

from typing import Annotated, Literal, Union
from pydantic import BaseModel, Field, TypeAdapter, field_validator, model_validator


class Payment(BaseModel):
    kind: Literal["payment"]
    amount_cents: int = Field(gt=0)
    currency: str

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value

    @field_validator("currency")
    @classmethod
    def known_currency(cls, value: str) -> str:
        if value not in {"EUR", "USD"}:
            raise ValueError("devise non supportee")
        return value


class Refund(BaseModel):
    kind: Literal["refund"]
    payment_id: str
    amount_cents: int = Field(gt=0)
    reason: str | None = None


class OrderEnvelope(BaseModel):
    order_id: str
    events: list[Annotated[Union[Payment, Refund], Field(discriminator="kind")]]

    @model_validator(mode="after")
    def check_refunds(self) -> OrderEnvelope:
        paid = sum(e.amount_cents for e in self.events if isinstance(e, Payment))
        refunded = sum(e.amount_cents for e in self.events if isinstance(e, Refund))
        if refunded > paid:
            raise ValueError("remboursement superieur aux paiements")
        return self


adapter = TypeAdapter(Annotated[Union[Payment, Refund], Field(discriminator="kind")])
event = adapter.validate_python({"kind": "payment", "amount_cents": 1290, "currency": "eur"})
assert isinstance(event, Payment)
print(f"event={type(event).__name__} currency={event.currency} amount={event.amount_cents}")
```

Les **unions discriminées** sont indispensables dès qu'un champ `kind`/`type` existe : elles évitent des messages d'erreur confus et accélèrent la validation. Déclarez le champ discriminant comme `Literal` dans chaque variante. Pour les données hétérogènes sans discriminant naturel, utilisez `TypeAdapter` et testez les cas ambigus ; Pydantic essaie les variantes dans l'ordre et signale les erreurs. `RootModel` sert quand le modèle est une liste ou un scalaire à la racine (`RootModel[list[Item]]`) ; `TypeAdapter` est plus léger pour valider un type sans créer de classe.

Les validateurs ne doivent pas contenir d'appels réseau, d'accès base ou d'effets de bord lents : ils font partie de la validation, doivent être déterministes et rapides. Pour une contrainte qui dépend d'une ressource externe (devise autorisée dans une base, stock disponible), validez la forme dans Pydantic puis faites la vérification métier dans un service, avec une erreur adaptée. Cela garde les modèles testables et réutilisables.

### 4.2.1 Ordre d'exécution des validateurs et lecture des erreurs composées

Pour un champ, Pydantic applique les validateurs `mode="before"` dans l'ordre de déclaration (valeur brute, normalisation), puis le type et les contraintes, puis les validateurs `mode="after"` (valeur convertie). Un `model_validator(mode="before")` reçoit le dictionnaire brut et peut ajouter ou renommer des clés ; un `mode="after"` ne s'exécute que si tous les champs ont réussi. En cas d'échec d'un champ, les validateurs `after` sont sautés : ne placez pas de normalisation indispensable dans un `after` si un champ peut être invalide. Un validateur ne doit pas modifier l'objet reçu en place, car l'appelant peut le partager et l'ordre des appels devient significatif.

Les erreurs de `ValidationError` forment une liste d'entrées `type`, `loc`, `msg`, `input` et parfois `ctx`. Pour une liste imbriquée, `loc` vaut par exemple `("items", 0, "quantity")` ; pour une union discriminée, il pointe la variante et le champ fautif. Pilotez la logique avec `type` et `loc`, jamais avec `msg` qui change selon la version. Le script suivant trace l'ordre des validateurs et montre que l'échec d'un champ saute le validateur de modèle.

```python
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

trace: list[str] = []


class Line(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

    @field_validator("sku", mode="before")
    @classmethod
    def strip_sku(cls, value: object) -> object:
        trace.append("before:sku")
        return value.strip() if isinstance(value, str) else value

    @field_validator("sku", mode="after")
    @classmethod
    def check_sku(cls, value: str) -> str:
        trace.append("after:sku")
        if not value:
            raise ValueError("sku vide")
        return value

    @model_validator(mode="after")
    def check_quantity(self) -> "Line":
        trace.append("model:after")
        return self


line = Line.model_validate({"sku": " SKU-A ", "quantity": 2})
print(f"sku={line.sku!r} ordre={trace}")
try:
    Line.model_validate({"sku": "  ", "quantity": 2})
except ValidationError as exc:
    first = exc.errors()[0]
    print(f"erreur_loc={first['loc']} type={first['type']}")
```

Un validateur doit lever `ValueError` ou `PydanticCustomError` : une `TypeError` ou exception inattendue peut remonter et masquer l'erreur de champ. Pour un invariant croisé (total, cohérence de dates), vérifiez qu'il intervient après toutes les normalisations, sinon le résultat dépend de l'ordre des validateurs.

## 4.3 Erreurs, sérialisation, schéma et configuration

`ValidationError` expose `errors()` : une liste de dictionnaires avec `type`, `loc`, `msg`, `input`, `ctx` (selon le cas). Pour une API, convertissez ces erreurs en réponse structurée (code, champ, message) sans exposer de détails internes ou de valeurs sensibles. Ne loguez pas l'entrée complète en cas d'erreur si elle peut contenir des données personnelles ; loggez le type d'erreur, l'emplacement et un identifiant de corrélation. Pour un fichier de données, produisez un rapport par ligne avec les numéros de ligne et poursuivez le traitement si le métier l'exige.

```python
from pydantic import BaseModel, Field, ValidationError


class RefundRequest(BaseModel):
    payment_id: str
    amount_cents: int = Field(gt=0)


try:
    RefundRequest.model_validate({"payment_id": "p-1", "amount_cents": -5, "extra": "x"})
except ValidationError as exc:
    for error in exc.errors():
        print(error["loc"], error["type"], error["msg"])
```

La sérialisation : `model_dump()` renvoie un `dict` Python, `model_dump_json()` une chaîne JSON. Les options `exclude`, `exclude_none`, `exclude_unset`, `by_alias`, `mode="json"` contrôlent le résultat ; `model_dump(mode="json")` convertit les dates, `Decimal` et autres types en valeurs JSON. Pour une API, définissez un modèle de réponse distinct du modèle d'entrée : ne renvoyez pas les champs internes, les secrets ou les champs non demandés. Les alias permettent de mapper un contrat externe (`orderId`) vers un nom Python (`order_id`) sans polluer le domaine ; utilisez `Field(alias="orderId")` et `populate_by_name=True` si vous voulez accepter les deux.

`model_json_schema()` génère un JSON Schema, utile pour documenter une API, générer un client ou valider un contrat dans une autre langue. Vérifiez que les contraintes et descriptions sont présentes, et versionnez le schéma si des consommateurs en dépendent. Pour les champs calculés, `@computed_field` les inclut dans la sérialisation et le schéma ; ils ne sont pas acceptés en entrée : ne les utilisez pas pour recevoir une valeur du client.

Pour la **configuration**, `pydantic-settings` étend Pydantic avec `BaseSettings` et `SettingsConfigDict` : variables d'environnement, fichier `.env`, préfixe, secrets (`SecretStr`), validation au démarrage. Une configuration invalide doit faire échouer le démarrage avec un message clair, pas provoquer une erreur obscure au milieu d'une requête. Ne loggez jamais les valeurs de `SecretStr` directement ; affichez `**********` et contrôlez les traces.

```python
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    database_url: str
    api_token: SecretStr
    max_batch_size: int = 500
```

### 4.3.1 Copies, mutations et champs fournis : les portes dérobées de la validation

Pydantic valide lors de la construction (`model_validate`, `model_validate_json`) et lors de l'affectation d'attribut seulement si `validate_assignment=True`. Deux méthodes échappent volontairement à cette règle : `model_copy(update={...})` fait une copie superficielle et remplace les champs sans revalider les valeurs, et `model_construct(...)` construit une instance sans validation ni coercition. Elles sont utiles pour cloner un objet avec un champ déjà validé ou reconstruire un modèle depuis une base de confiance, mais elles ne doivent jamais traiter une entrée externe. Utilisez plutôt `Model.model_validate({**model.model_dump(), "champ": nouvelle_valeur})` lorsque la mise à jour vient de l'extérieur, ou un modèle `frozen=True` pour rendre l'état immuable. Autre piège : `model_copy` ne copie pas profondément les listes et dictionnaires imbriqués ; modifier `copie.items.append(...)` peut changer l'original. Pour un objet partagé entre tâches ou threads, copiez explicitement avec `copy.deepcopy` ou rendez les collections immuables.

`model_fields_set` indique quels champs ont été réellement fournis à la validation, par opposition aux valeurs prises par défaut. C'est la base de `model_dump(exclude_unset=True)` pour un PATCH : envoyer `{"note": null}` doit distinguer « remettre à null » de « ne pas toucher au champ », ce que `model_dump(exclude_none=True)` ne fait pas. Attention : un champ avec une valeur par défaut et `validate_default=True` est validé même s'il n'est pas fourni, et un `default_factory` produit une nouvelle valeur par instance (Pydantic copie aussi les valeurs par défaut mutables, contrairement au piège dataclass).

```python
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Account(BaseModel):
    owner: str
    balance: int = Field(default=0, ge=0)


account = Account.model_validate({"owner": "alice"})
print(f"fournis={sorted(account.model_fields_set)}")
print(f"partiel={account.model_dump(exclude_unset=True)}")

copied = account.model_copy(update={"balance": -5})
print(f"copie_sans_validation={copied.balance}")

class Guarded(BaseModel):
    model_config = ConfigDict(validate_assignment=True)
    balance: int = Field(ge=0)


guarded = Guarded(balance=10)
try:
    guarded.balance = -1
except ValidationError as exc:
    print(f"affectation_refusee={exc.errors()[0]['type']}")
print(f"construct_sans_validation={Account.model_construct(owner='bob', balance=-99).balance}")
```

### 4.3.2 Secrets, erreurs et sérialisation : ce qui fuit dans les logs

`SecretStr` masque la valeur dans `repr`, `str` et la sérialisation JSON par défaut, mais ce n'est pas un coffre-fort : l'objet contient le secret en clair et `get_secret_value()` le rend à qui l'appelle. Ne le mettez pas dans un `model_dump()` destiné à un log sans contrôle, ne l'interpolez pas dans une f-string, et ne l'ajoutez pas à une réponse d'API. Deux fuites moins évidentes existent : `ValidationError.errors()` inclut dans `input` la valeur reçue, potentiellement un mot de passe ou un jeton en cas d'échec de validation ; et `model_dump(mode="json")` masque les champs `SecretStr`, mais un sérialiseur personnalisé ou un `dict()` récursif peut l'exposer. Avant de journaliser ou de renvoyer une erreur, extrayez uniquement `type`, `loc` et un message générique, sans `input` ni `ctx` brut.

Séparez les modèles d'entrée et de sortie : un modèle d'entrée peut contenir un `password` ou un jeton, un modèle de réponse ne déclare que les champs publics (`id`, `status`, `created_at`). N'utilisez pas `exclude={"password"}` comme unique défense dispersée dans chaque route : un champ ajouté plus tard risque d'être exposé par défaut. `Field(exclude=True)` et `ConfigDict(extra="forbid")` limitent la surface, mais le contrat de réponse reste la garantie principale. Pour les erreurs d'API, `exc.error_count()` et la liste `loc`/`type` suffisent à guider le client sans révéler le contenu.

```python
from pydantic import BaseModel, Field, SecretStr, ValidationError


class Credentials(BaseModel):
    username: str
    password: SecretStr = Field(min_length=8)


creds = Credentials(username="alice", password="s3cr3t-value")
print(f"str={creds.password} json={creds.model_dump_json()}")
print(f"valeur_reelle={creds.password.get_secret_value() == 's3cr3t-value'}")
print(f"schema_password={Credentials.model_json_schema()['properties']['password']['type']}")

try:
    Credentials.model_validate({"username": "alice", "password": "court"})
except ValidationError as exc:
    first = exc.errors()[0]
    print(f"type={first['type']} loc={first['loc']} input_expose={'court' in repr(first)}")
```

Le dernier `print` montre que `input` contient la valeur refusée : c'est acceptable dans un log interne contrôlé avec un identifiant de corrélation, pas dans une réponse HTTP ni dans un système où les logs sont largement accessibles. Pour un message utilisateur, écrivez « mot de passe trop court (minimum 8) » sans recopier la saisie.

> **Erreur de débutant** : laisser `extra="ignore"` (valeur par défaut) sur un événement externe, accepter la coercition laxiste (`"1"` devient `1`) sans le vouloir, ou recopier `error["input"]` dans un log ou une réponse HTTP. Un champ inconnu ou une valeur mal typée doit être refusé explicitement (`extra="forbid"`, mode strict ou contraintes `Field`), et les erreurs doivent exposer `loc` et `type`, pas le contenu brut du secret.

> **En production / DevOps** : validez toutes les entrées à la frontière, appliquez des limites de taille et de profondeur avant `model_validate_json`, séparez le modèle de requête du modèle de réponse, et chargez la configuration au démarrage avec `pydantic-settings` pour échouer immédiatement si elle est invalide. `SecretStr` masque l'affichage, mais n'est pas un coffre : ne loguez jamais la valeur en clair et n'appelez `get_secret_value()` qu'au point d'utilisation.

> **À savoir expliquer** : la différence entre un validateur `before` et `after`, pourquoi une union discriminée produit de meilleures erreurs qu'une union simple, pourquoi `model_dump(mode="json")` diffère de `model_dump()`, et pourquoi `SecretStr` ne suffit pas à protéger une clé compromise.

## 4.4 TP 4 — Valider des événements JSON

**Objectif** : définir un contrat de commande, normaliser une devise, refuser les champs inconnus, produire des erreurs exploitables et valider une union discriminée.

```python
from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1, max_length=32)
    quantity: int = Field(gt=0, le=100)
    unit_price_cents: int = Field(ge=0)


class OrderCreated(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    event_id: str = Field(min_length=1)
    order_id: str = Field(min_length=1)
    currency: Literal["EUR", "USD"]
    items: list[LineItem] = Field(min_length=1)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_total(self) -> OrderCreated:
        if self.total_cents > 10_000_000:
            raise ValueError("montant de commande trop eleve")
        return self

    @property
    def total_cents(self) -> int:
        return sum(item.quantity * item.unit_price_cents for item in self.items)


class PaymentEvent(BaseModel):
    kind: Literal["payment"]
    order_id: str
    amount_cents: int = Field(gt=0)


class RefundEvent(BaseModel):
    kind: Literal["refund"]
    order_id: str
    amount_cents: int = Field(gt=0)
    reason: str | None = None


Event = Annotated[Union[PaymentEvent, RefundEvent], Field(discriminator="kind")]
adapter = TypeAdapter(Event)

payload = """
{
  "event_id": "evt-1",
  "order_id": "cmd-1042",
  "currency": " eur ",
  "items": [
    {"sku": "SKU-A", "quantity": 2, "unit_price_cents": 1290},
    {"sku": "SKU-B", "quantity": 1, "unit_price_cents": 450}
  ]
}
"""
order = OrderCreated.model_validate_json(payload)
print(f"commande={order.order_id} devise={order.currency} total={order.total_cents}")

bad_payload = """
{
  "event_id": "evt-2",
  "order_id": "cmd-1043",
  "currency": "GBP",
  "items": [{"sku": "SKU-A", "quantity": 0, "unit_price_cents": 100, "extra": true}]
}
"""
try:
    OrderCreated.model_validate_json(bad_payload)
except ValidationError as exc:
    locs = sorted(".".join(str(part) for part in err["loc"]) for err in exc.errors())
    print(f"erreurs={len(locs)} locs={locs}")

payment = adapter.validate_python({"kind": "payment", "order_id": "cmd-1042", "amount_cents": 3030})
refund = adapter.validate_python({"kind": "refund", "order_id": "cmd-1042", "amount_cents": 500})
print(f"evenements={type(payment).__name__},{type(refund).__name__}")
print(f"json_schema_champs={len(OrderCreated.model_json_schema()['properties'])}")
```

**Lecture pas à pas du TP et ce qu'il faut observer** :

- **Étape 1 — normalisation** : le payload contient `"currency": " eur "`. Le `field_validator("currency", mode="before")` s'exécute avant la contrainte `Literal` : il fait `strip().upper()` et rend `"EUR"`, qui satisfait alors le `Literal`. Si le validateur était en `mode="after"`, le `Literal` aurait déjà échoué sur `" eur "` et le `after` ne serait jamais appelé. Le résultat attendu `devise=EUR` montre que la normalisation est bien dans la phase `before`.
- **Étape 2 — erreurs multiples** : le second payload cumule `currency="GBP"` (violation du `Literal`), `quantity=0` (violation de `Field(gt=0)`) et `extra=true` dans l'élément (violation de `extra="forbid"`). Pydantic collecte les erreurs par champ au lieu de s'arrêter à la première ; `err["loc"]` permet de reconstruire `items.0.quantity`, etc. Le nombre exact d'erreurs et l'ordre peuvent dépendre de la version, mais chaque emplacement doit pointer le bon champ et ne jamais masquer une erreur derrière un message générique.
- **Étape 3 — union discriminée** : `adapter.validate_python(...)` choisit `PaymentEvent` ou `RefundEvent` à partir de `kind`. Sans discriminant, Pydantic essaierait les deux modèles et pourrait produire une erreur confuse ou accepter la mauvaise variante. Pour un `kind` inconnu, l'erreur doit mentionner le champ `kind` et les valeurs autorisées, pas un échec obscur dans `amount_cents`.
- **Étape 4 — schéma** : `OrderCreated.model_json_schema()["properties"]` doit contenir les champs déclarés (et non les propriétés calculées comme `total_cents` sauf ajout de `@computed_field`). Comparez ce schéma au contrat attendu avant de l'exposer à un client ; un schéma qui contient `password` ou un champ interne est une fuite de conception.
- **Étape 5 — parseur par lot** : `parse_orders` doit isoler chaque ligne : `model_validate_json` dans un `try/except ValidationError`, conserver le modèle valide et le stocker avec un rapport `{"line": ..., "errors": [...]}` sans recopier `input` s'il peut contenir un secret. Une ligne invalide ne doit pas annuler les autres. Testez une ligne valide, une ligne avec un champ en trop et une ligne avec un JSON mal formé (l'erreur peut alors être une `ValidationError` ou une erreur de parsing selon l'appel) : le comportement de lot doit être décidé et documenté.

**Travail demandé** :

1. Pourquoi `currency: " eur "` devient-il `"EUR"` ? À quel moment le validateur intervient-il par rapport à la validation `Literal` ?
2. Ajoutez une contrainte `pattern` sur `sku` et un champ optionnel `coupon` avec une longueur maximale. Vérifiez le JSON Schema généré.
3. Modifiez `OrderCreated` pour accepter un alias externe `orderId` et produire `order_id` en sortie. Quelles options de `ConfigDict` sont nécessaires ?
4. Ajoutez une variante `CancelledEvent` à l'union discriminée avec un champ `reason` obligatoire. Testez un événement de `kind` inconnu : que contient l'erreur ?
5. Écrivez une fonction `parse_orders(lines: Iterable[str]) -> tuple[list[OrderCreated], list[dict[str, object]]]` qui valide chaque ligne JSON, retourne les modèles valides et un rapport d'erreurs sans s'arrêter à la première ligne invalide.

**Résultat attendu** : `commande=cmd-1042 devise=EUR total=3030`, puis `erreurs=3 locs=...` (les trois erreurs sont la devise `GBP`, la quantité `0` et le champ `extra` interdit), `evenements=PaymentEvent,RefundEvent`, et un nombre de champs du schéma cohérent avec votre modèle. Les emplacements exacts dépendent de l'ordre de validation et de la version de Pydantic ; l'important est de vérifier que chaque erreur pointe le bon champ et que les données valides sont normalisées.

### Dépannage

- **`ValidationError` avec `extra_forbidden`** : un champ inconnu est présent ; soit le contrat doit l'accepter (`extra="ignore"` ou champ explicite), soit le client est fautif.
- **Une date ou un entier est refusé en mode `strict=True`** : Pydantic ne fait plus de coercition ; adaptez le mode de validation (`model_validate_json` vs Python) ou convertissez explicitement.
- **Un validateur `after` ne voit pas les champs modifiés par un autre validateur** : l'ordre d'exécution suit l'ordre de déclaration des champs et des validateurs ; préférez un `model_validator(mode="after")` pour les invariants croisés.
- **`EmailStr` échoue à l'import** : installez `email-validator` ou utilisez une validation `str` avec un validateur explicite.

## 4.5 Quiz

1. Quelles sont les quatre responsabilités d'un modèle Pydantic à la frontière ?
2. Quelle différence entre `field_validator(mode="before")` et `mode="after"` ?
3. Pourquoi une union discriminée est-elle préférable à une union simple ?
4. Pourquoi ne pas mettre un appel HTTP dans un validateur Pydantic ?
5. Quels risques y a-t-il à sérialiser directement le modèle d'entrée dans la réponse d'une API ?

> **À retenir**
> Pydantic v2 est la **porte d'entrée validante** du programme : il transforme des données incertaines en modèles fiables, avec des erreurs localisées et un schéma. Gardez les validateurs purs et rapides, utilisez les unions discriminées, séparez les modèles d'entrée et de sortie, et laissez le domaine aux dataclasses et aux objets métier.

# Module 5 — Données avec pandas (et alternatives)

> **Objectifs**
>
> - Concevoir un pipeline de données avec un schéma explicite, une étape de validation et une quarantaine des lignes invalides.
> - Maîtriser les opérations pandas essentielles : types, index, sélection, nettoyage, jointures, agrégations et séries temporelles.
> - Éviter les pièges de performance et de sémantique : copies/views, `iterrows`, types objet, valeurs manquantes, jointures silencieuses.
> - Écrire et relire des fichiers Parquet avec PyArrow, et situer Polars et DuckDB comme alternatives.
> - Réaliser le TP 5 : ETL pandas avec validation Pydantic, agrégation et stockage Parquet.

**Durée** : 5 h · **Prérequis** : modules 2 à 4, notions de tableaux et de SQL · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 2 à 4 ; savoir manipuler une liste et un dictionnaire, écrire une fonction Python, lire une requête SQL simple (`SELECT`, `WHERE`, `GROUP BY`, `JOIN`) et comprendre qu'une date stockée sans fuseau est ambiguë. Vous devez aussi avoir déjà ouvert un CSV dans un tableur ou avec `csv.DictReader` et suivi un en-tête de colonnes.

Vocabulaire à fixer avant de manipuler pandas :

- **DataFrame / Series / Index** : un DataFrame est un tableau à colonnes nommées et typées ; une Series est une colonne étiquetée ; l'Index identifie les lignes. Un DataFrame combine des tableaux NumPy contigus par colonne et un index aligné.
- **Dtype** : type de stockage d'une colonne (`int64`, `float64`, `string`, `category`, `datetime64[ns, UTC]`, `object`). Il détermine la mémoire, les opérations possibles et le traitement des valeurs manquantes.
- **`object`** : dtype fourre-tout qui stocke des pointeurs vers des objets Python. Souple mais lent et imprévisible ; à convertir en type précis dès la lecture.
- **Type nullable** : type qui distingue une valeur d'une absence (`Int64`, `boolean`, `string` avec `pd.NA`). En `int64` classique, une valeur manquante force la colonne en `float64` et transforme les entiers en flottants.
- **Vue / copie** : une vue partage les données avec le DataFrame parent ; une copie est indépendante. Une opération de sélection peut produire l'un ou l'autre selon le cas ; ne modifiez jamais une sous-sélection sans `.copy()` explicite ou, mieux, créez une nouvelle colonne sur la table complète.
- **Vectorisation** : appliquer une opération à toute une colonne en code natif plutôt qu'avec une boucle Python ligne par ligne (`iterrows`). C'est le principal levier de performance.
- **Jointure** : `merge` rapproche deux tables sur une ou plusieurs clés. Précisez `how` (`left`, `inner`, `outer`) et `validate` (`many_to_one`, `one_to_one`...). Une jointure `many_to_many` non voulue multiplie les lignes.
- **Agrégation / granularité** : `groupby` transforme plusieurs lignes en une ligne par groupe. La granularité est la clé utilisée (`region`, `date`) ; un agrégat qui change de granularité doit expliquer les lignes perdues ou ajoutées.
- **Quarantaine** : table ou fichier qui reçoit les lignes invalides avec un motif (champ, règle, ligne d'origine) au lieu de les supprimer silencieusement.
- **Idempotence** : relancer le même lot sur les mêmes entrées produit le même résultat sans doubler les lignes ni corrompre les agrégats.
- **Parquet / partition** : format colonnaire typé et compressé, capable de lire seulement les colonnes nécessaires. Une partition est un sous-dossier identifié par une valeur (`date=2026-12-01/`) ; une écriture doit passer par un fichier temporaire et un renommage atomique.
- **UTC / fuseau local** : un instant est stocké en UTC ; une journée métier dans un fuseau comme `Europe/Paris` peut durer 23 ou 25 heures lors des changements d'heure.

**Analogie** : un pipeline de données est une **chaîne de montage avec un contrôle qualité à chaque poste**. L'ingestion reçoit des pièces brutes (CSV, JSON, Parquet) ; la validation trie ce qui passe de ce qui part au rebut avec une étiquette ; la transformation assemble des tables ; le stockage emballe en Parquet ; le contrôle final compare les compteurs d'entrée et de sortie. Si le rebut disparaît sans étiquette, les totaux baissent et personne ne sait pourquoi.

```text
source brute (CSV/JSON/API)
        │
        ▼
 ingestion ──▶ lignes brutes (types incertains)
        │
        ▼
 validation Pydantic ──┬─▶ rejets + motif ──▶ quarantaine
        │              │
        ▼              └─▶ compteurs (lus, valides, rejetés)
 normalisation (devises, dates UTC, unités, doublons)
        │
        ▼
 transformation (jointures validées, groupby, agrégats)
        │
        ▼
 écriture atomique Parquet (partition + manifeste)
        │
        ▼
 contrôles : volumes, schéma, unicité, totaux, fraîcheur, seuil de rejet
```

Un **DataFrame** est un tableau étiqueté : lignes, colonnes nommées, types par colonne et index. pandas est la bibliothèque historique de manipulation tabulaire en Python ; Polars propose une API paresseuse et multi-thread avec des expressions explicites ; DuckDB offre du SQL analytique embarqué sur des fichiers Parquet/CSV ; PyArrow fournit le format colonnaire et le format Parquet, devenu standard pour stocker des données analytiques. Le choix dépend de la taille, de l'écosystème, des compétences et du besoin de SQL ou de streaming. Pour des tables de quelques millions de lignes, pandas reste très productif ; pour des volumes plus importants ou des pipelines paresseux, Polars ou DuckDB peuvent réduire la mémoire et accélérer les traitements.

Un pipeline de données fiable distingue **ingestion**, **validation**, **transformation**, **stockage** et **contrôle**. L'ingestion lit des sources hétérogènes (CSV, JSON, API, Parquet) sans supposer leur propreté. La validation applique un schéma et des règles métier, sépare les lignes valides des lignes rejetées avec un motif, et échoue explicitement si le taux d'erreur dépasse un seuil. La transformation produit des tables dérivées déterministes ; le stockage écrit dans un format typé et compressé (souvent Parquet) avec une convention de nommage et de partition ; le contrôle vérifie volumes, fraîcheur, unicité, plage de valeurs et cohérence entre tables.

La **qualité des données** n'est pas un contrôle a posteriori : elle se conçoit. Définissez pour chaque colonne son type, son unité (centimes vs euros, UTC vs local), sa nullabilité, ses valeurs autorisées, sa clé primaire et son propriétaire. Un DataFrame sans schéma est une dette : une colonne `amount` peut contenir des euros, des centimes, des chaînes vides ou `NaN` sans que rien ne le signale. Le **data contract** est la version explicite de ces attentes entre le producteur et le consommateur ; il peut être documenté en YAML, validé par Pydantic et testé en CI.

Un pipeline doit être **idempotent** : relancer le traitement d'un même lot ne doit pas doubler les lignes ni corrompre les agrégats. Pour cela, utilisez des clés uniques, des partitions par date, des écritures atomiques (fichier temporaire puis renommage), des suppressions/remplacements de partition et des contrôles de doublons. Notez aussi l'**observabilité** du pipeline : nombre de lignes lues, valides, rejetées, durée, taille des fichiers, fraîcheur de la dernière partition. Un pipeline silencieux qui perd 30 % des lignes est plus dangereux qu'un pipeline qui échoue.

## 5.1 pandas : types, sélection et pièges

Lisez avec des types explicites quand c'est possible : `pd.read_csv(path, dtype={"order_id": "string", "quantity": "Int64"})`, `parse_dates=["ordered_at"]`. Les types nullable (`Int64`, `Float64`, `boolean`, `string`) gèrent les valeurs manquantes sans transformer un entier en flottant. Les colonnes `object` sont un fourre-tout lent et imprévisible : convertissez les dates en `datetime64[ns, UTC]`, les catégories en `category` si elles sont répétitives, les montants en entiers de centimes ou `Decimal` selon le besoin. Pour les montants financiers, évitez les flottants pour les calculs exacts : utilisez des centimes entiers ou `Decimal`.

La sélection utilise `.loc` (étiquettes) et `.iloc` (positions). Une opération filtrée renvoie une **copie** ou une **vue** selon le cas ; modifier une vue produit un `SettingWithCopyWarning` et un comportement surprenant. Utilisez `.copy()` quand vous modifiez un sous-ensemble, ou mieux, créez une nouvelle colonne sur le DataFrame complet avec une expression vectorisée. Les boucles `iterrows()` sont lentes et perdent les types ; préférez les opérations vectorielles, `map`, `assign`, `merge`, `groupby` et, pour les cas complexes, une fonction appliquée sur des tableaux NumPy ou une conversion en Polars/DuckDB.

Les opérations clés :

```python
import pandas as pd

orders = pd.DataFrame({
    "order_id": ["o1", "o2", "o3"],
    "customer_id": ["c1", "c2", "c1"],
    "region": ["eu", "us", "eu"],
    "quantity": [2, 1, 3],
    "unit_price_cents": [1290, 9900, 1500],
})
customers = pd.DataFrame({
    "customer_id": ["c1", "c2"],
    "segment": ["fidele", "nouveau"],
})

orders = orders.assign(
    revenue_cents=orders["quantity"] * orders["unit_price_cents"],
    region=orders["region"].str.upper(),
)
by_region = (
    orders.groupby("region", as_index=False)
    .agg(orders=("order_id", "nunique"), revenue_cents=("revenue_cents", "sum"))
    .sort_values("revenue_cents", ascending=False)
)
enriched = orders.merge(
    customers[["customer_id", "segment"]],
    on="customer_id",
    how="left",
    validate="many_to_one",
)
print(enriched[["order_id", "segment", "revenue_cents"]].to_dict("records"))
```

**Jointures** : précisez `how` (`left`, `inner`, `outer`), `validate` (`one_to_one`, `many_to_one`, etc.) et vérifiez le nombre de lignes avant/après. Une jointure `many_to_many` non intentionnelle multiplie les lignes et fausse les agrégats. **Valeurs manquantes** : `NaN`, `None`, `pd.NA` et `NaT` se comportent différemment selon les types ; décidez si une valeur manquante est une erreur, une valeur à imputer ou une catégorie (`"inconnu"`). **Temps** : stockez en UTC, convertissez à l'affichage, attention aux changements d'heure et aux fuseaux lors des agrégations quotidiennes. **Index** : un index par défaut `RangeIndex` est souvent préférable après lecture ; réservez l'index à des accès par étiquette ou des séries temporelles, et réinitialisez-le avant d'écrire en Parquet.

**Performance** : profilez avant d'optimiser. Les gros gains viennent du choix des types, de la réduction des colonnes lues (`usecols`), du chargement par morceaux (`chunksize`), de la vectorisation, du filtrage précoce et du format Parquet au lieu de CSV. `pd.eval`/`query` peuvent aider sur de grandes expressions, mais restent moins lisibles ; mesurez. Attention à `df.copy()` massif et aux conversions `object -> string` coûteuses. Pour les données qui ne tiennent pas en mémoire, Polars en mode `scan_parquet` + `collect`, DuckDB en SQL ou un moteur distribué (Spark, Dask) sont plus adaptés.

**Lecture pas à pas du bloc pandas.** Ce script construit deux petites tables puis en dérive une table enrichie :

1. `orders = pd.DataFrame({...})` : chaque clé du dictionnaire devient une colonne ; les listes sont alignées par position pour créer les lignes. Les types sont inférés (`int64` pour `quantity`, `object` pour les chaînes). Sur de vraies données, ne laissez pas l'inférence décider des types financiers ou des dates.
2. `customers = pd.DataFrame({...})` : la table de référence des clients, avec `customer_id` comme clé candidate. Elle ne contient qu'une ligne par client, ce qui permettra une jointure `many_to_one`.
3. `orders.assign(revenue_cents=..., region=...)` : construit un **nouveau** DataFrame avec les colonnes existantes plus les colonnes calculées. La multiplication `orders["quantity"] * orders["unit_price_cents"]` est vectorisée : les deux Series sont alignées sur leur index et multipliées en bloc, pas ligne par ligne. `region` devient la version majuscule via `.str.upper()`. L'ancien `orders` n'est pas modifié, ce qui évite les vues ambiguës.
4. `orders.groupby("region", as_index=False)` : crée un objet de regroupement ; `as_index=False` garde la région comme colonne au lieu de la mettre en index. `.agg(orders=("order_id", "nunique"), revenue_cents=("revenue_cents", "sum"))` produit une ligne par région avec deux mesures nommées. `sort_values(..., ascending=False)` trie les groupes par chiffre d'affaires décroissant.
5. `orders.merge(customers[...], on="customer_id", how="left", validate="many_to_one")` : chaque commande conserve sa ligne et reçoit le `segment` du client. `how="left"` garantit qu'aucune commande n'est perdue si le client manque ; le segment serait alors `NaN`. `validate="many_to_one"` vérifie que la table de droite n'a pas de doublon sur `customer_id` : sinon `merge` lève une erreur au lieu de multiplier les commandes.
6. `.to_dict("records")` : convertit uniquement les colonnes sélectionnées en liste de dictionnaires. Sur un gros DataFrame, cette conversion matérialise des objets Python ; réservez-la à l'affichage ou à un petit résultat.

**À observer** : remplacez `validate="many_to_one"` par `validate="many_to_many"` et dupliquez une ligne client : le nombre de lignes augmente. Ajoutez une ligne avec `region=None` et faites un `groupby` sans `dropna=False` : sa commande disparaît du total. Ces deux essais sont le meilleur début de débogage d'un écart de chiffre d'affaires.

### 5.1.1 Pourquoi les types et les copies changent la mémoire et les résultats

Un DataFrame pandas est un ensemble de tableaux NumPy alignés sur un index : chaque colonne a un dtype unique et occupe un bloc contigu, ce qui rend les opérations vectorielles rapides mais impose des conversions dès qu'une valeur ne rentre pas dans le dtype. Un `int64` coûte 8 octets par ligne, donc 1 million de lignes ≈ 8 Mo ; un `float64` également 8 Mo ; un `bool` 1 octet. Une colonne `object` ne stocke que des pointeurs (8 octets par ligne) vers des objets Python : chaque chaîne a son propre en-tête d'environ 50 octets, si bien que 100 000 chaînes répétées peuvent dépasser 5 Mo alors qu'une colonne `category` qui stocke des codes entiers et un dictionnaire de catégories descend vers 0,1 Mo. La différence n'est pas qu'une question de mémoire : `category` et les dtypes numériques permettent aussi les comparaisons vectorisées et les statistiques Arrow.

```python
import pandas as pd

texts = pd.Series(["EU"] * 100_000)
category = texts.astype("category")
print(f"object_bytes={texts.memory_usage(deep=True)}")
print(f"category_bytes={category.memory_usage(deep=True)}")
plain = pd.Series([1, None, 3], dtype="float64")
nullable = plain.astype("Int64")
print(f"float_dtype={plain.dtype} valeurs={plain.tolist()}")
print(f"nullable_dtype={nullable.dtype} valeurs={nullable.tolist()}")
```

La gestion des valeurs manquantes découle du dtype. Un entier avec un trou devient `float64` par défaut, donc `1` devient `1.0` et les très grands entiers peuvent perdre de la précision au-delà de 2^53 ; l'extension `Int64` conserve des entiers et une sentinelle `pd.NA`. La sémantique de `NA` est en trois valeurs (`True`, `False`, inconnu) : une comparaison avec `pd.NA` ne renvoie pas `False` mais `pd.NA`, et une condition contenant `NA` peut lever une erreur dans un `if` ou un masque ambigu. Décidez donc par colonne si l'absence est une erreur, une valeur à imputer ou une catégorie explicite, et appliquez `fillna` ou un filtre de rejet avant les agrégats. `groupby` ignore les clés manquantes par défaut (`dropna=True`) : un `NaN` dans la région fait disparaître des lignes du total sans erreur, ce qui est une cause classique d'écart de chiffre d'affaires.

Pour les copies et les vues, retenez le modèle mental suivant : une sélection peut renvoyer une vue partageant le bloc de données ou une copie, selon le type d'indexation et l'opération ; pandas ne garantit pas que vous puissiez modifier une sous-sélection en place. Le `SettingWithCopyWarning` signale une chaîne d'affectation ambiguë, mais son absence ne prouve pas que la modification atteint le DataFrame d'origine. La règle sûre est de ne jamais modifier une tranche filtrée sans `.copy()` explicite, ou mieux de produire une nouvelle colonne sur le DataFrame complet via `.assign()` ou le remplacement d'une colonne avec un masque `.loc[df["colonne"].isna(), "colonne"] = ...`. Les boucles `iterrows()` reconstruisent une `Series` par ligne et perdent le dtype de la colonne ; sur 1 million de lignes, elles sont typiquement des dizaines à des centaines de fois plus lentes qu'une opération vectorisée.

### 5.1.2 Alignement d'index, clés manquantes et agrégats silencieusement amputés

pandas n'opère pas sur des positions pour les `Series` mais sur les **étiquettes d'index** : `s1 + s2` apparie les valeurs portant la même étiquette, pas la même position, et insère `NaN` quand une étiquette manque d'un côté. Deux `Series` issues de filtres différents peuvent donc être désordonnées ou incomplètes sans erreur visible ; le résultat contient des `NaN` qui se propagent dans les sommes suivantes. Avant une soustraction ou une jointure, alignez explicitement avec `reindex`, vérifiez l'unicité de l'index (`index.is_unique`) et décidez si une clé absente doit valoir zéro ou signaler une anomalie. Les index dupliqués sont encore plus traîtres : certaines opérations lèvent une erreur de réindexation, d'autres produisent un produit cartésien de lignes. Un `reset_index(drop=True)` après un filtrage évite de traîner un vieil index incomplet par erreur.

Même logique côté `groupby` : par défaut, les clés manquantes sont supprimées du résultat (`dropna=True`), et avec un dtype `category`, les catégories non observées ne créent pas de ligne sauf `observed=False` (ou `True` selon la version). Une région `NaN` peut ainsi disparaître d'un chiffre d'affaires sans avertissement : le total agrégé baisse alors que les lignes existent. Rendez le comportement explicite dans le code (`dropna=False`, `observed=True`, puis contrôle du nombre de lignes) et comparez toujours la somme des agrégats à la somme de la table source.

```python
import pandas as pd

orders = pd.Series([1000, 2000], index=["o1", "o2"])
payments = pd.Series([2000, 1000, 500], index=["o2", "o1", "o3"])
naive = orders - payments
aligned = orders.reindex(payments.index, fill_value=0) - payments
print(f"index_brut={naive.to_dict()}")
print(f"index_aligne={aligned.to_dict()}")

rows = pd.DataFrame({
    "region": ["EU", "EU", None, "US"],
    "amount_cents": [100, 200, 300, 400],
})
print(f"total_source={int(rows['amount_cents'].sum())}")
print(f"total_groupby_defaut={int(rows.groupby('region')['amount_cents'].sum().sum())}")
print(f"groupby_avec_na={rows.groupby('region', dropna=False)['amount_cents'].sum().to_dict()}")
```

Le deuxième bloc illustre l'écart `1000` contre `700` : 300 centimes ont disparu du `groupby` par défaut. Ce type de perte silencieuse est plus difficile à détecter qu'une exception ; intégrez systématiquement un contrôle de conservation des totaux entre entrée et sortie d'agrégation.

## 5.2 Polars, DuckDB, Parquet et architecture de pipeline

**Polars** utilise des expressions paresseuses (`pl.scan_parquet(...).filter(...).group_by(...).collect()`) et un moteur multi-thread. Il évite les index et les pièges de copies de pandas ; son API est différente mais très lisible pour les transformations analytiques. **DuckDB** exécute du SQL sur des fichiers locaux (`SELECT region, sum(...) FROM 'orders/*.parquet' GROUP BY region`) et s'intègre bien avec pandas via Arrow. **Parquet** stocke les colonnes avec leurs types, compressées, avec des statistiques qui permettent le *predicate pushdown* ; préférez-le au CSV pour les données intermédiaires et les archives. `PyArrow` fournit les types (`int64`, `string`, `timestamp[ns, tz=UTC]`, `decimal128`) et permet de contrôler le schéma à l'écriture.

Un pipeline typique :

1. **Lire** la source brute sans la modifier, en conservant le fichier original (ou sa référence) pour l'audit.
2. **Valider** chaque ligne avec un modèle Pydantic ou un schéma explicite ; séparer les rejets dans une table de quarantaine avec le motif et l'identifiant de lot.
3. **Normaliser** (devises, dates, unités, noms de colonnes) et **dédupliquer** selon une clé métier et un ordre de priorité documenté.
4. **Transformer** en tables analytiques (faits, dimensions, agrégats) avec des jointures validées et des règles métier testées.
5. **Écrire** en Parquet dans une partition (`date=YYYY-MM-DD/`) via un fichier temporaire et un renommage atomique ; mettre à jour un manifeste ou une table de contrôle.
6. **Contrôler** les volumes, la fraîcheur, les schémas et les agrégats ; alerter si le taux de rejet ou la variation dépasse un seuil.

Pour les **contrats de données**, définissez les colonnes obligatoires, les types, les plages, les valeurs autorisées, l'unicité et les règles de qualité. Les tests de pipeline doivent couvrir les cas normaux, les lignes invalides, les doublons, les valeurs nulles, les fuseaux horaires et les changements de schéma (colonne ajoutée, renommée, supprimée). Un pipeline qui échoue sur une colonne renommée est préférable à un pipeline qui produit silencieusement des zéros.

### 5.2.1 Diagnostiquer un écart de totaux entre deux tables

Un écart de total n'est presque jamais un bug de `sum` : c'est une différence de périmètre ou de granularité. Procédez dans un ordre stable qui isole les causes plutôt que de comparer les sommes globales. Vérifiez d'abord que le motif de filtre est le même (bornes de dates incluses/exclues, fuseau, statuts, pays), puis le nombre de lignes à chaque étape et l'unicité de la clé avant toute jointure. Une jointure `many_to_one` validée garantit qu'une ligne de gauche n'est pas multipliée, mais une clé en double à droite la fait échouer explicitement, ce qui vaut mieux qu'un doublement silencieux. Ensuite contrôlez les clés orphelines dans les deux sens : une ligne de commande dont la commande n'existe pas, ou une commande sans ligne, doit apparaître comme un écart d'appariement et non disparaître dans un `inner join`. Enfin, regardez les types et les arrondis (centimes vs euros, `float` vs `int`), les devises mélangées et les lignes nulles supprimées par un agrégat.

Le script ci-dessous fait cette réconciliation en réagrégeant d'abord la table de détail à la granularité de la table de référence, puis en comparant les deux avec une jointure externe et un indicateur. La ligne orpheline `o4` remonte avec un écart de -500, exactement là où un `inner join` l'aurait fait disparaître. En production, encapsulez ce contrôle dans une fonction qui retourne un rapport (clés manquantes, doublons, deltas au-delà d'une tolérance) et testez-le avec un jeu contenant volontairement un orphelin et un montant faux.

```python
import pandas as pd

orders = pd.DataFrame({"order_id": ["o1", "o2", "o3"], "revenue_cents": [1000, 2000, 3000]})
lines = pd.DataFrame({
    "order_id": ["o1", "o1", "o2", "o3", "o4"],
    "amount_cents": [400, 600, 2000, 3000, 500],
})
line_totals = lines.groupby("order_id", as_index=False)["amount_cents"].sum()
joined = orders.merge(line_totals, on="order_id", how="outer", indicator=True)
joined["delta_cents"] = joined["revenue_cents"].fillna(0) - joined["amount_cents"].fillna(0)
print(f"lignes={len(joined)} hors_appariement={int((joined['_merge'] != 'both').sum())}")
print(joined.loc[joined["delta_cents"] != 0, ["order_id", "delta_cents"]].to_dict("records"))
```

Sur de gros volumes, ce diagnostic se fait idéalement en SQL (DuckDB ou moteur de l'entrepôt) avec des `GROUP BY` et des `FULL OUTER JOIN`, et seuls les écarts sont rapatriés dans pandas pour l'enquête. Gardez le même ordre de tri ou triez explicitement les résultats avant comparaison : comparer deux agrégats dont l'ordre des clés diffère produit des faux écarts dans un diff naïf.

### 5.2.2 Temps, fuseaux et journées de 23 ou 25 heures

Stockez les instants en UTC (`datetime64[ns, UTC]`) et convertissez vers le fuseau métier uniquement au moment de l'affichage ou du découpage par jour local. Une journée civile en `Europe/Paris` ne dure pas toujours 24 heures : le passage à l'heure d'été supprime une heure (23 h le 29 mars 2026) et le retour à l'heure d'hiver en ajoute une (25 h le 25 octobre 2026). Si vous divisez un total quotidien par 86 400 secondes, vous surestimez ou sous-estimez le débit de 4 % environ ces jours-là ; pour un SLA ou une facturation horaire, calculez la durée réelle entre les bornes converties en UTC. De même, un événement à `23:30 UTC` le 24 décembre appartient au 25 décembre en heure de Paris (UTC+1) : grouper sur la date UTC déplace les ventes de fin de soirée vers le mauvais jour.

Attention aux heures locales ambiguës lors du retour à l'heure d'hiver (02:30 peut exister deux fois, `fold=0` ou `1`) et inexistantes au printemps. Pour les agrégats, le découpage se fait en général sur l'instant UTC puis conversion de la clé de jour ; pour une règle métier « journée du magasin », fixez explicitement le fuseau et documentez le traitement des heures limites. Les opérations de conversion coûtent du CPU : convertissez une colonne entière avec `.dt.tz_convert(...)` plutôt que ligne par ligne dans une boucle Python.

```python
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

paris = ZoneInfo("Europe/Paris")
spring_start = datetime(2026, 3, 29, 0, tzinfo=paris).astimezone(timezone.utc)
spring_end = datetime(2026, 3, 30, 0, tzinfo=paris).astimezone(timezone.utc)
fall_start = datetime(2026, 10, 25, 0, tzinfo=paris).astimezone(timezone.utc)
fall_end = datetime(2026, 10, 26, 0, tzinfo=paris).astimezone(timezone.utc)
instant = datetime(2026, 12, 24, 23, 30, tzinfo=timezone.utc)
local = instant.astimezone(paris)
print(f"printemps_h={(spring_end - spring_start) / timedelta(hours=1):.0f}")
print(f"automne_h={(fall_end - fall_start) / timedelta(hours=1):.0f}")
print(f"date_utc={instant.date()} date_locale={local.date()} heure_locale={local:%H:%M}")
```

> **Erreur de débutant** : modifier une sous-sélection pandas sans `.copy()` (`SettingWithCopyWarning`), faire un `inner join` sans vérifier qu'aucune ligne ne disparaît, stocker de l'argent en `float`, lire un CSV sans types ni dates, ou relancer un pipeline qui ajoute les mêmes lignes une seconde fois. Lisez avec des dtypes explicites, validez `how` et `validate` dans `merge`, travaillez en centimes ou `Decimal`, et rendez chaque écriture idempotente.

> **En production / DevOps** : matérialisez un data contract (types, unités, clés, nullabilité), envoyez les lignes invalides en quarantaine avec leur motif, comptez les volumes avant/après chaque étape et écrivez Parquet dans un fichier temporaire puis `os.replace` pour éviter une partition tronquée. Convertissez les dates en UTC, partitionnez par date métier et vérifiez unicité, totaux et fraîcheur avant de publier une partition.

> **À savoir expliquer** : la différence entre vue et copie dans pandas, pourquoi un type nullable évite de transformer un entier en flottant, pourquoi un `groupby` change la granularité, pourquoi un `inner join` peut faire baisser les totaux sans erreur, et pourquoi une écriture atomique est nécessaire dans un pipeline relancé.

## 5.3 TP 5 — ETL pandas, validation Pydantic et Parquet

**Objectif** : lire un CSV de commandes, valider chaque ligne, agréger le chiffre d'affaires en euros, écrire et relire un Parquet.

```python
from __future__ import annotations

import csv
import tempfile
from datetime import date
from pathlib import Path
from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class RawOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: str = Field(min_length=1)
    customer_id: str = Field(min_length=1)
    region: Literal["EU", "US", "APAC"]
    category: Literal["books", "electronics", "home"]
    quantity: int = Field(gt=0)
    unit_price_cents: int = Field(ge=0)
    currency: Literal["EUR", "USD"]
    ordered_at: date


rows = [
    {"order_id": "o1", "customer_id": "c1", "region": "EU", "category": "books", "quantity": 2, "unit_price_cents": 1290, "currency": "EUR", "ordered_at": "2026-12-01"},
    {"order_id": "o2", "customer_id": "c2", "region": "EU", "category": "electronics", "quantity": 1, "unit_price_cents": 9900, "currency": "USD", "ordered_at": "2026-12-02"},
    {"order_id": "o3", "customer_id": "c3", "region": "US", "category": "books", "quantity": 3, "unit_price_cents": 1500, "currency": "USD", "ordered_at": "2026-12-02"},
    {"order_id": "o4", "customer_id": "c4", "region": "US", "category": "home", "quantity": 0, "unit_price_cents": 4500, "currency": "USD", "ordered_at": "2026-12-03"},
    {"order_id": "o5", "customer_id": "c5", "region": "APAC", "category": "home", "quantity": 1, "unit_price_cents": 4500, "currency": "GBP", "ordered_at": "2026-12-03"},
]

with tempfile.TemporaryDirectory() as tmp:
    tmp_path = Path(tmp)
    csv_path = tmp_path / "orders.csv"
    parquet_path = tmp_path / "orders.parquet"

    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    valid: list[RawOrder] = []
    rejected: list[tuple[int, str]] = []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for line_no, row in enumerate(csv.DictReader(handle), start=2):
            try:
                valid.append(RawOrder.model_validate(row))
            except ValidationError as exc:
                rejected.append((line_no, exc.errors()[0]["loc"][0]))

    df = pd.DataFrame([model.model_dump() for model in valid])
    df["ordered_at"] = pd.to_datetime(df["ordered_at"], utc=True)
    df["revenue_cents"] = df["quantity"] * df["unit_price_cents"]
    rates = {"EUR": 1.0, "USD": 0.92}
    df["revenue_eur_cents"] = (
        df["revenue_cents"] * df["currency"].map(rates)
    ).round().astype("int64")

    by_region = (
        df.groupby("region", as_index=False)
        .agg(orders=("order_id", "nunique"), revenue_eur_cents=("revenue_eur_cents", "sum"))
        .sort_values("region")
    )
    df.to_parquet(parquet_path, index=False, engine="pyarrow")
    reloaded = pd.read_parquet(parquet_path, engine="pyarrow")
    region_summary = ",".join(
        f"{row.region}:{int(row.revenue_eur_cents)}" for row in by_region.itertuples()
    )
    print(f"lignes={len(reloaded)} invalides={len(rejected)} rejets={rejected}")
    print(f"total_eur_cents={int(df['revenue_eur_cents'].sum())}")
    print(f"par_region={region_summary}")
    print(f"parquet_ok={parquet_path.stat().st_size > 0 and len(reloaded.columns) == len(df.columns)}")
```

**Lecture pas à pas du TP et ce qu'il faut observer** :

- **Création du CSV** : `csv.DictWriter` écrit l'en-tête puis chaque dictionnaire. Les dates et montants sont volontairement exportés comme chaînes ; c'est la validation qui les convertira. `line_no` commence à 2 parce que la ligne 1 est l'en-tête : vérifiez cette convention avant de citer des numéros de ligne à un utilisateur.
- **Validation ligne par ligne** : `RawOrder.model_validate(row)` applique le schéma. La ligne `o4` est rejetée sur `quantity` (`0` viole `gt=0`) ; la ligne `o5` est rejetée sur `currency` (`"GBP"` ne satisfait pas `Literal["EUR", "USD"]`). `exc.errors()[0]["loc"][0]` est le premier champ fautif ; le TP actuel perd les autres erreurs de la ligne, ce que le travail demandé invite à corriger en parcourant `errors()`. Le CSV est converti en chaînes par `DictReader`, donc Pydantic en mode laxiste convertit `"2"` en `2` et `"2026-12-01"` en `date` ; en mode strict, il faudra un parseur explicite.
- **DataFrame et dates** : `pd.DataFrame([model.model_dump() for model in valid])` construit la table uniquement à partir des lignes valides. `pd.to_datetime(df["ordered_at"], utc=True)` transforme les dates en `datetime64[ns, UTC]` : l'instant est stocké en UTC, l'affichage local sera une conversion ultérieure.
- **Montants et conversion** : `revenue_cents` est un entier (quantité × prix unitaire en centimes). Le taux est mappé sur `currency`, multiplié, arrondi (`.round()`) puis forcé en `int64`. L'arrondi au centime est ici appliqué **après** la conversion ; une règle métier peut vouloir un entier exact par ligne. Pour le calcul attendu : `2 × 1290 EUR = 2580`, `1 × 9900 USD × 0,92 = 9108`, `3 × 1500 USD × 0,92 = 4140`, total `15828` centimes d'euro, soit `158,28 EUR`. Pourquoi `round()` sur un flottant est ici un choix à surveiller : `9900 * 0.92 = 9108.0`, mais d'autres taux produisent des `.5` ou des erreurs binaires ; pour un système financier, utilisez `Decimal` ou des entiers et documentez l'arrondi.
- **Agrégation** : `groupby("region")` produit une ligne par région présente parmi les lignes valides. `nunique` compte les commandes distinctes ; `sum` additionne les montants. L'ordre est rendu déterministe avec `sort_values("region")`, ce qui permet une comparaison stable dans un test. Ici `EU=11688` (`2580 + 9108`) et `US=4140`.
- **Parquet** : `df.to_parquet(parquet_path, index=False)` écrit les colonnes avec leurs types Arrow ; `index=False` évite d'ajouter l'index de pandas comme colonne. La relecture `pd.read_parquet` vérifie que le fichier est relisible, que le nombre de colonnes correspond et que la taille est non nulle. Un Parquet valide ne prouve pas encore que les totaux sont corrects : c'est le rôle des contrôles de volume et de somme.
- **Quarantaine et seuil** : le travail demandé 1 exige un fichier avec au moins `line_no`, `order_id` et motif ; le travail 5 exige un échec si le taux de rejet dépasse un seuil. Le choix de 10 % est un exemple : en production, fixez-le selon la tolérance métier et le taux historique, testez-le avec un lot normal et un lot volontairement dégradé, et journalisez le nombre de lignes lues/valides/rejetées.

**Travail demandé** :

1. Pourquoi la ligne `o4` et la ligne `o5` sont-elles rejetées ? Ajoutez un fichier de quarantaine CSV contenant l'identifiant de ligne, l'identifiant de commande et le motif d'erreur.
2. Ajoutez une colonne `ordered_month` et un contrôle d'unicité sur `order_id` ; que se passe-t-il si un doublon arrive ?
3. Remplacez le taux de change fixe par une table de taux chargée depuis un fichier ou un modèle Pydantic ; comment testez-vous les arrondis ?
4. Réécrivez l'agrégation avec Polars ou DuckDB (au choix) et comparez le code, la lisibilité et le résultat.
5. Ajoutez un contrôle de qualité : si le taux de rejet dépasse 10 %, le pipeline doit échouer avec un message explicite. Quel seuil choisiriez-vous en production et pourquoi ?

**Résultat attendu** : `lignes=3 invalides=2 rejets=[(5, 'quantity'), (6, 'currency')]`, `total_eur_cents=15828`, `par_region=EU:11688,US:4140`, `parquet_ok=True`. Les rejets pointent la première erreur de chaque ligne ; pour un rapport complet, parcourez toutes les erreurs de `ValidationError`. Le total correspond à 2 × 12,90 EUR + 99,00 USD × 0,92 + 3 × 15,00 USD × 0,92 = 158,28 EUR.

### Dépannage

- **`SettingWithCopyWarning`** : vous modifiez une vue ; faites `.copy()` ou utilisez `.assign()` sur le DataFrame complet.
- **Les montants sont faux** : vérifiez l'unité (centimes vs euros) et le type (float vs int) ; les flottants binaires ne représentent pas exactement les décimales.
- **Parquet échoue sur une colonne `object` hétérogène** : convertissez les colonnes en types Arrow explicites (`string`, `int64`, `timestamp[ns, tz=UTC]`) avant l'écriture.
- **Un fichier CSV a un BOM ou un séparateur différent** : lisez avec `encoding="utf-8-sig"` et `sep=";"` si nécessaire, et validez les noms de colonnes.

## 5.4 Quiz

1. Pourquoi une colonne `object` est-elle problématique dans pandas ?
2. Quelle différence entre une copie et une vue, et comment éviter les modifications involontaires ?
3. Pourquoi une jointure `many_to_many` peut-elle fausser un agrégat ?
4. Quels avantages apporte Parquet par rapport à CSV ?
5. Pourquoi un pipeline doit-il être idempotent, et comment le garantir ?

> **À retenir**
> Un pipeline de données solide repose sur un **schéma explicite**, une **validation aux frontières**, une **quarantaine des rejets**, des **transformations déterministes** et un **stockage typé** comme Parquet. pandas est excellent pour prototyper et traiter des tables moyennes ; Polars et DuckDB sont des alternatives à considérer dès que le volume, la mémoire ou le besoin de SQL le justifient.

# Module 6 — Structure, configuration, CLI, erreurs et logs

> **Objectifs**
>
> - Organiser un projet Python en couches claires, sans cycles d'import et avec un point d'entrée unique.
> - Concevoir une hiérarchie d'exceptions utile, préserver les causes et mapper les erreurs vers des codes de sortie.
> - Charger et valider la configuration avec `pydantic-settings`, sans secret dans le code ni dans les logs.
> - Construire une CLI robuste avec `argparse` (ou `typer`), des logs structurés et une séparation propre des responsabilités.
> - Réaliser l'atelier : une CLI configurée qui ingère un fichier JSONL, journalise et retourne un résumé exploitable.

**Durée** : 4 h · **Prérequis** : modules 1 à 4 · **Atelier associé** : CLI configurée et journalisée.

## 6.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 4 ; savoir créer un paquet importable, écrire une fonction qui lève une exception, lire une variable d'environnement avec `os.environ`, utiliser `argparse` au niveau débutant et comprendre ce qu'est un flux standard (`stdout`, `stderr`). Savoir aussi ce qu'est un fichier JSON/JSONL et pourquoi un secret ne doit pas être commité.

Vocabulaire à fixer avant de structurer le projet :

- **Couche / dépendance** : une couche regroupe des responsabilités voisines. La règle de dépendance oriente les imports vers l'intérieur : le domaine ne connaît ni la CLI ni la base ; les adaptateurs dépendent des interfaces du domaine/application. Un cycle d'import est le symptôme d'une dépendance mal orientée ou d'un type placé au mauvais endroit.
- **Domaine / application / adaptateur / point d'entrée** : le domaine porte les valeurs et règles métier pures ; l'application orchestre un cas d'usage ; l'adaptateur traduit vers un fichier, une API ou une base ; le point d'entrée (CLI, HTTP, tâche planifiée) analyse la requête et appelle l'application.
- **Injection de dépendances** : passer les collaborateurs en paramètres (`repository`, `logger`, `settings`) plutôt que de les instancier à l'intérieur. Cela rend les tests possibles avec un faux en mémoire et évite les singletons mutables.
- **Exception applicative** : une hiérarchie d'erreurs avec une classe de base (`OrdersError`) et des sous-types (`ConfigError`, `InputError`). Elle permet de mapper les erreurs vers des codes de sortie et des messages utilisateur sans exposer la trace interne.
- **Cause / contexte** : `raise NewError(...) from exc` conserve l'exception d'origine comme `__cause__` et la chaîne de diagnostic ; `from None` masque l'affichage du contexte. Un `except Exception` trop large ou un `except BaseException` casse l'annulation et l'arrêt normal.
- **Code de sortie** : convention du processus (`0` succès, `1` erreur applicative attendue, `2` usage ou configuration invalide, etc.). Il fait partie du contrat d'automatisation et doit être documenté et testé.
- **Configuration** : valeurs qui changent selon l'environnement (chemins, URLs, limites, timeouts, secrets). Elle est chargée et validée une fois au démarrage dans un objet typé, puis injectée ; ce n'est pas une lecture dispersée de `os.environ` dans chaque fonction.
- **Secret** : mot de passe, jeton, clé d'API. Il ne doit apparaître ni dans le code, ni dans un log, ni dans un message d'erreur, ni dans un `repr` par défaut. `SecretStr` masque l'affichage, mais `get_secret_value()` rend la valeur en clair : ne l'appelez qu'au point d'utilisation.
- **Log structuré** : événement journalisé sous forme de champs stables (niveau, message, identifiant de corrélation, compteurs) plutôt qu'une phrase concaténée. Les résultats machine vont sur `stdout`, les logs et erreurs sur `stderr` ; un logger transmet par défaut vers ses parents (`propagate`) et un handler par logger peut doubler les lignes.
- **Écriture atomique** : écrire dans un fichier temporaire du même répertoire, fermer/synchroniser, puis remplacer la cible par `os.replace`. Un lecteur concurrent voit soit l'ancien fichier complet, soit le nouveau, jamais un fichier tronqué.
- **`SIGTERM` / `BrokenPipeError`** : un processus arrêté par le système doit nettoyer ses fichiers temporaires ; une CLI dont la sortie est fermée par un lecteur (`| head`) doit gérer le tube rompu sans trace effrayante.

**Analogie** : le projet est un **restaurant**. Le domaine est la recette et les règles d'hygiène ; l'application est le chef qui orchestre une commande ; les adaptateurs sont la cuisine, le fournisseur et le livreur ; la CLI est le serveur qui prend la commande et rapporte le plat. La configuration est la fiche du restaurant (adresse, horaires, stock) ; les logs sont le carnet de service ; les secrets sont les clés du coffre, jamais affichées sur le tableau du personnel.

```text
        entrypoints (cli.py, http.py, planificateur)
                    │  arguments, requête, signal
                    ▼
        application (ingest.py, cas d'usage)
           │                  │
           ▼                  ▼
        domain            interfaces (Protocol)
     modèles, erreurs           ▲
     règles pures               │ implémentent
                                │
                     adapters (jsonl.py, parquet.py, db.py)
                                │
                                ▼
                  fichiers / réseau / base / stdout+stderr

Dépendances : entrypoints → application → domain
              adapters → domain (ou interfaces définies par application)
Le domaine n'importe jamais l'infrastructure.
```

Un projet qui grandit devient difficile à modifier moins à cause de la syntaxe Python qu'à cause de ses **dépendances**. Si le module de validation importe la base de données, si la CLI contient la logique métier, si les erreurs sont des chaînes de caractères et si la configuration est lue par `os.environ` à trente endroits, chaque changement devient risqué. La structure, les erreurs, la configuration et les logs sont donc des choix d'architecture, pas de la décoration.

Une architecture simple repose sur des **couches** : `domain` (valeurs et règles métier pures), `application` (cas d'usage, orchestration), `adapters` (fichiers, API, base, sous-processus), `entrypoints` (CLI, serveur HTTP, tâche planifiée). La règle de dépendance est que les couches internes ne connaissent pas les couches externes : le domaine ne doit pas importer `argparse`, `requests` ou `pandas`. Les adaptateurs implémentent des interfaces définies par l'application ; on peut alors remplacer un fichier par une API ou une base en test sans réécrire le métier. Pour un petit script, on peut garder un seul module, mais dès qu'il y a deux sources de données et des tests, cette séparation paie.

La **configuration** est tout ce qui varie entre environnements : chemins, URLs, niveaux de log, limites, secrets, timeouts. Elle ne doit pas être codée en dur et ne doit pas être lue au hasard dans les fonctions. Chargez-la une fois au démarrage dans un objet typé et validé (`pydantic-settings`), puis injectez-le dans les composants. Une configuration invalide doit provoquer un échec immédiat et un message clair, avec le nom de la variable fautive mais pas sa valeur si elle est secrète. Les secrets (`SecretStr`) ne doivent jamais être affichés, sérialisés dans les logs ou inclus dans une réponse d'erreur.

Les **logs** servent à comprendre ce qui s'est passé en production, pas à remplacer un débogueur. Préférez des événements structurés (JSON) avec un niveau, un message stable, un identifiant de corrélation, des champs métier (nombre de lignes, identifiant de lot) et la durée. N'écrivez pas de données personnelles, de tokens ou de contenu de fichier dans les logs. Séparez les flux : les résultats machine sur `stdout`, les diagnostics et erreurs sur `stderr` ; une CLI peut ainsi être pipelineée sans polluer sa sortie. Les niveaux `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` doivent être utilisés avec discernement : une erreur attendue et gérée (ligne invalide rejetée) est un `warning` ou une métrique, pas un `critical`.

## 6.1 Structure d'un projet et gestion des imports

Un projet moderne utilise souvent le **layout `src`** :

```text
orders/
  pyproject.toml
  uv.lock
  src/
    orders/
      __init__.py
      domain/
        models.py
        errors.py
      application/
        ingest.py
      adapters/
        jsonl.py
        parquet.py
      config.py
      logging.py
      cli.py
  tests/
    test_models.py
    test_ingest.py
```

Le layout `src` évite d'importer accidentellement le dossier local au lieu du paquet installé et encourage à tester le paquet tel qu'il sera distribué. Le fichier `__init__.py` reste minimal : il ne doit pas importer tous les sous-modules ni exécuter du code au chargement, sinon un import crée des effets de bord et des cycles. Déclarez l'interface publique dans `__all__` si vous voulez la stabiliser.

Les **cycles d'import** apparaissent quand deux modules s'importent mutuellement. Solutions : déplacer les types partagés dans un module bas, inverser la dépendance avec une interface, ou utiliser `TYPE_CHECKING` pour les imports uniquement destinés aux annotations. `TYPE_CHECKING` ne masque pas un vrai cycle à l'exécution : il ne doit servir qu'aux types.

L'**injection de dépendances** n'a pas besoin d'un framework. Passez les collaborateurs en paramètres : une fonction `ingest(path, repository, logger, settings)` est plus testable qu'une fonction qui instancie `Repository()` en interne. Pour les cas simples, des `Protocol` décrivent les interfaces ; pour les tests, un faux objet en mémoire remplace le fichier ou la base. Évitez les singletons globaux et les objets de configuration mutables partagés ; ils rendent les tests dépendants de l'ordre et compliquent la concurrence.

## 6.2 Erreurs : hiérarchie, contexte et codes de sortie

Définissez une exception de base par application (`OrdersError`) et des sous-classes par catégorie (`ConfigError`, `InputError`, `NotFoundError`, `TransientError`). Les couches basses lèvent des erreurs précises ; les couches hautes les traduisent en message utilisateur ou en code de sortie. Ne masquez jamais une erreur inattendue avec `except Exception: pass` ; si vous devez nettoyer une ressource, utilisez `try/finally` ou un gestionnaire de contexte. Pour préserver la cause, utilisez `raise NewError("contexte") from exc` et n'affichez la trace complète qu'en mode debug ou dans les logs internes.

```python
from __future__ import annotations


class OrdersError(Exception):
    """Erreur de base de l'application."""

    code = "ORDERS_ERROR"


class ConfigError(OrdersError):
    code = "CONFIG_ERROR"


class InputError(OrdersError):
    code = "INPUT_ERROR"


class InvalidOrderError(InputError):
    code = "INVALID_ORDER"

    def __init__(self, line_no: int, reason: str) -> None:
        super().__init__(f"ligne {line_no}: {reason}")
        self.line_no = line_no
        self.reason = reason
```

Une CLI doit mapper les erreurs vers des **codes de sortie** documentés : `0` succès, `1` erreur applicative attendue (fichier invalide, validation), `2` erreur d'usage (arguments invalides, géré par `argparse`), éventuellement `3` erreur temporaire. Le code de sortie fait partie du contrat d'automatisation ; ne changez pas sa signification sans raison. Pour les erreurs de validation par lot, décidez si la CLI continue et retourne un résumé avec code `1`, ou si elle s'arrête à la première erreur ; les deux sont valables, mais doivent être explicites et testés.

Les messages doivent être **actionnables** : indiquez le fichier, la ligne, le champ et la correction attendue, sans exposer de secret ni de contenu sensible. Un message `invalid input` oblige l'utilisateur à ouvrir le code ; `ligne 42: quantity doit être > 0` permet d'agir. Pour les erreurs techniques, ajoutez un identifiant de corrélation que l'on retrouve dans les logs.

### 6.2.1 Chaîne des exceptions : cause, contexte et fuite d'information

Une exception Python transporte trois informations liées. `__context__` est l'exception en cours lorsqu'une nouvelle exception est levée implicitement dans un bloc `except` ; `__cause__` est celle que vous désignez explicitement avec `raise NewError(...) from exc`. Sans `from`, Python attache quand même le contexte et affiche « During handling of the above exception... », ce qui aide au debug mais peut aussi exposer une erreur interne si vous laissez la trace remonter jusqu'à l'utilisateur. `raise ... from exc` indique clairement « cette erreur est la conséquence de celle-ci » ; `raise ... from None` supprime l'affichage du contexte dans la trace tout en conservant `__context__` en mémoire. Utilisez `from exc` par défaut pour ne pas perdre l'information de diagnostic, et `from None` uniquement lorsque la cause est un détail d'implémentation sans intérêt pour l'appelant.

```python
class OrdersError(Exception):
    pass


class InputError(OrdersError):
    pass


def read_amount(raw: str) -> int:
    try:
        return int(raw)
    except ValueError as exc:
        raise InputError(f"montant invalide: {raw!r}") from exc


def bad_read(raw: str) -> int:
    try:
        return int(raw)
    except ValueError:
        raise InputError("echec lecture")


try:
    read_amount("12x")
except InputError as exc:
    print(f"avec_from cause={type(exc.__cause__).__name__} contexte={type(exc.__context__).__name__}")

try:
    bad_read("12x")
except InputError as exc:
    print(f"sans_from cause={exc.__cause__} contexte={type(exc.__context__).__name__}")
```

Le comportement ci-dessus montre que `from` renseigne à la fois la cause et le contexte, tandis que la version sans `from` laisse `__cause__` à `None` et ne conserve que le contexte implicite. En journalisation, `logger.exception(...)` dans un `except` enregistre la trace complète côté logs internes ; côté utilisateur, affichez seulement un message synthétique et l'identifiant de corrélation. Évitez de stocker durablement des objets exception riches (ils retiennent leurs frames et donc des variables locales) et ne faites jamais `except BaseException` : cela intercepterait aussi `KeyboardInterrupt`, `SystemExit` et `asyncio.CancelledError`, qui doivent se propager pour que l'arrêt et l'annulation fonctionnent. Pour nettoyer une ressource sans masquer l'erreur, préférez `try/finally` ou un gestionnaire de contexte à un `except` qui avale puis relance mal.

## 6.3 Configuration, CLI et logs structurés

`argparse` suffit pour une CLI simple et ne crée aucune dépendance. Pour une CLI riche (sous-commandes, complétion, aide colorée), `typer` ou `click` sont pratiques, mais ajoutez-les consciemment et épinglez-les. Quelle que soit la bibliothèque, gardez la logique dans une fonction ou un service testable et limitez la couche CLI à l'analyse des arguments, l'appel du cas d'usage et le formatage de la sortie.

Les logs standard peuvent être formatés en JSON avec un `logging.Formatter` personnalisé. Utilisez `logger.info("ingestion terminee", extra={"extra_fields": {"lignes": 100, "rejets": 2}})` et un formateur qui fusionne ces champs. Évitez la concaténation de chaînes dans les messages (`f"..."`) : utilisez les arguments de formatage pour que le niveau désactivé ne coûte rien et pour garder des messages stables. En bibliothèque, créez un logger par module (`logging.getLogger(__name__)`) et n'appelez pas `basicConfig()` à l'import ; laissez l'entrypoint configurer le logging.

### 6.3.1 Priorité des sources de configuration et validation au démarrage

`pydantic-settings` construit un modèle à partir de plusieurs sources, et la précédence est déterministe : les arguments passés à l'instanciation gagnent sur les variables d'environnement, qui gagnent sur le fichier `.env`, qui gagne sur les secrets montés en fichiers, qui gagnent enfin sur les valeurs par défaut. Connaître cet ordre évite les surprises du type « le `.env` local écrase la variable de la CI » ou l'inverse ; en production, préférez les variables d'environnement ou un gestionnaire de secrets, et gardez `.env` pour le développement local. Le préfixe (`env_prefix="APP_"`) limite les collisions entre applications, et le séparateur imbriqué `__` permet de mapper une variable vers un sous-modèle sans coder un aplatissement manuel.

La validation doit échouer avant que le service ne commence à traiter du travail : instanciez les settings dans `main()` ou au démarrage de l'application, pas à l'import d'un module utilitaire, et transformez l'échec en message clair avec le nom du champ. Attention aux traces : les erreurs de validation peuvent contenir la valeur d'entrée ; si un secret est concerné, extrayez seulement `loc`, `type` et un message générique au lieu de journaliser l'erreur complète. Le script suivant montre la précédence entre une valeur par défaut, un fichier `.env` et une variable d'environnement, ainsi que la possibilité de surcharger le fichier par argument.

```python
import os
import tempfile
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DEMO_", env_file=".env", extra="ignore")

    batch_size: int = Field(default=100, gt=0)
    log_level: str = "INFO"


with tempfile.TemporaryDirectory() as tmp:
    env_file = Path(tmp) / ".env"
    env_file.write_text("DEMO_BATCH_SIZE=250\nDEMO_LOG_LEVEL=DEBUG\n", encoding="utf-8")
    os.environ["DEMO_BATCH_SIZE"] = "500"
    try:
        settings = Settings(_env_file=env_file)
        print(f"batch={settings.batch_size} level={settings.log_level}")
    finally:
        os.environ.pop("DEMO_BATCH_SIZE", None)
```

Dans ce scénario, `batch_size` vaut `500` (la variable d'environnement l'emporte sur le `.env` à `250`), tandis que `log_level` reste `DEBUG` car seul le fichier le définit. Pour tester la configuration, ne modifiez pas l'environnement global sans le restaurer : `monkeypatch.setenv` en pytest ou un `try/finally` comme ci-dessus évite qu'un test contamine les suivants. Testez aussi le cas invalide (`DEMO_BATCH_SIZE=0`) et vérifiez que l'instanciation lève une `ValidationError` pointant `batch_size`, avant tout effet de bord.

### 6.3.2 Mécanique de `logging` : hiérarchie, niveaux et coût du formatage

Le module `logging` organise les loggers en arbre par leur nom pointé : `orders.ingest` est un enfant de `orders`, lui-même enfant du logger racine. Quand un enregistrement est créé, son niveau effectif est comparé au niveau du logger (hérité du parent s'il n'est pas fixé) ; s'il passe, il est transmis aux handlers du logger puis, sauf `propagate=False`, à ceux de tous ses ancêtres. C'est pourquoi ajouter un handler au logger racine et un autre sur un enfant sans couper la propagation produit des lignes en double. Configurez les handlers au point d'entrée ou via `logging.config.dictConfig`, laissez les modules appeler `logging.getLogger(__name__)`, et ne créez pas de handler dans une bibliothèque. Un handler a aussi son propre niveau : un logger `DEBUG` dont le handler est `INFO` ne produit que les `INFO` et au-dessus, tandis qu'un logger `INFO` coupe un `DEBUG` avant même de créer l'enregistrement.

Le formatage paresseux est un mécanisme de performance : `logger.info("ligne %s rejetee", line_no)` passe les arguments au logger, qui n'appelle `%` que si le niveau est actif. Une f-string `logger.info(f"ligne {line_no} ...")` est évaluée avant l'appel, même quand le niveau est désactivé, et peut déclencher des `__str__` coûteux ou des accès base. Pour un `debug` très coûteux, testez `logger.isEnabledFor(logging.DEBUG)` avant de construire la donnée. Enfin, la sémantique de `extra` réserve les clés standard (`name`, `msg`, `args`, etc.) : une collision lève `KeyError` au moment de l'émission ; préférez un sous-dictionnaire `extra_fields` comme dans l'atelier. Les handlers sont protégés par un verrou, mais cela ne rend pas vos propres formats et `extra` magiques : des objets mutables partagés peuvent apparaître sous deux formes dans les logs.

```python
import io
import logging

stream = io.StringIO()
root = logging.getLogger()
root.handlers.clear()
root.setLevel(logging.INFO)
handler = logging.StreamHandler(stream)
handler.setFormatter(logging.Formatter("%(name)s|%(levelname)s|%(message)s"))
root.addHandler(handler)
try:
    app_logger = logging.getLogger("orders")
    child = logging.getLogger("orders.ingest")
    child.debug("ligne %s ignoree", "debug")
    child.info("ligne %s rejetee", 42)
    child.info("lot %s", "termine")
    records = stream.getvalue().splitlines()
    print(f"nb_lignes={len(records)} premiere={records[0]}")
finally:
    root.removeHandler(handler)
```

`child.debug` ne produit rien car le niveau effectif vient du parent racine à `INFO`. Pour un `logger.exception` dans un `except`, la trace complète reste côté logs internes ; ne loggez jamais le corps brut d'une requête ou le résultat de `get_secret_value()`, et ajoutez un identifiant de corrélation plutôt qu'un identifiant utilisateur si la politique de données l'interdit.

### 6.3.3 Sortie atomique, encodage et comportement d'une CLI sous pipeline

Une CLI bien élevée respecte trois contrats : le code de sortie, le flux et l'encodage. Les résultats lisibles par machine vont sur `stdout` avec un JSON ou un CSV stable ; les avertissements et erreurs vont sur `stderr`. Sans cette séparation, rediriger `stdout` vers un fichier capture aussi les logs et corrompt le format. Écrivez explicitement en UTF-8 (`encoding="utf-8"` pour les fichiers, `sys.stdout.reconfigure(encoding="utf-8")` si l'environnement peut être en locale exotique) et utilisez `newline=""` avec le module `csv` pour éviter les doubles retours à la ligne. Si le processus aval ferme le tube (`orders export | head -n 1`), Python lève `BrokenPipeError` à l'écriture ; attrapez-la pour sortir proprement sans trace intimidante, et videz les tampons avec `flush()` aux points importants.

Un fichier de sortie partiel est souvent pire qu'une absence de fichier : un consommateur peut lire un JSON tronqué ou un Parquet incomplet. Écrivez dans un fichier temporaire du **même répertoire** (même système de fichiers), fermez-le, forcez la synchronisation si la durabilité compte, puis remplacez atomiquement la cible avec `os.replace`. En cas d'exception, supprimez le temporaire dans un `finally` ou un `except BaseException` qui relance. Pour des lots volumineux, préférez plusieurs partitions ou un manifeste pointant la version complète plutôt qu'un unique fichier réécrit. Enfin, sur `SIGTERM` ou `KeyboardInterrupt`, laissez le nettoyage s'exécuter et retournez un code non nul documenté ; un arrêt brutal au milieu d'une écriture ne doit pas laisser de fichier final corrompu.

```python
import os
import tempfile
from pathlib import Path


def write_atomic(path: Path, content: str) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


with tempfile.TemporaryDirectory() as tmp:
    target = Path(tmp) / "summary.json"
    target.write_text('{"version": 1}', encoding="utf-8")
    write_atomic(target, '{"version": 2}')
    try:
        write_atomic(target, {"version": 3})  # type: ignore[arg-type]
    except TypeError as exc:
        print(f"echec_sans_corruption={type(exc).__name__}")
    files = [p.name for p in Path(tmp).iterdir()]
    print(f"contenu_final={target.read_text(encoding='utf-8')} fichiers={files}")
```

> **Erreur de débutant** : écrire `except Exception: pass` autour d'une étape métier, afficher la configuration complète dans un log (avec le jeton), lire `os.environ` dans chaque fonction, ou mélanger résultats et diagnostics sur `stdout`. Attrapez des exceptions précises, conservez la cause avec `raise ... from exc`, masquez les secrets avec `SecretStr`, validez la configuration une fois au démarrage et réservez `stderr` aux logs et erreurs.

> **En production / DevOps** : documentez et testez les codes de sortie (`0` succès, `1` erreur applicative, `2` usage/configuration), écrivez des logs structurés avec identifiant de corrélation sur `stderr`, gérez `SIGTERM` et `BrokenPipeError` sans traceback effrayant, et utilisez une écriture atomique pour les fichiers de sortie. Une configuration invalide doit faire échouer le démarrage immédiatement, pas une requête sur dix.

> **À savoir expliquer** : la règle de dépendance entre `entrypoints`, `application`, `domain` et `adapters`, la différence entre `raise ... from exc` et `from None`, pourquoi les résultats machine et les logs ne partagent pas le même flux, et pourquoi un secret ne doit jamais apparaître dans un `repr`, un log ou un message d'erreur.

## 6.4 Atelier — CLI configurée, erreurs et journalisation

**Objectif** : lire un fichier JSONL, valider les commandes, journaliser en JSON, retourner un résumé et un code de sortie.

```python
from __future__ import annotations

import argparse
import json
import logging
import sys
import tempfile
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class OrdersError(Exception):
    code = "ORDERS_ERROR"


class ConfigError(OrdersError):
    code = "CONFIG_ERROR"


class InputError(OrdersError):
    code = "INPUT_ERROR"


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ATELIER_", extra="ignore")

    batch_size: int = Field(default=100, gt=0)
    log_level: str = "INFO"
    strict: bool = True


class OrderRecord(BaseModel):
    order_id: str = Field(min_length=1)
    amount_cents: int = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        extra = getattr(record, "extra_fields", None)
        if isinstance(extra, dict):
            payload.update(extra)
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def build_logger(settings: AppSettings) -> logging.Logger:
    logger = logging.getLogger("atelier.orders")
    logger.handlers.clear()
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(settings.log_level.upper())
    logger.propagate = False
    return logger


def ingest(path: Path, logger: logging.Logger) -> dict[str, int]:
    if not path.exists():
        raise InputError(f"fichier introuvable: {path}")
    valid = 0
    rejected = 0
    with path.open(encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                OrderRecord.model_validate_json(raw)
                valid += 1
            except ValidationError as exc:
                rejected += 1
                logger.warning(
                    "ligne rejetee",
                    extra={"extra_fields": {"ligne": line_no, "erreurs": len(exc.errors())}},
                )
    logger.info(
        "ingestion terminee",
        extra={"extra_fields": {"valides": valid, "rejets": rejected}},
    )
    return {"valides": valid, "rejets": rejected}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="orders")
    sub = parser.add_subparsers(dest="command", required=True)
    ingest_cmd = sub.add_parser("ingest", help="ingerer un fichier JSONL")
    ingest_cmd.add_argument("path", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        settings = AppSettings()
    except ValidationError as exc:
        print(f"configuration invalide: {exc.error_count()} erreur(s)", file=sys.stderr)
        return 2
    logger = build_logger(settings)
    args = build_parser().parse_args(argv)
    if args.command != "ingest":
        return 2
    try:
        summary = ingest(args.path, logger)
    except OrdersError as exc:
        logger.error("echec", extra={"extra_fields": {"code": exc.code}})
        print(f"erreur: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, sort_keys=True))
    return 0


with tempfile.TemporaryDirectory() as tmp:
    sample = Path(tmp) / "orders.jsonl"
    sample.write_text(
        '{"order_id":"o1","amount_cents":1290,"currency":"EUR"}\n'
        '{"order_id":"o2","amount_cents":-1,"currency":"EUR"}\n'
        '{"order_id":"o3","amount_cents":450,"currency":"USD"}\n',
        encoding="utf-8",
    )
    code = main(["ingest", str(sample)])
    print(f"exit={code}")
    missing_code = main(["ingest", str(Path(tmp) / "absent.jsonl")])
    print(f"exit_absent={missing_code}")
```

**Lecture pas à pas du bloc d'erreurs.** Le script compare deux façons de transformer une `ValueError` en `InputError` :

1. `class OrdersError(Exception): code = "ORDERS_ERROR"` : la classe de base porte un code stable, pas un message. Les sous-classes (`ConfigError`, `InputError`, `InvalidOrderError`) héritent de ce contrat. Pour `InvalidOrderError`, le constructeur stocke `line_no` et `reason` en attributs en plus du message ; un appelant peut ainsi construire un rapport structuré sans reparser la chaîne.
2. `read_amount(raw)` : `try: return int(raw)` ; sur `ValueError`, `raise InputError(...) from exc`. La nouvelle erreur est applicative et son message ne contient que le contexte utile (la valeur brute ici, ce qui serait à revoir pour un secret) ; `__cause__` pointe vers la `ValueError` d'origine, ce qui permet à un log interne de retrouver la cause exacte.
3. `bad_read(raw)` : lève `InputError` **sans** `from`. Python renseigne quand même `__context__` avec l'exception en cours, mais `__cause__` reste `None`. C'est moins explicite et la trace affiche « During handling of the above exception... ». Utilisez toujours `from exc` quand la cause existe et est pertinente ; réservez `from None` à une cause réellement sans intérêt pour l'appelant.
4. **À observer à l'exécution** : le premier `except` imprime `cause=ValueError contexte=ValueError`, le second `cause=None contexte=ValueError`. Un audit de logs peut ainsi distinguer une erreur traduite volontairement d'une erreur laissée remonter.
5. **Nettoyage et limites** : `except BaseException` attraperait `KeyboardInterrupt`, `SystemExit` et `asyncio.CancelledError` ; il ne faut pas l'utiliser pour avaler une erreur. Pour fermer une ressource, préférez `with` ou `try/finally`, et laissez l'exception remonter. Ne stockez pas durablement l'objet exception : il retient ses frames et donc des variables locales.

**Lecture pas à pas de l'écriture atomique.** `write_atomic(path, content)` :

1. `tempfile.mkstemp(prefix=..., dir=path.parent)` crée un fichier temporaire dans le **même répertoire** que la cible. C'est essentiel : `os.replace` n'est atomique que sur un même système de fichiers ; un fichier dans `/tmp` puis déplacé vers un autre disque peut être copié partiellement.
2. `os.fdopen(fd, "w", encoding="utf-8")` prend en charge le descripteur de fichier ; `handle.write`, `flush`, puis `os.fsync` forcent l'écriture vers le disque avant le renommage. `os.replace(temp_name, path)` remplace ensuite la cible atomiquement.
3. Si `content` n'est pas une chaîne (`{"version": 3}`), `write` lève `TypeError` **avant** le remplacement : le fichier cible reste `{"version": 2}`, et le bloc `except BaseException` supprime le temporaire puis relance l'erreur. Le script vérifie que le dossier ne contient qu'un seul fichier final et que le contenu n'a pas été corrompu.
4. **À observer** : le fichier temporaire commence par un point et n'est jamais visible sous le nom cible. Si le processus est tué entre l'écriture et `os.replace`, il peut rester un temporaire orphelin : prévoyez un nettoyage au démarrage ou nommez-le de façon reconnaissable. Pour un lot volumineux, préférez des partitions et un manifeste à un unique fichier réécrit.

**Travail demandé** :

1. Pourquoi le message JSON de succès est-il sur `stdout` tandis que les logs sont sur `stderr` ? Que se passe-t-il si on redirige `stdout` vers un fichier ?
2. Ajoutez une option `--limit` ou une configuration `ATELIER_BATCH_SIZE` et vérifiez que la valeur invalide échoue au démarrage.
3. Remplacez `JsonFormatter` par un format texte lisible en développement, choisi par une variable d'environnement. Comment évitez-vous d'afficher deux fois les lignes de log ?
4. Ajoutez une erreur `NotFoundError` distincte et faites-lui produire un code de sortie différent. Documentez les codes dans l'aide de la CLI.
5. Écrivez un test de `ingest` avec un faux logger et un fichier temporaire ; testez le cas fichier absent, le cas vide et le cas avec lignes invalides.

**Lecture pas à pas de l'atelier et ce qu'il faut observer** :

- **Configuration au démarrage** : `main()` commence par `settings = AppSettings()`. Si `ATELIER_BATCH_SIZE=0`, `Field(gt=0)` échoue avant toute lecture de fichier ; la CLI affiche un message court et retourne `2`. Le message n'affiche volontairement pas la valeur de la variable ni sa trace. Pour diagnostiquer en interne, loggez `loc`/`type`, jamais l'entrée complète d'un champ secret.
- **Logger** : `build_logger` fixe le niveau, un handler sur `sys.stderr`, un `JsonFormatter`, et `propagate=False` pour éviter que le logger `atelier.orders` ne soit aussi traité par un handler racine et produise des doublons. `JsonFormatter` fusionne `record.extra_fields` dans le JSON ; les clés standard de `logging` ne sont pas touchées. Les `logger.warning` et `logger.info` sortent donc sur `stderr` ; le résumé `json.dumps(summary)` sort sur `stdout`.
- **Parsing des arguments** : `build_parser()` décrit la commande `ingest` et un chemin. `argparse` gère les erreurs d'usage avec un code `2`. `parse_args` est appelé après la configuration ; selon l'ordre voulu, une erreur d'argument peut arriver avant ou après la configuration, mais les deux codes doivent être documentés.
- **Ingestion** : le fichier absent lève `InputError`, attrapée par `main`, journalisée avec `code`, puis transformée en message `stderr` et code `1`. Un fichier présent est lu ligne par ligne ; une ligne vide est ignorée, une ligne JSON invalide est rejetée par `ValidationError` sans arrêter le lot, et un warning est émis avec le numéro de ligne et le nombre d'erreurs. Le résumé retourne `{"rejets": 1, "valides": 2}` et le code `0` si le fichier est lisible, même avec un rejet : c'est un choix explicite, à tester et à relier à un seuil de rejet si nécessaire.
- **Séparation des flux** : dans un terminal, stdout et stderr s'affichent ensemble et l'ordre peut sembler mélangé ; redirigez `1>resultat.json 2>journal.jsonl` pour vérifier que `stdout` ne contient que le JSON final et que `stderr` contient les lignes JSON de log. `head` sur la sortie provoque `BrokenPipeError` ; la CLI peut l'attraper et sortir proprement.
- **Tests à écrire** : injectez un faux logger ou utilisez `caplog`/un `StringIO`, créez un fichier temporaire via `tmp_path`, testez fichier absent, fichier vide, lignes invalides et code de sortie. Ne testez pas seulement la sortie texte : vérifiez le code de retour et la séparation stdout/stderr.

**Résultat attendu** : sur `stdout`, `{"rejets": 1, "valides": 2}` puis `exit=0` ; sur `stderr`, des lignes JSON `warning` et `info` avec les champs `ligne`, `erreurs`, `valides`, `rejets`. Pour le fichier absent : `erreur: fichier introuvable: ...` et `exit_absent=1`.

### Dépannage

- **Les logs apparaissent en double** : un handler parent propage le message ; mettez `logger.propagate = False` ou configurez uniquement le logger racine.
- **La configuration n'est pas lue** : vérifiez le préfixe `env_prefix`, le nom exact de la variable et que `BaseSettings` est instancié au démarrage, pas à l'import.
- **Un cycle d'import apparaît** : déplacez les types partagés, inversez la dépendance ou importez sous `TYPE_CHECKING` uniquement pour les annotations.
- **Une erreur de clé `extra_fields` inattendue** : `extra` de logging doit être un dictionnaire plat ; ne passez pas un objet Pydantic ou un secret.

## 6.5 Quiz

1. Pourquoi le layout `src` est-il préféré pour un paquet distribué ?
2. Quelle est la règle de dépendance entre domaine, application et adaptateurs ?
3. Pourquoi ne faut-il pas afficher la trace complète d'une erreur à l'utilisateur final ?
4. Quels champs mettre dans un log structuré d'ingestion, et lesquels ne jamais y mettre ?
5. Pourquoi séparer `stdout` et `stderr` dans une CLI ?

> **À retenir**
> Un projet maintenable a des **couches** avec des dépendances orientées vers le domaine, une **configuration validée au démarrage**, des **erreurs typées** avec un code de sortie documenté et des **logs structurés** sans secrets. La CLI reste mince : elle analyse les arguments, appelle un cas d'usage et formate le résultat.

# Module 7 — Async, I/O et concurrence

> **Objectifs**
>
> - Distinguer concurrence, parallélisme, charge I/O et charge CPU, et choisir le bon modèle d'exécution.
> - Écrire des coroutines `asyncio` correctes : tâches, timeouts, annulation, limites de concurrence et gestion des erreurs.
> - Savoir quand utiliser threads, processus ou exécuteurs, et éviter les appels bloquants dans la boucle d'événements.
> - Concevoir des retries, des timeouts et une backpressure adaptés à un service externe.
> - Réaliser l'atelier : téléchargements concurrents avec limite, timeout, retry et rapport exploitable.

**Durée** : 4 h 30 · **Prérequis** : modules 2, 6, notions de systèmes et de réseaux · **Atelier associé** : téléchargement concurrent avec limites et timeouts.

## 7.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 2 et 6 ; savoir écrire une fonction, utiliser une exception, comprendre ce qu'est un appel réseau ou une lecture de fichier et pourquoi une opération peut « attendre ». Aucune expérience préalable d'asyncio n'est requise, mais il faut accepter de raisonner en termes de tâches qui se suspendent et reprennent plus tard.

Vocabulaire à fixer avant d'écrire `async def` :

- **Concurrence / parallélisme** : la concurrence fait progresser plusieurs opérations dans la même période en alternant leur exécution ; le parallélisme les exécute réellement en même temps sur plusieurs cœurs. `asyncio` organise la concurrence des attentes I/O sur un seul thread.
- **I/O-bound / CPU-bound** : une charge I/O-bound passe l'essentiel de son temps à attendre (réseau, disque, base) ; une charge CPU-bound consomme le processeur (calcul, chiffrement, parsing lourd). Le choix du modèle d'exécution dépend de cette distinction.
- **GIL** : verrou global de l'interpréteur CPython qui empêche deux threads d'exécuter simultanément du bytecode Python. Les threads restent utiles pour les I/O (le GIL est relâché pendant certains appels bloquants), mais pas pour paralléliser du calcul Python pur.
- **Coroutine** : objet créé par l'appel d'une fonction `async def` ; il ne démarre pas tant qu'il n'est pas `await`é, planifié dans un `Task`, ou passé à `asyncio.run`. Un `await` est un point de suspension où la coroutine rend la main à la boucle.
- **Boucle d'événements / `Task` / `Future`** : la boucle exécute les tâches prêtes et attend les événements (sockets, timers, files). Un `Task` emballe une coroutine et suit son exécution ; un `Future` représente un résultat qui arrivera plus tard. Une tâche non conservée et non attendue peut être ramassée par le GC et son exception perdue.
- **`asyncio.run` / `gather`** : `run` crée et ferme la boucle pour le programme principal ; `gather` lance plusieurs awaitables et attend leur ensemble. Avec `return_exceptions=True`, il retourne aussi les exceptions comme résultats ; avec `False`, il propage la première mais n'annule pas automatiquement les autres.
- **Annulation coopérative** : `task.cancel()` demande l'injection d'`asyncio.CancelledError` au prochain `await`. La coroutine doit nettoyer dans `finally` puis **relancer** l'annulation ; une boucle sans `await` n'est pas interruptible immédiatement. `CancelledError` hérite de `BaseException`, donc `except Exception` ne l'attrape pas.
- **Timeout / deadline** : `asyncio.wait_for(coro, timeout)` annule l'opération si elle dépasse le délai. Une deadline est une échéance absolue propagée aux tentatives suivantes, à distinguer d'un timeout neuf accordé à chaque essai.
- **Sémaphore / file bornée / backpressure** : le sémaphore limite le nombre d'opérations simultanées ; une file bornée fait attendre le producteur quand le tampon est plein ; la backpressure est ce mécanisme qui ralentit ou refuse l'amont pour protéger l'aval. Sans borne, des milliers de tâches ou d'éléments en attente épuisent les connexions et la mémoire.
- **Retry / backoff / jitter / idempotence** : on retente seulement une erreur transitoire (timeout, coupure, 429/5xx), avec un nombre borné de tentatives, un délai exponentiel et une part aléatoire (jitter). L'opération doit être idempotente ou porter une clé d'idempotence pour ne pas dupliquer un paiement ou une commande.
- **Thread / processus / exécuteur** : un thread partage la mémoire et convient aux I/O bloquantes (`asyncio.to_thread`, `ThreadPoolExecutor`) ; un processus a sa propre mémoire et parallélise le CPU (`ProcessPoolExecutor`), au prix de la sérialisation des arguments et résultats.
- **Loi de Little** : `concurrence moyenne = débit × latence moyenne`. Elle relie le nombre d'opérations en vol à la capacité et à la latence ; une limite trop basse plafonne le débit, une limite trop haute sature l'aval.
- **Circuit breaker / bulkhead** : patrons de protection. Le disjoncteur cesse d'appeler un service qui échoue massivement, attend, puis teste à nouveau ; la cloison isole les pools de ressources pour qu'une dépendance lente n'épuise pas tout le service.

**Analogie** : `asyncio` est un **serveur de restaurant seul en salle**. Il prend une commande, l'envoie en cuisine, puis pendant qu'elle mijote il va servir une autre table. Si un client lui demande de rester debout à côté de la table à regarder l'eau bouillir (`time.sleep`, appel bloquant), plus personne n'est servi. Le sémaphore est le nombre de plaques de cuisson disponibles ; la file bornée est le passe-plat limité ; le timeout est le temps maximal qu'un client accepte d'attendre avant de partir.

```text
                 asyncio event loop (1 thread)
   ┌──────────────────────────────────────────────────────┐
   │ tâches prêtes : [T1, T2, T3]                         │
   │            │                                         │
   │            ▼                                         │
   │   exécute T1 jusqu'à un await ──▶ suspend T1         │
   │            │                        (I/O / timer)   │
   │            ├─▶ exécute T2 ...                        │
   │            └─▶ exécute T3                            │
   │                                          ▲           │
   │   sélecteur d'événements (epoll/kqueue) ─┘           │
   │   réveille les tâches dont l'await est prêt          │
   └──────────────────────────────────────────────────────┘

time ─────────────────────────────────────────────────────────▶
T1  fetch → await réseau ─────────────▶ reprise → fin
T2     fetch → await réseau ──────▶ reprise → fin
T3         fetch → await réseau ───────────▶ timeout/annulation
Les attentes se recouvrent ; un calcul long sans await bloque toutes les lignes.
```

La **concurrence** consiste à avoir plusieurs opérations en cours dans la même période ; le **parallélisme** consiste à les exécuter simultanément sur plusieurs cœurs. Pour les charges **I/O-bound** (attente réseau, disque, base), la concurrence asynchrone ou les threads réduisent le temps total passé à attendre. Pour les charges **CPU-bound** (calcul, chiffrement, compression, parsing lourd), les threads Python ne parallélisent pas le code Python à cause du **GIL** (verrou global de l'interpréteur) ; il faut des processus ou des bibliothèques qui libèrent le GIL (NumPy, certaines opérations C). Depuis Python 3.13, un mode sans GIL expérimental existe, mais il ne change pas la règle de conception : mesurez et choisissez selon la charge.

`asyncio` utilise une **boucle d'événements** : une seule thread exécute des coroutines qui rendent la main à chaque `await` sur une opération non bloquante. Une coroutine qui appelle `time.sleep(5)`, `requests.get()` ou un calcul long **bloque toute la boucle** et empêche les autres tâches d'avancer. C'est l'erreur la plus fréquente : mélanger du code bloquant avec `async`. Pour les bibliothèques réseau, utilisez des clients asynchrones (`httpx.AsyncClient`, `aiohttp`) ; pour une opération bloquante ponctuelle, exécutez-la dans un thread (`asyncio.to_thread`) ou un exécuteur.

Le **backpressure** consiste à limiter la quantité de travail en cours pour ne pas saturer la mémoire, les connexions ou le service distant. Un `asyncio.Semaphore` limite la concurrence ; une file bornée (`asyncio.Queue(maxsize=...)`) limite le tampon producteur/consommateur ; un lot (`batch`) limite le nombre d'éléments traités ensemble. Sans limite, `asyncio.gather` sur 100 000 tâches peut ouvrir trop de connexions, déclencher des erreurs de rate limit et consommer beaucoup de mémoire. Les timeouts et l'annulation sont aussi des mécanismes de protection : une opération distante doit avoir une durée maximale, et une annulation doit laisser les ressources dans un état propre (`async with`, `try/finally`).

## 7.1 asyncio : coroutines, tâches et annulation

```python
import asyncio


async def fetch(order_id: str, delay: float) -> str:
    await asyncio.sleep(delay)
    return f"ok:{order_id}"


async def bounded(ids: list[str], limit: int) -> list[str]:
    semaphore = asyncio.Semaphore(limit)

    async def one(order_id: str) -> str:
        async with semaphore:
            try:
                return await asyncio.wait_for(fetch(order_id, 0.01), timeout=0.05)
            except asyncio.TimeoutError:
                return f"timeout:{order_id}"

    return list(await asyncio.gather(*(one(order_id) for order_id in ids)))


print(asyncio.run(bounded(["o1", "o2", "o3"], limit=2)))
```

**Lecture pas à pas du bloc borné.** `asyncio.run(bounded(["o1", "o2", "o3"], limit=2))` montre comment limiter des tâches et traiter un timeout :

1. `semaphore = asyncio.Semaphore(limit)` : le compteur commence à 2. Chaque `async with semaphore:` en retire un jeton à l'entrée et le rend à la sortie, y compris si une exception ou une annulation survient. Au plus deux `one(...)` exécutent le corps en même temps.
2. `async def one(order_id)` : crée une coroutine par identifiant. Le `async with semaphore` n'est exécuté que lorsque la coroutine démarre réellement, pas à sa création. `await asyncio.wait_for(fetch(order_id, 0.01), timeout=0.05)` lance `fetch`, qui dort 10 ms puis rend `ok:...` ; si le délai dépassait 50 ms, `wait_for` annulerait l'opération et lèverait un timeout.
3. `try/except asyncio.TimeoutError` : ici, un timeout est converti en résultat `timeout:order_id` au lieu de faire échouer tout le lot. C'est un choix de contrat : un appelant peut vouloir un rapport par élément ou vouloir l'échec global. Notez qu'un timeout **n'est pas retenté** dans ce bloc minimal ; le retry est traité plus loin et relève de la politique d'erreur.
4. `asyncio.gather(*(one(order_id) for order_id in ids))` : matérialise trois coroutines puis les lance concurremment. Comme le sémaphore est à 2, la troisième attend qu'un jeton se libère. `list(...)` collecte les résultats dans le même ordre que `ids`.
5. **À observer** : avec `limit=1`, le temps total approche la somme des durées (environ 20 ms); avec `limit=2`, les deux premiers démarrent ensemble; avec `limit=10`, les trois démarrent. Ajoutez un `await asyncio.sleep(0.2)` dans `fetch` pour voir le timeout remplacer `ok:` par `timeout:` et vérifier que le sémaphore est bien relâché. Le `asyncio.Semaphore` ne crée pas de file d'attente visible ; les tâches attendent en interne.

`async def` définit une coroutine ; elle ne s'exécute que lorsqu'elle est `await`ée ou planifiée comme tâche. `asyncio.create_task(coro)` planifie l'exécution concurrente et retourne un `Task` ; il faut le conserver et l'attendre, sinon une exception peut être perdue et la tâche peut être ramassée par le GC. `asyncio.gather` attend plusieurs awaitables et peut propager la première exception ou retourner les exceptions avec `return_exceptions=True` ; `asyncio.as_completed` permet de traiter les résultats au fur et à mesure.

`asyncio.wait_for(awaitable, timeout)` annule l'opération si elle dépasse le délai et lève `asyncio.TimeoutError` (dans les versions récentes, `TimeoutError` intégré). Depuis Python 3.11, `async with asyncio.timeout(delay):` est plus lisible mais n'est pas disponible en 3.10 ; le cours utilise `wait_for` pour rester compatible. L'**annulation** est coopérative : une tâche annulée reçoit `asyncio.CancelledError` à son prochain `await` ; elle doit nettoyer dans un `finally` et ne doit pas avaler l'annulation. Un `except Exception` n'attrape pas `CancelledError` (qui hérite de `BaseException`), ce qui est volontaire ; ne faites pas `except BaseException: pass`.

Pour lancer du code bloquant sans bloquer la boucle :

```python
import asyncio
import time


def calcul_lent() -> int:
    time.sleep(0.05)
    return 42


async def main() -> None:
    result = await asyncio.to_thread(calcul_lent)
    print(result)


asyncio.run(main())
```

Pour un volume de calcul CPU pur, préférez `concurrent.futures.ProcessPoolExecutor` ou une bibliothèque vectorisée ; `to_thread` reste limité par le GIL. Pour des opérations de disque ou des appels réseau synchrones dans une application async, `to_thread` est souvent un bon compromis. Attention aux limites du pool de threads par défaut et à la taille des données échangées.

### 7.1.1 La boucle d'événements : coroutine, tâche et point de suspension

Une coroutine (`async def`) est un objet inerte tant qu'elle n'est pas attendue ou planifiée : l'appeler ne fait rien, elle ne démarre qu'au premier `await` ou lorsqu'un `Task` la prend en charge. La boucle d'événements maintient une file de tâches prêtes et un sélecteur d'I/O (epoll, kqueue, IOCP selon l'OS) avec des échéances ; quand une coroutine fait `await` sur un `sleep`, une socket ou une file, elle rend la main à la boucle qui exécute une autre tâche prête ou attend le prochain événement. C'est pourquoi la concurrence asynchrone ne réduit pas le temps CPU : elle recouvre les temps d'attente. Une coroutine qui ne contient aucun `await` réel (boucle de calcul, parsing lourd, appel synchrone) s'exécute jusqu'au bout et bloque toutes les autres ; `await asyncio.sleep(0)` force seulement un point de cession, il ne rend pas le calcul non bloquant.

Le script ci-dessous compare trois attentes séquentielles et trois attentes lancées avec `gather` : le temps passe d'environ 60 ms à environ 20 ms, soit un facteur proche de 3, parce que les trois `sleep` se recouvrent. La mesure exacte varie avec la machine et la charge, mais le rapport illustre le mécanisme ; ne mettez pas de seuil absolu dans un test, testez plutôt qu'un ensemble de tâches s'exécute dans un temps borné et que les résultats sont complets.

```python
import asyncio
import time


async def pause(label: str) -> str:
    await asyncio.sleep(0.02)
    return label


async def main() -> None:
    start = time.perf_counter()
    sequential = [await pause("a"), await pause("b"), await pause("c")]
    seq_ms = (time.perf_counter() - start) * 1000
    start = time.perf_counter()
    concurrent = await asyncio.gather(pause("a"), pause("b"), pause("c"))
    par_ms = (time.perf_counter() - start) * 1000
    print(f"resultats_identiques={sequential == concurrent}")
    print(f"sequentiel_plus_lent={seq_ms > par_ms}")
    print(f"ratio={seq_ms / par_ms:.1f}")


asyncio.run(main())
```

`gather` crée des tâches pour tous les awaitables fournis de façon avide : il faut donc le borner avec un sémaphore ou une file quand le nombre d'éléments est grand. Si une tâche lève une exception et que `return_exceptions` vaut `False`, `gather` la propage au premier échec mais les autres tâches continuent de tourner jusqu'à leur propre fin ou annulation ; conservez les références aux tâches et annulez-les explicitement dans un `finally` si vous quittez avant la fin. `asyncio.wait` et `as_completed` servent quand vous voulez traiter les résultats à mesure ou appliquer une condition d'arrêt ; `TaskGroup` (Python 3.11+) simplifie l'annulation structurée, mais le cours reste compatible 3.10 avec `gather` et des `try/finally` explicites. Un `Task` dont la référence est perdue peut être ramassé par le GC en cours d'exécution et son exception n'est alors jamais consommée : gardez les tâches dans une liste ou un ensemble jusqu'à leur `await`.

### 7.1.2 Annulation coopérative, exceptions et nettoyage des ressources

L'annulation asynchrone est **coopérative** : `task.cancel()` ne tue pas la coroutine, elle demande l'injection d'une `asyncio.CancelledError` au prochain point de suspension (`await`). Une coroutine qui ne fait aucun `await` pendant une longue boucle ne sera pas interrompue ; c'est au code de céder régulièrement la main ou de vérifier une condition d'arrêt. Depuis Python 3.8, `CancelledError` hérite de `BaseException` et non de `Exception` : un `except Exception` ne l'attrape pas, ce qui protège l'annulation des gestionnaires d'erreurs trop larges, mais un `except BaseException: pass` la casse. Si vous interceptez `CancelledError` pour libérer une ressource, **relancez-la** après le nettoyage, sinon la tâche semble réussir et `gather`/le superviseur croient l'opération terminée. `asyncio.wait_for(coro, timeout)` annule la coroutine interne et attend qu'elle se termine ; si elle ignore l'annulation, `wait_for` peut attendre plus longtemps que prévu. Pour une opération qui ne doit pas être interrompue (écriture atomique, libération), `asyncio.shield` protège l'awaitable mais laisse l'appelant recevoir l'annulation : encore faut-il suivre la tâche protégée.

`asyncio.gather` avec `return_exceptions=False` propage la première exception sans annuler automatiquement les autres tâches ; avec `return_exceptions=True`, il renvoie les exceptions comme résultats, ce qui est pratique pour un rapport par lot mais exige de les inspecter. Un `gather` sans limite matérialise toutes les tâches à la fois ; préférez un sémaphore pour limiter les connexions et un traitement incrémental via `as_completed` si la mémoire ou la pression sur le service compte.

```python
import asyncio


async def worker(events: list[str]) -> str:
    try:
        await asyncio.sleep(10)
        return "termine"
    except asyncio.CancelledError:
        events.append("annulation_recue")
        raise
    finally:
        events.append("nettoyage")


async def run_cancel() -> None:
    events: list[str] = []
    task = asyncio.create_task(worker(events))
    await asyncio.sleep(0.01)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        events.append("annulation_confirmee")
    print(f"sequence={events}")


async def run_gather() -> None:
    async def fail() -> str:
        await asyncio.sleep(0.01)
        raise ValueError("boom")

    async def slow() -> str:
        await asyncio.sleep(0.03)
        return "lente_ok"

    results = await asyncio.gather(fail(), slow(), return_exceptions=True)
    labels = [type(item).__name__ if isinstance(item, BaseException) else item for item in results]
    print(f"resultats_gather={labels}")


asyncio.run(run_cancel())
asyncio.run(run_gather())
```

La séquence observée est `["annulation_recue", "nettoyage", "annulation_confirmee"]` : le `finally` s'exécute avant que `await task` ne relance l'annulation. Le second cas montre que `slow` va au bout même si `fail` lève : dans un traitement où une erreur doit arrêter le lot, conservez les tâches et annulez-les explicitement dans un `finally`, ou utilisez `TaskGroup` (Python 3.11+) qui annule les sœurs et regroupe les erreurs dans un `ExceptionGroup`.

## 7.2 Threads, processus, timeouts et retries

`concurrent.futures.ThreadPoolExecutor` et `ProcessPoolExecutor` partagent une API simple (`submit`, `map`, `as_completed`). Les threads partagent la mémoire : protégez les structures mutées avec `threading.Lock`, ou mieux, évitez l'état partagé et faites communiquer les threads par files (`queue.Queue`). Les processus ne partagent pas la mémoire : les arguments et résultats sont sérialisés (pickle), ce qui a un coût et interdit les objets non sérialisables (connexions, lambdas). Les fonctions exécutées dans un processus doivent être importables au niveau module, surtout avec la méthode de démarrage `spawn` (macOS/Windows).

Un **timeout** doit exister à chaque frontière réseau et ne doit pas être confondu avec un timeout de connexion : définissez un timeout de connexion, de lecture et global si le client le permet. Un **retry** ne s'applique qu'aux erreurs **transitoires** (timeout, 429, 502/503, coupure réseau) et jamais aux erreurs de validation ou d'authentification. Utilisez un nombre limité de tentatives, un backoff exponentiel avec **jitter** aléatoire pour éviter que tous les clients retentent au même instant, et respectez l'en-tête `Retry-After` quand il existe. Rendez les opérations **idempotentes** ou utilisez une clé d'idempotence, sinon un retry peut créer deux commandes ou deux paiements.

### 7.2.1 Dimensionner les retries : amplification, deadline et budget

Un retry n'est pas gratuit : chaque tentative consomme une connexion, du CPU côté serveur et un slot de concurrence. Modélisons un service qui reçoit un débit `λ = 100` requêtes/s avec un taux d'échec transitoire `p = 0,2` et au plus `N = 3` retries par requête. Le débit total tenté devient `λ × (1 + p + p² + p³) = 100 × (1 + 0,2 + 0,04 + 0,008) = 124,8` requêtes/s, soit +24,8 %. Si `p` monte à 0,5 et `N` à 5, le facteur dépasse 1,9 et un service déjà dégradé reçoit presque le double du trafic ; avec `p` proche de 1, les retries ne font qu'ajouter de la charge tant que la panne dure. D'où les garde-fous : un budget de retries (par exemple 10 % du débit normal), un backoff exponentiel plafonné, du jitter aléatoire pour désynchroniser les clients, et un circuit breaker qui cesse de retenter quand le taux d'échec dépasse un seuil pendant une fenêtre.

Le script suivant calcule cette amplification pour trois et cinq tentatives ; les valeurs sont exactes pour le modèle simplifié et servent à discuter un dimensionnement, pas à prédire un système réel. Le calcul du budget d'erreur et le choix des codes retentables relèvent de la même logique : on retente une coupure réseau ou un `503`, jamais un `400`, un `401` ou une erreur de validation, et on ne retente une opération non idempotente que si une clé d'idempotence est acceptée en aval.

```python
def retry_load(rate: float, error_rate: float, retries: int) -> dict[str, float]:
    extra = sum(rate * (error_rate ** n) for n in range(1, retries + 1))
    attempts = rate + extra
    return {
        "tentatives_par_seconde": round(attempts, 2),
        "surcharge_pct": round((attempts / rate - 1) * 100, 2),
    }


print(retry_load(100, 0.2, 3))
print(retry_load(100, 0.2, 5))
```

Le **deadline** est la notion complémentaire du timeout : au lieu de redonner un délai complet à chaque tentative, propagez l'échéance absolue (ou le temps restant) dans les appels imbriqués. Si une requête HTTP doit répondre en 2 s et qu'une tentative a déjà pris 1,8 s, le retry suivant ne doit pas recevoir 2 s de plus ; sinon la latence de bout en bout dérive et les ressources restent occupées longtemps après que le client a abandonné. En `asyncio`, on calcule `deadline = loop.time() + budget` puis on passe à chaque tentative `timeout=max(0, deadline - loop.time())` ; en pratique, contrôlez aussi le timeout de connexion et de lecture du client. Un timeout trop court déclenche des retries inutiles sur des requêtes lentes mais valides ; mesurez la distribution de latence (p50, p95, p99) avant de fixer une valeur.

Pour un service distant, limitez la concurrence (`Semaphore`), appliquez un débit maximal (rate limiter) et mesurez : latence p50/p95/p99, taux d'erreur, nombre de retries, taille des files. Un retry qui transforme une panne en tempête de requêtes est pire que l'échec rapide. Le **circuit breaker** (ouvrir le circuit après N échecs, attendre, tester à nouveau) et le **bulkhead** (isoler les pools de ressources) sont des patrons utiles pour les systèmes critiques ; pour un petit script, des timeouts, des limites et des retries bornés suffisent souvent.

### 7.2.2 Dimensionner la concurrence et les pools : Little, GIL et files bornées

La **loi de Little** relie le débit, la latence et le nombre d'opérations en vol : `concurrence = débit × latence`. Si un service doit traiter 500 requêtes/s avec une latence moyenne de 200 ms, il faut en moyenne 100 opérations simultanées ; avec une traite p99 à 1 s, le régime de pointe en demande 500. Un sémaphore trop petit plafonne le débit à `limite / latence` (20 req/s pour 100 et 5 s) et fait grossir la file d'attente ; un sémaphore trop grand sature les connexions, les threads du serveur et la mémoire. Fixez la limite à partir de la latence cible et de la capacité aval, ajoutez un timeout global et mesurez la latence **vue par l'utilisateur**, qui inclut l'attente dans la file. Une file bornée (`Queue(maxsize=...)`) transforme une surcharge silencieuse en attente bornée puis en refus rapide ou en backpressure ; sans borne, le producteur remplit la mémoire jusqu'à l'`OutOfMemory`.

Côté threads, le GIL n'est libéré que pendant certains appels bloquants (I/O, `time.sleep`, parties C) et tous les ~5 ms par le commutateur de threads (`sys.getswitchinterval()`). Pour du calcul Python pur, ajouter des threads ajoute surtout du coût de changement de contexte ; un pool par défaut de `ThreadPoolExecutor` vaut `min(32, cpu_count + 4)`, adapté aux I/O, mais pas un nombre magique pour le CPU. Chaque thread consomme une pile (souvent 8 Mo d'espace d'adressage virtuel sur Linux, même si peu est résident) ; 1 000 threads réservent plusieurs gigaoctets d'espace virtuel et compliquent le débogage. Pour du CPU parallèle, utilisez des processus (ou des bibliothèques natives qui libèrent le GIL comme NumPy), en tenant compte du coût de sérialisation des arguments et du démarrage, et limitez le nombre de processus au nombre de cœurs disponibles.

```python
import os
from concurrent.futures import ThreadPoolExecutor


def required_concurrency(rate_per_s: float, latency_s: float) -> float:
    return rate_per_s * latency_s


def pool_capacity(workers: int, service_s: float) -> float:
    return workers / service_s


print(f"moyenne={required_concurrency(500, 0.2):.0f} pointe={required_concurrency(500, 1.0):.0f}")
print(f"capacite_20_workers={pool_capacity(20, 0.5):.0f} req/s")
print(f"cpu={os.cpu_count()} threads_defaut={min(32, (os.cpu_count() or 1) + 4)}")

with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(lambda n: n * n, range(8)))
print(f"pool_resultats={results}")
```

Enfin, les processus utilisent `pickle` pour transporter fonctions, arguments et résultats : une closure, une connexion ouverte ou un gros DataFrame ne se sérialisent pas ou coûtent cher. Le processus parent doit aussi protéger le point d'entrée `if __name__ == "__main__":` avec les méthodes de démarrage `spawn` ou `forkserver`, et éviter de mélanger `fork` avec des threads ou une boucle asyncio déjà démarrée. Mesurez le temps de transfert avant de découper un calcul en processus : pour un petit calcul, le coût de sérialisation dépasse le gain.

> **Erreur de débutant** : appeler `time.sleep`, `requests.get` ou un calcul long directement dans une coroutine (`async def`), lancer `asyncio.gather` sur 100 000 tâches sans sémaphore, ou réessayer une écriture non idempotente après un timeout. Utilisez `asyncio.to_thread` pour le bloquant ponctuel, un sémaphore ou une file bornée, une deadline globale et un backoff avec jitter ; ne retentez que les erreurs transitoires et les opérations idempotentes.

> **En production / DevOps** : bornez toujours la concurrence, la taille des files et la durée totale d'une requête ; un timeout par tentative ne borne pas la deadline si les retries s'enchaînent. Déportez les calculs CPU vers des processus, isolez les appels bloquants avec `asyncio.to_thread`, et protégez les services externes par disjoncteur et cloisons. Instrumentez le nombre d'opérations en vol, les timeouts, les retries et la latence de queue plutôt que le seul débit moyen.

> **À savoir expliquer** : la différence entre concurrence et parallélisme, pourquoi une coroutine ne démarre pas sans `await` ou `Task`, comment `task.cancel()` se propage et pourquoi `CancelledError` doit être relancée, pourquoi `gather(return_exceptions=False)` n'annule pas automatiquement les autres tâches, et ce que dit la loi de Little sur la limite de concurrence.

## 7.3 Atelier — Téléchargements concurrents bornés

**Objectif** : simuler des appels réseau avec `asyncio`, limiter la concurrence, appliquer un timeout, réessayer une erreur transitoire et produire un rapport déterministe.

```python
from __future__ import annotations

import asyncio
from collections import Counter


attempts: Counter[str] = Counter()


async def fetch(order_id: str) -> str:
    attempts[order_id] += 1
    if order_id == "o2" and attempts[order_id] == 1:
        raise ConnectionError("erreur transitoire simulee")
    if order_id == "o3":
        await asyncio.sleep(0.2)
    else:
        await asyncio.sleep(0.005)
    return f"ok:{order_id}"


async def fetch_with_retry(order_id: str, semaphore: asyncio.Semaphore) -> tuple[str | None, str | None]:
    async with semaphore:
        for attempt in range(1, 4):
            try:
                result = await asyncio.wait_for(fetch(order_id), timeout=0.05)
                return result, None
            except asyncio.TimeoutError:
                return None, "timeout"
            except ConnectionError:
                if attempt == 3:
                    return None, "echec"
                await asyncio.sleep(0.001)
    return None, "echec"


async def main() -> None:
    semaphore = asyncio.Semaphore(2)
    results = await asyncio.gather(
        *(fetch_with_retry(order_id, semaphore) for order_id in ["o1", "o2", "o3", "o4"])
    )
    successes = sorted(result for result, error in results if error is None and result)
    failures = sorted(
        f"{order_id}:{error}"
        for order_id, (result, error) in zip(["o1", "o2", "o3", "o4"], results)
        if error is not None
    )
    print(f"ok={successes}")
    print(f"echecs={failures}")
    print(f"tentatives_o2={attempts['o2']}")
    print(f"total_tentatives={sum(attempts.values())}")


asyncio.run(main())
```

**Lecture pas à pas de l'atelier et ce qu'il faut observer** :

- **Le simulateur `fetch`** : `attempts` est un `Counter` global partagé par toutes les tâches. Dans le monde réel, un compteur partagé sans protection et sans `await` entre lecture et écriture peut être modifié par une autre tâche uniquement aux points de suspension, mais ici `attempts[order_id] += 1` s'exécute sans `await` et reste atomique vis-à-vis de la boucle. Ne généralisez pas ce point : un `await` au milieu d'une lecture-modification-écriture exposerait une condition de course.
- **`o2` échoue à la première tentative** (`ConnectionError`), `o3` dort `0.2 s` et dépasse donc le timeout de `0.05 s`, les autres réussissent après `0.005 s`. `fetch_with_retry` acquiert d'abord le sémaphore puis boucle `for attempt in range(1, 4)` : c'est la concurrence qui est limitée, pas le nombre de tentatives d'une même tâche.
- **Timeout vs retry** : `except asyncio.TimeoutError: return None, "timeout"` sort immédiatement de la boucle. C'est conforme à l'énoncé de l'atelier mais discutable : un timeout est typiquement une erreur transitoire à retenter, avec un budget global. Le travail demandé vous fait expliciter ce choix. Notez que le sémaphore est tenu pendant tout le retry, y compris les pauses : si un service est lent, des tâches peuvent monopoliser les jetons en attendant.
- **Retry de `o2`** : à la première tentative, `ConnectionError` est attrapée ; comme `attempt != 3`, la coroutine dort `0.001 s` puis essaie à nouveau. À la deuxième tentative, `fetch` réussit. Le résultat final compte donc `tentatives_o2=2`. Pour un backoff (travail 2), remplacez le sommeil fixe par `min(cap, base * 2 ** attempt) + random.uniform(0, jitter)` ; pour tester sans fragilité, injectez une fonction de sommeil déterministe ou un générateur de nombres aléatoires et vérifiez les bornes, pas une valeur exacte.
- **Résultats et ordre** : `asyncio.gather` retourne les résultats dans l'ordre des coroutines fournies, même si `o3` termine plus tard. Le code trie ensuite `successes` et `failures` pour un rapport stable. Le temps total est dominé par `o3` (environ `0,05 s` au timeout), pas par la somme des durées : les attentes se chevauchent.
- **Alternatives à observer** : remplacez le sémaphore par une `asyncio.Queue(maxsize=2)` avec un producteur qui pousse les identifiants et des consommateurs qui retirent ; quand le producteur est plus rapide que les consommateurs, `await queue.put(...)` le bloque, ce qui est la backpressure explicite. Mesurez le temps avec `limit=1`, `2`, `4` : le gain n'est pas linéaire, car le goulot se déplace vers le timeout de `o3`, la latence du service ou la limite.
- **Piège bloquant** : si `fetch` appelle `time.sleep(0.05)` au lieu d'`await asyncio.sleep(0.05)`, la boucle entière est immobilisée pendant ce temps ; aucune autre tâche ne progresse, et les timeouts ne se déclenchent pas pendant le blocage. La correction est `await asyncio.to_thread(time.sleep, 0.05)` (ou un client véritablement asynchrone), en gardant à l'esprit que `to_thread` ne parallélise pas du CPU pur à cause du GIL et consomme un thread du pool.
- **Gestion des tâches** : dans cet atelier, `gather` attend toutes les tâches avant de rendre la main. Dans un service, si une tâche échoue et que vous voulez arrêter les autres, conservez les références, annulez-les dans un `finally`, puis attendez-les en absorbant `CancelledError` après nettoyage. `asyncio.TaskGroup` (Python 3.11+) fait cette annulation structurée et regroupe les erreurs dans un `ExceptionGroup`.

**Travail demandé** :

1. Pourquoi `o3` échoue-t-il en timeout sans être retenté ? Dans quel cas un timeout doit-il être retenté ?
2. Ajoutez un backoff exponentiel avec jitter entre les tentatives de `o2`. Comment testez-vous le déterminisme sans rendre le test fragile ?
3. Remplacez le `Semaphore(2)` par une file bornée producteur/consommateur. Quelle est la différence de comportement quand la source est plus rapide que le consommateur ?
4. Mesurez le temps total avec une limite de 1, 2 et 4. Pourquoi le gain n'est-il pas toujours linéaire ?
5. Que se passe-t-il si `fetch` appelle `time.sleep(0.05)` au lieu de `await asyncio.sleep(0.05)` ? Corrigez avec `to_thread`.

**Résultat attendu** : `ok=['ok:o1', 'ok:o2', 'ok:o4']`, `echecs=['o3:timeout']`, `tentatives_o2=2`, `total_tentatives=5`. Le temps total est d'environ 0,05 s (le timeout de `o3`) et non la somme des durées ; `o2` est retenté une fois après son erreur transitoire.

### Dépannage

- **La boucle est bloquée** : un appel synchrone (`time.sleep`, `requests`, lecture lourde) a été fait sans `await` ; utilisez une bibliothèque async ou `to_thread`.
- **`RuntimeError: asyncio.run() cannot be called from a running event loop`** : vous appelez `asyncio.run` dans une coroutine ou un notebook ; utilisez `await` directement dans la coroutine.
- **Une tâche ne s'exécute jamais** : une coroutine créée sans `create_task` ou sans `await` n'est pas planifiée.
- **Le programme ne se termine pas** : une tâche ou un exécuteur n'a pas été attendu/arrêté ; annulez les tâches et fermez les clients dans un `finally`.

## 7.4 Quiz

1. Quelle différence entre concurrence et parallélisme ?
2. Pourquoi `time.sleep` est-il interdit dans une coroutine asyncio ?
3. Quand utiliser threads, processus, et `asyncio` ?
4. Quelles erreurs faut-il retenter, et lesquelles ne faut-il jamais retenter ?
5. À quoi sert la backpressure, et comment l'implémenter avec asyncio ?

> **À retenir**
> Choisissez le modèle d'exécution selon la charge : `asyncio` pour les I/O non bloquantes, threads pour les I/O bloquantes, processus pour le CPU. Bornez toujours la concurrence, mettez des timeouts à chaque frontière, retentez uniquement le transitoire et laissez l'annulation nettoyer les ressources.

# Module 8 — Tests, qualité et CI/CD

> **Objectifs**
>
> - Écrire des tests utiles qui vérifient des comportements et des cas limites, avec `unittest` ou `pytest`.
> - Utiliser fixtures, paramétrage, mocks, `tmp_path` et `monkeypatch` à bon escient, sans sur-mocker.
> - Configurer ruff, mypy/pyright, la couverture, pre-commit et une CI reproductible avec uv.
> - Comprendre ce que la couverture mesure, ce qu'elle ne mesure pas, et comment lutter contre les tests fragiles.
> - Réaliser le TP 6 : suite de tests, configuration qualité et workflow CI.

**Durée** : 5 h · **Prérequis** : modules 1 à 6 · **TP associé** : TP 6.

## 8.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 6 ; savoir écrire une fonction et une classe, lire une assertion, lancer une commande dans un terminal et comprendre ce qu'est un code de sortie. Vous devez avoir déjà exécuté un test ou au moins une vérification manuelle d'une fonction ; aucune expérience de CI n'est nécessaire.

Vocabulaire à fixer avant d'écrire la suite de tests :

- **Test unitaire / intégration / bout en bout (E2E)** : le test unitaire isole une fonction ou un objet sans dépendance réelle ; le test d'intégration fait collaborer plusieurs composants (fichier + validation + agrégation) ; le test E2E traverse la CLI ou l'API complète. Plus le test est large, plus il est réaliste mais lent et fragile ; la pyramide rappelle cet équilibre.
- **Fixture** : ressource préparée et nettoyée par le framework (`tmp_path`, base de données de test, faux client). Dans pytest, une fixture est une fonction décorée qui produit une valeur (souvent avec `yield`) ; dans `unittest`, `setUp`/`tearDown` jouent un rôle voisin.
- **Paramétrage** : `@pytest.mark.parametrize` ou `subTest` exécute le même corps de test pour plusieurs entrées et rapporte chaque cas séparément, sans dupliquer le code.
- **Mock / fake / stub / spy** : un **fake** est une implémentation simplifiée mais fonctionnelle (dépôt en mémoire, fausse horloge) ; un **stub** renvoie des réponses fixes ; un **spy** enregistre les appels ; un **mock** combine réponses et attentes d'interaction. Utilisez un fake pour remplacer une dépendance métier, un mock pour vérifier un effet de bord précis. `create_autospec` vérifie la signature des appels ; un `Mock` nu accepte n'importe quoi et laisse passer des bugs.
- **Couverture de lignes / branches / mutation** : la couverture de lignes compte les instructions exécutées ; la couverture de branches vérifie les deux issues des conditions ; les tests de mutation modifient volontairement le code pour voir si les tests détectent l'altération. Une couverture de 100 % sans assertions utiles ne prouve rien.
- **Test fragile (flaky)** : test qui échoue de façon non déterministe à cause de l'horloge, de l'ordre, du réseau, de l'état partagé ou d'un `sleep`. Corrigez la cause (injectez une horloge, un répertoire temporaire, un événement) plutôt que de relancer automatiquement.
- **Lint / formatage / typage statique** : `ruff check` cherche des problèmes de qualité et de style ; `ruff format` normalise le formatage ; mypy/pyright vérifient les types. Ces contrôles sont rapides et complémentaires des tests.
- **Pre-commit** : hooks exécutés avant chaque commit (ruff, formatage, détection de secrets). Ils doivent rester rapides ; les tests lents et la CI complète n'y ont pas leur place.
- **CI / matrice / artefact / cache** : la CI rejoue l'installation, le lint, le typage et les tests dans un environnement neuf. Une matrice teste plusieurs versions de Python ; un artefact est un fichier produit (wheel, rapport JUnit, couverture) conservé après le job ; un cache accélère les téléchargements mais ne doit pas figer un environnement incohérent.
- **Verrouillage** : `uv.lock` fixe les versions et hashes ; en CI, `uv sync --frozen` (ou `--locked`) refuse un environnement qui ne correspond pas au lock.

**Analogie** : une suite de tests est un **filet de sécurité** avec des mailles de tailles différentes. Les tests unitaires sont les mailles fines autour des règles métier ; les tests d'intégration vérifient les coutures entre pièces ; les E2E vérifient que le produit complet tient debout. La CI est le contrôle technique qui rejoue tous les essais avant de laisser partir la voiture ; un voyant vert ne garantit pas l'absence de défaut non testé.

```text
                 pyramide de tests (équilibre, pas dogme)
                     ┌─────────────┐
                     │    E2E      │  lent, réaliste, peu nombreux
                   ┌─┴─────────────┴─┐
                   │   intégration   │  fichiers, CLI, base, contrat
                 ┌─┴─────────────────┴─┐
                 │     unitaires       │  rapides, nombreux, ciblés
                 └─────────────────────┘

développeur ──▶ pre-commit (ruff, format, secrets) ──▶ commit
                                                         │
                                                         ▼
push / PR ──▶ CI : sync --frozen ─▶ lint ─▶ typecheck ─▶ tests ─▶ build wheel
                                                         │
                              rapports (couverture, JUnit) + artefact ──▶ revue/publication
```

Un **test** est une exécution contrôlée du code qui vérifie une attente. Les tests unitaires ciblent une fonction ou un objet isolé, les tests d'intégration vérifient la collaboration de plusieurs composants (fichier + validation + agrégation, par exemple), les tests de bout en bout traversent la CLI ou l'API complète. La pyramide des tests n'est pas une loi : elle rappelle que trop de tests E2E lents et fragiles coûtent cher, tandis que des tests unitaires bien ciblés donnent un retour rapide. Pour un pipeline de données, les tests d'intégration sur des échantillons réalistes sont souvent les plus précieux.

Un bon test est **déterministe**, **isolé**, **lisible** et **rapide**. Déterministe : pas d'horloge réelle, pas d'aléatoire non seedé, pas de réseau, pas de base partagée. Isolé : il ne dépend pas de l'ordre d'exécution ni des résidus d'un autre test. Lisible : le nom décrit le comportement attendu (`test_rejette_quantite_negative`), la structure suit Arrange-Act-Assert et les assertions sont explicites. Rapide : la suite complète doit pouvoir tourner à chaque modification ; les tests lents vont dans une suite séparée (marqueur `integration` ou `slow`).

Le **mock** remplace une frontière lente ou non déterministe (appel HTTP, base, horloge, système de fichiers) pour contrôler le scénario et vérifier les interactions. Il ne doit pas remplacer la logique métier que l'on veut tester : un test qui mocke tout ne teste que le mock. Préférez les fakes en mémoire (un dépôt qui stocke dans un dictionnaire) aux mocks d'interfaces internes ; utilisez `Mock`/`patch` pour vérifier un effet de bord précis (notification, appel à un client externe) avec `assert_called_once_with`. Pour les fichiers, utilisez un répertoire temporaire (`tmp_path` dans pytest, `TemporaryDirectory` dans `unittest`).

La **couverture** mesure les lignes ou branches exécutées par les tests ; 100 % de couverture ne garantit pas l'absence de bugs, et une couverture faible indique des zones non testées. Utilisez-la comme indicateur, pas comme objectif absolu : un seuil sur les modules critiques et une revue des branches non couvertes sont plus utiles qu'un pourcentage global. Les tests de **mutation** (par exemple avec `mutmut` ou `cosmic-ray`) vérifient si les tests détectent des changements volontaires du code ; ils sont lents mais révèlent les assertions faibles.

L'**outillage** libère l'attention pour la conception : `ruff` pour lint et formatage (très rapide), `mypy` ou `pyright` pour le typage, `pytest` pour les tests, `pre-commit` pour exécuter les contrôles avant commit, `uv` pour verrouiller et installer les dépendances. La **CI** rejoue les mêmes commandes que le développeur dans un environnement propre, sur plusieurs versions de Python si nécessaire. Une CI qui ne peut pas être reproduite localement devient une boîte noire ; documentez les commandes dans le README et dans `pyproject.toml`.

## 8.1 Écrire et organiser les tests

Avec `pytest`, les tests sont des fonctions `test_*`, les assertions sont natives (`assert x == y`), et les **fixtures** fournissent des ressources avec un cycle de vie clair (création, yield, nettoyage). Le **paramétrage** (`@pytest.mark.parametrize`) évite de dupliquer un test pour plusieurs entrées. Les builtins `tmp_path`, `monkeypatch`, `capsys` couvrent les fichiers, variables d'environnement et sorties standard sans dépendance externe.

```pytest
from pathlib import Path
import pytest
from orders.domain import OrderLine, InvalidOrderError


@pytest.mark.parametrize(
    ("quantity", "price", "expected"),
    [(1, 100, 100), (3, 250, 750), (0, 100, None)],
)
def test_total_ligne(quantity: int, price: int, expected: int | None) -> None:
    if expected is None:
        with pytest.raises(InvalidOrderError):
            OrderLine("SKU-A", quantity, price)
    else:
        assert OrderLine("SKU-A", quantity, price).total_cents == expected


def test_ecrit_le_rapport(tmp_path: Path) -> None:
    target = tmp_path / "rapport.json"
    write_report(target, {"valides": 3})
    assert target.read_text(encoding="utf-8").startswith("{")
```

Avec `unittest`, les tests sont des méthodes d'une classe héritant de `TestCase`, les assertions sont des méthodes (`assertEqual`, `assertRaises`, `assertRaisesRegex`), et `subTest` permet de regrouper des cas sans s'arrêter au premier échec. `unittest.mock.patch` remplace un attribut pendant un bloc `with`. `unittest` est dans la bibliothèque standard, ce qui est pratique pour un projet sans dépendance de test ; `pytest` est plus concis et dispose d'un écosystème riche de plugins. Choisissez une convention et évitez de mélanger les deux styles dans un même dépôt, sauf migration planifiée.

Les **cas à tester** pour un domaine ou un pipeline :

1. Cas nominal avec des valeurs représentatives.
2. Cas limites : zéro, négatif, maximum, chaîne vide, liste vide, date à minuit, changement de mois/année, fuseau horaire.
3. Erreurs attendues : bon type d'exception, bon message ou code, pas d'effet de bord partiel.
4. Invariants : un objet valide reste valide après une transformation, une remise ne rend pas un total négatif.
5. Idempotence : relancer le traitement sur le même lot donne le même résultat.
6. Données invalides : ligne rejetée, fichier vide, colonne manquante, doublon, encodage, BOM.
7. Sérialisation : aller-retour JSON/Parquet, schéma stable, champs optionnels.

**Tests fragiles (flaky)** : ils échouent aléatoirement à cause du temps, de l'ordre, du réseau, du fuseau horaire ou de l'état partagé. Injectez une horloge, un générateur aléatoire seedé, un répertoire temporaire et des clients factices. Utilisez des timeouts généreux pour les tests d'intégration et marquez-les pour ne pas les exécuter à chaque sauvegarde. Évitez les `sleep` dans les tests ; attendez un événement ou une condition avec une limite.

### 8.1.1 Couverture, branches et mutation : ce que le chiffre cache

La couverture de lignes compte les instructions exécutées par les tests. Sur une fonction de 100 lignes, 90 % de couverture signifie que 10 lignes n'ont jamais tourné ; si ces lignes contiennent le traitement d'une erreur de fichier ou d'une date limite, le pourcentage rassure à tort. La **couverture de branches** (`branch = true` dans la configuration) vérifie aussi que les deux issues d'un `if`, d'un `match` ou d'une expression booléenne ont été prises ; elle détecte par exemple un test qui ne couvre que la branche « valide » d'une validation. Un test sans assertion peut atteindre 100 % de couverture sans rien vérifier : la couverture mesure l'exécution, pas la qualité des oracles. Les tests de **mutation** (mutmut, cosmic-ray) changent volontairement le code (`>` en `>=`, `+` en `-`, `0` en `1`) et vérifient qu'au moins un test échoue ; un score de mutation faible révèle des assertions trop laxistes, même à couverture parfaite.

En pratique, fixez des objectifs différenciés : un seuil élevé sur les modules de domaine et de validation, un seuil plus bas sur les adaptateurs et la CLI, et surtout une **couverture des différences** (diff coverage) élevée sur chaque pull request. Refusez les tests qui ne font qu'appeler le code pour faire monter le compteur ; vérifiez plutôt que chaque cas limite identifié dans la spécification a un test qui échoue si l'invariant est cassé. Pour les branches dépendant du temps, injectez une horloge plutôt que d'utiliser `datetime.now()` ou `sleep`, comme le montre l'exemple suivant : la validité d'un jeton est testée à la seconde limite et une seconde après, avec des dates UTC explicites.

```python
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable


@dataclass(frozen=True, slots=True)
class Token:
    value: str
    expires_at: datetime


def is_valid(token: Token, clock: Callable[[], datetime]) -> bool:
    return clock() < token.expires_at


now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)


def fixed_clock() -> datetime:
    return now


token = Token("abc", now + timedelta(seconds=30))
print(f"valide_maintenant={is_valid(token, fixed_clock)}")
print(f"valide_apres_31s={is_valid(token, lambda: now + timedelta(seconds=31))}")
```

L'horloge injectée rend le test déterministe et rapide : `fixed_clock` retourne un instant fixe, et une lambda simule le futur sans attendre. Le même principe s'applique aux identifiants (générateur ou fonction `new_id` injectée), aux tirages aléatoires (`random.Random(seed)`), aux répertoires (`tmp_path`) et aux clients réseau (un faux client en mémoire). Si un test utilise `datetime.now()` sans fuseau, il peut échouer selon la machine ou le passage à l'heure d'été ; imposez des dates `timezone.utc` et des comparaisons sur des instants, pas sur des chaînes formatées localement.

### 8.1.2 Doubles de test : fake, stub, mock et pièges d'`autospec`

Les termes se recouvrent mais recouvrent des contrats différents. Un **dummy** ne sert qu'à remplir un paramètre ; un **stub** renvoie des réponses prédéfinies ; un **spy** enregistre les appels pour qu'on les inspecte ; un **mock** combine réponses et attentes d'interaction ; un **fake** est une implémentation simplifiée mais fonctionnelle (dépôt en mémoire, client HTTP simulé, horloge contrôlée). Pour une dépendance métier (dépôt, client, horloge), préférez un **fake** : il se comporte comme l'interface, survit à l'évolution des méthodes internes et permet des tests de scénario lisibles. Gardez `Mock` pour vérifier un effet de bord précis vers l'extérieur (envoi d'email, appel à un webhook) et n'assertionnez les appels que lorsque l'interaction **est** le contrat, pas une implémentation choisie par hasard.

Deux pièges sont fréquents. D'abord, `patch` doit cibler l'endroit où le nom est **utilisé**, pas où il est défini : si `orders.cli` importe `send_email` depuis `orders.email`, patchez `orders.cli.send_email` ; patcher `orders.email.send_email` ne remplace pas la référence déjà liée dans `orders.cli`. Ensuite, un `Mock` nu accepte n'importe quel argument et n'importe quelle signature : un test peut passer avec un appel faux qui échouerait en production. `create_autospec(Classe, instance=True)` ou `spec=` vérifie la signature à l'appel et refuse les méthodes inexistantes ; `spec_set=True` empêche aussi de créer un attribut fantôme que la vraie classe n'a pas. Les mocks sans spécification sont utiles pour les objets tiers dynamiques, pas pour votre propre code.

```python
from typing import Protocol
from unittest.mock import Mock, create_autospec


class Notifier(Protocol):
    def send(self, order_id: str, total_cents: int) -> None: ...


class FakeNotifier:
    def __init__(self) -> None:
        self.sent: list[tuple[str, int]] = []

    def send(self, order_id: str, total_cents: int) -> None:
        self.sent.append((order_id, total_cents))


loose = Mock()
loose.send("o1", 100, "argument_de_trop")

strict = create_autospec(Notifier, instance=True)
strict.send("o1", 100)
try:
    strict.send("o1", "bad", "argument_de_trop")
except TypeError as exc:
    print(f"autospec_refuse={type(exc).__name__}")

fake = FakeNotifier()
fake.send("o1", 100)
print(f"mock_accepte_tout=True autospec_appels={len(strict.send.call_args_list)} fake={fake.sent}")
```

Le fake conserve un état lisible ; le mock typé garantit que l'appel respecte le contrat. Pour les objets aléatoires ou temporels, injectez une fonction (`clock`, `new_id`) ou un `random.Random(seed)` plutôt que de patcher `datetime`: le test reste déterministe et ne dépend pas d'un détail d'import.

## 8.2 Qualité, pré-commit et CI

`pyproject.toml` centralise la configuration des outils. Exemple minimal :

```toml
[tool.ruff]
line-length = 100
target-version = "py310"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF"]
ignore = ["E501"]

[tool.mypy]
python_version = "3.10"
strict = true
warn_unused_ignores = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q --strict-markers"
markers = ["integration: tests lents ou dependants de l'environnement"]

[tool.coverage.run]
branch = true
source = ["orders"]

[tool.coverage.report]
show_missing = true
skip_covered = true
```

`ruff` remplace flake8, isort et black dans de nombreux projets : `ruff check .` pour le lint, `ruff format .` pour le formatage, `ruff check --fix .` pour les corrections sûres. Activez les règles par catégorie (`E`, `F`, `I`, `B`, `UP`, `SIM`, `RUF`) et ajoutez `S` (bandit) pour la sécurité si pertinent. `mypy --strict` ou `pyright` en mode strict détecte les erreurs de types ; commencez par les modules critiques et étendez progressivement, avec des exceptions explicites plutôt qu'un `# type: ignore` global.

Le fichier `.pre-commit-config.yaml` exécute les contrôles rapides avant chaque commit : `ruff`, `ruff-format`, `mypy` sur les fichiers modifiés, détection de secrets, vérification des fins de ligne. Ne mettez pas de tests lents dans pre-commit ; réservez-les à la CI ou à un hook manuel. Les hooks doivent être installés (`pre-commit install`) et la CI doit exécuter les mêmes contrôles pour éviter les contournements locaux.

Un workflow GitHub Actions typique :

```yaml
name: ci
on: [push, pull_request]

jobs:
  quality:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python: ["3.10", "3.12", "3.13"]
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true
      - run: uv python install ${{ matrix.python }}
      - run: uv sync --frozen --all-groups
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy src tests
      - run: uv run pytest --cov=orders --cov-report=term-missing
```

**Lecture pas à pas de la configuration et du workflow CI.** Les deux fichiers décrivent le même contrat à deux endroits : les outils et la CI doivent lancer les mêmes commandes.

1. **`[tool.ruff]` et `[tool.ruff.lint]`** : `line-length = 100` et la cible `py310` alignent le formatage et les règles sur la version minimale supportée. `select` active des familles de règles (erreurs, imports, bugs, modernisation, simplifications) ; `ignore = ["E501"]` désactive la règle de longueur de ligne, ce qui est cohérent si le formateur gère déjà les retours à la ligne. Changez une famille consciemment, pas par copier-coller.
2. **`[tool.mypy]`** : `strict = true` active l'ensemble des vérifications strictes ; commencez sur les modules critiques si le dépôt est legacy. `warn_unused_ignores` signale les `# type: ignore` devenus inutiles.
3. **`[tool.pytest.ini_options]`** : `testpaths = ["tests"]` limite la découverte, `addopts = "-q --strict-markers"` rend la sortie concise et fait échouer un marqueur inconnu (donc une faute de frappe dans `@pytest.mark.integation`). Le marqueur `integration` est déclaré pour que `-m "not integration"` soit fiable.
4. **`[tool.coverage.run]` et `report`** : `branch = true` mesure les branches, `source = ["orders"]` limite la mesure au paquet, `show_missing` affiche les lignes non couvertes. Sans `source`, la couverture peut inclure les tests eux-mêmes et gonfler le chiffre.
5. **Workflow CI** : `on: [push, pull_request]` déclenche à chaque poussée et PR ; `matrix.python` teste plusieurs versions ; `actions/checkout` récupère le dépôt ; `setup-uv` installe uv ; `uv python install` installe la version demandée ; `uv sync --frozen --all-groups` recrée l'environnement exact du lock. Ensuite chaque étape est indépendante et doit échouer si elle échoue : lint, format check, typage, tests avec couverture.
6. **À observer** : la CI n'utilise jamais `uv run` avant `uv sync --frozen`, ce qui garantit que l'environnement est construit à partir du lock et non mis à jour implicitement. `ruff format --check` ne modifie pas les fichiers : il échoue s'ils ne sont pas formatés, contrairement à `ruff format`. Ajoutez `--cov-report=xml` et un seuil pour voir comment un échec de couverture apparaît dans les logs, puis rendez le seuil volontairement absurde (100 %) pour vérifier qu'il échoue réellement.
7. **À observer côté sécurité** : les actions sont ici référencées par tag (`@v4`, `@v5`), pratique courante mais mutable ; pour un workflow sensible, épinglez par SHA. Les permissions ne sont pas explicites dans cet exemple : ajoutez `permissions: contents: read` au niveau du workflow et vérifiez qu'aucun job n'a besoin de plus.

`uv sync --frozen` installe exactement les versions du lockfile et échoue si le lockfile n'est pas à jour ; c'est ce que l'on veut en CI. En local, `uv lock` met à jour le lockfile après un changement de dépendances, et `uv run` synchronise l'environnement avant d'exécuter la commande. Pour la **publication**, `uv build` produit wheel et sdist, `uv publish` envoie sur PyPI avec un token stocké dans les secrets CI ; ne publiez jamais depuis un poste avec des identifiants en clair.

La **sécurité de la chaîne CI** compte : épinglez les actions par SHA pour les workflows sensibles, limitez les permissions (`permissions: contents: read`), n'exécutez pas de code de PR non fiable avec des secrets, et auditez les dépendances (`pip-audit`, `uv x pip-audit` ou l'outil équivalent). Le module 9 approfondit ces aspects.

### 8.2.1 Rendre la CI rapide et reproductible sans masquer les échecs

Une CI utile est **courte sur le retour** et **fiable sur le verdict**. Le cache uv doit être indexé par le contenu du lock et de la version de Python : réutiliser un cache d'environnement `.venv` entre versions ou entre branches peut produire des imports fantômes et des résultats non reproductibles. Préférez mettre en cache le répertoire de cache d'uv (téléchargements de wheels) et laisser `uv sync --locked --no-dev` reconstruire l'environnement à partir du lock ; c'est rapide et sûr. Une matrice de versions doit tester au minimum la version la plus ancienne supportée (`requires-python`) et la plus récente ciblée, avec `fail-fast: false` pour voir toutes les combinaisons en une exécution. Séparez les jobs : lint et typage (rapides, sans réseau), tests unitaires, tests d'intégration avec services éventuels, build de l'artefact. Le build de la wheel se fait une fois et l'artefact est réutilisé pour les tests d'installation et la publication, plutôt que d'être reconstruit à chaque étape.

Les échecs doivent rester visibles : ne relancez pas automatiquement une suite entière pour masquer un test instable ; identifiez le test, marquez-le avec un lien vers le ticket et une échéance, ou corrigez la cause (horloge, ordre, ressource partagée, attente trop courte). Les tests réellement lents vont dans un job séparé déclenché sur la branche principale ou planifié, avec un budget de durée explicite. Enfin, stockez les rapports (JUnit, couverture, SBOM) comme artefacts avec une durée de rétention adaptée, et vérifiez que les permissions par défaut du workflow sont en lecture seule ; une CI qui peut publier ou écrire dans le dépôt depuis une pull request externe est une surface d'attaque, pas seulement un problème de configuration.

### 8.2.2 Paralléliser et sélectionner les tests sans casser l'isolement

Le temps de CI se décompose en installation, collecte, exécution et publication des rapports. Pour 1 200 tests à 0,4 s, l'exécution série coûte 480 s ; avec quatre workers parfaits, on descend à 120 s, mais l'overhead de démarrage, de collecte et de fixtures partagées porte souvent le gain réel à 2,5–3×, pas 4×. Parallélisez en priorité les tests unitaires sans état partagé (`pytest-xdist -n auto`), isolez les tests d'intégration qui partagent une base ou un port, et évitez que chaque worker recrée une image Docker coûteuse : une fixture de session ou un service éphémère par worker avec un schéma dédié est souvent le bon compromis. Le nombre de workers doit suivre les cœurs disponibles et la mémoire : quatre workers qui chargent chacun un DataFrame de 2 Go tuent la machine plus sûrement qu'ils n'accélèrent la suite.

Séparez les suites par **marqueurs** (`unit`, `integration`, `slow`) et exécutez en pré-commit uniquement un sous-ensemble rapide et déterministe ; la CI complète tourne sur chaque pull request, et une suite lourde ou de mutation peut tourner la nuit ou sur la branche principale. Activez la randomisation de l'ordre (`pytest-randomly`) périodiquement pour détecter les dépendances d'ordre cachées, et combinez les rapports de couverture des workers (`coverage combine`) avant d'appliquer le seuil ; sinon chaque worker mesure un fragment et fait échouer un seuil global. Un test instable ne se corrige pas par un `retry` automatique systématique : mesurez sa fréquence, isolez la cause (course, horloge, port, cache) ou retirez-le du chemin bloquant avec un ticket et une date, en gardant une trace visible dans les rapports.

> **Erreur de débutant** : mocker toute la chaîne au point de ne tester que le mock, viser 100 % de couverture avec des assertions faibles, ou « corriger » un test instable en ajoutant `sleep` ou un retry automatique. Préférez des fakes en mémoire, testez les comportements et les cas limites, injectez l'horloge et le système de fichiers (`tmp_path`, `monkeypatch`), et cherchez la cause d'un test flaky (ordre, réseau, état partagé) avant de le relancer.

> **En production / DevOps** : la CI doit rejouer exactement les commandes locales : `uv sync --frozen`, `ruff check`, `ruff format --check`, `mypy`/`pyright`, `pytest`, puis build. Utilisez une matrice pour les versions Python supportées, une clé de cache qui inclut `uv.lock`, des artefacts pour les rapports, des permissions minimales (souvent `contents: read`) et un épinglage des actions par SHA. Aucun secret dans les jobs de PR ; un test qui dépend du réseau va dans une suite dédiée et marquée.

> **À savoir expliquer** : ce que mesure réellement la couverture et ce qu'elle ne prouve pas, la différence entre fake, stub, spy et mock, pourquoi un test dépendant de l'ordre ou de l'horloge devient fragile, et pourquoi la CI doit utiliser le lockfile et un environnement neuf.

## 8.3 TP 6 — Suite de tests, qualité et CI

**Objectif** : écrire une suite `unittest` exécutable sans dépendance externe, couvrir les cas nominaux et limites, utiliser un mock pour une frontière, et fournir la configuration qualité/CI.

```python
from __future__ import annotations

import io
import unittest
from dataclasses import dataclass
from typing import Callable
from unittest.mock import Mock


class InvalidOrderError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if not self.sku:
            raise InvalidOrderError("sku obligatoire")
        if self.quantity <= 0:
            raise InvalidOrderError("quantite doit etre positive")
        if self.unit_price_cents < 0:
            raise InvalidOrderError("prix unitaire negatif")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


def apply_discount(total_cents: int, percent: int) -> int:
    if total_cents < 0:
        raise InvalidOrderError("total negatif")
    if not 0 <= percent <= 100:
        raise InvalidOrderError("remise hors bornes")
    return total_cents * (100 - percent) // 100


def finalize_order(order_id: str, total_cents: int, notifier: Callable[[str, int], None]) -> dict[str, object]:
    if total_cents <= 0:
        raise InvalidOrderError("total nul ou negatif")
    notifier(order_id, total_cents)
    return {"order_id": order_id, "total_cents": total_cents}


class TestOrderLine(unittest.TestCase):
    def test_total_nominal(self) -> None:
        line = OrderLine("SKU-A", 3, 250)
        self.assertEqual(line.total_cents, 750)

    def test_quantite_negative_refusee(self) -> None:
        with self.assertRaisesRegex(InvalidOrderError, "quantite"):
            OrderLine("SKU-A", 0, 100)
        with self.assertRaisesRegex(InvalidOrderError, "quantite"):
            OrderLine("SKU-A", -1, 100)

    def test_sku_vide_refuse(self) -> None:
        with self.assertRaisesRegex(InvalidOrderError, "sku"):
            OrderLine("", 1, 100)

    def test_remise_nominale_et_bornes(self) -> None:
        self.assertEqual(apply_discount(6000, 10), 5400)
        self.assertEqual(apply_discount(6000, 0), 6000)
        self.assertEqual(apply_discount(6000, 100), 0)
        for percent in (-1, 101):
            with self.subTest(percent=percent):
                with self.assertRaisesRegex(InvalidOrderError, "remise"):
                    apply_discount(6000, percent)


class TestFinalizeOrder(unittest.TestCase):
    def test_notifie_une_fois(self) -> None:
        notifier = Mock()
        result = finalize_order("cmd-1", 5400, notifier)
        notifier.assert_called_once_with("cmd-1", 5400)
        self.assertEqual(result["total_cents"], 5400)

    def test_ne_notifie_pas_en_erreur(self) -> None:
        notifier = Mock()
        with self.assertRaises(InvalidOrderError):
            finalize_order("cmd-1", 0, notifier)
        notifier.assert_not_called()


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestOrderLine)
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(TestFinalizeOrder))
    buffer = io.StringIO()
    result = unittest.TextTestRunner(stream=buffer, verbosity=0).run(suite)
    print(f"ok={result.wasSuccessful()} tests={result.testsRun} echecs={len(result.failures) + len(result.errors)}")
```

**Lecture pas à pas du TP et ce qu'il faut observer** :

- **`OrderLine` et `apply_discount`** : ce sont les objets sous test. `OrderLine.__post_init__` vérifie SKU non vide, quantité positive, prix non négatif ; `apply_discount` vérifie le total non négatif et la borne `0 <= percent <= 100`. Les tests ne répètent pas l'implémentation : ils appellent l'API publique et observent le résultat ou l'exception.
- **`TestOrderLine`** : `test_total_nominal` vérifie un cas simple (3 × 250 = 750). `test_quantite_negative_refusee` regroupe deux cas (0 et -1) dans un seul test ; si le premier échoue, le second n'est pas exécuté. C'est acceptable pour deux assertions très proches, mais un `subTest` ou un paramétrage produit un rapport par cas et évite de masquer le second lorsque le premier casse. `test_remise_nominale_et_bornes` couvre les valeurs 0 et 100 (cas limites) et utilise `subTest` pour -1 et 101 : le test continue après un échec de sous-cas et signale chaque pourcentage fautif.
- **`TestFinalizeOrder` et le `Mock`** : le notifier est un effet de bord externe (envoi d'email, webhook). Ici, l'interaction **est** le contrat : on vérifie qu'il est appelé une fois avec les bons arguments, et qu'il ne l'est pas si le total est invalide. C'est un usage légitime du mock. Pour une dépendance plus riche (dépôt, client HTTP), préférez un fake en mémoire ou `create_autospec` pour contrôler la signature ; un `Mock` nu accepterait un nombre d'arguments erroné.
- **Exécution** : le bloc `if __name__ == "__main__"` charge les deux classes, exécute la suite et imprime `ok=True tests=6 echecs=0`. Dans un projet réel, on lance `python -m unittest` ou `pytest` ; le bloc manuel sert ici à rendre le résultat visible sans installer d'outil.
- **Limites à couvrir par le travail demandé** : `apply_discount` avec un total négatif, un très grand entier (pas de débordement en Python, mais le comportement de `percent` flottant doit être décidé : type `int` est une annotation, pas un contrôle runtime, donc `10.5` passerait et produirait un résultat inattendu). Ajoutez les tests avant de « corriger » : un test qui échoue d'abord prouve qu'il détecte le comportement.
- **Test d'intégration** : écrivez un fichier JSONL dans un répertoire temporaire, exécutez la CLI du module 6 (idéalement via `main([...])` ou en sous-processus), vérifiez le code de sortie, le résumé sur stdout et l'absence de pollution sur stderr. Un test unitaire ne prouve pas que le câblage CLI-configuration-validation fonctionne.
- **Seuil de couverture et CI** : pour 5 personnes, un seuil de 80–90 % sur le domaine et un seuil plus bas sur les adaptateurs est plus utile qu'un 100 % global. Gardez hors de pre-commit les tests d'intégration lents, les tests de mutation, les scans de dépendances lourds et les builds complets ; mettez-les en CI ou en tâche nocturne, avec un budget de durée et un rapport conservé.

**Travail demandé** :

1. Pourquoi les tests `test_quantite_negative_refusee` et `test_remise_nominale_et_bornes` regroupent-ils plusieurs assertions ? Quel est l'intérêt de `subTest` ?
2. Ajoutez un test pour `apply_discount` avec un total négatif et un test pour un entier très grand. Que se passe-t-il si le pourcentage est un flottant ?
3. Transformez la suite `unittest` en tests `pytest` avec `@pytest.mark.parametrize`. Quels gains de lisibilité et quelles différences de comportement ?
4. Ajoutez un test d'intégration qui écrit un fichier JSONL temporaire, exécute la CLI du module 6 et vérifie le code de sortie et le résumé.
5. Proposez un seuil de couverture et une stratégie de CI pour un projet de 5 personnes. Quels tests devez-vous garder hors de pre-commit ?

**Résultat attendu** : `ok=True tests=6 echecs=0`. Le test du notifier vérifie l'appel exact et l'absence d'appel en cas d'erreur ; les tests de remise couvrent les bornes 0 et 100 et les valeurs invalides.

### Dépannage

- **`unittest` ne trouve pas les tests** : le fichier doit correspondre à `test*.py`, la classe hériter de `TestCase`, et les méthodes commencer par `test`.
- **Un test passe seul mais échoue en suite** : état partagé, variable globale, fichier non nettoyé ou ordre de dépendance ; isolez avec des fixtures et des temporaires.
- **`pytest` ne trouve pas le paquet** : avec un layout `src`, installez le projet en mode éditable (`uv sync`) ou configurez `pythonpath` ; ne bricolez pas `sys.path` dans chaque test.
- **Un test de temps est instable** : remplacez `sleep` et l'horloge réelle par une horloge injectée ou un événement ; marquez les tests réellement lents.

## 8.4 Quiz

1. Quelle différence entre test unitaire, d'intégration et de bout en bout ?
2. Pourquoi un mock ne doit-il pas remplacer la logique métier testée ?
3. Que mesure la couverture de code, et que ne mesure-t-elle pas ?
4. Pourquoi `uv sync --frozen` est-il préférable en CI ?
5. Comment rendre déterministes les tests dépendant du temps, du hasard ou de fichiers ?

> **À retenir**
> Des tests **déterministes et ciblés** protègent les comportements et les cas limites ; ruff, mypy/pyright, pre-commit et la CI automatisent la qualité sans remplacer la revue. La couverture est un indicateur, pas une preuve, et un lockfile figé rend la CI reproductible.

# Module 9 — Sécurité, supply chain et performance

> **Objectifs**
>
> - Appliquer les défenses essentielles contre l'injection, le path traversal, la désérialisation dangereuse et les secrets exposés.
> - Sécuriser la chaîne d'approvisionnement : lockfile, dépendances, index, audit, SBOM et permissions CI.
> - Mesurer la performance avant d'optimiser et choisir le bon levier : algorithme, structures, mémoire, I/O, vectorisation, concurrence.
> - Réaliser l'atelier : durcir les entrées et le lancement de commandes, puis profiler un pipeline.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 8 · **Atelier associé** : durcir les dépendances et profiler un pipeline.

## 9.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 8 ; savoir lire du code Python, manipuler des fichiers et des chemins, lancer une commande en sous-processus, lire un fichier JSON/YAML et comprendre ce qu'est une dépendance dans un projet. Aucune expertise en sécurité offensive n'est requise : le module insiste sur les défenses de conception et la mesure.

Vocabulaire à fixer avant de lire les attaques :

- **Frontière de confiance** : endroit où des données venant de l'extérieur entrent dans le système (requête, fichier, import, variable d'environnement, dépendance). Une donnée n'est fiable qu'après validation ou parce qu'elle vient d'une source maîtrisée.
- **Injection** : une donnée non fiable est interprétée comme du code ou une commande par un interpréteur (SQL, shell, template, expression). La défense est de passer la donnée comme valeur/paramètre, pas de la concaténer dans le code de l'interpréteur.
- **Path traversal / zip slip** : un chemin fourni par l'utilisateur (`../../etc/passwd`, `../` dans un membre d'archive) sort du répertoire autorisé. On résout le chemin et on vérifie qu'il reste sous la racine, ou on utilise une API de fichier sûre.
- **Désérialisation dangereuse** : charger un format qui peut reconstruire des objets et exécuter du code (`pickle`, `marshal`, certains YAML/XML). `pickle.loads` sur une source non fiable donne l'exécution de code ; préférez JSON + validation ou un format à schéma.
- **SSRF** : faire appeler par le serveur une URL interne ou sensible (métadonnées cloud, réseau privé). La validation texte de l'URL ne suffit pas : il faut contrôler la résolution DNS, les redirections, les schémas et idéalement le réseau de sortie.
- **Secret** : mot de passe, jeton, clé privée, chaîne de connexion. Ne pas le mettre dans le code, les logs, les arguments de commande visibles dans `ps` ou un message d'erreur ; le masquer dans les `repr` (`SecretStr`), limiter les permissions et le faire tourner s'il a fuité.
- **Supply chain** : ensemble des dépendances directes et transitives, outils de build, actions CI et images. La confiance ne s'arrête pas au paquet direct : un paquet transitif compromis ou un script d'installation peut exécuter du code dans votre build.
- **Lockfile / hash / provenance** : le lockfile fixe versions et hashes, ce qui garantit la reproductibilité, pas la sécurité du contenu ; la provenance (attestations de build, signatures) indique qui a construit quoi depuis quel commit. Un mainteneur compromis peut signer un artefact malveillant : la provenance est un signal, pas une preuve absolue.
- **SBOM** : inventaire des composants et de leurs versions, utile pour répondre vite à une alerte de vulnérabilité. À produire en CI et à conserver comme artefact.
- **Moindre privilège** : accorder au processus et à la CI seulement les droits nécessaires (secrets limités, `permissions: contents: read`, pas d'écriture depuis une PR de fork, utilisateur non root).
- **Métrique de performance** : latence (p50, p95, p99), débit, mémoire, CPU. La moyenne seule masque les queues. Un benchmark doit être reproductible : mêmes données, même machine, échauffement, répétitions, médiane.
- **Profilage** : mesurer où passe le temps ou la mémoire (`cProfile` CPU, `tracemalloc` mémoire, `py-spy` en production) avant d'optimiser. `tottime` est le temps propre d'une fonction, `cumtime` inclut les appels qu'elle déclenche.
- **Complexitéalgorithmique** : coût asymptotique d'une opération (`O(n)` pour une recherche linéaire, `O(1)` en moyenne pour une recherche dans un `set`). Choisir la bonne structure (ensemble, dictionnaire, index, format colonnaire) surpasse presque toujours les micro-optimisations de boucle.

**Analogie** : la défense applicative est un **bâtiment avec plusieurs portes contrôlées**. Chaque porte (SQL, shell, fichier, réseau, désérialisation) a son videur et son protocole ; on ne demande pas au visiteur de promettre qu'il est gentil. La supply chain est la chaîne des fournisseurs : vérifier l'identité et la provenance des colis ne remplace pas le contrôle à la réception, et un fournisseur compromis peut livrer un colis signé. La performance est la **mesure du trajet** avant de construire une autoroute : on mesure où se forment les embouteillages au lieu d'élargir toutes les rues.

```text
données non fiables (HTTP, fichier, env, message)
        │
        ▼
 ┌──────────────── sécurité à la frontière ────────────────┐
 │ valider type/taille/schema (Pydantic)                   │
 │ établir une politique (chemins, hôtes, schémas)         │
 │ utiliser l'API sûre :                                   │
 │   SQL paramétré | argv sans shell | safe_load/YAML      │
 │   JSON/Pydantic au lieu de pickle | resolve + racine    │
 │   ast.literal_eval au lieu d'eval | URLs/SSRF contrôlées│
 │ secrets : source maîtrisée, jamais loggés/affichés      │
 └──────────────────────────┬──────────────────────────────┘
                            ▼
                     domaine et transformations
                            │
                            ▼
          sortie encodée / fichiers atomiques / limites de ressources
```

En parallèle, la **supply chain** suit un autre flux :

```text
pyproject + lockfile ──▶ index de confiance ──▶ uv sync --frozen
        │                                            │
        ▼                                            ▼
 revue des nouvelles deps                    build isolé (wheel/sdist)
        │                                            │
        ▼                                            ▼
 audit (pip-audit) + SBOM                    provenance/signature + tests
        │                                            │
        └──────────────▶ publication / déploiement avec moindre privilège
```

La **sécurité applicative** commence par une carte des frontières de confiance : ce qui vient de l'utilisateur, du réseau, d'un fichier importé, d'une variable d'environnement ou d'une dépendance n'est pas fiable. Les attaques classiques ciblent ces frontières : injection SQL ou de commande, traversée de répertoire, désérialisation arbitraire (`pickle`), exécution de code (`eval`), SSRF, XXE, redirection ouverte, upload malveillant, déni de service par expression régulière ou boucle non bornée. La défense consiste à **valider à l'entrée**, **encoder à la sortie**, **utiliser des API sûres** et **limiter les privilèges**, pas à filtrer quelques chaînes interdites.

La **chaîne d'approvisionnement** (supply chain) inclut les dépendances directes et transitives, les outils de build, les actions CI et les images de conteneur. Les risques sont multiples : paquet malveillant ou typosquatting, dépendance compromise, version non verrouillée, script post-installation arbitraire, action GitHub non épinglée, secret exposé dans un log de build. Les contre-mesures sont connues : lockfile avec hashes, index de paquets de confiance, revue des nouvelles dépendances, audit régulier (`pip-audit`), SBOM, permissions minimales en CI, épinglage des actions par SHA, séparation des environnements et rotation des secrets.

La **performance** est une exigence comme une autre : elle se mesure, se définit par des objectifs (latence, débit, mémoire) et se vérifie. Optimiser sans mesurer conduit à complexifier le code sans gain. Profilez d'abord pour trouver le goulot : CPU (algorithme, boucles, parsing), mémoire (structures, copies, fuites), I/O (réseau, disque, base — souvent le vrai coût), ou contention (verrous, pool, GIL). Les leviers les plus rentables sont généralement algorithmiques et architecturaux avant les micro-optimisations : index, cache, lot, format colonnaire, requête SQL correcte, réduction des appels réseau, streaming.

## 9.1 Sécurité du code Python

**Injection** : ne construisez jamais une requête SQL, une commande shell ou un template par concaténation de chaînes. Pour SQL, utilisez des requêtes paramétrées (`cursor.execute("SELECT ... WHERE id = %s", (id,))`), jamais `f"SELECT ... {id}"`. Pour les sous-processus, passez une liste d'arguments et laissez `shell=False` (valeur par défaut) : `subprocess.run(["git", "status"], check=True, capture_output=True, text=True)`. Pour les templates, utilisez un moteur à échappement automatique (Jinja2 en mode autoescape) et ne marquez `safe` que des contenus de confiance. Pour les chemins, résolvez le chemin cible et vérifiez qu'il reste sous le répertoire autorisé avant toute lecture/écriture.

**Désérialisation** : `pickle`, `marshal`, `shelve` et certains formats YAML/XML peuvent exécuter du code ou consommer des ressources dangereuses. Ne désérialisez jamais du `pickle` provenant d'une source non fiable ; préférez JSON ou un format binaire explicitement validé (Pydantic, Avro/Protobuf avec schéma). Avec YAML, utilisez `yaml.safe_load` et jamais `yaml.load` sans loader sûr. Avec XML, désactivez les entités externes (XXE). `eval` et `exec` sur des entrées utilisateur sont à proscrire ; si vous devez évaluer une expression, utilisez un parseur dédié (`ast.literal_eval` pour les littéraux, une bibliothèque d'expressions sûre sinon).

**Chemins et fichiers** : une entrée comme `../../etc/passwd` ou un chemin absolu peut sortir de la racine prévue. Normalisez avec `Path.resolve()` et vérifiez l'appartenance à la racine ; refusez les liens symboliques si nécessaire. Pour les archives ZIP/TAR, vérifiez que chaque membre reste dans le répertoire cible (zip slip) et limitez le nombre de fichiers et la taille décompressée. Écrivez les fichiers temporaires avec des permissions restrictives s'ils contiennent des données sensibles.

**Secrets** : ne mettez jamais de mot de passe, token, clé privée ou chaîne de connexion dans le code, les tests, les logs ou les arguments de commande visibles dans `ps`. Utilisez des variables d'environnement ou un gestionnaire de secrets, un type `SecretStr` qui masque la valeur dans `repr`, et des permissions de fichier minimales (`chmod 600`). Un secret commité doit être considéré comme compromis : révoquez-le et faites-le tourner, même après suppression du commit. Ajoutez une détection de secrets en pre-commit et en CI.

**Réseau et privilèges** : vérifiez TLS par défaut, ne désactivez pas `verify=False` en production, validez les URLs avant de faire une requête côté serveur (SSRF : bloquez les adresses privées, métadonnées cloud et schémas inattendus, ou utilisez une liste d'hôtes autorisés). Exécutez les services avec un utilisateur non root, un système de fichiers en lecture seule si possible, des capacités minimales et des limites de ressources (CPU, mémoire, timeouts). Un conteneur n'est pas une sandbox parfaite : la défense en profondeur reste nécessaire.

### 9.1.1 Associer chaque frontière à une API sûre plutôt qu'à un filtre

La défense la plus fiable consiste à ne pas construire soi-même la couche dangereuse. Le tableau ci-dessous associe les menaces les plus fréquentes aux API ou patrons à utiliser et à l'erreur typique à éviter ; il doit être lu comme une grille de revue de code, pas comme une liste exhaustive. Pour chaque entrée externe, demandez quel interpréteur ou quel consommateur va lire la donnée : SQL, shell, parseur YAML, désérialiseur, système de fichiers, moteur de template ou expression régulière. Si la donnée traverse un interpréteur, passez-la comme paramètre ou valeur plutôt que de la concaténer dans le code de cet interpréteur.

| Frontière | Menace typique | API/patron sûr | Erreur à éviter |
|---|---|---|---|
| SQL | Injection par concaténation | Requête paramétrée (`%s`, `?`) | `f"SELECT ... {user}"` |
| Shell | Injection de commande | Liste d'arguments, `shell=False` | `shell=True` avec chaîne |
| YAML | Construction d'objet arbitraire | `yaml.safe_load` | `yaml.load` sans loader sûr |
| Désérialisation | Exécution via `pickle` | JSON + validation Pydantic | `pickle.loads` sur source non fiable |
| Chemin fichier | Traversée, lien symbolique | `resolve()` + vérification de racine | `open(base + user_path)` |
| Expression Python | Exécution arbitraire | `ast.literal_eval`, parseur dédié | `eval`/`exec` |
| XML | Entités externes (XXE) | Parser sans entités | Parser XML par défaut permissif |
| Archive | Zip slip, bombe de décompression | Vérifier chaque membre et les tailles | `extractall` sans limites |

Le script ci-dessous illustre deux réflexes concrets : refuser toute expression qui n'est pas un littéral avec `ast.literal_eval`, et vérifier qu'un chemin résolu reste sous une racine. `ast.literal_eval` accepte les chaînes, nombres, tuples, listes, dicts, booléens et `None`, et rejette les appels, noms et opérateurs arbitraires ; il ne dispense pas de limiter la taille de l'entrée pour éviter une consommation mémoire ou une récursion excessive. Pour les chemins, `resolve()` suit les liens symboliques existants ; la comparaison doit utiliser `root in candidate.parents` ou `candidate.is_relative_to(root)` (Python 3.9+) et non un simple `startswith` sur une chaîne, qui accepterait `/srv/data-other` pour la racine `/srv/data`.

```python
import ast
import tempfile
from pathlib import Path


def parse_config_literal(raw: str) -> object:
    try:
        return ast.literal_eval(raw)
    except (ValueError, SyntaxError) as exc:
        raise ValueError("expression refusee") from exc


sample = "{'mode': 'strict', 'retries': 2}"
print(f"litteral={parse_config_literal(sample)}")
for payload in ("__import__('os').system('id')", "open('/etc/passwd')"):
    try:
        parse_config_literal(payload)
    except ValueError as exc:
        print(f"refuse={exc}")

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    candidate = (root / ".." / "etc" / "passwd").resolve()
    print(f"hors_racine={candidate != root and root not in candidate.parents}")
```

Deux limites à connaître : la vérification `resolve()` puis ouverture séparée laisse une fenêtre de course (TOCTOU) si un attaquant peut modifier les liens entre les deux ; dans un contexte multi-utilisateur critique, ouvrez avec `os.open` et `O_NOFOLLOW` ou utilisez un répertoire de travail contrôlé. De même, une liste d'arguments protège de l'injection shell mais pas d'une option malveillante si le premier argument est un exécutable choisi par l'utilisateur ou si un argument commence par `-` et est interprété par le programme cible : fixez l'exécutable et utilisez `--` lorsque le programme cible le supporte. Pour les secrets, ne les passez jamais en argument de commande (visibles dans `ps`), préférez un fichier de permissions `600`, une variable d'environnement lue au démarrage ou un descripteur hérité.

**Lecture pas à pas du bloc `ast.literal_eval` et chemins.** Ce script concentre deux réflexes indépendants :

1. `parse_config_literal(raw)` : `ast.literal_eval(raw)` analyse la chaîne comme un littéral Python et accepte uniquement les chaînes, nombres, booléens, `None`, tuples, listes et dictionnaires. Une expression comme `__import__('os').system('id')` ou `open('/etc/passwd')` échoue avec `ValueError` ou `SyntaxError` ; le code convertit l'erreur en `ValueError("expression refusee")` avec `from exc` pour conserver la cause côté logs. **Limite** : `literal_eval` ne protège pas d'une structure gigantesque ou très profonde ; limitez la taille d'entrée avant de l'appeler.
2. `for payload in (...)`: le script ne teste pas une charge malveillante réelle, il vérifie que deux charges classiques sont refusées. C'est un test de comportement de l'API, pas une preuve d'exhaustivité ; un parseur dédié ou un format strict (JSON + Pydantic) est préférable pour un vrai langage de configuration.
3. `root = Path(tmp).resolve()` puis `candidate = (root / ".." / "etc" / "passwd").resolve()` : `resolve()` normalise `..` et suit les liens symboliques existants. `candidate != root and root not in candidate.parents` vérifie que le chemin reste sous la racine ; un simple `str(candidate).startswith(str(root))` accepterait `/tmp/data-other` pour racine `/tmp/data`. La condition accepte `root` lui-même, ce qui est un choix ; si vous voulez un fichier strictement enfant, testez `candidate.is_relative_to(root)` et refusez l'égalité.
4. **Piège TOCTOU** : entre le `resolve()` et l'ouverture réelle, un attaquant pourrait remplacer un composant par un lien symbolique. Dans un contexte sensible, ouvrez avec `os.open` et `O_NOFOLLOW` ou travaillez dans un répertoire contrôlé. La validation de chemin côté application ne remplace pas les permissions du système de fichiers.
5. **Pour les archives** : la même logique s'applique à chaque membre d'un ZIP/TAR ; vérifiez que le membre résolu reste sous la racine de destination et limitez le nombre de fichiers et la taille décompressée pour éviter une bombe zip.

### 9.1.2 Ce que `pickle` exécute réellement : démonstration sans charge malveillante

Le format `pickle` n'est pas un format de données passif comme JSON : c'est un langage d'instructions pour la machine virtuelle Python. Il peut référencer des modules et des globales par nom (`GLOBAL`, `STACK_GLOBAL`), reconstruire des objets et appeler des fonctions lors du chargement. Si une classe définit `__reduce__`, elle contrôle la paire `(callable, args)` exécutée par `pickle.loads` ; un attaquant peut donc provoquer un appel arbitraire, souvent via `os.system`, `subprocess` ou un constructeur détourné. Le même risque existe avec `shelve`, `marshal` (non conçu pour la sécurité), certains loaders YAML et les formats binaires qui désérialisent des classes arbitraires. `pickle.loads` n'a pas de mode « sûr » : même filtrer les imports est fragile et ne protège pas des bombes de décompression ou de récursion. Utilisez JSON, MessagePack, Avro/Protobuf avec schéma, ou une signature HMAC **et** un format validé si vous devez transporter des objets internes ; la signature protège l'intégrité, pas un émetteur compromis.

La démonstration ci-dessous utilise un callable inoffensif (`print`) pour montrer que le chargement exécute du code sans qu'aucune méthode de la classe ne soit appelée explicitement. En production, `pickle.loads` sur un octet stream reçu d'un client ou d'un stockage non maîtrisé suffit à donner l'exécution de code dans le processus.

```python
import pickle


class Payload:
    def __reduce__(self) -> tuple[object, tuple[str]]:
        return (print, ("pickle a execute un appel",))


raw = pickle.dumps(Payload())
print(f"taille={len(raw)} octets")
result = pickle.loads(raw)
print(f"resultat={result!r}")
```

Pour les entrées utilisateur, validez le schéma après désérialisation : `json.loads` peut lui-même consommer une mémoire excessive sur une structure très profonde ou un nombre énorme, et le JSON accepte des clés en double ou des types inattendus. Limitez la taille lue, la profondeur, le nombre d'éléments et le type attendu ; Pydantic ou un parseur strict fait ce travail, pas `pickle`.

### 9.1.3 SSRF : valider la résolution, les redirections et le schéma

Une **SSRF** (Server-Side Request Forgery) consiste à faire appeler par le serveur une URL qu'il n'aurait pas dû atteindre : boucle locale (`127.0.0.1`, `::1`), réseau privé (`10/8`, `172.16/12`, `192.168/16`, `fc00::/7`), lien-local (`169.254.0.0/16`, dont l'adresse de métadonnées cloud `169.254.169.254`), ou un service interne non authentifié. Une validation naïve du texte de l'URL (`"solve" in url`, rejet de `localhost`) ne suffit pas : un nom résout vers plusieurs adresses, les redirections HTTP peuvent basculer vers une IP interne, les schémas `file:`, `ftp:`, `gopher:` ou `data:` contournent les attentes, et une requête DNS peut changer entre la vérification et la connexion (rebinding). Défendez en profondeur : liste blanche de schémas et d'hôtes si le cas d'usage le permet, résolution DNS et rejet des adresses non globales, connexion épinglée sur l'adresse validée avec en-tête `Host` et SNI corrects, redirections vérifiées à chaque saut (ou désactivées), blocage des ports inhabituels, proxy sortant avec filtrage et limites de taille/temps de réponse.

```python
import ipaddress

samples = [
    "127.0.0.1",
    "10.0.0.5",
    "169.254.169.254",
    "192.168.1.10",
    "8.8.8.8",
    "::1",
    "fc00::1",
    "2001:4860:4860::8888",
]
for raw in samples:
    address = ipaddress.ip_address(raw)
    verdict = "autorise" if address.is_global else "refuse"
    print(f"{raw:20} global={address.is_global} loopback={address.is_loopback} -> {verdict}")
```

`ipaddress` distingue les plages que les bibliothèques HTTP non standard n'isolent pas ; notez qu'une adresse peut changer de catégorie selon la version de Python et les registres IANA, donc vérifiez aussi derrière un pare-feu réseau. La validation URL côté application ne remplace pas une politique de sortie réseau : un conteneur ou un sous-réseau dédié qui n'a pas accès au réseau privé ni au service de métadonnées bloque la classe entière d'attaques.

## 9.2 Supply chain et CI sécurisée

Le fichier `uv.lock` fixe les versions et les hashes des dépendances ; la CI doit utiliser `uv sync --frozen` pour refuser un environnement non verrouillé. Avant d'ajouter une dépendance, vérifiez son mainteneur, son activité, ses licences, ses dépendances transitives et sa surface d'attaque : une bibliothèque de 2 000 lignes avec 40 dépendances pour parser une date est un mauvais compromis. Utilisez un index de confiance, configurez les sources privées avec authentification et évitez les noms proches de paquets populaires (typosquatting).

Les audits automatisés complètent la revue : `pip-audit` (ou `uv x pip-audit`) compare les dépendances aux bases de vulnérabilités, `safety` est une alternative, et les outils de SBOM (`syft`, `cyclonedx-py`) produisent un inventaire des composants. Un SBOM est utile pour répondre rapidement à une alerte « telle version de bibliothèque est compromise ». Les mises à jour doivent être régulières et testées ; Renovate ou Dependabot peuvent ouvrir des PR, mais la CI et la revue restent la barrière.

En CI, appliquez le **principe du moindre privilège** : `permissions: contents: read` par défaut, secrets uniquement dans les jobs qui en ont besoin, pas de secrets exposés aux pull requests de forks, actions tierces épinglées par SHA plutôt que par tag mutable, et pas d'exécution de scripts téléchargés sans vérification. Séparez les workflows de test, de publication et de déploiement ; la publication doit être déclenchée par un tag ou une protection d'environnement, pas par n'importe quelle branche. Vérifiez les artefacts avant publication (`uv build`, inspection du contenu de la wheel, tests sur la wheel installée dans un environnement neuf).

### 9.2.1 Provenance, scripts d'installation et confiance dans les artefacts

Un lockfile prouve qu'une machine installe les mêmes versions et les mêmes hashes qu'une autre, pas que le paquet est sûr : si l'index ou le compte du mainteneur est compromis, le hash verrouillé correspondra simplement à l'artefact malveillant. La **provenance** ajoute la question « qui a construit quoi, depuis quel commit ? » : attestations de build (SLSA, Sigstore, PEP 740 sur PyPI), signatures détachées, publication depuis une CI épinglée. Vérifiez si votre écosystème fournit des attestations et si votre outil les contrôle, mais considérez-les comme un signal supplémentaire : un mainteneur compromis peut signer lui-même un artefact malveillant.

Les dépendances transitives et les scripts d'installation sont les angles morts : 10 dépendances directes avec 5 dépendances moyennes chacune représentent 50 paquets, souvent mis à jour sans revue détaillée. Les wheels peuvent embarquer du code natif ou des scripts post-installation ; un sdist exécute le backend de build dans l'environnement de build, donc installer depuis les sources n'est pas « plus sûr » par défaut. Préférez un index de confiance, vérifiez les mainteneurs et l'âge des paquets, utilisez des hashes, et limitez les paquets autorisés par une politique (`allowlist` ou registre privé) pour les environnements sensibles. Un SBOM et un inventaire des composants avec licences et versions sont les documents à produire pour répondre à une alerte en quelques minutes plutôt qu'en jours.

## 9.3 Performance : mesurer avant d'optimiser

Définissez d'abord l'objectif : par exemple « traiter 100 000 lignes en moins de 10 s avec moins de 512 Mo de mémoire », ou « p95 de la CLI sous 2 s ». Mesurez avec `time.perf_counter`, `timeit` pour les micro-benchmarks, `cProfile`/`pstats` pour le CPU, `tracemalloc` ou `memray` pour la mémoire, `py-spy` pour un processus en production. Pour un service, mesurez p50/p95/p99 et le débit, pas seulement la moyenne. Un benchmark doit être reproductible : même machine, même données, échauffement, plusieurs répétitions, médiane ou intervalle, et pas d'autres processus lourds en parallèle.

Les leviers, du plus au moins rentable :

1. **Algorithme et complexité** : remplacer une recherche linéaire répétée par un dictionnaire ou un tri, éviter les boucles imbriquées, utiliser les bonnes bibliothèques.
2. **I/O et réseau** : réduire le nombre d'appels, regrouper, mettre en cache avec une invalidation claire, utiliser la pagination, le streaming et les formats colonnaires.
3. **Structures et mémoire** : générateurs au lieu de listes intermédiaires, `array`/NumPy pour les grands tableaux numériques, `__slots__`/dataclasses pour de nombreuses instances, éviter les copies inutiles.
4. **Vectorisation** : pandas/NumPy/Polars remplacent les boucles Python sur des millions de lignes.
5. **Concurrence et parallélisme** : I/O avec asyncio/threads, CPU avec processus, avec des limites et des mesures.
6. **Micro-optimisations** : locales, compréhensions, fonctions natives, seulement après profil.

Les caches sont puissants mais dangereux : `functools.lru_cache` garde les résultats en mémoire et peut servir des données périmées ; une clé doit inclure toutes les dimensions qui influencent le résultat. Ne mettez pas en cache des données personnelles sans contrôle d'accès et durée de vie. Pour les flux, préférez le streaming (`yield`, `iterparse`, `chunksize`, `scan_parquet`) plutôt que charger tout en mémoire ; pour les calculs répétés, mesurez le coût du cache avant de l'ajouter.

### 9.3.1 Estimer la complexité et le coût mémoire avant de micro-optimiser

Le levier principal reste la complexité algorithmique. Comparer une cible dans une liste de `n` éléments coûte `O(n)` par recherche ; faire `m` recherches coûte `O(n × m)`. Pour `n = 10 000` et `m = 2 000`, cela représente environ 20 millions de comparaisons, soit quelques dizaines de millisecondes en Python ; avec un `set`, chaque recherche est en moyenne `O(1)` et le coût tombe à quelques dixièmes de milliseconde, au prix d'un tableau de hachage qui consomme davantage de mémoire que la liste et ne préserve pas l'ordre. Le script suivant mesure ce rapport sur un jeu assez petit pour rester rapide ; les valeurs varient selon la machine, mais l'ordre de grandeur est stable. Un benchmark doit être répété, éventuellement avec `timeit`, et comparé à l'aide de la médiane plutôt qu'à partir d'une seule mesure.

```python
import time


def lookup_time(values: list[int], targets: list[int]) -> tuple[float, float]:
    start = time.perf_counter()
    found_list = sum(1 for target in targets if target in values)
    list_ms = (time.perf_counter() - start) * 1000
    value_set = set(values)
    start = time.perf_counter()
    found_set = sum(1 for target in targets if target in value_set)
    set_ms = (time.perf_counter() - start) * 1000
    assert found_list == found_set
    return list_ms, set_ms


values = list(range(10_000))
targets = list(range(0, 10_000, 5))
list_ms, set_ms = lookup_time(values, targets)
print(f"list_ms={list_ms:.1f} set_ms={set_ms:.1f} set_gagne={set_ms < list_ms}")
```

**Lecture pas à pas du bloc performance.** `lookup_time` compare deux recherches dans une collection de 10 000 entiers, pour 2 000 cibles :

1. `found_list = sum(1 for target in targets if target in values)` : pour chaque cible, `target in values` parcourt la liste jusqu'à trouver la valeur, soit environ 10 000 comparaisons au pire par cible. `2 000 × 10 000` donne environ 20 millions de comparaisons Python, mesurées typiquement en dizaines de millisecondes.
2. `value_set = set(values)` : la construction du set paie un coût unique, puis chaque recherche `target in value_set` est en moyenne `O(1)` grâce à la table de hachage. Ici, les cibles incluent tout l'intervalle, donc le set est construit avant la seconde mesure et son coût n'est pas dans `set_ms` ; en production, incluez le coût de construction si vous ne réutilisez pas le set.
3. `assert found_list == found_set` vérifie que les deux méthodes donnent le même résultat métier ; c'est une assertion de correction, pas de performance. Un benchmark qui compare deux fonctions sans vérifier l'égalité des sorties peut « optimiser » en changeant le comportement.
4. `print(f"... set_gagne={set_ms < list_ms}")` : sur cette machine, le set gagne presque toujours, mais une seule mesure peut être bruitée. Répétez plusieurs fois, prenez la médiane et méfiez-vous du cache CPU, des autres processus et du ramasse-miettes. Pour un vrai micro-benchmark, `timeit` gère l'échauffement et les répétitions.
5. **Mémoire** : un set consomme plus de mémoire qu'une liste (table de hachage avec surallocation). Le gain de temps n'est pas gratuit ; choisissez selon la taille des données et le besoin de conserver l'ordre. Pour des entiers en très grand nombre, un `array('q')` ou NumPy utilise environ 8 octets par élément au lieu de plusieurs dizaines pour un objet `int` Python.

Cette estimation se fait avant d'écrire le code, mais elle ne remplace pas la mesure : les constantes cachées (coût d'une compréhension, allocations, conversions de types, cache CPU) peuvent déplacer le seuil. Pour la mémoire, distinguez les structures de taille fixe, les conteneurs Python qui surallouent, et les données temporaires créées par les copies ou les conversions. Un générateur qui produit les éléments un par un a une empreinte `O(1)` en taille de lot, mais il ne peut être consommé qu'une fois et rend certains diagnostics plus difficiles ; une liste de 10 millions d'entiers Python occupe plusieurs centaines de mégaoctets alors qu'un tableau `array('q')` ou NumPy occupe environ 80 Mo. Utilisez `tracemalloc` avant/après pour attribuer les allocations, et `cProfile`/`pstats` pour distinguer le temps passé dans votre fonction (`tottime`) du temps des appels qu'elle déclenche (`cumtime`).

> **Erreur de débutant** : concaténer une entrée dans une requête SQL ou une commande shell, appeler `eval` ou `pickle.loads` sur une source non maîtrisée, valider une URL SSRF uniquement par son texte, ou lancer `subprocess` avec `shell=True` alors qu'un argv suffit. Passez les valeurs en paramètres, utilisez `ast.literal_eval`/JSON + validation, contrôlez la résolution DNS et les redirections, et ne désactivez jamais les protections pour « faire passer un test ».

> **En production / DevOps** : appliquez le moindre privilège aux jobs CI (permissions minimales, actions épinglées par SHA, pas de secrets sur les PR de fork), verrouillez les dépendances avec hashes, lancez `pip-audit` et générez un SBOM conservé avec l'artefact. Côté performance, profilez (`cProfile`, `tracemalloc`, `py-spy`) avant d'optimiser, regardez p95/p99 et la mémoire sous charge, et privilégiez d'abord l'algorithme, l'index ou le format de stockage plutôt que la micro-optimisation.

> **À savoir expliquer** : pourquoi filtrer quelques chaînes interdites ne suffit pas face à une injection, pourquoi un lockfile et une signature ne garantissent pas que le code est sûr, pourquoi la provenance est un signal et pas une preuve absolue, et pourquoi la latence p99 et le coût algorithmique priment sur la moyenne d'un microbenchmark.

## 9.4 Atelier — Durcir les entrées et profiler un pipeline

**Objectif** : écrire des fonctions de sécurité élémentaires, lancer une commande sans shell, masquer un secret, agréger un jeu de données et profiler l'agrégation.

```python
from __future__ import annotations

import cProfile
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter


def safe_join(base: Path, user_path: str) -> Path:
    root = base.resolve()
    candidate = (root / user_path).resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("chemin hors de la racine")
    return candidate


class Secret:
    def __init__(self, value: str) -> None:
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return "Secret(********)"


def aggregate(rows: list[dict[str, object]]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for row in rows:
        region = str(row["region"])
        amount = int(row["amount_cents"])
        totals[region] = totals.get(region, 0) + amount
    return totals


with TemporaryDirectory() as tmp:
    root = Path(tmp)
    allowed = safe_join(root, "data/entree.csv")
    print(f"chemin_ok={allowed.name == 'entree.csv'}")
    for malicious in ("../secret.txt", "/etc/passwd"):
        try:
            safe_join(root, malicious)
        except ValueError:
            print(f"chemin_refuse_{Path(malicious).name}=True")

    result = subprocess.run(
        [sys.executable, "-c", "print('ok')"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    print(f"commande_ok={result.returncode == 0 and result.stdout.strip() == 'ok'}")

    token = Secret("valeur-tres-secrete")
    print(f"secret_masque={'valeur-tres-secrete' not in repr(token)}")

rows: list[dict[str, object]] = [
    {"order_id": f"o{i}", "region": ("EU", "US", "APAC")[i % 3], "amount_cents": (i % 10) * 100}
    for i in range(2000)
]
start = perf_counter()
totals = aggregate(rows)
elapsed_ms = (perf_counter() - start) * 1000
profile = cProfile.Profile()
profile.runcall(aggregate, rows)
profile_ok = len(profile.getstats()) > 0
print(f"total={sum(totals.values())}")
print(f"egal_naif_optimise={sum(sum(r['amount_cents'] for r in rows if r['region'] == region) for region in totals) == sum(totals.values())}")
print(f"mesure_ms={elapsed_ms:.2f}")
print(f"profile_ok={profile_ok}")
```

**Lecture pas à pas de l'atelier et ce qu'il faut observer** :

- **`safe_join(base, user_path)`** : `root = base.resolve()` normalise la racine ; `candidate = (root / user_path).resolve()` combine puis normalise. Pour `../secret.txt`, le résultat sort de `root` ; pour `/etc/passwd`, `Path` remplace la base par le chemin absolu, puis la vérification le refuse aussi. Le test compare `candidate != root and root not in candidate.parents` : un chemin strictement sous la racine a `root` dans ses parents. **À observer** : si `root` est elle-même un lien symbolique, `resolve()` la transforme en chemin réel ; c'est généralement souhaitable, mais vérifiez que la racine attendue est bien celle-là. Rappelez-vous la fenêtre TOCTOU : la vérification protège contre une entrée naïve, pas contre un attaquant qui modifie le système de fichiers entre le test et l'ouverture.
- **`subprocess.run([...])`** : la liste d'arguments transmet `sys.executable`, `-c` et le petit programme tels quels, sans shell intermédiaire ; `shell=False` est la valeur par défaut. `capture_output=True`, `text=True`, `timeout=2`, `check=False` rendent le comportement explicite : on récupère stdout/stderr et le code de retour, on borne la durée, et on décide de ne pas lever sur code non nul. Si vous passiez `shell=True` avec une chaîne contenant une entrée utilisateur, un point-virgule ou `$(...)` serait interprété par le shell. Même avec une liste, ne laissez pas l'utilisateur choisir l'exécutable ni ajouter des options dangereuses : fixez le programme et utilisez `--` si le programme cible le supporte.
- **`Secret`** : la classe stocke la valeur dans `_value`, l'expose uniquement via `reveal()` et masque `repr`. Le script vérifie que la valeur n'apparaît pas dans `repr(token)`. **Limite** : `_value` reste accessible en Python, et `str(token)` utilise `__repr__` seulement si vous ne définissez pas `__str__` ; un `vars(token)` ou une sérialisation naïve peut exposer le champ. Pour un secret réel, utilisez `SecretStr`, ne loggez jamais l'objet, et ne le passez pas en argument de commande (visible dans `ps`).
- **`aggregate(rows)`** : parcourt les lignes, additionne par région et retourne un dictionnaire. La mesure `perf_counter` autour de l'appel donne un ordre de grandeur ; `cProfile.Profile().runcall(aggregate, rows)` collecte les statistiques par fonction. `profile_ok` vérifie seulement que le profileur a enregistré des événements, pas que le résultat est correct : la ligne `egal_naif_optimise` compare l'agrégat à une somme naïve par région. En production, vérifiez toujours la correction avant de comparer les temps.
- **`cProfile` et le reste** : `profile.getstats()` donne des entrées avec `tottime` (temps propre) et `cumtime` (temps cumulé). Pour afficher un rapport lisible, utilisez `pstats.Stats(profile).sort_stats("cumtime").print_stats(10)`. Le profilage ralentit le code ; optimisez ensuite et mesurez à nouveau sans profileur, avec plusieurs répétitions. Le travail demandé 4 (générateur/lots, `tracemalloc`) et 5 (optimisation mesurée) doivent être évalués sur la mémoire et le temps, pas sur une impression.

**Travail demandé** :

1. Pourquoi `safe_join` refuse-t-il à la fois `../secret.txt` et `/etc/passwd` ? Que se passe-t-il si `root` est un lien symbolique ?
2. Remplacez `subprocess.run([...])` par une version avec `shell=True` et une chaîne contenant une entrée utilisateur. Montrez pourquoi c'est dangereux, sans exécuter de commande malveillante.
3. Ajoutez un chargement YAML sécurisé (`yaml.safe_load`) et un chargement `pickle` refusé pour une source non fiable. Quelles erreurs devez-vous produire ?
4. Transformez l'agrégation en générateur ou en traitement par lots pour réduire la mémoire, puis comparez avec `tracemalloc`. Quelle structure de données choisiriez-vous pour 100 millions de lignes ?
5. Utilisez `cProfile` et `pstats` pour identifier la fonction la plus coûteuse de votre pipeline. Proposez une optimisation et vérifiez-la avec un benchmark reproductible.

**Résultat attendu** : `chemin_ok=True`, `chemin_refuse_secret.txt=True`, `chemin_refuse_passwd=True`, `commande_ok=True`, `secret_masque=True`, `total=900000`, `egal_naif_optimise=True`, `profile_ok=True`. La valeur `mesure_ms` varie selon la machine ; elle n'est pas une assertion de test, seulement une mesure.

### Dépannage

- **`PermissionError` en écrivant dans un dossier temporaire** : vérifiez que le chemin résolu reste sous la racine et que l'utilisateur possède les droits.
- **`yaml.safe_load` refuse une balise** : c'est souvent le comportement voulu ; ne passez pas à `yaml.load` sans loader sûr.
- **Le profilage ralentit fortement le code** : `cProfile` ajoute un surcoût ; utilisez-le pour localiser, puis mesurez sans profileur.
- **Le benchmark varie trop** : augmentez le nombre de répétitions, fixez les données et l'environnement, utilisez la médiane et méfiez-vous du cache CPU ou de l'état partagé.

## 9.5 Quiz

1. Pourquoi `pickle` est-il dangereux pour des données non fiables ?
2. Quelles sont les trois contre-mesures principales contre l'injection de commande ?
3. Que garantit un lockfile, et que ne garantit-il pas ?
4. Pourquoi un cache peut-il introduire un bug de sécurité ou de correction ?
5. Quels indicateurs mesurer pour la performance d'un service, au-delà de la moyenne ?

> **À retenir**
> La sécurité repose sur la **validation aux frontières**, des **API sûres** (paramètres SQL, listes d'arguments, `yaml.safe_load`), la **protection des secrets** et une **supply chain verrouillée et auditée**. La performance se traite par la **mesure**, en priorisant algorithmes, I/O et structures avant les micro-optimisations.

# Module 10 — Projet réel, mise en production et revue de code

> **Objectifs**
>
> - Assembler les briques du cours dans un pipeline de bout en bout : validation, domaine, transformation, stockage et contrôles.
> - Migrer un système legacy par étapes, avec des tests de caractérisation, une coexistence contrôlée et un plan de retour arrière.
> - Packager, versionner, déployer et exploiter un projet Python avec observabilité et documentation utiles.
> - Conduire une revue de code exigeante mais constructive, et gérer la dette technique sans bloquer la livraison.
> - Réaliser l'atelier final : revue complète et plan de mise en production.

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier final** : revue complète et plan de mise en production.

## 10.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : avoir suivi les modules 1 à 9 ou savoir déjà écrire un pipeline Python validé, testé et packagé. Ce module n'introduit presque pas de nouvelle syntaxe : il relie les briques et demande de raisonner en risques, en exploitation et en maintenance.

Vocabulaire à fixer pour un projet réel :

- **Legacy / test de caractérisation** : le legacy est du code qui fonctionne et dont on dépend, avec des comportements implicites peu documentés. Un test de caractérisation fige le comportement **actuel** (même imparfait) sur des échantillons réalistes avant de refactorer, au lieu de tester le comportement idéal.
- **Golden files / comparaison ancien-nouveau** : fichiers de référence produits par l'ancien système, comparés aux sorties du nouveau après normalisation (tri, fuseau UTC, arrondis, champs volatils exclus). Une différence acceptée est documentée, pas absorbée par une tolérance globale.
- **Étrangleur / branche par abstraction / double écriture** : l'étrangleur expose une façade et migre progressivement les cas d'usage ; la branche par abstraction introduit une interface avec deux implémentations et un drapeau de choix ; la double écriture écrit dans les deux systèmes et compare la lecture avant de basculer. Toutes exigent un retour arrière testé.
- **Canari / palier / échantillon** : déployer une fraction du trafic ou des lots sur la nouvelle version, observer erreurs, latence, rejets et fraîcheur avant d'augmenter. Un pourcentage seul ne dit rien sans taille d'échantillon : 1 % de 10 000 commandes = 100 observations, insuffisant pour détecter une divergence rare.
- **Règle de trois / intervalle de confiance** : avec zéro événement observé sur `n`, la borne supérieure approximative à 95 % est `3/n` ; pour une proportion `p` et une marge `e`, il faut environ `z²p(1-p)/e²` observations. Ces calculs supposent des observations indépendantes et représentatives.
- **Build once, deploy many / promotion d'artefact** : la wheel ou l'image est construite une fois en CI, testée, puis promue telle quelle entre environnements ; les environnements ne diffèrent que par la configuration injectée. Reconstruire un artefact différent par environnement rend le déploiement non reproductible.
- **SLO / SLI / budget d'erreur** : un SLI est un indicateur mesuré (taux de succès, latence p95, fraîcheur) ; un SLO est l'objectif sur une fenêtre (« 99 % des lots en moins de 15 min sur 30 jours ») ; le budget d'erreur est la part d'échec autorisée (1 % de 30 jours = 432 minutes). Il sert à arbitrer entre vitesse de changement et fiabilité.
- **Expand / contract** : pour un changement de schéma sans interruption, ajouter le nouveau champ, écrire les deux formats, migrer les données par lots, basculer la lecture, puis supprimer l'ancien dans une version ultérieure. Ne jamais supprimer ou rendre obligatoire avant que toutes les instances de l'ancienne version aient disparu.
- **Healthcheck / readiness / graceful shutdown** : `/healthz` indique que le processus répond ; `/readyz` indique qu'il peut recevoir du trafic. Sur `SIGTERM`, le service cesse d'accepter de nouvelles requêtes, termine les opérations en cours jusqu'à une échéance, nettoie et sort ; sans gestionnaire, Python meurt immédiatement.
- **Runbook / observabilité / alerte symptôme** : le runbook décrit les premiers diagnostics et la décision de rollback ; l'observabilité fournit logs corrélés, métriques et traces. Alertez sur ce que ressent l'utilisateur (erreurs, latence p95, fraîcheur) plutôt que sur chaque cause interne.
- **ADR / dette technique** : un ADR court (contexte, décision, alternatives, conséquences) conserve la mémoire d'une décision structurante ; la dette est un choix économique nommé, priorisé et remboursé quand il augmente le risque ou ralentit l'équipe.

**Analogie** : migrer un système en exploitation ressemble à **remplacer les rails d'une voie ferrée pendant que les trains circulent**. On construit une voie parallèle, on fait rouler quelques trains dessus, on compare les horaires et la sécurité, on bascule progressivement, et on garde toujours la possibilité de remettre les trains sur l'ancienne voie. On ne coupe pas la voie un vendredi soir en espérant que tout ira bien.

```text
              migration progressive (étrangleur)
   requêtes ──▶ façade / routeur ──┬──▶ ancien système (majorité du trafic)
                                    │
                                    └──▶ nouveau système (canari 1 % → 10 % → 100 %)
                                              │
                                              ▼
                                  comparaison normalisée (golden/diff)
                                              │
                                   écarts connus ? → décision / rollback

cycle de vie d'un processus :
  démarrage → config validée → dépendances prêtes → readyz=true → trafic
      │                                                     │
      └─ config invalide : échec immédiat                   │ SIGTERM
                                                            ▼
                                  readyz=false → arrêt des entrées → fin des tâches
                                  → nettoyage → sortie (code 0) ; sinon SIGKILL après grâce
```

Un **projet réel** n'est pas seulement du code qui passe les tests : c'est un ensemble de décisions, de documents, de contrats et d'opérations qui produisent de la valeur pendant des années. Un pipeline de données doit être compréhensible par un nouvel arrivant, reproductible sur un poste et en CI, observable en production, sécurisé par défaut et réversible en cas de problème. La qualité se voit moins dans l'élégance d'un fichier que dans la capacité de l'équipe à modifier le système sans peur.

Le **legacy** n'est pas synonyme de mauvais code : c'est du code qui fonctionne, dont on dépend, et dont les contraintes ne sont pas toutes documentées. Le réécrire intégralement est rarement la meilleure approche, car les comportements implicites (arrondis, fuseaux, cas limites, dépendances cachées) sont difficiles à retrouver. Préférez une **migration progressive** : caractériser le comportement existant par des tests, isoler une frontière, construire la nouvelle implémentation à côté, comparer les résultats, basculer progressivement et conserver un chemin de retour.

La **mise en production** commence avant le déploiement : un artefact construit une fois et promu entre environnements (build once, deploy many), une configuration injectée par l'environnement, des migrations de schéma rétrocompatibles, un healthcheck, des timeouts et une procédure de rollback. Le **runbook** décrit que faire quand le service tombe : diagnostic, commandes, contacts, décision de rollback, vérification de la reprise. L'**observabilité** fournit les signaux : logs structurés corrélés, métriques (débit, erreurs, latence, saturation), traces pour les requêtes distribuées. Les alertes doivent viser les **symptômes visibles pour l'utilisateur** (taux d'erreur, latence p95, fraîcheur des données) plutôt que chaque cause interne.

La **revue de code** est un exercice de conception et de communication. Une bonne revue vérifie la justesse, les frontières, les cas d'erreur, les tests, la sécurité, la performance et l'exploitabilité ; elle propose des améliorations concrètes, distingue les blocages des suggestions et reste respectueuse. Une PR courte (idéalement moins de 400 lignes) est relue plus utilement qu'un pavé de 3 000 lignes. La **dette technique** est un choix économique : elle doit être nommée, priorisée et remboursée quand elle ralentit l'équipe ou augmente le risque, pas utilisée comme reproche permanent.

## 10.1 Migrer un système legacy sans big bang

Les **tests de caractérisation** capturent le comportement actuel, même imparfait, sur des échantillons réalistes : entrées, sorties, fichiers produits, codes de sortie. Ils servent de filet de sécurité avant de refactorer ; on ne cherche pas à écrire le comportement idéal, mais à figer ce qui ne doit pas changer. Pour un pipeline, conservez des jeux de données d'or (golden files) et comparez les sorties de l'ancien et du nouveau système, en documentant les différences acceptées.

Quelques stratégies de migration :

1. **Étrangleur (strangler fig)** : exposez une façade et faites cohabiter l'ancien et le nouveau module ; migrez progressivement les cas d'usage, puis supprimez l'ancien.
2. **Branche par abstraction** : introduisez une interface (`ProcessOrders`) avec deux implémentations, ancienne et nouvelle ; un drapeau de configuration choisit celle qui est active.
3. **Double écriture / double lecture** : écrivez dans l'ancien et le nouveau stockage, comparez les résultats, puis basculez la lecture ; attention à l'idempotence et aux performances.
4. **Parallélisation des lots** : traitez un petit pourcentage de données avec le nouveau pipeline, comparez les métriques et les écarts, augmentez progressivement.

La **migration de données** est souvent le point le plus risqué : sauvegarde vérifiée, script idempotent, répétition sur une copie, contrôle des volumes et des agrégats, période de lecture seule si nécessaire, rollback testé. Ne supprimez l'ancien système qu'après une période d'observation couvrant au moins un cycle métier complet (fin de mois, clôture comptable, pic saisonnier). Documentez le plan de bascule et les critères de succès avant de commencer.

### 10.1.1 Comparer ancien et nouveau système sans faux positifs

Les tests de caractérisation ne servent à rien si la comparaison produit trop de bruit : l'équipe finit par ignorer les écarts. Normalisez donc les sorties avant comparaison. Triez les lignes par clé métier, excluez ou remplacez les identifiants générés et les horodatages d'exécution, fixez le fuseau en UTC, arrondissez les montants à l'unité de contrat (centimes), et documentez les champs volatils ignorés. Comparez d'abord les volumes et les totaux par groupe (région, statut, devise), puis les écarts ligne à ligne. Lorsqu'une différence est acceptée — par exemple une règle d'arrondi corrigée — enregistrez-la avec un identifiant, un propriétaire et une échéance dans une liste d'écarts connus, plutôt que de l'absorber dans une tolérance globale.

Le script suivant compare deux dictionnaires de totaux par commande avec une tolérance paramétrable et liste les écarts ; il montre qu'une tolérance de 500 centimes masque l'écart de 500 de la commande orpheline, ce qui illustre pourquoi une tolérance doit être justifiée par un type de différence précis (arrondi, devise, date) et non appliquée à tous les champs. Dans un vrai comparateur, rapportez séparément les clés absentes d'un côté, les montants divergents et les lignes en double, et faites échouer la comparaison si le nombre d'écarts non connus dépasse zéro.

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Diff:
    order_id: str
    legacy_cents: int
    new_cents: int


def compare(legacy: dict[str, int], new: dict[str, int], tolerance_cents: int = 0) -> list[Diff]:
    keys = sorted(set(legacy) | set(new))
    diffs: list[Diff] = []
    for key in keys:
        old = legacy.get(key, 0)
        cur = new.get(key, 0)
        if abs(old - cur) > tolerance_cents:
            diffs.append(Diff(key, old, cur))
    return diffs


legacy = {"o1": 2580, "o2": 9108, "o3": 4140}
new = {"o1": 2580, "o2": 9108, "o3": 4140, "o4": 500}
diffs = compare(legacy, new)
print(f"stricts={len(diffs)} tolerance_500={len(compare(legacy, new, 500))}")
print(f"premier_ecart={diffs[0]}")
```

Pour une migration progressive, faites tourner les deux systèmes en **double lecture** sur un échantillon (par exemple 1 % du trafic), journalisez le taux de divergence et les catégories d'écart, puis augmentez progressivement. Un taux de divergence de 0,1 % sur 100 000 commandes = 100 cas à inspecter, ce qui est gérable ; 5 % signale une différence de spécification à résoudre avant toute bascule. Ne comparez pas des systèmes qui ne voient pas le même lot au même moment : un décalage de fuseau ou de lot peut créer des faux positifs et masquer de vrais bugs. Si vous corrigez un bug historique, décidez explicitement si le nouveau système doit reproduire l'ancien comportement (compatibilité) ou s'en écarter (correction) et testez les deux catégories.

**Lecture pas à pas du comparateur.** `compare(legacy, new, tolerance_cents=0)` :

1. `keys = sorted(set(legacy) | set(new))` : l'union des clés garantit que les commandes présentes d'un seul côté sont vues, pas seulement les clés communes. Le tri rend l'ordre du rapport déterministe. `legacy` et `new` sont supposés contenir des totaux **uniques par clé** ; si ce n'est pas garanti, le dictionnaire ou la construction en amont doit refuser les doublons, sinon une clé dupliquée écrase silencieusement l'autre.
2. `old = legacy.get(key, 0)`, `cur = new.get(key, 0)` : une clé absente est traitée comme un total de zéro. Cela convient pour une comparaison de totaux, mais masque la différence entre « commande absente » et « commande à 0 ». Pour un vrai comparateur, rapportez séparément les clés manquantes et les montants divergents.
3. `if abs(old - cur) > tolerance_cents:` : la tolérance est un entier en centimes. Avec `tolerance_cents=0`, toute différence non nulle est signalée ; avec 500, l'écart de `o4` (500) est masqué. C'est exactement la démonstration : une tolérance globale peut cacher un bug ou une ligne orpheline. Utilisez une tolérance seulement pour un type de différence justifié (arrondi de change, par exemple) et préférez une comparaison exacte pour les volumes et les clés.
4. `Diff(order_id, legacy_cents, new_cents)` : la dataclass gelée rend le rapport lisible et testable. En production, ajoutez un champ `kind` (`missing`, `value`, `duplicate`) et un seuil d'échec : le comparateur doit échouer si les écarts **non connus** dépassent zéro, pas seulement afficher un nombre.
5. **Normalisation avant comparaison** : triez par clé métier, convertissez les dates en UTC, arrondissez à l'unité du contrat, excluez les identifiants générés et les horodatages d'exécution. Testez le comparateur avec une différence de fuseau ou d'ordre de lignes pour vérifier qu'elle ne produit pas de faux positif.

### 10.1.2 Dimensionner un canari par le risque, pas par le pourcentage

Un pourcentage de trafic ne dit pas grand-chose sans taille d'échantillon : 1 % de 10 000 commandes donne 100 observations, insuffisant pour affirmer qu'un taux de divergence de 1 % est acceptable ou détecter une différence de 0,5 %. L'incertitude d'une proportion observée `p` sur `n` échantillons est d'environ `1,96 × sqrt(p(1-p)/n)` à 95 % ; inversement, pour estimer une proportion `p` avec une marge `e`, il faut environ `n = z² × p(1-p) / e²` observations. Pour `p = 1 %` et une marge de 0,1 point, `n ≈ 1,96² × 0,01 × 0,99 / 0,001² ≈ 38 000` ; avec 1 000 observations, la marge est d'environ ±0,61 point, soit un intervalle de confiance de `[0,39 % ; 1,61 %]`. Observer zéro divergence n'est pas une preuve d'absence de risque : la **règle de trois** donne une borne supérieure approximative de 95 % à `3/n`, soit 0,3 % pour 1 000 observations et 0,03 % pour 10 000. Adaptez donc la durée et le volume du canari au risque que vous voulez détecter, et ne multipliez pas les inspections intermédiaires sans corriger le niveau de confiance.

```python
import math


def rule_of_three_upper(n: int) -> float:
    return 3 / n


def required_samples(p: float, margin: float, z: float = 1.96) -> int:
    return math.ceil(z * z * p * (1 - p) / (margin * margin))


def confidence_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p_hat = successes / n
    half = z * math.sqrt(p_hat * (1 - p_hat) / n)
    return max(0.0, p_hat - half), min(1.0, p_hat + half)


for n in (100, 1000, 10000):
    print(f"n={n} borne_zero_divergence={rule_of_three_upper(n):.4%}")
print(f"n_pour_p1_marge0_1pct={required_samples(0.01, 0.001)}")
low, high = confidence_interval(10, 1000)
print(f"observe_10_sur_1000_ic95=[{low:.2%}, {high:.2%}]")
```

Ces calculs supposent des observations indépendantes et le même trafic ; si le canari reçoit des utilisateurs ou des marchands particuliers, un biais de sélection peut rendre l'échantillon non représentatif. Pour les incidents rares et les dérives lentes, complétez par des alertes séquentielles ou des tests statistiques adaptés (par exemple un test binomial séquentiel) plutôt que de regarder une p-value à chaque heure.

## 10.2 Packaging, déploiement et observabilité

Un paquet Python se construit avec `uv build` : la wheel est l'artefact installable, le sdist la source. Le `pyproject.toml` déclare le nom, la version, les dépendances, l'entrypoint (`[project.scripts]`) et éventuellement les données statiques. Versionnez selon une convention claire (SemVer ou CalVer) et tenez un changelog ; construisez l'artefact en CI et promouvez-le tel quel. Testez la wheel dans un environnement neuf (`uv venv`, `uv pip install dist/*.whl`) : c'est le meilleur moyen de détecter un fichier manquant ou une dépendance implicite.

Le déploiement dépend de la cible : CLI distribuée, job planifié, conteneur, service HTTP, fonction serverless. Les principes restent proches du **12-factor** : configuration par environnement, logs sur la sortie standard, processus sans état, arrêt propre sur `SIGTERM`, timeouts, démarrage échouant vite si la configuration est invalide. Pour un job, évitez les écritures partiellement visibles : écrivez dans un fichier temporaire puis renommez, ou dans une partition dédiée puis publiez un manifeste. Pour un service, exposez `/healthz` (processus vivant) et `/readyz` (dépendances prêtes) et ne mélangez pas les deux.

Les **signaux d'exploitation** à définir : SLI (indicateurs de niveau de service) comme le taux de succès, la latence p95, la fraîcheur des données ; SLO (objectifs) comme « 99 % des lots traités en moins de 15 minutes » ; alertes sur la consommation du budget d'erreur. Loggez un identifiant de corrélation par requête/lot, des compteurs et des durées ; ne loggez pas les données personnelles. Un tableau de bord minimal vaut mieux qu'une forêt de métriques inutilisées. Préparez un runbook avec les cinq premiers diagnostics à faire et la décision de rollback.

### 10.2.1 Publier sans interruption et chiffrer un budget d'erreur

Une mise en production sans interruption se prépare au niveau du **schéma** et des **artefacts**. Pour un changement de base de données, appliquez le patron expand/contract : ajoutez d'abord la nouvelle colonne nullable ou avec valeur par défaut, déployez un code qui écrit les deux formats et lit l'ancien, remplissez l'historique par lots, basculez la lecture, puis supprimez l'ancienne colonne dans une version ultérieure. Ne rendez jamais une colonne obligatoire ou ne supprimez rien avant que toutes les instances de l'ancienne version aient disparu ; en déploiement bleu-vert ou canari, les deux versions coexistent pendant un moment. Pour les fichiers, écrivez dans un fichier temporaire du même système de fichiers, fermez-le, puis renommez atomiquement vers le nom final (ou vers un manifeste qui pointe la nouvelle version) ; un lecteur ne doit jamais voir un fichier partiellement écrit ou un lot sans manifeste. Vérifiez la compatibilité arrière des données : si le rollback applicatif tombe sur des données au nouveau format, il échoue lui aussi.

Un **budget d'erreur** transforme un objectif de disponibilité en décision chiffrée. Un SLO de 99 % sur 30 jours autorise 1 % d'indisponibilité, soit `30 × 24 × 60 × 0,01 = 432 minutes`, environ 7 h 12 ; un SLO de 99,9 % n'autorise que 43,2 minutes. Le script suivant calcule ces budgets pour deux cibles et le rappelle dans les unités utiles. Utilisez ce budget pour arbitrer : tant qu'il reste consommé lentement, on peut prendre des risques maîtrisés (déploiements fréquents, expérimentations) ; si une heure de panne consomme une grande part du budget mensuel, gèlez les changements risqués et concentrez-vous sur la fiabilité. Une alerte multi-fenêtres compare par exemple le taux d'erreur récent au budget horaire et au budget restant du mois, ce qui détecte à la fois les pannes brutales et les dégradations lentes.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Slo:
    target: float
    window_days: int = 30

    @property
    def error_budget_minutes(self) -> float:
        return self.window_days * 24 * 60 * (1 - self.target)


for target in (0.99, 0.999):
    slo = Slo(target)
    print(f"slo={target} budget_min={slo.error_budget_minutes:.1f} budget_h={slo.error_budget_minutes / 60:.2f}")
```

Pour un canari, définissez des critères de succès observables avant de router du trafic : taux d'erreur, latence p95, taux de rejet métier, fraîcheur, et un seuil d'arrêt automatique. Routez 1 %, puis 10 %, puis 100 % avec des paliers assez longs pour couvrir un cycle de traitement, pas seulement quelques secondes. Préparez le rollback (version précédente de l'artefact, feature flag, procédure de données) et testez-le en staging : un rollback jamais exécuté n'est qu'une intention. Enfin, documentez dans le runbook les cinq premiers diagnostics (état du job, logs de corrélation, métriques de file, vérification de la source, décision de rollback) et la personne ou le canal à contacter.

### 10.2.2 Démarrage, signaux et arrêt propre : le cycle de vie d'un processus

Un service ou un job se comporte comme une machine à états : chargement de la configuration et échec immédiat si elle est invalide, initialisation des connexions et de la télémétrie, puis ouverture du trafic (`readyz` passe à vrai). Le drapeau de vivacité (`/healthz`) répond tant que le processus n'est pas bloqué ; le drapeau de disponibilité (`/readyz`) ne passe à vrai qu'une fois les dépendances prêtes et repasse à faux pendant l'arrêt pour laisser le répartiteur de charge retirer l'instance. Ne faites pas dépendre `/healthz` de la base de données : sinon une base lente déclenche un redémarrage en boucle de tous les pods, ce qui aggrave la panne au lieu de la contenir.

À l'arrêt, l'orchestrateur envoie généralement `SIGTERM`, attend un délai de grâce (par exemple 30 s), puis tue avec `SIGKILL`. Par défaut, Python n'installe aucun gestionnaire pour `SIGTERM` : le processus meurt immédiatement sans exécuter ses `finally` ni `atexit`. Pour un arrêt propre, installez un gestionnaire qui positionne un drapeau ou un `asyncio.Event`, arrêtez d'accepter de nouveaux messages, terminez les opérations en cours jusqu'à une échéance, videz les tampons et retournez un code cohérent. En `asyncio`, `loop.add_signal_handler(signal.SIGTERM, event.set)` évite les problèmes de fonctions non thread-safe dans un handler ; dans une application synchrone, un handler qui lève une exception dédiée ou positionne un `threading.Event` suffit. Un processus bloqué dans un appel non interruptible ne peut pas s'arrêter proprement : imposez des timeouts en aval et un délai maximal d'arrêt. Dans un conteneur, utilisez la forme `exec` pour que votre processus soit PID 1 et reçoive les signaux ; une forme shell (`sh -c "..."`) peut les absorber et provoquer un `SIGKILL` après le délai de grâce.

```python
import signal
import subprocess
import sys
import textwrap

child_code = textwrap.dedent(
    """
    import signal
    import time

    stop = False

    def handle(signum, frame):
        global stop
        stop = True

    signal.signal(signal.SIGTERM, handle)
    print("ready", flush=True)
    while not stop:
        time.sleep(0.01)
    print("arret_propre", flush=True)
    """
)

with subprocess.Popen(
    [sys.executable, "-c", child_code],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
) as proc:
    assert proc.stdout is not None
    ready = proc.stdout.readline().strip()
    proc.terminate()
    rest, err = proc.communicate(timeout=5)
    print(f"ready={ready!r} arret={rest.strip()!r} code={proc.returncode} stderr={err!r}")
```

**Lecture pas à pas du cycle de vie et des signaux.** Le script lance un processus enfant et lui envoie `SIGTERM` :

1. `child_code` définit une variable globale `stop = False` et un gestionnaire `handle(signum, frame)` qui la passe à `True`. Il installe `signal.signal(signal.SIGTERM, handle)`, imprime `ready`, puis boucle tant que `stop` est faux. Chaque `0.01 s` de sommeil rend la main au système : c'est ce qui permet au signal d'être délivré et au gestionnaire de s'exécuter.
2. Le parent lance `subprocess.Popen([sys.executable, "-c", child_code], ...)`, lit la ligne `ready` sur stdout (preuve que le gestionnaire est installé et le processus prêt), puis appelle `proc.terminate()`, qui envoie `SIGTERM`. Il attend `communicate(timeout=5)` pour récupérer la fin de stdout/stderr et le code de retour.
3. **Sans gestionnaire**, le processus serait tué immédiatement par le signal : code de retour `-15` (ou `143` côté shell), `arret_propre` jamais imprimé. **Avec** le gestionnaire, la boucle s'arrête, le processus imprime `arret_propre` et sort avec `code=0`. C'est la différence entre un arrêt brutal et un arrêt propre.
4. **Limites du modèle** : le `time.sleep(0.01)` borne le délai de réaction ; un calcul long sans point de contrôle retarderait l'arrêt. Un processus bloqué dans un appel non interruptible ne peut pas s'arrêter proprement : imposez des timeouts en aval et un délai maximal. Dans un conteneur, utilisez la forme `exec` pour que votre processus soit PID 1 et reçoive `SIGTERM` ; un shell intermédiaire peut l'absorber et provoquer un `SIGKILL` après le délai de grâce.
5. **En asyncio** : un gestionnaire de signal classique ne doit pas appeler directement des méthodes non thread-safe de la boucle ; préférez `loop.add_signal_handler(signal.SIGTERM, event.set)` et faites réagir les tâches via l'événement. Un job idempotent doit enregistrer un curseur ou un manifeste pour reprendre sans doublon après un arrêt.

Le parent observe `code=0` parce que l'enfant a traité `SIGTERM` et terminé sa boucle ; sans gestionnaire, le même `terminate()` donnerait le code `-15` (`128+15` côté shell) et `arret_propre` ne serait jamais écrit. Les jobs idempotents doivent en outre enregistrer un curseur ou un manifeste pour reprendre sans doublon après un arrêt, et les files doivent être vidées ou acquittées selon le contrat de livraison.

## 10.3 Revue de code et gestion de la dette

Une checklist de revue utile :

1. **Justesse** : le code fait-il ce que la description promet ? Les cas limites et les erreurs sont-ils traités ?
2. **Frontières** : les données externes sont-elles validées ? Le domaine est-il indépendant de l'infrastructure ?
3. **Types et lisibilité** : noms explicites, fonctions courtes, pas de type `Any` inutile, pas de magie cachée.
4. **Erreurs** : exceptions adaptées, causes préservées, pas de `except Exception: pass`, messages actionnables.
5. **Tests** : comportement couvert, cas d'échec, déterminisme, pas de mock inutile.
6. **Sécurité** : entrées non fiables, secrets, dépendances, permissions, injection, chemins.
7. **Performance et coût** : complexité, requêtes N+1, mémoire, appels réseau, absence de mesure si optimisation.
8. **Exploitabilité** : logs, métriques, configuration, migration, rollback, documentation.

Une revue efficace pose des questions plutôt que d'imposer un style ; elle sépare les remarques bloquantes (`must`) des suggestions (`nit`). Pour les décisions structurantes, un **ADR** (Architecture Decision Record) court (contexte, décision, alternatives, conséquences) évite de rediscuter les mêmes choix tous les six mois. Pour la dette, tenez un registre avec impact, coût de remboursement et échéance indicative ; intégrez une part de remboursement dans chaque itération plutôt que d'attendre un « sprint dette » hypothétique.

> **Erreur de débutant** : réécrire le legacy d'un coup sans tests de caractérisation, reconstruire un artefact différent par environnement, supprimer un ancien champ de schéma avant que tous les clients aient migré, ou ignorer `SIGTERM` en espérant que Kubernetes attende. Figez le comportement actuel, migrez par paliers avec un retour arrière testé, promouvez le même artefact et appliquez `expand/contract` pour les schémas.

> **En production / DevOps** : déployez par canari en dimensionnant l'échantillon (un pourcentage seul ne dit rien), exposez `/healthz` et `/readyz`, cessez d'accepter du trafic sur `SIGTERM`, drainez dans le délai de grâce puis quittez proprement. Définissez SLI/SLO et budget d'erreur, alertez sur les symptômes utilisateur, gardez un runbook et des ADR, et vérifiez que le rollback restaure à la fois le code, la configuration et les données.

> **À savoir expliquer** : pourquoi un test de caractérisation capture le comportement actuel et non le comportement idéal, pourquoi un canari de 1 % peut être statistiquement insuffisant, pourquoi il faut construire une fois et promouvoir l'artefact, pourquoi `readyz` précède l'entrée du trafic, et comment le budget d'erreur arbitre entre vitesse de changement et fiabilité.

## 10.4 Atelier final — Pipeline de bout en bout et revue

**Objectif** : assembler validation Pydantic, domaine dataclass, agrégation pandas, stockage Parquet, gestion des rejets et test d'idempotence dans un seul script exécutable.

```python
import json
import tempfile
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class PipelineError(Exception):
    pass


RATES_TO_EUR = {"EUR": 1.0, "USD": 0.92}


class OrderEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1)
    order_id: str = Field(min_length=1)
    customer_id: str = Field(min_length=1)
    region: Literal["EU", "US", "APAC"]
    amount_cents: int = Field(gt=0)
    currency: Literal["EUR", "USD"]
    ordered_at: date


@dataclass(frozen=True, slots=True)
class Order:
    order_id: str
    region: str
    amount_eur_cents: int


def to_domain(event: OrderEvent) -> Order:
    amount_eur = round(event.amount_cents * RATES_TO_EUR[event.currency])
    return Order(order_id=event.order_id, region=event.region, amount_eur_cents=amount_eur)


def process(path: Path, parquet_path: Path) -> dict[str, object]:
    valid: list[Order] = []
    rejected: list[dict[str, object]] = []
    with path.open(encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                event = OrderEvent.model_validate_json(raw)
            except ValidationError as exc:
                first = exc.errors()[0]
                rejected.append({"ligne": line_no, "champ": str(first["loc"][0])})
                continue
            valid.append(to_domain(event))
    if not valid:
        raise PipelineError("aucune ligne valide")
    frame = pd.DataFrame([asdict(order) for order in valid])
    tmp_path = parquet_path.with_suffix(".tmp.parquet")
    frame.to_parquet(tmp_path, index=False, engine="pyarrow")
    tmp_path.replace(parquet_path)
    reloaded = pd.read_parquet(parquet_path, engine="pyarrow")
    if len(reloaded) != len(valid):
        raise PipelineError("controle de volume echoue")
    return {
        "valides": len(valid),
        "rejets": len(rejected),
        "rejets_detail": rejected,
        "total_eur_cents": int(reloaded["amount_eur_cents"].sum()),
        "parquet_lignes": len(reloaded),
    }


lines = [
    {"event_id": "e1", "order_id": "o1", "customer_id": "c1", "region": "EU", "amount_cents": 2580, "currency": "EUR", "ordered_at": "2026-12-01"},
    {"event_id": "e2", "order_id": "o2", "customer_id": "c2", "region": "EU", "amount_cents": 9900, "currency": "USD", "ordered_at": "2026-12-02"},
    {"event_id": "e3", "order_id": "o3", "customer_id": "c3", "region": "US", "amount_cents": 4500, "currency": "USD", "ordered_at": "2026-12-02"},
    {"event_id": "e4", "order_id": "o4", "customer_id": "c4", "region": "US", "amount_cents": -10, "currency": "USD", "ordered_at": "2026-12-03"},
]

with tempfile.TemporaryDirectory() as tmp:
    tmp_path = Path(tmp)
    source = tmp_path / "events.jsonl"
    target = tmp_path / "orders.parquet"
    source.write_text("\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")
    first = process(source, target)
    second = process(source, target)
    print(json.dumps(first, ensure_ascii=False, sort_keys=True))
    print(f"idempotent={first == second}")
```

**Lecture pas à pas de l'atelier final et ce qu'il faut observer** :

- **Frontière de validation** : `OrderEvent` accepte exactement les champs déclarés (`extra="forbid"`), vérifie les chaînes non vides, la région, la devise et un montant strictement positif. La ligne `e4` avec `amount_cents = -10` est rejetée sans arrêter le lot ; le rejet conserve le numéro de ligne et le premier champ fautif. Pour un rapport complet, parcourez toutes les erreurs de `ValidationError` comme dans le module 4, et ne recopiez pas la valeur brute dans un log public.
- **Conversion vers le domaine** : `to_domain(event)` transforme la devise en euros avec `round(...)`. C'est à ce point que vous devez décider de la règle d'arrondi et de l'unité. `round(9900 * 0.92) = 9108`, `round(4500 * 0.92) = 4140`, total `15828` centimes, cohérent avec le résultat attendu. Pour un système financier, remplacez le flottant par un calcul entier ou `Decimal` et testez les demi-centimes.
- **Domaine et agrégation** : les événements valides deviennent des `Order` immuables (dataclass gelée avec slots), puis un DataFrame par `asdict`. L'écriture se fait dans `parquet_path.with_suffix(".tmp.parquet")` puis `tmp_path.replace(parquet_path)` : ce renommage est atomique sur le même système de fichiers. Le script relit ensuite le Parquet et compare le nombre de lignes au nombre d'objets valides. **Piège** : le fichier temporaire n'est pas supprimé si `to_parquet` ou `replace` échoue ; ajoutez un `try/finally` pour le nettoyer.
- **Idempotence** : `process` est appelée deux fois sur le même fichier et le script compare les deux résumés. Le résultat est identique parce que la sortie ne contient ni horodatage ni identifiant aléatoire et que le même fichier est réécrit avec le même contenu. Attention : écraser le même Parquet n'est pas la même chose qu'ajouter un lot ; pour un vrai pipeline incrémental, partitionnez par date/batch et publiez un manifeste, sinon une relance peut doubler les lignes.
- **Rejets et seuil** : le script retourne `rejets_detail` et n'échoue que si aucune ligne n'est valide. Le travail demandé 3 ajoute un seuil de rejet configurable ; placez-le dans un objet de configuration validé et faites-le échouer **avant** de publier le Parquet, avec un message qui donne le taux observé et le seuil. Stockez les rejets dans un fichier séparé avec un identifiant de run pour l'audit.
- **Revue du script** : trois risques typiques sont le fichier temporaire non nettoyé en cas d'erreur, l'absence de contrôle d'unicité sur `event_id`/`order_id` et l'exposition éventuelle de données sensibles dans `rejets_detail`. Deux améliorations de structure : séparer lecture/validation, transformation/écriture et contrôle dans des fonctions ou classes distinctes, et charger les taux/limites depuis une configuration plutôt que des constantes globales. Un test manquant : un lot avec un doublon d'`event_id` et un autre avec deux événements du même `order_id`, pour vérifier la règle de priorité et l'idempotence.
- **README et runbook** : la commande d'installation doit être reproductible (`uv sync --frozen`), la commande de lancement doit donner le format d'entrée/sortie, les variables d'environnement doivent être documentées avec leurs valeurs par défaut et leurs secrets jamais affichés. Trois métriques à surveiller : nombre de lignes valides/rejetées (taux de rejet), fraîcheur du dernier lot et durée du traitement ou latence ; ajoutez éventuellement le débit et l'usage mémoire.

**Travail demandé** :

1. Ajoutez une étape de dédoublonnage sur `event_id` et testez deux événements identiques. Quel ordre de priorité choisissez-vous si les montants diffèrent ?
2. Remplacez l'écriture directe par une partition `date=YYYY-MM-DD/` et un manifeste ; comment garantissez-vous qu'un lot partiel n'est jamais publié ?
3. Ajoutez un contrôle de qualité : si le taux de rejet dépasse un seuil configurable, le pipeline échoue avec une erreur explicite. Où stockez-vous les lignes rejetées ?
4. Écrivez un `README` de projet : installation avec uv, commande de lancement, variables d'environnement, format d'entrée/sortie, procédure de rollback et trois métriques à surveiller.
5. Préparez une revue de code de ce script selon la checklist 10.3 : listez trois risques, deux améliorations de structure et un test manquant.

**Résultat attendu** : sur `stdout`, `{"parquet_lignes": 3, "rejets": 1, "rejets_detail": [{"champ": "amount_cents", "ligne": 4}], "total_eur_cents": 15828, "valides": 3}` puis `idempotent=True`. Le fichier Parquet contient trois lignes ; le rejet est isolé sans arrêter le lot.

### Dépannage

- **L'écriture Parquet laisse un fichier `.tmp`** : nettoyez dans un `finally` ou utilisez un répertoire temporaire puis un renommage atomique du fichier final.
- **Le contrôle d'idempotence échoue** : un horodatage, un identifiant aléatoire ou un chemin temporaire est inclus dans le résumé ; rendez la sortie déterministe.
- **Une migration échoue à mi-parcours** : rendez chaque lot reprenable, journalisez le curseur de reprise et vérifiez les volumes avant de basculer la lecture.
- **Personne ne sait déployer** : le README ne contient pas les commandes réelles ou les secrets nécessaires ; documentez le runbook et testez-le sur un environnement de staging.

## 10.5 Quiz

1. Pourquoi les tests de caractérisation sont-ils utiles avant une migration legacy ?
2. Quels éléments doivent figurer dans un runbook de production ?
3. Pourquoi les alertes doivent-elles viser les symptômes plutôt que toutes les causes ?
4. Quels critères rendent une revue de code utile et respectueuse ?
5. Comment distinguer une dette technique prioritaire d'une simple préférence de style ?

> **À retenir**
> Un projet réel combine **code clair**, **tests**, **packaging reproductible**, **déploiement réversible**, **observabilité** et **documentation**. Migrez progressivement avec des tests de caractérisation, revoyez les changements en petites unités et traitez la dette comme un investissement priorisé, pas comme une faute.

# À retenir — Python moderne en pratique

Cette fiche condense les réflexes d'un projet Python moderne avant un entretien, une revue ou un incident. Elle ne remplace pas les travaux pratiques : seuls les gestes répétés ancrent la méthode.

## Les notions expliquées simplement

**Projet reproductible avec uv.** `uv` gère projet, environnement et dépendances ; `pyproject.toml` déclare les contraintes, `uv.lock` fige versions et empreintes, `.venv` contient l'environnement isolé. Analogie : la recette et le ticket de livraison. En production, `uv sync --frozen` aligne CI (intégration continue) et poste ; un layout `src/` évite les imports accidentels.

**Typage statique comme contrat.** Une annotation (`x: int`) documente l'intention ; mypy ou pyright la vérifie sans exécuter le code. `Any` désactive le contrôle, `Protocol` décrit un contrat structurel, `NewType` distingue deux identifiants, `Literal` ferme une liste de valeurs. Analogie : étiquette et contrôleur. Un mode strict progressif attrape les erreurs de plomberie avant la revue.

**Dataclasses et Pydantic.** Une dataclass génère constructeur, affichage et comparaison depuis les champs ; `frozen=True` gèle, `slots=True` économise la mémoire, `__post_init__` vérifie les invariants (règles toujours vraies). Pydantic (`BaseModel`) valide et convertit les données externes. Analogie : le guichet de douane et l'objet contrôlé. On valide à l'entrée, puis on fait confiance au domaine.

**Frontières de confiance.** Ce sont les points d'entrée de données non maîtrisées : JSON, HTTP (protocole du Web), CSV (valeurs séparées par des virgules), environnement. Pydantic v2 expose `errors()` (`loc`, `type`, `msg`), refuse les champs inconnus, masque les secrets avec `SecretStr` et valide la configuration au démarrage. Analogie : formulaire refusé au guichet. On pilote sur `type` et `loc`, jamais sur le message texte.

**Données tabulaires et contrat.** Un DataFrame est un tableau à colonnes nommées ; le dtype est le type d'une colonne (`object` est lent, `Int64`/`string` gèrent l'absence, `datetime64[ns, UTC]` fixe le temps universel coordonné). Vue et copie diffèrent, `merge(validate="many_to_one")` vérifie la cardinalité. On vectorise au lieu d'`iterrows`, on met les rejets en quarantaine et on écrit en Parquet (format colonnaire) atomiquement. Analogie : chaîne de montage avec contrôle qualité.

**Architecture, erreurs, configuration.** On sépare domaine (règles pures), application (cas d'usage), adaptateurs (fichier, réseau, base) et points d'entrée (CLI, HTTP), avec injection de dépendances. Exceptions hiérarchisées, `raise ... from exc` (cause conservée) et codes de sortie documentés font partie du contrat. Configuration validée au démarrage ; journaux structurés (champs stables, corrélation), sans secrets. Analogie : le restaurant et sa recette.

**Concurrence et asyncio.** `asyncio` exécute des coroutines sur une boucle d'événements : chaque `await` rend la main, adapté aux charges d'attente (I/O-bound, entrées/sorties). Le GIL (verrou global de l'interpréteur) empêche les threads de paralléliser le calcul Python ; on utilise des processus. Sémaphore, timeout, annulation relayée et retry avec backoff/jitter bornés protègent l'aval. Analogie : serveur seul en salle. Un appel bloquant gèle toute la boucle.

**Tests, qualité et CI.** Pyramide : unitaires (rapides), intégration (plusieurs composants), bout en bout (CLI/API). Fixture prépare et nettoie, paramétrage rejoue plusieurs entrées, un faux simplifie une dépendance. La couverture compte le code exécuté, pas la qualité des assertions ; un test fragile dépend de l'horloge ou du réseau. ruff (lint et formatage), pre-commit et CI forment le filet. Analogie : contrôle technique.

**Sécurité et chaîne d'approvisionnement.** La supply chain couvre dépendances directes/transitives, build et CI. API sûres : SQL (langage de requête) paramétré, sous-processus sans shell, chemins vérifiés sous une racine, JSON/YAML sûr au lieu de `pickle` (pouvant exécuter du code), URL contrôlées contre l'SSRF (requêtes vers le réseau interne). Lockfile garantit la reproductibilité, pas l'innocuité : `pip-audit`, SBOM (inventaire des composants), moindre privilège. Analogie : portes contrôlées.

**Projet réel et exploitation.** Le legacy (code existant) se migre par tests de caractérisation, étrangleur ou canari (fraction du trafic), avec retour arrière testé. On construit l'artefact une fois, on gère les schémas en expand/contract, on suit SLI (indicateur), SLO (objectif) et budget d'erreur. Sans `SIGTERM` géré ni readiness, un déploiement coupe les requêtes. Analogie : remplacer les rails sous les trains ; ADR et dette nommée évitent l'héroïsme.

## L'essentiel en 10 idées

1. **Déclarer, verrouiller, rejouer.** `pyproject.toml` exprime l'intention, `uv.lock` la fige ; sans verrou ni `--frozen`, deux machines divergent. Piège : modifier les contraintes sans relire le diff ou committer `.venv`.

2. **Les types sont une documentation exécutable.** Annoncer entrées et sorties aide l'humain, l'IDE et l'analyse statique, sans coût à l'exécution. Piège : faire taire l'outil avec `Any`, `cast` ou `# type: ignore` au lieu de corriger le contrat.

3. **Valider à la frontière.** JSON, CSV et environnement sont hostiles jusqu'à preuve du contraire ; Pydantic convertit, refuse et rapporte des erreurs structurées. Piège : propager un dictionnaire non validé jusqu'au métier.

4. **Dataclass pour les valeurs, Pydantic pour les messages.** La première est légère et immuable, le second adapté au parsing et à la sérialisation. Piège : croire que `frozen=True` rend immuable une liste contenue.

5. **Un DataFrame a un schéma.** Typer dès la lecture, gérer les valeurs absentes, valider les jointures et écrire atomiquement. Piège : dtype `object`, copies involontaires et `merge` qui double les volumes.

6. **Les erreurs font partie de l'API.** Distinguer erreur attendue et inattendue, conserver la cause et mapper vers un code de sortie. Piège : `except Exception: pass`, qui masque l'incident jusqu'à la panne.

7. **Asyncio recouvre les attentes, pas les calculs.** La boucle avance plusieurs coroutines pendant l'attente réseau, mais un calcul ou appel bloquant fige tout. Piège : `time.sleep` ou client synchrone dans une coroutine.

8. **Borner pour tenir.** Timeouts, sémaphores, files bornées, retries limités et backoff avec jitter protègent mémoire et aval. Piège : retenter sans limite une opération non idempotente et créer des doublons.

9. **Mesurer avant d'optimiser.** Profilage CPU et mémoire, puis audit des dépendances, SBOM et moindre privilège. Piège : accélérer avec une structure inadaptée ou confondre verrouillage et sécurité.

10. **Livrer, observer, revenir.** Artefact unique promu entre environnements, migration progressive, arrêt propre et indicateurs utilisateur. Piège : reconstruire une image par environnement ou couper sans gérer `SIGTERM`.

## Le modèle mental en une page

```text
données brutes (JSON, CSV, API, env)
        │  frontière de confiance
        ▼
Pydantic : valider, normaliser, refuser ──▶ erreurs structurées / quarantaine
        │
        ▼
dataclasses / domaine typé ──▶ transformation (vectorisée) ──▶ contrat de données
        │
        ▼
Parquet atomique ──▶ stockage / API / CLI ──▶ tests, CI, observation
```

Le flux sépare le contrôle à l'entrée de la logique métier. Les erreurs ne disparaissent pas : elles sont structurées et comptées. La CI rejoue le verrou et l'exploitation compare entrées et sorties.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Synchroniser | `uv sync --frozen --all-groups` | verrou, `.venv`, versions | committer `.venv` ou synchroniser sans verrou |
| Ajouter une dépendance | `uv add "pydantic>=2.7,<3"` | diff de `pyproject.toml` et `uv.lock` | dépendance non revue, version flottante |
| Vérifier le verrou | `uv lock --check` | résolution cohérente | modifier les contraintes sans relock |
| Linter et formater | `uv run ruff check .` ; `ruff format --check` | erreurs, diff de style | désactiver une règle sans justification |
| Vérifier les types | `uv run mypy src tests` ou `pyright` | erreurs de contrat | multiplier `cast` et `Any` |
| Tester | `uv run pytest -q --cov=orders` | échecs, branches non couvertes | se fier à 100 % de couverture |
| Auditer | `uvx pip-audit` ; générer un SBOM | avis, versions, provenance | croire le lockfile suffisant |
| Valider une entrée | `model_validate_json` ; lire `errors()` | `loc`, `type`, compteurs | journaliser l'entrée brute ou un secret |
| Exécuter la CLI | `uv run orders ingest data.jsonl` ; `echo $?` | code de sortie, stdout/stderr | secrets en argument visible |
| Profiler | `python -m cProfile -s cumulative ...` ; `py-spy top` | fonction chaude, mémoire, latence | optimiser sans mesure préalable |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Installer avec `pip` dans l'interpréteur système | conflits entre projets | environnement `uv` et lockfile versionnés |
| `except Exception: pass` | erreur masquée, diagnostic impossible | capturer précis, ajouter du contexte, `raise ... from` |
| `pickle.loads` sur des octets externes | exécution de code arbitraire | JSON validé par Pydantic |
| Boucle `iterrows` sur un gros volume | pipeline lent, mémoire incontrôlée | vectoriser ou utiliser Polars/DuckDB |
| Aucun timeout réseau | tâches et connexions saturées | timeout, sémaphore, retry borné |
| Secret dans un log ou une URL | fuite durable dans les journaux | `SecretStr`, source dédiée, rotation |
| Rejeter des lignes sans trace | totaux incohérents, cause perdue | quarantaine avec motif et compteurs |
| Reconstruire l'artefact par environnement | comportement non reproductible | construire une fois, promouvoir le même artefact |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi un lockfile ne suffit-il pas à la reproductibilité ?** Il fixe versions et empreintes, mais il faut aussi une version de Python maîtrisée, un index contrôlé et des options de build stables ; il ne prouve pas que le paquet est sûr.

**Quelle différence entre annotation et validation ?** L'annotation décrit l'intention pour les humains et les analyseurs statiques, sans contrôle à l'exécution. Pydantic vérifie réellement les données à la frontière et produit des erreurs structurées.

**Quand utiliser une dataclass plutôt que Pydantic ?** Pour les valeurs internes et règles métier légères, surtout immuables ; Pydantic sert au parsing, à la normalisation, à la sérialisation et aux données non fiables.

**Pourquoi `asyncio` ne parallélise-t-il pas du calcul ?** La boucle exécute les coroutines sur un seul thread et ne reprend la main qu'à un `await` ; un calcul long bloque tout. Le GIL empêche aussi les threads de paralléliser le bytecode Python.

**Comment gérer un retry sans créer de doublons ?** Réserver le retry aux erreurs transitoires, borner les essais, ajouter backoff et jitter, fixer une échéance globale et rendre l'opération idempotente avec une clé unique.

**Que mesure la couverture ?** Elle compte lignes ou branches exécutées, pas la qualité des assertions ni les cas oubliés ; couverture des branches critiques et tests de mutation sont plus instructifs.

**Comment préparer un arrêt propre ?** Sur `SIGTERM`, cesser d'accepter les requêtes, se retirer de la découverte, terminer les opérations dans une échéance, libérer les ressources et sortir.

## Mini-scénario

02 h 10, le pipeline nocturne double les revenus dans le tableau de bord ; la tâche a dépassé son créneau et une alerte de fraîcheur est déclenchée.

1. **Qualifier avec les compteurs.** Lire journaux structurés et compteurs lus/valides/rejetés, comparer entrées et sorties et repérer le lot. On ne relance rien avant d'avoir une photo.
2. **Isoler et préserver.** Désactiver la publication en aval, conserver fichiers bruts, manifeste, configuration et journal en lecture seule ; vérifier qui a déployé quel artefact.
3. **Reproduire hors production.** Rejouer le lot avec le même verrou et constater s'il vient d'une jointure `many_to_many`, d'un retry non idempotent ou d'une écriture non atomique.
4. **Corriger la cause.** Ajouter clé d'idempotence ou validation de cardinalité, écrire dans un temporaire renommé, puis test de non-régression et contrôle de volume.
5. **Déployer progressivement.** Promouvoir le même artefact, traiter un échantillon, comparer entrées, sorties et latence, puis élargir.
6. **Prouver et apprendre.** Vérifier la réconciliation des totaux, durcir l'alerte sur le taux de rejet et consigner l'incident avec une décision d'architecture.

## Si vous ne retenez que cinq choses

- `pyproject.toml` exprime l'intention, `uv.lock` fige la réalité : CI et poste rejouent le même verrou.
- Les types se vérifient avant, les données se valident à la frontière : le domaine travaille ensuite sur des valeurs sûres.
- Un DataFrame sans schéma est une dette : typer, valider les jointures, tracer les rejets et écrire atomiquement.
- Asyncio recouvre les attentes, pas les calculs : timeout, sémaphore, annulation et retries bornés sont obligatoires.
- Sécuriser la chaîne, mesurer avant d'optimiser, livrer par petits pas avec retour arrière.

# Examen final — Python moderne en pratique

**Durée** : 2 heures · **Matériel autorisé** : calculatrice, notes personnelles d'une page, documentation officielle en ligne en cas d'examen ouvert · **Total** : 100 points.

**Consignes** : répondez de manière concise mais justifiée. Pour les calculs, indiquez la formule et l'unité. Pour le code et les configurations, la lisibilité et la justesse priment sur la longueur. Les corrigés se trouvent en **annexe E**.

## Partie 1 — QCM (20 questions, 1 point chacune)

Pour chaque question, une seule réponse est correcte.

1. À quoi sert principalement `uv.lock` ?
   - A. À remplacer `pyproject.toml`
   - B. À figer les versions et les hashes des dépendances pour des installations reproductibles
   - C. À formater le code Python
   - D. À exécuter les tests en parallèle

2. Que fait `uv sync --frozen` en CI ?
   - A. Met à jour toutes les dépendances vers leurs dernières versions
   - B. Ignore le lockfile et installe les versions les plus récentes
   - C. Installe exactement le lockfile et échoue s'il n'est pas à jour
   - D. Supprime l'environnement virtuel avant de l'utiliser

3. Que change `from __future__ import annotations` dans un module ?
   - A. Les annotations sont évaluées immédiatement à la définition des fonctions
   - B. Toutes les variables deviennent typées à l'exécution
   - C. Le module est compilé en C
   - D. Les annotations sont différées et stockées comme chaînes, ce qui facilite les références avant définition

4. Quel énoncé décrit correctement un `Protocol` ?
   - A. Il impose une héritage explicite pour qu'une classe soit compatible
   - B. Il remplace les dataclasses à l'exécution
   - C. Il définit un contrat structurel : toute classe ayant les méthodes et attributs attendus est compatible
   - D. Il ne peut contenir que des attributs, pas de méthodes

5. Que garantit `@dataclass(frozen=True)` quand la dataclass contient un champ `list[str]` ?
   - A. La liste devient elle-même immuable
   - B. La dataclass devient automatiquement sérialisable en JSON
   - C. La liste est copiée à chaque accès
   - D. La réaffectation des attributs est interdite, mais la liste peut encore être mutée

6. En Pydantic v2, quelle méthode valide une chaîne JSON en modèle ?
   - A. `model_validate_json()`
   - B. `model_dump_json()`
   - C. `parse_obj_json()`
   - D. `model_json_schema()`

7. À quel moment s'exécute un `@field_validator("currency", mode="before")` ?
   - A. Après la validation et la coercition du champ
   - B. Uniquement lors de la sérialisation
   - C. Avant la validation du champ, sur la valeur brute reçue
   - D. Après l'instanciation complète du modèle

8. Que fait `ConfigDict(extra="forbid")` sur un modèle Pydantic ?
   - A. Supprime les champs optionnels
   - B. Refuse les champs inconnus avec une erreur de validation
   - C. Convertit tous les champs en chaînes
   - D. Rend le modèle immuable

9. Pourquoi préférer une union discriminée (`Field(discriminator="kind")`) à une union simple ?
   - A. Elle sélectionne la variante via un champ `Literal`, produit des erreurs ciblées et évite les essais ambigus
   - B. Elle supprime le besoin de valider les champs
   - C. Elle est obligatoire pour les modèles imbriqués
   - D. Elle transforme l'union en dataclass

10. Que signifie généralement un `SettingWithCopyWarning` dans pandas ?
    - A. Une opération modifie potentiellement une vue ou un sous-ensemble copié, ce qui peut ne pas affecter le DataFrame d'origine
    - B. Le fichier CSV est trop volumineux
    - C. Une colonne contient des valeurs nulles
    - D. Le DataFrame n'a pas d'index

11. Pourquoi une jointure `many_to_many` non intentionnelle est-elle dangereuse pour un agrégat ?
    - A. Elle supprime les lignes sans clé
    - B. Elle convertit automatiquement les montants en euros
    - C. Elle est interdite par pandas
    - D. Elle multiplie les lignes de la table de gauche par celles de droite et fausse les sommes

12. Quel avantage apporte Parquet par rapport à un CSV pour un pipeline ?
    - A. Il est lisible directement dans un éditeur de texte sans outil
    - B. Il ne peut contenir que des chaînes
    - C. Il stocke les types et le schéma, compresse les colonnes et permet de ne lire que certaines colonnes
    - D. Il est toujours plus petit que n'importe quel autre format

13. Quel type Pydantic aide à éviter qu'un secret apparaisse dans un `repr` ou un log ?
    - A. `StrictStr`
    - B. `AnyUrl`
    - C. `Json`
    - D. `SecretStr`

14. Dans une CLI, quelle séparation est recommandée ?
    - A. Écrire les résultats machine sur `stdout` et les diagnostics/logs sur `stderr`
    - B. Tout écrire sur `stdout` pour simplifier les redirections
    - C. Tout écrire sur `stderr` pour ne rien polluer
    - D. Écrire les logs dans un fichier global unique partagé par tous les utilisateurs

15. Pourquoi `time.sleep(1)` dans une coroutine `async` est-il problématique ?
    - A. Il lève toujours une exception
    - B. Il bloque la boucle d'événements et empêche les autres tâches de progresser
    - C. Il ne fonctionne pas sous Linux
    - D. Il consomme un processus supplémentaire

16. Quel est le rôle d'un `asyncio.Semaphore(10)` autour d'appels réseau ?
    - A. Accélérer le réseau
    - B. Limiter à 10 le nombre d'opérations concurrentes pour protéger les ressources et exercer une backpressure
    - C. Retenter automatiquement les appels échoués
    - D. Chiffrer les requêtes

17. Quelles erreurs faut-il retenter avec un backoff ?
    - A. Toutes les erreurs, sans limite
    - B. Les erreurs de validation et d'authentification
    - C. Les erreurs transitoires comme timeout, 429 ou 503, avec un nombre borné de tentatives
    - D. Uniquement les erreurs `ValueError`

18. Que signifie un taux de couverture de 85 % ?
    - A. 85 % des bugs sont détectés
    - B. 85 % des fonctions sont typées
    - C. Le code est prêt pour la production à 85 %
    - D. 85 % des lignes ou branches ont été exécutées par les tests, ce qui ne prouve pas la correction des assertions

19. Pourquoi `pickle.loads()` est-il dangereux sur des données non fiables ?
    - A. Il est trop lent pour les gros fichiers
    - B. Il peut exécuter du code arbitraire pendant la désérialisation
    - C. Il ne supporte pas les dictionnaires
    - D. Il exige toujours un schéma JSON

20. Quelle alerte est la plus adaptée pour un service en production ?
    - A. Une alerte sur le taux d'échec ou la latence p95 du parcours critique dépassant le SLO
    - B. Une alerte dès que le CPU dépasse 50 % sur un pod
    - C. Une alerte sur chaque ligne de log `INFO`
    - D. Une alerte à chaque commit Git

## Partie 2 — Exercices (4 exercices, 20 points chacun)

### Exercice 1 — Projet uv, typage et domaine (20 points)

Une équipe veut créer une CLI nommée `orders` en Python 3.12, avec Pydantic pour les entrées, `pytest`, `ruff` et `mypy` en dépendances de développement, et une wheel publiable.

1. Donnez les commandes `uv` pour initialiser le projet application, épingler Python 3.12, ajouter Pydantic en dépendance principale, ajouter `pytest`, `ruff` et `mypy` en groupe de développement, verrouiller, exécuter la CLI et construire la distribution. (5 pts)
2. Définissez un `Protocol` `OrderRepository` avec `save(order: Order) -> None` et `get(order_id: str) -> Order | None`. Écrivez une fonction `register(order: Order, repository: OrderRepository) -> bool` qui refuse une commande déjà présente, sans dépendre d'une base concrète. Expliquez pourquoi ce code est testable. (5 pts)
3. Indiquez la différence principale entre une dataclass et un modèle Pydantic, et choisissez le bon outil pour : (a) le modèle interne `Order` du domaine, (b) un événement JSON reçu d'un partenaire. Justifiez en une phrase chacun. (4 pts)
4. Écrivez une dataclass `OrderLine` gelée et à slots avec `sku: str`, `quantity: int`, `unit_price_cents: int`, un invariant `quantity > 0`, `unit_price_cents >= 0`, `sku` non vide, et une propriété `total_cents`. Quel piège évitez-vous avec `frozen=True` ? (3 pts)
5. Citez deux options utiles d'un mode strict de mypy/pyright et deux erreurs fréquentes qu'elles aident à détecter. (3 pts)

### Exercice 2 — Pydantic v2, validation et erreurs (20 points)

On reçoit le JSON suivant :

```json
{
  "eventId": "e1",
  "orderId": "o1",
  "currency": "eur",
  "items": [
    {"sku": "A", "quantity": 2, "unitPriceCents": 1290},
    {"sku": "B", "quantity": 0, "unitPriceCents": -5}
  ],
  "extra": "x"
}
```

1. Définissez `LineItem` et `OrderCreated` en Pydantic v2 avec les alias `eventId`, `orderId`, `unitPriceCents`, `extra="forbid"`, `items` non vide, `quantity > 0`, `unit_price_cents >= 0`, `currency` limitée à `EUR` ou `USD` et normalisée en majuscules avant validation. (5 pts)
2. Le JSON ci-dessus comporte plusieurs erreurs. Listez-les avec leurs chemins (`loc`), indiquez combien d'erreurs `ValidationError` doit contenir et expliquez pourquoi `"eur"` n'en produit pas. (4 pts)
3. Ajoutez un `@model_validator(mode="after")` qui refuse un total supérieur à 10 000 000 de centimes. Pourquoi ce validateur doit-il être `after` plutôt que `before` ? (4 pts)
4. Modélisez une union discriminée `PaymentEvent | RefundEvent` avec un champ `kind` (`"payment"` ou `"refund"`), puis expliquez comment parser une liste d'événements et ce qui se passe pour un `kind` inconnu. (4 pts)
5. Pourquoi ne faut-il pas renvoyer directement le modèle d'entrée dans la réponse d'une API ? Proposez deux précautions de sérialisation et expliquez le risque d'exposer `extra="ignore"` sur un contrat d'API. (3 pts)

### Exercice 3 — Pipeline de données pandas et Parquet (20 points)

Un fichier contient ces commandes :

| order_id | region | category | quantity | unit_price_cents | currency |
|---|---|---:|---:|---:|---|
| o1 | EU | books | 2 | 1290 | EUR |
| o2 | EU | electronics | 1 | 9900 | USD |
| o3 | US | books | 3 | 1500 | USD |
| o4 | US | home | 0 | 4500 | USD |
| o5 | APAC | home | 1 | 4500 | GBP |

Règles de validation : `quantity > 0`, `currency` dans `{EUR, USD}`. Taux de conversion vers l'euro : `EUR = 1`, `USD = 0.92`, arrondi à l'entier de centime.

1. Quelles lignes sont rejetées et pourquoi ? Combien de lignes valides reste-t-il ? (4 pts)
2. Calculez le chiffre d'affaires total en centimes d'euros et par région. Détaillez la formule et les arrondis. (5 pts)
3. Écrivez le code pandas vectorisé pour calculer `revenue_cents`, convertir en `revenue_eur_cents`, agréger par région et écrire le Parquet de façon atomique. (5 pts)
4. Pourquoi utiliser `merge(..., validate="many_to_one")` ? Quels trois contrôles de qualité mettez-vous avant et après une jointure ? (3 pts)
5. Proposez deux mécanismes pour rendre le pipeline idempotent et expliquez où stocker les lignes rejetées. (3 pts)

### Exercice 4 — Architecture, tests, sécurité, CI et revue (20 points)

Une CLI ingère chaque nuit des fichiers JSONL fournis par un partenaire via HTTP, valide les commandes, écrit des Parquet et produit un résumé. Le projet est maintenu par une petite équipe et commence à grossir.

1. Proposez une organisation en couches (modules) et la règle de dépendance à respecter. Précisez où placer Pydantic, les dataclasses de domaine, pandas et l'accès HTTP/fichier. (4 pts)
2. Proposez une stratégie de tests : deux tests unitaires, un test d'intégration et un test de sécurité. Précisez ce qui doit être simulé et pourquoi les tests doivent être déterministes. (5 pts)
3. Identifiez quatre risques de sécurité concrets dans ce contexte et donnez une contre-mesure pour chacun. (4 pts)
4. Rédigez les étapes essentielles d'un workflow CI (installation, qualité, tests, build) et expliquez deux pratiques qui rendent la CI reproductible et moins exposée. (4 pts)
5. Donnez deux métriques d'exploitation à surveiller, deux leviers de performance à mesurer avant d'optimiser, et deux points de la checklist de revue de code. Esquissez enfin un plan de rollback en trois étapes. (3 pts)

# Annexe A — Glossaire

## A.1 Projet Python et outillage

- **ADR** (*Architecture Decision Record*) : document court qui consigne une décision d'architecture, son contexte, les alternatives et ses conséquences.
- **CI/CD** : intégration continue (vérifications automatiques à chaque changement) et livraison/déploiement continus (construction et mise à disposition automatisées des artefacts).
- **Dépendance directe / transitive** : paquet déclaré par le projet / paquet requis par une dépendance.
- **Environnement virtuel** : interpréteur et paquets isolés par projet, généralement dans `.venv/`.
- **Entry point** : commande ou fonction exposée par un paquet, par exemple `[project.scripts] orders = "orders.cli:main"`.
- **Groupe de dépendances** : ensemble nommé de dépendances (par exemple `dev`, `test`, `docs`) géré par uv ou par un outil équivalent.
- **Lockfile** : fichier (`uv.lock`) qui fige les versions résolues et les hashes des dépendances pour des installations reproductibles.
- **PEP 517 / PEP 621** : standards de construction de paquets et de métadonnées de projet dans `pyproject.toml`.
- **Pre-commit** : outil qui exécute des contrôles rapides avant chaque commit.
- **`pyproject.toml`** : fichier déclaratif central d'un projet Python : métadonnées, dépendances, configuration des outils.
- **Ruff** : linter et formateur Python rapide, configurable dans `pyproject.toml`.
- **SemVer** : convention de version `MAJEUR.MINEUR.CORRECTIF` ; une rupture incompatible incrémente le majeur.
- **Sdist / wheel** : archive source / archive binaire installable d'un paquet Python.
- **Layout `src`** : organisation où le paquet vit sous `src/<paquet>/`, ce qui évite les imports accidentels depuis le répertoire courant.
- **uv** : gestionnaire de projets, environnements, dépendances et outils Python.
- **Workspace uv** : ensemble de paquets partageant un même lockfile et un même environnement.

## A.2 Typage et domaine

- **Annotation** : indication de type sur une variable, un paramètre ou un retour ; elle documente et alimente l'analyse statique, sans validation à l'exécution.
- **`Annotated`** : attache des métadonnées (contraintes, validateurs) à un type sans créer de classe.
- **Dataclass** : classe générée par `@dataclass` pour porter des données, avec `__init__`, `__repr__` et `__eq__` générés.
- **`frozen=True`** : interdit la réaffectation des attributs d'une dataclass ; ne rend pas immuables les objets mutables qu'elle contient.
- **Invariant** : propriété qui doit toujours être vraie pour qu'un objet soit valide (par exemple `quantity > 0`).
- **`kw_only=True`** : impose de construire la dataclass avec des arguments nommés.
- **`Literal`** : type restreint à un ensemble de valeurs constantes.
- **`NamedTuple`** : tuple immuable nommé, compatible avec le déballage et l'indexation.
- **`NewType`** : alias nominal léger pour distinguer des types de même représentation (par exemple `OrderId` et `CustomerId`).
- **`Optional[T]` / `T | None`** : valeur de type `T` ou absente (`None`).
- **`Protocol`** : contrat structurel ; une classe est compatible si elle possède les méthodes et attributs requis, sans héritage explicite.
- **`slots=True`** : supprime `__dict__` par instance pour réduire la mémoire et interdire les attributs dynamiques.
- **Typage statique** : vérification des types avant l'exécution par mypy, pyright ou un IDE.
- **`TypedDict`** : dictionnaire dont les clés et types de valeurs sont déclarés.
- **TypeVar** : variable de type rendant une fonction ou une classe générique.
- **`Union` / `A | B`** : valeur de l'un des types indiqués.

## A.3 Validation et Pydantic v2

- **Alias** : nom externe d'un champ (`orderId`) différent du nom Python (`order_id`).
- **Champ calculé (`computed_field`)** : propriété dérivée incluse dans la sérialisation et le schéma, non acceptée en entrée.
- **Coercition** : conversion implicite d'une valeur (`"12"` en `12`) lors de la validation ; désactivable avec le mode strict.
- **`ConfigDict`** : configuration d'un modèle Pydantic (`extra`, `frozen`, `strict`, `str_strip_whitespace`, etc.).
- **Frontière** : point où des données non fiables entrent dans le système (API, fichier, message, variable d'environnement).
- **JSON Schema** : description formelle d'un schéma JSON, générée par `model_json_schema()`.
- **`model_validate` / `model_validate_json`** : méthodes v2 pour valider un dictionnaire/objet ou une chaîne JSON.
- **`model_dump` / `model_dump_json`** : méthodes v2 de sérialisation en dictionnaire ou en JSON.
- **`RootModel`** : modèle dont la racine est un type simple ou une liste.
- **`SecretStr`** : type qui masque un secret dans `repr` et les logs ; la valeur réelle est obtenue explicitement.
- **`TypeAdapter`** : validation et sérialisation d'un type arbitraire sans créer de classe de modèle.
- **Union discriminée** : union de variantes sélectionnées par un champ `Literal` (`Field(discriminator="kind")`).
- **`ValidationError`** : exception Pydantic contenant une liste d'erreurs structurées (`loc`, `type`, `msg`, `input`).
- **Validateur de champ / de modèle** : méthodes `@field_validator` / `@model_validator` exécutées avant ou après validation.
- **Validation stricte** : refus des conversions implicites et des types inattendus.

## A.4 Données, ETL et stockage

- **Arrow** : format colonnaire en mémoire et ensemble de bibliothèques (PyArrow) utilisé par pandas, Polars et DuckDB.
- **Contrat de données** : spécification explicite des colonnes, types, plages, clés, nullabilité et règles de qualité entre producteur et consommateur.
- **Copie / vue (pandas)** : une copie est indépendante ; une vue partage les données et une modification peut produire un `SettingWithCopyWarning`.
- **DataFrame / Series** : tableau étiqueté à deux dimensions / colonne indexée à une dimension.
- **Dtype** : type d'une colonne ; `object` est un fourre-tout lent, tandis que `Int64`, `string`, `category` et `datetime64[ns, UTC]` sont typés.
- **DuckDB** : moteur SQL analytique embarqué, capable de lire directement des fichiers Parquet et CSV.
- **ELT / ETL** : extraction, transformation avant chargement / extraction, chargement puis transformation dans l'entrepôt.
- **Idempotence** : propriété d'un traitement dont la réexécution sur le même lot produit le même résultat sans doublon.
- **Jointure `many_to_one`** : plusieurs lignes de gauche correspondent à une seule ligne de droite ; `validate=` vérifie cette cardinalité.
- **Parquet** : format de fichier colonnaire typé et compressé, adapté à l'analytique et au stockage longue durée.
- **Partition** : division du stockage par clé (souvent `date=YYYY-MM-DD`), qui permet de filtrer et de remplacer des lots.
- **Polars** : bibliothèque de DataFrames avec expressions paresseuses et exécution multi-thread.
- **Quarantaine** : stockage des lignes rejetées avec leur motif, leur ligne d'origine et l'identifiant du lot.
- **Qualité des données** : ensemble des contrôles sur complétude, unicité, validité, cohérence, fraîcheur et volumes.
- **Predicate pushdown** : capacité d'un moteur à propager les filtres au stockage pour ne lire que les données utiles.

## A.5 Concurrence, sécurité et performance

- **Backpressure** : mécanisme qui ralentit un producteur ou limite la concurrence lorsque le consommateur est saturé.
- **Backoff exponentiel / jitter** : attente croissante entre les retries, avec un aléa pour éviter les tempêtes synchronisées.
- **Boucle d'événements** : ordonnanceur d'`asyncio` qui exécute les coroutines prêtes et reprend après chaque `await`.
- **Concurrence / parallélisme** : plusieurs opérations en cours dans la même période / plusieurs opérations exécutées simultanément sur des cœurs différents.
- **Coroutine** : fonction `async def` qui peut être suspendue à un `await`.
- **GIL** (*Global Interpreter Lock*) : verrou de l'interpréteur CPython qui empêche l'exécution parallèle du bytecode Python dans plusieurs threads.
- **I/O-bound / CPU-bound** : charge dominée par les attentes d'entrée-sortie / par le calcul processeur.
- **Injection** : interprétation malveillante de données dans une requête SQL, une commande shell ou un template.
- **Path traversal** : sortie d'un répertoire autorisé via `../` ou un chemin absolu.
- **Retry** : nouvelle tentative d'une opération après une erreur transitoire, avec limite et backoff.
- **SBOM** : inventaire des composants logiciels et de leurs versions, utilisé pour la gestion des vulnérabilités.
- **Sémaphore** : compteur limitant le nombre d'opérations concurrentes.
- **Supply chain** : ensemble des dépendances, outils de build, actions CI et artefacts qui entrent dans le produit.
- **Timeout** : durée maximale accordée à une opération avant son abandon ou son annulation.
- **Désérialisation dangereuse** : chargement de données (`pickle`, YAML non sûr) pouvant exécuter du code arbitraire.
- **Profilage** : mesure des fonctions consommatrices de CPU (`cProfile`), de mémoire (`tracemalloc`, `memray`) ou de latence.
- **Benchmark** : mesure comparative reproductible d'une performance avant et après optimisation.
- **Cache** : stockage de résultats calculés ; doit définir une clé complète, une durée de vie et une stratégie d'invalidation.
- **Dette technique** : raccourci ou conception sous-optimale qui augmente le coût futur de modification ou le risque, à nommer et prioriser.

# Annexe B — Checklists et modèles

## B.1 Nouveau projet Python

- [ ] Python cible et version minimale définis dans `pyproject.toml` (`requires-python`) et `.python-version`.
- [ ] Projet initialisé avec `uv init --app` ou `uv init --lib`, layout `src` pour une bibliothèque ou une CLI publiable.
- [ ] `.gitignore` exclut `.venv/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `dist/`, `.env`.
- [ ] `uv.lock` versionné ; les dépendances sont ajoutées avec `uv add` et `uv add --dev`, pas à la main.
- [ ] `pyproject.toml` configure ruff, mypy/pyright, pytest et la couverture.
- [ ] Entry point déclaré dans `[project.scripts]` et testé via `uv run <commande>`.
- [ ] README avec installation, commandes, configuration, format d'entrée/sortie et procédure de rollback.
- [ ] Tests minimaux et CI qui exécute `uv sync --frozen`, lint, typage et tests.
- [ ] Aucun secret, token ou fichier `.env` réel dans le dépôt.
- [ ] `uv build` produit une wheel testée dans un environnement neuf.

## B.2 Modèle `pyproject.toml`

```toml
[project]
name = "orders"
version = "0.1.0"
description = "CLI d'ingestion de commandes"
requires-python = ">=3.11"
dependencies = ["pydantic>=2.7,<3", "pandas>=2.2,<3", "pyarrow>=15"]

[project.scripts]
orders = "orders.cli:main"

[dependency-groups]
dev = ["pytest>=8", "pytest-cov>=5", "ruff>=0.6", "mypy>=1.10"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF", "S"]

[tool.mypy]
python_version = "3.11"
strict = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q --strict-markers"
markers = ["integration: tests lents ou dependants de l'environnement"]

[tool.coverage.run]
branch = true
source = ["orders"]
```

Adaptez les versions à votre environnement et vérifiez les licences et la maintenance des dépendances ajoutées. Le bloc `[dependency-groups]` est compris par uv ; les outils plus anciens peuvent utiliser `[project.optional-dependencies]` ou un extra `dev`.

## B.3 Modèle de README de projet

```text
# orders

## Rôle
Ingère des commandes JSONL, valide les données, écrit des fichiers Parquet et produit un résumé.

## Installation
Prérequis : uv >= 0.7 et Python >= 3.11.
  uv sync --frozen
  uv run orders --help

## Utilisation
  uv run orders ingest data/orders.jsonl --output out/orders.parquet

## Configuration
| Variable | Défaut | Rôle |
|---|---|---|
| ORDERS_LOG_LEVEL | INFO | Niveau de journalisation |
| ORDERS_MAX_REJECT_RATE | 0.1 | Seuil d'échec du lot |
| ORDERS_API_TOKEN | — | Secret, fourni par le gestionnaire de secrets |

## Format d'entrée
Décrire les champs obligatoires, les types, les alias et les règles de validation.

## Sortie et codes de sortie
0 succès ; 1 erreur applicative ; 2 erreur d'usage.

## Exploitation
Métriques surveillées, logs, runbook d'incident, procédure de rollback et contact propriétaire.

## Développement
  uv run ruff check .
  uv run mypy src tests
  uv run pytest
```

## B.4 Revue de code

- [ ] La PR a un objectif unique et une description du comportement attendu.
- [ ] Le diff est lisible ; les fichiers générés ou de configuration sont isolés si nécessaire.
- [ ] Les frontières valident les entrées non fiables ; le domaine ne dépend pas de l'infrastructure.
- [ ] Les erreurs sont typées, contextualisées et ne masquent pas les causes.
- [ ] Les cas nominaux, limites et d'échec sont testés ; les tests sont déterministes.
- [ ] Les types sont suffisamment précis ; les `Any`, `cast` et `# type: ignore` sont justifiés.
- [ ] La sécurité est vérifiée : secrets, injection, chemins, désérialisation, permissions, dépendances.
- [ ] La performance est raisonnable et mesurée si une optimisation est revendiquée.
- [ ] Les logs, métriques, la configuration et le runbook sont mis à jour.
- [ ] Les remarques bloquantes sont distinguées des suggestions ; le ton est respectueux.

## B.5 Sécurité et supply chain

- [ ] Aucun secret dans le code, les tests, les logs, l'historique Git ou les arguments visibles.
- [ ] Entrées validées par un modèle strict ; sorties encodées selon le contexte (SQL, shell, HTML, JSON).
- [ ] Requêtes SQL paramétrées ; sous-processus avec liste d'arguments et `shell=False`.
- [ ] Chemins résolus et vérifiés sous une racine autorisée ; archives contrôlées contre le zip slip.
- [ ] `yaml.safe_load` et `json.loads` ; `pickle` interdit sur les données non fiables ; pas d'`eval`/`exec`.
- [ ] TLS vérifié ; URLs sortantes filtrées contre la SSRF ; timeouts sur tous les clients.
- [ ] Dépendances verrouillées, index de confiance, audit (`pip-audit`) et revue des nouvelles dépendances.
- [ ] `uv sync --frozen` en CI ; actions tierces épinglées par SHA ; permissions CI minimales.
- [ ] SBOM généré et archivé pour les artefacts publiés.
- [ ] Rotation des secrets documentée et testée ; journaux sans données personnelles ni secrets.

## B.6 Pipeline de données

- [ ] Schéma explicite par table : types, unités (centimes, UTC), nullabilité, clés et plages.
- [ ] Validation par ligne avec rejets isolés et motif ; seuil de rejet configurable.
- [ ] Doublons traités par clé métier et règle de priorité documentée.
- [ ] Jointures validées (`validate=`) et volumes comparés avant/après.
- [ ] Écriture atomique (temporaire puis renommage) et partitions idempotentes.
- [ ] Contrôles de qualité : volumes, unicité, fraîcheur, cohérence des agrégats, schéma.
- [ ] Rejets et métriques conservés pour audit ; alerte si le lot est anormal.
- [ ] Test de relance sur le même lot : aucun doublon, résultat identique.
- [ ] Politique de rétention et de sauvegarde des données brutes définie.

## B.7 Modèle de contrat de données

```yaml
dataset: orders
version: "1.0"
owner: equipe-data
freshness: "quotidienne avant 06:00 UTC"
primary_key: [order_id]
columns:
  order_id:
    type: string
    nullable: false
    unique: true
  region:
    type: string
    nullable: false
    allowed: [EU, US, APAC]
  amount_cents:
    type: integer
    nullable: false
    min: 0
  currency:
    type: string
    nullable: false
    allowed: [EUR, USD]
  ordered_at:
    type: timestamp
    nullable: false
    timezone: UTC
quality:
  max_reject_rate: 0.05
  row_count_min: 1000
```

## B.8 Modèle d'ADR

```text
# ADR-0003 — Choisir Pydantic pour les frontières et dataclasses pour le domaine

Statut : accepté
Date : 2026-12-24
Décideurs : équipe orders

## Contexte
Les événements JSON viennent de partenaires et le domaine doit rester testable sans dépendance externe.

## Décision
Les entrées/sorties et la configuration passent par Pydantic v2 ; le domaine utilise des dataclasses gelées.

## Alternatives envisagées
1. Pydantic partout : plus simple, mais le domaine dépend du cadre de validation.
2. Dataclasses partout : léger, mais parsing et messages d'erreur à réécrire.

## Conséquences
Positives : frontières robustes, domaine léger et rapide.
Négatives : conversion explicite entre les deux couches ; former les développeurs à Pydantic v2.
```

## B.9 Mise en production et rollback

- [ ] Artefact construit une fois en CI, versionné et promu entre environnements.
- [ ] Configuration injectée par l'environnement ; démarrage en échec rapide si elle est invalide.
- [ ] Migration de schéma rétrocompatible, testée sur une copie, avec sauvegarde vérifiée.
- [ ] Healthchecks et graceful shutdown ; timeouts et limites de ressources définis.
- [ ] Logs structurés, métriques et alertes sur les symptômes ; runbook à jour et testé.
- [ ] Critères de succès mesurables avant la bascule (volumes, erreurs, latence, fraîcheur).
- [ ] Plan de rollback écrit : déclencheur, commande ou procédure, vérification, responsable.
- [ ] Période d'observation couvrant au moins un cycle métier complet avant suppression de l'ancien système.
- [ ] Communication aux utilisateurs et aux équipes support préparée.

## B.10 Checklist CI

- [ ] Déclenchement sur `push` et `pull_request`, permissions minimales (`contents: read`).
- [ ] Actions tierces épinglées par SHA ; secrets absents des jobs de PR non fiables.
- [ ] Installation avec `uv sync --frozen --all-groups` ; cache activé sans masquer un lock périmé.
- [ ] `ruff check`, `ruff format --check`, `mypy`/`pyright`, `pytest` avec couverture.
- [ ] Matrice Python alignée sur `requires-python` et les versions supportées.
- [ ] Tests d'intégration séparés ou marqués, avec services éphémères si nécessaire.
- [ ] Build (`uv build`) et installation de la wheel dans un environnement neuf.
- [ ] Publication uniquement sur tag protégé ou environnement approuvé ; SBOM et artefacts conservés.

# Annexe C — Bibliographie et sources primaires

Les sources ci-dessous sont les documentations officielles et ouvrages de référence à privilégier. Les versions, les API et les bonnes pratiques évoluent : vérifiez toujours la documentation de la version utilisée par votre projet.

## C.1 Langage Python et typage

- Python, documentation officielle : <https://docs.python.org/3/>
- Python, *The Python Tutorial* : <https://docs.python.org/3/tutorial/>
- PEP 8, *Style Guide for Python Code* : <https://peps.python.org/pep-0008/>
- PEP 257, *Docstring Conventions* : <https://peps.python.org/pep-0257/>
- PEP 484, *Type Hints* : <https://peps.python.org/pep-0484/>
- PEP 544, *Protocols: Structural subtyping* : <https://peps.python.org/pep-0544/>
- PEP 557, *Data Classes* : <https://peps.python.org/pep-0557/>
- PEP 604, *Allow writing union types as X | Y* : <https://peps.python.org/pep-0604/>
- PEP 612, *Parameter Specification Variables* : <https://peps.python.org/pep-0612/>
- Python, *Typing specification* : <https://typing.readthedocs.io/en/latest/spec/>
- Luciano Ramalho, *Fluent Python* (2e édition, O'Reilly)
- Brett Slatkin, *Effective Python* (3e édition, Addison-Wesley)

## C.2 Packaging, uv et reproductibilité

- uv, documentation officielle : <https://docs.astral.sh/uv/>
- uv, *Working on projects* et *Locking* : <https://docs.astral.sh/uv/concepts/projects/>
- Python Packaging Authority, guide utilisateur : <https://packaging.python.org/en/latest/>
- PEP 517, *A build-system independent format for source trees* : <https://peps.python.org/pep-0517/>
- PEP 621, *Storing project metadata in pyproject.toml* : <https://peps.python.org/pep-0621/>
- PEP 723, *Inline script metadata* : <https://peps.python.org/pep-0723/>
- Semantic Versioning : <https://semver.org/>
- Keep a Changelog : <https://keepachangelog.com/>

## C.3 Pydantic et configuration

- Pydantic, documentation v2 : <https://docs.pydantic.dev/latest/>
- Pydantic, *Migration guide* v1 vers v2 : <https://docs.pydantic.dev/latest/migration/>
- Pydantic, *Validators* : <https://docs.pydantic.dev/latest/concepts/validators/>
- Pydantic, *Unions* et *Discriminated unions* : <https://docs.pydantic.dev/latest/concepts/unions/>
- Pydantic, *Serialization* et *JSON Schema* : <https://docs.pydantic.dev/latest/concepts/serialization/>
- pydantic-settings, documentation : <https://docs.pydantic.dev/latest/concepts/pydantic_settings/>
- JSON Schema : <https://json-schema.org/>

## C.4 Données, formats et qualité

- pandas, documentation : <https://pandas.pydata.org/docs/>
- pandas, *User Guide* : <https://pandas.pydata.org/docs/user_guide/index.html>
- Polars, documentation : <https://docs.pola.rs/>
- DuckDB, documentation : <https://duckdb.org/docs/>
- Apache Arrow, documentation Python : <https://arrow.apache.org/docs/python/>
- Apache Parquet, documentation : <https://parquet.apache.org/docs/>
- Great Expectations, documentation qualité des données : <https://docs.greatexpectations.io/>
- Open Data Contract Standard : <https://bitol-io.github.io/open-data-contract-standard/>

## C.5 Tests, qualité et CI/CD

- pytest, documentation : <https://docs.pytest.org/en/stable/>
- Python, `unittest` : <https://docs.python.org/3/library/unittest.html>
- Python, `unittest.mock` : <https://docs.python.org/3/library/unittest.mock.html>
- Ruff, documentation : <https://docs.astral.sh/ruff/>
- mypy, documentation : <https://mypy.readthedocs.io/en/stable/>
- Pyright, documentation : <https://microsoft.github.io/pyright/>
- Coverage.py : <https://coverage.readthedocs.io/>
- Hypothesis, tests basés sur les propriétés : <https://hypothesis.readthedocs.io/>
- pre-commit : <https://pre-commit.com/>
- GitHub Actions, documentation : <https://docs.github.com/en/actions>
- `astral-sh/setup-uv` : <https://github.com/astral-sh/setup-uv>
- Renovate, documentation : <https://docs.renovatebot.com/>

## C.6 Concurrence et réseau

- Python, `asyncio` : <https://docs.python.org/3/library/asyncio.html>
- Python, `concurrent.futures` : <https://docs.python.org/3/library/concurrent.futures.html>
- Python, `threading` : <https://docs.python.org/3/library/threading.html>
- Python, `multiprocessing` : <https://docs.python.org/3/library/multiprocessing.html>
- HTTPX, client HTTP sync/async : <https://www.python-httpx.org/>
- RFC 9110, *HTTP Semantics* : <https://www.rfc-editor.org/rfc/rfc9110>

## C.7 Sécurité et supply chain

- OWASP, *Top 10* : <https://owasp.org/www-project-top-ten/>
- OWASP, *Cheat Sheet Series* : <https://cheatsheetseries.owasp.org/>
- OWASP, *Injection Prevention* : <https://cheatsheetseries.owasp.org/cheatsheets/Injection_Prevention_Cheat_Sheet.html>
- OWASP, *OS Command Injection Defense* : <https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html>
- OWASP, *Deserialization* : <https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html>
- OWASP, *Secrets Management* : <https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html>
- OWASP, *Server Side Request Forgery Prevention* : <https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html>
- Python, *Security considerations* : <https://docs.python.org/3/library/security_warnings.html>
- PyPA, `pip-audit` : <https://pypi.org/project/pip-audit/>
- SLSA, cadre de sécurité de la chaîne d'approvisionnement : <https://slsa.dev/>
- CycloneDX, format SBOM : <https://cyclonedx.org/>
- SPDX, standard SBOM et licences : <https://spdx.dev/>
- ANSSI, guides d'hygiène numérique : <https://www.ssi.gouv.fr/guide/>

## C.8 Performance, architecture et exploitation

- Python, `cProfile` et `pstats` : <https://docs.python.org/3/library/profile.html>
- Python, `timeit` : <https://docs.python.org/3/library/timeit.html>
- Python, `tracemalloc` : <https://docs.python.org/3/library/tracemalloc.html>
- Memray, profileur mémoire : <https://github.com/bloomberg/memray>
- py-spy, profileur d'échantillonnage : <https://github.com/benfred/py-spy>
- The Twelve-Factor App : <https://12factor.net/>
- Google, *Site Reliability Engineering* : <https://sre.google/sre-book/table-of-contents/>
- Google, *The Site Reliability Workbook* : <https://sre.google/workbook/table-of-contents/>
- Michael Nygard, *Release It!* (2e édition, Pragmatic Bookshelf)

# Annexe D — Aide-mémoire commandes, code et configuration

## D.1 uv au quotidien

```bash
# Créer un projet application ou une bibliothèque
uv init --app --python 3.12 orders
uv init --lib --python 3.12 orders-lib

# Gérer les dépendances et le lockfile
uv add "pydantic>=2.7,<3" pandas pyarrow pydantic-settings
uv add --dev pytest pytest-cov ruff mypy pre-commit
uv remove pandas
uv lock
uv lock --check
uv sync
uv sync --frozen --all-groups
uv tree

# Exécuter et construire
uv run orders ingest data/orders.jsonl
uv run pytest -q
uv run ruff check .
uv run ruff format .
uv run mypy src tests
uv build
uv pip install dist/orders-0.1.0-py3-none-any.whl

# Environnement et outils ponctuels
uv venv --python 3.12
uv python install 3.12
uvx ruff check .
uvx pip-audit
```

`uv run` synchronise l'environnement avant d'exécuter ; en CI, préférez `uv sync --frozen` puis `uv run --no-sync` si vous voulez garantir qu'aucune résolution n'a lieu. Ne versionnez jamais `.venv/` ; versionnez `pyproject.toml` et `uv.lock`.

## D.2 Configuration des outils

```toml
[project]
name = "orders"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["pydantic>=2.7,<3", "pydantic-settings>=2", "pandas>=2.2,<3", "pyarrow>=15"]

[project.scripts]
orders = "orders.cli:main"

[dependency-groups]
dev = ["pytest>=8", "pytest-cov>=5", "ruff>=0.6", "mypy>=1.10", "pre-commit>=3"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF", "S"]

[tool.mypy]
python_version = "3.11"
strict = true
warn_unused_ignores = true
warn_redundant_casts = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q --strict-markers"
markers = ["integration: tests lents ou dependants de l'environnement"]
```

## D.3 Typage, domaine et Pydantic

```python
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Protocol


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderLine:
    sku: str
    quantity: int = field(default=1)
    unit_price_cents: int = 0

    def __post_init__(self) -> None:
        if not self.sku:
            raise ValueError("sku obligatoire")
        if self.quantity <= 0:
            raise ValueError("quantite doit etre positive")
        if self.unit_price_cents < 0:
            raise ValueError("prix negatif")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents

    def with_quantity(self, quantity: int) -> OrderLine:
        return replace(self, quantity=quantity)


class OrderRepository(Protocol):
    def save(self, line: OrderLine) -> None: ...
    def get(self, sku: str) -> OrderLine | None: ...
```

```python
from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    computed_field,
    field_validator,
    model_validator,
)


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1)
    quantity: int = Field(gt=0, le=100)
    unit_price_cents: int = Field(ge=0)

    @computed_field
    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


class OrderCreated(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True)

    event_id: str = Field(alias="eventId", min_length=1)
    order_id: str = Field(alias="orderId", min_length=1)
    currency: Literal["EUR", "USD"]
    items: list[LineItem] = Field(min_length=1)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_total(self) -> "OrderCreated":
        total = sum(item.total_cents for item in self.items)
        if total > 10_000_000:
            raise ValueError("montant trop eleve")
        return self


class Payment(BaseModel):
    kind: Literal["payment"]
    amount_cents: int = Field(gt=0)


class Refund(BaseModel):
    kind: Literal["refund"]
    amount_cents: int = Field(gt=0)


Event = Annotated[Union[Payment, Refund], Field(discriminator="kind")]
adapter = TypeAdapter(Event)
```

```python
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    database_url: str
    api_token: SecretStr
    log_level: str = "INFO"
    max_batch_size: int = 500
```

```python
from pydantic import BaseModel, Field, ValidationError


class OrderCreated(BaseModel):
    order_id: str = Field(min_length=1)
    amount_cents: int = Field(gt=0)


raw_json = '{"order_id": "", "amount_cents": -5}'
try:
    model = OrderCreated.model_validate_json(raw_json)
except ValidationError as exc:
    for error in exc.errors():
        print(error["loc"], error["type"], error["msg"])
```

## D.4 pandas et Parquet

```python
from io import StringIO
from pathlib import Path
import tempfile

import pandas as pd

raw_csv = """order_id,customer_id,region,quantity,unit_price_cents,ordered_at
o1,c1,eu,2,1290,2026-12-01
o2,c2,us,1,9900,2026-12-02
"""
customers = pd.DataFrame({"customer_id": ["c1", "c2"], "segment": ["fidele", "nouveau"]})

df = pd.read_csv(
    StringIO(raw_csv),
    dtype={"order_id": "string", "quantity": "Int64"},
    parse_dates=["ordered_at"],
    encoding="utf-8",
)
df = df.assign(
    revenue_cents=df["quantity"] * df["unit_price_cents"],
    region=df["region"].str.upper(),
)
summary = (
    df.groupby("region", as_index=False)
    .agg(orders=("order_id", "nunique"), revenue_cents=("revenue_cents", "sum"))
    .sort_values("revenue_cents", ascending=False)
)
enriched = df.merge(
    customers[["customer_id", "segment"]],
    on="customer_id",
    how="left",
    validate="many_to_one",
)

with tempfile.TemporaryDirectory() as tmp_dir:
    out = Path(tmp_dir)
    target = out / "orders.parquet"
    df.to_parquet(target, index=False, engine="pyarrow", compression="zstd")
    reloaded = pd.read_parquet(target, engine="pyarrow", columns=["order_id", "region"])

    # Écriture atomique simple
    tmp = out / "orders.tmp.parquet"
    df.to_parquet(tmp, index=False, engine="pyarrow")
    tmp.replace(target)

print(f"lignes={len(summary)} enrichies={len(enriched)} relues={len(reloaded)}")
```

Pour les gros volumes : `usecols`, `chunksize`, filtrage précoce, `scan_parquet` avec Polars, SQL avec DuckDB. Vérifiez les types avant écriture (`df.dtypes`) et n'utilisez pas `iterrows()` dans un chemin chaud.

## D.5 asyncio, threads, processus

```python
import asyncio


async def fetch(item_id: str, semaphore: asyncio.Semaphore) -> str:
    async with semaphore:
        try:
            await asyncio.sleep(0.01)
            return f"ok:{item_id}"
        except asyncio.CancelledError:
            raise
        finally:
            pass


async def main() -> list[str]:
    semaphore = asyncio.Semaphore(10)
    tasks = [fetch(str(i), semaphore) for i in range(20)]
    return list(await asyncio.gather(*tasks))


print(len(asyncio.run(main())))
```

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def cpu_task(value: int) -> int:
    return value * value


async def run_blocking() -> int:
    return await asyncio.to_thread(cpu_task, 21)


with ThreadPoolExecutor(max_workers=4) as pool:
    thread_results = list(pool.map(cpu_task, range(8)))

with ProcessPoolExecutor(max_workers=2) as pool:
    process_results = list(pool.map(cpu_task, range(8)))

print(len(thread_results), len(process_results), asyncio.run(run_blocking()))
```

Règles : timeouts sur chaque appel, `Semaphore` pour borner la concurrence, backoff avec jitter et nombre borné de retries, pas de `time.sleep`/`requests` dans une coroutine.

## D.6 Tests et mocks

```python
from unittest.mock import Mock, patch


def test_notification() -> None:
    notifier = Mock()
    finalize_order("cmd-1", 5400, notifier)
    notifier.assert_called_once_with("cmd-1", 5400)


def test_horloge(monkeypatch) -> None:
    monkeypatch.setenv("APP_LOG_LEVEL", "DEBUG")
    settings = Settings()
    assert settings.log_level == "DEBUG"


def test_client_externe() -> None:
    with patch("orders.adapters.http.requests.post") as post:
        post.return_value.status_code = 201
        assert send_order({"order_id": "o1"}) == "ok"
        post.assert_called_once()
```

En pytest, utilisez `tmp_path` pour les fichiers, `monkeypatch` pour l'environnement, `capsys` pour stdout/stderr, `@pytest.mark.parametrize` pour les cas limites et `@pytest.mark.integration` pour les tests lents.

## D.7 CI et pre-commit

```yaml
# .github/workflows/ci.yml
name: ci
on: [push, pull_request]
permissions:
  contents: read

jobs:
  quality:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python: ["3.10", "3.12", "3.13"]
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true
      - run: uv python install ${{ matrix.python }}
      - run: uv sync --frozen --all-groups
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy src tests
      - run: uv run pytest --cov=orders --cov-report=term-missing
```

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.9
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.11.2
    hooks:
      - id: mypy
        additional_dependencies: [pydantic, pydantic-settings]
```

Épinglez les actions et les hooks par version ou SHA, limitez les permissions et n'exposez jamais de secrets aux PR de forks.

## D.8 Sécurité, audit et profilage

```bash
# Commandes sûres : arguments séparés, pas de shell
python -c "import subprocess, sys; subprocess.run([sys.executable, '-c', 'print(1)'], check=True)"
uv run python -c "import yaml; print(yaml.safe_load('a: 1'))"

# Audit et inventaire des dépendances
uv lock --check
uvx pip-audit
uvx cyclonedx-py environment --output sbom.json

# Profilage CPU et mémoire
uv run python -m cProfile -s cumulative -m orders ingest data/orders.jsonl
uv run python -m timeit -n 1000 -r 5 "sum(range(1000))"
uv run python -X tracemalloc=5 -m orders ingest data/orders.jsonl
uvx py-spy top -- python -m orders ingest data/orders.jsonl
uvx memray run -o orders.bin -m orders ingest data/orders.jsonl
uvx memray flamegraph orders.bin
```

```python
from pathlib import Path


def safe_join(base: Path, user_path: str) -> Path:
    root = base.resolve()
    candidate = (root / user_path).resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("chemin hors de la racine")
    return candidate
```

```python
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-c", "print('ok')"],
    capture_output=True,
    text=True,
    timeout=5,
    check=False,
)
print(result.returncode, result.stdout.strip())
```

# Annexe E — Corrigés des TP, ateliers et examen

Les corrigés donnent les résultats attendus et les points clés d'analyse.
- Pour les exercices ouverts, plusieurs réponses sont acceptables si elles sont justifiées, cohérentes avec les définitions et mesurables.
- Les scripts des modules 1 à 10 sont exécutables avec Python 3.10 et les dépendances indiquées dans le cours.


## E.1 TP 1 — Projet uv et CLI minimale

**Résultats du script** :

```text
{"title": "relire le code", "priority": 1, "done": false}
{"title": "ecrire les tests", "priority": 3, "done": false}
```

**Points clés** :

1. `uv init --app --python 3.12 task-cli` crée le projet, `pyproject.toml`, `.python-version` et un module d'exemple.
    - `uv add --dev ruff pyright pytest` met à jour `pyproject.toml`, `uv.lock` et l'environnement.

2. `[project.scripts] task-cli = "task_cli.cli:main"` expose la commande :
    - `uv run task-cli ...` exécute le paquet installé en mode éditable.
    - `.venv/` ne doit pas être versionné
    - `uv.lock` doit l'être.

3. `Task` est une dataclass gelée et à slots : immuable, sans `__dict__`, sérialisable avec `asdict`.
    - `argparse` valide les choix de priorité et fournit une aide.

4. La démo par défaut permet d'exécuter le bloc sans arguments :
    - Dans un vrai CLI, `main()` lit `sys.argv[1:]` et ne contient pas de valeur par défaut de démonstration.

5. Vérifications : `uv lock --check` retourne 0, `uv run ruff check .` et `uv run pyright` ne signalent rien, et la wheel produite par `uv build` s'installe dans un environnement neuf.


## E.2 TP 2 — Contrats typés et protocoles

**Résultats** :

```text
total=2730
par_statut={'pending': 450, 'paid': 2280, 'cancelled': 0}
erreur_attendue=amount_cents doit être positif
```

**Analyse attendue** :

1. Le total vaut `1290 + 450 + 990 = 2730` centimes.
    - Les montants par statut sont `pending = 450`, `paid = 1290 + 990 = 2280`, `cancelled = 0`.
    - `parse_order` rejette un `amount_cents <= 0` en levant une erreur explicite.

2. `apply_discount(order, percent)` vérifie `0 <= percent <= 100`, calcule le nouveau total avec un arrondi documenté et retourne `replace(order, amount_cents=...)`
    - L'original reste inchangé.

3. `FileRepository` n'hérite pas de `MemoryRepository` : il implémente `save` et `get` avec les bonnes signatures.
    - Le typage structurel de `Protocol` fait qu'il est accepté partout où `Repository[Order]` est attendu.
    - On peut tester la logique avec un faux dépôt en mémoire sans toucher au disque.

4. Retourner un `TypedDict` ou une dataclass `ParseError` oblige l'appelant à traiter explicitement le cas d'erreur :
    - C'est adapté au traitement par lot où l'on veut accumuler les erreurs.
    - Lever une exception est plus direct pour une CLI qui doit échouer vite.
    - Les deux compromis doivent être testés
    - Ne jamais retourner `None` sans documenter.

5. Les trois tests couvrent le cas nominal, le montant négatif et le statut inconnu.
    - Le typeur vérifie la cohérence des annotations et des protocoles
    - Les tests vérifient les invariants à l'exécution, les messages et le comportement de parsing.


## E.3 TP 3 — Domaine commande et lignes de commande

**Résultats** :

```text
total=6000 lignes=3
total_remise=5400 coupon=pct-10
origine_inchangee=True
erreur_attendue=quantite doit etre positive
```

**Analyse attendue** :

1. `with_discount` construit une nouvelle commande avec `replace` :
    - `order` reste inchangée car `frozen=True` interdit toute réaffectation et la méthode ne mute pas la liste.
    - `coupon` change uniquement sur la nouvelle instance.
    - Pour une vraie immutabilité profonde, `lines` est un `tuple`, pas une `list`.

2. `add_line(line)` vérifie qu'aucune ligne ne porte déjà le même `sku`, puis retourne `replace(self, lines=self.lines + (line,))` :
    - Elle lève une erreur métier si le SKU est dupliqué.

3. `quantity_total` est une propriété calculée (`sum(line.quantity for line in self.lines)`) :
    - `summary()` formate les informations utiles sans exposer la structure interne brute.

4. Un objet `Discount(kind: Literal["percent", "fixed"], value: int)` valide ses invariants dans `__post_init__` (`0 <= percent <= 100`, `fixed >= 0`).
    - La remise s'applique au total ou par ligne selon une règle documentée
    - Les arrondis doivent être testés sur des cas limites (0 %, 100 %, montant impair).

5. `Order` ne doit pas devenir un modèle Pydantic par défaut.
    - Pour l'API, créez un modèle de réponse explicite (ou une fonction `to_response`) qui expose les champs publics, arrondit les montants et versionne le schéma
    - Ne sérialisez pas directement les champs internes.


## E.4 TP 4 — Valider des événements JSON

**Résultats** :

```text
commande=cmd-1042 devise=EUR total=3030
erreurs=3 locs=['currency', 'items.0.extra', 'items.0.quantity']
evenements=PaymentEvent,RefundEvent
json_schema_champs=4
```

**Analyse attendue** :

1. `" eur "` est normalisé par le validateur `mode="before"` (`strip().upper()`), avant la validation `Literal`.
    - Sans ce validateur, `" eur "` échouerait car `Literal` est sensible à la casse et aux espaces.

2. Ajoutez `pattern=r"^[A-Z0-9-]+$"` sur `sku` et `coupon: str | None = Field(default=None, max_length=32)`.
    - Le JSON Schema contient la contrainte `pattern`, `maxLength` et le champ optionnel
    - Vérifiez-le avec `model_json_schema()`.

3. Utilisez `event_id: str = Field(alias="eventId")` et `order_id: str = Field(alias="orderId")`, avec `populate_by_name=True` pour accepter aussi les noms Python en entrée.
    - En sortie, `model_dump()` utilise `order_id` par défaut
    - `by_alias=True` produirait `orderId`.
    - Le nom de sortie se choisit explicitement avec `serialization_alias`.

4. `CancelledEvent` possède `kind: Literal["cancelled"]` et `reason: str` obligatoire.
    - Un `kind` inconnu lève une `ValidationError` de type `union_tag_not_found`/`union_tag_invalid` avec un `loc` pointant le champ discriminant et la liste des tags attendus.

5. `parse_orders` parcourt les lignes, ignore les lignes vides, appelle `model_validate_json`, collecte les modèles valides et, pour chaque `ValidationError`, ajoute un rapport `{ligne, erreurs}` sans interrompre le lot.
    - Les erreurs JSON mal formées sont aussi des `ValidationError` (`json_invalid`).


## E.5 TP 5 — ETL pandas, validation et Parquet

**Résultats** :

```text
lignes=3 invalides=2 rejets=[(5, 'quantity'), (6, 'currency')]
total_eur_cents=15828
par_region=EU:11688,US:4140
parquet_ok=True
```

**Analyse attendue** :

1. `o4` est rejetée car `quantity = 0` viole `gt=0` :
    - `o5` est rejetée car `currency = "GBP"` n'appartient pas à `{"EUR", "USD"}`.
    - Les lignes 5 et 6 correspondent au numéro de ligne du CSV en comptant l'en-tête.

2. Calcul : `o1 = 2 × 1290 = 2580` centimes EUR :
    - `o2 = 9900 × 0,92 = 9108`
    - `o3 = 4500 × 0,92 = 4140`
    - Total `= 15828`.
    - Par région : `EU = 2580 + 9108 = 11688`, `US = 4140`.
    - Aucune ligne valide pour `APAC`.

3. Écrivez un CSV de quarantaine avec les colonnes `ligne`, `order_id`, `champ`, `motif`.
    - Pour un rapport complet, parcourez `exc.errors()` au lieu de ne prendre que la première erreur
    - Conservez l'identifiant du lot pour l'audit.

4. `ordered_month` s'obtient avec `df["ordered_at"].dt.strftime("%Y-%m")`.
    - Pour les doublons, deux politiques sont possibles : échouer explicitement (plus sûr pour les paiements) ou dédupliquer après tri selon une règle documentée (par exemple garder l'événement le plus récent).
    - Testez les deux cas.

5. Un taux de rejet de 2/5 = 40 % doit faire échouer le pipeline si le seuil est 10 %.
    - En production, un seuil unique n'a pas de sens : pour des données financières, un rejet inattendu peut être critique
    - Pour une source bruitée, on tolère un seuil et on alerte sur la dérive.
    - Configurez le seuil par source et testez-le.


## E.6 TP 6 — Suite de tests, qualité et CI

**Résultat** :

```text
ok=True tests=6 echecs=0
```

**Analyse attendue** :

1. Regrouper des assertions dans un même test garde le contexte et réduit le coût de mise en place :
    - `subTest` exécute chaque cas séparément, continue après un échec et affiche le cas fautif, ce qui est utile pour les boucles de paramètres.

2. Un total négatif doit lever `InvalidOrderError` :
    - Un grand entier est accepté par Python, mais si la valeur dépasse `int64` elle ne survivra pas à un stockage Parquet sans type adapté.
    - Un pourcentage flottant `10.0` passe la comparaison `0 <= percent <= 100` et produit un résultat flottant avec `//`
    - Il faut refuser les non-entiers (`isinstance(percent, int) and not isinstance(percent, bool)`) ou utiliser `Decimal` avec une règle d'arrondi explicite.

3. `pytest.mark.parametrize` donne des identifiants de cas lisibles, des rapports par ligne et des fixtures injectées :
    - `unittest` fournit des classes, `subTest` et une bibliothèque standard.
    - Le comportement doit rester identique
    - Ne mélangez pas les styles sans raison.

4. Le test d'intégration écrit un JSONL temporaire, appelle `main(["ingest", str(path)])`, capture `stdout`/`stderr` et vérifie le code de sortie et le résumé
    - Ajoutez le cas fichier absent et le cas fichier vide.
    - Utilisez un répertoire temporaire et nettoyez-le automatiquement.

5. Un seuil raisonnable est 80 % de couverture globale avec branches, et un seuil plus élevé (90 % ou plus) sur le domaine et la validation.
    - Pour une équipe de 5 personnes : CI sur chaque PR avec lint, typage et tests rapides
    - Tests d'intégration et build en nightly ou sur `main`
    - Publication sur tag protégé.
    - Gardez hors de pre-commit les tests lents, réseau/base, l'audit de dépendances complet et les tests de packaging.


## E.7 Atelier 6 — CLI configurée, erreurs et journalisation

**Résultat attendu** :

```text
{"rejets": 1, "valides": 2}
exit=0
exit_absent=1
```

Les logs JSON sont sur `stderr` : un `warning` avec `ligne=2` et `erreurs=1`, un `info` avec `valides=2, rejets=1`, puis un `error` avec `code=INPUT_ERROR` pour le fichier absent.

**Analyse attendue** :

1. `stdout` porte le résultat machine redirigeable vers un fichier ou un pipe :
    - `stderr` porte les diagnostics.
    - Mélanger les deux casserait les consommateurs qui parsent `stdout`.

2. Le préfixe `ATELIER_` transforme `ATELIER_BATCH_SIZE` en `batch_size`.
    - Une valeur non entière ou négative fait échouer la validation au démarrage
    - L'application retourne un code d'usage et n'effectue aucun traitement.

3. Un formateur texte peut être choisi par `log_level` ou une variable dédiée :
    - Pour éviter les doublons, videz les handlers ou configurez uniquement le logger racine, et posez `propagate=False` sur le logger applicatif.

4. Une `NotFoundError` distincte permet un code de sortie différent (par exemple 3) et un message ciblé :
    - Documentez les codes dans `--help` et dans le README.

5. Testez `ingest` avec un `Mock` de logger, un fichier temporaire valide, vide, avec rejets, et un chemin absent :
    - Vérifiez le résumé, les appels de log et les exceptions.


## E.8 Atelier 7 — Téléchargements concurrents bornés

**Résultat attendu** :

```text
ok=['ok:o1', 'ok:o2', 'ok:o4']
echecs=['o3:timeout']
tentatives_o2=2
total_tentatives=5
```

**Analyse attendue** :

1. `o3` dépasse le timeout de 50 ms et le code ne retente pas les timeouts :
    - C'est un choix simplificateur.
    - En production, un timeout sur une lecture idempotente peut être retenté avec un budget et un backoff
    - Un timeout sur une écriture non idempotente ne doit être retenté qu'avec une clé d'idempotence.

2. Le backoff exponentiel avec jitter s'implémente avec `delay = min(cap, base * 2**attempt)` puis un aléa borné.
    - Pour tester sans fragilité, injectez une fonction `sleep` factice et un générateur aléatoire seedé, ou testez la formule séparément.

3. Une file bornée découple producteur et consommateur :
    - Quand le producteur va plus vite, il attend ou rejette selon la politique, ce qui évite une croissance mémoire et fournit une backpressure explicite.

4. Le temps total est proche du timeout de `o3`, pas de la somme des durées.
    - Le gain n'est pas linéaire à cause des limites de débit, du nombre de cœurs, des timeouts et du coût de coordination
    - Mesurez avec différentes limites.

5. `time.sleep` bloque la boucle et sérialise tout :
    - Remplacez par `await asyncio.sleep` ou, pour un appel bloquant réel, `await asyncio.to_thread(...)`.


## E.9 Atelier 9 — Durcir les entrées et profiler

**Résultat attendu** :

```text
chemin_ok=True
chemin_refuse_secret.txt=True
chemin_refuse_passwd=True
commande_ok=True
secret_masque=True
total=900000
egal_naif_optimise=True
profile_ok=True
mesure_ms=<variable>
```

**Analyse attendue** :

1. `safe_join` résout la racine et le chemin candidat, puis vérifie que le candidat est la racine ou l'un de ses descendants.
    - `../secret.txt` et `/etc/passwd` sortent de la racine.
    - Si la racine est un lien symbolique, `resolve()` suit le lien
    - Un lien interne pointant vers l'extérieur est également refusé car le candidat résolu sort de la racine.

2. `shell=True` avec une chaîne contenant une entrée utilisateur permet l'injection de métacaractères (`;`, `|`, `$()`).
    - Utilisez une liste d'arguments, `shell=False`, validez les valeurs et n'acceptez pas de commande arbitraire.

3. `yaml.safe_load` refuse les balises personnalisées dangereuses :
    - `pickle.loads` sur une source non fiable doit être refusé avant chargement.
    - Produisez une erreur métier explicite et journalisez la source sans le contenu sensible.

4. Un générateur ou un traitement par lots évite de matérialiser toute la table :
    - Pour 100 millions de lignes, utilisez Polars/DuckDB en flux ou un moteur distribué, avec des fichiers Parquet partitionnés, plutôt qu'un seul DataFrame en mémoire.

5. `cProfile` et `pstats` identifient les fonctions à `tottime`/`cumtime` élevés :
    - Confirmez avec `timeit`/`perf_counter` répété et `tracemalloc`/`memray` pour la mémoire.
    - Une optimisation n'est retenue que si le gain est mesuré et le code reste lisible.


## E.10 Atelier final — Pipeline de bout en bout

**Résultat attendu** :

```text
{"parquet_lignes": 3, "rejets": 1, "rejets_detail": [{"champ": "amount_cents", "ligne": 4}], "total_eur_cents": 15828, "valides": 3}
idempotent=True
```

**Analyse attendue** :

1. Dédoublonnez sur `event_id` après avoir défini une règle de priorité déterministe (par exemple conserver l'événement avec le `ordered_at` le plus récent, puis le plus grand `event_id` en cas d'égalité).
    - En cas de montants divergents, journalisez le conflit ou refusez le lot
    - Ne laissez pas l'ordre du fichier décider silencieusement.

2. Écrivez chaque partition dans un répertoire temporaire, vérifiez volumes et schéma, puis publiez un manifeste ou un marqueur de commit :
    - Les lecteurs ne lisent que les partitions référencées par le manifeste.
    - Un lot partiel n'est jamais visible.

3. Configurez `max_reject_rate` par source :
    - Si le taux dépasse le seuil, levez `PipelineError` avant de publier le lot.
    - Stockez les rejets dans une zone de quarantaine partitionnée (JSONL ou Parquet) avec ligne, charge utile ou hash, motif et identifiant de lot.

4. Le README doit contenir les commandes uv, les variables, le format d'entrée/sortie, les codes de sortie, les métriques et le rollback.
    - Les métriques minimales : taux de rejet, volume de lignes, durée, fraîcheur de la dernière partition, taille et cohérence des agrégats.

5. Risques typiques : absence de dédoublonnage, écriture non atomique, accumulation en mémoire, absence de timeout/retry HTTP, logs sans corrélation, schéma non versionné, dépendance manquante.
    - Améliorations : découper domaine/application/adaptateurs, externaliser la configuration, remplacer les listes par des générateurs, ajouter un manifeste et des contrôles de qualité.
    - Tests manquants : doublon, JSON invalide, fichier vide, échec partiel d'écriture, relecture Parquet et idempotence.


## E.11 Examen final — Corrigé

### Partie 1 — QCM (20 points)

| Question | Réponse | Justification courte |
|---|---|---|
| 1 | B | Le lockfile fige versions et hashes pour la reproductibilité. |
| 2 | C | `--frozen` installe le lock tel quel et échoue s'il est périmé. |
| 3 | D | Les annotations sont différées et stockées comme chaînes. |
| 4 | C | `Protocol` définit un contrat structurel sans héritage explicite. |
| 5 | D | `frozen` interdit la réaffectation, pas la mutation d'une liste contenue. |
| 6 | A | `model_validate_json()` parse et valide une chaîne JSON. |
| 7 | C | `mode="before"` reçoit la valeur brute avant validation. |
| 8 | B | `extra="forbid"` refuse les champs inconnus. |
| 9 | A | Le discriminant `Literal` sélectionne la variante et cible les erreurs. |
| 10 | A | Attention aux modifications d'une vue ou d'un sous-ensemble copié. |
| 11 | D | La jointure many-to-many multiplie les lignes et fausse les agrégats. |
| 12 | C | Parquet conserve le schéma, compresse et permet la lecture par colonnes. |
| 13 | D | `SecretStr` masque la valeur dans `repr` et les logs. |
| 14 | A | `stdout` pour les résultats machine, `stderr` pour les diagnostics. |
| 15 | B | `time.sleep` bloque la boucle d'événements. |
| 16 | B | Le sémaphore borne la concurrence et exerce une backpressure. |
| 17 | C | Seules les erreurs transitoires sont retentées, avec une borne. |
| 18 | D | La couverture mesure l'exécution, pas la qualité des assertions. |
| 19 | B | `pickle` peut exécuter du code arbitraire au chargement. |
| 20 | A | Les alertes doivent viser les symptômes qui affectent le SLO. |

### Partie 2 — Exercice 1 (20 points)

1. Commandes : `uv init --app --python 3.12 orders`, `uv add "pydantic>=2.7,<3"`, `uv add --dev pytest ruff mypy`, `uv lock`, `uv run orders --help`, `uv build`.
    - Le script `[project.scripts] orders = "orders.cli:main"` est déclaré dans `pyproject.toml`.
    - (5 pts)

2. `OrderRepository` est un `Protocol` avec `save` et `get`.
    - `register` interroge `get` : s'il existe, retourne `False`
    - Sinon `save` et retourne `True`.
    - On peut injecter un dépôt en mémoire dans les tests, sans base ni fichiers, et tester les deux branches.
    - (5 pts)

3. La dataclass est un conteneur de domaine léger avec invariants simples :
    - Pydantic parse, valide, normalise et sérialise des données externes.
    - (a) dataclass pour `Order`
    - (b) modèle Pydantic pour l'événement JSON, puis conversion explicite en `Order`.
    - (4 pts)

4. `@dataclass(frozen=True, slots=True)` avec `__post_init__` vérifiant `sku`, `quantity > 0`, `unit_price_cents >= 0` et propriété `total_cents`.
    - Piège : `frozen` ne gèle pas une liste interne
    - Utilisez des types immuables ou copiez défensivement.
    - (3 pts)

5. Options : `strict = true`, `disallow_untyped_defs = true`, `warn_unused_ignores = true`, `no_implicit_optional = true`.
    - Erreurs détectées : paramètres/retours non annotés, accès à `None` sans narrowing, incompatibilité de `Protocol` ou de types.
    - (3 pts)


### Partie 2 — Exercice 2 (20 points)

1. `LineItem` avec `alias="unitPriceCents"`, `quantity: int = Field(gt=0)`, `unit_price_cents: int = Field(ge=0, alias="unitPriceCents")` :
    - `OrderCreated` avec `event_id = Field(alias="eventId")`, `order_id = Field(alias="orderId")`, `currency: Literal["EUR", "USD"]`, `items: list[LineItem] = Field(min_length=1)`, `extra="forbid"` et validateur `before` qui normalise la devise.
    - (5 pts)

2. Trois erreurs : `extra` (champ inconnu à la racine), `items[1].quantity` (0 non > 0), `items[1].unit_price_cents` (-5 < 0).
    - `"eur"` est normalisé en `"EUR"` avant la validation `Literal`, donc aucune erreur de devise.
    - (4 pts)

3. `@model_validator(mode="after")` calcule la somme des `total_cents` et lève `ValueError` si elle dépasse 10 000 000.
    - Il doit être `after` car il a besoin des champs validés et typés
    - En `before`, les éléments ne sont pas encore garantis.
    - (4 pts)

4. `PaymentEvent(kind: Literal["payment"], ...)` et `RefundEvent(kind: Literal["refund"], ...)`, puis `Event = Annotated[PaymentEvent | RefundEvent, Field(discriminator="kind")]` et `TypeAdapter(list[Event])` pour la liste.
    - Un `kind` inconnu produit une erreur de tag d'union localisée sur `kind`, avec les tags attendus.
    - (4 pts)

5. Le modèle d'entrée peut contenir des champs internes, des alias ou des données sensibles :
    - Utilisez un modèle de réponse dédié ou `model_dump(exclude=..., by_alias=..., exclude_none=True)`, et ne logguez jamais les secrets.
    - `extra="ignore"` masque les champs inconnus et peut cacher une dérive de contrat ou une faute de frappe
    - Il se justifie pour une compatibilité ascendante versionnée et surveillée, sinon `forbid` est plus sûr.
    - (3 pts)


### Partie 2 — Exercice 3 (20 points)

1. `o4` est rejetée (`quantity = 0`) et `o5` est rejetée (`currency = GBP`).
    - Il reste 3 lignes valides.
    - (4 pts)

2. `o1 = 2 × 1290 = 2580` :
    - `o2 = 9900 × 0,92 = 9108`
    - `o3 = 4500 × 0,92 = 4140`.
    - Total `= 15828` centimes d'euros.
    - Par région : `EU = 2580 + 9108 = 11688`, `US = 4140`.
    - (5 pts)

3. Code : `df["revenue_cents"] = df["quantity"] * df["unit_price_cents"]` :
    - `df["revenue_eur_cents"] = (df["revenue_cents"] * df["currency"].map({"EUR": 1.0, "USD": 0.92})).round().astype("int64")`
    - `groupby("region").agg(...)`
    - Écriture dans `.tmp.parquet` puis `Path.replace`.
    - (5 pts)

4. `validate="many_to_one"` vérifie que la clé de droite est unique et évite les multiplications involontaires.
    - Contrôles : nombre de lignes avant/après, unicité des clés, clés nulles ou non appariées, réconciliation des totaux.
    - (3 pts)

5. Idempotence : écrasement atomique de la partition avec clé unique ou upsert, manifeste de lot, déduplication par clé :
    - En cas de retry, le même lot produit le même résultat.
    - Les rejets vont dans une quarantaine partitionnée avec ligne, motif et identifiant de lot, sans bloquer le reste.
    - (3 pts)


### Partie 2 — Exercice 4 (20 points)

1. Couches : `domain` (dataclasses, invariants), `application` (cas d'usage, orchestration, interfaces), `adapters` (HTTP, JSONL, Parquet, logs), `config`, `cli`.
    - Les dépendances pointent vers le domaine
    - Le domaine n'importe ni Pydantic, ni pandas, ni HTTP.
    - Pydantic est à la frontière, dataclasses dans le domaine, pandas dans la transformation/adaptateur de stockage, HTTP dans un adaptateur.
    - (4 pts)

2. Tests : unitaire invariant de domaine, unitaire validation d'un JSON invalide :
    - Intégration avec JSONL temporaire, faux client HTTP et relecture Parquet
    - Sécurité sur un chemin `../` ou un pickle refusé.
    - Simulez les frontières réseau avec un faux client, pas la logique métier
    - Utilisez des répertoires temporaires, une horloge fixe et pas de `sleep` pour garantir le déterminisme.
    - (5 pts)

3. Quatre risques et contre-mesures : path traversal → `safe_join` et refus des chemins hors racine :
    - Secret exposé → `SecretStr`/variables d'environnement et redaction des logs
    - Injection shell/SQL → listes d'arguments, requêtes paramétrées
    - Désérialisation → JSON/`yaml.safe_load`, jamais `pickle` non fiable
    - SSRF/TLS → liste d'hôtes autorisés, vérification TLS et timeouts
    - Supply chain → lockfile, `pip-audit`, actions épinglées.
    - (4 pts)

4. CI : checkout, installation d'uv, `uv python install`, `uv sync --frozen --all-groups`, `ruff check`, `ruff format --check`, `mypy src tests`, `pytest --cov`, `uv build` et test de la wheel dans un venv neuf.
    - Reproductibilité : lockfile figé et matrice de versions
    - Moindre exposition : permissions `contents: read`, actions épinglées par SHA, secrets réservés aux jobs de publication/déploiement, pas de secrets sur les PR de forks.
    - (4 pts)

5. Métriques : taux de rejet, volume traité, durée, fraîcheur, erreurs, latence p95.
    - Leviers : profiler CPU/mémoire/I/O, puis optimiser algorithme, traitement par lots, streaming/Parquet et concurrence bornée
    - Mesurer avant/après.
    - Revue : justesse et cas limites, frontières/types/erreurs, tests, sécurité, exploitabilité.
    - Rollback : arrêter/pauser le job, redéployer la version précédente ou republier le manifeste précédent, vérifier volumes, cohérence et SLO avant reprise.
    - (3 pts)
