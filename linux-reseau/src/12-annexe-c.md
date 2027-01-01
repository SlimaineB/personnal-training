# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

Les sources primaires (documentation du noyau, manuels, RFC, publications des éditeurs) priment sur les tutoriels et articles de blog, souvent datés ou simplifiés. Vérifiez la version et la date de chaque source. - **Documentation du noyau Linux** (`kernel.org/doc/html/latest/`) : `admin-guide/`, `networking/`, `filesystems/`, `cgroup-v2.rst`, `mm/`, `trace/`, `bpf/`. En particulier `networking/nf_conntrack-sysctl.rst`, `networking/ip-sysctl.rst`, `networking/nftables.rst` et `admin-guide/cgroup-v2`.
- **Pages de manuel Linux** (`man7.org/linux/man-pages/`) : `ip(8)`, `ss(8)`, `ip-netns(8)`, `bridge(8)`, `tc(8)`, `nft(8)`, `iptables(8)`, `auditctl(8)`, `ausearch(8)`, `journalctl(1)`, `systemd.exec(5)`, `systemd.resource-control(5)`, `systemd.mount(5)`, `capabilities(7)`, `namespaces(7)`, `cgroups(7)`, `seccomp(2)`, `fsync(2)`, `write(2)`, `socket(7)`, `tcp(7)`, `proc(5)`.
- **LWN.net** et **Linux Weekly News** pour les changements noyau (cgroups, netfilter, io_uring, scheduling) ; toujours vérifier la version concernée.
- **nftables** : site `nftables.org`, wiki `wiki.nftables.org`, exemples de la distribution (`/usr/share/doc/nftables/examples/`), manuel `nft(8)`.
- **systemd** : manuels `systemd.exec`, `systemd.service`, `systemd-networkd`, `systemd-resolved`, `journald.conf`, `systemd-analyze` (`freedesktop.org/software/systemd/man/`).
- **auditd** : documentation `linux-audit.com` (projet), manuels `audit.rules(7)`, `augenrules(8)`, `aureport(8)`.

## Parcours du chapitre

- Noyau Linux et système
- Réseau et protocoles
- Stockage, systèmes de fichiers et I/O
- Sécurité, audit et réponse à incident
- Outils à connaître
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les sources primaires (documentation du noyau, manuels, RFC, publications des éditeurs) priment sur les tutoriels et articles de blog, souvent datés ou simplifiés. Vérifiez la version et la date de chaque source.

## Noyau Linux et système

- **Documentation du noyau Linux** (`kernel.org/doc/html/latest/`) : `admin-guide/`, `networking/`, `filesystems/`, `cgroup-v2.rst`, `mm/`, `trace/`, `bpf/`. En particulier `networking/nf_conntrack-sysctl.rst`, `networking/ip-sysctl.rst`, `networking/nftables.rst` et `admin-guide/cgroup-v2`.
- **Pages de manuel Linux** (`man7.org/linux/man-pages/`) : `ip(8)`, `ss(8)`, `ip-netns(8)`, `bridge(8)`, `tc(8)`, `nft(8)`, `iptables(8)`, `auditctl(8)`, `ausearch(8)`, `journalctl(1)`, `systemd.exec(5)`, `systemd.resource-control(5)`, `systemd.mount(5)`, `capabilities(7)`, `namespaces(7)`, `cgroups(7)`, `seccomp(2)`, `fsync(2)`, `write(2)`, `socket(7)`, `tcp(7)`, `proc(5)`.
- **LWN.net** et **Linux Weekly News** pour les changements noyau (cgroups, netfilter, io_uring, scheduling) ; toujours vérifier la version concernée.
- **nftables** : site `nftables.org`, wiki `wiki.nftables.org`, exemples de la distribution (`/usr/share/doc/nftables/examples/`), manuel `nft(8)`.
- **systemd** : manuels `systemd.exec`, `systemd.service`, `systemd-networkd`, `systemd-resolved`, `journald.conf`, `systemd-analyze` (`freedesktop.org/software/systemd/man/`).
- **auditd** : documentation `linux-audit.com` (projet), manuels `audit.rules(7)`, `augenrules(8)`, `aureport(8)`.

## Réseau et protocoles

