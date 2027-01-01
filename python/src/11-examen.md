# Examen final : Python moderne

<!-- ESSENTIEL:DEBUT -->
## En bref

**Consignes** : répondez de manière concise mais justifiée. Pour les calculs, indiquez la formule et l'unité. Pour le code et les configurations, la lisibilité et la justesse priment sur la longueur. Les corrigés se trouvent en **annexe E**. Pour chaque question, une seule réponse est correcte.

## Parcours du chapitre

- Partie 1 : QCM (20 questions, 1 point chacune)
- Partie 2 : Exercices (4 exercices, 20 points chacun)
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 2 heures · **Matériel autorisé** : calculatrice, notes personnelles d'une page, documentation officielle en ligne en cas d'examen ouvert · **Total** : 100 points.

**Consignes** : répondez de manière concise mais justifiée. Pour les calculs, indiquez la formule et l'unité. Pour le code et les configurations, la lisibilité et la justesse priment sur la longueur. Les corrigés se trouvent en **annexe E**.

## Partie 1 : QCM (20 questions, 1 point chacune)

Pour chaque question, une seule réponse est correcte.

1. À quoi sert principalement `uv.lock` ?
   - A. À remplacer `pyproject.toml`
   - B. À figer les versions et les hashes des dépendances pour des installations reproductibles
   - C. À formater le code Python
   - D. À exécuter les tests en parallèle

2. Que fait `uv sync --locked` en CI ?
   - A. Met à jour toutes les dépendances vers leurs dernières versions
   - B. Ignore le lockfile et installe les versions les plus récentes
   - C. Installe exactement le lockfile et échoue s'il n'est pas à jour
   - D. Supprime l'environnement virtuel avant de l'utiliser

3. Que change `from __future__ import annotations` dans un module ?
   - A. Les annotations sont évaluées immédiatement à la définition des fonctions
   - B. Toutes les variables deviennent typées à l'exécution
   - C. Le module est compilé en C
   - D. Les annotations sont différées et stockées comme chaînes, ce qui facilite les références avant définition

4. Quel énoncé décrit correctement un `Protocol` ?
   - A. Il impose une héritage explicite pour qu'une classe soit compatible
   - B. Il remplace les dataclasses à l'exécution
   - C. Il définit un contrat structurel : toute classe ayant les méthodes et attributs attendus est compatible
   - D. Il ne peut contenir que des attributs, pas de méthodes

5. Que garantit `@dataclass(frozen=True)` quand la dataclass contient un champ `list[str]` ?
   - A. La liste devient elle-même immuable
   - B. La dataclass devient automatiquement sérialisable en JSON
   - C. La liste est copiée à chaque accès
   - D. La réaffectation des attributs est interdite, mais la liste peut encore être mutée

6. En Pydantic v2, quelle méthode valide une chaîne JSON en modèle ?
   - A. `model_validate_json()`
   - B. `model_dump_json()`
   - C. `parse_obj_json()`
   - D. `model_json_schema()`

7. À quel moment s'exécute un `@field_validator("currency", mode="before")` ?
   - A. Après la validation et la coercition du champ
   - B. Uniquement lors de la sérialisation
   - C. Avant la validation du champ, sur la valeur brute reçue
   - D. Après l'instanciation complète du modèle

8. Que fait `ConfigDict(extra="forbid")` sur un modèle Pydantic ?
   - A. Supprime les champs optionnels
   - B. Refuse les champs inconnus avec une erreur de validation
   - C. Convertit tous les champs en chaînes
   - D. Rend le modèle immuable

9. Pourquoi préférer une union discriminée (`Field(discriminator="kind")`) à une union simple ?
   - A. Elle sélectionne la variante via un champ `Literal`, produit des erreurs ciblées et évite les essais ambigus
   - B. Elle supprime le besoin de valider les champs
   - C. Elle est obligatoire pour les modèles imbriqués
   - D. Elle transforme l'union en dataclass

10. Que signifie généralement un `SettingWithCopyWarning` dans pandas ?
    - A. Une opération modifie potentiellement une vue ou un sous-ensemble copié, ce qui peut ne pas affecter le DataFrame d'origine
    - B. Le fichier CSV est trop volumineux
    - C. Une colonne contient des valeurs nulles
    - D. Le DataFrame n'a pas d'index

11. Pourquoi une jointure `many_to_many` non intentionnelle est-elle dangereuse pour un agrégat ?
    - A. Elle supprime les lignes sans clé
    - B. Elle convertit automatiquement les montants en euros
    - C. Elle est interdite par pandas
    - D. Elle multiplie les lignes de la table de gauche par celles de droite et fausse les sommes

