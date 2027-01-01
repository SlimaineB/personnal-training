# Parcours de révision : monitoring-sre

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **La fiabilité se juge du point de vue de l'utilisateur** : disponibilité, latence, fraîcheur et qualité métier comptent davantage que l'état des machines.
2. **Un SLI est une formule précise** (événement bon, population, source, fenêtre) ; un SLO fixe une cible interne ; un SLA externe reste moins ambitieux que le SLO.
3. **Le budget d'erreur se pilote avec le burn rate** et une politique écrite : à 99,9 % sur trente jours, on dispose de 43,2 minutes ; un burn de 14,4 pendant une heure consomme 2 % du budget.
4. **On alerte sur les symptômes et le burn rate**, on diagnostique avec les causes, les ressources et les événements, et on planifie la capacité avec le temps avant saturation.
5. **Chaque label crée une série** : la cardinalité se calcule par produit et se réduit à la source ; un compteur se lit avec `rate()`, un histogramme avec `histogram_quantile()` après agrégation des buckets.
6. **Le pull simplifie la découverte et le débogage**, le push répond aux contraintes réseau et aux jobs batch ; le dimensionnement part des séries actives, de l'intervalle de scrape et de la rétention.
7. **Métriques, logs, traces et profils se corrèlent** : les métriques détectent, les traces localisent, les logs expliquent, les profils optimisent. Sans `trace_id` propagé et testé, chaque signal reste isolé.
8. **Une alerte actionnable a un propriétaire, une sévérité, un runbook et un critère de résolution** ; Alertmanager regroupe, route, inhibe et trace les silences, et l'astreinte se mesure pour rester soutenable.
9. **La sécurité et le coût se conçoivent dès le pipeline** : authentification, RBAC, mTLS, isolation des tenants, redaction à la source, catalogue et rétention sont aussi importants que l'échantillonnage et les budgets.
10. **La fiabilité est une boucle** : SLO, budget d'erreur, postmortem sans blâme avec actions suivies, game days, changements progressifs et réduction mesurée du toil transforment le monitoring en pratique durable.

## 4. Le mécanisme réel

Ce condensé se lit en 2 à 4 heures de la façon suivante. **Première heure : les objectifs et les signaux.** Lisez les chapitres 1, 2 et 3, puis reformulez à voix haute la différence entre SLI, SLO et SLA, le calcul d'un budget d'erreur et la différence entre symptôme, cause et capacité. Sachez expliquer pourquoi un compteur se lit avec `rate()`, pourquoi un histogramme s'agrège avant `histogram_quantile()`, et comment un scrape, une règle et Alertmanager s'additionnent dans le délai de notification.

**Deuxième heure : la collecte et le diagnostic.** Parcourez les chapitres 4, 5 et 6. Pour un service imaginaire, dessinez la chaîne collecte → stockage → requête → alerte, puis décrivez ce que vous regardez dans les logs, les traces et les profils. Vérifiez que vous savez expliquer pull et push, le WAL et les blocs de deux heures, le `traceparent`, l'échantillonnage en queue et la différence entre `group_wait`, `group_interval` et `repeat_interval`.

**Troisième heure : l'expérience utilisateur et le coût.** Lisez les chapitres 7, 8 et 9. Refaites le calcul des dépendances en série (`0,9995^5 ≈ 0,9975`), le calcul de cardinalité (produit des labels) et le coût par transaction. Expliquez ce que chaque source (synthétique, RUM, métriques serveur, métriques métier) peut prouver et ne peut pas prouver. Décrivez trois contrôles de sécurité du pipeline et deux leviers FinOps qui ne dégradent pas la fiabilité.

**Quatrième heure : les opérations et la restitution.** Lisez le chapitre 10, puis rédigez en dix lignes un mini-scénario : un déploiement dégrade le paiement, le burn rate déclenche une page, le commandant coordonne, le rollback rétablit, le postmortem produit deux actions vérifiables. Terminez par la liste des dix choses ci-dessous et vérifiez que vous pouvez expliquer chaque point avec un exemple chiffré.

| Bloc | Chapitres | À savoir restituer | Durée indicative |
|---|---|---|---|
| Socle | 1 à 3 | SLI/SLO/SLA, budget d'erreur, golden signals, PromQL, collecte et stockage | 60 à 75 min |
| Diagnostic | 4 à 6 | Choix d'outils, logs, traces, profils, dashboards, alerting, astreinte | 45 à 60 min |
| Parcours et coût | 7 à 9 | Synthétique, RUM, SLO de bout en bout, capacité, tuning, sécurité, FinOps | 45 à 60 min |
| Pratique | 10 | Incident, postmortem, game day, chaos, canari, maturité, toil | 30 min |

Pour chaque chapitre, un indicateur de maîtrise simple : pouvez-vous répondre à trois questions sans relire ? Si non, relisez le bloc « À retenir », puis ouvrez le lien « Approfondir » correspondant. Les liens renvoient au cours complet pour les exemples détaillés, les scripts et les corrigés.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **La fiabilité se juge du point de vue de l'utilisateur**.
- [ ] Je peux expliquer sans notes : **Un SLI est une formule précise**.
- [ ] Je peux expliquer sans notes : **Le budget d'erreur se pilote avec le burn rate**.
- [ ] Je peux expliquer sans notes : **On alerte sur les symptômes et le burn rate**.
- [ ] Je peux expliquer sans notes : **Chaque label crée une série**.
- [ ] Je peux expliquer sans notes : **Le pull simplifie la découverte et le débogage**.
- [ ] Je peux expliquer sans notes : **Métriques, logs, traces et profils se corrèlent**.
- [ ] Je peux expliquer sans notes : **Une alerte actionnable a un propriétaire, une sévérité, un runbook et un critère de résolution**.
- [ ] Je peux expliquer sans notes : **La sécurité et le coût se conçoivent dès le pipeline**.
- [ ] Je peux expliquer sans notes : **La fiabilité est une boucle**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
