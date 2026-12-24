# Module 10 — Audit, observabilité et réponse à incident

> **Objectifs**
>
> - Collecter des preuves reproductibles sans détruire l'état (journald, auditd, `/proc`, réseau, fichiers).
> - Construire une chronologie d'incident à partir de logs, métriques, processus, sockets et règles.
> - Distinguer confinement, éradication, rétablissement et postmortem.
> - Mettre en place une hygiène d'audit durable : journal persistant, rétention, alertes, changements tracés.

**Durée** : 4 h · **Prérequis** : modules 1 à 9 · **TP associé** : TP 6.

## 10.0 Comprendre les concepts

**Auditer** consiste à enregistrer des événements de sécurité de façon fiable et exploitable ; **observer** consiste à mesurer l'état du système ; **répondre à un incident** consiste à détecter, qualifier, contenir, éradiquer, récupérer et apprendre. Les trois se complètent : `auditd` peut tracer les appels système et les accès aux fichiers, `journald` collecte les journaux, les métriques montrent les anomalies, et les journaux réseau/application donnent le contexte. Il faut savoir quel événement est enregistré, où, avec quel horodatage et quelle rétention.

Une piste d'audit utile est **intègre** : les journaux sont exportés hors de la machine compromise, protégés en écriture, horodatés et corrélés par un identifiant de requête ou de session. `auditd` a un coût et peut manquer des événements si les règles sont trop larges ; il faut cibler les fichiers sensibles, les exécutions, les changements de privilèges et les appels réseau pertinents. Une alerte sans procédure est du bruit : chaque règle doit avoir un propriétaire, un seuil et une action.

Un incident suit un cycle : préparation, détection, confinement, collecte de preuves, éradication, restauration, postmortem. Les preuves doivent être collectées avant de redémarrer ou de nettoyer (mémoire, disque, processus, connexions, journaux), avec une chaîne de conservation. Le postmortem sans blâme identifie les causes systémiques et les actions correctives, pas seulement le coupable. Le module entraîne à un exercice complet : détecter une compromission simulée, préserver les preuves, contenir et rédiger un rapport exploitable.

## 10.1 Que collecter et dans quel ordre

En réponse à incident, l'ordre de volatilité guide la collecte : registres CPU, mémoire, état réseau, processus, fichiers temporaires, disque, logs, sauvegardes. Un redémarrage ou un `kill -9` prématuré détruit des preuves ; un `nft flush ruleset` peut rouvrir une porte ou effacer des compteurs. **Isolez d'abord** (réseau, compte, conteneur), **capturez ensuite** ce qui risque de disparaître, puis **analysez**.

Les sources Linux les plus utiles :

- `journalctl` : journaux systemd, services, noyau (`-k`), avec filtre unité, priorité, période, PID ;
- `/var/log/` : logs applicatifs, `auth.log`/`secure`, `audit/audit.log`, rotation `logrotate` ;
- `auditd` : syscalls, écritures de fichiers, `execve`, changements d'identité ;
- `/proc/<pid>/` : `cmdline`, `exe`, `cwd`, `environ`, `fd`, `maps`, `status`, `cgroup` ;
- `ss`, `ip`, `nft`, `lsof` : sockets, adresses, règles, fichiers ouverts ;
- `systemd` : unités, timers, cgroups, `systemctl status`, `systemd-cgls` ;
- métriques : Prometheus/node_exporter, `sar`, `iostat`, latence applicative.

```bash
journalctl -b -p err --no-pager | tail -50
journalctl -u ssh --since '2026-12-24 08:00' --no-pager
journalctl _PID=1234 -o json-pretty | head -40
journalctl --disk-usage
ls -l /var/log/journal 2>/dev/null || echo "journal volatile"
```

Par défaut, le journal peut être **volatile** (RAM) et disparaître au reboot. Pour un serveur, activez la persistance dans `/etc/systemd/journald.conf` (`Storage=persistent`) et bornez `SystemMaxUse`/`MaxRetentionSec`. Le journal n'est pas infalsifiable : un attaquant root peut le modifier ; pour un audit sérieux, exportez en continu vers un collecteur distant et activez `auditd`.

## 10.2 Auditd et durcissement vérifiable

`auditd` applique des règles noyau qui tracent des événements `execve`, des accès fichiers et des changements d'attributs. Les règles sont chargées par `augenrules` depuis `/etc/audit/rules.d/*.rules` ou à chaud avec `auditctl`. Un jeu minimal trace l'identité, `sudoers`, les clés SSH et les binaires privilégiés :