- **RFC éditeur** (`rfc-editor.org`) : RFC 791 (IPv4), RFC 8200 (IPv6), RFC 826 (ARP), RFC 4861 (NDP), RFC 9293 (TCP, 2022), RFC 768 (UDP), RFC 1034/1035 (DNS), RFC 6891 (EDNS0), RFC 8446 (TLS 1.3), RFC 9110/9111/9112/9113/9114 (HTTP/1.1, HTTP/2, HTTP/3), RFC 9000/9001/9002 (QUIC), RFC 7230 (HTTP/1.1 historique).
- **W. Richard Stevens**, *TCP/IP Illustrated, Volume 1* (2e éd.) : référence sur la pile TCP/IP, à compléter par les RFC récentes (TCP 2022, QUIC).
- **Brendan Gregg**, *Systems Performance* (2e éd., 2020) et *BPF Performance Tools* (2019) : méthodologie, `perf`, `bpftrace`, systèmes d'exploitation et réseaux.
- **Documentation des outils** : `tcpdump.org` et manuel `pcap-filter(7)` ; `wireshark.org` et `tshark(1)` ; `mtr`, `tracepath`, `socat`, `fio`, `iperf3` ; documentation de `ethtool(8)` et du driver de votre NIC (compteurs `ethtool -S`).
- **Kubernetes Networking / CNI** : documentation Kubernetes (Services, NetworkPolicy, DNS pour Services et Pods), spécification CNI (`containernetworking/cni`), Cilium/Calico selon le déploiement ; utile pour relier Linux réseau aux conteneurs.
- **TLS/PKI** : documentation OpenSSL (`openssl s_client`, `openssl x509`, `openssl verify`), **Mozilla SSL Configuration Generator**, recommandations ANSSI/NIST sur TLS et la gestion des certificats ; RFC 5280 (X.509) pour les noms et la validation.

## Stockage, systèmes de fichiers et I/O

- **Documentation noyau** : `admin-guide/mm/`, `filesystems/ext4/`, `filesystems/xfs/`, `filesystems/btrfs/`, `block/` ; `vm.dirty_*` dans `admin-guide/sysctl/vm.rst`.
- **Manuels** : `fstab(5)`, `mount(8)`, `findmnt(8)`, `lsblk(8)`, `blkid(8)`, `mkfs.ext4(8)`, `tune2fs(8)`, `xfs_repair(8)`, `fio(1)`, `iostat(1)`, `vmstat(8)`, `iotop(8)`.
- **XFS.org**, **ext4 wiki** et **OpenZFS/Btrfs documentation** pour les spécificités de réparation, snapshots, quotas et checksums.

## Sécurité, audit et réponse à incident

- **NIST** : SP 800-61 (réponse à incident), SP 800-123 (sécurité des serveurs), SP 800-190 (conteneurs), SP 800-53 (contrôles), SP 800-207 (zéro confiance) ; **NIST Cybersecurity Framework**.
- **ANSSI** : guides d'hygiène informatique, recommandations Linux, journalisation, durcissement et crise cyber ; **CIS Benchmarks** pour Linux et Kubernetes (vérifier la version et les écarts assumés).
- **OWASP** : Top 10, ASVS, Cheat Sheet Series (TLS, logging, secrets, authentification) ; utile pour les applications exposées derrière le bastion.
- **MITRE ATT\&CK** (persistance, exécution, découverte, mouvement latéral) et **CISA/NSA Kubernetes Hardening Guide** pour structurer les contrôles et détections.
- **Ross Anderson**, *Security Engineering* (3e éd.) : modèles de menace, conception, sécurité des systèmes ; **Bruce Schneier**, *Secrets and Lies* (culture, à compléter par les recommandations récentes).
- **SRE** : *Site Reliability Engineering* et *The Site Reliability Workbook* (Google) pour SLI/SLO, alerting, postmortem sans blâme et gestion de crise.

## Outils à connaître

- **Système** : `systemd`, `journalctl`, `systemd-analyze`, `auditd`/`ausearch`/`aureport`, `strace`, `ltrace`, `lsof`, `ps`, `top`, `htop`, `procps`, `util-linux` (`lsblk`, `findmnt`, `nsenter`, `unshare`), `iproute2` (`ip`, `ss`, `bridge`, `tc`, `nstat`), `nftables`.
- **Réseau** : `tcpdump`, `tshark`/Wireshark, `mtr`, `tracepath`, `socat`, `curl`, `openssl`, `dig`/`kdig`, `nc`, `iperf3`, `ethtool`, `conntrack`, `dropwatch`, `perf`, `bpftrace`.
- **Stockage/I/O** : `fio`, `iostat`, `vmstat`, `iotop`, `smartctl`, `df`, `du`, `fsck`/`xfs_repair`, `blkid`, `lsblk`.
- **Conteneurs/CI** : `containerd`/`crictl`, `runc`, `docker`/`podman`, `kubectl`, `kind`/`k3s` pour les labs ; outils de scan d'images et de configuration selon la chaîne d'outils de l'organisation.

> **Conseil de lecture** : pour chaque outil, lisez la documentation de la version installée (`--help`, changelog) et testez sur une VM jetable avant d'appliquer en production. Les commandes et options évoluent plus vite que les principes.
<!-- DETAIL:FIN -->
