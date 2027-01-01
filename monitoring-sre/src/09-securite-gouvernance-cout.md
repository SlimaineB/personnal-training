# Module 9 : Sécurité, gouvernance et coût de l'observabilité

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Une plateforme d'observabilité est à la fois un actif critique et un centre de coûts. Protégez les données et les accès dès la conception (authentification, RBAC, mTLS, isolation, redaction, audit), documentez propriété et rétention dans un catalogue vivant, et pilotez le coût par la valeur et la conception plutôt que par des coupes budgétaires aveugles.

## 3. La construction mentale

![Carte du chapitre : Module 9 : Sécurité, gouvernance et coût de l'observabilité](assets/parcours/09-securite-gouvernance-cout.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **9.1 Menaces, actifs et chaîne de confiance**
- **9.2 Sécuriser le pipeline en profondeur**
- **9.3 Gouvernance, catalogue et cycle de vie**
- **9.4 FinOps de l'observabilité**

## 4. Le mécanisme réel

### 9.1 Menaces, actifs et chaîne de confiance

Une plateforme d'observabilité cumule deux pouvoirs : elle **lit** une grande partie du système (logs, traces, topologie, identités, parfois secrets) et elle **écrit** dans le système de décision (métriques, règles, routage, silences). Un jeton de collecteur volé permet d'injecter des métriques falsifiées, de saturer la plateforme par cardinalité ou d'ajouter des logs sensibles. Un accès à l'interface de visualisation expose les données de plusieurs équipes ; un accès à Alertmanager permet de créer un silence pour masquer une attaque, et un accès en écriture aux règles permet de supprimer l'alerte qui l'aurait détectée. La plateforme doit figurer dans le modèle de menaces et le plan de réponse à incident.

Les **actifs** à protéger sont les données brutes (messages de logs, attributs de traces, profils), les secrets et jetons, les configurations de règles et de routage, les silences, les identités et rôles, les journaux d'audit et la topologie. Les **menaces** combinent des acteurs externes (interface ou API exposée, vulnérabilité d'un composant, SSRF via une fonction de récupération d'URL), des acteurs internes (accès trop large, comptes partagés, exports non contrôlés), des charges compromises (application avec jeton de push), la chaîne d'approvisionnement (plugins de tableau de bord, collecteurs, exportateurs) et des erreurs ordinaires (log de debug contenant un jeton, attribut `Authorization` dans une trace, bucket de stockage public).

La **chaîne de confiance** va du SDK dans l'application au stockage et aux utilisateurs. Chaque maillon doit authentifier, limiter et journaliser : un seul maillon sans contrôle suffit à exposer tout le pipeline. Séparez les identités humaines (SSO/OIDC, rôles) des identités machines (mTLS, jetons courts, identités de charge de travail). Un jeton de collecteur ne doit pas donner accès aux tableaux de bord ni aux logs d'autres équipes. Les flux de télémétrie et les flux d'administration doivent avoir des permissions minimales et des chemins réseau distincts.

La classification des données guide les contrôles : logs opérationnels, traces, profils, audit et secrets n'ont ni la même sensibilité, ni la même durée de vie, ni les mêmes lecteurs. Une donnée « restreinte » ne doit pas partager l'index des logs de debug de tous les tenants. Classez à la source, documentez la règle et testez qu'un flux restreint ne fuit pas vers un stockage partagé. Pour un acteur de marché, les logs de trading et les traces de décision peuvent révéler des positions ou des stratégies : isolez production et recherche.

### 9.2 Sécuriser le pipeline en profondeur

La sécurité se conçoit dans le pipeline, pas ajoutée après l'incident. L'**authentification** prouve l'identité ; l'**autorisation** décide de ce qu'elle peut faire. Le **RBAC** (*Role-Based Access Control*, contrôle d'accès par rôles) sépare la lecture des tableaux de bord, l'écriture des règles, l'administration de la plateforme et l'accès aux logs sensibles. Le **mTLS** (TLS mutuel) protège les échanges entre collecteurs et backend et limite l'usurpation de service. Les humains passent par un fournisseur d'identité avec MFA et des rôles distincts ; les machines utilisent des jetons courts ou des identités de charge de travail, jamais des comptes partagés ni des secrets versionnés dans un fichier YAML ou un ConfigMap.

En environnement **multi-tenant**, l'isolation se joue sur les en-têtes et les requêtes. Dans Loki ou Mimir, l'en-tête de tenant (`X-Scope-OrgID` ou équivalent) doit être imposé par un proxy authentifié et jamais accepté tel quel depuis le client, sinon un utilisateur choisit le tenant qu'il veut lire. Prometheus mono-instance n'offre pas de multi-tenant natif : des équipes qui partagent la même instance lisent toutes les séries, et les règles d'une équipe peuvent viser les séries d'une autre. Séparez les instances, utilisez un backend multi-tenant authentifié ou isolez au moins les environnements. Les quotas par tenant ne sont pas seulement une question de coût : ils protègent les voisins d'une explosion de cardinalité et bornent l'impact d'un jeton compromis. Testez l'isolation avec deux comptes de deux équipes : une requête de l'un ne doit pas voir les données de l'autre, même en connaissant l'URL ou un nom de service.