```text
-w /etc/passwd -p wa -k identity
-w /etc/shadow -p wa -k identity
-w /etc/sudoers -p wa -k privilege
-w /etc/sudoers.d/ -p wa -k privilege
-w /root/.ssh/authorized_keys -p wa -k sshkeys
-a always,exit -F arch=b64 -S execve -F euid=0 -k root_exec
```

```bash
sudo auditctl -s
sudo auditctl -l | head
sudo ausearch -k identity --start today | tail -40
sudo aureport --auth --summary
```

**Surveillez le volume** : `execve` sur tous les processus génère beaucoup d'événements ; ciblez `euid=0`, des chemins sensibles ou des règles `-F key`. `auditd` peut perdre des événements si le buffer est saturé (`-b`, `-f 1`/`2`) ; testez la charge. Les LSM (SELinux/AppArmor) et `auditd` sont complémentaires : l'un contrôle, l'autre trace. Vérifiez aussi `getcap -r /`, les fichiers SUID (`find / -perm -4000`), les tâches cron, les timers systemd et les clés `authorized_keys` : ce sont les persistances classiques.

## 10.3 Observabilité et réponse à incident

Une bonne alerte est **actionnable**, liée à un service et à un symptôme utilisateur : taux d'erreur HTTP, latence p95, saturation mémoire/CPU, disque plein, échec de certificat, perte de paquets, redémarrages de service. Les métriques système seules ne suffisent pas ; corrélez avec les logs et les traces. Définissez des **SLI/SLO** simples (disponibilité, latence, taux d'erreur) et des budgets d'erreur ; une alerte qui ne déclenche jamais d'action est du bruit.

Les étapes d'une réponse :

1. **Détecter et qualifier** : impact, périmètre, début, gravité, services touchés.
2. **Contenir** : isoler la machine ou le compte (règles réseau, suspension, snapshot), sans détruire les preuves ; préserver les logs avant rotation.
3. **Analyser** : chronologie, processus, sockets, fichiers modifiés, comptes, règles pare-feu, journaux d'authentification, artefact initial.
4. **Éradiquer** : corriger la cause (mise à jour, clé révoquée, image reconstruite), supprimer la persistance.
5. **Rétablir** : redéployer depuis une source saine, vérifier, surveiller de près.
6. **Apprendre** : postmortem sans blâme, actions datées et responsables, mise à jour des runbooks et des règles de détection.

Pour la collecte de preuves, horodatez et calculez l’empreinte des fichiers exportés (`sha256sum`), notez l'heure système et le fuseau, copiez les journaux avant qu'ils ne tournent (`logrotate`), et conservez la chaîne de custody. Ne publiez pas de secrets ou de données personnelles dans le rapport ; minimisez.

## 10.4 TP 6 — Audit Linux/réseau et incident simulé

**Objectif** : réaliser un audit de base, simuler un service suspect, collecter des preuves, contenir puis nettoyer.

1. **Photographie de l'état initial** dans un fichier :

```bash
umask 077
OUT="/tmp/audit-$(date +%Y%m%d-%H%M%S).txt"
{
  date --iso-8601=seconds
  uname -a
  id
  systemctl --failed --no-pager
  ss -lntup
  ps -eo pid,user,lstart,cmd --sort=start_time | tail -30
  sudo nft list ruleset 2>/dev/null || true
  sudo ip -s link
  last -a | head -15
  getcap -r / 2>/dev/null | head -30
  sudo find /etc/cron.d /etc/cron.daily /etc/systemd/system -maxdepth 2 -type f -newermt '-7 days' 2>/dev/null
} >"$OUT"
echo "Rapport initial : $OUT"
```

2. **Simulez un service suspect** avec une unité transitoire (aucun fichier persistant) :

```bash
sudo systemd-run --unit=lab-listener --description="TP incident listener" \
  --property=MemoryMax=64M /usr/bin/python3 -m http.server 4444 --bind 127.0.0.1
sudo systemctl status lab-listener --no-pager
sudo ss -ltnp 'sport = :4444'
curl -sS -o /dev/null -w 'http=%{http_code}\n' http://127.0.0.1:4444/
```

3. **Collectez les preuves** sans arrêter le service :

