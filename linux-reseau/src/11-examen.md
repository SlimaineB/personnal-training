# Examen final : Linux & réseau

<!-- ESSENTIEL:DEBUT -->
## En bref

**Durée conseillée** : 2 h · Partie 1 sans documents ; parties 2 et 3 avec l'accès à une machine de test ou la documentation des commandes si possible. **Corrigés détaillés en annexe E.** **Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. On évalue la rigueur du diagnostic, la justification des commandes et la capacité à préserver l'existant, pas la mémorisation de options exotiques. Répondez en 3 à 6 lignes par question, avec une commande ou un mécanisme à l'appui.

## Parcours du chapitre

- Partie 1 : Questions de compréhension (30 points)
- Partie 2 : Analyse et exercices pratiques (30 points)
- Partie 3 : Études de cas (40 points)
- Grille d'évaluation
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée conseillée** : 2 h · Partie 1 sans documents ; parties 2 et 3 avec l'accès à une machine de test ou la documentation des commandes si possible. **Corrigés détaillés en annexe E.** **Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. On évalue la rigueur du diagnostic, la justification des commandes et la capacité à préserver l'existant, pas la mémorisation de options exotiques.

## Partie 1 : Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, avec une commande ou un mécanisme à l'appui.

1. **(3 pts)** Pourquoi un processus peut-il continuer à écrire dans un fichier supprimé, et comment retrouver l'espace perdu ?
2. **(3 pts)** Expliquez la différence entre `CAP_NET_BIND_SERVICE`, un binaire `setuid root` et `sudo`, en termes de surface d'attaque.
3. **(3 pts)** Pourquoi `write()` suivi d'un crash peut-il perdre des données ? Décrivez le rôle de `fsync()` et du writeback.
4. **(3 pts)** Un serveur a un namespace réseau avec `lo` seul. Pourquoi ne peut-il pas joindre Internet même avec `CAP_NET_ADMIN` ? Que faut-il ajouter au minimum ?
5. **(3 pts)** Quelle différence entre une route par défaut et `net.ipv4.ip_forward=1` ? Pourquoi les deux sont-ils nécessaires pour router entre deux namespaces ?
6. **(3 pts)** Un client voit des sockets en `CLOSE-WAIT` qui s'accumulent. Expliquez la cause probable, la couche responsable et une action correcte.
7. **(3 pts)** Pourquoi un certificat valide pour `www.example.com` échoue-t-il pour `api.example.com` ? Quel champ vérifier et comment le tester avec `curl` sans modifier `/etc/hosts` ?
8. **(3 pts)** Expliquez le rôle de `ct state established,related accept` dans un pare-feu `nftables` à politique `drop`, et pourquoi cela ne suffit pas pour une nouvelle connexion entrante.
9. **(3 pts)** Un `tcpdump` montre un `SYN` unique sans réponse ; un autre montre un `RST` immédiat après le `SYN`. Que concluez-vous dans chaque cas ?
10. **(3 pts)** Pourquoi `journalctl -b` ne suffit-il pas pour analyser un incident après redémarrage, et comment rendre les journaux persistants ?

## Partie 2 : Analyse et exercices pratiques (30 points)

### Exercice 2.1 : Service systemd durci et diagnostic d'un processus (12 points)

Un service `metrics-agent` tourne comme `root`, écoute sur `0.0.0.0:9100`, écrit dans `/var/lib/metrics-agent/state.db` et lit sa configuration dans `/etc/metrics-agent/config.yaml`. Le service n'est pas compromis mais expose trop de privilèges.

1. **(4 pts)** Donnez les directives systemd minimales pour le faire tourner avec un utilisateur dédié, un système de fichiers en lecture seule (sauf `/var/lib/metrics-agent`), sans nouvelles capacités, avec un filtre d'appels système et un cgroup mémoire borné. Justifiez chaque directive.
2. **(4 pts)** Comment vérifieriez-vous les privilèges effectifs du processus et ses descripteurs ouverts ? Citez les commandes et les fichiers `/proc` à consulter.
3. **(4 pts)** Le service échoue au démarrage avec `status=226/NAMESPACE`. Proposez une démarche de diagnostic et trois causes probables liées aux directives de durcissement.

### Exercice 2.2 : Routage, nftables et NAT (8 points)

Soit un routeur Linux qui relie `10.20.0.0/24` (interface `eth1`) à `10.30.0.0/24` (interface `eth0`) et doit masquer le premier réseau vers le second.

```nft
table inet lab {
  chain forward {
    type filter hook forward priority filter; policy drop;
    ip saddr 10.20.0.0/24 ip daddr 10.30.0.0/24 ct state new accept
    counter comment "forward drops"
  }
  chain postrouting {
    type nat hook postrouting priority srcnat; policy accept;
    ip saddr 10.20.0.0/24 oifname "eth0" masquerade
  }
}
```

