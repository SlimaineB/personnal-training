# Module 10 : Projet réel, mise en production et revue de code

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Les dix modules précédents fournissent des briques ; un projet réel les assemble et ajoute ce qui fait durer un système : migration progressive, mise en production réversible, observabilité, revue de code et gestion de la dette. Ce chapitre condense le module 10 et sert de synthèse aux choix d'ingénierie du cours.

## 2. L'intuition

> **À retenir** : on migre un legacy par caractérisation, coexistence contrôlée et retour arrière testé ; une comparaison se normalise et une tolérance se justifie ; un canari se dimensionne par le risque (règle de trois, intervalles de confiance) ; on construit une fois et on promeut l'artefact ; `readyz` précède l'entrée du trafic et `SIGTERM` déclenche un arrêt propre ; les changements de schéma suivent `expand/contract` ; SLI/SLO, budget d'erreur, runbook et alertes symptômes rendent le service exploitable ; la revue et les ADR organisent la dette et les décisions.

## 3. La construction mentale

![Carte du chapitre : Module 10 : Projet réel, mise en production et revue de code](assets/parcours/10-projet-reel-revue.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **11.1 Migrer un système legacy sans big bang**
- **11.2 Comparer sans faux positifs et dimensionner un canari**
- **11.3 Packager, déployer, observer et revenir en arrière**
- **11.4 Revue de code, ADR et gestion de la dette**

## 4. Le mécanisme réel

### 11.1 Migrer un système legacy sans big bang

Le **legacy** n'est pas forcément du mauvais code : c'est du code qui fonctionne, dont on dépend, et dont les contraintes ne sont pas toutes documentées. Le réécrire intégralement d'un coup est rarement la meilleure approche, car les comportements implicites (arrondis, fuseaux, cas limites, dépendances cachées) sont difficiles à retrouver. Les **tests de caractérisation** figent le comportement **actuel**, même imparfait, sur des échantillons réalistes : entrées, sorties, fichiers produits, codes de sortie. Ils servent de filet avant de refactorer ; on ne teste pas le comportement idéal, on capture ce qui ne doit pas changer. Pour un pipeline, conservez des jeux de données d'or (*golden files*) produits par l'ancien système et comparez-les aux sorties du nouveau après normalisation.

Plusieurs stratégies de migration se combinent. L'**étrangleur** (*strangler fig*) expose une façade et fait cohabiter l'ancien et le nouveau module ; on migre progressivement les cas d'usage, puis on supprime l'ancien. La **branche par abstraction** introduit une interface avec deux implémentations, ancienne et nouvelle, et un drapeau de configuration choisit l'actif. La **double écriture** ou **double lecture** écrit dans les deux systèmes et compare les résultats avant de basculer la lecture, en surveillant l'idempotence et les performances. La **parallélisation des lots** traite un petit pourcentage de données avec le nouveau pipeline, compare métriques et écarts, puis augmente progressivement. Dans tous les cas, préparez un **retour arrière** testé : un rollback jamais exécuté n'est qu'une intention.

La **migration de données** est souvent le point le plus risqué : sauvegarde vérifiée, script idempotent, répétition sur une copie, contrôle des volumes et des agrégats, période de lecture seule si nécessaire, rollback testé. Ne supprimez l'ancien système qu'après une période d'observation couvrant au moins un cycle métier complet (fin de mois, clôture comptable, pic saisonnier). Documentez le plan de bascule et les critères de succès avant de commencer, ainsi que les différences acceptées entre l'ancien et le nouveau : une correction de bug historique doit être décidée explicitement (compatibilité ou correction) et testée.

### 11.2 Comparer sans faux positifs et dimensionner un canari

Les tests de caractérisation perdent leur valeur si la comparaison produit trop de bruit : l'équipe finit par ignorer les écarts. **Normalisez** les sorties avant comparaison : triez les lignes par clé métier, excluez ou remplacez les identifiants générés et les horodatages d'exécution, fixez le fuseau en UTC, arrondissez les montants à l'unité du contrat, et documentez les champs volatils ignorés. Comparez d'abord les volumes et les totaux par groupe (région, statut, devise), puis les écarts ligne à ligne. Lorsqu'une différence est acceptée (par exemple une règle d'arrondi corrigée) enregistrez-la avec un identifiant, un propriétaire et une échéance dans une liste d'écarts connus, plutôt que de l'absorber dans une tolérance globale.