La **redaction** et la **DLP** (*Data Loss Prevention*) échouent souvent par expression régulière : un filtre qui masque `password=...` rate le JSON, les valeurs encodées en URL ou en base64, les cookies, les en-têtes `Authorization` et les requêtes SQL complètes. La bonne approche est structurelle : ne journalisez pas les corps sensibles, utilisez une liste blanche de champs, masquez ou hachez les identifiants, tronquez les chaînes longues et appliquez la redaction dans le SDK, le collecteur et le backend. Testez avec de faux secrets canaris en intégration et vérifiez qu'ils n'apparaissent ni dans le stockage ni dans les tableaux de bord. Côté RUM, expurgez les URL avant l'envoi.

Le **journal d'audit** doit être séparé, protégé, difficile à altérer et testé : il enregistre qui a modifié une règle, un rôle, un silence ou une configuration. Un journal stocké avec les logs applicatifs, conservé sept jours et accessible aux administrateurs ne prouve rien. Restreignez aussi l'interface de visualisation (accès anonyme, mode développement, plugins non maîtrisés) et le réseau des collecteurs : une route vers le point de terminaison de métadonnées cloud suffit à créer un rebond. Tenez un inventaire des composants et vulnérabilités (SBOM, CVE).

Une fuite de jeton de collecteur se traite comme un incident de sécurité : révoquer et faire tourner le jeton, identifier la fenêtre d'exposition, chercher les anomalies d'ingestion, vérifier les accès et exports, conserver les preuves. Pour les silences, exigez auteur, motif et expiration ; pour les règles et tableaux de bord, versionnez et relisez comme du code. Testez périodiquement la révocation et l'isolation entre équipes.

### 9.3 Gouvernance, catalogue et cycle de vie

La **gouvernance** répond à des questions concrètes : qui possède chaque signal, quelle est sa classification, combien de temps le conserver, qui peut le consulter, comment les changements sont approuvés et comment les accès sont revus. Le **catalogue de signaux** documente pour chaque métrique, log, trace ou profil : propriétaire, description, classification, source, pipeline, rétention, consommateurs et SLO associés. Ce n'est pas un inventaire exhaustif figé, mais un contrat vivant. Il permet de répondre en quelques minutes à « qui reçoit ces données ? », « que puis-je supprimer sans casser une alerte ? » et « où sont-elles stockées ? ». Les labels d'ownership (`team`, `service`, `env`, éventuellement `cost_center`) doivent rester cohérents sans créer une cardinalité inutile.

La **politique de rétention** découle des obligations légales, des besoins d'investigation et du coût. On distingue les données opérationnelles (souvent quatorze à trente jours pour les logs), les données d'audit (longues, immuables, à accès restreint), les données de sécurité et les agrégats de capacité (longue durée). Les traces se conservent typiquement sept à quatorze jours, les profils quelques jours à quelques semaines, les métriques agrégées environ treize mois. Ce sont des ordres de grandeur d'ingénierie, pas des décisions juridiques : le RGPD et les régimes sectoriels imposent base légale, minimisation, finalité et information des personnes. Les droits d'accès et d'effacement peuvent concerner des identifiants dans les logs, les traces, les sauvegardes et chez les sous-traitants : prévoyez une procédure de recherche, ou mieux, minimisez les identifiants à la source.

La conformité se **prouve** par des traces durables : revues d'accès datées, journal des changements de règles et de silences, preuve que la rétention s'applique (une requête ancienne ne renvoie plus rien), tests de restauration, gestion des exceptions et gel légal. Vérifiez aussi sous-traitance, localisation des données, transferts hors zone et clauses de sortie. Les **revues d'accès** périodiques, la séparation des environnements, la revue des règles et des silences, et la gestion des secrets font partie du contrôle interne. Incluez les silences prolongés, les règles désactivées et les comptes de secours. Prévoyez un processus de réponse à incident de sécurité pour la plateforme : jeton qui fuit, tableau de bord qui expose des données, exportateur compromis, stockage public.

### 9.4 FinOps de l'observabilité

Le **FinOps de l'observabilité** applique quatre principes : visibilité, allocation, optimisation, prévision. On mesure le coût par service, équipe, tenant et type de signal ; on le compare à la valeur (MTTR réduit, incidents évités, conformité) ; on optimise par la conception (cardinalité, rétention, échantillonnage, paliers de stockage) ; on prévoit les pics et les lancements. Les postes principaux sont l'ingestion, le stockage, les requêtes, les licences et le temps d'exploitation. Les leviers techniques sont la réduction de cardinalité, la rétention, l'échantillonnage, les paliers chaud/froid, la compression et la suppression des données jamais lues ; les leviers organisationnels sont le showback ou chargeback, les budgets par équipe, la revue mensuelle et les critères d'acceptation des nouveaux signaux.