12. Quel avantage apporte Parquet par rapport à un CSV pour un pipeline ?
    - A. Il est lisible directement dans un éditeur de texte sans outil
    - B. Il ne peut contenir que des chaînes
    - C. Il stocke les types et le schéma, compresse les colonnes et permet de ne lire que certaines colonnes
    - D. Il est toujours plus petit que n'importe quel autre format

13. Quel type Pydantic aide à éviter qu'un secret apparaisse dans un `repr` ou un log ?
    - A. `StrictStr`
    - B. `AnyUrl`
    - C. `Json`
    - D. `SecretStr`

14. Dans une CLI, quelle séparation est recommandée ?
    - A. Écrire les résultats machine sur `stdout` et les diagnostics/logs sur `stderr`
    - B. Tout écrire sur `stdout` pour simplifier les redirections
    - C. Tout écrire sur `stderr` pour ne rien polluer
    - D. Écrire les logs dans un fichier global unique partagé par tous les utilisateurs

15. Pourquoi `time.sleep(1)` dans une coroutine `async` est-il problématique ?
    - A. Il lève toujours une exception
    - B. Il bloque la boucle d'événements et empêche les autres tâches de progresser
    - C. Il ne fonctionne pas sous Linux
    - D. Il consomme un processus supplémentaire

16. Quel est le rôle d'un `asyncio.Semaphore(10)` autour d'appels réseau ?
    - A. Accélérer le réseau
    - B. Limiter à 10 le nombre d'opérations concurrentes pour protéger les ressources et exercer une backpressure
    - C. Retenter automatiquement les appels échoués
    - D. Chiffrer les requêtes

17. Quelles erreurs faut-il retenter avec un backoff ?
    - A. Toutes les erreurs, sans limite
    - B. Les erreurs de validation et d'authentification
    - C. Les erreurs transitoires comme timeout, 429 ou 503, avec un nombre borné de tentatives
    - D. Uniquement les erreurs `ValueError`

18. Que signifie un taux de couverture de 85 % ?
    - A. 85 % des bugs sont détectés
    - B. 85 % des fonctions sont typées
    - C. Le code est prêt pour la production à 85 %
    - D. 85 % des lignes ou branches ont été exécutées par les tests, ce qui ne prouve pas la correction des assertions

19. Pourquoi `pickle.loads()` est-il dangereux sur des données non fiables ?
    - A. Il est trop lent pour les gros fichiers
    - B. Il peut exécuter du code arbitraire pendant la désérialisation
    - C. Il ne supporte pas les dictionnaires
    - D. Il exige toujours un schéma JSON

20. Quelle alerte est la plus adaptée pour un service en production ?
    - A. Une alerte sur le taux d'échec ou la latence p95 du parcours critique dépassant le SLO
    - B. Une alerte dès que le CPU dépasse 50 % sur un pod
    - C. Une alerte sur chaque ligne de log `INFO`
    - D. Une alerte à chaque commit Git

## Partie 2 : Exercices (4 exercices, 20 points chacun)

### Exercice 1 : Projet uv, typage et domaine (20 points)

Une équipe veut créer une CLI nommée `orders` en Python 3.12, avec Pydantic pour les entrées, `pytest`, `ruff` et `mypy` en dépendances de développement, et une wheel publiable.

1. Donnez les commandes `uv` pour initialiser le projet application, épingler Python 3.12, ajouter Pydantic en dépendance principale, ajouter `pytest`, `ruff` et `mypy` en groupe de développement, verrouiller, exécuter la CLI et construire la distribution. (5 pts)
2. Définissez un `Protocol` `OrderRepository` avec `save(order: Order) -> None` et `get(order_id: str) -> Order | None`. Écrivez une fonction `register(order: Order, repository: OrderRepository) -> bool` qui refuse une commande déjà présente, sans dépendre d'une base concrète. Expliquez pourquoi ce code est testable. (5 pts)
3. Indiquez la différence principale entre une dataclass et un modèle Pydantic, et choisissez le bon outil pour : (a) le modèle interne `Order` du domaine, (b) un événement JSON reçu d'un partenaire. Justifiez en une phrase chacun. (4 pts)
4. Écrivez une dataclass `OrderLine` gelée et à slots avec `sku: str`, `quantity: int`, `unit_price_cents: int`, un invariant `quantity > 0`, `unit_price_cents >= 0`, `sku` non vide, et une propriété `total_cents`. Quel piège évitez-vous avec `frozen=True` ? (3 pts)
5. Citez deux options utiles d'un mode strict de mypy/pyright et deux erreurs fréquentes qu'elles aident à détecter. (3 pts)

