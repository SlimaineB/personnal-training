# Module 4 — Kernel bypass et frameworks

> **Objectifs**
>
> - Comprendre les coûts du chemin kernel et les modèles de contournement : polling, AF_XDP, DPDK, RDMA, Onload, io_uring.
> - Choisir un framework selon la latence, le débit, la sécurité, l'observabilité et les compétences de l'équipe.
> - Dimensionner les cœurs, la mémoire hugepages et les queues d'un chemin poll-mode.
> - Réaliser le TP 4 : comparer la capacité de plusieurs profils kernel/bypass.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 3, Linux bas niveau · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

Le **kernel bypass** consiste à faire traiter les paquets par une application ou un pilote en espace utilisateur, sans traverser la pile réseau du kernel. On supprime des interruptions, des copies et des changements de contexte, mais on perd les services du kernel : routage, pare-feu, TCP, socket API, outils de diagnostic et isolation. C'est un choix d'architecture, pas un réglage. Un bypass mal isolé peut aussi contourner des politiques de sécurité et rendre l'observabilité difficile.

Les grandes familles :

- **AF_XDP** : socket kernel récent qui expose des rings de paquets à l'utilisateur avec un pilote compatible ; bon compromis entre performance et intégration kernel, mais support matériel/pilote à vérifier.
- **DPDK** : ensemble de pilotes poll-mode en espace utilisateur, très performant, avec gestion mémoire, hugepages, VFIO et outils propres ; l'application gère tout le cycle de vie.
- **RDMA/RoCE** : accès mémoire direct entre machines, faible latence et faible CPU, mais configuration réseau (PFC/ECN), sécurité et complexité opérationnelle.
- **Onload/Solarflare** : accélération TCP avec API socket, souvent transparente ; dépend du matériel et de la licence.
- **io_uring** : file de soumission/complétion asynchrone pour les I/O ; utile pour le disque et certains chemins réseau, mais ce n'est pas un bypass de la pile TCP.
- **eBPF/XDP** : traitement programmable très tôt dans le chemin, filtrage et redirection ; excellent pour la politique et l'observabilité, mais pas pour remplacer une application TCP complète.
- **VFIO** : accès direct au périphérique depuis l'utilisateur, avec IOMMU ; puissant et dangereux sans isolation.

Le **poll-mode** dédie un ou plusieurs cœurs à la vérification continue des descripteurs. Il supprime la latence de réveil mais consomme du CPU même sans trafic. Le nombre de cœurs, la fréquence, les cycles par paquet et la taille des batches déterminent la capacité. Les **hugepages** réduisent les défauts de page et la pression TLB ; réservez-les au démarrage et vérifiez la NUMA. Le **CPU isolation** (`isolcpus`, `nohz_full`, `rcu_nocbs`) évite que l'ordonnanceur ou les interruptions perturbent le polling.

Les compromis à documenter : performance mesurée, complexité de build et de déploiement, support des pilotes/firmwares, observabilité (compteurs, captures), sécurité (IOMMU, capabilities, root), compétences, coût matériel et capacité de rollback. Un bypass qui gagne 20 µs mais empêche de diagnostiquer une panne ou de patcher un pilote n'est pas un bon investissement.

## 4.1 Capacité et dimensionnement

Pour estimer la capacité d'un cœur poll-mode : `capacité_pps ≈ fréquence_Hz / cycles_par_paquet`. Si un cœur à 3,2 GHz traite un paquet en 180 cycles, sa capacité théorique est d'environ 17,8 Mpps. Les cycles réels incluent le parsing, les accès mémoire, les batches et les pauses ; mesurez avec le trafic réel. La capacité totale est la somme des cœurs dédiés, moins la marge pour les rafales, les tâches de contrôle et les pics.

Le **budget de cœurs** doit inclure : cœurs de polling, cœurs applicatifs, cœurs pour l'administration et l'observabilité, et un ou deux cœurs de réserve pour le basculement. Ne saturez pas tous les cœurs : un incident sur un cœur ne doit pas supprimer la capacité de diagnostic. Vérifiez aussi les limites PCIe, la bande passante mémoire et les accès NUMA ; un CPU rapide peut être bloqué par la mémoire.

## 4.2 TP 4 — Comparer des profils de capacité

**Objectif** : calculer la capacité et le nombre de cœurs nécessaires pour un trafic cible selon trois profils.

```python
from __future__ import annotations

import math


target_pps = 14_000_000
freq_hz = 3_200_000_000
available_cores = 8
profiles = {
    "kernel": 1_200,
    "af_xdp": 350,
    "dpdk": 180,
}
for name, cycles_per_packet in profiles.items():
    capacity_per_core = freq_hz / cycles_per_packet
    total_capacity = capacity_per_core * available_cores
    cores_needed = math.ceil(target_pps / capacity_per_core)
    utilization = target_pps / total_capacity
    print(
        f"{name}: pps_par_coeur={capacity_per_core / 1_000_000:.2f}M "
        f"coeurs_necessaires={cores_needed} utilisation={utilization:.1%}"
    )
```

**Travail demandé** :

1. Pourquoi les cycles par paquet du profil kernel sont-ils beaucoup plus élevés ? Citez trois coûts supprimés par le bypass.
2. Le trafic cible est 14 Mpps et le profil DPDK utilise 180 cycles. Combien de cœurs faut-il, et quelle marge gardez-vous ?
3. Ajoutez un profil `af_xdp` avec 350 cycles et un batch de 32 paquets. Comment le batch influence-t-il la latence et la capacité ?
4. Quels risques de sécurité crée le VFIO, et quelles protections conservez-vous ?
5. Pourquoi un benchmark DPDK en laboratoire peut-il ne pas se reproduire en production ? Listez trois différences.

**Résultat attendu** : `kernel: pps_par_coeur=2.67M coeurs_necessaires=6 utilisation=65.6%`, `af_xdp: pps_par_coeur=9.14M coeurs_necessaires=2 utilisation=19.1%`, `dpdk: pps_par_coeur=17.78M coeurs_necessaires=1 utilisation=9.8%`. Ces chiffres sont théoriques ; la capacité réelle dépend du paquet, du batch, de la mémoire et de la NIC.

### Dépannage

- **Capacité théorique non atteinte** : vérifiez la taille des batches, les accès NUMA, les hugepages et les limites PCIe.
- **Latence qui augmente avec le batch** : le batch améliore le débit mais retarde le premier paquet ; mesurez le p99, pas seulement le pps.
- **Bypass impossible à observer** : prévoyez des compteurs, des captures et un chemin de contrôle avant de le déployer.

## 4.3 Quiz

1. Quels services du kernel perd-on avec un bypass complet ?
2. Quelle différence entre AF_XDP, DPDK et RDMA ?
3. Pourquoi le poll-mode consomme-t-il du CPU même sans trafic ?
4. Quel est le rôle des hugepages et de l'isolation CPU ?
5. Quels critères non fonctionnels doivent accompagner le choix d'un framework ?

> **À retenir**
> Le kernel bypass supprime des coûts mais déplace la complexité vers l'application et l'exploitation. Choisissez-le avec un **budget de latence**, une **capacité mesurée**, une **isolation** et un plan d'observabilité, pas par mode.