Un modèle de coût lisible sépare les postes. Prenons une facture mensuelle de 12 000 USD répartie en ingestion 6 600, stockage 1 440, traces 2 160, licences 1 200 et exploitation 600, pour 20 millions de transactions par mois. Le coût par transaction vaut `12 000 / 20 000 000 = 0,0006` USD, soit 0,60 USD pour 1 000 transactions. Si le trafic augmente de 30 % et la facture de 60 %, le coût par transaction devient `0,0006 × 1,60 / 1,30 = 0,000738` USD, soit environ +23 % : la hausse ne vient pas seulement du volume, mais aussi d'une dérive de cardinalité, de rétention ou de configuration. De même, des logs à 500 Go par mois qui croissent de 15 % par mois atteignent `500 × 1,15^6 ≈ 1 157` Go au sixième mois, plus du double. Une prévision à trois mois doit intégrer cette pente, pas seulement le mois courant.

L'**allocation** utilise des labels stables (`team`, `service`, `env`) et une règle documentée pour les coûts partagés, par exemple la plateforme centrale répartie au prorata de l'ingestion ou des séries actives. Le **showback** informe les équipes sans les punir ; le **chargeback** impute réellement le coût et peut créer une incitation perverse à couper la télémétrie utile ou à cacher des données dans un autre compte. Quel que soit le mode, mesurez la part non attribuée : au-delà de 5 ou 10 %, les décisions d'optimisation deviennent difficiles. Rendez visible, pour chaque équipe, son top 5 des métriques par séries, des services par Go de logs et des traces par volume, avec propriétaire et dernière utilisation. Les budgets prévisionnels sont des garde-fous : alertes à 50 %, 80 % et 100 %, quotas pour les environnements de test souvent oubliés, expiration des données de debug et processus d'approbation pour les nouveaux signaux à forte cardinalité.

Les leviers peuvent avoir des effets inattendus. Diminuer la rétention des logs ne réduit pas la facture d'ingestion, seulement le stockage. Déplacer vers le froid rallonge les requêtes pendant un incident. Réduire uniformément l'échantillonnage des traces peut supprimer les traces d'erreur : préférez l'échantillonnage en queue. Couper les logs d'audit ou les traces d'incident transfère le coût vers le risque et la conformité. Un double agent, un tableau de bord qui interroge trente jours toutes les dix secondes ou des index jamais lus coûtent sans créer de valeur.

Les indicateurs combinent coût et valeur : coût par service, par transaction, par utilisateur, par Go ingéré, par série active, part du budget, prévision à trois mois, mais aussi MTTR, couverture des alertes et incidents évités. Un coût qui augmente avec le trafic peut être sain si le coût unitaire diminue ; s'il croît plus vite que le trafic, il signale une dérive. Chaque action, supprimer `user_id`, échantillonner les succès, raccourcir la rétention du debug, migrer vers le froid, renégocier, a un gain estimé, un effort, un risque et un plan de vérification.

> **Piège : couper uniformément pour tenir un budget.** Réduire la rétention, l'échantillonnage ou les logs sans regarder ce qui disparaît peut augmenter le MTTR ou violer une obligation. Supprimez d'abord les signaux jamais consultés et la cardinalité inutile ; échantillonnez les succès, jamais les erreurs ; mesurez l'effet sur la fiabilité et la conformité. Un budget qui dégrade la sécurité n'est pas une économie.

## 5. L'application

**Objectifs du chapitre**

- Identifier les menaces propres aux pipelines d'observabilité et appliquer les contrôles adaptés.
- Concevoir l'authentification, l'autorisation, l'isolation multi-tenant et la protection des données sensibles.
- Mettre en place une gouvernance des données, des accès et des changements conforme aux exigences légales.
- Piloter le coût de l'observabilité avec des indicateurs d'unit economics, du showback/chargeback et des budgets.
- Réaliser l'atelier : sécuriser un pipeline et construire un tableau de bord de coût par équipe.

**Mise en pratique guidée**

- **9.4 Atelier : Sécuriser un pipeline et maîtriser les coûts** — Identifier les menaces propres aux pipelines d'observabilité et appliquer les contrôles adaptés.

## 6. La vérification

1. Pourquoi un collecteur d'observabilité doit-il être traité comme un composant de sécurité critique ?
2. Quelle différence entre authentification et autorisation dans une plateforme multi-équipe ?
3. Quelles données ne doivent jamais apparaître dans des logs ou des traces, et comment les protéger en profondeur ?
4. Quels indicateurs de coût utilisez-vous pour piloter l'observabilité ?
5. Pourquoi une réduction de coût peut-elle augmenter le risque opérationnel ou de conformité ?

> **À retenir**
> Une plateforme d'observabilité est à la fois un **actif critique** et un **centre de coûts**. Protégez les données et les accès dès la conception, documentez la propriété et la rétention, et pilotez le coût par la valeur et la conception plutôt que par des coupes budgétaires aveugles.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Identifier les menaces propres aux pipelines d'observabilité et appliquer les contrôles adaptés.
> - Concevoir l'authentification, l'autorisation, l'isolation multi-tenant et la protection des données sensibles.
> - Mettre en place une gouvernance des données, des accès et des changements conforme aux exigences légales.
> - Piloter le coût de l'observabilité avec des indicateurs d'unit economics, du showback/chargeback et des budgets.
> - Réaliser l'atelier : sécuriser un pipeline et construire un tableau de bord de coût par équipe.

