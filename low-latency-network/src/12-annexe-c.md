# Annexe C : Bibliographie et sources

<!-- ESSENTIEL:DEBUT -->
## En bref

- Documentation du noyau Linux, section networking : `https://docs.kernel.org/networking/`.
- AF_XDP : `https://docs.kernel.org/networking/af_xdp.html`.
- DPDK, documentation et guides : `https://doc.dpdk.org/`.
- `linuxptp` et PTP : `https://linuxptp.sourceforge.net/`.
- eBPF et XDP : `https://docs.ebpf.io/` et `https://www.iovisor.org/technology/xdp`.
- `ethtool`, `iproute2`, `perf` : pages de manuel et documentation des projets.
- FIX Trading Community : `https://www.fixtrading.org/`.
- IEEE 1588 (PTP) : norme et documentation IEEE.
- Prometheus et OpenTelemetry : `https://prometheus.io/docs/` et `https://opentelemetry.io/docs/`.
- Cloudflare, « The quantum of latency » et articles sur la queue ; Netflix Tech Blog sur la tail latency.
- *Linux Network Performance Ultimate Guide* : `https://ntk148v.github.io/posts/linux-network-performance-ultimate-guide/` (synthèse des paramètres réseau Linux, reprise de `https://github.com/leandromoreira/linux-network-performance-parameters/`).
- PackageCloud, « Monitoring and Tuning the Linux Networking Stack: Receiving/Sending Data ».
- Cloudflare, « How to achieve low latency with 10Gbps Ethernet » et « How to receive a million packets per second ». - Brendan Gregg, *Systems Performance: Enterprise and the Cloud*, 2e édition.
- Brendan Gregg, *BPF Performance Tools*.
- W. Richard Stevens, *UNIX Network Programming, Volume 1*.
- Andrew S. Tanenbaum et David J. Wetherall, *Computer Networks*.
- Raj Jain, *The Art of Computer Systems Performance Analysis*.
- Gil Tene, travaux et conférences sur la mesure de latence et la coordinated omission.
- Martin Thompson, articles sur la faible latence et les files concurrentes.

## Parcours du chapitre

- Documents techniques
- Livres
- Outils à installer dans un laboratoire
- Pour aller plus loin
- Normes, RFC et référentiels
- Sources opérationnelles à consulter
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## Documents techniques

- Documentation du noyau Linux, section networking : `https://docs.kernel.org/networking/`.
- AF_XDP : `https://docs.kernel.org/networking/af_xdp.html`.
- DPDK, documentation et guides : `https://doc.dpdk.org/`.
- `linuxptp` et PTP : `https://linuxptp.sourceforge.net/`.
- eBPF et XDP : `https://docs.ebpf.io/` et `https://www.iovisor.org/technology/xdp`.
- `ethtool`, `iproute2`, `perf` : pages de manuel et documentation des projets.
- FIX Trading Community : `https://www.fixtrading.org/`.
- IEEE 1588 (PTP) : norme et documentation IEEE.
- Prometheus et OpenTelemetry : `https://prometheus.io/docs/` et `https://opentelemetry.io/docs/`.
- Cloudflare, « The quantum of latency » et articles sur la queue ; Netflix Tech Blog sur la tail latency.
- *Linux Network Performance Ultimate Guide* : `https://ntk148v.github.io/posts/linux-network-performance-ultimate-guide/` (synthèse des paramètres réseau Linux, reprise de `https://github.com/leandromoreira/linux-network-performance-parameters/`).
- PackageCloud, « Monitoring and Tuning the Linux Networking Stack: Receiving/Sending Data ».
- Cloudflare, « How to achieve low latency with 10Gbps Ethernet » et « How to receive a million packets per second ».

## Livres

- Brendan Gregg, *Systems Performance: Enterprise and the Cloud*, 2e édition.
- Brendan Gregg, *BPF Performance Tools*.
- W. Richard Stevens, *UNIX Network Programming, Volume 1*.
- Andrew S. Tanenbaum et David J. Wetherall, *Computer Networks*.
- Raj Jain, *The Art of Computer Systems Performance Analysis*.
- Gil Tene, travaux et conférences sur la mesure de latence et la coordinated omission.
- Martin Thompson, articles sur la faible latence et les files concurrentes.

## Outils à installer dans un laboratoire

```bash
sudo apt install ethtool iproute2 tcpdump tshark linux-tools-common \
  linux-tools-generic bpftrace trace-cmd numactl hwloc linuxptp
```

Pour DPDK, AF_XDP et RDMA, suivez les guides officiels et vérifiez la compatibilité de la NIC, du firmware et du noyau. Ne testez jamais un bypass ou un changement de pilote sur une machine de production sans console et rollback.

## Pour aller plus loin

- Lire les compteurs et les traces avant d'optimiser.
- Reproduire les benchmarks avec le même matériel, le même noyau et la même charge.
- Étudier les post-mortems publics d'incidents réseau et de trading.
- Comparer les architectures kernel, AF_XDP, DPDK et RDMA sur un cas réel, avec un budget de latence et des critères de sécurité.

## Normes, RFC et référentiels

- IEEE 1588 (PTP), IEEE 802.1Q (VLAN, PFC/TSN selon amendements), IEEE 802.3 (Ethernet, pause, ECN).
- RFC 791/2460 (IP), RFC 768/9293 (UDP/TCP), RFC 2018 (SACK), RFC 3168 (ECN), RFC 8200 (IPv6).
- RFC 2328/4271 (OSPF/BGP), RFC 3376/4607/7761 (IGMPv3, SSM, PIM), RFC 5880 (BFD).
- FIX Trading Community : spécifications FIX, FIXT, sessions et règles de test.
- NIST SP 800-207 (zero trust), NIST SP 800-53/800-171 (contrôles), CIS Benchmarks Linux, OWASP ASVS pour les services exposés.
- Bonnes pratiques SBOM et supply chain : SP 800-218 (SSDF), SLSA, signatures d'artefacts et vérification au déploiement.

## Sources opérationnelles à consulter

- Post-mortems publics d'incidents réseau, cloud et places de marché : analyser la chronologie, la détection et les actions correctives, pas seulement la cause.
- Documentation des constructeurs NIC et switches pour les compteurs, le timestamping, les rings, le PFC/ECN et les limites de tables.
- Guides de benchmarking et de statistiques : intervalles de confiance, bootstrap, taille d'échantillon pour les queues de distribution.
- Référentiels internes : catalogue de services, fiches de décision, ADR, runbooks et registre des risques résiduels.
<!-- DETAIL:FIN -->
