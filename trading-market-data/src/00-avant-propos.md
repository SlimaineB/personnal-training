# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours s'adresse aux ingénieurs qui construisent ou exploitent une infrastructure de trading : market data, passerelles d'ordres, stockage de ticks, supervision et sécurité. Il relie les **protocoles** (FIX, SBE, ITCH, OUCH), les **flux** (multicast, order books), les **contrôles** (risk, conformité), le **stockage** (Parquet, Kafka) et l'**exploitation** (latence, incidents, runbook). L'objectif n'est pas de réimplémenter un matching engine, mais de comprendre les contrats, les points de rupture et les décisions d'architecture qui rendent une plateforme fiable et défendable. Le fil rouge est une plateforme de trading multi-venues : ingestion de market data, reconstruction de carnets, passerelle d'ordres FIX, contrôles pré-trade, journal d'audit, stockage de ticks et supervision. Chaque module ajoute une couche : panorama, protocoles, market data, ordres et risk, stockage, temps et latence, déploiement, résilience et conformité, sécurité, puis projet final. Les exemples Python 3.10 sont exécutables avec des données synthétiques ; les connexions réelles à un exchange, à Kafka ou à un broker ne sont jamais exécutées dans le support.

## Parcours du chapitre

- Parcours et travaux pratiques
- Les principes directeurs
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours s'adresse aux ingénieurs qui construisent ou exploitent une infrastructure de trading : market data, passerelles d'ordres, stockage de ticks, supervision et sécurité. Il relie les **protocoles** (FIX, SBE, ITCH, OUCH), les **flux** (multicast, order books), les **contrôles** (risk, conformité), le **stockage** (Parquet, Kafka) et l'**exploitation** (latence, incidents, runbook). L'objectif n'est pas de réimplémenter un matching engine, mais de comprendre les contrats, les points de rupture et les décisions d'architecture qui rendent une plateforme fiable et défendable.

Le fil rouge est une plateforme de trading multi-venues : ingestion de market data, reconstruction de carnets, passerelle d'ordres FIX, contrôles pré-trade, journal d'audit, stockage de ticks et supervision. Chaque module ajoute une couche : panorama, protocoles, market data, ordres et risk, stockage, temps et latence, déploiement, résilience et conformité, sécurité, puis projet final. Les exemples Python 3.10 sont exécutables avec des données synthétiques ; les connexions réelles à un exchange, à Kafka ou à un broker ne sont jamais exécutées dans le support.

> **Avertissement**
> Les systèmes de trading manipulent de l'argent, des ordres et des données réglementées. Les exemples sont pédagogiques et ne constituent ni un conseil d'investissement ni une implémentation certifiée. Ne testez jamais une passerelle, un contrôle de risque ou un changement de protocole sur une connexion de production sans environnement de recette, limites, kill switch et procédure de rollback.

**Durée** : environ 40 heures, TP inclus, plus 2 heures d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : Linux, réseau TCP/IP, Python, notions de finance de marché et de données.

## Parcours et travaux pratiques

| Module | Contenu | TP / atelier |
|---|---|---|
| **1 : Panorama du trading et de l'infrastructure** | Venues, acteurs, cycle de vie d'un ordre, market data, colocation, latence, réglementation | TP 1 : modèle de flux et budget |
| **2 : FIX, FIXT, SBE, ITCH, OUCH** | Sessions FIX, tags, heartbeats, séquences, encodage binaire, messages de marché | TP 2 : parseur FIX et contrôle |
| **3 : Market data, multicast et carnets** | Snapshots, incréments, séquences, gaps, reconstruction, best bid/ask, profondeur | TP 3 : reconstruction de carnet |
| **4 : Order entry, gateways et risk** | Nouvel ordre, amendement, annulation, idempotence, limites, pré-trade, kill switch | TP 4 : contrôles pré-trade |
| **5 : Stockage et traitement des ticks** | Schémas, Parquet, partitions, Kafka, rejeu, qualité, VWAP, agrégats | TP 5 : ticks Parquet et VWAP |
| **6 : Temps et latence de bout en bout** | Horodatage, ingestion, décision, sortie, percentiles, mesure, biais | TP 6 : latence tick-to-trade |
| **7 : Déploiement et exploitation** | Environnements, configuration, secrets, déploiement, supervision, capacité | Atelier : plan de déploiement |
| **8 : Résilience, incident et conformité** | Panne, reconnexion, gaps, réconciliation, audit, rétention, réglementation | Atelier : incident et preuves |
| **9 : Sécurité des systèmes de trading** | Identités, sessions, secrets, segmentation, menaces, kill switch, revue | Atelier : audit sécurité |
| **10 : Projet réel** | Plateforme market data et passerelle d'ordres, acceptance, runbook, rollback | Atelier final |

Les corrigés des TP, ateliers et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un aide-mémoire des messages et commandes (D).

## Les principes directeurs

1. **Un ordre est un contrat.** Chaque message a une sémantique, un identifiant, un état et une trace. L'idempotence et la réconciliation ne sont pas optionnelles.
2. **La donnée de marché est périssable.** Un prix tardif peut être plus dangereux qu'une absence de prix ; la fraîcheur et la séquence font partie de la donnée.
3. **La latence se mesure de bout en bout.** Séparez ingestion, décision, risque, sortie et acquittement, avec des horloges cohérentes.
4. **Le risk est un chemin, pas un formulaire.** Les limites doivent être appliquées avant l'envoi, avec un kill switch testé et une trace auditable.
5. **La perte et le désordre sont normaux.** Séquences, gaps, snapshots, rejeu et idempotence doivent être conçus dès le départ.
6. **Le stockage doit être rejouable.** Un tick stocké sans schéma, sans version et sans horodatage est difficile à défendre.
7. **La conformité se prouve.** Journaux, rétention, horodatage, contrôle d'accès et procédures doivent résister à un audit.
8. **La sécurité protège l'argent et la réputation.** Une session compromise peut envoyer des ordres ; le moindre privilège et la surveillance sont essentiels.
9. **L'exploitation fait partie du produit.** Runbook, basculement, supervision et rollback sont livrés avec le code.
10. **Mesurez, puis décidez.** Un benchmark sans charge, sans horloge et sans distribution n'est pas une preuve.

À la fin du cours, vous devez être capable de décrire un flux de market data, parser et contrôler des messages FIX, reconstruire un carnet, appliquer des contrôles pré-trade, stocker et rejouer des ticks, mesurer une latence tick-to-trade, préparer un déploiement et répondre à un incident avec des preuves.
<!-- DETAIL:FIN -->