**Durée** : 4 h · **Prérequis** : modules 3, 4 et 8 · **Atelier associé** : pipeline sécurisé et maîtrise des coûts.

## 9.0 Comprendre les concepts

Une plateforme d'observabilité voit **tout** : identités, secrets parfois, données métier, traces de paiement, journaux d'audit, topologie réseau, versions de bibliothèques. C'est une cible de choix pour un attaquant et une source de risque de conformité. Les menaces incluent l'accès non autorisé aux logs contenant des données personnelles, l'injection de métriques falsifiées, l'exfiltration via un exportateur compromis, le déni de service par explosion de cardinalité, la fuite de secrets dans des attributs de trace, ou l'utilisation d'un collecteur comme rebond réseau. La sécurité doit être conçue dans le pipeline, pas ajoutée après l'incident.

La **gouvernance** répond à : qui possède chaque signal, quelle est sa classification, combien de temps le conserver, qui peut le consulter, comment les changements sont approuvés et comment les accès sont revus. Le **coût** est une dimension de gouvernance : sans allocation par équipe ou par service, les producteurs n'ont aucune incitation à réduire la cardinalité ou les logs verbeux, et la facture devient un sujet politique au lieu d'un sujet d'ingénierie.

Le **FinOps de l'observabilité** applique les principes FinOps : visibilité, allocation, optimisation, prévision. On mesure le coût par service, par équipe, par tenant et par type de signal ; on compare ce coût à la valeur (MTTR réduit, incidents évités, conformité) ; on optimise par la conception (cardinalité, rétention, échantillonnage, tiering) ; on prévoit les pics et les lancements. Le fournisseur, le contrat et les remises font partie du levier, mais l'architecture détermine l'essentiel.

### Prérequis et vocabulaire

**Prérequis** : modules 3, 4 et 8, notions d'authentification, d'autorisation, de TLS et de chiffrement, savoir lire un script Python simple. Le vocabulaire juridique est présenté comme un repère d'ingénierie, pas comme un avis légal.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Actif d'observabilité** | Données, secrets, règles, silences, identités et topologie | La plateforme lit et écrit dans le système : c'est une cible critique |
| **Authentification / autorisation** | Prouver l'identité / décider ce qu'elle peut faire | Un collecteur compromis peut injecter des métriques ou lire des logs |
| **RBAC** | Rôles et permissions par équipe, environnement et type de donnée | Sépare lecture, écriture de règles, administration et logs sensibles |
| **mTLS** | TLS mutuel entre collecteurs et backend | Protège la chaîne de collecte et limite l'usurpation de service |
| **Multi-tenant** | Isolation logique ou physique entre équipes ou clients | Une requête mal filtrée peut lire les données d'un autre tenant |
| **`X-Scope-OrgID`** | En-tête de tenant utilisé par Loki/Mimir et similaires | Doit être imposé par un proxy authentifié, jamais par le client |
| **Redaction / DLP** | Suppression ou masquage des secrets et données personnelles | À appliquer dans le SDK, le collecteur et le backend |
| **Donnée personnelle / PII** | Information relative à une personne identifiable | Les logs, traces et profils sont souvent des copies non maîtrisées |
| **Catalogue de signaux** | Inventaire des signaux avec propriétaire, classification, rétention et consommateurs | Permet de supprimer sans casser et de répondre en audit |
| **Rétention / gel légal** | Durée de conservation / obligation de conserver certaines preuves | La rétention est un arbitrage entre coût, conformité et investigation |
| **Journal d'audit** | Trace durable de qui a fait quoi, quand et sur quelle ressource | Doit être séparé, protégé et testé, pas noyé dans les logs applicatifs |
| **Showback / chargeback** | Informer ou refacturer les coûts par équipe | Crée l'incitation à réduire le gaspillage sans cacher la télémétrie |
| **Coût unitaire** | Coût par transaction, requête, utilisateur ou service | Relie la facture à la valeur et détecte les dérives de cardinalité |
| **Budget / quota** | Plafond financier ou limite d'ingestion par équipe ou tenant | Protège d'un voisin bruyant et d'un jeton compromis |
| **SBOM / CVE** | Inventaire des composants / vulnérabilités connues | Collecteurs, exporters, Grafana et plugins ont leurs propres failles |

### 9.0.1 Menaces, actifs et chaîne de confiance

Une plateforme d'observabilité cumule deux pouvoirs : elle **lit** une grande partie du système (logs applicatifs, traces, topologie, identités, parfois secrets) et elle **écrit** dans le système de décision (métriques, règles, routage, silences). Un attaquant qui obtient un jeton de collecteur peut injecter des métriques falsifiées, faire exploser la cardinalité pour saturer la plateforme, ou ajouter des logs contenant des données sensibles ; un attaquant qui atteint Grafana ou Loki peut lire les données de plusieurs équipes, voire exfiltrer les identifiants de sources de données. Un attaquant qui obtient Alertmanager peut créer un silence pour masquer une attaque, et un accès en écriture aux règles peut supprimer l'alerte qui l'aurait détectée. La plateforme doit donc être dans le modèle de menaces et dans le plan de réponse à incident, pas considérée comme un simple outillage interne.

