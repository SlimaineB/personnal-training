# Latence, débit et percentiles

## Comprendre

La **latence** est le temps que met un événement à traverser un système ; le **débit** est le nombre d'événements traités par seconde. Un péage peut faire passer beaucoup de voitures par minute tout en bloquant une voiture une minute : le débit est bon, la queue de latence est mauvaise.

En exploitation, la moyenne cache les incidents. On regarde donc la **distribution** : p50 décrit le cas courant, p99 et p99.9 décrivent les cas qui font mal. Pour estimer un p99.9 de façon crédible, il faut au moins quelques centaines d'événements au-delà du seuil, donc un grand nombre de mesures et la charge réelle.

## Maîtriser

- Convertir les cycles en temps avec la fréquence réelle : `T = cycles / fréquence`. À 3 GHz, 1 000 cycles valent environ 333 ns.
- Publier `N`, la fenêtre, la charge, la règle de troncature et plusieurs percentiles (p50, p99, p99.9, max).
- Mesurer en **boucle ouverte** avec des échéances planifiées pour éviter l'**omission coordonnée** : si le générateur attend une réponse avant d'envoyer l'échéance suivante, il efface les événements qui auraient dû arriver pendant une pause.
- Séparer latence de service et temps d'attente ; appliquer la loi de Little (`L = λ × W`) pour relier débit, nombre d'éléments en vol et latence.

## Approfondir

Une pause de 10 ms sur un flux planifié toutes les 100 µs omet environ 100 échéances. Un générateur naïf produit un seul échantillon à 10 ms et sous-estime massivement le p99.9 ; un générateur en boucle ouverte enregistre les 100 échéances en retard. Les comparaisons A/B doivent alterner les runs (A/B/B/A), chauffer caches et fréquences, et documenter BIOS, microcode, noyau et governor.
