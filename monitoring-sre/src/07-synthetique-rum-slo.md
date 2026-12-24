# Module 7 — Synthétique, RUM et SLO de bout en bout

> **Objectifs**
>
> - Choisir entre surveillance synthétique, RUM, métriques serveur et traces selon la question posée.
> - Configurer des sondes Blackbox et interpréter les résultats par localisation et par parcours.
> - Mesurer l'expérience réelle avec les Web Vitals et corréler RUM et backend.
> - Définir des SLO par parcours utilisateur et raisonner sur les dépendances et la capacité.
> - Réaliser l'atelier : construire un SLO de bout en bout pour un parcours d'achat.

**Durée** : 3 h 30 · **Prérequis** : modules 1, 2 et 5 · **Atelier associé** : atelier « parcours utilisateur et SLO de bout en bout ».

## 7.0 Comprendre les concepts

Les métriques serveur mesurent ce que le système **reçoit** et traite ; l'expérience utilisateur dépend aussi de ce qui se passe **avant** et **après** : DNS, TLS, CDN, réseau mobile, navigateur, rendu, appels tiers. La surveillance **synthétique** envoie des requêtes automatisées depuis des localisations contrôlées : elle détecte les pannes de disponibilité et les régressions de performance indépendamment du trafic réel, mais elle ne voit pas les cas utilisateurs réels. Le **RUM** (*Real User Monitoring*) collecte des mesures depuis les navigateurs ou applications réels : latence de chargement, erreurs JavaScript, Core Web Vitals, type d'appareil, pays, version. Il reflète l'expérience réelle mais dépend du consentement, de l'échantillonnage et de la qualité des agents.

La combinaison est puissante : le synthétique donne une **sonde de référence** (disponibilité depuis l'extérieur, parcours critiques), le RUM donne la **distribution réelle** (p95 des utilisateurs, mobile vs desktop), les métriques et traces donnent le **diagnostic interne**. Un SLO de bout en bout se définit sur un **parcours** : par exemple « un utilisateur peut rechercher un produit et ajouter au panier en moins de 3 secondes, dans 99 % des cas ». Il doit préciser l'événement de succès, la population, la fenêtre, la source de mesure et les exclusions.

Le raisonnement sur les **dépendances** est délicat : si un parcours dépend de cinq services à 99,95 %, le produit naïf donne 99,75 % de disponibilité, mais l'hypothèse d'indépendance est souvent fausse (les dépendances partagent des réseaux, des zones, des déploiements). Utilisez ce calcul comme ordre de grandeur pour fixer des objectifs par dépendance, pas comme prédiction exacte. La **capacité** complète le tableau : un SLO tenu à charge normale peut s'effondrer au pic ; on suit la marge (headroom), le temps de saturation et les tendances pour anticiper.

## 7.1 Surveillance synthétique : Blackbox et sondes externes

`blackbox_exporter` Prometheus sonde des endpoints HTTP/HTTPS, TCP, ICMP, DNS et gRPC. Il expose des métriques comme `probe_success`, `probe_duration_seconds`, `probe_http_status_code`, `probe_http_duration_seconds{phase="resolve|connect|tls|processing|transfer"}` et `probe_ssl_earliest_cert_expiry`. On l'utilise avec une configuration de modules et un job Prometheus qui passe la cible en paramètre `target`.

```yaml
modules:
  http_2xx:
    prober: http
    timeout: 5s
    http:
      preferred_ip_protocol: ip4
      valid_status_codes: [200, 204]
      follow_redirects: true
      fail_if_header_not_matches:
        - header: Content-Type
          regexp: "application/json"
```

```yaml
scrape_configs:
  - job_name: blackbox-http
    metrics_path: /probe
    params:
      module: [http_2xx]
    static_configs:
      - targets:
          - https://shop.example/health
          - https://shop.example/checkout
        labels:
          env: prod
          journey: checkout
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: blackbox-exporter:9115
```

Bonnes pratiques : sonder depuis plusieurs localisations ou zones pour distinguer un problème réseau local d'une panne mondiale ; espacer les sondes pour ne pas créer de charge artificielle ; utiliser des parcours représentatifs (page d'accueil, recherche, panier, paiement) avec des comptes de test dédiés et des données nettoyées ; ignorer les fenêtres de maintenance avec des silences documentés ; éviter les sondes qui échouent à cause d'un CAPTCHA ou d'une protection anti-bot, et prévoir une sonde de contrôle. Les outils SaaS (ThousandEyes, Catchpoint, Uptime Kuma, etc.) apportent des agents distribués et des scénarios navigateur, au prix d'une dépendance externe et d'un coût par check.

Un piège classique : une sonde HTTP 200 sur `/health` peut rester verte alors que la base de données est en panne et que les vraies requêtes échouent. Sondez les **parcours métier** et vérifiez le contenu de la réponse, pas seulement le code. Inversement, une sonde qui teste une écriture réelle doit nettoyer ses données et ne pas fausser les métriques métier.

## 7.2 RUM et Core Web Vitals

Le RUM collecte des événements côté client : chargements de page, navigations SPA, requêtes fetch/XHR, erreurs JavaScript, interactions. Les **Core Web Vitals** mesurent l'expérience perçue :

| Métrique | Ce qu'elle mesure | Bon | À améliorer | Mauvais |
|---|---|---|---|---|
| **LCP** | Délai d'affichage du plus grand élément visible | ≤ 2,5 s | 2,5–4 s | > 4 s |
| **INP** | Latence des interactions (remplace FID) | ≤ 200 ms | 200–500 ms | > 500 ms |
| **CLS** | Stabilité visuelle (décalages inattendus) | ≤ 0,1 | 0,1–0,25 | > 0,25 |
| **TTFB** | Temps jusqu'au premier octet | ≤ 800 ms | 800 ms–1,8 s | > 1,8 s |

