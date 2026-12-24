# Annexe C — Bibliographie et sources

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
