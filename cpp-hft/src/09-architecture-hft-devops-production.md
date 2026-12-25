# Module 9 — Architecture HFT et exploitation DevOps

> **Objectifs**
>
> - Concevoir une architecture single-writer où chaque état a un propriétaire clair.
> - Définir les frontières, les files, les timeouts et les modes dégradés d'un moteur HFT.
> - Industrialiser le build, la livraison et l'exploitation : CI/CD, artefacts, configuration, secrets, observabilité, rollback.
> - Préparer les incidents : kill switch, rejeu, réconciliation, runbook et tests de défaillance.
> - Sécuriser le code, les dépendances et la chaîne d'outils sans sacrifier la performance.

**Durée** : 4 h · **Prérequis** : modules 1 à 8.

## 9.0 Comprendre les concepts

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
