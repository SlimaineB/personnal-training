# Module 6 : Structure, configuration, CLI, erreurs et logs

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un projet qui grandit devient difficile à modifier moins à cause de la syntaxe Python que de ses dépendances : un module de validation qui importe la base, une CLI qui contient la logique métier, des erreurs réduites à des chaînes et une configuration lue par `os.environ` à trente endroits. Ce chapitre condense le module 6 : organiser les couches, hiérarchiser les erreurs, valider la configuration, construire une CLI robuste et produire des logs exploitables.

## 2. L'intuition

> **À retenir** : les dépendances vont vers l'intérieur (`entrypoints → application → domain`, adaptateurs vers le domaine) ; une hiérarchie d'erreurs et des codes de sortie documentés font partie du contrat ; la configuration se charge et se valide au démarrage ; les résultats machine et les logs ne partagent pas le même flux ; un secret ne doit apparaître ni dans un `repr`, ni dans un log, ni dans un message d'erreur ; les sorties importantes s'écrivent atomiquement.

## 3. La construction mentale

![Carte du chapitre : Module 6 : Structure, configuration, CLI, erreurs et logs](assets/parcours/06-structure-config-cli.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **7.1 Couches, imports et injection de dépendances**
- **7.2 Hiérarchie d'erreurs, causes et codes de sortie**
- **7.3 Configuration, CLI et logs structurés**
- **7.4 Sortie atomique, pipeline et arrêt propre**

## 4. Le mécanisme réel

### 7.1 Couches, imports et injection de dépendances

Une architecture simple sépare quatre rôles. Le **domaine** porte les valeurs et règles métier pures ; l'**application** orchestre un cas d'usage ; les **adaptateurs** traduisent vers un fichier, une API, une base ou un sous-processus ; les **points d'entrée** (CLI, serveur HTTP, tâche planifiée) analysent une requête ou des arguments et appellent l'application. La **règle de dépendance** oriente les imports vers l'intérieur : le domaine ne connaît ni `argparse`, ni `requests`, ni `pandas`, ni la base. Les adaptateurs implémentent des interfaces définies par l'application, ce qui permet de remplacer un fichier par une API ou un faux en mémoire sans réécrire le métier. Pour un petit script, un seul module peut suffire ; dès qu'il y a deux sources de données et des tests, cette séparation paie.

Le layout `src/` évite d'importer accidentellement le dossier local au lieu du paquet installé et encourage à tester le paquet tel qu'il sera distribué. Un fichier `__init__.py` doit rester minimal : pas d'import de tous les sous-modules, pas de code exécuté au chargement. Un **cycle d'imports** apparaît quand deux modules s'importent mutuellement ; déplacez les types partagés dans un module bas, inversez la dépendance avec une interface, ou utilisez `TYPE_CHECKING` pour les imports destinés aux seules annotations. `TYPE_CHECKING` ne masque pas un vrai cycle à l'exécution : il ne sert qu'aux types.

L'**injection de dépendances** ne demande pas de framework : passez les collaborateurs en paramètres, par exemple `ingest(path, repository, logger, settings)`. Une fonction qui instancie `Repository()` en interne est difficile à tester et dépend de l'état global. Pour les cas simples, des `Protocol` décrivent les interfaces et un faux objet en mémoire remplace le fichier ou la base dans les tests. Évitez les singletons globaux et les objets de configuration mutables partagés : ils rendent les tests dépendants de l'ordre et compliquent la concurrence.

### 7.2 Hiérarchie d'erreurs, causes et codes de sortie

Définissez une exception de base par application (`OrdersError`) et des sous-classes par catégorie (`ConfigError`, `InputError`, `NotFoundError`, `TransientError`, `InvalidOrderError`). Les couches basses lèvent des erreurs précises ; les couches hautes les traduisent en message utilisateur ou en code de sortie. Un `except Exception: pass` masque les bugs ; si vous devez nettoyer une ressource, utilisez `try/finally` ou un gestionnaire de contexte. Pour préserver la cause d'une erreur traduite, `raise NouvelleErreur("contexte") from exc` renseigne `__cause__` et conserve la chaîne de diagnostic. Sans `from`, Python attache quand même l'exception implicite dans `__context__` ; `raise ... from None` masque l'affichage du contexte tout en le conservant en mémoire. Utilisez `from exc` par défaut et `from None` seulement quand la cause est un détail d'implémentation sans intérêt pour l'appelant. Ne faites jamais `except BaseException` : cela intercepterait `KeyboardInterrupt`, `SystemExit` et `asyncio.CancelledError`, qui doivent se propager pour que l'arrêt et l'annulation fonctionnent.

Une CLI doit mapper les erreurs vers des **codes de sortie** documentés et testés : `0` pour un succès, `1` pour une erreur applicative attendue (fichier invalide, validation), `2` pour une erreur d'usage ou de configuration (souvent produit par `argparse`), éventuellement `3` pour une erreur temporaire. Le code de sortie fait partie du contrat d'automatisation ; ne changez pas sa signification sans raison. Pour une validation par lot, décidez explicitement si la CLI continue, produit un résumé et sort en `1`, ou s'arrête à la première erreur : les deux choix sont valables mais doivent être documentés et testés. Les messages doivent être **actionnables** : « ligne 42 : quantity doit être > 0 » permet d'agir, « invalid input » oblige à lire le code. Ajoutez un identifiant de corrélation pour les erreurs techniques et affichez la trace complète seulement en mode debug ou dans les logs internes.

### 7.3 Configuration, CLI et logs structurés

La **configuration** regroupe tout ce qui change selon l'environnement : chemins, URLs, niveaux de log, limites, timeouts, secrets. Elle ne doit être ni codée en dur ni lue au hasard dans chaque fonction. Chargez-la une fois au démarrage dans un objet typé et validé avec `pydantic-settings`, puis injectez-la. La précédence est déterministe : arguments d'instanciation, puis variables d'environnement, puis fichier `.env`, puis secrets montés en fichiers, puis valeurs par défaut. Le préfixe (`env_prefix="APP_"`) évite les collisions entre applications et le séparateur `__` mappe une variable vers un sous-modèle. En production, préférez les variables d'environnement ou un gestionnaire de secrets ; gardez `.env` pour le développement local. Une configuration invalide doit échouer au démarrage avec un message clair désignant le champ fautif, sans révéler sa valeur si elle est secrète.

Pour une **CLI** simple, `argparse` suffit et n'ajoute aucune dépendance. Pour des sous-commandes, de la complétion ou une aide colorée, `typer` ou `click` sont pratiques mais doivent être ajoutés consciemment et épinglés. Quelle que soit la bibliothèque, gardez la logique dans un service testable et limitez la couche CLI à l'analyse des arguments, l'appel du cas d'usage, le formatage de la sortie et le mapping des erreurs vers les codes de sortie. Séparez les flux : les résultats lisibles par une machine vont sur `stdout` (JSON ou CSV stable), les avertissements, les logs et les erreurs sur `stderr`. Sans cette séparation, rediriger `stdout` vers un fichier capture aussi les logs et corrompt le format.

Les **logs structurés** décrivent un événement par des champs stables (niveau, message, identifiant de corrélation, compteurs, durée) plutôt qu'une phrase concaténée. Le module `logging` organise les loggers en arbre par nom pointé (`orders.ingest` est enfant de `orders`) ; un enregistrement passe au logger puis, sauf `propagate=False`, aux handlers de ses ancêtres. Ajouter un handler au logger racine et un autre sur un enfant sans couper la propagation produit des lignes en double. Configurez les handlers au point d'entrée ou via `dictConfig`, créez un logger par module avec `logging.getLogger(__name__)`, et n'appelez pas `basicConfig()` à l'import d'une bibliothèque. Utilisez le formatage paresseux (`logger.info("ligne %s rejetee", line_no)`) plutôt qu'une f-string, qui est évaluée même quand le niveau est désactivé ; pour un debug coûteux, testez `logger.isEnabledFor(logging.DEBUG)`. Attention à `extra` : les clés standard comme `name` ou `msg` sont réservées et une collision lève `KeyError` ; préférez un sous-dictionnaire `extra_fields`.

Les niveaux doivent rester signifiants : une ligne invalide rejetée est un `warning` ou une métrique, pas un `critical` ; une panne d'ingestion est une `error` ; un démarrage normal est une `info`. Ne journalisez jamais un secret, un mot de passe, un jeton, le corps brut d'une requête ou des données personnelles inutiles. Pour une erreur de validation, loggez `loc`, `type` et un identifiant de corrélation sans recopier l'entrée. Un log qui contient un secret reste une fuite même s'il est interne.

### 7.4 Sortie atomique, pipeline et arrêt propre

Une CLI bien élevée respecte trois contrats : le code de sortie, le flux et l'encodage. Écrivez explicitement en UTF-8 (`encoding="utf-8"`, éventuellement `sys.stdout.reconfigure(encoding="utf-8")` si la locale est exotique) et utilisez `newline=""` avec le module `csv` pour éviter les doubles retours à la ligne. Si le processus aval ferme le tube (`orders export | head -n 1`), Python lève `BrokenPipeError` à l'écriture : attrapez-la pour sortir proprement sans trace intimidante, et videz les tampons aux points importants.

Un fichier de sortie partiel est souvent pire qu'une absence de fichier : un consommateur peut lire un JSON tronqué ou un Parquet incomplet. Écrivez dans un fichier temporaire du **même répertoire** (même système de fichiers), fermez-le, forcez la synchronisation si la durabilité compte, puis remplacez la cible avec `os.replace`. En cas d'exception, supprimez le temporaire dans un `finally` ou un `except BaseException` qui relance. Pour de gros lots, préférez plusieurs partitions ou un manifeste pointant la version complète plutôt qu'un fichier unique réécrit. L'écriture atomique ne protège pas seulement des coupures : elle empêche aussi un lecteur concurrent de voir un état intermédiaire incohérent.

Sur `SIGTERM` ou `KeyboardInterrupt`, laissez le nettoyage s'exécuter et retournez un code non nul documenté. Un arrêt brutal au milieu d'une écriture ne doit pas laisser de fichier final corrompu ; un processus qui ignore le signal ou n'a pas de point de contrôle peut être tué par `SIGKILL` après le délai de grâce. Pour tester la configuration, ne modifiez pas l'environnement global sans le restaurer : `monkeypatch.setenv` en pytest ou un `try/finally` évite qu'un test contamine les suivants. Testez aussi le cas invalide (`DEMO_BATCH_SIZE=0`) et vérifiez que l'instanciation lève une erreur pointant le champ avant tout effet de bord.

**Pièges** : écrire `except Exception: pass` autour d'une étape métier ; afficher la configuration complète dans un log ; lire `os.environ` dans chaque fonction ; mélanger résultats et diagnostics sur `stdout` ; laisser un fichier de sortie partiel après une erreur ; oublier de documenter les codes de sortie. Le réflexe : exceptions précises avec cause conservée, secrets masqués, configuration validée une fois au démarrage, logs structurés sur `stderr`, écriture atomique et gestion des signaux.

## 5. L'application

**Objectifs du chapitre**

- Organiser un projet Python en couches claires, sans cycles d'import et avec un point d'entrée unique.
- Concevoir une hiérarchie d'exceptions utile, préserver les causes et mapper les erreurs vers des codes de sortie.
- Charger et valider la configuration avec `pydantic-settings`, sans secret dans le code ni dans les logs.
- Construire une CLI robuste avec `argparse` (ou `typer`), des logs structurés et une séparation propre des responsabilités.
- Réaliser l'atelier : une CLI configurée qui ingère un fichier JSONL, journalise et retourne un résumé exploitable.

**Mise en pratique guidée**

- **6.4 Atelier : CLI configurée, erreurs et journalisation** — lire un fichier JSONL, valider les commandes, journaliser en JSON, retourner un résumé et un code de sortie.

## 6. La vérification

1. Pourquoi le layout `src` est-il préféré pour un paquet distribué ?
2. Quelle est la règle de dépendance entre domaine, application et adaptateurs ?
3. Pourquoi ne faut-il pas afficher la trace complète d'une erreur à l'utilisateur final ?
4. Quels champs mettre dans un log structuré d'ingestion, et lesquels ne jamais y mettre ?
5. Pourquoi séparer `stdout` et `stderr` dans une CLI ?

> **À retenir**
> Un projet maintenable a des **couches** avec des dépendances orientées vers le domaine, une **configuration validée au démarrage**, des **erreurs typées** avec un code de sortie documenté et des **logs structurés** sans secrets. La CLI reste mince : elle analyse les arguments, appelle un cas d'usage et formate le résultat.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## 6.4 Atelier : CLI configurée, erreurs et journalisation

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
<!-- DETAIL:FIN -->