Les actifs à protéger sont les données brutes (messages de logs, attributs de traces, profils), les secrets et jetons, les configurations de règles et de routage, les silences, les identifiants et rôles, les journaux d'audit et la topologie. Les menaces combinent des acteurs externes (interface ou API exposée, CVE d'un composant, SSRF via une fonction de récupération d'URL), des acteurs internes (accès trop large, comptes partagés, exports non contrôlés), des charges compromises (application avec jeton de push), la chaîne d'approvisionnement (plugins de dashboard, collecteurs, exportateurs) et des erreurs ordinaires (log de debug avec un jeton, attribut `Authorization` dans une trace, bucket de stockage public). La chaîne de confiance va du SDK dans l'application au stockage et aux utilisateurs ; chaque maillon doit authentifier, limiter et journaliser, sinon le maillon le plus faible définit le risque global.

```text
Application / SDK ──► Agent / collecteur ──► Passerelle ──► Stockage ──► Requêtes / alertes
      │                     │                    │              │              │
  redaction             mTLS, jeton          mTLS, quotas   chiffrement     RBAC, OIDC
  pas de secret         limites, file       tenant validé   rétention       audit des accès
      │                     │                    │              │              │
      └─────────────────────┴────────────────────┴──────────────┴──────────────┘
                  un seul maillon sans contrôle suffit à exposer tout le pipeline
```

Les flux humains (Grafana, API, Alertmanager) et les flux machines (collecteurs, remote write, requête fédérée) doivent avoir des identités distinctes et des permissions minimales.

## 9.1 Sécuriser le pipeline

**Authentification et autorisation** : n'exposez jamais Prometheus, Alertmanager, Grafana, Loki, Tempo ou un collecteur sans authentification sur Internet. Utilisez OIDC/SSO pour les humains, des rôles RBAC par équipe, par environnement et par type de données, et des comptes de service à privilèges minimaux pour les machines. Séparez les rôles de lecture, d'écriture de règles, d'administration et d'exploration de logs sensibles. Activez l'authentification mutuelle TLS (mTLS) entre collecteurs et backend, ou au minimum TLS avec jetons à rotation courte stockés dans un gestionnaire de secrets, jamais dans un fichier YAML versionné.

**Surface d'attaque** : les exportateurs et les endpoints `/metrics` peuvent fuiter des informations (versions, noms internes, chemins, variables d'environnement). Restreignez l'accès réseau, utilisez des NetworkPolicies, des principes de moindre privilège Kubernetes (service accounts dédiés, pas de `cluster-admin` pour un collecteur), et n'exposez pas les ports d'administration du collecteur. Un collecteur qui reçoit des données OTLP doit être authentifié, limité en taille de message et en débit, et protégé contre les attributs malformés. Mettez à jour les composants : les collecteurs, Grafana, Prometheus et les bibliothèques d'instrumentation ont des CVE régulières ; intégrez-les à votre gestion de vulnérabilités et produisez un SBOM si nécessaire.

**Protection des données** : classez les données avant de les collecter. Les logs et traces ne doivent pas contenir de mots de passe, jetons, numéros de carte, données de santé ou identifiants personnels inutiles. Appliquez une **redaction** à la source (filtres de logs, processeurs OTel `attributes`/`redaction`, masquage dans les bibliothèques), puis une défense en profondeur côté backend. Chiffrez au repos et en transit, gérez les clés (KMS/HSM), et limitez la rétention des données sensibles. Les **exemplaires** et les **profils** peuvent révéler des noms de fonctions, des chemins ou des requêtes : traitez-les avec la même rigueur.

**Multi-tenant** : isolez les données par tenant ou par équipe avec des labels et des politiques d'accès, mais vérifiez que l'isolation est réellement appliquée côté requêtes et côté stockage. Les limites par tenant (séries, ingestion, requêtes, rétention) protègent la plateforme contre un voisin bruyant et contre une facture incontrôlée. Auditez les accès et les exportations de données ; journalisez les changements de règles, de dashboards et de silences.

### 9.1.1 Où la rédaction et l'isolation échouent

La redaction par expression régulière sur un message brut donne un faux sentiment de sécurité. Un filtre qui masque `password=...` rate le JSON `"password": "..."`, les valeurs encodées en URL ou en base64, les majuscules, les cookies, les en-têtes `Authorization`, les jetons dans un paramètre de requête et les littéraux dans `db.statement`. Les erreurs et traces de pile recopient parfois la requête complète ou le corps de la réponse. La bonne approche est d'abord structurelle : ne journalisez pas les corps sensibles, utilisez une liste blanche de champs autorisés, masquez ou hachez les identifiants, tronquez les chaînes longues, et appliquez la redaction dans le SDK, dans le collecteur et dans le backend. Ajoutez des tests avec des faux secrets canaris en intégration et vérifiez qu'ils n'apparaissent ni dans le stockage ni dans les dashboards ; un test qui ne couvre que le format JSON standard ne suffit pas. Côté RUM, l'URL est collectée avant le backend : retirez jetons et paramètres personnels dans le navigateur et évitez de vous reposer sur une rétention courte.

