# Parcours de révision : cks

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. Cartographiez les chemins et les identités avant de cocher des ports : la surface utile est le produit de l'accès initial, de la latéralisation et de la persistance.
2. Une NetworkPolicy n'existe que si le CNI l'applique ; partez d'un deny `Ingress` et `Egress`, rouvrez le DNS et les flux nécessaires, et bloquez la métadonnée cloud.
3. `401` est une authentification refusée, `403` une autorisation refusée, un message de validation est une admission refusée : corrigez la bonne couche.
4. RBAC est additif : supprimez ou ajustez tous les chemins qui accordent un droit, et méfiez-vous de `create pods`, `pods/exec`, `serviceaccounts/token`, `impersonate`, `escalate` et `bind`.
5. Désactivez l'automount inutile, donnez un ServiceAccount dédié par charge et des jetons projetés courts ; ne laissez jamais `system:masters` ou `admin.conf` circuler.
6. Un namespace sans label PSA reste en `privileged` ; appliquez `restricted` après une phase `audit` et `warn`, en corrigeant les `securityContext` plutôt que le namespace entier.
7. Un Secret est encodé en base64, pas chiffré : chiffrez etcd avec une clé protégée, restreignez `get secrets`, montez des volumes à permissions réduites et faites tourner les valeurs.
8. Une image minimale non root se construit en multi-étapes et s'identifie par digest ; vérifiez la signature par identité et émetteur, pas avec une expression régulière qui accepte tout le monde.
9. L'audit API voit les actions via l'apiserver, Falco voit les comportements dans les conteneurs : corrélez les deux, synchronisez les horloges et testez vos règles.
10. En incident, préservez d'abord les preuves, isolez sans supprimer, révoquez les identités et reconstruisez depuis une source saine ; un Pod recréé sans rotation ni correction de la cause sera compromis à nouveau.

## 4. Le mécanisme réel

Ce condensé se travaille en deux à quatre heures, idéalement en quatre séances courtes avec un cluster de laboratoire sous la main. Voici une progression réaliste.

| Séance | Durée | Contenu | Point de contrôle |
|---|---|---|---|
| 1 | 45 min | Chapitres 1 et 2 | Un namespace en deny réseau, un kubelet sans port 10255, un Role minimal testé avec `auth can-i` |
| 2 | 45 min | Chapitre 3 | Un Pod conforme à `restricted` avec `CapEff` vide, rootfs en lecture seule et seccomp actif |
| 3 | 45 min | Chapitres 4 et 5 | Une politique d'admission qui refuse une image non signée, un Secret chiffré au repos |
| 4 | 30 à 60 min | Chapitre 6 | Une action API retrouvée dans l'audit, un shell détecté par Falco, une preuve mise en quarantaine |

Méthode de révision active : pour chaque chapitre, relisez d'abord le bloc « À retenir », puis fermez le document et expliquez à voix haute les trois idées clés et leurs pièges. Ouvrez ensuite le cours complet uniquement pour les sections dont vous avez trébuché. Pour chaque contrôle, préparez un cas autorisé et un cas refusé : c'est le format attendu à l'examen pratique, où il faut agir vite et prouver que le résultat est correct. Terminez chaque séance par une question de diagnostic : « si ce Pod est compromis, que peut-il lire, joindre et exécuter ? ». Vos réponses indiquent les contrôles à renforcer en priorité : RBAC et jetons, réseau, secrets, rootfs et noyau, chaîne logistique, détection.

Le jour de l'examen, gardez une routine : lire la consigne en entier, noter le namespace et le contexte courant, vérifier `kubectl config current-context`, sauvegarder avant de modifier un manifeste statique, tester après chaque changement, et ne jamais supprimer les preuves d'un incident. Les commandes de l'annexe D du cours complet et les corrigés de l'annexe E servent de filet de sécurité ; les liens « Approfondir » de chaque chapitre mènent directement aux sections correspondantes.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Cartographiez les chemins et les identités avant de cocher des ports : la surface utile es**.
- [ ] Je peux expliquer sans notes : **Une NetworkPolicy n'existe que si le CNI l'applique ; partez d'un deny `Ingress` et `Egres**.
- [ ] Je peux expliquer sans notes : **`401` est une authentification refusée, `403` une autorisation refusée, un message de vali**.
- [ ] Je peux expliquer sans notes : **RBAC est additif : supprimez ou ajustez tous les chemins qui accordent un droit, et méfiez**.
- [ ] Je peux expliquer sans notes : **Désactivez l'automount inutile, donnez un ServiceAccount dédié par charge et des jetons pr**.
- [ ] Je peux expliquer sans notes : **Un namespace sans label PSA reste en `privileged` ; appliquez `restricted` après une phase**.
- [ ] Je peux expliquer sans notes : **Un Secret est encodé en base64, pas chiffré : chiffrez etcd avec une clé protégée, restrei**.
- [ ] Je peux expliquer sans notes : **Une image minimale non root se construit en multi-étapes et s'identifie par digest ; vérif**.
- [ ] Je peux expliquer sans notes : **L'audit API voit les actions via l'apiserver, Falco voit les comportements dans les conten**.
- [ ] Je peux expliquer sans notes : **En incident, préservez d'abord les preuves, isolez sans supprimer, révoquez les identités **.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
