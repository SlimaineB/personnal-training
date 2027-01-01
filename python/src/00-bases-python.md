# Les bases de Python : premiers pas

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Ce premier chapitre pose le socle sans lequel les modules suivants deviennent des recettes opaques. L'objectif n'est pas de connaître toute la bibliothèque standard, mais de savoir comment un fichier Python s'exécute, quelles valeurs manipulent les collections, comment structurer une fonction et un module, et pourquoi les erreurs doivent rester visibles jusqu'à la frontière où vous savez quoi en faire. Le fil rouge du cours (des commandes client, des montants en centimes et des fichiers JSON) commence ici avec des types simples.

## 2. L'intuition

> **À retenir** : le type appartient aux valeurs et les conversions ne sont pas implicites ; les collections mutables se partagent facilement ; les fonctions doivent avoir des signatures explicites et des valeurs par défaut non mutables ; les erreurs se gèrent par type et se propagent avec leur cause ; les entrées externes se valident à la frontière.

## 3. La construction mentale

![Carte du chapitre : Les bases de Python : premiers pas](assets/parcours/00-bases-python.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 De l'interpréteur au premier script**
- **1.2 Types, collections et chaînes de caractères**
- **1.3 Conditions, boucles, fonctions et modules**
- **1.4 Erreurs, fichiers et habitudes durables**

## 4. Le mécanisme réel

### 1.1 De l'interpréteur au premier script

Python est un **langage interprété** : un programme nommé **interpréteur**, le plus souvent CPython lancé par `python3`, lit un fichier `.py`, le compile en **bytecode** (un format intermédiaire exécutable par une machine virtuelle) puis exécute ce bytecode. Vous n'avez pas d'étape de compilation séparée à déclencher comme en C ou en Rust, mais le fichier est tout de même analysé avant de tourner. Deux conséquences pratiques immédiates : l'**indentation** de quatre espaces par niveau fait partie de la syntaxe, et une variable n'est qu'un nom attaché à une valeur ; le type appartient à la valeur, pas au nom.

Le **REPL** (read-eval-print loop) s'obtient en lançant `python3` sans fichier : chaque expression est évaluée et affichée aussitôt. C'est un brouillon utile pour vérifier une expression courte, mais dès qu'une décision doit être conservée, écrivez un script. Pour qu'un fichier soit à la fois exécutable et importable sans lancer son traitement, placez l'entrée dans une fonction `main()` et appelez-la sous `if __name__ == "__main__":`. Cette convention permet aux tests et aux autres modules d'importer vos fonctions sans effet de bord. Pour un projet, isolez les paquets dans un **environnement virtuel** (`.venv`) plutôt que de modifier l'interpréteur système ; le module 2 remplace la gestion manuelle `venv` + `pip` par `uv`.

Le typage dynamique n'est pas du typage faible. `"10" + 1` lève une `TypeError` au lieu de produire `"101"` ou `11` : Python ne convertit pas implicitement les chaînes en nombres. Cette exigence de conversion explicite (`int(...)`, `str(...)`) évite beaucoup de bugs silencieux, mais elle oblige à penser aux types à chaque frontière. De même, `/` renvoie toujours un flottant (`7 / 2` vaut `3.5`), tandis que `//` donne la division entière (`3`), `%` le reste et `**` la puissance. Pour l'argent, fuyez les flottants : `0.1 + 0.2` ne vaut pas exactement `0.3` en binaire, donc additionner des montants en euros finit par dériver. Utilisez des **entiers en centimes** ou `Decimal`, et réservez `float` aux mesures physiques et calculs scientifiques où l'approximation est acceptée.

Une valeur possède aussi une **vérité booléenne** : `0`, `0.0`, `""`, `[]`, `{}`, `set()` et `None` sont faux ; presque tout le reste est vrai. `if not lignes:` est lisible et idiomatique, mais méfiez-vous quand zéro ou la chaîne vide sont des données métier légitimes : `if not quantite:` confond alors absence et valeur nulle. Enfin, distinguez `==` (égalité de valeur) de `is` (identité d'objet). Réservez `is` aux singletons comme `None` ; `x is None` est correct, `prix is 10` ne l'est pas.

### 1.2 Types, collections et chaînes de caractères

Les types de base à reconnaître sont `int` (entiers), `float` (flottants), `bool` (`True`/`False`), `str` (chaînes Unicode) et `None` (absence de valeur). Les collections standard sont `list` (séquence mutable ordonnée), `tuple` (séquence immuable, souvent hétérogène et de longueur fixe), `dict` (association clé-valeur à accès rapide) et `set` (ensemble non ordonné de valeurs uniques). Choisissez la collection selon l'intention : une liste pour grandir et se trier, un tuple pour une valeur stable, un dictionnaire pour retrouver par clé, un ensemble pour tester l'appartenance ou dédupliquer.

Le piège central des collections est le **partage de références**. `a = [1, 2]` puis `b = a` ne copie rien : les deux noms pointent vers la même liste, donc `b.append(3)` modifie aussi `a`. Utilisez `list(a)`, `a.copy()` ou une compréhension `[x for x in a]` pour une copie superficielle, et `copy.deepcopy` seulement si des objets imbriqués doivent être isolés. Cette distinction explique aussi pourquoi `frozen=True` sur une dataclass ne gèle pas une liste contenue : seul le nom de l'attribut est protégé contre la réaffectation.

Les chaînes `str` sont **immuables** : `strip()`, `lower()`, `replace()` ou `split()` renvoient une nouvelle chaîne sans modifier l'original. L'indexation démarre à zéro, `s[-1]` désigne le dernier caractère, et `s[debut:fin]` inclut `debut` en excluant `fin`. Les **f-strings** (`f"total={total} centimes"`) sont la façon recommandée de formater : elles gardent les expressions près du texte et évitent les concaténations illisibles. Pour joindre des fragments, préférez `",".join(morceaux)` à une accumulation `+=` dans une boucle, qui recrée une chaîne à chaque tour.

| Valeur | Type | Vérité | Remarque |
|---|---|---|---|
| `42` | `int` | vraie | Sauf `0` |
| `19.99` | `float` | vraie | Arrondi binaire possible |
| `""` | `str` | fausse | Chaîne vide seulement |
| `[]` | `list` | fausse | Mutable, partage facile |
| `{}` | `dict` | fausse | Clés hashables |
| `None` | `NoneType` | fausse | Absence explicite |

L'**immutabilité** d'un tuple ou d'une chaîne permet de les utiliser comme clés de dictionnaire ou éléments d'ensemble s'ils ne contiennent que des valeurs hashables. Un dictionnaire, en revanche, conserve l'ordre d'insertion depuis Python 3.7 et expose `keys()`, `values()`, `items()` ; il lève `KeyError` sur une clé absente, tandis que `get(cle, defaut)` renvoie une valeur de repli. Ne mélangez pas les deux styles sans intention : `get` masque l'absence, ce qui est parfois souhaitable pour un compteur (`compteur.get(cle, 0) + 1`) et dangereux pour un identifiant obligatoire.

### 1.3 Conditions, boucles, fonctions et modules

Les conditions utilisent `if`/`elif`/`else` et les boucles `for` ou `while`. Depuis Python 3.10, le **pattern matching** (`match`/`case`) compare une valeur à des motifs structurés ; il reste un outil de contrôle de flux et non un validateur de données externes. Réservez-le à des formes internes claires et gardez le cas générique `_` en dernier. Dans une boucle, `enumerate(seq)` fournit l'indice et la valeur, `zip(a, b)` parcourt deux séquences ensemble, et une compréhension de liste remplace un accumulateur explicite quand l'expression tient sur une ligne.

Une **fonction** regroupe des instructions, reçoit des paramètres et renvoie une valeur via `return` ; sans `return`, elle renvoie `None`. Les paramètres peuvent avoir des valeurs par défaut, être passés par mot-clé, ou collecter les arguments restants avec `*args` et `**kwargs`. Le piège classique est la **valeur par défaut mutable** : dans `def ajouter(x, liste=[]):`, la liste est créée une seule fois à la définition et partagée entre tous les appels. Utilisez `liste=None` puis créez la liste dans le corps. Pour rendre une signature plus sûre, marquez les paramètres obligatoirement nommés avec `*`, par exemple `def appliquer(prix, *, remise, arrondir=True):`. Un `**options` fourre-tout masque les fautes de frappe et complique le typage ; préférez une signature explicite.

Les variables créées dans une fonction sont locales, sauf déclaration `global` ou `nonlocal`. Évitez les états globaux mutables : passez les dépendances en paramètres et retournez un résultat, ce qui rend les tests indépendants de l'ordre. Une fonction courte, nommée par un verbe (`calculer_total`, `valider_ligne`), avec des types d'entrée et de sortie évidents, vaut mieux qu'une fonction géante qui orchestre tout.

Un fichier `.py` est un **module** ; un dossier de modules devient un **paquet**. Les imports explicites (`from pathlib import Path`) valent mieux que `from module import *`, qui pollue l'espace de noms et cache l'origine des symboles. Placez d'abord la bibliothèque standard, puis les bibliothèques tierces, puis les modules du projet, avec une ligne vide entre les groupes. Un import exécute le module une seule fois par processus et met le résultat en cache dans `sys.modules` ; ne mettez donc ni lecture de secret, ni connexion réseau, ni traitement long au niveau supérieur d'un fichier. Un **cycle d'imports** (deux modules qui s'importent mutuellement) signale souvent un type ou une responsabilité placée au mauvais endroit : déplacez la partie partagée dans un module plus bas ou inversez la dépendance.

Pour un petit projet, le **layout `src/`** (`src/mon_projet/...`) évite que le dossier courant masque un paquet homonyme installé et force à tester le paquet tel qu'il sera distribué. Le module 2 détaille la configuration `pyproject.toml` et les commandes de construction ; ici, retenez qu'un dossier `src/`, un dossier `tests/` et un point d'entrée unique suffisent à passer d'exemples isolés à un code maintenable.

### 1.4 Erreurs, fichiers et habitudes durables

Quand une exception n'est pas gérée, Python affiche un **traceback** : lisez-le de bas en haut, la dernière ligne donnant le type et le message, les lignes précédentes montrant le chemin d'appel. Attrapez seulement les exceptions que vous savez traiter, par type et au bon niveau. Un `except Exception: pass` fait disparaître l'incident des journaux jusqu'à la panne ; un `except` trop large autour d'une étape métier empêche aussi de distinguer une entrée invalide d'un bug interne. Quand vous traduisez une erreur, utilisez `raise NouvelleErreur("contexte") from exc` pour conserver la cause d'origine. Créez quelques **exceptions personnalisées** héritant d'une classe applicative commune (`ValidationError`, `NotFoundError`) plutôt que de comparer des messages en texte.

Les **gestionnaires de contexte** (`with open(...) as f:`) garantissent la fermeture d'un fichier ou la libération d'une ressource même en cas d'exception. Utilisez `pathlib.Path` plutôt que des concaténations de chaînes pour les chemins : `Path("data") / "commandes.jsonl"` gère les séparateurs et évite les chemins cassés. Pour lire du JSON, `json.loads` renvoie des `dict`/`list` non typés ; ne les faites pas circuler jusqu'au domaine sans validation. Validez à la **frontière** (fichier, API, ligne de commande, variable d'environnement) puis faites confiance aux objets internes déjà contrôlés. Le module 4 montre comment Pydantic structure cette validation avec des erreurs localisées.

Cinq habitudes évitent la majorité des incidents de débutant : lire un fichier en précisant `encoding="utf-8"` ; comparer `None` avec `is` ; ne jamais utiliser `eval` sur une entrée utilisateur ; écrire dans un fichier temporaire puis renommer quand une écriture doit être atomique ; et garder les fonctions petites avec des noms explicites. Attention aussi au **BOM** et aux fins de ligne dans les CSV, aux fuseaux horaires quand une date est stockée sans fuseau, et aux conversions `int`/`str` implicites dans les entrées de formulaire. Ces réflexes se retrouvent dans tous les modules suivants : `uv` pour la reproductibilité, le typage pour les contrats, Pydantic pour les frontières, pandas pour les données et asyncio pour les attentes.

**Pièges fréquents** : confondre `is` et `==` ; modifier une liste par défaut ; concaténer des chaînes `str` dans une boucle ; utiliser `float` pour de l'argent ; laisser une erreur silencieuse derrière `except: pass` ; oublier que `dict.get` masque une clé manquante. Testez ces cas en REPL ou dans un petit script : voir l'erreur réelle est le meilleur moyen de fixer le réflexe.

## 5. L'application

**Objectifs du chapitre**

- Installer un interpréteur et exécuter du code dans un terminal ou dans un script.
- Comprendre les variables, les types, les collections, les conditions, les boucles et les fonctions.
- Lire et écrire des fichiers, manipuler du JSON, organiser du code en modules et gérer les erreurs.
- Reconnaître les pièges fréquents sans découvrir les bonnes pratiques une par une par accident.
- Savoir où enchaîner avec le module 1 pour passer d'exemples isolés à un projet maintenable.

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Expliquez sans notes : Installer un interpréteur et exécuter du code dans un terminal ou dans un script.
2. Expliquez sans notes : Comprendre les variables, les types, les collections, les conditions, les boucles et les fonctions.
3. Expliquez sans notes : Lire et écrire des fichiers, manipuler du JSON, organiser du code en modules et gérer les erreurs.
4. Expliquez sans notes : Reconnaître les pièges fréquents sans découvrir les bonnes pratiques une par une par accident.
5. Expliquez sans notes : Savoir où enchaîner avec le module 1 pour passer d'exemples isolés à un projet maintenable.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

### Exercice 1 : Total par client

Écrivez une fonction `total_par_client(commandes)` qui reçoit une liste de dictionnaires `{"client": ..., "montant_cents": ...}` et renvoie un dictionnaire `client -> total_cents`. Les montants négatifs ou les clients absents doivent être ignorés, sans faire échouer tout le traitement.

### Exercice 2 : Compter les mots

Écrivez une fonction `compter_mots(texte)` qui renvoie un dictionnaire des mots normalisés en minuscules et débarrassés de la ponctuation simple, trié par fréquence décroissante puis par ordre alphabétique. Testez avec `"Bonjour, le monde ! Le monde est grand."`.

### Exercice 3 : Lire des lignes JSON avec erreurs

Écrivez une fonction `lire_commandes(lignes)` qui reçoit une liste de chaînes JSON. Chaque ligne valide doit devenir un dictionnaire ; une ligne invalide doit être ignorée et son numéro ajouté à une liste d'erreurs. La fonction renvoie `(commandes_valides, numeros_en_erreur)`.

### Exercice 4 : Modèle de domaine

Définissez une dataclass gelée `Commande` avec `identifiant`, `client`, `montant_cents`. Ajoutez une méthode `montant_eur()` et vérifiez qu'une commande ne peut pas être modifiée après création. Ajoutez une fonction `valider(commandes)` qui lève `ValueError` si un identifiant est vide ou si un montant est négatif.

## P.13 Corrigés des exercices

### Corrigé 1 : Total par client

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

### Corrigé 2 : Compter les mots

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

### Corrigé 3 : Lignes JSON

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

### Corrigé 4 : Modèle de domaine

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
<!-- DETAIL:FIN -->
