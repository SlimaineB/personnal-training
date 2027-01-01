# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce chapitre (Annexe A : Glossaire) complète le cours : il précise le cadre, les règles ou les ressources utiles.

## Parcours du chapitre

- A.1 Termes de mesure et de latence
- A.2 Termes d'exploitation et de résilience
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
| Terme | Définition opérationnelle |
|---|---|
| **Best bid / best ask** | Meilleur prix acheteur et meilleur prix vendeur d'un carnet. |
| **Carnet d'ordres** | État des niveaux de prix et des quantités en attente pour un instrument. |
| **ClOrdID** | Identifiant client d'un ordre, utilisé pour l'idempotence et la réconciliation. |
| **Colocation** | Placement d'un serveur près de la venue pour réduire la propagation. |
| **Conflation** | Agrégation de mises à jour pour réduire le débit, au prix d'une perte de détail. |
| **Coordinated omission** | Biais où les événements retardés ou non émis ne sont pas comptés dans la mesure. |
| **FIX** | Protocole texte standardisé pour les sessions d'ordres et d'exécution. |
| **FIXT** | Extension de FIX pour des marchés ou des profils spécifiques. |
| **Gap de séquence** | Absence d'un ou plusieurs messages dans un flux numéroté. |
| **Idempotence** | Propriété qui garantit qu'un retry ne crée pas un effet supplémentaire. |
| **ITCH** | Protocole de market data binaire, souvent utilisé pour les carnets. |
| **Kill switch** | Mécanisme qui bloque ou annule des ordres en cas d'incident. |
| **Latence** | Temps entre un événement et son effet observable. |
| **Market data** | Données de marché : prix, profondeur, trades, statuts, référence. |
| **Multicast** | Diffusion d'un flux à plusieurs abonnés via un arbre de distribution. |
| **OUCH** | Protocole binaire d'envoi d'ordres. |
| **Parquet** | Format colonnaire compressé adapté au stockage et au rejeu. |
| **Pré-trade** | Contrôles effectués avant l'envoi d'un ordre. |
| **Reconnexion** | Rétablissement d'une session après une coupure, avec resynchronisation. |
| **Réconciliation** | Comparaison des états internes, des accusés, des exécutions et des positions. |
| **SBE** | *Simple Binary Encoding* : encodage binaire avec schéma versionné. |
| **Séquence** | Numéro d'ordre d'un message dans un flux. |
| **Snapshot** | Image complète de l'état du marché à un instant donné. |
| **Spread** | Écart entre best ask et best bid. |
| **Tick** | Événement de marché horodaté. |
| **Tick-to-trade** | Temps entre la réception d'un tick et l'envoi d'un ordre. |
| **Tick-to-ack** | Temps entre la réception d'un tick et l'accusé de l'ordre. |
| **VWAP** | Prix moyen pondéré par les volumes sur une fenêtre définie. |

## A.1 Termes de mesure et de latence

| Terme | Définition opérationnelle |
|---|---|
| **Backpressure** | Mécanisme qui ralentit ou bloque la source lorsqu'un consommateur est saturé, plutôt que de laisser croître une file. |
| **Batching** | Regroupement de plusieurs messages ou ordres en un envoi ; améliore le débit mais peut dégrader la latence unitaire. |
| **Burn rate** | Vitesse de consommation d'un budget d'erreur par rapport au rythme prévu ; sert aux alertes multi-fenêtre. |
| **Charge fermée** | Générateur qui n'émet la requête suivante qu'après la réponse ; sous-estime les files et la queue. |
| **Charge ouverte** | Générateur qui émet selon un calendrier indépendant des réponses ; représente mieux un flux de marché. |
| **Coordinated omission** | Biais où les événements retardés ou non émis pendant une pause ne sont pas comptés dans la mesure. |
| **Dérive d'horloge** | Écart progressif entre deux horloges, exprimé en ppm ou en µs/s ; distinct de l'offset instantané. |
| **Domaine d'horloge** | Ensemble d'horloges supposées synchronisées ; un timestamp sans domaine n'est pas interprétable. |
| **HdrHistogram** | Bibliothèque d'histogrammes à buckets et précision configurable, adaptée aux queues et à la fusion. |
| **Histogramme** | Agrégat de distribution conservant les percentiles ; se fusionne sans moyenne des p99. |
| **Loi de Little** | `L = λ × W` : nombre moyen d'éléments en vol = débit × temps de séjour moyen. |
| **Offset d'horloge** | Décalage instantané entre deux horloges ; à ne pas confondre avec la latence. |
| **Open loop** | Voir charge ouverte. |
| **Percentile** | Valeur sous laquelle se trouve un pourcentage donné des observations ; toujours préciser `n`, fenêtre et méthode. |
| **PTP** | *Precision Time Protocol* (IEEE 1588) : synchronisation fine avec horodatage matériel et compensation réseau. |
| **Warm-up** | Période de démarrage (caches, JIT, connexions, carnet) à mesurer séparément du régime stable. |
| **SLI / SLO** | Indicateur mesuré / objectif cible associé à une fenêtre et à un budget d'erreur. |

## A.2 Termes d'exploitation et de résilience

| Terme | Définition opérationnelle |
|---|---|
| **ADR** | *Architecture Decision Record* : décision, options, conséquences et conditions de révision. |
| **Canary** | Déploiement progressif sur un périmètre ou un risque borné, avec critères de succès et d'abandon. |
| **Cutover** | Bascule planifiée d'un ancien système vers un nouveau, avec gel, communication et plan de retour. |
| **Expand/contract** | Migration de schéma en deux temps : ajouter compatible, puis retirer après migration des lecteurs. |
| **Fencing** | Jeton ou époque qui empêche une ancienne instance devenue obsolète d'envoyer des ordres. |
| **Kill switch** | Dispositif indépendant qui bloque les nouveaux ordres tout en laissant annulations et réconciliation. |
| **Readiness** | Sonde indiquant que le service peut recevoir du trafic ou trader, au-delà de la simple vie du processus. |
| **Replay** | Rejeu déterministe d'événements et de décisions à partir de données stockées et versionnées. |
| **RPO / RTO** | Perte de données acceptable / durée de reprise acceptable pour un composant. |
| **Runbook** | Procédure par symptôme : qualification, actions, interdits, escalade, commandes et preuves. |
| **SBOM** | *Software Bill of Materials* : inventaire des composants d'un artefact pour la chaîne d'approvisionnement. |
| **Shadow / ombre** | Exécution d'une nouvelle version sans envoi réel, comparaison avec la version de référence. |
| **WORM** | *Write Once Read Many* : stockage en ajout seul, utilisé pour l'intégrité des preuves. |
<!-- DETAIL:FIN -->
