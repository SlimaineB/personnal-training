# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

**Identités et accès** - [ ] Comptes nominatifs, pas de compte générique partagé ; comptes de service sans shell ni mot de passe (`nologin`), UID dédiés.
- [ ] SSH : `PermitRootLogin no`, `PasswordAuthentication no` si clés seulement, groupe d'accès restreint (`AllowUsers`/`AllowGroups`), `MaxAuthTries`, bannière ou logs d'accès, `AuthorizedKeysFile` protégé.
- [ ] MFA ou bastion pour les accès administrateur exposés ; clés avec passphrase ; révocation des départs et rotation.
- [ ] `sudoers` : règles par commande et par rôle (`visudo`, fichiers dans `/etc/sudoers.d`), pas de `NOPASSWD: ALL` large, `Defaults use_pty`, journalisation des commandes.

## Parcours du chapitre

- B.1 Durcissement d'un serveur Linux
- B.2 Réseau, routage et nftables
- B.3 Diagnostic d'incident réseau
- B.4 Modèle de rapport d'audit ou d'incident
- B.5 Runbook « service HTTP inaccessible »
- B.6 Checklist de TP (à joindre au rendu)
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## B.1 Durcissement d'un serveur Linux

**Identités et accès**

- [ ] Comptes nominatifs, pas de compte générique partagé ; comptes de service sans shell ni mot de passe (`nologin`), UID dédiés.
- [ ] SSH : `PermitRootLogin no`, `PasswordAuthentication no` si clés seulement, groupe d'accès restreint (`AllowUsers`/`AllowGroups`), `MaxAuthTries`, bannière ou logs d'accès, `AuthorizedKeysFile` protégé.
- [ ] MFA ou bastion pour les accès administrateur exposés ; clés avec passphrase ; révocation des départs et rotation.
- [ ] `sudoers` : règles par commande et par rôle (`visudo`, fichiers dans `/etc/sudoers.d`), pas de `NOPASSWD: ALL` large, `Defaults use_pty`, journalisation des commandes.

**Moindre privilège et isolation**

