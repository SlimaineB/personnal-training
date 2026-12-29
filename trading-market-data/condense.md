# Version condensée — Trading & Market Data Infrastructure

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. Un ordre est un contrat et un cycle de vie

Chaque intention reçoit un `ClOrdID` (Client Order ID, identifiant client stable), la venue attribue un `OrderID` et chaque exécution un `ExecID`, tous persistés avant l'envoi. L'état local est explicite, de l'intention à l'accusé (ACK), à l'exécution partielle, à l'annulation ou au rejet. Un timeout ne signifie pas échec : l'ordre reste inconnu et se réconcilie, jamais ne se réémet avec un nouvel identifiant.

[Approfondir : cycle de vie et idempotence →](cours-complet.html#41-cycle-de-vie-idempotence-et-reconciliation)

### 2. La donnée de marché est périssable

Un flux combine un snapshot (état complet du carnet à une séquence donnée) et des incréments séquentiels. Si un numéro de séquence saute (gap), le carnet devient incomplet ou croisé ; un prix valide mais vieux vaut moins qu'une absence de prix. On gèle la décision, on demande un snapshot et on reprend strictement après le gap.

[Approfondir : séquences, gaps et récupération →](cours-complet.html#31-sequences-gaps-et-recuperation)

### 3. FIX et binaires : deux façons de parler à la venue

FIX (Financial Information eXchange) est un protocole texte à tags avec en-tête, longueur, checksum et numéro de séquence, mais surtout une session à états : Logon, Heartbeat, TestRequest, ResendRequest. SBE, ITCH et OUCH sont binaires, compacts, sensibles à l'endianness, aux offsets et à la version de schéma ; un octet décalé produit un prix plausible mais faux. ITCH diffuse le market data, OUCH porte les ordres.

[Approfondir : FIX, FIXT, SBE, ITCH et OUCH →](cours-complet.html#20-comprendre-les-concepts)

### 4. Passerelle idempotente et risque pré-trade

Une passerelle idempotente associe un `ClOrdID` stable à un journal durable (WAL, Write-Ahead Log) et à un cache persistant d'état : un retry rejoue la même intention. Avant l'envoi, les contrôles pré-trade vérifient quantité, notionnel, prix, débit, session et position projetée (position courante plus ordres ouverts), avec rejet journalisé et fail-closed (refus en cas de doute). Le kill switch, arrêt d'urgence des nouveaux ordres, doit être indépendant du composant de trading.

[Approfondir : chaîne de contrôles pré-trade →](cours-complet.html#42-tp-4-chaine-de-controles-pre-trade)

### 5. Le stockage de ticks doit être rejouable

Un tick est un événement de marché horodaté ; le rejeu déterministe exige schéma versionné, unités explicites, prix entiers en ticks, `event_id`, séquence et deux temps (événement et ingestion). Parquet est immuable : on versionne un nouveau fichier plutôt que de modifier en place. Flottants, timezone oubliée ou séquence absente rendent backtests et post-mortems faux.

[Approfondir : schéma, qualité et rejeu →](cours-complet.html#51-schema-qualite-et-rejeu)

### 6. La latence se lit par segments et par horloges

Le tick-to-trade s'arrête à l'envoi de l'ordre ; le tick-to-ack ajoute le réseau et la venue ; le round-trip mesure l'aller-retour. On les exprime en percentiles (p99 = délai respecté par 99 % des mesures) sur des horloges d'un même domaine, en charge ouverte. Soustraire des horloges différentes, moyenner des percentiles ou mesurer en charge fermée donne un chiffre ininterprétable.

[Approfondir : métriques et SLO →](cours-complet.html#61-definir-les-metriques-et-les-slo)

### 7. Incident : contenir, réconcilier, prouver

Face à un ordre inconnu, on gèle les envois, on interroge la venue et on réconcilie ordres, exécutions et positions avec des preuves horodatées. On ne redémarre pas pour renvoyer les ordres en attente, et on n'efface pas les logs. Déploiement, sécurité et exploitation font partie du produit : configuration versionnée, secrets en coffre, mTLS (TLS mutuel), moindre privilège, canary/shadow, rollback testé et runbook (procédure d'exploitation).

[Approfondir : réconciliation, preuves et incident →](cours-complet.html#81-reconciliation-preuves-et-incident)

## Les 5 pièges à éviter

- Réémettre en timeout avec un nouveau `ClOrdID` : doublon et position fantôme.
- Appliquer des incréments après un gap ou décider sur un carnet croisé.
- Parser FIX avec `split('|')` sans contrôle ni déduplication persistante.
- Contrôler la position courante au lieu de la position projetée, ou un kill switch dans le processus fautif.
- Redémarrer et renvoyer les ordres en attente, ou modifier un Parquet en place.

## Si vous ne retenez que cinq choses

- Un ordre est un contrat identifié et idempotent.
- Market data : séquence continue et fraîcheur vérifiée.
- Le risque s'applique avant l'envoi, sur la position projetée.
- La latence n'a de sens qu'entre horloges d'un domaine connu.
- Un incident se règle par contenance, réconciliation et preuves.
