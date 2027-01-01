# Module 9 : Architecture HFT et exploitation DevOps

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un moteur de trading à faible latence est un système distribué à l'intérieur d'une machine : réception marché, décodage, carnet, stratégie, risque, exécution, journalisation, supervision. La difficulté n'est pas seulement d'écrire une fonction rapide, mais de contenir la complexité : chaque état mutable a un propriétaire unique, les échanges se font par messages bornés, les défaillances sont détectées et le système peut être arrêté, rejoué ou réconcilié sans ambiguïté. Ce chapitre organise les briques des chapitres précédents en un système exploitable.

## 2. L'intuition

> **À retenir** : un état, un propriétaire ; une file, une borne et une politique ; un mode dégradé, une cause et un chemin de retour. Le build et la configuration sont versionnés, signés et reproductibles, les logs sont hors du hot path, et chaque défaillance a un runbook testé. L'exploitabilité fait partie de la performance : un moteur rapide qu'on ne peut ni diagnostiquer ni arrêter proprement est un risque, pas un atout.

## 3. La construction mentale

![Carte du chapitre : Module 9 : Architecture HFT et exploitation DevOps](assets/parcours/09-architecture-hft-devops-production.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Topologie single-writer et frontières**
- **Machines à états et modes dégradés**
- **Build, CI/CD, chaîne d'approvisionnement et configuration**
- **Observabilité, runbook, sécurité et tests de défaillance**

## 4. Le mécanisme réel

### Topologie single-writer et frontières

L'architecture **single-writer** est le principe central : le carnet appartient au thread de market data, la position au thread de risque ou d'exécution, la configuration est immuable après démarrage. Les autres threads ne modifient pas ces états directement ; ils envoient des commandes et reçoivent des événements. On élimine ainsi les verrous, les data races et les inversions d'ordre imprévisibles. La topologie type s'écrit comme une chaîne de boîtes reliées par des flèches, chaque flèche étant une file **bornée** avec un producteur et un consommateur identifiés :

```text
[Flux A] [Flux B] -> [Gateway] --SPSC--> [Market data / carnet]
                                            |
                                            +--SPSC--> [Stratégie]
                                                           |
                                                           +--SPSC--> [Risque]
                                                                          |
                                                                          +--SPSC--> [Exécution] -> [Venue]
                                                                          |
                                                                          +--> [Kill switch / audit]
```

Les commandes d'administration (kill switch, pause, snapshot, rechargement de configuration) passent par une file dédiée et sont appliquées par le thread propriétaire de l'état concerné. Le journal de décisions et le thread de télémétrie sont **hors du chemin critique** : ils reçoivent des copies, des compteurs ou des échantillons et ne bloquent jamais la production. Les flèches ne doivent pas former de cycle de files, sinon un blocage ou une file pleine peut geler le système ; chaque flèche a un budget de latence et une politique explicite quand la file est pleine (rejet, backpressure, arrêt, mode dégradé).

Les règles de conception se retiennent en une liste : un état mutable, un propriétaire ; aucune allocation après le démarrage ; files bornées avec politique de rejet ; pas de verrou dans le hot path (si inévitable, borné et mesuré) ; tout message validé et idempotent ; toute décision traçable (identifiant, séquence, horodatage, version de configuration) ; le mode dégradé est un état de première classe. Une file non bornée est un piège classique : sous surcharge, elle consomme toute la mémoire et introduit un délai non borné, alors qu'un rejet explicite préserve le déterminisme et la visibilité. De même, un journal synchrone dans le hot path transforme une rafale de marché en pause disque.

Un budget de latence par étage clarifie les arbitrages : par exemple 20 µs pour la réception et le décodage, 10 µs pour la mise à jour du carnet et la décision, 5 µs pour le risque et la sérialisation de l'ordre, le reste pour le réseau et la marge. Ces chiffres sont illustratifs et se mesurent ; leur rôle est de rendre explicite ce que chaque composant peut dépenser et de détecter l'étage qui dépasse. Sans budget, toute optimisation est locale et le bout en bout reste imprévisible.

### Machines à états et modes dégradés

Un moteur doit avoir des états explicites : `Init`, `Warmup`, `Running`, `Degraded`, `Halted`, `Reconciling`. Une transition invalide est refusée, journalisée et exposée en métrique, pas ignorée. Les transitions attendues : `Init -> Warmup -> Running` ; `Running -> Degraded` ou `Halted` ; `Degraded -> Running` ou `Halted` ; `Halted -> Reconciling` ; `Reconciling -> Warmup` ou `Halted`. Le kill switch ne « tue » pas le thread : il fait passer l'état à `Halted`, bloque les nouveaux ordres, autorise les annulations et la réconciliation, et exige une action explicite pour reprendre.

Une machine à états se code avec une `enum class` et une fonction `transition(EngineState& courant, EngineState cible)` qui rend `true` si la transition est autorisée. `enum class` empêche les conversions implicites vers un entier ; un `switch` exhaustif (avec un cas par défaut de diagnostic) convertit l'état en `std::string_view` sans allocation. Chaque transition doit être testée : on vérifie qu'une transition légale met l'état à jour et qu'une transition illégale le laisse inchangé et rend `false`. En production, chaque transition émet un événement horodaté avec la cause et la version de configuration, sans écrire de log synchrone dans le hot path.

Le mode `Degraded` doit nommer sa cause et sa condition de retour : carnet incomplet (gap non résolu), flux B absent, horloge non synchronisée, risque en mode conservateur, file saturée. Un carnet incomplet peut autoriser la télémétrie et la réconciliation mais interdire les nouvelles décisions ; un flux absent peut déclencher un basculement sur un flux de secours ou un arrêt propre. La règle : le mode dégradé ne doit jamais produire d'ordre non contrôlé ni de blocage définitif ; il alerte et permet une reprise explicite. Le test de défaillance correspondant injecte un gap, un flux coupé, une file pleine, un disque plein ou une horloge dérivée, et vérifie que le système entre dans un état connu, alerte et se rétablit.

### Build, CI/CD, chaîne d'approvisionnement et configuration

La chaîne de livraison doit répondre à quatre questions : qui a construit quoi, à partir de quelle source, avec quels outils, et comment le vérifier. Les pratiques : un **build hermétique** (image ou environnement épinglé, dépendances verrouillées, aucun téléchargement silencieux pendant la compilation) ; une CI multi-configurations (Release, Debug+ASan/UBSan, TSan, analyse statique, tests, fuzzing court, benchmark dédié) ; la **reproductibilité** (`SOURCE_DATE_EPOCH`, chemins normalisés, compilateur et libc figés, hashes comparés) ; un **SBOM** généré au build et archivé avec l'artefact ; une **signature** de l'artefact et publication du hash ; une séparation des rôles (une PR non fiable ne peut ni lire les secrets de production ni publier) ; une rétention des symboles de debug dans un paquet séparé et des versions déployées.

Le pipeline se lit de gauche à droite : commit, lint et format, build Release, tests, ASan/UBSan, TSan, benchmark sur runner dédié contre baseline, génération du SBOM, packaging, signature, staging, canary ou paper trading, production avec rollback prêt. Un échec à n'importe quelle étape arrête le pipeline avant publication (*fail fast*). Le job de publication tourne sur une branche protégée et vérifie la signature avant de déployer ; le déploiement progressif (canary sur une fraction du trafic) permet de détecter une régression avant l'exposition complète. Un **rollback** n'est crédible que s'il a été testé et si l'artefact précédent est encore disponible et vérifié.

La **configuration** est traitée comme du code : versionnée, validée au démarrage (schéma, bornes, cohérence), avec un hash inclus dans les logs, les événements et les décisions. Un fichier de configuration invalide doit empêcher le démarrage, pas produire un moteur à demi configuré. Les secrets ne vont ni dans le binaire ni dans un fichier lisible par tous ; on utilise un coffre ou un agent d'identité et on charge les secrets en mémoire verrouillée si nécessaire. Un changement de configuration doit être réversible sans reconstruire le binaire. Le couplage entre version du binaire, version de configuration et hash d'artefact est ce qui rend un incident reproductible.

Un exemple de configuration validée : un fichier TOML ou YAML contient les instruments autorisés, les seuils de stratégie, les limites de risque, les capacités de files et les chemins de flux. Au démarrage, un schéma vérifie les types et les clés inconnues, puis des contrôles de cohérence vérifient les bornes (`max_position > 0`, `max_notional >= max_position × prix_max`, `taux de messages > 0`, limites de débit cohérentes entre elles). Un hash canonique de la configuration est calculé, journalisé et inclus dans chaque décision ; un rechargement à chaud n'est accepté que par le thread propriétaire et seulement pour les paramètres déclarés rechargables. Le déploiement suit des gates : build signé, tests verts, benchmark sous le seuil, configuration relue, canary sur une fraction du trafic ou paper trading, puis passage complet avec rollback prêt. Chaque gate a un responsable et une trace.

### Observabilité, runbook, sécurité et tests de défaillance

L'observabilité combine trois signaux : des **métriques** (latences par étage p50/p99/p99.9 et taux de dépassement du budget, occupations et rejets des files SPSC, gaps de séquence, doublons, messages invalides, état du carnet complet ou incomplet, dérive de position, ordres en vol, état du kill switch et des reconnexions, CPU par cœur, migrations, IRQ, fréquence, page faults, mémoire, latence disque, version et hash de l'artefact) ; des **logs structurés et bornés** (erreurs, changements d'état, décisions échantillonnées, sans secrets, avec rotation et débit limité) ; des **traces ou journaux de rejeu** permettant de reconstruire une décision. Les logs ne doivent jamais bloquer le hot path : ring buffer asynchrone, thread dédié, échantillonnage.

Le **runbook** d'incident suit une séquence : qualifier l'impact, la date de début et les métriques concernées ; sécuriser (kill switch si un risque de trading existe, préserver les journaux) ; collecter sans aggraver ; identifier la couche (réseau, horloge, mémoire, code, configuration) ; tester une hypothèse à la fois ; corriger ou revenir en arrière ; puis rédiger un post-mortem sans recherche de faute. Un runbook est un document opérationnel testé, pas une liste de vœux : chaque commande qu'il contient doit avoir été exécutée sur un environnement de test.

Les menaces principales sont les entrées réseau malformées, les dépendances compromises, les binaires non signés, les secrets exposés, les accès administrateur trop larges, les logs contenant des données sensibles et la configuration erronée. Les mesures correspondantes : valider toutes les entrées et fuzzer les parseurs ; compiler avec les protections adaptées et exécuter ASan/UBSan/TSan en CI ; limiter les privilèges du processus, isoler les cœurs et les interfaces, utiliser seccomp ou les capabilities si le contexte le permet ; vérifier les dépendances (hash, licences, vulnérabilités) ; signer et vérifier les artefacts ; tester les défaillances (perte de flux, gap, dérive d'horloge, disque plein, mémoire épuisée, file pleine, kill switch, redémarrage avec snapshot, rejeu). Un test de défaillance réussi ne produit jamais d'ordre non contrôlé, de fuite mémoire, de blocage définitif ou de corruption d'état : le système entre dans un mode connu, alerte et permet une reprise explicite.

## 5. L'application

**Objectifs du chapitre**

- Concevoir une architecture single-writer où chaque état a un propriétaire clair.
- Définir les frontières, les files, les timeouts et les modes dégradés d'un moteur HFT.
- Industrialiser le build, la livraison et l'exploitation : CI/CD, artefacts, configuration, secrets, observabilité, rollback.
- Préparer les incidents : kill switch, rejeu, réconciliation, runbook et tests de défaillance.
- Sécuriser le code, les dépendances et la chaîne d'outils sans sacrifier la performance.

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Pourquoi un seul thread doit-il posséder le carnet d'ordres ?
2. Pourquoi une file de messages doit-elle être bornée et avoir une politique de rejet ?
3. Quels sont les avantages et limites d'un log asynchrone dans le hot path ?
4. Pourquoi un binaire reproductible et signé facilite-t-il un incident ?
5. Citez trois tests de défaillance indispensables avant la production.

<details>
<summary>Réponses</summary>

1. Pour éviter les data races, les verrous et les ordres d'application imprévisibles ; le thread propriétaire applique les messages séquentiellement et publie un état cohérent.
2. Une file non bornée peut consommer toute la mémoire et créer un délai non borné ; une politique explicite (rejet, backpressure, mode dégradé) préserve le déterminisme et la visibilité.
3. Il réduit la latence du hot path comparé à une écriture disque synchrone, mais introduit une file à borner, un risque de perte en cas de crash et une consommation CPU ; les logs doivent être échantillonnés, structurés et sans secrets.
4. On peut reproduire exactement l'artefact, vérifier son origine et sa conformité, comparer le binaire en incident et revenir à une version connue en confiance.
5. Par exemple : perte/gap de flux market data, file pleine ou saturation, kill switch et reprise avec réconciliation, épuisement mémoire, redémarrage avec snapshot/rejeu. Toute réponse cohérente avec trois scénarios réels est acceptée.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Concevoir une architecture single-writer où chaque état a un propriétaire clair.
> - Définir les frontières, les files, les timeouts et les modes dégradés d'un moteur HFT.
> - Industrialiser le build, la livraison et l'exploitation : CI/CD, artefacts, configuration, secrets, observabilité, rollback.
> - Préparer les incidents : kill switch, rejeu, réconciliation, runbook et tests de défaillance.
> - Sécuriser le code, les dépendances et la chaîne d'outils sans sacrifier la performance.

**Durée** : 4 h · **Prérequis** : modules 1 à 8.

## 9.0 Comprendre les concepts

**Prérequis et vocabulaire.** Il faut avoir assimilé les modules 1 à 8 : propriété, files SPSC, atomics, réseau, parsing et mesure. Vocabulaire d'architecture : *single-writer* (un seul thread modifie chaque état), *topologie* (comment les composants et threads s'enchaînent), *frontière* (interface stable entre deux composants), *file bornée* (capacité maximale explicite), *backpressure* (ralentir le producteur quand la file est pleine), *mode dégradé* (`Degraded`, fonctionnement sûr avec une capacité réduite), *kill switch* (blocage des nouveaux ordres), *idempotence* (rejouer un message ne change pas le résultat final), *réconciliation* (comparer état local et état réel), *snapshot* (copie cohérente de l'état), *rejeu* (reconstruire l'état depuis un journal d'entrées), *runbook* (procédure d'exploitation en incident), *SBOM* (*Software Bill of Materials*, inventaire des dépendances), *rollback* (retour à une version antérieure) et *canary* (déploiement progressif sur une fraction du trafic). Le module 8 a fourni les mesures ; ce module organise les composants en un **système exploitable**.

Un moteur de trading à faible latence est un système distribué à l'intérieur d'une machine : réception marché, décodage, carnet, stratégie, risque, exécution, journalisation et supervision. La difficulté n'est pas seulement d'écrire une fonction rapide, mais de **contenir la complexité** : un seul thread doit posséder chaque état mutable, les échanges se font par messages bornés, les défaillances sont détectées et le système peut être arrêté ou rejoué sans ambiguïté.

L'architecture **single-writer** est le principe central : le carnet appartient au thread de market data, la position au thread de risque/exécution, la configuration est immuable après démarrage. Les autres threads ne modifient pas ces états directement ; ils envoient des commandes et reçoivent des événements. On élimine ainsi les verrous, les data races et les inversions d'ordre imprévisibles.

Le volet **DevOps** prolonge cette rigueur : un binaire reproductible, des tests automatisés, une CI qui exécute sanitizers et analyse statique, un benchmark de non-régression, un artefact signé accompagné d'un SBOM, une configuration versionnée, un déploiement progressif, des métriques et des logs bornés, un runbook et un rollback testé. En HFT, le déploiement est un événement à risque : une erreur de configuration ou un binaire non testé peut envoyer des ordres réels.

## 9.1 Topologie d'un moteur didactique

```text
[Feed A] [Feed B]          [Admin / contrôle]
    │         │                    │
    ▼         ▼                    ▼
[Gateway réseau] ──SPSC──▶ [Thread market data / carnet]
                                  │
                                  ├─SPSC─▶ [Thread stratégie]
                                  │              │
                                  │              ├─SPSC─▶ [Thread risque]
                                  │              │              │
                                  │              │              ├─SPSC─▶ [Thread exécution] ──▶ [Venue]
                                  │              │              │
                                  │              │              └─▶ [Kill switch / audit]
                                  │              └─▶ [Journal de décisions]
                                  └─▶ [Thread télémétrie / snapshots]
```

Chaque flèche est un canal borné avec un producteur et un consommateur identifiés. Les commandes admin (kill switch, pause, snapshot, rechargement de configuration) passent par une file dédiée et sont validées par le thread propriétaire de l'état. Le thread de télémétrie agrège des compteurs et des histogrammes sans jamais bloquer le hot path : il lit des copies ou des buffers dédiés.

**Règles de conception** :

- un état mutable, un propriétaire ;
- pas d'allocation après la phase de démarrage ;
- files bornées avec politique explicite quand elles sont pleines (rejet, backpressure, arrêt) ;
- pas de verrou dans le hot path ; si un verrou est inévitable, il est borné et mesuré ;
- tout message est validé et idempotent ;
- toute décision est traçable (identifiant, séquence, horodatage, version de configuration) ;
- le mode dégradé est un état de première classe, pas une exception.

**Lecture du schéma de topologie.** Lisez chaque flèche comme un canal **borné** avec un producteur et un consommateur identifiés. La gateway réseau reçoit les flux A et B et publie des messages vers le thread market data par une file SPSC : un seul producteur (la gateway) et un seul consommateur (market data). Le thread market data **possède** le carnet ; il ne le partage avec personne. Il publie ensuite des événements vers le thread stratégie par une autre SPSC, qui publie des décisions vers le risque, qui publie des ordres validés vers l'exécution. Les commandes admin (kill switch, pause, snapshot, rechargement de configuration) ne modifient pas les états directement : elles entrent par une file dédiée et sont appliquées par le thread propriétaire de l'état concerné, ce qui évite une data race et rend l'ordre des transitions explicite. Le journal de décisions et le thread de télémétrie sont **hors du chemin critique** : ils reçoivent des copies, des compteurs ou des échantillons et ne bloquent jamais la production. Les flèches ne doivent pas former de cycle de dépendances de files (sinon un blocage ou une file pleine peut geler le système) ; prévoyez un budget de latence et une politique de rejet pour chaque flèche.

## 9.2 Machines à états et modes dégradés

Un moteur doit avoir des états explicites : `Init`, `Warmup`, `Running`, `Degraded`, `Halted`, `Reconciling`. Une transition invalide doit être refusée, pas ignorée. Le kill switch ne fait pas seulement « arrêter le thread » : il bloque les nouveaux ordres, autorise les annulations et la réconciliation, et exige une action explicite pour reprendre.

```cpp
#include <iostream>
#include <string_view>

enum class EngineState { Init, Warmup, Running, Degraded, Halted, Reconciling };

static std::string_view nom(EngineState s) {
    switch (s) {
        case EngineState::Init: return "Init";
        case EngineState::Warmup: return "Warmup";
        case EngineState::Running: return "Running";
        case EngineState::Degraded: return "Degraded";
        case EngineState::Halted: return "Halted";
        case EngineState::Reconciling: return "Reconciling";
    }
    return "?";
}

static bool transition(EngineState& state, EngineState next) {
    switch (state) {
        case EngineState::Init: return next == EngineState::Warmup && (state = next, true);
        case EngineState::Warmup: return next == EngineState::Running && (state = next, true);
        case EngineState::Running:
            if (next == EngineState::Degraded || next == EngineState::Halted) { state = next; return true; }
            return false;
        case EngineState::Degraded:
            if (next == EngineState::Running || next == EngineState::Halted) { state = next; return true; }
            return false;
        case EngineState::Halted:
            if (next == EngineState::Reconciling) { state = next; return true; }
            return false;
        case EngineState::Reconciling:
            if (next == EngineState::Warmup || next == EngineState::Halted) { state = next; return true; }
            return false;
    }
    return false;
}

int main() {
    EngineState s = EngineState::Init;
    transition(s, EngineState::Warmup);
    transition(s, EngineState::Running);
    transition(s, EngineState::Halted);
    transition(s, EngineState::Reconciling);
    std::cout << nom(s) << "\n";
    return 0;
}
```

**Lecture guidée du code de transition.** `enum class EngineState` limite les états à six valeurs nommées ; toute valeur est comparée avec `EngineState::...`, jamais avec un entier nu. `nom(EngineState s)` convertit l'état en `std::string_view` (une vue sur une chaîne littérale, sans allocation) via un `switch` couvrant tous les cas ; le `return "?";` final n'est atteint que si un entier invalide était forcé dans l'énumération, ce qui est utile pour le diagnostic. `transition(EngineState& state, EngineState next)` reçoit l'état **par référence** (elle doit le modifier) et l'état cible par valeur ; elle rend `true` si la transition est autorisée. Dans `case EngineState::Init: return next == EngineState::Warmup && (state = next, true);`, l'opérateur `&&` court-circuite : l'assignation `state = next` n'a lieu que si `next == Warmup`, puis l'opérateur virgule évalue l'assignation, jette sa valeur et rend `true`. C'est correct mais dense : les cas suivants utilisent des `if` explicites, plus faciles à relire et à déboguer ; en production, préférez la forme `if (next == ...) { state = next; return true; } return false;`. Le code refuse les transitions non listées : `Running` accepte `Degraded` ou `Halted`, `Degraded` accepte `Running` ou `Halted`, `Halted` n'accepte que `Reconciling`, `Reconciling` accepte `Warmup` ou `Halted`. Dans `main`, la séquence `Init -> Warmup -> Running -> Halted -> Reconciling` est valide et l'état final est `Reconciling`, affiché par le programme :

```text
Reconciling
```

Les transitions doivent être testées, journalisées et exposées en métrique. Un `Degraded` peut signifier « carnet incomplet », « flux B absent », « horloge non synchronisée » ou « risque en mode conservateur » ; le mode doit nommer la cause et la condition de retour à `Running`.

## 9.3 Build, CI/CD et chaîne d'approvisionnement

La chaîne de livraison d'un binaire HFT doit répondre à quatre questions : **qui a construit quoi, à partir de quelle source, avec quels outils, et comment le vérifier**. Pratiques recommandées :

- **Build hermétique** : image ou environnement de build épinglé, dépendances verrouillées, pas de téléchargement silencieux pendant la compilation.
- **CI multi-configurations** : Release, Debug+ASan/UBSan, TSan, analyse statique, tests, fuzzing court, benchmark dédié.
- **Reproductibilité** : `SOURCE_DATE_EPOCH`, chemins normalisés, compilateur et libc figés ; comparez les hashes de deux builds.
- **SBOM** : inventaire des composants (bibliothèques, versions, licences) généré au build et archivé avec l'artefact.
- **Signature** : artefact signé et hash publié ; le déploiement vérifie la signature avant installation.
- **Séparation des rôles** : une PR non fiable ne peut pas lire les secrets de production ni publier un artefact.
- **Rétention** : conserver les symboles de debug séparément (paquet debug) et les artefacts des versions déployées.

Un pipeline réaliste :

```text
commit → lint/format → build Release → tests → ASan/UBSan → TSan →
benchmark (runner dédié, baseline) → SBOM → package → signature → staging →
canary/paper trading → production avec rollback prêt
```

**Lecture du pipeline.** Le flux se lit de gauche à droite : le `commit` déclenche `lint/format` (style, analyse statique), puis `build Release` produit l'artefact optimisé, `tests` vérifie la correction, `ASan/UBSan` et `TSan` sont des builds séparés (ils ne se cumulent pas et ne servent pas aux mesures), `benchmark` s'exécute sur un runner dédié contre une baseline, `SBOM` inventorie les dépendances du binaire, `package` l'archive, `signature` scelle le hash, `staging` puis `canary/paper trading` exposent progressivement, et `production avec rollback prêt` n'est atteinte qu'après ces gates. Un échec à n'importe quelle étape arrête le pipeline avant publication : c'est le principe de *fail fast*. Les secrets de signature ne sont accessibles qu'aux jobs de publication sur une branche protégée ; le job de PR ne peut que construire et tester.

**Configuration** : traitez la configuration comme du code versionné, validée au démarrage (schéma, bornes, cohérence), avec un hash inclus dans les logs et les événements. Ne mettez jamais de secret dans le binaire ou dans un fichier world-readable ; utilisez un coffre ou un agent d'identité et chargez les secrets en mémoire verrouillée si nécessaire. Un changement de configuration doit être réversible sans reconstruire le binaire.

## 9.4 Observabilité, logs et exploitation

L'observabilité d'un moteur HFT combine trois signaux : métriques (latences par étage, files, rejets, gaps, kills, CPU, mémoire, IRQ), logs structurés et bornés (erreurs, changements d'état, décisions échantillonnées), et traces/rejeu (événements horodatés permettant de reconstruire une décision). Les logs ne doivent jamais écrire de secret ni bloquer le hot path : préférez un ring buffer asynchrone avec un thread dédié, un taux d'échantillonnage et une rotation.

Dashboards et alertes minimales :

- latence tick-to-trade p50/p99/p99.9 et taux de dépassement du budget ;
- occupations des files SPSC et rejets ;
- gaps de séquence, doublons, messages invalides ;
- état du carnet (complet/incomplet), dérive de position, ordres en vol ;
- état du kill switch, mode dégradé, reconnexions ;
- CPU par cœur, migrations, IRQ, fréquence, page faults, mémoire, latence disque ;
- erreurs de build/déploiement, version et hash de l'artefact.

**Runbook d'incident** : qualifier (impact, depuis quand, quelle métrique), sécuriser (kill switch si risque de trading, préserver les journaux), collecter sans aggraver, identifier la couche (réseau, horloge, mémoire, code, configuration), tester une hypothèse à la fois, corriger ou rollback, puis post-mortem sans recherche de faute.

## 9.5 Sécurité et tests de défaillance

Les menaces principales : entrées réseau malformées, dépendances compromises, binaires non signés, secrets exposés, accès administrateur trop large, logs contenant des données sensibles, configuration erronée. Mesures :

- valider toutes les entrées et faire du fuzzing sur les parseurs (libFuzzer/AFL++) ;
- compiler avec les protections adaptées, exécuter ASan/UBSan/TSan en CI, activer `-D_FORTIFY_SOURCE=3` si compatible avec la performance ;
- limiter les privilèges du processus, isoler les cœurs et les interfaces réseau, utiliser seccomp/capabilities si le contexte le permet ;
- vérifier les dépendances (hash, licences, vulnérabilités) et verrouiller les versions ;
- signer et vérifier les artefacts avant déploiement ;
- tester les défaillances : perte de flux, gap, horloge en dérive, disque plein, mémoire épuisée, file pleine, kill switch, redémarrage avec snapshot, rejeu.

Un test de défaillance réussi ne doit jamais produire d'ordre non contrôlé, de fuite mémoire, de blocage définitif ou de corruption d'état. Le système doit entrer dans un mode connu, alerter et permettre une reprise explicite.

## 9.6 Vérifiez votre compréhension

1. Pourquoi un seul thread doit-il posséder le carnet d'ordres ?
2. Pourquoi une file de messages doit-elle être bornée et avoir une politique de rejet ?
3. Quels sont les avantages et limites d'un log asynchrone dans le hot path ?
4. Pourquoi un binaire reproductible et signé facilite-t-il un incident ?
5. Citez trois tests de défaillance indispensables avant la production.

**Éléments de réponse**

1. Pour éviter les data races, les verrous et les ordres d'application imprévisibles ; le thread propriétaire applique les messages séquentiellement et publie un état cohérent.
2. Une file non bornée peut consommer toute la mémoire et créer un délai non borné ; une politique explicite (rejet, backpressure, mode dégradé) préserve le déterminisme et la visibilité.
3. Il réduit la latence du hot path comparé à une écriture disque synchrone, mais introduit une file à borner, un risque de perte en cas de crash et une consommation CPU ; les logs doivent être échantillonnés, structurés et sans secrets.
4. On peut reproduire exactement l'artefact, vérifier son origine et sa conformité, comparer le binaire en incident et revenir à une version connue en confiance.
5. Par exemple : perte/gap de flux market data, file pleine ou saturation, kill switch et reprise avec réconciliation, épuisement mémoire, redémarrage avec snapshot/rejeu. Toute réponse cohérente avec trois scénarios réels est acceptée.
<!-- DETAIL:FIN -->