1. **(3 pts)** Pourquoi les réponses du serveur `10.30.0.10` vers le client `10.20.0.20` risquent-elles d'être bloquées malgré la règle `new` ? Quelle règle manque-t-il et à quel endroit ?
2. **(2 pts)** Quelles conditions de routage et de `sysctl` sont indispensables pour que ce schéma fonctionne ?
3. **(3 pts)** Un client interne veut joindre le service via son adresse publique ; expliquez le problème du hairpin NAT et une règle `nftables` possible pour le corriger.

### Exercice 2.3 : Enquête sur une panne de bout en bout (10 points)

Un utilisateur signale que `https://api.exemple.local/health` renvoie parfois `504` après 30 secondes, alors que le service applicatif semble « OK ». On dispose d'un accès SSH au client, au reverse proxy et au backend.

1. **(4 pts)** Proposez une séquence ordonnée de commandes et d'observations pour distinguer DNS, routage, pare-feu, TCP, TLS et application. Précisez pour chaque étape la preuve attendue.
2. **(3 pts)** Sur le reverse proxy, `ss -tn` montre de nombreux états `SYN-SENT` vers le backend et `ss -lnt` montre une file `Recv-Q` saturée sur le port d'écoute. Interprétez et proposez deux actions.
3. **(3 pts)** Le client reçoit `504` alors que le backend répond en 100 ms en local. Citez deux causes réseau et une cause applicative possibles, et la commande qui permet de trancher.

## Partie 3 : Études de cas (40 points)

### Cas 1 : « Le serveur est lent depuis la mise à jour TLS » (20 points)

Depuis le renouvellement d'un certificat et une mise à jour de configuration de reverse proxy, un site interne présente des ralentissements intermittents. Les symptômes :

- `curl -v` montre parfois un handshake TLS très long, parfois immédiat ;
- les logs du proxy montrent des `upstream timed out` ;
- `ip -s link` sur le serveur montre des `dropped` qui augmentent sur l'interface de sortie ;
- `ss -ti` sur les connexions établies affiche `retrans` et `unacked` élevés ;
- `nft list ruleset` contient une règle `tcp dport 443 ct state new accept` dans `input`, mais aucune règle `established` ;
- le certificat contient un seul SAN `internal.exemple.local`, alors que certains clients appellent `api.internal.exemple.local` ;
- le DNS a un TTL de 300 s et le renouvellement des entrées se fait toutes les 10 min.

**Questions** :

1. **(6 pts)** Classez les symptômes en causes plausibles et distinguez ce qui relève de la configuration TLS, du pare-feu, du DNS, du réseau et de la capacité. Expliquez chaque lien de causalité.
2. **(7 pts)** Proposez un plan d'action ordonné, avec les commandes de vérification, les modifications exactes à apporter et les précautions pour ne pas interrompre les flux existants.
3. **(7 pts)** Définissez les indicateurs et tests à mettre en place pour éviter une régression : vérification de certificat, tests de handshake, surveillance `ss`/`nft`/`ip`, test de charge, canary et retour arrière.

### Cas 2 : Concevoir un bastion d'accès durci et observable (20 points)

Une équipe doit donner accès à des serveurs de production à plusieurs prestataires. Le bastion actuel est une machine unique avec un compte `admin` partagé, SSH ouvert à tous, pas de journal persistant et un script manuel de sauvegarde des logs. On demande une conception Linux/réseau réaliste pour 50 administrateurs, sans réécrire les applications.

**Questions** :

1. **(6 pts)** Proposez une architecture réseau et d'isolation : segmentation, namespaces ou sous-réseaux, flux autorisés, point d'entrée, rebond, séparation des plans d'administration et de supervision. Justifiez les choix par les menaces.
2. **(7 pts)** Définissez l'authentification, les privilèges et le durcissement : comptes nominatifs, clés SSH, MFA si possible, `sudoers`, capabilities, `nftables`, journalisation `auditd`/`journald` persistante, rotation et export distant. Expliquez le moindre privilège pour deux rôles (lecture seule et exploitation).
3. **(7 pts)** Décrivez l'observabilité et la réponse à incident : métriques, alertes actionnables, conservation des logs, procédure de confinement, gestion des clés, revue des accès et postmortem. Quels angles morts du bastion actuel votre conception corrige-t-elle ?

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Modifie au hasard, ignore l'existant | Hypothèses ordonnées, commandes justes | Preuves par couche, préserve les flux et les preuves |
| Privilèges et isolation | Compte partagé, root partout | Utilisateur dédié, règles de base | Moindre privilège mesuré, namespaces/cgroups, audit |
| Réseau et filtrage | Confond route, forwarding et NAT | Règles correctes, politique `drop` réfléchie | Conntrack, asymétrie, tests et retour arrière |
| Exploitation | Pas de métriques ni de rétablissement | Logs, alertes, sauvegardes | SLO, runbooks, postmortem, exercices |
| Communication | Confus | Structuré | Priorisé, daté, actionnable et vérifiable |

> **Consigne** : toute réponse qui recommande `flush ruleset` en production, `curl -k`, `chmod 777`, de désactiver SELinux/AppArmor ou de supprimer les journaux pour « aller plus vite » ne peut pas obtenir la note maximale.
<!-- DETAIL:FIN -->