```bash
PID=$(systemctl show -p MainPID --value lab-listener)
echo "PID=$PID"
tr '\0' ' ' <"/proc/$PID/cmdline"; echo
sudo readlink -f "/proc/$PID/exe" "/proc/$PID/cwd"
sudo ls -l "/proc/$PID/fd" | head
sudo cat "/proc/$PID/cgroup"
sudo systemctl show lab-listener -p MainPID -p ControlGroup -p ExecMainStartTimestamp -p FragmentPath
journalctl _PID="$PID" --no-pager | tail -20
journalctl -u lab-listener --no-pager | tail -20
```

4. **Confinez le port** avec une table `nftables` dédiée, sans toucher au ruleset existant :

```bash
sudo nft 'add table inet lab_incident'
sudo nft 'add chain inet lab_incident input { type filter hook input priority -10; policy accept; }'
sudo nft 'add rule inet lab_incident input tcp dport 4444 drop'
sudo nft list table inet lab_incident
curl -sS --max-time 2 -o /dev/null http://127.0.0.1:4444/ || echo "port contenu"
```

5. **Auditez avec auditd si disponible**, sur un fichier de test :

```bash
command -v auditctl >/dev/null || echo "auditd absent"
sudo auditctl -w /tmp/audit-lab -p wa -k lab 2>/dev/null || true
echo test > /tmp/audit-lab
sudo ausearch -k lab --start recent 2>/dev/null | tail -20 || true
sudo auditctl -W /tmp/audit-lab -p wa -k lab 2>/dev/null || true
```

6. **Éradiquez et nettoyez** :

```bash
sudo systemctl stop lab-listener
sudo nft delete table inet lab_incident
rm -f /tmp/audit-lab
```

7. **Rédigez le rapport** : chronologie en UTC/heure locale, service suspect (sinon un service légitime de votre choix), preuves (commande + sortie), décision de confinement, impact, actions correctives, ce que vous auriez dû collecter plus tôt. Ajoutez une checklist de vérification post-incident : comptes, clés SSH, crontabs, timers, unités, paquets, ports, règles nft, certificats, images de conteneurs.

**Critères de réussite** : vous avez produit une chronologie avec preuves, contenu le port sans casser l'existant, supprimé uniquement ce que vous avez créé, et identifié au moins trois angles morts d'audit (journal volatile, absence de collecte distante, règles `auditd` manquantes, etc.).

## 10.5 Quiz

1. Pourquoi faut-il contenir avant de supprimer un processus suspect ?
2. Pourquoi `journalctl -b` ne suffit-il pas pour un audit après redémarrage ?
3. Quelle différence entre `auditd` et les LSM SELinux/AppArmor ?
4. Pourquoi calculer l'empreinte des preuves exportées et noter l'heure système ?
5. Pourquoi une alerte « CPU à 90 % » est-elle souvent moins utile qu'une alerte sur un SLO ?

<details>
<summary>Réponses</summary>

1. Parce qu'arrêter ou supprimer le processus détruit l'état mémoire, les fichiers ouverts, les connexions et parfois les preuves nécessaires pour comprendre la compromission et trouver la persistance ; on isole d'abord pour préserver l'état et limiter l'impact.
2. Parce que `-b` ne montre que le boot courant et que le journal peut être volatile (en RAM) sans persistance configurée ; un redémarrage efface les entrées. Il faut activer `Storage=persistent` et/ou exporter les journaux vers un collecteur distant.
3. `auditd` observe et enregistre des événements pour l'audit ; SELinux/AppArmor appliquent une politique de contrôle d'accès obligatoire qui peut bloquer ou restreindre les actions. Ils peuvent se compléter mais ne remplacent pas l'autre.
4. Pour prouver l'intégrité et l'absence de modification des preuves, et pour établir une chronologie cohérente (fuseau, décalage d'horloge, corrélation entre machines). Sans hash ni horodatage fiable, une preuve est contestable.
5. Parce qu'un CPU élevé peut être normal ou sans impact utilisateur ; un SLO mesure l'effet réel (latence, taux d'erreur, disponibilité) et oriente l'action. Le CPU est un symptôme à corréler, pas une finalité.

</details>

> **À retenir**
>
> - **Préservez avant de supprimer** : ordre de volatilité, confinement réseau, copie et hash des journaux.
> - **Auditez ce qui compte** : identité, privilèges, persistance, réseau ; activez le journal persistant et exportez hors machine.
> - **Un incident se termine par un postmortem** : chronologie, causes, actions datées, mise à jour des détections et des runbooks.