Ces seuils sont des repères : mesurez au p75 des visites réelles, segmentez par appareil, réseau, pays et version. Un LCP moyen peut cacher un p75 catastrophique sur mobile. Le RUM doit respecter la vie privée : pas de données personnelles dans les URLs ou les attributs, anonymisation des IP, consentement selon le cadre légal, échantillonnage configurable, rétention courte. Les bloqueurs de publicité réduisent la couverture ; comparez le RUM au trafic serveur pour estimer le biais.

Pour corréler RUM et backend, propagez le contexte de trace : le navigateur génère un `traceparent` W3C, l'API le reçoit et l'injecte dans ses spans. Vous pouvez alors relier une interaction lente côté utilisateur à une requête backend lente, un appel tiers ou une erreur JavaScript. Attention au volume : ne conservez pas toutes les sessions détaillées ; agrégez et échantillonnez, mais gardez les sessions en erreur ou au-delà d'un seuil de lenteur.

## 7.3 SLO de bout en bout, dépendances et capacité

Pour définir un SLO de parcours, partez du **parcours utilisateur** et non de l'architecture :

1. **Nommer le parcours** : « recherche produit », « ajout au panier », « paiement ». Chaque parcours a un début, une fin et un critère de succès.
2. **Choisir le SLI** : taux de succès (toutes les étapes franchies sans erreur), latence de bout en bout (p95 ou p99), ou score composite. Un SLI de succès doit inclure les abandons techniques (timeouts, erreurs) et pas seulement les réponses HTTP.
3. **Choisir la source** : RUM pour la perception réelle, synthétique pour une référence externe, métriques serveur pour l'infrastructure. Documentez les différences entre sources : elles ne mesurent pas la même chose.
4. **Fixer la fenêtre et la cible** : 30 jours glissants, 99 % ou 99,5 % ; vérifiez la faisabilité avec l'historique et les dépendances.
5. **Définir la politique d'erreur** : seuils de burn rate, actions (gel des changements, renfort, postmortem), responsables.
6. **Mesurer et revoir** : le SLO est un contrat vivant ; revoyez-le chaque trimestre et après chaque incident majeur.

Les dépendances doivent avoir leurs propres SLO alignés sur le parcours. Une base de données critique pour le paiement ne peut pas avoir un SLO de 99 % si le parcours exige 99,5 %. Le calcul de disponibilité composée aide à fixer les cibles, mais mesurez le parcours réel : une dépendance peut être dégradée sans faire échouer tout le parcours (cache, repli, mode lecture seule). Documentez ces mécanismes de dégradation et testez-les.

La **capacité** consiste à prévoir la charge et la marge : tendance de trafic, pics saisonniers, campagnes, lancements, temps de saturation, délai de provisionnement. Utilisez des indicateurs comme l'utilisation par ressource, la saturation des files, le headroom avant le SLO, et simulez les pics (tests de charge, game days). Un SLO sans prévision de capacité est fragile : il tient jusqu'au prochain pic.

## 7.4 Atelier — Parcours utilisateur et SLO de bout en bout

**Objectif** : construire un SLO crédible pour le parcours « ajout au panier » d'un site e-commerce et définir les signaux associés.

**Contexte** : le parcours comporte cinq étapes : chargement de la page produit (frontend + CDN), appel `GET /product/:id` (catalogue), appel `POST /cart/items` (panier), écriture en base, confirmation affichée. Les équipes disposent de Prometheus/Grafana, d'un RUM, d'une sonde synthétique navigateur et de traces OpenTelemetry.

**Travail demandé** :

1. Rédigez la fiche du parcours : acteurs, étapes, critère de succès, source de mesure, fenêtre, exclusions, propriétaire.
2. Proposez deux SLI : un SLI de succès et un SLI de latence. Précisez la formule exacte et l'événement « bon ».
3. Dessinez l'arbre de dépendances et assignez un budget indicatif à chaque dépendance critique. Où placez-vous le cache, la base et le CDN ?
4. Écrivez les requêtes PromQL (ou la logique RUM) pour calculer le taux de succès et le p95 de bout en bout. Quelles données manquent pour mesurer la perception réelle ?
5. Définissez les alertes : une page pour une panne aiguë, un ticket pour une dégradation lente. Donnez les fenêtres, les seuils de burn rate et les runbooks associés.
6. Décrivez un scénario de dégradation partielle (par exemple la base en lecture seule) et comment le SLO et les messages utilisateurs devraient réagir.

**Livrable** : une page de synthèse avec la fiche SLO, les requêtes, l'arbre de dépendances, les alertes et les risques. **Critères de réussite** : le SLI est mesurable avec les sources disponibles, la cible est cohérente avec l'historique, les alertes sont actionnables, et la politique d'erreur dit explicitement quoi faire quand le budget est consommé.

## 7.5 Quiz

1. Quelle question le synthétique permet-il de trancher mieux que le RUM, et inversement ?
2. Pourquoi un `/health` à 200 ne garantit-il pas la disponibilité du parcours ?
3. Quelle différence entre LCP, INP et CLS ? Pourquoi mesurer au p75 ?
4. Pourquoi la multiplication des disponibilités des dépendances est-elle souvent trop pessimiste ?
5. Quels éléments rendent un SLO de parcours réellement exploitable en incident ?

> **À retenir**
> Un SLO de bout en bout relie **l'expérience réelle**, **la référence synthétique** et **le diagnostic interne**. Le synthétique détecte ce que l'utilisateur ne signale pas encore, le RUM montre ce qu'il vit vraiment, et les traces expliquent pourquoi. Un SLO sans parcours, sans source ni politique d'erreur n'est qu'un chiffre.
