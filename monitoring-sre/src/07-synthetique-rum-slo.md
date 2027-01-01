# Module 7 : Synthétique, RUM et SLO de bout en bout

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Le synthétique donne une référence externe, le RUM mesure l'expérience réelle avec ses biais, les métriques et traces assurent le diagnostic interne. Un SLO de parcours relie ces sources, désigne une vérité unique pour le budget et se complète par une analyse des dépendances, des timeouts, des retries et de la marge de capacité.

## 3. La construction mentale

![Carte du chapitre : Module 7 : Synthétique, RUM et SLO de bout en bout](assets/parcours/07-synthetique-rum-slo.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **7.1 Surveillance synthétique et sondes externes**
- **7.2 RUM et Core Web Vitals**
- **7.3 SLO de bout en bout, dépendances et capacité**
- **7.4 Construire un SLO de parcours et l'exploiter**

## 4. Le mécanisme réel

### 7.1 Surveillance synthétique et sondes externes

Les métriques serveur décrivent ce que le système reçoit et traite ; l'expérience utilisateur dépend aussi de ce qui se passe avant et après : DNS, TLS, CDN, réseau mobile, navigateur, rendu, appels tiers. La **surveillance synthétique** envoie des requêtes automatisées depuis des localisations contrôlées. Elle détecte les pannes de disponibilité et les régressions de performance indépendamment du trafic réel, mais ne voit pas les cas utilisateurs réels. Une sonde (**probe**) vérifie périodiquement un endpoint ou un parcours. Le **Blackbox exporter** Prometheus sonde HTTP, TCP, ICMP, DNS et gRPC et expose `probe_success`, la durée par phase et des métriques spécifiques comme l'expiration du certificat.

Une sonde HTTP se décompose en phases : `resolve` (DNS), `connect` (TCP), `tls` (poignée de main), `processing` (attente de la réponse applicative) et `transfer` (corps). Cette décomposition oriente le diagnostic. Une latence qui passe de 400 ms à 4 secondes avec `processing` stable à 200 ms mais `tls` à 3,6 secondes pointe vers le certificat, le SNI ou l'équilibreur, pas vers la base de données. À l'inverse, un `processing` qui grimpe désigne l'application ou ses dépendances. En cas d'échec, `probe_success=0` et un code HTTP à 0 indiquent souvent une absence de réponse (timeout, connexion refusée, TLS) ; un code 502 ou 503 montre qu'un composant a répondu. Comparez toujours la durée de la sonde à son timeout : une valeur proche du timeout signifie que la sonde a expiré, pas que le service a répondu vite.

Le volume de sondes se chiffre. Une sonde toutes les 60 secondes depuis trois régions sur trente jours produit `43 200 × 3 = 129 600` checks. Un SLO de 99,9 % autorise environ 130 checks en échec. Si les trois régions tombent ensemble, cela représente environ 43 minutes de panne ; si une seule région échoue, le même budget global autorise 130 minutes de dégradation dans cette région, alors que ses utilisateurs subissent 100 % d'échec pendant ce temps. Il faut donc décider si le SLO est global (moyenne pondérée par le trafic) ou par région, et pondérer les sondes si les régions n'ont pas le même trafic. Pour un certificat, on alerte sur `probe_ssl_earliest_cert_expiry - time() < 14 jours`, sans attendre l'expiration.

Les bonnes pratiques évitent les faux signaux : sonder depuis plusieurs zones pour distinguer un problème local d'une panne mondiale, espacer les sondes, utiliser des parcours représentatifs avec des comptes de test dédiés et des données nettoyées, documenter les silences de maintenance et prévoir une sonde de contrôle. Une sonde qui écrit des données doit nettoyer derrière elle pour ne pas fausser les métriques métier ni déclencher des alertes de fraude.

Deux angles morts sont fréquents. Si le Blackbox exporter lui-même tombe, `probe_success` disparaît au lieu de valoir 0 : alertez aussi sur `up{job="blackbox-http"} == 0` et sur `absent(probe_success)`. Ensuite, une sonde peut être techniquement conforme mais fonctionnellement inutile : un 200 sur une page de maintenance, un CAPTCHA, un contenu vide ou un certificat expiré mais toléré par le client. Vérifiez le corps ou un en-tête attendu et ne vous contentez pas d'un `/health` à 200 alors que la base est en panne.

### 7.2 RUM et Core Web Vitals

Le **RUM** (*Real User Monitoring*) collecte des événements depuis les navigateurs ou applications réels : chargements, navigations, requêtes fetch/XHR, erreurs JavaScript, interactions. Il reflète l'expérience réelle, mais dépend du consentement, des bloqueurs, de l'échantillonnage et des agents. Les **Core Web Vitals** mesurent l'expérience perçue : **LCP** (affichage du plus grand élément visible, bon à 2,5 s), **INP** (latence des interactions, bon à 200 ms), **CLS** (stabilité visuelle, bon à 0,1) et **TTFB** (premier octet, bon à 800 ms). Ces seuils s'évaluent au 75e centile des visites réelles, à segmenter par appareil, réseau, pays et version.

Le p75 évite les outliers individuels mais peut cacher la queue. Sur 1 000 visites dont 900 à 1 seconde et 100 à 9 secondes, la moyenne vaut `(900 × 1 + 100 × 9) / 1000 = 1,8 s`, le p75 reste à 1 s et le p95 vaut 9 s : un p75 « bon » coexiste avec 10 % d'utilisateurs très dégradés. Suivez donc le p75 pour la conformité aux seuils, mais aussi le p95, le taux de sessions catastrophiques et la répartition par appareil, pays, version et type de réseau. Un p75 global peut masquer un p75 mobile mauvais si le trafic desktop est majoritaire.

Le diagnostic se fait par décomposition. Un LCP élevé avec un TTFB faible pointe vers les ressources bloquantes (image principale, police, JavaScript). Un TTFB élevé pointe vers le serveur, le CDN ou le réseau. Un INP élevé avec un backend rapide pointe vers le thread principal du navigateur (traitement JavaScript, scripts tiers). Un CLS élevé vient d'éléments insérés sans dimensions réservées ou de polices qui changent le rendu. Les données de **laboratoire** (Lighthouse) mesurent un scénario fixe sur une machine et un réseau de test ; les données de **terrain** (RUM) mesurent vos utilisateurs réels. Optimiser le score de laboratoire tout en dégradant le terrain n'est pas une amélioration.

Le RUM est aussi un échantillon biaisé : requêtes `sendBeacon` perdues à la fermeture, scripts bloqués, consentement refusé, navigateurs anciens. Comparez le nombre de sessions RUM au trafic serveur pour estimer la couverture et documentez le biais. Pour relier une interaction lente à une trace backend, le navigateur doit envoyer un `traceparent` W3C et le serveur doit l'accepter ; dans une application monopage, instrumentez aussi les navigations et les appels fetch/XHR.

La vie privée impose une discipline stricte : n'envoyez ni identifiant de compte, ni numéro de commande, ni jeton, ni adresse électronique dans les URL ou les attributs. Anonymisez les adresses IP, respectez le consentement, configurez l'échantillonnage et une rétention courte, et expurgez les URL avant l'envoi. Un paramètre contenant un identifiant ou un jeton se retrouve sinon dans le backend RUM, souvent avec une rétention plus longue que prévu.

### 7.3 SLO de bout en bout, dépendances et capacité

Un **SLO de parcours** part de l'expérience utilisateur, pas de l'architecture. Un parcours a un début, une fin et un critère de succès : « rechercher un produit », « ajouter au panier », « payer ». Le SLI peut être un taux de succès (toutes les étapes franchies sans erreur), une latence de bout en bout au p95 ou une combinaison. La source de mesure est explicitement choisie : RUM pour la perception réelle, synthétique pour une référence externe, métriques serveur pour l'infrastructure. On fixe ensuite la fenêtre (souvent trente jours glissants) et la cible, on définit la politique d'erreur, puis on mesure et on révise. Un parcours peut déclarer plusieurs sources pour le diagnostic, mais il doit désigner une **source de vérité** unique pour le calcul du budget, sinon deux tableaux de bord raconteront deux vérités pendant l'incident.

Chaque source prouve quelque chose de différent. Le synthétique prouve qu'un parcours fixe, depuis des points contrôlés, est joignable et répond dans le délai attendu ; il ne voit ni la répartition réelle des utilisateurs, ni les navigateurs lents, ni les réponses servies par un cache CDN, ni les erreurs JavaScript après chargement. Le RUM prouve ce que des navigateurs réels ont vécu, avec ses biais de consentement et d'échantillonnage. Les métriques serveur couvrent tout le trafic reçu mais ignorent ce qui se passe avant l'entrée et après la réponse. Les traces expliquent le chemin interne d'une requête échantillonnée, pas le volume global. Les métriques métier (commandes confirmées, paiements réussis) sont souvent la meilleure vérité de bout en bout, à condition d'être instrumentées et comparées à une référence.

Un exemple montre pourquoi il faut croiser les sources. Trois sondes synthétiques sont vertes et le p99 backend est à 200 ms, mais le RUM mobile mesure un LCP p75 à 4,2 secondes à cause d'un bundle JavaScript de 1,8 Mo et d'un script tiers qui bloque le thread principal. Le backend n'a rien à corriger : le problème est le chargement frontend. Le SLO doit donc être relié à des signaux de diagnostic internes sans confondre leur rôle.

Les **dépendances** compliquent le calcul. Si un parcours traverse cinq services en série dont chacun tient 99,95 %, le produit naïf donne `0,9995^5 ≈ 0,9975`, soit 99,75 %, qui consomme environ 108 minutes de budget sur trente jours : la cible de 99,9 % est intenable sans redondance, repli ou dégradation contrôlée. À l'inverse, pour viser 99,9 % avec cinq composants supposés indépendants, il faut environ 99,98 % par composant (43,2 / 5 ≈ 8,6 minutes de budget chacun). Ces calculs supposent l'indépendance, hypothèse souvent fausse : un même déploiement, une même zone ou un même DNS peut faire échouer plusieurs composants ensemble. Le budget est une enveloppe d'arbitrage : réservez par exemple 20 à 30 % au code et aux aléas inconnus, puis allouez le reste aux dépendances critiques. Un cache ou un mode lecture seule change la disponibilité effective : mesurez le parcours, pas la somme des composants.

Les timeouts et les retries se paient aussi. Quatre appels séquentiels avec un timeout de 800 ms peuvent cumuler 3,2 secondes avant toute réponse d'erreur : si le SLO de latence est de 3 secondes, parallélisez, réduisez un timeout ou abandonnez une étape non critique. Deux retries sur un service à 99,9 % donnent un échec à `0,001^3` seulement si les pannes sont indépendantes et si le retry atteint une autre instance ; quand le backend entier est tombé, les retries aggravent l'incident. Utilisez un budget de retries, un backoff avec jitter, un disjoncteur et un test de charge en surcharge.

La **capacité** se raisonne par la **loi de Little** : `concurrence = débit × latence`. À 1 000 requêtes par seconde et 200 ms de latence, 200 requêtes sont en cours ; si la base ralentit à 1 seconde, le même débit exige 1 000 requêtes concurrentes. Si le pool de connexions ou de threads est limité à 200, les files s'allongent, la latence augmente et le système s'effondre même si le processeur n'est pas à 100 %. Mesurez la capacité au p99 du SLO, pas au débit maximal d'un test vide, et gardez une marge de 30 à 50 % au-dessus du pic. Une capacité de 1 500 requêtes par seconde pour un pic de 1 000 offre un facteur 1,5 ; avec une croissance de 10 % par mois, la saturation arrive à `ln(1,5) / ln(1,10) ≈ 4,3` mois. Si le provisionnement prend six semaines, le travail doit commencer avant que la marge soit nulle.

> **Piège : fabriquer un SLO avec une source qui ne voit pas l'expérience.** Un SLO calculé sur les seules requêtes backend peut rester vert alors que le frontend est inutilisable ou que le paiement échoue pour une population. De même, additionner les disponibilités comme si les dépendances étaient indépendantes donne une fausse précision. Désignez la source de vérité, vérifiez les pannes corrélées et mesurez le parcours réel.

### 7.4 Construire un SLO de parcours et l'exploiter

La démarche tient en six étapes : nommer le parcours et son critère de succès ; choisir un SLI de succès et un SLI de latence ; choisir la source et documenter ses biais ; fixer fenêtre et cible à partir de l'historique ; écrire la politique d'erreur avec seuils de burn rate et actions ; mesurer et revoir chaque trimestre. Chaque étape produit un artefact vérifiable : fiche de parcours, formules, arbre de dépendances, règles testées et propriétaire.

Prenons le parcours « ajout au panier » : chargement de la page produit (frontend et CDN), appel `GET /product/:id` (catalogue), appel `POST /cart/items` (panier), écriture en base, confirmation affichée. Les sources disponibles sont Prometheus/Grafana, un RUM, une sonde synthétique navigateur et des traces OpenTelemetry. Le SLI de succès peut être « proportion de sessions où les cinq étapes aboutissent sans erreur technique sur trente jours » ; le SLI de latence, « p95 du temps entre le clic et la confirmation, inférieur à deux secondes ». La source de vérité pour le succès peut être la métrique métier ou le RUM, tandis que les traces servent au diagnostic. Les alertes combinent une page pour une panne aiguë (burn élevé sur 5 minutes et 1 heure) et un ticket pour une dérive lente (burn modéré sur 6 heures et 24 heures). L'arbre de dépendances inclut le CDN, le catalogue, le panier, la base et la confirmation, avec un budget indicatif et un scénario de dégradation partielle. Les sondes de santé, le trafic de test et les comptes internes s'excluent de la même manière du numérateur et du dénominateur, et les retries ne transforment pas un échec utilisateur en succès.

## 5. L'application

**Objectifs du chapitre**

- Choisir entre surveillance synthétique, RUM, métriques serveur et traces selon la question posée.
- Configurer des sondes Blackbox et interpréter les résultats par localisation et par parcours.
- Mesurer l'expérience réelle avec les Web Vitals et corréler RUM et backend.
- Définir des SLO par parcours utilisateur et raisonner sur les dépendances et la capacité.
- Réaliser l'atelier : construire un SLO de bout en bout pour un parcours d'achat.

**Mise en pratique guidée**

- **7.4 Atelier : Parcours utilisateur et SLO de bout en bout** — construire un SLO crédible pour le parcours « ajout au panier » d'un site e-commerce et définir les signaux associés.

## 6. La vérification

1. Quelle question le synthétique permet-il de trancher mieux que le RUM, et inversement ?
2. Pourquoi un `/health` à 200 ne garantit-il pas la disponibilité du parcours ?
3. Quelle différence entre LCP, INP et CLS ? Pourquoi mesurer au p75 ?
4. Pourquoi la multiplication des disponibilités des dépendances est-elle souvent trop pessimiste ?
5. Quels éléments rendent un SLO de parcours réellement exploitable en incident ?

> **À retenir**
> Un SLO de bout en bout relie **l'expérience réelle**, **la référence synthétique** et **le diagnostic interne**. Le synthétique détecte ce que l'utilisateur ne signale pas encore, le RUM montre ce qu'il vit vraiment, et les traces expliquent pourquoi. Un SLO sans parcours, sans source ni politique d'erreur n'est qu'un chiffre.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

### Prérequis et vocabulaire

**Prérequis** : modules 1, 2 et 5, savoir lire une requête PromQL et un schéma de dépendances, comprendre la différence entre moyenne, médiane et percentile. L'atelier se fait sur papier ou dans un tableur.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Surveillance synthétique** | Requêtes automatisées depuis des points d'émission contrôlés | Détecte une panne externe avant qu'un utilisateur ne la signale |
| **Sonde (probe)** | Un check périodique d'un endpoint ou d'un parcours | Vérifie le contenu et les phases, pas seulement un code HTTP |
| **Blackbox exporter** | Exporter Prometheus qui sonde HTTP, TCP, ICMP, DNS et gRPC | Expose `probe_success` et la durée par phase |
| **Phases d'une sonde** | `resolve`, `connect`, `tls`, `processing`, `transfer` | Isole réseau, TLS, application et transfert dans une latence |
| **RUM** | Collecte de mesures depuis les navigateurs ou applications réels | Reflète l'expérience réelle, avec les biais de consentement et d'échantillonnage |
| **Core Web Vitals** | LCP, INP, CLS et TTFB | Mesurent rendu, interaction, stabilité et premier octet |
| **p75 / p95** | 75e / 95e percentile de la distribution | Le p75 suit la majorité ; le p95 révèle la queue dégradée |
| **Laboratoire / terrain** | Scénario fixe sur machine de test / mesures d'utilisateurs réels | Un bon score laboratoire ne prouve pas une bonne expérience terrain |
| **SLO de parcours** | Cible sur un parcours utilisateur de bout en bout | Relie les équipes à une expérience, pas à une somme de composants |
| **Source de vérité** | Source désignée pour calculer le budget d'erreur | Évite deux tableaux de bord contradictoires pendant l'incident |
| **Dépendance en série** | Étapes dont la disponibilité se multiplie | Un parcours à cinq étapes à 99,95 % tombe à 99,75 % si elles sont indépendantes |
| **Indépendance** | Hypothèse que deux pannes n'arrivent pas ensemble | Souvent fausse : un même déploiement ou DNS touche plusieurs services |
| **Headroom / marge** | Écart entre charge actuelle et saturation | Un SLO tenu aujourd'hui peut échouer au prochain pic |
| **Loi de Little** | `concurrence = débit × latence` | Explique pourquoi une hausse de latence sature un pool de connexions |
| **Budget d'erreur** | Part d'échec autorisée par le SLO | Se répartit entre dépendances et code, avec une réserve pour l'inconnu |

### 7.0.1 Ce que chaque source peut prouver, et son biais

Le synthétique prouve qu'un parcours fixe, depuis des points d'émission contrôlés, est joignable et répond dans le délai attendu. Il ne voit ni la répartition réelle des utilisateurs, ni les navigateurs lents, ni les réponses servies par un cache CDN, ni les erreurs JavaScript après chargement. Le RUM prouve ce que des navigateurs réels ont vécu, mais il est biaisé par le consentement, les bloqueurs de scripts, l'échantillonnage et les appareils qui n'envoient pas leur télémétrie. Les métriques serveur couvrent tout le trafic reçu, mais ignorent ce qui se passe avant l'entrée (DNS, TLS, réseau) et après la réponse (rendu, JavaScript). Les traces expliquent le chemin interne d'une requête échantillonnée, pas le volume global. Les métriques métier (commandes confirmées, paiements réussis) sont souvent la meilleure vérité de bout en bout, à condition d'être instrumentées et comparées à une référence.

Un exemple concret montre pourquoi il faut croiser les sources : trois sondes synthétiques sont vertes, le p99 backend est à 200 ms, mais le RUM mobile mesure un LCP p75 à 4,2 s à cause d'un bundle JavaScript de 1,8 Mo et d'un script tiers qui bloque le thread principal. Le backend n'a rien à corriger ; le problème est le chargement frontend et la mise en cache. Inversement, un parcours peut sembler sain sur desktop alors qu'un fournisseur de paiement échoue pour une catégorie de cartes précise : seule la métrique de succès métier ou une sonde avec un jeu de cartes représentatif le révèle. Un SLO de parcours peut donc déclarer plusieurs sources pour le diagnostic, mais il doit désigner une source de vérité pour le calcul du budget, sinon deux tableaux de bord donneront deux vérités pendant l'incident.

```text
                    ┌─────────────────────────────┐
                    │  Expérience utilisateur     │
                    └──────────────┬──────────────┘
        ┌──────────────────────────┼──────────────────────────┐
        ▼                          ▼                          ▼
  RUM navigateur/app        Synthétique externe        Métriques serveur
  (réel, biaisé par         (référence contrôlée,      (tout le trafic,
   consentement,              voit DNS/TLS/CDN,          ignore avant/après)
   bloqueurs, mobile)         ne voit pas les cas réels)         │
        └──────────────────────────┼──────────────────────────┘
                                   ▼
                             Traces + logs
                    (diagnostic d'une requête échantillonnée)
                                   │
                                   ▼
                     SLO de parcours + source de vérité unique
```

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

### 7.1.1 Lire une sonde : phases, budget de checks et angles morts

`blackbox_exporter` décompose une sonde HTTP en phases : `resolve` (DNS), `connect` (TCP), `tls` (poignée de main), `processing` (attente de la réponse backend) et `transfer` (corps). Une latence qui passe de 400 ms à 4 s avec `processing` stable à 200 ms mais `tls` à 3,6 s oriente vers le certificat, le SNI ou un load balancer, pas vers la base de données. À l'inverse, `processing` qui grimpe signale l'application ou ses dépendances. En cas d'échec, `probe_success=0` et `probe_http_status_code=0` indiquent souvent une absence de réponse HTTP (timeout, connexion refusée, TLS), tandis qu'un code 502 ou 503 montre qu'un composant a répondu. Comparez toujours `probe_duration_seconds` au timeout configuré : une valeur proche de 5 s signifie que la sonde a expiré, pas que le service a répondu vite.

Le volume de sondes se chiffre : une sonde toutes les 60 secondes depuis 3 régions sur 30 jours produit `43 200 × 3 = 129 600` checks. Un SLO de 99,9 % autorise environ 130 checks en échec. Si les trois régions tombent ensemble, cela représente environ 43 minutes de panne ; si une seule région échoue, le même budget global autorise 130 minutes de dégradation dans cette région, alors que les utilisateurs de cette région subissent 100 % d'échec pendant ce temps. D'où l'importance de décider si le SLO est global (moyenne pondérée par le trafic) ou par région, et de pondérer les sondes si les régions n'ont pas le même trafic. Les requêtes utiles sont simples :

```promql
# Taux de succès par parcours sur 5 minutes (moyenne des sondes)
avg by (journey) (avg_over_time(probe_success{job="blackbox-http"}[5m]))

# Délai avant expiration du certificat le plus proche, en secondes
min by (journey) (probe_ssl_earliest_cert_expiry{job="blackbox-http"} - time())

# Alerte booléenne si ce délai est inférieur à 14 jours
min by (journey) (probe_ssl_earliest_cert_expiry{job="blackbox-http"} - time()) < 14 * 86400
```

**Lecture pas à pas des requêtes** : la première calcule d'abord la moyenne temporelle sur 5 minutes avec `avg_over_time(probe_success[5m])`, puis agrège ces moyennes par parcours avec `avg by (journey)` ; `avg_over_time(probe_success[5m])` donne la proportion de checks réussis, pas le nombre de checks. La deuxième soustrait l'heure courante à la date d'expiration du certificat le plus proche et renvoie une durée en secondes ; la troisième ajoute la comparaison `< 14 * 86400`, qui produit un booléen filtrant. Pour diagnostiquer, décomposez plutôt par `phase` avec `probe_http_duration_seconds` et vérifiez `probe_success` et `up` de l'exporter, sinon une panne de la sonde ressemble à une panne du service.

Deux angles morts fréquents : si le `blackbox_exporter` lui-même tombe, `probe_success` disparaît au lieu de valoir 0, ce qui peut rendre une alerte silencieuse ; alertez aussi sur `up{job="blackbox-http"} == 0` et sur `absent(probe_success)`. Ensuite, une sonde peut être conforme techniquement et inutile fonctionnellement : un 200 sur une page de maintenance, un CAPTCHA, un contenu vide, un certificat expiré mais toléré par le client, ou une sonde IPv4 qui masque une panne IPv6. Vérifiez le corps ou un en-tête attendu, testez les deux protocoles si votre trafic l'exige, et prévoyez une sonde de contrôle pour distinguer une panne de votre infrastructure d'émission d'une panne du service. Les sondes qui écrivent des données doivent utiliser des comptes de test identifiables et nettoyer derrière elles ; sinon elles faussent les métriques métier et déclenchent des alertes de fraude.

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

### 7.2.1 Distribution, diagnostic et biais de mesure

Les Core Web Vitals sont évalués au p75 pour représenter la majorité des visites tout en évitant les outliers individuels, mais le p75 peut cacher la queue. Sur 1 000 visites dont 900 à 1 s et 100 à 9 s, la moyenne vaut `(900 × 1 + 100 × 9) / 1000 = 1,8 s`, le p75 reste à 1 s et le p95 vaut 9 s : un p75 « bon » coexiste avec 10 % d'utilisateurs très dégradés. Suivez donc le p75 pour la conformité aux seuils, mais aussi le p95, le taux de sessions catastrophiques et la répartition par appareil, pays, version et type de réseau. Un p75 global peut masquer un p75 mobile mauvais si le trafic desktop est majoritaire.

Le diagnostic se fait par décomposition : un LCP élevé avec un TTFB faible pointe vers les ressources bloquantes (image héros, police, JavaScript) ; un TTFB élevé pointe vers le serveur, le CDN ou le réseau ; un INP élevé avec un backend rapide pointe vers le thread principal du navigateur (traitement JavaScript, scripts tiers) ; un CLS élevé vient d'éléments insérés sans dimensions réservées ou de polices qui changent le rendu. Les données de laboratoire (Lighthouse) mesurent un scénario fixe sur une machine et un réseau de test ; les données de terrain (RUM) mesurent vos utilisateurs réels. Optimiser le score de laboratoire tout en dégradant le terrain n'est pas une amélioration.

Le RUM est aussi un échantillon : requêtes `sendBeacon` perdues si la page se ferme mal, scripts bloqués, consentement refusé, navigateurs anciens. Comparez le nombre de sessions RUM au nombre de requêtes serveur pour estimer la couverture, et documentez le biais plutôt que de supposer que le RUM représente tout le monde. Pour relier une interaction lente à une trace backend, le navigateur doit envoyer `traceparent` et le serveur doit l'accepter (CORS, proxy, frameworks) ; dans une SPA, instrumentez aussi les navigations et les appels fetch/XHR, pas seulement le chargement initial. Enfin, expurgez les URL et attributs avant l'envoi : un identifiant de commande, un jeton ou une adresse e-mail dans une query string se retrouve sinon dans le backend RUM, souvent avec une rétention plus longue que prévu.

> **En production : hedge fund** : le RUM d'un portail client ou d'une application de trading doit être traité comme une source de données potentiellement sensible. N'envoyez ni identifiant de compte, ni ordre, ni position dans les URL ou attributs ; segmentez par région et appareil ; et ne laissez pas un script tiers bloquer le thread principal au moment d'une décision de marché.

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

### 7.3.1 Calculer les budgets, les dépendances et la marge

Un SLO de 99,9 % sur 30 jours laisse 43,2 minutes de budget. Si le parcours traverse cinq dépendances en série dont chacune tient 99,95 %, le produit `0,9995^5 ≈ 0,9975`, soit 99,75 %, consomme environ 108 minutes : la cible de 99,9 % est intenable sans redondance, repli ou dégradation contrôlée. À l'inverse, pour viser 99,9 % avec cinq composants en série supposés indépendants, il faut environ `99,98 %` par composant (43,2 / 5 ≈ 8,6 minutes de budget chacun). Ces calculs supposent l'indépendance ; or un même déploiement, une même zone ou un même DNS peuvent faire échouer plusieurs composants ensemble. Le budget n'est donc pas une somme exacte de pannes, mais une enveloppe d'arbitrage : réservez par exemple 20 à 30 % du budget au code et aux aléas inconnus, puis allouez le reste aux dépendances critiques. Un cache ou un mode lecture seule change la disponibilité effective : mesurez le parcours, pas la somme des composants.

Les timeouts et les retries se paient aussi en budget. Quatre appels séquentiels avec un timeout de 800 ms peuvent cumuler 3,2 secondes avant toute réponse d'erreur ; si le SLO de latence est de 3 secondes, il faut paralléliser, réduire un timeout ou abandonner une étape non critique. Deux retries sur un service disponible à 99,9 % donnent un échec en `0,001^3` seulement si les pannes sont indépendantes et si le retry est vraiment retenté sur une autre instance ; quand le backend entier est tombé, les retries multiplient la charge et aggravent l'incident. Utilisez un budget de retries, un backoff avec jitter, un disjoncteur et un test de charge pour vérifier le comportement en surcharge.

La capacité se raisonne avec la loi de Little : `concurrence = débit × latence`. À 1 000 requêtes par seconde et 200 ms de latence, il faut 200 requêtes en cours ; si la base ralentit à 1 seconde, le même débit exige 1 000 requêtes concurrentes. Si le pool de connexions ou de threads est limité à 200, les files s'allongent, la latence augmente et le système s'effondre même si le CPU n'est pas à 100 %. Mesurez la capacité au p99 du SLO, pas au débit maximal d'un test vide, et gardez une marge de 30 à 50 % au-dessus du pic. Une capacité de 1 500 rps pour un pic de 1 000 rps offre un facteur 1,5 ; avec une croissance de 10 % par mois, la saturation est à `ln(1,5) / ln(1,10) ≈ 4,3` mois. Si le provisionnement prend six semaines, le travail doit commencer avant que la marge soit nulle, et un lancement à 3× le trafic courant exige un test à 3× ou un plan de dégradation.

> **Erreur de débutant** : additionner les disponibilités comme si les dépendances étaient indépendantes, ou calculer un SLO de parcours à partir d'une source technique qui ne voit pas l'expérience utilisateur. Vérifiez l'hypothèse d'indépendance, mesurez les pannes corrélées et désignez une source de vérité.

## 7.4 Atelier : Parcours utilisateur et SLO de bout en bout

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
<!-- DETAIL:FIN -->
