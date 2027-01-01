# Examen final : Simulation CKNE

<!-- ESSENTIEL:DEBUT -->
## En bref

1. Expliquez pourquoi une adresse ClusterIP n'apparaît sur aucune interface et comment un paquet atteint un Pod backend.
2. Une NetworkPolicy avec `policyTypes: [Ingress]` et aucune règle `ingress` est appliquée à un Pod. Décrivez précisément l'effet et une exception à vérifier côté kubelet.
3. Pourquoi un Service headless est-il utile pour un StatefulSet ? Donnez le nom DNS d'un Pod `db-0` du Service `db` dans le namespace `data`.
4. Un Pod doit joindre un partenaire externe qui n'accepte que l'IP `203.0.113.10`. Décrivez le mécanisme Kubernetes/CNI et les vérifications nécessaires.
5. Quelles sont les différences entre le chiffrement WireGuard entre nœuds et mTLS entre charges ? Que manque-t-il à chacun ?
6. Un `Gateway` HTTPS est `Programmed: True`, la route est `Accepted: True`, mais le client reçoit une erreur de certificat. Citez trois causes possibles et la commande de vérification.
7. Pourquoi `ndots:5` peut-il ralentir les résolutions de noms externes ? Comment le constater sans modifier le cluster ?
8. Que signifient `ResolvedRefs: False` et `Accepted: False` sur un HTTPRoute ? Donnez une cause pour chacun.
9. Un Service a 3 EndpointSlices avec des adresses prêtes, mais le trafic échoue. Citez quatre vérifications au niveau du Service/datapath.
10. Vous voyez des paquets visibles sur le veth côté hôte mais pas dans le namespace du Pod. Quelles causes suspectez-vous et comment confirmer ? Dans le namespace `ex1`, un Deployment `api` (image nginx, 2 réplicas, labels `app=api`) doit être joignable :

## Parcours du chapitre

- Partie 1 : Questions courtes (30 points, 3 points chacune)
- Partie 2 : Exercices pratiques (40 points)
- Partie 3 : Cas d'incident (30 points, 15 points chacun)
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 2 h · **Barème** : 100 points · **Seuil de réussite** : 67/100 · **Documents autorisés** : documentation Kubernetes et CNI officielle uniquement, si votre contexte d'entraînement le permet ; en conditions réelles, vérifiez les règles de l'examen CKNE avant de vous y présenter.
**Consignes** : répondez dans un fichier `reponses.md` ou directement dans votre terminal pour les exercices pratiques. Pour chaque tâche, indiquez les commandes exécutées, les observations et la conclusion. Ne modifiez pas les composants `kube-system` sans nécessité et sauvegardez les objets avant de les modifier.

> Cet examen blanc est un entraînement. Il ne reproduit pas les questions officielles et ne garantit pas la réussite. Les noms de CRD, les versions d'API et les contrôleurs varient : adaptez selon le cluster fourni.

## Partie 1 : Questions courtes (30 points, 3 points chacune)

1. Expliquez pourquoi une adresse ClusterIP n'apparaît sur aucune interface et comment un paquet atteint un Pod backend.
2. Une NetworkPolicy avec `policyTypes: [Ingress]` et aucune règle `ingress` est appliquée à un Pod. Décrivez précisément l'effet et une exception à vérifier côté kubelet.
3. Pourquoi un Service headless est-il utile pour un StatefulSet ? Donnez le nom DNS d'un Pod `db-0` du Service `db` dans le namespace `data`.
4. Un Pod doit joindre un partenaire externe qui n'accepte que l'IP `203.0.113.10`. Décrivez le mécanisme Kubernetes/CNI et les vérifications nécessaires.
5. Quelles sont les différences entre le chiffrement WireGuard entre nœuds et mTLS entre charges ? Que manque-t-il à chacun ?
6. Un `Gateway` HTTPS est `Programmed: True`, la route est `Accepted: True`, mais le client reçoit une erreur de certificat. Citez trois causes possibles et la commande de vérification.
7. Pourquoi `ndots:5` peut-il ralentir les résolutions de noms externes ? Comment le constater sans modifier le cluster ?
8. Que signifient `ResolvedRefs: False` et `Accepted: False` sur un HTTPRoute ? Donnez une cause pour chacun.
9. Un Service a 3 EndpointSlices avec des adresses prêtes, mais le trafic échoue. Citez quatre vérifications au niveau du Service/datapath.
10. Vous voyez des paquets visibles sur le veth côté hôte mais pas dans le namespace du Pod. Quelles causes suspectez-vous et comment confirmer ?

