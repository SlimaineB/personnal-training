# Annexe C : Bibliographie et sources

<!-- ESSENTIEL:DEBUT -->
## En bref

- FIX Trading Community : spécifications FIX, FIXT et profils de marché.
- Spécifications ITCH et OUCH publiées par les venues et fournisseurs.
- Documentation Apache Parquet : `https://parquet.apache.org/docs/`.
- Documentation Apache Kafka : `https://kafka.apache.org/documentation/`.
- Documentation pandas et PyArrow : `https://pandas.pydata.org/docs/` et `https://arrow.apache.org/docs/python/`.
- Documentation Prometheus et OpenTelemetry pour la supervision.
- Règlements et guides de conformité applicables à votre juridiction (MiFID II/MiFIR, SEC, régulateurs locaux). - Larry Harris, *Trading and Exchanges: Market Microstructure for Practitioners*.
- Robert Kissell, *The Science of Algorithmic Trading and Portfolio Management*.
- Maureen O'Hara, *Market Microstructure Theory*.
- Martin Fowler, articles sur l'idempotence, les retries et les sagas.
- Gil Tene, travaux sur la mesure de latence et la coordinated omission.
- Articles publics de venues et de fournisseurs sur les gaps de market data et la réconciliation.

## Parcours du chapitre

- Standards et documentation
- Livres et articles
- Outils
- Pour aller plus loin
- Normes, cadres et pratiques à consulter
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## Standards et documentation

- FIX Trading Community : spécifications FIX, FIXT et profils de marché.
- Spécifications ITCH et OUCH publiées par les venues et fournisseurs.
- Documentation Apache Parquet : `https://parquet.apache.org/docs/`.
- Documentation Apache Kafka : `https://kafka.apache.org/documentation/`.
- Documentation pandas et PyArrow : `https://pandas.pydata.org/docs/` et `https://arrow.apache.org/docs/python/`.
- Documentation Prometheus et OpenTelemetry pour la supervision.
- Règlements et guides de conformité applicables à votre juridiction (MiFID II/MiFIR, SEC, régulateurs locaux).

## Livres et articles

- Larry Harris, *Trading and Exchanges: Market Microstructure for Practitioners*.
- Robert Kissell, *The Science of Algorithmic Trading and Portfolio Management*.
- Maureen O'Hara, *Market Microstructure Theory*.
- Martin Fowler, articles sur l'idempotence, les retries et les sagas.
- Gil Tene, travaux sur la mesure de latence et la coordinated omission.
- Articles publics de venues et de fournisseurs sur les gaps de market data et la réconciliation.

## Outils

```bash
sudo apt install python3-pandas python3-pyarrow tcpdump tshark jq
```

Pour Kafka, Parquet distribué et bases de données, utilisez un environnement de laboratoire et des données synthétiques. Ne connectez jamais un TP à une venue de production.

## Pour aller plus loin

- Rejouer un carnet à partir d'un fichier Parquet et comparer les décisions.
- Construire un simulateur de venue avec rejets, exécutions partielles et doublons.
- Tester la reconnexion, les gaps, les timeouts et le kill switch en chaos engineering.
- Mesurer la latence de bout en bout avec des horloges synchronisées.

## Normes, cadres et pratiques à consulter

- IEEE 1588 (PTP) et IEEE 802.1AS (gPTP) pour la synchronisation et les profils temps réel.
- Recommandations NIST SP 800-63 sur l'identité et l'authentification ; NIST SP 800-207 sur le zéro confiance.
- Cadres de gestion des incidents et de la continuité : ISO 22301, NIST SP 800-34, pratiques ITIL/SRE (post-mortem, SLO, budgets d'erreur).
- Sécurité de la chaîne d'approvisionnement : SLSA, SBOM SPDX/CycloneDX, cadres de gestion du risque fournisseur.
- Stockage et formats : spécifications Parquet, Avro, Protobuf, SBE et bonnes pratiques de partitionnement.
- Observabilité : OpenTelemetry (traces, métriques, logs), Prometheus, méthodes de mesure de latence (histogrammes, charge ouverte).
- Réglementation : identifiez avec votre service conformité les textes applicables à votre entité et à vos instruments (par exemple MiFID II/MiFIR, réglementation sur les abus de marché, exigences de conservation et de reporting). Cette liste est indicative et ne constitue pas un avis juridique.
<!-- DETAIL:FIN -->