- [ ] Services non root si possible, utilisateur système dédié par service, `User=`/`Group=` dans l'unité systemd.
- [ ] Capabilities explicites (`AmbientCapabilities`, `CapabilityBoundingSet`) pour les seuls besoin (ex. `CAP_NET_BIND_SERVICE`, `CAP_NET_RAW`), jamais root complet par défaut.
- [ ] Durcissement systemd : `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `PrivateTmp=yes`, `ProtectKernelTunables=yes`, `ProtectControlGroups=yes`, `RestrictAddressFamilies=`, `RestrictNamespaces=yes`, `LockPersonality=yes`, `MemoryDenyWriteExecute=yes`, `SystemCallFilter=@system-service`.
- [ ] `ReadWritePaths=` limité aux états nécessaires ; répertoires de données en `0750`/`0700`.
- [ ] LSM en mode enforcing (SELinux `getenforce`/`sestatus`, AppArmor `aa-status`) ; pas de désactivation pour « faire passer » un service.
- [ ] Fichiers SUID inventoriés (`find / -perm -4000 2>/dev/null`), capabilities (`getcap -r / 2>/dev/null`), crontabs et timers revus.

**Mise à jour et surface**

- [ ] Paquets minimaux, services inutiles désactivés, ports en écoute inventoriés (`ss -lntup`).
- [ ] Mises à jour de sécurité planifiées, redémarrages/correctifs noyau suivis, versions de bibliothèques TLS et de pare-feu documentées.
- [ ] Pare-feu local à politique `drop` avec flux `new` explicitement autorisés (`nftables`), règle `established,related` et compteurs.
- [ ] Journal persistant (`Storage=persistent`) avec rétention bornée ; `auditd` pour l'identité, les privilèges et les persistance ; export distant si critique.
- [ ] Sauvegardes testées par restauration ; secrets hors code et journaux ; gestion des clés et certificats avec rappel d'expiration.

## B.2 Réseau, routage et nftables

- [ ] Interfaces nommées et documentées (`ip -br link`), adresses et MTU cohérentes de bout en bout (tunnels, VLAN, overlay).
- [ ] Routes par défaut et routes spécifiques vérifiées avec `ip route get` ; forwarding activé uniquement sur les routeurs (`net.ipv4.ip_forward`).
- [ ] `rp_filter` adapté (strict si routage symétrique, lâche si multi-homing) ; `conntrack` dimensionné et surveillé.
- [ ] Pas de `flush ruleset` en production ; tables dédiées (`table inet <service>`), application atomique `nft -f`, sauvegarde du ruleset avant modification (`nft list ruleset > fichier`).
- [ ] Politique `drop` sur `input` et `forward` ; `iifname "lo" accept` ; `ct state established,related accept` ; `ct state invalid drop` ; règles `new` explicites par service et source.
- [ ] NAT : `masquerade` en `postrouting` avec `oifname` précis ; DNAT en `prerouting` ; retour routé ; hairpin documenté.
- [ ] Logs de drop avec `limit rate` ; compteurs sur les règles critiques ; surveillance des `ListenOverflows`/`SYN` et de la table conntrack.
- [ ] Tests après modification : connectivité autorisée, port non autorisé bloqué, NAT vérifié côté serveur, `nft list ruleset` relu, retour arrière prêt.

## B.3 Diagnostic d'incident réseau

**Avant de toucher**

- [ ] Heure précise, fuseau, changement récent (déploiement, certificat, DNS, règle nft, route, montée de version) notés.
- [ ] Périmètre : un client, un site, un service ou tout ? IPv4 et IPv6 concernés ? Depuis quand ?
- [ ] État initial capturé : `ip -br addr`, `ip route get <dst>`, `ss -lntup`, `nft list ruleset`, `journalctl -p err --since`, `ip -s link`.

**Par couche**

- [ ] **Nom** : `getent ahosts <nom>`, `dig <nom>`, `/etc/resolv.conf` du processus, cache/TTL, `ndots`/suffixe de recherche.
- [ ] **Route** : `ip route get <ip>`, source choisie, interface, passerelle ; forwarding si transit ; MTU.
- [ ] **L2** : `ip neigh`, `bridge fdb`, VLAN, état `UP`/`LOWER_UP` des deux extrémités `veth`/lien.
- [ ] **Filtrage/NAT** : `nft list ruleset`, compteurs des règles, `conntrack -L` ciblé, `rp_filter`, asymétrie ; port `drop` vs `reject`/`RST`.
- [ ] **Transport** : `ss -tanp`, `ss -tinp`, `Recv-Q`/`Send-Q`, `SYN-SENT`/`SYN-RECV`/`CLOSE-WAIT`/`TIME_WAIT`, retransmissions, backlog.
- [ ] **TLS/HTTP** : `openssl s_client -servername ...`, SAN/date/chaîne, ALPN, `curl -v -w` (DNS/TCP/TLS/TTFB/total), logs du proxy et du backend.
- [ ] **Application** : logs corrélés, timeouts, pool de connexions, saturation CPU/mémoire, erreurs de lecture/écriture, files applicatives.
- [ ] **Capture** : `timeout` + `tcpdump -nn -s 96 -w` avec filtre précis, analyse des `SYN`, `RST`, retransmissions, ICMP ; supprimer la capture après usage.

## B.4 Modèle de rapport d'audit ou d'incident

| Champ | Contenu attendu |
|---|---|
| **ID / titre** | `INC-2026-001` : « 504 intermittents sur api.exemple.local » ; titre factuel, sans conclusion hâtive. |
| **Sévérité / statut** | Critique/élevée/moyenne/faible ; ouvert, contenu, éradiqué, rétabli, clôturé. |
| **Dates** | Début, détection, confinement, rétablissement, clôture (avec fuseau). |
| **Périmètre** | Services, machines, réseaux, utilisateurs, données touchés ; ce qui n'est **pas** touché. |
| **Impact** | Disponibilité, latence, intégrité, confidentialité, conformité ; symptôme vu par l'utilisateur. |
| **Chronologie** | Heure, acteur, action, commande, résultat, source de vérité (journal, capture, métrique). |
| **Hypothèses / preuves** | Hypothèse testée, commande, sortie ou fichier horodaté ; ce qui a été éliminé et pourquoi. |
| **Cause racine** | Mécanisme technique (pas seulement « erreur humaine »), conditions favorisantes. |
| **Actions immédiates** | Confinement, préservation des preuves, contournement, communication. |
| **Remédiation** | Correctif, propriétaire, échéance, test de non-régression, risque de retour arrière. |
| **Prévention** | Détection, alerte, runbook, formation, revue d'architecture, exercice. |
| **Annexes** | Empreintes SHA-256 des preuves, extraits de logs sans secrets, captures expurgées. |

## B.5 Runbook « service HTTP inaccessible »

1. **Qualifier** : `curl -v --max-time 5 https://service/health` depuis un client ; noter le code/erreur et l'heure. Vérifier si d'autres clients sont touchés.
2. **DNS** : `getent ahosts service`, `dig service` (serveur local et public), TTL, réponse NXDOMAIN/SERVFAIL/timeout.
3. **TCP** : `nc -vz -w 3 <ip> 443` ou `ss` côté serveur ; `RST` = port fermé/rejet, timeout = route/filtre/MTU.
4. **TLS** : `openssl s_client -connect <ip>:443 -servername service -alpn h2 </dev/null` ; vérifier code 0, dates, SAN, chaîne.
5. **Proxy/backend** : logs du proxy (`upstream timed out`, `502`, `504`), `ss -tn` vers l'upstream, santé du backend, saturation CPU/mémoire/pool.
6. **Réseau local serveur** : `ip -br link`, `ip -s link`, `ip route get <client>`, `nft list ruleset`, compteurs de `drop`, `conntrack -S`, MTU.
7. **Capture ciblée** : si nécessaire, `timeout 15 tcpdump -nn -s 96 -w /tmp/inc.pcap 'host <ip> and tcp port 443'`, puis analyse et suppression.
8. **Décision** : si un changement récent est identifié, revenir à l'état précédent (certificat, règle, route, version) plutôt que d'empiler les correctifs ; journaliser l'heure et la commande.
9. **Clôture** : confirmer le rétablissement par plusieurs clients et 5 minutes de métriques ; rédiger le rapport et les actions de prévention.

## B.6 Checklist de TP (à joindre au rendu)

- [ ] Objectif, environnement (VM/namespaces, versions noyau/distribution), heure et périmètre.
- [ ] Commandes exécutées et sorties significatives (pas de copié-collé illisible de centaines de lignes).
- [ ] Preuve du fonctionnement attendu et du cas d'échec contrôlé.
- [ ] Nettoyage effectué (`ip netns del`, `nft delete table`, `umount`, suppression des fichiers temporaires), état initial restauré.
- [ ] Risques identifiés et ce qui aurait été différent en production.
- [ ] Trois enseignements ou erreurs rencontrées, avec la commande qui a permis de trancher.
<!-- DETAIL:FIN -->