L'isolation multi-tenant se joue sur les en-têtes et les requêtes. Dans Loki ou Mimir, l'en-tête de tenant (`X-Scope-OrgID` ou équivalent) doit être imposé par un proxy authentifié et jamais accepté tel quel depuis le client, sinon un utilisateur choisit le tenant qu'il veut lire. Prometheus mono-instance n'offre pas de multi-tenant natif : des équipes qui partagent la même instance peuvent lire toutes les séries, et les règles d'alerte d'une équipe peuvent viser les séries d'une autre. Séparez les instances, utilisez un backend multi-tenant avec authentification par tenant, ou isolez au moins les environnements. Les limites par tenant ne sont pas seulement une question de coût : elles protègent les voisins d'une explosion de cardinalité et bornent l'impact d'un jeton compromis. Testez l'isolation avec deux comptes de deux équipes : une requête de l'un ne doit pas voir les données de l'autre, même en connaissant l'URL ou un nom de service.

Une fuite de jeton de collecteur se traite comme un incident de sécurité : révoquer et faire tourner le jeton, identifier la fenêtre d'exposition, chercher les anomalies d'ingestion (nouvelles métriques, labels inattendus, pic de séries, volume de logs anormal), vérifier les accès et les exports, puis conserver les preuves. Ne stockez pas ces jetons dans un ConfigMap ou un fichier YAML versionné, même avec une variable d'environnement en apparence ; utilisez un gestionnaire de secrets, des identités de charge de travail et des rotations courtes. Pour les humains, évitez les comptes d'administration partagés : le MFA, le SSO et les rôles distincts (lecture, écriture de règles, administration, exploration de logs sensibles) permettent de savoir qui a fait quoi. Restreignez aussi l'interface Grafana (accès anonyme, mode développement, plugins non maîtrisés) et le réseau des collecteurs : une route ouverte vers le endpoint de métadonnées cloud suffit à transformer un outil d'observabilité en rebond.

> **En production : hedge fund** : les logs de trading, les identifiants de contrepartie et les traces de décision peuvent révéler des positions ou des stratégies. Classez ces signaux comme restreints, masquez-les à la source, isolez les environnements de production et de recherche, et testez la révocation d'un jeton de collecteur comme un incident de sécurité. Un accès en lecture au mauvais tableau de bord peut être une fuite de données réglementée.

## 9.2 Gouvernance, conformité et cycle de vie

Un **catalogue de signaux** (data catalog) documente pour chaque métrique, log ou trace : propriétaire, description, classification, source, rétention, consommateurs, SLO associés. Il réduit les doublons, facilite les revues de coût et permet de savoir quoi supprimer sans casser un dashboard. Les labels de coût et d'ownership doivent être cohérents : `team`, `service`, `env`, `cost_center` si nécessaire, sans créer une cardinalité inutile.

La **politique de rétention** découle des obligations légales, des besoins d'investigation et du coût. Distinguez les données opérationnelles (courtes), les données d'audit (souvent longues et immuables), les données de sécurité (rétention spécifique) et les agrégats de capacité (longue durée). Documentez les durées, les mécanismes de suppression et les procédures d'export. Vérifiez la conformité au RGPD et aux autres régimes applicables : base légale, minimisation, droits des personnes, contrats de sous-traitance, transferts hors UE, résidence des données, journaux d'accès. Pour un SaaS, vérifiez les sous-traitants, les certifications, les clauses de sortie et la localisation des sauvegardes.

Les **revues d'accès** périodiques, la séparation des environnements, la revue des changements de règles d'alerte et de silences, et la gestion des secrets font partie du contrôle interne. Les silences Alertmanager doivent être tracés (auteur, motif, expiration) ; les règles d'alerte et les dashboards doivent être versionnés et revus comme du code. Prévoyez un processus de réponse à incident de sécurité pour la plateforme elle-même : que faire si un jeton de collecteur fuit, si un tableau de bord expose des données, si un exportateur est compromis ?

### 9.2.1 Catalogue, rétention et preuves : rendre la politique exécutable

Un catalogue de signaux utile n'est pas un inventaire exhaustif de toutes les métriques, c'est un contrat vivant : propriétaire, classification, source, pipeline, consommateurs, rétention, SLO associés, date de dernière revue. Il permet de répondre en quelques minutes à « qui reçoit ces données ? », « que puis-je supprimer sans casser une alerte ? » et « où sont-elles stockées ? ». La classification doit être concrète et testée sur les pipelines : une donnée classée « restreinte » ne doit pas atterrir dans le même index que les logs de debug de tous les tenants. Voici une matrice indicative à adapter aux obligations applicables, en distinguant les données opérationnelles, de sécurité et d'audit :