Une **tolérance** doit être justifiée par un type de différence précis (arrondi de change, par exemple) et non appliquée à tous les champs. Un comparateur qui traite une clé absente comme un total de zéro masque la différence entre « commande absente » et « commande à zéro » : rapportez séparément les clés manquantes, les montants divergents et les doublons, et faites échouer la comparaison si le nombre d'écarts non connus dépasse zéro. En **double lecture** sur un échantillon, journalisez le taux de divergence et ses catégories : 0,1 % sur 100 000 commandes donne 100 cas à inspecter, ce qui est gérable ; 5 % signale une différence de spécification à résoudre avant toute bascule. Ne comparez pas des systèmes qui ne voient pas le même lot au même moment : un décalage de fuseau ou de lot crée des faux positifs et peut masquer de vrais bugs.

Un **canari** (déploiement d'une fraction du trafic ou des lots sur la nouvelle version) se dimensionne par le risque, pas par un pourcentage intuitif. Un pourcentage ne dit rien sans taille d'échantillon : 1 % de 10 000 commandes donne 100 observations, insuffisant pour détecter une divergence rare de 0,5 %. L'incertitude d'une proportion observée `p` sur `n` échantillons est d'environ `1,96 × sqrt(p(1-p)/n)` à 95 % ; pour estimer `p = 1 %` avec une marge de 0,1 point, il faut environ `n = 1,96² × 0,01 × 0,99 / 0,001² ≈ 38 000` observations. Avec 1 000 observations, la marge est d'environ ±0,61 point, soit un intervalle de confiance d'environ `[0,39 % ; 1,61 %]`. Observer zéro divergence n'est pas une preuve d'absence de risque : la **règle de trois** donne une borne supérieure approximative à 95 % de `3/n`, soit 0,3 % pour 1 000 observations et 0,03 % pour 10 000. Ces calculs supposent des observations indépendantes et représentatives ; un canari qui reçoit des utilisateurs ou des marchands particuliers introduit un biais de sélection. Complétez par des alertes séquentielles pour les incidents rares et les dérives lentes, et fixez les critères d'arrêt avant de router le trafic : taux d'erreur, latence p95, taux de rejet métier, fraîcheur. Routez ensuite par paliers (1 %, 10 %, 100 %) assez longs pour couvrir un cycle de traitement.

### 11.3 Packager, déployer, observer et revenir en arrière

Un paquet se construit avec `uv build` : la **wheel** est l'artefact installable, le **sdist** la source. `pyproject.toml` déclare le nom, la version, les dépendances, le point d'entrée `[project.scripts]` et les éventuelles données statiques. Versionnez selon une convention claire (SemVer ou CalVer), tenez un changelog, construisez l'artefact en CI et **promouvez-le tel quel** entre environnements (*build once, deploy many*) : les environnements ne diffèrent que par la configuration injectée. Reconstruire un artefact différent par environnement rend le déploiement non reproductible. Testez la wheel dans un environnement neuf : c'est le meilleur moyen de détecter un fichier manquant ou une dépendance implicite.

Le déploiement dépend de la cible (CLI, job planifié, conteneur, service HTTP, fonction serverless), mais les principes restent proches du **12-factor** : configuration par environnement, logs sur la sortie standard, processus sans état, arrêt propre sur `SIGTERM`, timeouts, démarrage qui échoue vite si la configuration est invalide. Pour un job, évitez les écritures partiellement visibles : fichier temporaire puis renommage atomique, ou partition dédiée puis manifeste. Pour un service, exposez `/healthz` (le processus répond) et `/readyz` (les dépendances sont prêtes et le service peut recevoir du trafic). Ne faites pas dépendre `/healthz` de la base : une base lente déclencherait un redémarrage en boucle de tous les pods et aggraverait la panne. Sur `SIGTERM`, le service cesse d'accepter de nouvelles requêtes (`readyz` passe à faux), termine les opérations en cours jusqu'à une échéance, vide ses tampons, nettoie et sort avec un code cohérent. Par défaut, Python n'installe aucun gestionnaire pour `SIGTERM` : sans gestionnaire, le processus meurt immédiatement sans exécuter ses `finally`. Dans un conteneur, utilisez la forme `exec` pour que votre processus soit PID 1 et reçoive les signaux ; une forme shell peut les absorber et provoquer un `SIGKILL` après le délai de grâce.

Pour les changements de schéma sans interruption, appliquez le patron **expand/contract** : ajoutez d'abord la nouvelle colonne nullable ou avec une valeur par défaut ; déployez un code qui écrit les deux formats et lit l'ancien ; remplissez l'historique par lots ; basculez la lecture ; supprimez l'ancienne colonne dans une version ultérieure. Ne rendez jamais une colonne obligatoire ni ne supprimez rien avant que toutes les instances de l'ancienne version aient disparu, car en déploiement bleu-vert ou canari les deux versions coexistent. Vérifiez aussi la compatibilité arrière des données : un rollback applicatif sur des données au nouveau format échouerait.

L'**observabilité** fournit logs corrélés, métriques et traces. Définissez des **SLI** (indicateurs mesurés : taux de succès, latence p95, fraîcheur des données), des **SLO** (objectifs sur une fenêtre : « 99 % des lots traités en moins de 15 minutes sur 30 jours ») et un **budget d'erreur**. Un SLO de 99 % sur 30 jours autorise 1 % d'indisponibilité, soit `30 × 24 × 60 × 0,01 = 432` minutes, environ 7 h 12 ; un SLO de 99,9 % n'autorise que 43,2 minutes. Le budget sert à arbitrer entre vitesse de changement et fiabilité : tant qu'il se consomme lentement, on peut prendre des risques maîtrisés ; si une heure de panne en consomme une grande part, on gèle les changements risqués. Alertez sur les **symptômes visibles pour l'utilisateur** (taux d'erreur, latence p95, fraîcheur) plutôt que sur chaque cause interne. Préparez un **runbook** décrivant les cinq premiers diagnostics (état du job, logs de corrélation, métriques de file, vérification de la source, décision de rollback) et la personne ou le canal à contacter. Un tableau de bord minimal vaut mieux qu'une forêt de métriques inutilisées.

### 11.4 Revue de code, ADR et gestion de la dette

Une **revue de code** est un exercice de conception et de communication. Une checklist utile couvre : la **justesse** (le code fait-il ce que la description promet, cas limites et erreurs traités) ; les **frontières** (données externes validées, domaine indépendant de l'infrastructure) ; les **types et la lisibilité** (noms explicites, fonctions courtes, pas de `Any` inutile, pas de magie cachée) ; les **erreurs** (exceptions adaptées, causes préservées, pas de `except Exception: pass`, messages actionnables) ; les **tests** (comportement couvert, cas d'échec, déterminisme, pas de mock inutile) ; la **sécurité** (entrées non fiables, secrets, dépendances, permissions, injection, chemins) ; la **performance et le coût** (complexité, requêtes N+1, mémoire, appels réseau, mesure si optimisation) ; et l'**exploitabilité** (logs, métriques, configuration, migration, rollback, documentation). Une PR courte, idéalement moins de 400 lignes, se relit mieux qu'un pavé de 3 000 lignes ; une revue efficace pose des questions plutôt que d'imposer un style et sépare les remarques bloquantes (`must`) des suggestions (`nit`).

Pour les décisions structurantes, un **ADR** (Architecture Decision Record) court : contexte, décision, alternatives, conséquences : conserve la mémoire du choix et évite de rediscuter les mêmes arbitrages tous les six mois. La **dette technique** est un choix économique : elle doit être nommée, priorisée et remboursée quand elle ralentit l'équipe ou augmente le risque, pas utilisée comme reproche permanent. Tenez un registre avec impact, coût de remboursement et échéance indicative, et intégrez une part de remboursement dans chaque itération plutôt que d'attendre un hypothétique « sprint dette ». Le projet final du cours assemble validation Pydantic, domaine dataclass, agrégation pandas, stockage Parquet, gestion des rejets et test d'idempotence : c'est moins une démonstration de syntaxe qu'un exercice de frontières, de contrats et de réversibilité.

**Pièges** : réécrire le legacy d'un coup sans tests de caractérisation ; absorber les écarts de migration dans une tolérance globale ; dimensionner un canari uniquement en pourcentage ; reconstruire un artefact différent par environnement ; supprimer un ancien champ de schéma avant que tous les clients aient migré ; ignorer `SIGTERM` en espérant que l'orchestrateur attende ; alerter sur chaque cause interne plutôt que sur les symptômes utilisateur ; laisser la dette non nommée. Le réflexe : figer le comportement actuel, migrer par paliers avec retour arrière testé, promouvoir le même artefact, appliquer `expand/contract`, mesurer l'observabilité et faire vivre les ADR.

## 5. L'application

**Objectifs du chapitre**

- Assembler les briques du cours dans un pipeline de bout en bout : validation, domaine, transformation, stockage et contrôles.
- Migrer un système legacy par étapes, avec des tests de caractérisation, une coexistence contrôlée et un plan de retour arrière.
- Packager, versionner, déployer et exploiter un projet Python avec observabilité et documentation utiles.
- Conduire une revue de code exigeante mais constructive, et gérer la dette technique sans bloquer la livraison.
- Réaliser l'atelier final : revue complète et plan de mise en production.

**Mise en pratique guidée**

- **10.4 Atelier final : Pipeline de bout en bout et revue** — assembler validation Pydantic, domaine dataclass, agrégation pandas, stockage Parquet, gestion des rejets et test d'idempotence dans un seul script exécutable.

## 6. La vérification

1. Pourquoi les tests de caractérisation sont-ils utiles avant une migration legacy ?
2. Quels éléments doivent figurer dans un runbook de production ?
3. Pourquoi les alertes doivent-elles viser les symptômes plutôt que toutes les causes ?
4. Quels critères rendent une revue de code utile et respectueuse ?
5. Comment distinguer une dette technique prioritaire d'une simple préférence de style ?

> **À retenir**
> Un projet réel combine **code clair**, **tests**, **packaging reproductible**, **déploiement réversible**, **observabilité** et **documentation**. Migrez progressivement avec des tests de caractérisation, revoyez les changements en petites unités et traitez la dette comme un investissement priorisé, pas comme une faute.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

Les tests de caractérisation ne servent à rien si la comparaison produit trop de bruit : l'équipe finit par ignorer les écarts. Normalisez donc les sorties avant comparaison. Triez les lignes par clé métier, excluez ou remplacez les identifiants générés et les horodatages d'exécution, fixez le fuseau en UTC, arrondissez les montants à l'unité de contrat (centimes), et documentez les champs volatils ignorés. Comparez d'abord les volumes et les totaux par groupe (région, statut, devise), puis les écarts ligne à ligne. Lorsqu'une différence est acceptée (par exemple une règle d'arrondi corrigée) enregistrez-la avec un identifiant, un propriétaire et une échéance dans une liste d'écarts connus, plutôt que de l'absorber dans une tolérance globale.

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

## 10.4 Atelier final : Pipeline de bout en bout et revue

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
- **README et runbook** : la commande d'installation doit être reproductible (`uv sync --locked`), la commande de lancement doit donner le format d'entrée/sortie, les variables d'environnement doivent être documentées avec leurs valeurs par défaut et leurs secrets jamais affichés. Trois métriques à surveiller : nombre de lignes valides/rejetées (taux de rejet), fraîcheur du dernier lot et durée du traitement ou latence ; ajoutez éventuellement le débit et l'usage mémoire.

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
<!-- DETAIL:FIN -->