## Partie 2 : Exercices pratiques (40 points)

### Exercice 1 : Service et NetworkPolicy (15 points)

Dans le namespace `ex1`, un Deployment `api` (image nginx, 2 réplicas, labels `app=api`) doit être joignable :

- par les Pods du namespace `front` portant `role=client`, sur TCP 80 ;
- par le DNS du cluster (CoreDNS dans `kube-system`) sur UDP/TCP 53 pour les requêtes sortantes de `api` ;
- par personne d'autre, y compris les Pods du namespace `ex1` non marqués `role=client`.

Écrivez les objets Service et NetworkPolicy nécessaires, appliquez-les, testez depuis `front`/`role=client`, depuis un Pod `front`/`role=other` et depuis un Pod `ex1` non marqué. Expliquez la sémantique d'addition et donnez les commandes de preuve. Assurez-vous que le DNS de `api` fonctionne après application du default-deny.

### Exercice 2 : DNS, Gateway et TLS (15 points)

1. Un Service `web` dans `ex2` n'est pas résolu par le nom `web.ex2.svc.cluster.local`. Rédigez une séquence de diagnostic ordonnée (max 8 commandes) qui couvre le Pod client, les EndpointSlices, le Service DNS et CoreDNS.
2. Créez un `Gateway` HTTPS (port 443) et une `HTTPRoute` pour `app.ex2.example` vers le Service `web` (port 80). Utilisez un certificat auto-signé contenant le SAN `app.ex2.example`. Vérifiez avec `curl --resolve` et `openssl s_client`.
3. Ajoutez une redirection HTTP→HTTPS sur le port 80. Expliquez pourquoi il ne faut pas créer de boucle entre les listeners et la route.

### Exercice 3 : Trafic avancé et observabilité (10 points)

1. Un Pod `payment` doit sortir par un nœud egress dédié. Écrivez une politique d'egress compatible avec votre CNI et décrivez deux vérifications prouvant que le trafic sort bien par ce nœud.
2. Écrivez trois requêtes PromQL : latence p99 DNS, taux de réponses DNS non `NOERROR`, services sans endpoint prêt. Justifiez les fenêtres et les seuils.

## Partie 3 : Cas d'incident (30 points, 15 points chacun)

### Cas A : « Le Service répond une fois sur deux »

Contexte : une application `shop` (5 réplicas) est exposée par un Service. Les EndpointSlices montrent 5 adresses prêtes, toutes sur des nœuds A, B et C. Environ la moitié des requêtes échouent en timeout, depuis tous les nœuds. Aucun changement récent de politique. Les métriques montrent que les règles kube-proxy se synchronisent correctement. Le trafic vers l'IP des Pods depuis un Pod client fonctionne pour certains, pas pour d'autres.

1. Proposez trois hypothèses classées par probabilité.
2. Rédigez les commandes de diagnostic (max 10) qui discriminent ces hypothèses.
3. Pour chaque hypothèse, indiquez le correctif probable et la vérification.

### Cas B : « Le LLM est lent à démarrer mais rapide ensuite »

Contexte : un Service LLM streamé est exposé par un Gateway. Le TTFB est parfois de 8 à 15 secondes, puis les tokens arrivent rapidement. Le CPU/GPU des backends est stable. Les métriques du proxy montrent des temps d'attente avant le premier octet ; les logs du proxy ne montrent pas d'erreur.

1. Citez quatre causes possibles côté proxy/équilibrage et deux côté backend.
2. Quelles observations (métriques, traces, commandes) feraient la différence entre un problème de buffering et un problème de routage/file d'attente ?
3. Proposez deux changements de configuration et un test A/B mesurant le TTFB avant/après.

<details>
<summary>Voir le corrigé (à ne consulter qu'après avoir rédigé vos réponses)</summary>

Le corrigé détaillé se trouve en **annexe E**, section « Examen blanc ».
</details>
<!-- DETAIL:FIN -->