| Type de donnée | Exemple | Contrôle principal | Rétention indicative |
|---|---|---|---|
| Logs opérationnels | erreurs applicatives, requêtes HTTP | accès par équipe, redaction à la source | 14 à 30 jours |
| Logs d'audit | qui a modifié une règle, un rôle, un silence | stockage séparé, immuable, accès restreint | selon obligation légale ou contractuelle |
| Traces et attributs | spans, paramètres expurgés | échantillonnage, redaction, rétention courte | 7 à 14 jours |
| Métriques agrégées | compteurs par service et route | labels peu cardinaux, pas de PII | 13 mois ou selon capacité |
| Profils | piles d'appels, symboles | accès restreint, agrégation | quelques jours à quelques semaines |

Les durées ci-dessus sont des ordres de grandeur d'ingénierie, pas une décision juridique : le RGPD et les régimes sectoriels imposent base légale, minimisation, finalité, information des personnes et parfois une analyse d'impact lorsque la surveillance est systématique. Les droits des personnes (accès, effacement) peuvent concerner des identifiants présents dans des logs ou des traces, y compris chez des sous-traitants et dans des sauvegardes ; prévoyez une procédure de recherche et de suppression, ou mieux, minimisez les identifiants à la source pour ne pas avoir à les chercher partout. Vérifiez aussi les contrats de sous-traitance, la localisation des données et la sortie de contrat.

La conformité se prouve par des traces durables : revues d'accès datées, journaux de changements de règles et de silences, preuves que la rétention est réellement appliquée (une requête sur une période ancienne ne renvoie plus rien), tests de restauration, procédure de gestion des exceptions et de gel légal. Un journal d'audit stocké dans le même espace que les logs applicatifs, avec une rétention de sept jours et un accès administrateur, ne prouve rien face à un incident. Séparez les journaux d'audit, contrôlez leur immutabilité et testez l'accès de moindre privilège ; incluez dans la revue les silences prolongés, les règles désactivées et les comptes de secours.

## 9.3 FinOps de l'observabilité

Les principaux postes de coût sont l'ingestion, le stockage, les requêtes, les licences par siège ou par hôte et le temps d'exploitation. Les leviers techniques : réduire la cardinalité, ajuster la rétention, échantillonner logs et traces, utiliser des paliers de stockage (chaud/froid), compresser, dédupliquer, supprimer les données non consultées, choisir des résolutions adaptées et éviter les dashboards qui interrogent des plages inutiles. Les leviers organisationnels : facturation interne (chargeback) ou refacturation (showback), budgets par équipe, revue mensuelle des coûts, critères d'acceptation des nouvelles métriques et logs, formation des développeurs.

Définissez des **indicateurs** : coût par service, coût par requête ou par transaction, coût par utilisateur, coût par GB ingéré, coût par série active, pourcentage du budget, prévision à 3 mois. Comparez ces indicateurs à la valeur : réduction du MTTR, incidents évités, satisfaction des équipes, conformité. Un coût qui augmente avec le trafic peut être sain si le coût par transaction diminue ; un coût qui augmente plus vite que le trafic signale une dérive de cardinalité, de rétention ou de mauvaise configuration.

Le **budget** doit être un garde-fou, pas une surprise. Alertes de dépassement (50 %, 80 %, 100 %), revue des pics, contrôle des environnements de test (souvent oubliés), expiration des données de debug, et négociation des engagements si le volume est prévisible. Attention aux effets de bord : couper la rétention des logs d'audit peut créer un risque de conformité ; réduire l'échantillonnage des traces peut augmenter le MTTR. Arbitrez explicitement avec les parties prenantes.

### 9.3.1 Calculer, allouer et prévoir le coût sans casser la fiabilité

Un modèle de coût lisible sépare l'ingestion, le stockage, les requêtes, les licences ou sièges et le temps d'exploitation. Illustrons avec une facture mensuelle de 12 000 USD répartie en ingestion 6 600, stockage 1 440, traces 2 160, licences 1 200 et exploitation 600, pour 20 millions de transactions par mois. Le coût par transaction vaut `12 000 / 20 000 000 = 0,0006` USD, soit 0,60 USD pour 1 000 transactions. Si le trafic augmente de 30 % et la facture de 60 %, le coût par transaction devient `0,0006 × 1,60 / 1,30 = 0,000738` USD, soit environ +23 % : la hausse n'est pas seulement due au volume. De même, des logs à 500 Go par mois qui croissent de 15 % par mois atteignent `500 × 1,15^6 ≈ 1 157` Go au sixième mois, plus du double : une prévision à trois mois doit intégrer cette pente, pas seulement le mois courant.

```python
budgets = {
    "ingestion": 6600,
    "stockage": 1440,
    "traces": 2160,
    "licences": 1200,
    "exploitation": 600,
}
total = sum(budgets.values())
transactions = 20_000_000
print(f"total_mensuel={total} USD")
print(f"cout_par_transaction={total / transactions:.6f} USD")
for poste, montant in budgets.items():
    print(f"{poste}: {montant / total * 100:.1f}%")
logs_gb = 500
for _ in range(6):
    logs_gb *= 1.15
print(f"logs_mois_6={logs_gb:.0f} GB")
```

