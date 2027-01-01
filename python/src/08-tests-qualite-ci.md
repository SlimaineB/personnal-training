# Module 8 : Tests, qualité et CI/CD

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Une suite de tests utile n'est pas un concours de pourcentage de couverture : c'est un filet qui attrape les régressions de comportement et les cas limites sans ralentir la boucle de développement. Autour des tests, le lint, le typage, les hooks pre-commit et la CI rejouent les mêmes commandes dans un environnement neuf. Ce chapitre condense le module 8 : écrire des tests fiables, choisir ses doubles, lire la couverture et construire un pipeline de qualité reproductible.

## 2. L'intuition

> **À retenir** : un bon test est déterministe, isolé, lisible et rapide ; les fakes remplacent les dépendances métier, les mocks vérifient une interaction précise et `patch` cible le lieu d'utilisation ; la couverture mesure l'exécution, pas la pertinence des assertions ; un test fragile se corrige par sa cause ; pre-commit garde le retour rapide et la CI rejoue les mêmes commandes dans un environnement verrouillé, avec matrice, artefacts et permissions minimales.

## 3. La construction mentale

![Carte du chapitre : Module 8 : Tests, qualité et CI/CD](assets/parcours/08-tests-qualite-ci.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **9.1 Écrire et organiser les tests**
- **9.2 Doubles de test : fake, stub, mock et pièges**
- **9.3 Couverture, mutation et tests fragiles**
- **9.4 Lint, pre-commit et CI reproductible**

## 4. Le mécanisme réel

### 9.1 Écrire et organiser les tests

Un **test unitaire** isole une fonction ou un objet sans dépendance réelle ; un **test d'intégration** fait collaborer plusieurs composants (fichier, validation, agrégation) ; un **test de bout en bout (E2E)** traverse la CLI ou l'API complète. La **pyramide des tests** n'est pas une loi : elle rappelle que trop de tests E2E lents et fragiles coûtent cher, tandis que des tests unitaires bien ciblés donnent un retour rapide. Pour un pipeline de données, les tests d'intégration sur des échantillons réalistes sont souvent les plus précieux. Un bon test est **déterministe** (pas d'horloge réelle, pas d'aléatoire non seedé, pas de réseau, pas de base partagée), **isolé** (indépendant de l'ordre et des résidus), **lisible** (nom décrivant le comportement, structure arrange-act-assert, assertions explicites) et **rapide** (la suite complète doit pouvoir tourner à chaque modification ; les tests lents sont marqués et séparés).

Avec **pytest**, les tests sont des fonctions `test_*`, les assertions sont natives (`assert`), et les **fixtures** fournissent des ressources avec un cycle de vie clair (création, `yield`, nettoyage). Le **paramétrage** (`@pytest.mark.parametrize`) exécute le même corps pour plusieurs entrées et rapporte chaque cas séparément. Les builtins `tmp_path`, `monkeypatch` et `capsys` couvrent fichiers, variables d'environnement et sorties standard sans dépendance externe. Avec **unittest**, les tests sont des méthodes d'une classe `TestCase`, les assertions sont des méthodes (`assertEqual`, `assertRaises`, `assertRaisesRegex`), `subTest` regroupe des cas et `unittest.mock.patch` remplace un attribut pendant un bloc. `unittest` est dans la bibliothèque standard, pratique pour un projet sans dépendance de test ; pytest est plus concis et dispose d'un écosystème riche. Choisissez une convention et évitez de mélanger les deux styles dans un même dépôt, sauf migration planifiée.

Les cas à couvrir pour un domaine ou un pipeline : le cas nominal représentatif ; les cas limites (zéro, négatif, maximum, chaîne vide, liste vide, minuit, changement de mois ou d'année, fuseau horaire) ; les erreurs attendues (bon type d'exception, bon code ou message, aucun effet de bord partiel) ; les invariants (un objet valide reste valide après transformation, une remise ne rend pas un total négatif) ; l'idempotence (relancer le même lot donne le même résultat) ; les données invalides (ligne rejetée, fichier vide, colonne manquante, doublon, BOM, mauvais encodage) ; et la sérialisation (aller-retour JSON ou Parquet, schéma stable, champs optionnels). Un test doit échouer si le comportement promis est cassé ; s'il ne vérifie qu'une valeur truthy ou qu'un appel a eu lieu sans oracle, il donne une fausse assurance.

### 9.2 Doubles de test : fake, stub, mock et pièges

Les termes se recouvrent mais recouvrent des contrats différents. Un **dummy** ne sert qu'à remplir un paramètre ; un **stub** renvoie des réponses prédéfinies ; un **spy** enregistre les appels pour qu'on les inspecte ; un **mock** combine réponses et attentes d'interaction ; un **fake** est une implémentation simplifiée mais fonctionnelle (dépôt en mémoire, client HTTP simulé, horloge contrôlée). Pour une dépendance métier (dépôt, client, horloge), préférez un **fake** : il se comporte comme l'interface, survit à l'évolution des méthodes internes et rend les scénarios lisibles. Gardez `Mock` pour vérifier un effet de bord précis vers l'extérieur (envoi d'email, appel à un webhook), et n'assertionnez les appels que lorsque l'interaction **est** le contrat.

Deux pièges sont fréquents. D'abord, `patch` doit cibler l'endroit où le nom est **utilisé**, pas où il est défini : si `orders.cli` importe `send_email` depuis `orders.email`, patchez `orders.cli.send_email` ; patcher `orders.email.send_email` ne remplace pas la référence déjà liée dans `orders.cli`. Ensuite, un `Mock` nu accepte n'importe quel argument et n'importe quelle signature : un test peut passer avec un appel faux qui échouerait en production. `create_autospec(Classe, instance=True)` ou `spec=` vérifie la signature et refuse les méthodes inexistantes ; `spec_set=True` empêche en plus de créer un attribut fantôme. Un mock sans spécification reste acceptable pour des objets tiers dynamiques, pas pour votre propre code.

Injectez ce qui est non déterministe plutôt que de le patcher par surprise : une fonction `clock` pour l'heure, une fonction `new_id` pour les identifiants, un `random.Random(seed)` pour l'aléatoire, et `tmp_path` pour les fichiers. Un test d'expiration de jeton devient déterministe et instantané si on lui passe une horloge fixe et une seconde horloge simulée à la limite, au lieu d'utiliser `datetime.now()` ou `sleep`. De la même manière, un `FakeNotifier` qui conserve la liste des messages envoyés permet de vérifier le comportement sans réseau ni serveur SMTP. Si un test dépend d'une vraie base ou d'un vrai réseau, marquez-le `integration` et laissez-le hors du chemin rapide.

### 9.3 Couverture, mutation et tests fragiles

La **couverture de lignes** compte les instructions exécutées par les tests. Une fonction de 100 lignes couverte à 90 % laisse 10 lignes jamais exécutées ; si ces lignes contiennent le traitement d'une erreur de fichier ou une date limite, le pourcentage rassure à tort. La **couverture de branches** (`branch = true`) vérifie aussi que les deux issues d'un `if`, d'un `match` ou d'une expression booléenne ont été prises. Un test sans assertion peut atteindre 100 % de couverture sans rien vérifier : la couverture mesure l'exécution, pas la qualité des oracles. Les **tests de mutation** (mutmut, cosmic-ray) modifient volontairement le code (`>` en `>=`, `+` en `-`, `0` en `1`) et vérifient qu'au moins un test échoue ; un score faible révèle des assertions trop laxistes, même à couverture parfaite. Fixez des objectifs différenciés : seuil élevé sur le domaine et la validation, plus bas sur les adaptateurs et la CLI, et surtout une **couverture des différences** élevée sur chaque pull request. Refusez les tests qui ne font qu'appeler le code pour monter le compteur.

Les **tests fragiles** (*flaky*) échouent de façon non déterministe à cause de l'horloge, de l'ordre d'exécution, du réseau, d'un port occupé, d'un état partagé ou d'un `sleep` trop court. Corrigez la cause plutôt que de relancer automatiquement : injectez une horloge, isolez le répertoire de travail, attendez un événement ou une condition avec une limite, rendez les tests indépendants de l'ordre. Activez périodiquement la randomisation de l'ordre (`pytest-randomly`) pour révéler les dépendances cachées. Un test réellement lent va dans un job séparé ou une suite marquée avec un budget de durée explicite ; un test instable connu doit être isolé avec un ticket et une échéance, pas ignoré en silence. La parallélisation (`pytest-xdist -n auto`) accélère les tests unitaires sans état partagé : 1 200 tests à 0,4 s coûtent 480 s en série ; avec quatre workers parfaits on descend à 120 s, mais l'overhead de démarrage, de collecte et de fixtures porte souvent le gain réel à 2,5–3×. Isolez les tests d'intégration qui partagent une base ou un port, et combinez les rapports de couverture (`coverage combine`) avant d'appliquer un seuil global.

### 9.4 Lint, pre-commit et CI reproductible

`pyproject.toml` centralise la configuration : `[tool.ruff]` pour la longueur de ligne et la version cible, `[tool.ruff.lint]` pour les familles de règles (`E`, `F`, `I`, `B`, `UP`, `SIM`, `RUF`, et `S` pour la sécurité si pertinent), `[tool.mypy]` ou `[tool.pyright]` pour le typage, `[tool.pytest.ini_options]` pour `testpaths`, `addopts` (`-q --strict-markers`) et les marqueurs déclarés, `[tool.coverage.run]` pour `branch = true` et `source`. `ruff check` cherche les problèmes, `ruff format` reformate, `ruff check --fix` applique les corrections sûres ; commencez par les modules critiques et étendez progressivement plutôt que d'ajouter des `# type: ignore` globaux.

Le fichier `.pre-commit-config.yaml` exécute les contrôles rapides avant chaque commit : ruff, formatage, typage sur les fichiers modifiés, détection de secrets, fins de ligne. N'y mettez pas les tests lents ; réservez-les à la CI ou à un hook manuel. Installez les hooks (`pre-commit install`) et faites exécuter les mêmes contrôles par la CI pour éviter les contournements locaux.

Une **CI** utile rejoue dans un environnement neuf exactement les commandes locales : `uv sync --locked` (ou `--frozen` après `uv lock --check`), `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy src tests` ou `uv run pyright`, `uv run pytest --cov=...`, puis `uv build`. Utilisez une **matrice** de versions Python avec au minimum la version la plus ancienne supportée (`requires-python`) et la plus récente ciblée, et `fail-fast: false` pour voir toutes les combinaisons en une exécution. Mettez en cache le répertoire de cache d'uv avec une clé qui inclut `uv.lock` et la version de Python, pas le `.venv` lui-même : un cache d'environnement entre branches ou versions peut produire des imports fantômes. Séparez les jobs lint/typage (rapides, sans réseau), tests unitaires, tests d'intégration et build. Construisez la wheel une seule fois, conservez les rapports (JUnit, couverture, SBOM) comme **artefacts** avec une durée de rétention adaptée, et réutilisez l'artefact pour les tests d'installation et la publication.

Côté sécurité, épinglez les actions tierces par SHA pour les workflows sensibles, limitez les permissions (`permissions: contents: read` par défaut), n'exposez jamais de secrets aux pull requests de forks, et n'exécutez pas de code non fiable avec des secrets. Une publication (`uv publish` sur PyPI avec un jeton stocké dans les secrets de la CI) doit être déclenchée par un tag ou une protection d'environnement, jamais depuis un poste avec des identifiants en clair. Ne masquez pas un test instable par un retry automatique systématique : mesurez sa fréquence, corrigez la cause ou retirez-le du chemin bloquant avec un ticket et une date. Une CI qui échoue sur un formatage ou un type est plus saine qu'une CI qui laisse passer une dérive en la relançant.

**Pièges** : mocker toute la chaîne jusqu'à ne tester que le mock ; viser 100 % de couverture avec des assertions faibles ; corriger un test fragile avec `sleep` ou un retry ; oublier `--locked` en CI ; mettre les tests lents dans pre-commit ; relancer toute la suite au lieu d'analyser l'échec ; construire un artefact différent par environnement. Le réflexe : fakes pour les dépendances, cas limites explicites, horloge injectée, commandes locales identiques à la CI, échecs visibles et artefacts traçables.

## 5. L'application

**Objectifs du chapitre**

- Écrire des tests utiles qui vérifient des comportements et des cas limites, avec `unittest` ou `pytest`.
- Utiliser fixtures, paramétrage, mocks, `tmp_path` et `monkeypatch` à bon escient, sans sur-mocker.
- Configurer ruff, mypy/pyright, la couverture, pre-commit et une CI reproductible avec uv.
- Comprendre ce que la couverture mesure, ce qu'elle ne mesure pas, et comment lutter contre les tests fragiles.
- Réaliser le TP 6 : suite de tests, configuration qualité et workflow CI.

**Mise en pratique guidée**

- **8.3 TP 6 : Suite de tests, qualité et CI** — écrire une suite `unittest` exécutable sans dépendance externe, couvrir les cas nominaux et limites, utiliser un mock pour une frontière, et fournir la configuration qualité/CI.

## 6. La vérification

1. Quelle différence entre test unitaire, d'intégration et de bout en bout ?
2. Pourquoi un mock ne doit-il pas remplacer la logique métier testée ?
3. Que mesure la couverture de code, et que ne mesure-t-elle pas ?
4. Pourquoi `uv sync --locked` est-il préférable en CI ?
5. Comment rendre déterministes les tests dépendant du temps, du hasard ou de fichiers ?

> **À retenir**
> Des tests **déterministes et ciblés** protègent les comportements et les cas limites ; ruff, mypy/pyright, pre-commit et la CI automatisent la qualité sans remplacer la revue. La couverture est un indicateur, pas une preuve, et un lockfile figé rend la CI reproductible.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
- **Verrouillage** : `uv.lock` fixe les versions et hashes ; en CI, `uv sync --locked` refuse un lock incohérent, tandis que `--frozen` installe le lock tel quel sans vérifier sa fraîcheur.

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
push / PR ──▶ CI : sync --locked ─▶ lint ─▶ typecheck ─▶ tests ─▶ build wheel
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
      - run: uv sync --locked --all-groups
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
5. **Workflow CI** : `on: [push, pull_request]` déclenche à chaque poussée et PR ; `matrix.python` teste plusieurs versions ; `actions/checkout` récupère le dépôt ; `setup-uv` installe uv ; `uv python install` installe la version demandée ; `uv sync --locked --all-groups` recrée l'environnement exact du lock et échoue si le lock est désynchronisé. Ensuite chaque étape est indépendante et doit échouer si elle échoue : lint, format check, typage, tests avec couverture.
6. **À observer** : la CI n'utilise jamais `uv run` avant `uv sync --locked`, ce qui garantit que l'environnement est construit à partir du lock et non mis à jour implicitement. `ruff format --check` ne modifie pas les fichiers : il échoue s'ils ne sont pas formatés, contrairement à `ruff format`. Ajoutez `--cov-report=xml` et un seuil pour voir comment un échec de couverture apparaît dans les logs, puis rendez le seuil volontairement absurde (100 %) pour vérifier qu'il échoue réellement.
7. **À observer côté sécurité** : les actions sont ici référencées par tag (`@v4`, `@v5`), pratique courante mais mutable ; pour un workflow sensible, épinglez par SHA. Les permissions ne sont pas explicites dans cet exemple : ajoutez `permissions: contents: read` au niveau du workflow et vérifiez qu'aucun job n'a besoin de plus.

`uv sync --locked` installe exactement les versions du lockfile et échoue si celui-ci ne correspond plus à `pyproject.toml` ; `--frozen` utilise le lock tel quel sans vérifier sa fraîcheur. En local, `uv lock` met à jour le lockfile après un changement de dépendances, et `uv run` synchronise l'environnement avant d'exécuter la commande. Pour la **publication**, `uv build` produit wheel et sdist, `uv publish` envoie sur PyPI avec un token stocké dans les secrets CI ; ne publiez jamais depuis un poste avec des identifiants en clair.

La **sécurité de la chaîne CI** compte : épinglez les actions par SHA pour les workflows sensibles, limitez les permissions (`permissions: contents: read`), n'exécutez pas de code de PR non fiable avec des secrets, et auditez les dépendances (`pip-audit`, `uv x pip-audit` ou l'outil équivalent). Le module 9 approfondit ces aspects.

### 8.2.1 Rendre la CI rapide et reproductible sans masquer les échecs

Une CI utile est **courte sur le retour** et **fiable sur le verdict**. Le cache uv doit être indexé par le contenu du lock et de la version de Python : réutiliser un cache d'environnement `.venv` entre versions ou entre branches peut produire des imports fantômes et des résultats non reproductibles. Préférez mettre en cache le répertoire de cache d'uv (téléchargements de wheels) et laisser `uv sync --locked --no-dev` reconstruire l'environnement à partir du lock ; c'est rapide et sûr. Une matrice de versions doit tester au minimum la version la plus ancienne supportée (`requires-python`) et la plus récente ciblée, avec `fail-fast: false` pour voir toutes les combinaisons en une exécution. Séparez les jobs : lint et typage (rapides, sans réseau), tests unitaires, tests d'intégration avec services éventuels, build de l'artefact. Le build de la wheel se fait une fois et l'artefact est réutilisé pour les tests d'installation et la publication, plutôt que d'être reconstruit à chaque étape.

Les échecs doivent rester visibles : ne relancez pas automatiquement une suite entière pour masquer un test instable ; identifiez le test, marquez-le avec un lien vers le ticket et une échéance, ou corrigez la cause (horloge, ordre, ressource partagée, attente trop courte). Les tests réellement lents vont dans un job séparé déclenché sur la branche principale ou planifié, avec un budget de durée explicite. Enfin, stockez les rapports (JUnit, couverture, SBOM) comme artefacts avec une durée de rétention adaptée, et vérifiez que les permissions par défaut du workflow sont en lecture seule ; une CI qui peut publier ou écrire dans le dépôt depuis une pull request externe est une surface d'attaque, pas seulement un problème de configuration.

### 8.2.2 Paralléliser et sélectionner les tests sans casser l'isolement

Le temps de CI se décompose en installation, collecte, exécution et publication des rapports. Pour 1 200 tests à 0,4 s, l'exécution série coûte 480 s ; avec quatre workers parfaits, on descend à 120 s, mais l'overhead de démarrage, de collecte et de fixtures partagées porte souvent le gain réel à 2,5–3×, pas 4×. Parallélisez en priorité les tests unitaires sans état partagé (`pytest-xdist -n auto`), isolez les tests d'intégration qui partagent une base ou un port, et évitez que chaque worker recrée une image Docker coûteuse : une fixture de session ou un service éphémère par worker avec un schéma dédié est souvent le bon compromis. Le nombre de workers doit suivre les cœurs disponibles et la mémoire : quatre workers qui chargent chacun un DataFrame de 2 Go tuent la machine plus sûrement qu'ils n'accélèrent la suite.

Séparez les suites par **marqueurs** (`unit`, `integration`, `slow`) et exécutez en pré-commit uniquement un sous-ensemble rapide et déterministe ; la CI complète tourne sur chaque pull request, et une suite lourde ou de mutation peut tourner la nuit ou sur la branche principale. Activez la randomisation de l'ordre (`pytest-randomly`) périodiquement pour détecter les dépendances d'ordre cachées, et combinez les rapports de couverture des workers (`coverage combine`) avant d'appliquer le seuil ; sinon chaque worker mesure un fragment et fait échouer un seuil global. Un test instable ne se corrige pas par un `retry` automatique systématique : mesurez sa fréquence, isolez la cause (course, horloge, port, cache) ou retirez-le du chemin bloquant avec un ticket et une date, en gardant une trace visible dans les rapports.

> **Erreur de débutant** : mocker toute la chaîne au point de ne tester que le mock, viser 100 % de couverture avec des assertions faibles, ou « corriger » un test instable en ajoutant `sleep` ou un retry automatique. Préférez des fakes en mémoire, testez les comportements et les cas limites, injectez l'horloge et le système de fichiers (`tmp_path`, `monkeypatch`), et cherchez la cause d'un test flaky (ordre, réseau, état partagé) avant de le relancer.

> **En production / DevOps** : la CI doit rejouer exactement les commandes locales : `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy`/`pyright`, `pytest`, puis build. Utilisez une matrice pour les versions Python supportées, une clé de cache qui inclut `uv.lock`, des artefacts pour les rapports, des permissions minimales (souvent `contents: read`) et un épinglage des actions par SHA. Aucun secret dans les jobs de PR ; un test qui dépend du réseau va dans une suite dédiée et marquée.

> **À savoir expliquer** : ce que mesure réellement la couverture et ce qu'elle ne prouve pas, la différence entre fake, stub, spy et mock, pourquoi un test dépendant de l'ordre ou de l'horloge devient fragile, et pourquoi la CI doit utiliser le lockfile et un environnement neuf.

## 8.3 TP 6 : Suite de tests, qualité et CI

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
4. Pourquoi `uv sync --locked` est-il préférable en CI ?
5. Comment rendre déterministes les tests dépendant du temps, du hasard ou de fichiers ?

> **À retenir**
> Des tests **déterministes et ciblés** protègent les comportements et les cas limites ; ruff, mypy/pyright, pre-commit et la CI automatisent la qualité sans remplacer la revue. La couverture est un indicateur, pas une preuve, et un lockfile figé rend la CI reproductible.
<!-- DETAIL:FIN -->
