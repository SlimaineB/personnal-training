# Annexe A — Glossaire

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
