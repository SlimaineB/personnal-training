# Cache CPU et localité mémoire

## Comprendre

Un cache est une petite mémoire rapide placée entre le cœur et la DRAM. Le processeur ne lit pas un octet isolé : il charge une **ligne de cache** de 64 octets, puis espère que les accès suivants seront proches dans le temps (**localité temporelle**) ou dans l'espace (**localité spatiale**).

Deux tableaux de même taille peuvent avoir des performances très différentes : un tableau contigu est préchargé et tient en quelques lignes, une liste chaînée impose des accès dépendants imprévisibles.

## Maîtriser

- Hiérarchie typique : L1 4–6 cycles, L2 12–18 cycles, LLC 40–80 cycles, DRAM locale 80–150 ns.
- Une ligne de 64 octets peut être partagée par deux variables : si deux cœurs les écrivent, c'est du **false sharing**, corrigé par alignement (`alignas(64)`) ou séparation des données chaudes.
- Le **true sharing** est un partage réel de la même donnée : le coût est intrinsèque, on le réduit par découpage ou passage de messages.
- Les stores non temporels contournent le cache pour de gros volumes écrits une fois ; ils exigent alignement et barrière de visibilité.

## Approfondir

La cohérence MESI fait passer une ligne entre Modified, Exclusive, Shared et Invalid. Une écriture sur une ligne partagée déclenche un RFO (*Read For Ownership*) et invalide les copies. Le coût se mesure avec `perf stat` et `perf c2c`, mais l'échantillonnage exige de vérifier la charge, l'affinité et le périmètre réel du chemin critique. Le préfetch matériel reconnaît des motifs réguliers ; sur une liste chaînée, il faut aplatir les structures ou précharger par lots.
