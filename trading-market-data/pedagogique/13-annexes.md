# Annexes — Glossaire, checklists, aide-mémoire et corrigés

> [← Examen final](12-examen-final.md) · [Index](README.md)

## 📖 Comment utiliser ces annexes

- **Annexe A** : dictionnaire de poche par thème, avec la définition opérationnelle et le piège associé.
- **Annexe B** : checklists et modèles à copier avant une conception, une ouverture, un déploiement, un incident ou une réconciliation.
- **Annexe C** : standards et sources primaires à vérifier dans leur version en vigueur.
- **Annexe D** : aide-mémoire FIX/ITCH/OUCH, schéma de tick, commandes, snippets Python et calculs.
- **Annexe E** : corrigés des TP 1 à 6, des ateliers 7 à 10 et de l'examen, plus deux cas supplémentaires.

> ⚠️ **Rappel** : valeurs FIX, types ITCH/OUCH et règles de marché dépendent de la **version** et du **profil de la venue**. Les corrigés donnent la démarche et les ordres de grandeur ; vérifie la spécification locale et teste en laboratoire, jamais contre une venue de production.

---

## Annexe A — Glossaire

### A.1 Marchés et microstructure

| Terme | Définition opérationnelle | Piège |
|---|---|---|
| **Venue** | Plateforme d'exécution où sont routés les ordres et publiées les données. | Croire que toutes les venues partagent règles, horaires et identifiants. |
| **Carnet d'ordres** | Niveaux de prix et quantités en attente côté achat et côté vente. | Décider sur un carnet incomplet sans le savoir. |
| **Best bid / best ask** | Meilleur prix acheteur et meilleur prix vendeur du carnet. | Confondre prix affiché et prix garanti d'exécution. |
| **Spread** | Écart entre best ask et best bid. | Comparer des spreads sans vérifier l'unité (cents, ticks, devise). |
| **Tick size / lot size** | Pas de cotation minimal / multiple minimal de quantité. | Prix en flottants ou quantité hors lot. |
| **VWAP** | Prix moyen pondéré par les volumes sur une fenêtre et des trades définis. | Mélanger quotes et trades, ou changer de fenêtre sans le dire. |
| **Colocation** | Serveur placé près de la venue pour réduire la propagation. | Croire qu'elle supprime la file d'attente et la latence de la venue. |

### A.2 Protocoles FIX, SBE, ITCH, OUCH

| Terme | Définition opérationnelle | Piège |
|---|---|---|
| **FIX** | Protocole texte `tag=valeur`, séparateur SOH, pour sessions d'ordres et d'exécution. | Oublier que `BodyLength` et `CheckSum` dépendent du message sérialisé exact. |
| **FIXT** | Extension de FIX pour des marchés ou profils spécifiques. | Appliquer un profil générique au lieu de celui de la venue. |
| **SBE** | Encodage binaire compact à schéma strict et versionné. | Changer le schéma sans compatibilité ni version des lecteurs. |
| **ITCH** | Flux de market data binaire orienté carnets, souvent multicast, avec séquence et snapshot. | Le traiter comme une session d'ordres ou mélanger ses IDs avec ceux d'OUCH. |
| **OUCH** | Session binaire d'envoi d'ordres : entrée, remplacement, annulation, exécutions, rejets. | Perdre la référence d'ordre d'origine lors d'un remplacement. |
| **Séquence / gap** | Numéro d'ordre d'un message / absence d'un ou plusieurs messages. | Appliquer l'événement suivant sur un carnet déjà faux. |
| **Heartbeat / TestRequest** | Maintien de session FIX (`35=0`, `35=1`). | Confondre session vivante et santé métier. |
| **ResendRequest** | Demande de retransmission des messages manquants (`35=2`). | Boucle de resend non bornée, logs absents d'un côté. |
| **ClOrdID** | Identifiant client d'un ordre (`11`), clé d'idempotence et de réconciliation. | Générer un nouvel identifiant à chaque retry. |

### A.3 Market data et carnets

| Terme | Définition opérationnelle | Piège |
|---|---|---|
| **Tick** | Événement de marché horodaté (ajout, modification, trade, statut). | Confondre « tick » événement et « tick size » pas de cotation. |
| **Snapshot** | Image complète du carnet ou du flux à un instant et une séquence donnés. | Le raccorder sans vérifier la séquence des incréments suivants. |
| **Incrément** | Mise à jour différentielle à appliquer au carnet. | Appliquer un incrément dont le précédent n'a jamais été vu. |
| **Conflation** | Agrégation de mises à jour pour réduire le débit, avec perte de détail. | Rejouer une décision fine sur un flux conflété. |
| **Multicast** | Diffusion d'un flux à plusieurs abonnés via un arbre de distribution. | Croire que la livraison est garantie : la perte est silencieuse. |
| **Fraîcheur** | Âge de la dernière donnée reçue par rapport à l'horloge de référence. | Superviser le processus sans l'âge du dernier tick. |
| **Récupération** | Retour à un état complet par snapshot, replay ou resynchronisation. | Réutiliser le carnet sans le marquer incomplet pendant la reprise. |
| **Event ID / schema_version** | Identifiant unique d'événement / version du schéma de tick. | Un tick sans les deux est impossible à dédupliquer et à rejouer. |

### A.4 Ordres et contrôles de risque

| Terme | Définition opérationnelle | Piège |
|---|---|---|
| **NewOrderSingle (`35=D`)** | Message FIX d'envoi d'un nouvel ordre. | Retry avec un nouveau `ClOrdID` : doublon d'ordre. |
| **ExecutionReport (`35=8`)** | Accusé, exécution, annulation ou rejet d'ordre. | Lire `39` sans `150`, ou l'inverse, et mal déduire l'état. |
| **Pré-trade** | Contrôles avant envoi : quantité, notionnel, position, prix, débit, compte. | Contrôler la position courante au lieu de la position projetée. |
| **Position projetée** | Position courante + ordres ouverts non exécutés + ordre entrant. | Oublier les ordres ouverts ou les exécutions partielles. |
| **Notionnel** | Quantité multipliée par le prix de référence. | Comparer des notionnels sans vérifier unité et devise. |
| **Idempotence** | Un retry ne crée pas d'effet supplémentaire. | Cache mémoire volatile perdu au redémarrage. |
| **Kill switch** | Bloque les nouveaux ordres tout en laissant annulations, statuts et réconciliation. | Le tester seulement sur les annulations, ou couper aussi la réconciliation. |
| **Fencing** | Jeton ou époque empêchant une instance obsolète d'envoyer des ordres. | Deux instances actives partagent la même session après bascule. |
| **Limites statiques** | Plafonds bornés utilisés en secours quand le risk dynamique manque. | Les croire équivalentes à un risk complet, sans plafond ni validation. |