### Exercice 2 : Pydantic v2, validation et erreurs (20 points)

On reçoit le JSON suivant :

```json
{
  "eventId": "e1",
  "orderId": "o1",
  "currency": "eur",
  "items": [
    {"sku": "A", "quantity": 2, "unitPriceCents": 1290},
    {"sku": "B", "quantity": 0, "unitPriceCents": -5}
  ],
  "extra": "x"
}
```

1. Définissez `LineItem` et `OrderCreated` en Pydantic v2 avec les alias `eventId`, `orderId`, `unitPriceCents`, `extra="forbid"`, `items` non vide, `quantity > 0`, `unit_price_cents >= 0`, `currency` limitée à `EUR` ou `USD` et normalisée en majuscules avant validation. (5 pts)
2. Le JSON ci-dessus comporte plusieurs erreurs. Listez-les avec leurs chemins (`loc`), indiquez combien d'erreurs `ValidationError` doit contenir et expliquez pourquoi `"eur"` n'en produit pas. (4 pts)
3. Ajoutez un `@model_validator(mode="after")` qui refuse un total supérieur à 10 000 000 de centimes. Pourquoi ce validateur doit-il être `after` plutôt que `before` ? (4 pts)
4. Modélisez une union discriminée `PaymentEvent | RefundEvent` avec un champ `kind` (`"payment"` ou `"refund"`), puis expliquez comment parser une liste d'événements et ce qui se passe pour un `kind` inconnu. (4 pts)
5. Pourquoi ne faut-il pas renvoyer directement le modèle d'entrée dans la réponse d'une API ? Proposez deux précautions de sérialisation et expliquez le risque d'exposer `extra="ignore"` sur un contrat d'API. (3 pts)

### Exercice 3 : Pipeline de données pandas et Parquet (20 points)

Un fichier contient ces commandes :

| order_id | region | category | quantity | unit_price_cents | currency |
|---|---|---:|---:|---:|---|
| o1 | EU | books | 2 | 1290 | EUR |
| o2 | EU | electronics | 1 | 9900 | USD |
| o3 | US | books | 3 | 1500 | USD |
| o4 | US | home | 0 | 4500 | USD |
| o5 | APAC | home | 1 | 4500 | GBP |

Règles de validation : `quantity > 0`, `currency` dans `{EUR, USD}`. Taux de conversion vers l'euro : `EUR = 1`, `USD = 0.92`, arrondi à l'entier de centime.

1. Quelles lignes sont rejetées et pourquoi ? Combien de lignes valides reste-t-il ? (4 pts)
2. Calculez le chiffre d'affaires total en centimes d'euros et par région. Détaillez la formule et les arrondis. (5 pts)
3. Écrivez le code pandas vectorisé pour calculer `revenue_cents`, convertir en `revenue_eur_cents`, agréger par région et écrire le Parquet de façon atomique. (5 pts)
4. Pourquoi utiliser `merge(..., validate="many_to_one")` ? Quels trois contrôles de qualité mettez-vous avant et après une jointure ? (3 pts)
5. Proposez deux mécanismes pour rendre le pipeline idempotent et expliquez où stocker les lignes rejetées. (3 pts)

### Exercice 4 : Architecture, tests, sécurité, CI et revue (20 points)

Une CLI ingère chaque nuit des fichiers JSONL fournis par un partenaire via HTTP, valide les commandes, écrit des Parquet et produit un résumé. Le projet est maintenu par une petite équipe et commence à grossir.

1. Proposez une organisation en couches (modules) et la règle de dépendance à respecter. Précisez où placer Pydantic, les dataclasses de domaine, pandas et l'accès HTTP/fichier. (4 pts)
2. Proposez une stratégie de tests : deux tests unitaires, un test d'intégration et un test de sécurité. Précisez ce qui doit être simulé et pourquoi les tests doivent être déterministes. (5 pts)
3. Identifiez quatre risques de sécurité concrets dans ce contexte et donnez une contre-mesure pour chacun. (4 pts)
4. Rédigez les étapes essentielles d'un workflow CI (installation, qualité, tests, build) et expliquez deux pratiques qui rendent la CI reproductible et moins exposée. (4 pts)
5. Donnez deux métriques d'exploitation à surveiller, deux leviers de performance à mesurer avant d'optimiser, et deux points de la checklist de revue de code. Esquissez enfin un plan de rollback en trois étapes. (3 pts)
<!-- DETAIL:FIN -->