**Lecture pas à pas du script** : `budgets` ventile la facture mensuelle par poste ; `total` et `transactions` donnent le coût unitaire par transaction ; la boucle affiche la part de chaque poste ; `logs_gb` compose une croissance de 15 % par mois sur six mois. Le script ne modélise ni paliers de remise ni changement de rétention : c'est une base de discussion, pas une prévision. Remplacez les montants par votre facture et vérifiez que l'ingestion, le stockage et les requêtes sont bien séparés.

Pour allouer, utilisez des labels stables (`team`, `service`, `env`) et une règle de répartition documentée pour les coûts partagés (par exemple, la plateforme centrale répartie au prorata de l'ingestion ou des séries actives). Le **showback** informe les équipes sans les punir ; le **chargeback** impute réellement le coût et peut créer une incitation perverse à couper la télémétrie utile ou à cacher des données dans un autre compte. Quel que soit le mode, mesurez la part non attribuée : au-delà de 5 ou 10 %, les décisions d'optimisation deviennent difficiles. Rendez visible, pour chaque équipe, son top 5 des métriques par séries, des services par Go de logs et des traces par volume, avec le propriétaire et la dernière utilisation.

Attention aux leviers qui ne réduisent pas ce qu'on croit. Diminuer la rétention de 30 à 7 jours ne réduit pas la facture d'ingestion, seulement la part de stockage des logs concernés ; déplacer vers le stockage froid réduit le stockage mais rallonge les requêtes d'incident. Réduire uniformément l'échantillonnage des traces économise le volume mais peut supprimer précisément les traces d'erreur : préférez un échantillonnage en queue qui conserve les erreurs et les requêtes lentes. Un double agent de collecte, un dashboard qui interroge 30 jours toutes les 10 secondes ou des index de logs non consultés coûtent sans créer de valeur ; inversement, supprimer les journaux d'audit ou les traces d'incident pour tenir un budget transfère le coût vers le risque et la conformité. Fixez des budgets prévisionnels avec alertes à 50, 80 et 100 %, des quotas pour les environnements de test, un processus d'approbation pour les nouveaux signaux à forte cardinalité, et une revue mensuelle qui vérifie à la fois la facture et les indicateurs de fiabilité (MTTR, couverture des alertes, incidents liés à un manque de visibilité).

> **Erreur de débutant** : couper la rétention ou l'échantillonnage uniformément pour tenir un budget, sans vérifier ce qui disparaît. Réduisez d'abord les signaux jamais consultés et la cardinalité inutile ; puis échantillonnez les succès, jamais les erreurs, et mesurez l'effet sur le MTTR et la conformité.

## 9.4 Atelier : Sécuriser un pipeline et maîtriser les coûts

**Contexte** : une entreprise de 400 personnes exploite Prometheus et Grafana auto-hébergés, Loki pour les logs et un SaaS de traces. Trois équipes produit, une équipe plateforme, un environnement de test, des données de paiement dans les logs et une facture d'observabilité en hausse de 60 % en six mois.

**Travail demandé** :

1. Réalisez une analyse de menaces simple : actifs, menaces, vulnérabilités, contrôles existants, contrôles manquants. Priorisez trois risques majeurs.
2. Proposez une architecture cible : OIDC pour les humains, mTLS/jetons pour les collecteurs, RBAC par équipe, redaction des logs à la source, séparation des données d'audit, isolation des environnements. Quels composants restent auto-hébergés et lesquels passent en SaaS ?
3. Définissez une politique de rétention par type de données et justifiez-la (opérationnel, audit, sécurité, capacité).
4. Construisez un tableau de coût par équipe : ingestion, stockage, licences, temps d'exploitation. Quels labels utilisez-vous pour l'allocation ? Quelles données manquent ?
5. Choisissez cinq actions de réduction de coût avec un gain estimé, un effort et un risque. Par exemple : supprimer `user_id` des métriques, échantillonner les traces à 10 % hors erreurs, passer les logs de debug en rétention 7 jours, migrer les métriques anciennes vers un stockage froid, renégocier le contrat SaaS.
6. Rédigez une alerte de budget et un processus de revue mensuelle : qui regarde quoi, quelles décisions, comment éviter que la réduction du coût ne dégrade la fiabilité.

**Livrable** : un dossier de deux pages (risques, architecture, rétention, coûts, plan d'action) et un tableau de bord de suivi. **Critères de réussite** : les contrôles sont proportionnés aux risques, les données sensibles sont protégées, les coûts sont attribués et les actions de réduction ont un plan de vérification.

## 9.5 Quiz

1. Pourquoi un collecteur d'observabilité doit-il être traité comme un composant de sécurité critique ?
2. Quelle différence entre authentification et autorisation dans une plateforme multi-équipe ?
3. Quelles données ne doivent jamais apparaître dans des logs ou des traces, et comment les protéger en profondeur ?
4. Quels indicateurs de coût utilisez-vous pour piloter l'observabilité ?
5. Pourquoi une réduction de coût peut-elle augmenter le risque opérationnel ou de conformité ?

> **À retenir**
> Une plateforme d'observabilité est à la fois un **actif critique** et un **centre de coûts**. Protégez les données et les accès dès la conception, documentez la propriété et la rétention, et pilotez le coût par la valeur et la conception plutôt que par des coupes budgétaires aveugles.
<!-- DETAIL:FIN -->
