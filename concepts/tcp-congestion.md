# TCP, fenêtre et contrôle de congestion

## Comprendre

TCP est un contrat de **fiabilité ordonnée** : il retransmet, réordonne et module son débit. Le receveur annonce une fenêtre ; l'émetteur garde en vol assez de données pour couvrir le produit **débit × RTT**, le **BDP** (*Bandwidth-Delay Product*).

Sur un lien rapide et long, une petite fenêtre plafonne le débit même si le réseau est vide. À l'inverse, sur un lien court et saturé, augmenter la fenêtre ne fait qu'allonger les files d'attente.

## Maîtriser

- Calculer le BDP : un lien 10 Gbit/s avec 50 µs de RTT exige environ 62,5 Ko en vol pour occuper le tuyau.
- Distinguer perte, retard et désordre : une perte déclenche retransmission et réduction de congestion ; un désordre peut être confondu avec une perte.
- Comprendre les options utiles : `TCP_NODELAY` pour éviter Nagle sur les petits messages, `SO_RCVBUF`/`SO_SNDBUF`, `TCP_NOTSENT_LOWAT`, pacing et fq.
- Lire `ss -tin`, `nstat`, `tc -s qdisc`, `dropwatch`/`perf` pour séparer transport, NIC et application.

## Approfondir

Les algorithmes modernes (CUBIC, BBR, DCTCP, etc.) réagissent différemment à la perte et au RTT ; le choix dépend du chemin, du bufferbloat et de l'équité. `TCP_NODELAY` supprime l'attente de Nagle mais ne supprime ni la congestion ni le coût de l'appel système. Les petits paquets subissent aussi les options TCP, le TSO/GSO/GRO et les MTU : mesurer avec `tcpdump` et les compteurs plutôt que déduire du code. En faible latence, bornez les files (`TSQ`, `SO_SNDBUF`), activez le pacing si pertinent et vérifiez que le générateur ne crée pas lui-même l'attente.
