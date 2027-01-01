# Examen final : Simulation CKS

<!-- ESSENTIEL:DEBUT -->
## En bref

1. Pourquoi `hostNetwork: true` doit-il être justifié dans un namespace `restricted` et quelles sont les conséquences réseau ?
2. Quelle différence entre `ClusterRole` et `Role`, et pourquoi un `RoleBinding` peut-il quand même accorder un accès cluster-scoped ?
3. Pourquoi `automountServiceAccountToken: false` est-il recommandé pour un Pod qui n'appelle pas l'API ?
4. Que protège `EncryptionConfiguration` et que ne protège-t-il pas ?
5. Pourquoi un Secret `immutable: true` peut-il être un contrôle de sécurité et une contrainte opérationnelle ?
6. Pourquoi une NetworkPolicy `default-deny` casse-t-elle le DNS et comment le corriger ?
7. Pourquoi `seccompProfile: RuntimeDefault` est-il préférable à `Unconfined` ?
8. Quelles vérifications faites-vous avant de faire confiance à une image de registre public ?
9. Pourquoi le journal d'audit ne remplace-t-il pas Falco ?
10. Pourquoi faut-il vérifier les objets créés récemment (webhooks, rôles, DaemonSets) après une compromission ? Dans un cluster kubeadm ou kind :

## Parcours du chapitre

- Partie 1 : Questions courtes (20 points, 2 points chacune)
- Partie 2 : Exercices pratiques (60 points)
- Partie 3 : Cas d'incident (20 points, 10 points chacun)
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 2 h · **Barème** : 100 points · **Seuil de réussite** : 67/100 · **Type** : pratique sur cluster.
**Consignes** : travaillez dans un cluster de lab jetable. Pour chaque tâche, indiquez les commandes exécutées, les preuves (sorties) et les risques. Sauvegardez les manifestes avant de modifier un composant du plan de contrôle. Ne désactivez pas `kube-system` sans nécessité.

> Cet examen blanc est un entraînement : il ne reproduit pas les questions officielles et ne garantit pas la réussite. Adaptez les noms d'API, de CRD et de runtime à votre cluster.

## Partie 1 : Questions courtes (20 points, 2 points chacune)

1. Pourquoi `hostNetwork: true` doit-il être justifié dans un namespace `restricted` et quelles sont les conséquences réseau ?
2. Quelle différence entre `ClusterRole` et `Role`, et pourquoi un `RoleBinding` peut-il quand même accorder un accès cluster-scoped ?
3. Pourquoi `automountServiceAccountToken: false` est-il recommandé pour un Pod qui n'appelle pas l'API ?
4. Que protège `EncryptionConfiguration` et que ne protège-t-il pas ?
5. Pourquoi un Secret `immutable: true` peut-il être un contrôle de sécurité et une contrainte opérationnelle ?
6. Pourquoi une NetworkPolicy `default-deny` casse-t-elle le DNS et comment le corriger ?
7. Pourquoi `seccompProfile: RuntimeDefault` est-il préférable à `Unconfined` ?
8. Quelles vérifications faites-vous avant de faire confiance à une image de registre public ?
9. Pourquoi le journal d'audit ne remplace-t-il pas Falco ?
10. Pourquoi faut-il vérifier les objets créés récemment (webhooks, rôles, DaemonSets) après une compromission ?

## Partie 2 : Exercices pratiques (60 points)

### Exercice 1 : Durcir le cluster et les identités (20 points)

Dans un cluster kubeadm ou kind :

1. (5 pts) Créez le namespace `secure`, appliquez-lui les labels PSS `audit`, `warn` puis `enforce: restricted` (version épinglée). Prouvez qu'un Pod privilégié y est refusé et qu'un Pod durci y est accepté.
2. (5 pts) Créez un ServiceAccount `reader` dans `secure` avec un Role qui permet uniquement `get`/`list` sur les Pods et `get` sur un Secret nommé `app-secret`. Vérifiez avec `kubectl auth can-i` les droits autorisés et refusez `get secrets` en général. Créez `app-secret` et testez l'accès avec un Pod ou un token.
3. (5 pts) Créez un Pod `secure/api` avec `secure/reader`, `automountServiceAccountToken: true`, `runAsNonRoot`, seccomp `RuntimeDefault`, capabilities drop ALL, racine read-only, limites de ressources. Vérifiez l'identité (`id`) et les capabilities (`grep Cap /proc/self/status`).
4. (5 pts) Créez une NetworkPolicy deny par défaut dans `secure`, autorisez le DNS et l'Ingress vers `api` uniquement depuis `secure` sur le port de l'application. Prouvez qu'un client d'un autre namespace échoue et que le DNS fonctionne toujours.

