# Module 10 — Projet réel, mise en production et revue de code

> **Objectifs**
>
> - Assembler les briques du cours dans un pipeline de bout en bout : validation, domaine, transformation, stockage et contrôles.
> - Migrer un système legacy par étapes, avec des tests de caractérisation, une coexistence contrôlée et un plan de retour arrière.
> - Packager, versionner, déployer et exploiter un projet Python avec observabilité et documentation utiles.
> - Conduire une revue de code exigeante mais constructive, et gérer la dette technique sans bloquer la livraison.
> - Réaliser l'atelier final : revue complète et plan de mise en production.

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier final** : revue complète et plan de mise en production.

## 10.0 Comprendre les concepts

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

## 10.2 Packaging, déploiement et observabilité

Un paquet Python se construit avec `uv build` : la wheel est l'artefact installable, le sdist la source. Le `pyproject.toml` déclare le nom, la version, les dépendances, l'entrypoint (`[project.scripts]`) et éventuellement les données statiques. Versionnez selon une convention claire (SemVer ou CalVer) et tenez un changelog ; construisez l'artefact en CI et promouvez-le tel quel. Testez la wheel dans un environnement neuf (`uv venv`, `uv pip install dist/*.whl`) : c'est le meilleur moyen de détecter un fichier manquant ou une dépendance implicite.

Le déploiement dépend de la cible : CLI distribuée, job planifié, conteneur, service HTTP, fonction serverless. Les principes restent proches du **12-factor** : configuration par environnement, logs sur la sortie standard, processus sans état, arrêt propre sur `SIGTERM`, timeouts, démarrage échouant vite si la configuration est invalide. Pour un job, évitez les écritures partiellement visibles : écrivez dans un fichier temporaire puis renommez, ou dans une partition dédiée puis publiez un manifeste. Pour un service, exposez `/healthz` (processus vivant) et `/readyz` (dépendances prêtes) et ne mélangez pas les deux.

Les **signaux d'exploitation** à définir : SLI (indicateurs de niveau de service) comme le taux de succès, la latence p95, la fraîcheur des données ; SLO (objectifs) comme « 99 % des lots traités en moins de 15 minutes » ; alertes sur la consommation du budget d'erreur. Loggez un identifiant de corrélation par requête/lot, des compteurs et des durées ; ne loggez pas les données personnelles. Un tableau de bord minimal vaut mieux qu'une forêt de métriques inutilisées. Préparez un runbook avec les cinq premiers diagnostics à faire et la décision de rollback.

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

## 10.4 Atelier final — Pipeline de bout en bout et revue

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
