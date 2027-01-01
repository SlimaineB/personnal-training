# eBPF : programmes du noyau

## Comprendre

**eBPF** (*extended Berkeley Packet Filter*) permet d'exécuter de petits programmes vérifiés dans le noyau, déclenchés par des événements (appels système, paquets, traces, timers). On observe ou on filtre sans charger un module noyau complet, donc sans redémarrer l'hôte.

Le programme est vérifié avant chargement : le vérificateur impose des bornes, interdit les accès mémoire arbitraires et limite les boucles. Le programme communique avec l'espace utilisateur par des **maps**.

## Maîtriser

- Types de programmes : `kprobe`/`kretprobe`, `tracepoint`, `fentry`/`fexit`, XDP, TC, cgroup, socket filters.
- Maps : hash, array, ringbuf, perf buffer ; choisir selon le débit et la consommation.
- Outils : `bpftool`, `bpftrace`, BCC, libbpf, CO-RE (`vmlinux.h`, BTF) pour la portabilité entre noyaux.
- Coût : compiler et vérifier, taille des maps, fréquence des événements, risque de perte ; toujours tester en charge.
- Sécurité : un programme eBPF peut être une surface d'attaque ; restreindre le chargement, signer ou auditer, limiter les privilèges.

## Approfondir

Le vérificateur et la JIT influencent les performances et les fonctionnalités disponibles ; BTF et CO-RE simplifient la portabilité mais ne remplacent pas les tests sur les noyaux cibles. XDP s'exécute très tôt dans la réception, avant la pile réseau ; TC s'insère plus haut ; kprobes dépendent des symboles et peuvent casser après mise à jour. Les maps partagées et les ring buffers doivent être dimensionnés et surveillés (pertes, pression). En production, séparez l'observation du chemin critique, échantillonnez, agréguez dans le noyau et prévoyez un plan de désactivation.
