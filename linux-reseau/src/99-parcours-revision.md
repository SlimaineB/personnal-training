# Parcours de révision : linux-reseau

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. Un fichier est un inode désigné par un nom ; un processus le tient par un descripteur. Supprimer le nom ne libère l'espace qu'à la fermeture du dernier descripteur, et les inodes peuvent manquer avant les blocs.
2. Les permissions se lisent sur tout le chemin : un répertoire sans `x` bloque un fichier pourtant lisible, et `setuid`, capabilities, LSM et seccomp sont des couches distinctes.
3. Root n'est pas un booléen : les capabilities découpent les pouvoirs, les namespaces limitent ce qu'un processus voit, les cgroups limitent ce qu'il consomme.
4. `SIGTERM` demande un arrêt propre, `SIGKILL` tue sans nettoyage ; un processus en `D` ignore les signaux jusqu'à la fin de son E/S. Lisez les journaux avant de redémarrer.
5. `write()` dépose dans le page cache ; seul `fsync()` garantit la durabilité. `df`, `du` et `lsof +L1` répondent à trois questions différentes.
6. Le réseau se diagnostique dans l'ordre lien, adresse, route, voisin, pont, forwarding et MTU. Un `veth` exige deux extrémités actives ; une route par défaut ne gagne jamais contre un préfixe plus long.
7. TCP se lit par états, files et compteurs : `CLOSE-WAIT` est un bug applicatif, `SYN-RECV` un problème de backlog ou de handshake, `TIME-WAIT` une fermeture active normale. Le débit est borné par `min(rwnd, cwnd) / RTT`.
8. Diagnostiquez DNS, TCP, TLS puis HTTP dans l'ordre : `NXDOMAIN`, `SERVFAIL` et timeout sont trois échecs différents ; TLS vérifie chaîne, SAN, dates et usages ; `curl -w` localise la phase lente.
9. En filtrage, un `accept` n'arrête pas les autres chaînes du même hook, un DNAT exige le forwarding et une route de retour, et une table conntrack pleine bloque avant les règles. Ne videz jamais le ruleset en production.
10. En incident, collectez selon l'ordre de volatilité, avec horloge synchronisée et chaîne de conservation. Confinement, éradication et rétablissement sont distincts : préservez la preuve avant de nettoyer, puis transformez l'incident en détection et en action vérifiable.

## 4. Le mécanisme réel

Pour consolider ce parcours en 2 à 4 heures, alternez lecture active et exercices courts. Chaque séance doit produire une trace écrite : une commande observée, une sortie interprétée, une hypothèse réfutée.

| Séance | Durée indicative | Objectif | Vérification |
|---|---|---|---|
| 1. Système et privilèges | 45 à 60 min | Relier inodes, descripteurs, permissions, signaux, systemd, capabilities et namespaces | Expliquer un disque plein sans gros fichier visible, puis réduire les droits d'un service |
| 2. Stockage et réseau local | 45 à 60 min | Suivre une écriture et un paquet, monter un volume, construire deux namespaces avec `veth` et un bridge | Prouver la durabilité d'un fichier et le chemin aller-retour d'un ping |
| 3. TCP, DNS, TLS, HTTP | 45 à 60 min | Lire `ss`, distinguer les états TCP, diagnostiquer une URL par phases | Produire un `curl -w` commenté et expliquer chaque temps |
| 4. Pare-feu, capture, performance, incident | 60 min | Écrire un ruleset minimal, capturer un flux, lire des compteurs, dérouler un cycle d'incident | Présenter une preuve horodatée et une action corrective |

Questions de contrôle à se poser sans relire : pourquoi `rm` ne libère-t-il pas toujours l'espace ? Pourquoi un `accept` n'arrête-t-il pas une autre chaîne nftables ? Pourquoi `TIME-WAIT` est-il normal ? Que prouve exactement `curl -w` ? Quel est l'ordre de volatilité des preuves ? Si une réponse reste floue, revenez au chapitre correspondant et réécrivez l'explication en trois phrases, avec une commande de vérification.

Pour réviser plus vite, utilisez les liens « Approfondir » de chaque chapitre vers le cours complet, refaites les quiz des modules et rejouez les travaux pratiques dans une machine virtuelle jetable. Ne mémorisez pas des listes de `sysctl` : mémorisez les mécanismes, les états et les commandes qui produisent une preuve.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Un fichier est un inode désigné par un nom ; un processus le tient par un descripteur. Sup**.
- [ ] Je peux expliquer sans notes : **Les permissions se lisent sur tout le chemin : un répertoire sans `x` bloque un fichier po**.
- [ ] Je peux expliquer sans notes : **Root n'est pas un booléen : les capabilities découpent les pouvoirs, les namespaces limite**.
- [ ] Je peux expliquer sans notes : **`SIGTERM` demande un arrêt propre, `SIGKILL` tue sans nettoyage ; un processus en `D` igno**.
- [ ] Je peux expliquer sans notes : **`write()` dépose dans le page cache ; seul `fsync()` garantit la durabilité. `df`, `du` et**.
- [ ] Je peux expliquer sans notes : **Le réseau se diagnostique dans l'ordre lien, adresse, route, voisin, pont, forwarding et M**.
- [ ] Je peux expliquer sans notes : **TCP se lit par états, files et compteurs : `CLOSE-WAIT` est un bug applicatif, `SYN-RECV` **.
- [ ] Je peux expliquer sans notes : **Diagnostiquez DNS, TCP, TLS puis HTTP dans l'ordre : `NXDOMAIN`, `SERVFAIL` et timeout son**.
- [ ] Je peux expliquer sans notes : **En filtrage, un `accept` n'arrête pas les autres chaînes du même hook, un DNAT exige le fo**.
- [ ] Je peux expliquer sans notes : **En incident, collectez selon l'ordre de volatilité, avec horloge synchronisée et chaîne de**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