### A.5 Stockage et données

| Terme | Définition opérationnelle | Piège |
|---|---|---|
| **Parquet** | Format colonnaire compressé, adapté à l'analyse et au rejeu. | Partitionner par symbole et créer des milliers de petits fichiers. |
| **Partitionnement** | Découpage du stockage par clé de requête (souvent la date). | Choisir une clé qui multiplie les fichiers au lieu de limiter les lectures. |
| **Compression / rétention** | Réduction de taille avec coût CPU / durée de conservation. | Comparer brut et compressé sans documenter le taux ; confondre debug et réglementaire. |
| **Replay** | Rejeu déterministe d'événements et de décisions. | Rejouer sans version du code, de la config ni des données de référence. |
| **Kafka** | Journal distribué à sémantique de livraison configurable. | Choisir « exactly-once » sans identifiant d'événement ni déduplication. |
| **At-least-once** | Livraison au moins une fois, doublons possibles. | Supposer l'unicité sans clé de déduplication. |
| **Small files** | Multitude de fichiers trop petits, coûteux en métadonnées. | Partitionner par instrument sur un univers large. |

### A.6 Temps et latence

| Terme | Définition opérationnelle | Piège |
|---|---|---|
| **Latence** | Temps entre un événement et son effet observable. | Mélanger interne, attente venue et accusé dans un même chiffre. |
| **Tick-to-trade** | Temps entre réception d'un tick et envoi de l'ordre. | Y inclure la latence venue ou l'accusé. |
| **Tick-to-ack** | Temps entre réception d'un tick et accusé de l'ordre. | Additionner p99 tick-to-trade et p99 tick-to-ack. |
| **Offset d'horloge** | Décalage instantané entre deux horloges. | Traiter un timestamp venue « futur » comme une latence négative réelle. |
| **Dérive d'horloge** | Écart progressif entre horloges, en ppm ou µs/s. | Mesurer l'offset et ignorer la pente. |
| **Domaine d'horloge** | Ensemble d'horloges supposées synchronisées. | Comparer des timestamps sans documenter domaine et unité. |
| **PTP (IEEE 1588)** | Synchronisation fine à horodatage matériel et compensation réseau. | Comparer PTP et NTP sans vérifier l'incertitude. |
| **Coordinated omission** | Biais où les événements retardés ou non émis pendant une pause ne sont pas comptés. | Mesurer en charge fermée et croire le p99 représentatif. |
| **Charge ouverte / fermée** | Émission selon un calendrier / attente de chaque réponse avant la suivante. | Dimensionner une file et sa queue avec une charge fermée. |
| **Percentile** | Valeur sous laquelle se trouve un pourcentage donné des observations. | Publier un p99 sans `n`, fenêtre ni méthode. |
| **SLI / SLO** | Indicateur mesuré / objectif cible avec fenêtre et budget d'erreur. | Fixer un SLO sur une moyenne qui masque la queue. |

### A.7 Exploitation et résilience

| Terme | Définition opérationnelle | Piège |
|---|---|---|
| **Runbook** | Procédure par symptôme : qualification, actions, interdits, escalade, preuves. | Runbook jamais testé par quelqu'un d'autre que son auteur. |
| **RPO / RTO** | Perte de données acceptable / durée de reprise acceptable. | Promettre un RTO sans bascule chronométrée. |
| **Canary / cutover** | Déploiement progressif borné / bascule planifiée avec gel et retour. | Déployer sans critère d'arrêt ou basculer sans rollback des sessions. |
| **Expand/contract** | Ajouter un champ compatible, puis retirer après migration des lecteurs. | Supprimer un champ encore lu en production. |
| **Readiness** | Sonde indiquant que le service peut trader, au-delà du processus vivant. | Processus vivant sans carnet complet ni risk prêt. |
| **Shadow** | Exécution d'une nouvelle version sans envoi réel, comparée à la référence. | Comparer sans normaliser timestamps et versions de données. |
| **WORM / ADR** | Stockage en ajout seul pour les preuves / décision d'architecture tracée. | Réécrire un journal d'audit ou décider oralement. |
| **SBOM** | Inventaire des composants d'un artefact pour la chaîne d'approvisionnement. | Déployer un binaire sans inventaire ni signature. |

### A.8 Sécurité et conformité

| Terme | Définition opérationnelle | Piège |
|---|---|---|
| **MFA / bastion** | Authentification multifacteur / point d'accès unique et journalisé. | Réserver la MFA aux admins, laisser un accès direct au serveur de logs. |
| **Moindre privilège** | Chaque identité n'a que les droits de sa capacité. | Donner au market data le droit d'envoyer des ordres. |
| **Coffre / double secret** | Stockage centralisé des clés / deux secrets valides pour rotationner sans coupure. | Secrets en configuration ou image ; rotation testée pour la première fois à l'expiration. |
| **Masquage** | Suppression des champs sensibles dans les logs. | Journaliser un message FIX brut contenant une clé de session. |
| **Journal d'audit** | Trace horodatée, intègre, à accès journalisé. | Journal modifiable ou dont l'accès n'est pas audité. |
| **Conformité** | Conservation, reporting, abus de marché, selon les textes applicables. | Prendre une liste de normes pour un avis juridique. |

---

## Annexe B — Checklists et modèles

### B.1 Conception d'une plateforme

- [ ] Venues, sessions, symboles, horaires et règles de marché documentés.
- [ ] Schémas de messages, versions, champs obligatoires et séquences.
- [ ] Market data : snapshot, incréments, gaps, récupération, fraîcheur.
- [ ] Ordres : envoi, accusé, exécution, annulation, amendement, rejet.
- [ ] Idempotence, identifiants, cache persistant, réconciliation et rejeu.
- [ ] Pré-trade : quantité, notionnel, position projetée, prix, débit, compte.
- [ ] Kill switch, limites de secours, séparation des rôles.
- [ ] Stockage : schéma, partitionnement, compression, rétention, rejeu.
- [ ] Latence : budget par étage, horloges, mesure, SLO.
- [ ] Sécurité : identités, secrets, chiffrement, segmentation, build signé.
- [ ] Exploitation : supervision, alertes, runbook, basculement, rollback.
- [ ] Conformité : journaux, rétention, accès, preuves, reporting.