### Exercice 2 : Journal d'audit et runtime (20 points)

1. (8 pts) Configurez le journal d'audit de l'apiserver avec une politique qui journalise en `Metadata` les Secrets et en `Request` les écritures RBAC/Pods. Vérifiez que l'apiserver reste prêt. Créez un RoleBinding et lisez un Secret ; retrouvez les deux événements dans le journal (`jq`), avec utilisateur, verbe et code.
2. (4 pts) Provoquez un `kubectl exec` dans un Pod et retrouvez l'événement d'audit correspondant. Expliquez pourquoi le niveau `Metadata` ne montre pas la commande.
3. (8 pts) Installez ou utilisez Falco. Provoquez un shell dans un conteneur et montrez l'alerte. Ajoutez une règle qui détecte l'écriture dans `/etc` d'un conteneur ; testez-la, puis ajoutez une exception pour un workload légitime. Expliquez pourquoi Falco seul ne bloque pas.

### Exercice 3 : Chaîne logistique et admission (20 points)

1. (5 pts) Générez une SBOM d'une image avec Syft ou Trivy, puis recherchez les vulnérabilités HIGH/CRITICAL avec Trivy ou Grype. Présentez au moins un composant et sa version.
2. (5 pts) Signez une image avec cosign (keyless ou clé de lab) et vérifiez la signature en exigeant l'identité et l'émetteur attendus. Montrez qu'une image modifiée ou une signature d'une autre identité est refusée.
3. (5 pts) Installez Kyverno (ou Gatekeeper) et créez une politique qui exige un digest et refuse les registres non autorisés. Testez en `Audit` puis en `Enforce` sur un namespace de lab. Prouvez le refus d'une image `:latest`.
4. (5 pts) Expliquez trois limites de ces contrôles (compromission du build, clé volée, indisponibilité du webhook) et la mesure d'atténuation correspondante.

## Partie 3 : Cas d'incident (20 points, 10 points chacun)

### Cas A : « Le Pod crypto-mine et le nœud sature »

Contexte : une alerte Falco signale `curl` et un binaire inconnu dans un Pod `front`. Le CPU du nœud est à 100 %, les journaux applicatifs ne montrent rien d'anormal, le Pod est en `Running`, son image est `front:latest` tirée de Docker Hub. L'audit montre un `exec` par le ServiceAccount `default` deux heures plus tôt.

1. (4 pts) Proposez le périmètre de compromission et quatre objets/ressources à vérifier avant toute suppression.
2. (3 pts) Rédigez les commandes de collecte de preuves et de confinement (sans supprimer le Pod).
3. (3 pts) Proposez les actions d'éradication, de rotation et de prévention.

### Cas B : « L'apiserver ne redémarre plus après l'audit »

Contexte : vous avez ajouté les flags et volumes d'audit au manifeste statique `kube-apiserver.yaml`. Depuis, `kubectl` ne répond plus. Le fichier de politique existe, mais le montage hostPath pointe vers `/etc/kubernetes/audit` alors que la politique est dans `/etc/kubernetes/pki/audit/`. Le disque a de l'espace.

1. (3 pts) Expliquez les symptômes probables et comment accéder aux logs.
2. (4 pts) Décrivez la correction et la vérification (sans réinitialiser le cluster).
3. (3 pts) Quelles mesures évitent de reproduire l'incident et comment vérifier que l'audit fonctionne une fois rétabli ?

<details>
<summary>Voir le corrigé (à ne consulter qu'après avoir rédigé vos réponses)</summary>

Le corrigé détaillé se trouve en **annexe E**, section « Examen blanc ».
</details>
<!-- DETAIL:FIN -->
