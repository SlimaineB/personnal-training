# Parcours de révision : securite-runtime-ebpf

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **eBPF est un capteur programmable du noyau**, pas une sécurité gratuite : le coût dépend du hook, de la fréquence, du transport et de l'agent.
2. **Choisissez le hook le plus stable** qui répond à la question ; filtrez et agrégez dans le noyau, testez le chargement sur chaque noyau cible.
3. **BTF et CO-RE adaptent les types**, pas la sémantique des hooks : un champ supprimé ou une fonction renommée fait échouer le chargement.
4. **Maps et ring buffer sont finis** : une alerte absente peut être un événement perdu ; surveillez les drops, les heartbeats et la santé des agents.
5. **Corrélez par identité stable** (UID de pod, cgroup, identifiant d'exécution, fenêtre UTC) et non par PID, nom de pod ou IP seuls.
6. **Falco détecte et alerte**, il ne bloque pas ; une exception est un trou documenté, étroit, daté, testé avec un cas voisin.
7. **Tetragon observe puis agit** : `Post` n'arrête rien, `Sigkill` n'annule pas une opération commencée, `Override` dépend du hook et du noyau.
8. **Cilium contrôle par identité issue des labels** ; une politique sélectionne une direction en liste blanche, et L7, DNS, chiffrement de lien et mTLS sont des couches distinctes.
9. **Collectez avant de supprimer, confinez par paliers**, corrélez les sources sans compter deux fois le même fait, et écrivez en UTC.
10. **Mesurez et prouvez** : p99, pertes, coût, SLO, tests positif/négatif/voisin, rétention et retour arrière testé valent mieux qu'une promesse d'outil.

## 4. Le mécanisme réel

Ce parcours tient en 2 à 4 heures selon votre familiarité avec Linux et Kubernetes. Une répartition possible : 25 minutes pour les chapitres 1 et 2, 45 minutes pour Falco et Tetragon, 30 minutes pour Cilium, 30 minutes pour la réponse à incident, 25 minutes pour la performance et 30 minutes pour la plateforme, en gardant 20 à 30 minutes de synthèse active.

| Étape | Chapitres | Objectif de révision |
|---|---|---|
| 1 | 1 et 2 | Expliquer le trajet agent → verifier → hook → map → ring buffer → agent, choisir un hook et justifier son coût. |
| 2 | 3 et 4 | Écrire une règle ou une politique, distinguer détection et enforcement, construire les tests positif, négatif et voisin. |
| 3 | 5 | Raisonner en identités et en listes blanches, distinguer L3/L4, L7, DNS, chiffrement et mTLS, prouver un refus avec Hubble. |
| 4 | 6 | Construire une chronologie UTC, dédupliquer deux capteurs, collecter avant de confiner, choisir un palier de réponse. |
| 5 | 7 | Décomposer le coût, dimensionner un buffer, isoler les cœurs, définir un SLO de perte et un plan de rollback. |
| 6 | 8 | Justifier l'isolation multi-tenant, la normalisation, la rétention, les preuves d'audit et le déploiement par vagues. |

**Questions de contrôle.** Sauriez-vous expliquer sans notes : pourquoi un tracepoint est souvent préférable à un kprobe sur une fonction chaude ; pourquoi CO-RE ne garantit pas la stabilité d'un symbole ; pourquoi une alerte absente ne prouve rien sans compteur de pertes ; pourquoi Falco ne bloque pas ; pourquoi `Sigkill` n'annule pas une écriture commencée ; pourquoi une politique Cilium qui sélectionne un endpoint en entrée refuse le reste ; pourquoi une règle DNS n'autorise pas l'accès TCP ; pourquoi deux capteurs sur le même `execve` ne font pas deux faits ; pourquoi la moyenne de latence masque le p99 ; pourquoi un namespace n'est pas une frontière de sécurité complète.

**Exercice de synthèse.** Sur un laboratoire jetable, choisissez un scénario (lecture d'un secret par un processus inattendu ou sortie réseau non autorisée) puis écrivez la règle Falco, la politique Tetragon ou Cilium, le test positif, le test négatif, la preuve Hubble ou Tetragon, la commande de désactivation et la ligne de chronologie UTC. Chronométrez le retour arrière. Si vous pouvez refaire cet exercice sans aide, vous maîtrisez l'essentiel du cours.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **eBPF est un capteur programmable du noyau**.
- [ ] Je peux expliquer sans notes : **Choisissez le hook le plus stable**.
- [ ] Je peux expliquer sans notes : **BTF et CO-RE adaptent les types**.
- [ ] Je peux expliquer sans notes : **Maps et ring buffer sont finis**.
- [ ] Je peux expliquer sans notes : **Corrélez par identité stable**.
- [ ] Je peux expliquer sans notes : **Falco détecte et alerte**.
- [ ] Je peux expliquer sans notes : **Tetragon observe puis agit**.
- [ ] Je peux expliquer sans notes : **Cilium contrôle par identité issue des labels**.
- [ ] Je peux expliquer sans notes : **Collectez avant de supprimer, confinez par paliers**.
- [ ] Je peux expliquer sans notes : **Mesurez et prouvez**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