### B.2 Avant ouverture

- [ ] Sessions connectées et authentifiées, séquences cohérentes.
- [ ] Market data frais, carnet complet, gaps récupérés.
- [ ] Horloge synchronisée, offset et dérive sous seuil.
- [ ] Limites de risque chargées, versionnées, vérifiées.
- [ ] Kill switch testé et accessible.
- [ ] Positions et ordres ouverts réconciliés.
- [ ] Stockage et files disponibles, supervision verte.
- [ ] Fenêtre approuvée, communication et rollback prêts.

### B.3 Runbook d'incident « ordre inconnu »

📐 **[Schéma : cycle de vie d'un ordre et points de contrôle](diagrams/cycle-vie-ordre.svg)**

1. **Détecter** : ordre sans accusé, timeout, exécution non rapprochée, position divergente.
2. **Contenir** : bloquer les nouveaux ordres si nécessaire, conserver annulations, statuts et réconciliation.
3. **Identifier** : `ClOrdID`, `OrderID` venue, session, séquence, timestamps, messages bruts.
4. **Réconcilier** : interroger la venue, comparer ordres, positions, exécutions, documenter chaque écart.
5. **Décider** : annuler, laisser expirer, corriger la position avec validation et trace.
6. **Prouver** : journal, captures, logs, configuration, sign-off.
7. **Prévenir** : idempotence, cache persistant, tests de reconnexion, mise à jour du runbook.

> ⚠️ **Piège** : relancer la passerelle ou renvoyer l'ordre « au cas où » avant réconciliation peut créer un doublon ou aggraver la position.

### B.4 Modèle de rapport d'incident

```text
Titre :
Sévérité :
Détection :
Impact :
Chronologie :
- HH:MM événement, décision, acteur
Systèmes et versions :
Données et ordres concernés :
Actions immédiates :
Réconciliation :
Cause racine :
Actions préventives (propriétaire, échéance) :
Preuves et emplacements :
```

### B.5 Mise en production

- [ ] Artefact construit une fois, signé, digest vérifié au déploiement.
- [ ] Configuration versionnée, hash comparé à l'artefact, validation de schéma réussie.
- [ ] Secrets dans le coffre, rotation testée, aucun secret dans les logs ou images.
- [ ] Environnements séparés, venues de test validées, parité bibliothèques et noyau vérifiée.
- [ ] Charge ouverte avec rafales, gaps, doublons et retards exécutée.
- [ ] Récupération de gap, reconnexion, ordre inconnu et exécution partielle testés.
- [ ] Kill switch testé en nominal et dégradé, annulations autorisées.
- [ ] Réconciliation initiale, contrôles de complétude et sign-off prêts.
- [ ] Supervision, alertes, dashboards, propriétaires et astreinte en place.
- [ ] Runbook testé par une autre personne que l'auteur, commandes paramétrées.
- [ ] Rollback exercé et chronométré avec ordres en vol et données migrées.
- [ ] Fenêtre approuvée, communications prêtes, gel des changements appliqué.

### B.6 Sécurité avant session

- [ ] Identités nominatives par service, séparées par environnement et capacité.
- [ ] MFA active pour les opérateurs, administration via bastion enregistré.
- [ ] Market data sans droit d'envoi d'ordres ni route vers la passerelle d'ordres.
- [ ] Risk et kill switch indépendants, protégés, état visible et journalisé.
- [ ] Accès d'urgence scellé, alertant, temporaire et révocable.
- [ ] Certificats et clés valides, expirations surveillées, double secret prêt.
- [ ] Journaux d'audit actifs, intègres, rétention conforme, accès journalisés.
- [ ] Alertes actives : authentification, coffre, configuration, ordres hors périmètre, export.
- [ ] Artefacts déployés issus du build signé, aucun binaire ou script non tracé.

### B.7 Réconciliation de fin de session

- [ ] Plus aucun nouvel ordre ; ordres ouverts listés et traités selon la politique.
- [ ] Accusés et exécutions attendus reçus, ou manquants déclarés et investigués.
- [ ] Ensemble des `ClOrdID` locaux comparé à l'ensemble des ordres de la venue, pas seulement les totaux.
- [ ] Quantités, prix, frais, soldes et positions comparés par compte et instrument.
- [ ] Chaque écart expliqué, corrigé ou accepté avec justification et propriétaire.
- [ ] Journaux, messages bruts, configuration et versions archivés avec hash.
- [ ] Rapport de réconciliation signé par le responsable autorisé.
- [ ] Actions issues des écarts créées avec échéance et test de non-régression.

### B.8 Modèle de preuve d'acceptation

```text
Identifiant de preuve :
Exigence / critère :
Environnement et topologie :
Artefact (digest, version) :
Configuration (hash, version) :
Jeu de données (source, version, taille) :
Protocole et charge (ouvert/fermé, rafales) :
Résultat mesuré (médiane, p99, p99.9, n, fenêtre) :
Critère et tolérance :
Verdict (OK/KO) et justification :
Emplacement des données brutes et de l'analyse :
Date, auteur, relecteur :
```

### B.9 Fiche de changement

```text
Identifiant :
Type (standard / normal / urgent) :
Objectif et périmètre :
Risque et impact (trading, risk, données, sécurité) :
Fenêtre proposée et gel applicable :
Artefact et configuration cibles :
Vérifications avant (checks, hash, secrets) :
Plan de test et critères de succès :
Plan de rollback (artefact, config, données, sessions) :
Communication (destinataires, canal, heure) :
Approbateurs :
Résultat observé et preuves :
Suivi des actions :
```

---

## Annexe C — Sources et standards

### C.1 Standards et documentation

- **FIX Trading Community** : spécifications FIX, FIXT et profils de marché (vérifie version et profil de ta venue).
- **Spécifications ITCH et OUCH** publiées par les venues et leurs fournisseurs : messages, séquences, snapshots, accusés.
- **Apache Parquet** : `https://parquet.apache.org/docs/` (schéma, métadonnées, encodages, partitions).
- **Apache Kafka** : `https://kafka.apache.org/documentation/` (sémantique de livraison, transactions, rétention).
- **pandas** et **PyArrow** : `https://pandas.pydata.org/docs/` et `https://arrow.apache.org/docs/python/`.
- **Prometheus** et **OpenTelemetry** pour métriques, traces et supervision.
- **Conformité** : règlements et guides applicables à ta juridiction (MiFID II/MiFIR, SEC, régulateurs locaux).

### C.2 Livres et articles

- Larry Harris, *Trading and Exchanges: Market Microstructure for Practitioners*.
- Robert Kissell, *The Science of Algorithmic Trading and Portfolio Management*.
- Maureen O'Hara, *Market Microstructure Theory*.
- Martin Fowler, articles sur l'idempotence, les retries et les sagas.
- Gil Tene, travaux sur la mesure de latence et la coordinated omission.
- Articles publics de venues et fournisseurs sur les gaps de market data et la réconciliation.

### C.3 Outils de laboratoire

```bash
sudo apt install python3-pandas python3-pyarrow tcpdump tshark jq
```

Pour Kafka, Parquet distribué et bases de données, utilise un environnement de laboratoire et des données synthétiques. **Ne connecte jamais un TP à une venue de production.**

### C.4 Normes et cadres

- **Temps** : IEEE 1588 (PTP) et IEEE 802.1AS (gPTP) ; NTP/chrony pour les environnements moins exigeants.
- **Identité et sécurité** : NIST SP 800-63 (identité, authentification), NIST SP 800-207 (zéro confiance).
- **Incidents et continuité** : ISO 22301, NIST SP 800-34, pratiques ITIL/SRE (post-mortem, SLO, budgets d'erreur).
- **Chaîne d'approvisionnement** : SLSA, SBOM SPDX/CycloneDX, gestion du risque fournisseur.
- **Formats** : Parquet, Avro, Protobuf, SBE et bonnes pratiques de partitionnement.
- **Observabilité** : OpenTelemetry, Prometheus, histogrammes, mesure en charge ouverte.
- **Réglementation** : MiFID II/MiFIR, abus de marché, conservation et reporting ; liste indicative, sans valeur d'avis juridique.

> 💡 **Méthode** : note la **version** du standard, la **date** de consultation et le **profil** exact. Un FIX générique ne remplace pas le profil local ; une norme citée doit être vérifiée dans sa version en vigueur.

---

## Annexe D — Aide-mémoire messages et commandes

### D.1 Champs FIX fréquents

| Tag | Signification | Exemple |
|---|---|---|
| `8` | BeginString | `FIX.4.4` |
| `9` | BodyLength | `120` |
| `35` | MsgType | `D` (NewOrderSingle) |
| `11` | ClOrdID | `ORD-0001` |
| `55` | Symbol | `AAPL` |
| `54` | Side | `1` achat, `2` vente |
| `38` | OrderQty | `100` |
| `40` | OrdType | `2` limite |
| `44` | Price | `150.25` |
| `59` | TimeInForce | `0` jour, `1` IOC |
| `150` | ExecType | `0` nouveau, `F` rempli |
| `39` | OrdStatus | `0` nouveau, `2` rempli |
| `10` | CheckSum | `123` |

### D.2 Squelette de message FIX

```text
8=FIX.4.4|9=<longueur>|35=D|49=CLIENT|56=VENUE|34=1|
52=20261224-10:00:00.000|11=ORD-0001|55=AAPL|54=1|
38=100|40=2|44=150.25|10=<checksum>
```

Séparateur réel : SOH (`\x01`). `BodyLength` couvre le corps qui suit `9` ; le checksum est la somme des octets modulo 256 sur le message jusqu'au séparateur précédant `10`. Vérifie toujours sur un message réel de la venue.

### D.3 Types de messages et valeurs fréquentes

| Tag `35` | Message | Usage | Piège |
|---|---|---|---|
| `0` | Heartbeat | Maintien de session | Confondre heartbeat et santé métier |
| `1` | TestRequest | Vérifier la vivacité du pair | Ne pas répondre avec le bon `112` |
| `2` | ResendRequest | Demander les messages manquants | Boucle de resend sans limite |
| `3` | Reject | Rejet de message | Confondre rejet de message et rejet d'ordre |
| `4` | SequenceReset | Resynchroniser les séquences | `GapFillFlag` mal utilisé |
| `5` | Logout | Fermeture propre | Couper sans drainer les ordres |
| `8` | ExecutionReport | Accusé, exécution, annulation, rejet | Lire `150` et `39` ensemble |
| `9` | OrderCancelReject | Échec d'annulation | Croire que l'ordre est annulé |
| `A` | Logon | Ouverture de session | Séquence initiale non vérifiée |
| `D` | NewOrderSingle | Nouvel ordre | `ClOrdID` non idempotent |
| `F` | OrderCancelRequest | Annulation | Ne pas conserver l'`OrderID` d'origine |
| `G` | OrderCancelReplaceRequest | Amendement | Conflit de version ou de priorité |

Valeurs utiles : `54` Side `1` achat, `2` vente ; `40` OrdType `1` market, `2` limit, `3` stop, `4` stop limit ; `59` TimeInForce `0` jour, `1` IOC, `3` FOK, `4` GTC ; `39` OrdStatus `0` nouveau, `1` partiellement rempli, `2` rempli, `4` annulé, `8` rejeté ; `150` ExecType `0` nouveau, `F` rempli, `8` rejeté, `4` annulé. Vérifie la version FIX et le profil de la venue.

### D.4 Correspondance fonctionnelle ITCH / OUCH

| Concept | Market data (type ITCH) | Ordres (type OUCH) |
|---|---|---|
| Ajout d'ordre | Add Order / Add Order MPID | Enter Order |
| Modification | Order Replace | Replace Order |
| Réduction ou suppression | Order Cancel / Order Delete | Cancel Order |
| Exécution | Trade / Order Executed | Executed / Partially Filled |
| Annulation venue | Order Cancel | Canceled / Rejected |
| État système | System Event / Market Participant Position | Login / Accepted / Rejected |
| Référence | Order Reference Number | User Order Reference / Exchange Order ID |

ITCH diffuse le carnet (séquence, snapshot, souvent multicast) ; OUCH porte une session d'ordres. Ne mélange pas les identifiants : la référence d'un ordre dans le flux de marché n'est pas forcément l'identifiant de session côté ordres. Documente le mapping et teste-le sur annulations et remplacements.

### D.5 Schéma de tick minimal

```text
venue, symbol, event_type, venue_ts_ns, recv_ts_ns, sequence,
price_cents, qty, side, event_id, schema_version
```

Documente unité, timezone, source et définition de chaque champ. Un tick sans `event_id` ni `sequence` est difficile à dédupliquer et à rejouer.

### D.6 Commandes d'exploitation et de diagnostic

```bash
ss -ti
nstat -az
tcpdump -i eth0 -nn -tttt -c 500 'tcp port 4001'
tshark -i eth0 -f 'tcp port 4001' -T fields -e frame.time_epoch -e tcp.seq
journalctl -u trading-gateway --since '10 minutes ago'
systemctl status trading-gateway
```

```bash
ethtool -S eth0
tc -s qdisc show dev eth0
chronyc tracking
chronyc sources -v
ptp4l -i eth0 -m -H -s
phc_ctl eth0 get
perf stat -p <pid> -e cycles,instructions,cache-misses -I 1000
cat /proc/interrupts
taskset -pc <pid>
jq '.orders[] | select(.status=="UNKNOWN")' orders.json
python3 -c "import pyarrow.parquet as pq; print(pq.read_schema('ticks.parquet'))"
```

Vérifie unités et droits ; `perf`, `tc` et `ptp4l` peuvent modifier le comportement du système ou exiger des privilèges. En production, privilégie les commandes en lecture et journalise leur exécution.

### D.7 Calculs Python et contrôles

```python
from __future__ import annotations
import math

def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]

def vwap(prices_cents: list[int], quantities: list[int]) -> float:
    return sum(p * q for p, q in zip(prices_cents, quantities)) / sum(quantities) / 100

print(percentile([58, 65, 62, 120, 70], 99))            # 120
print(vwap([10_010, 10_020, 10_015], [100, 50, 200]))   # ~100.15
```

```python
def fix_checksum(body_without_checksum: str) -> int:
    return sum(ord(ch) for ch in body_without_checksum) % 256

def validate_order(order: dict, seen: dict[str, str]) -> tuple[bool, str]:
    clordid = order.get("clordid")
    if not clordid:
        return False, "clordid manquant"
    if clordid in seen:
        return True, f"doublon idempotent -> {seen[clordid]}"
    if order.get("qty", 0) <= 0:
        return False, "quantite invalide"
    if order.get("price_cents", 0) <= 0:
        return False, "prix invalide"
    return True, "accepte"

def reconcile(local: dict[str, int], venue: dict[str, int]) -> dict[str, tuple[int, int]]:
    keys = set(local) | set(venue)
    return {k: (local.get(k, 0), venue.get(k, 0)) for k in sorted(keys)
            if local.get(k, 0) != venue.get(k, 0)}
```

En production, le registre d'idempotence est **persistant**, indexé par `ClOrdID`, et le retry dépend de l'état de l'ordre (envoyé, accusé, exécuté, rejeté). Le checksum s'applique au message sérialisé avec le séparateur réel, avant `10`.

### D.8 Formulaire de calcul

| Grandeur | Formule | Exemple |
|---|---|---|
| Débit | `msg/s × taille_moy_octets × 8 / 1e6` = Mbit/s | 60 000 × 90 o → 43,2 Mbit/s |
| Stockage jour | `débit_octets/s × durée_session_s / 1e9` = Go | 5,4 Mo/s × 23 400 s → 126,36 Go |
| Enveloppe | `moyenne × facteur_pic × réplicas / compression` | 167,31 × 3 / 2,5 → 200,77 Go/j |
| Latence bout en bout | somme des étages d'un même échantillon | 12 + 13 + 15 + 18 = 58 µs |
| Percentile nearest-rank | trier, index `ceil(q/100 × n) − 1`, borne 0 | n=5, q=99 → index 4 |
| Loi de Little | `L = λ × W` | 10 000 msg/s × 20 ms = 200 en vol |
| VWAP | `Σ(prix × qté) / Σ(qté)` sur les trades d'une fenêtre | 100,1429 |
| Position projetée | courante + ordres ouverts non exécutés + ordre entrant | 1 000 + 100 = 1 100 |
| Dérive d'horloge | `Δoffset / Δtemps` en µs/s ou ppm | 100 µs sur 60 s ≈ 1,7 ppm |

**Little appliqué à une file** : `λ = 10 000 msg/s`, `W = 20 ms` → `L = 200` messages en vol ; une file de capacité 200 est exactement à la limite avant rejet ou backpressure.

---

## Annexe E — Corrigés des TP, ateliers et de l'examen

### E.1 TP 1 — Modèle de flux et budget

```text
XNAS: pps=90,000 mbps=57.6 stockage_go_jour=168.48 maj_par_symbole=112.5
XEUR: pps=45,000 mbps=23.0 stockage_go_jour=67.39 maj_par_symbole=150.0
total_pps=135,000 debit_mbps=80.64
budget_us=190 marge_us=10
verdict=OK
```

- 6,5 h de session = 23 400 s. XNAS : 57,6 Mbit/s × 23 400 / 8 ≈ 168,48 Go/jour ; XEUR : 23,04 Mbit/s → 67,39 Go/jour.
- Le dimensionnement inclut facteur de pic, réplicas, index, snapshots et compression.
- Le tick-to-trade n'inclut ni la latence venue, ni l'exécution, ni l'accusé.
- Rejeu : ticks, données de référence, versions du code et de la configuration, timestamps venue et réception.

**Erreurs fréquentes** : oublier le facteur de pic, mal convertir bits/octets, compter le tick-to-ack dans le budget tick-to-trade.

### E.2 TP 2 — Message FIX

```text
type=D id=ORD-0001 symbole=AAPL
side=1 qty=100 prix=150.25
checksum=102 valide=True manquants=[]
statut=OK
```

<details><summary>Voir la réponse</summary>

Le checksum vaut **102** et `valide=True` lorsque séparateur et encodage sont ceux attendus. Il se calcule sur le message complet jusqu'au champ `10`, somme des octets modulo 256. Ajouter un champ change `BodyLength` et checksum. Une séquence inattendue déclenche un resend ou une reconnexion selon la politique, avec logs des deux côtés. FIX est lisible et interopérable ; SBE est plus compact mais impose un schéma strict et versionné.

</details>

**Erreurs fréquentes** : checksum calculé sur un séparateur qui n'est pas SOH, champ `9` oublié dans le périmètre, message accepté sans vérifier `10`.

### E.3 TP 3 — Carnet d'ordres

```text
best_bid=10010 best_ask=10050 spread_cents=40
niveaux_bid=[(10010, 150), (10000, 200)]
niveaux_ask=[(10050, 90)]
gap=(7, 7) etat=INCOMPLET
```

- Le gap est détecté **avant** d'appliquer l'événement 8 : carnet `INCOMPLET`, aucune décision.
- Récupération par snapshot ou replay, puis raccordement des incréments.
- Prix en entiers (ticks ou cents) ou décimales exactes, jamais en flottants approximatifs.

<details><summary>Voir la réponse</summary>

Un gap de séquence signifie qu'un ou plusieurs messages n'ont pas été reçus. Appliquer l'événement suivant sur un carnet déjà incomplet produirait un état faux sans erreur visible. Il faut marquer le carnet `INCOMPLET`, bloquer les décisions, demander une récupération (snapshot, replay, resynchronisation) et alerter si le gap ne se résorbe pas.

</details>

### E.4 TP 4 — Contrôles pré-trade

```text
O1: ACCEPTE position=1400 notionnel=3005000
O2: REJET motif=position
O3: ACCEPTE position=1000 notionnel=6008000
O4: REJET motif=quantite
O5: ACCEPTE position=1100 notionnel=1500000
O6: REJET motif=debit
position_finale=1100 acceptes=3
```

- Position projetée = courante + ordres ouverts non exécutés + ordre entrant ; les exécutions entre deux lignes font évoluer la position de départ.
- Retry : même `ClOrdID`, cache persistant.
- Prix aberrant comparé au meilleur bid/ask avec seuil en ticks ; tick et lot propres à la venue.
- Le kill switch laisse passer annulations et réconciliation.

**Erreurs fréquentes** : tester la position courante seule, oublier notionnel ou débit, rejeter un doublon au lieu de le traiter comme idempotent.

### E.5 TP 5 — Ticks Parquet

```text
lignes=5 partitions=['date=2026-12-24']
colonnes=['symbol', 'price_cents', 'qty', 'notional_cents', 'date']
AAPL: ticks=3 qty=350 vwap=100.1429
MSFT: ticks=2 qty=30 vwap=200.0667
```

<details><summary>Voir la réponse</summary>

Le VWAP AAPL vaut **100,1429** pour 350 unités sur 3 ticks, celui de MSFT **200,0667** pour 30 unités sur 2 ticks. Les prix et notionnels sont en cents pour rester exacts. Le VWAP se calcule sur les ticks de **trade**, pas sur les quotes ; partitionner par date limite le nombre de fichiers alors qu'un partitionnement par symbole créerait des milliers de petits fichiers. Kafka exige de choisir at-least-once ou exactly-once, avec identifiant d'événement et déduplication.

</details>

### E.6 TP 6 — Latence tick-to-trade

```text
E1: ingestion=12 carnet=13 decision=15 sortie=18 tick_to_trade=58
E2: ingestion=15 carnet=15 decision=15 sortie=20 tick_to_trade=65
E3: ingestion=10 carnet=18 decision=20 sortie=14 tick_to_trade=62
E4: ingestion=30 carnet=30 decision=30 sortie=30 tick_to_trade=120
E5: ingestion=15 carnet=15 decision=20 sortie=20 tick_to_trade=70
ingestion_p50=15 tick_to_trade_p50=65 tick_to_trade_p99=120 tick_to_ack_p99=500
```

- Tri : `[58, 62, 65, 70, 120]` ; p50 = 65 (index 2), p99 = 120 (index 4).
- p99 tick-to-trade et tick-to-ack ne s'additionnent pas : distributions et périmètres différents. Le tick-to-ack inclut l'attente de l'accusé et la latence venue.
- Charge fermée = queue sous-estimée ; utilise une charge ouverte avec timestamps planifiés.

### E.7 Ateliers 7 à 10

#### Atelier 7 — Plan de déploiement

```text
configuration=OK secrets=OK artefact=OK rollback=OK connectivite=OK
horloge=OK risk=OK kill_switch=OK supervision=OK reconciliation=OK
fenetre=KO verdict=BLOQUE
```

**Points de contrôle** : la fenêtre non approuvée bloque le déploiement. Avant ouverture : séquences, carnet initial, horloge, limites, kill switch. Un changement de schéma doit être compatible ou en expand/contract.

#### Atelier 8 — Incident

```text
score=12 severite=SEV1
- activer le kill switch pour les nouveaux ordres
- verifier la session, les sequences et les ordres ouverts
- demander un snapshot et marquer le carnet incomplet
- lancer la reconciliation positions/ordres/executions
- ouvrir un journal d'incident horodate et nommer un commandant
```

**Réponses attendues** : kill switch bloquant les nouveaux ordres mais laissant annulations et réconciliation ; conservation des messages bruts, IDs, timestamps, logs, configuration et captures ; réconciliation signée.

📐 **[Schéma : résilience et gestion d'incident](diagrams/resilience-incident.svg)**

#### Atelier 9 — Audit sécurité

```text
[haute] MFA absente pour les operateurs
[haute] secrets hors coffre
[haute] service market data autorise a envoyer des ordres
[moyenne] artefacts non signes
total=4
```

**Priorités** : séparation market data / ordres, secrets, MFA. Accès d'urgence temporaire, tracé et révoqué. Artefacts signés et vérifiés au déploiement.

#### Atelier 10 — Preuves finales

```text
latence=OK gaps=OK reconciliation=OK risk=OK kill_switch=OK
audit=OK securite=OK rollback=OK runbook=OK verdict=PRET
```

**Points de contrôle** : un verdict automatique ne remplace ni la revue humaine, ni le plan de communication, ni la fenêtre approuvée. Le rejeu doit être reproductible avec les versions de schéma, de code et de configuration.

### E.8 Corrigé de l'examen — Partie 1

Barème indicatif : 10 questions, 3 points chacune (30 points).

1. **Sans séquence** : impossible de détecter gap, doublon ou désordre ; le carnet peut être faux sans erreur visible.
2. **Snapshot vs incrément** : snapshot = image complète, incrément = mise à jour ; gap récupéré par snapshot, replay ou resynchronisation, carnet incomplet entre-temps.
3. **Idempotence** : un retry répété ne crée pas de doublon ; sans elle, timeout + retry envoie deux ordres identiques.
4. **Pré-trade** : quantité, notionnel, position projetée, prix/tick, compte/instrument, session, débit, kill switch ; priorité aux pertes immédiates.
5. **VWAP** : dépend de la fenêtre, du filtre trades/quotes, de la source et de l'unité de prix.
6. **Latences** : tick-to-trade = tick → envoi ; tick-to-ack = tick → accusé ; round-trip = aller-retour venue ; elles ne s'additionnent pas.
7. **Redémarrage** : peut renvoyer des ordres non réconciliés, créer des doublons ou aggraver une position incohérente ; il doit être contrôlé et idempotent.
8. **Preuves** : messages bruts, `ClOrdID`, `OrderID`, séquences, timestamps, logs de session, accusés, exécutions, configuration, captures.
9. **Séparation** : market data sans capacité d'ordre (rôles, identités, réseau, permissions) ; une compromission du flux ne doit pas devenir compromission d'ordres.
10. **Rejeu** : ticks, schéma versionné, configuration, code, données de référence, horloges documentées.

<details><summary>Voir la réponse</summary>

Question 6 : le tick-to-trade mesure le temps entre réception d'un tick et envoi de l'ordre ; le tick-to-ack va jusqu'à l'accusé de la venue et inclut l'attente réseau et la latence de la venue. Additionner leurs p99 compterait deux fois une partie du parcours et mélangerait deux distributions mesurées sur des échantillons différents.

</details>

### E.9 Corrigé de l'examen — Partie 2 (calculs)

Barème indicatif : 30 points (12 + 10 + 8).

**2.1 Débits et stockage.** XA : `60 000 × 90 = 5 400 000` o/s = 43,2 Mbit/s. XB : `25 000 × 70 = 1 750 000` o/s = 14 Mbit/s. Total : **85 000 msg/s**, **57,2 Mbit/s**.

| Poste | Calcul | Résultat |
|---|---|---|
| Stockage XA | `5,4e6 × 23 400 / 1e9` | 126,36 Go/jour |
| Stockage XB | `1,75e6 × 23 400 / 1e9` | 40,95 Go/jour |
| Total moyen | somme | 167,31 Go/jour |
| Pic ×4 | `167,31 × 4` | 669,24 Go/jour |
| 3 copies, compression 2,5, moyenne | `167,31 × 3 / 2,5` | 200,77 Go/jour |
| 3 copies, compression 2,5, pic | `669,24 × 3 / 2,5` | 803,09 Go/jour |

Documente le choix : le pic sert l'enveloppe de capacité, la moyenne le coût de stockage courant.

**2.2 Carnet et exécution.** Best bid 100,10 ; best ask 100,30 ; spread 0,20. Position projetée : `1 000 + 100 = 1 100`, acceptable à la limite. L'ordre limite à 100,40 exécute **60** unités à 100,30 puis **40** à 100,40 : position finale 1 100, reliquat 0. Toute quantité supplémentaire est bloquée. Contrôles : notionnel, prix/tick, lot, session, instrument, débit, kill switch, pouvoir d'achat.

**2.3 Latences.** `[60, 70, 65, 130, 80]` µs, moyenne `405/5 = 81` µs. Tri : `[60, 65, 70, 80, 130]` ; p50 = **70** µs (index 2), p99 = **130** µs (index 4). Un timestamp venue supérieur au local peut venir d'un offset d'horloge, d'une unité ou timezone erronée, d'un timestamp futur ou d'un autre domaine. Vérifie PTP/NTP, unité, timezone et point de capture ; ne traite pas une latence négative comme réelle.

<details><summary>Voir la réponse</summary>

Sur un carnet où l'ask 100,30 porte 60 unités, un ordre limite à 100,40 exécute 60 unités au meilleur ask (100,30) puis 40 au prix limite (100,40). La position passe de 1 000 à 1 100, ce qui atteint la limite une fois le risque projeté recalculé ; le reliquat est nul. Le contrôle de position doit être refait après chaque exécution partielle, car une quantité supplémentaire pourrait dépasser la limite.

</details>

### E.10 Corrigé de l'examen — Partie 3 (cas 1 et 2)

Barème indicatif : 40 points, 20 par cas ; 40 % diagnostic, 35 % décision/actions, 25 % preuves/prévention.

**Cas 1 — perte de flux market data.** Causes : perte multicast, buffer, filtre, désynchronisation, switch, redémarrage. Contrôles : séquence, gap, fraîcheur, état du carnet, compteurs NIC/switch. Réponse : carnet incomplet, décisions bloquées, snapshot demandé, risk alerté, kill switch envisagé, communication. Corrections : surveillance des gaps, récupération automatique bornée, tests de perte, runbook, preuves.

**Cas 2 — ordre inconnu après timeout et retry.** Sans idempotence, le retry crée un deuxième ordre. Actions : kill switch pour les nouveaux ordres, annulations et réconciliation conservées, identification des deux ordres, interrogation de la venue, correction de position validée et tracée. Prévention : `ClOrdID` stable, cache persistant, tests de reconnexion, réconciliation automatique, runbook et revue.

### E.11 Cas supplémentaires — corrigés détaillés

#### Cas 3 — Le risk indisponible en pleine séance (20 points)

**Énoncé résumé** : à 11:40, le heartbeat du risk disparaît ; les stratégies continuent d'envoyer ; la passerelle accepte grâce au cache local ; 12 s plus tard, l'astreinte découvre que le risk principal est arrêté et que le secours n'a jamais été testé ; annonce macro dans dix minutes.

**1. Qualification et containment (6 pts).** Identifier l'impact (aucun contrôle dynamique de position/notionnel), l'heure de perte, les stratégies concernées, les ordres envoyés depuis la panne et les positions projetées. Activer le kill switch pour les nouveaux ordres en laissant annulations, statuts et réconciliation. Ne pas s'appuyer sur le cache local comme preuve de contrôle sans vérifier fraîcheur et version. *Barème : 2 pts kill switch et opérations conservées, 2 pts périmètre, 2 pts préservation des logs et de l'état.*

**2. Décision risk (7 pts).** Choisir entre attendre la reprise, basculer sur un risk de secours **testé**, ou utiliser des limites statiques bornées avec validation humaine. Justifier selon l'impact, la durée et la proximité de l'annonce. Réduire périmètre et limites si la reprise n'est pas immédiate. Vérifier configuration, horloge et positions avant reprise. « Continuer avec le cache sans contrôle » est inacceptable sans analyse et plafond. *Barème : 3 pts décision argumentée, 2 pts limites/périmètre, 2 pts vérifications.*

**3. Reprise et preuves (7 pts).** Ne rouvrir qu'après heartbeat stable, réconciliation des ordres envoyés pendant la panne, contrôle des positions et test du risk. Conserver chronologie, messages, logs, état du cache, configuration et décision signée. Post-mortem : pourquoi le secours n'était pas testé, pourquoi la bascule n'est pas automatique ou encadrée, comment détecter plus vite. Actions : redondance testée, watchdog avec alerte, mode fail-closed ou limites statiques documentées, exercice de bascule. *Barème : 3 pts reprise contrôlée, 2 pts preuves, 2 pts actions préventives.*

<details><summary>Voir la réponse</summary>

Une session vivante et un cache local ne valent pas contrôle de risque. Dès la perte du heartbeat, la passerelle devrait refuser les nouveaux ordres ou basculer sur un mode borné explicitement approuvé. L'absence de test du risk de secours transforme une panne limitée en risque non borné à dix minutes d'une annonce. Le kill switch contient le risque, la réconciliation des ordres envoyés pendant la panne conditionne la reprise, et le post-mortem doit rendre la bascule testable et la détection plus rapide.

</details>

#### Cas 4 — La clé de session dans les logs (20 points)

**Énoncé résumé** : un champ `RawMessage` contenant la clé de session FIX apparaît dans les logs de debug d'un service de supervision ; logs conservés 30 jours sur un serveur accessible à l'équipe d'exploitation ; aucune alerte.

**1. Évaluation (5 pts).** Qualifier l'exposition : nature du secret, durée, nombre de lecteurs, accès externes, usage de la clé. Considérer la clé comme **compromise**. Identifier sessions et comptes concernés ; vérifier si des ordres ont été envoyés pendant la période. *Barème : 2 pts qualification, 2 pts périmètre, 1 pt horodatage/domaine.*

**2. Confinement (5 pts).** Révoquer et rotationner via la procédure de double secret ou une fenêtre de bascule ; invalider les sessions si nécessaire ; examiner journaux de session et d'ordres ; activer le kill switch en cas d'activité suspecte ; restreindre l'accès au serveur de logs et préserver les preuves. *Barème : 2 pts révocation/rotation, 2 pts examen des ordres, 1 pt preuves.*

**3. Correction et prévention (7 pts).** Supprimer le log du champ sensible, activer le masquage par défaut, revoir les niveaux de log en production, réduire la rétention des logs de debug, restreindre l'accès et chiffrer, ajouter un scan de secrets dans le code et les logs, tester la détection d'accès au coffre et d'exfiltration, alerter sur l'usage anormal de la clé. *Barème : 3 pts correction immédiate, 2 pts contrôles de prévention, 2 pts détection/test.*

**4. Preuves et notification (3 pts).** Dossier d'incident, chronologie, décisions, hashes des logs, accès au serveur, notification conformité/sécurité selon la politique, actions avec propriétaires et échéances.

> ⚠️ **Piège** : supprimer les logs de debug pour « effacer » la fuite détruit les preuves et empêche de savoir si la clé a été utilisée. On limite l'accès, on archive avec hash, puis on remplace par des logs masqués.

### E.12 Barème indicatif des cas supplémentaires

Chaque cas est noté sur 20 points : 40 % diagnostic et qualification, 35 % décision et actions immédiates, 25 % preuves et prévention. Un cas réussi exige au moins un mécanisme correct, une action ordonnée, une preuve conservée et une mesure préventive testable. Une réponse qui désactive risk, kill switch ou annulations sans analyse documentée perd les points de sécurité et de décision.

---

## 🧾 Formulaire de poche

1. **Débit** : `msg/s × taille_moy_octets × 8 / 1e6` = Mbit/s.
2. **Stockage** : `débit_octets/s × durée_session_s / 1e9` = Go/jour ; puis `× réplicas / compression`.
3. **Enveloppe de capacité** : `moyenne × facteur_pic × réplicas / compression` ; documenter pic et moyenne.
4. **Bande passante** : somme des flux utiles × (1 + marge) ; jamais la moyenne seule.
5. **Loi de Little** : `L = λ × W` ; comparer `L` à la capacité de file et à la latence cible.
6. **Percentile nearest-rank** : trier, index `ceil(q/100 × n) − 1`, borne 0 ; publier `n` et la fenêtre.
7. **Latence bout en bout** : somme des étages d'un même échantillon ; ne pas additionner des p99 différents.
8. **Tick-to-trade** = tick → envoi ; **tick-to-ack** = tick → accusé (inclut la venue).
9. **Dérive d'horloge** : `Δoffset / Δtemps` en µs/s ou ppm ; offset instantané ≠ dérive.
10. **VWAP** : `Σ(prix × qté) / Σ(qté)` sur les trades d'une fenêtre définie, prix exacts.
11. **Position projetée** : courante + ordres ouverts non exécutés + ordre entrant, recalculée après chaque exécution partielle.
12. **Idempotence** : même `ClOrdID` pour un retry, registre persistant indexé par identifiant, décision liée à l'état de l'ordre.
13. **Checksum FIX** : somme des octets modulo 256 sur le message sérialisé avant `10`, séparateur SOH réel.
14. **Gap de séquence** : détecter avant d'appliquer l'événement suivant, marquer incomplet, récupérer par snapshot ou replay.
15. **Réconciliation** : comparer les **ensembles** d'identifiants, quantités, prix, statuts, positions, soldes et frais ; un total égal peut cacher deux erreurs compensées.
16. **Kill switch** : bloquer les nouveaux ordres, autoriser annulations, statuts, réconciliation et flatten contrôlé ; le tester régulièrement.
17. **Sécurité** : pas de secret dans les logs, market data sans capacité d'ordre, risk et kill switch indépendants, artefacts signés, preuves avec hash.
18. **Reprise après incident** : heartbeat stable + réconciliation + positions vérifiées + risk testé + décision signée avant réouverture.

> 💡 **Idée clé** : en trading, la vitesse ne sert à rien sans **exactitude de l'état**. Séquence, horloge, idempotence et réconciliation sont les quatre garde-fous qui transforment des flux rapides en décisions fiables.
