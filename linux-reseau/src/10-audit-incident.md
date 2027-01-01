# Module 10 : Audit, observabilité et réponse à incident

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Auditer, observer et répondre à un incident sont trois activités complémentaires : l'audit trace les événements de sécurité, l'observabilité mesure l'état du système, et la réponse à incident organise la détection, le confinement, la préservation des preuves et le retour à la normale. Ce chapitre montre quoi collecter et dans quel ordre, comment configurer `auditd` sans noyer le système, comment construire des alertes actionnables et comment conduire une réponse qui reste exploitable après l'événement.

## 2. L'intuition

> **À retenir** : collectez d'abord ce qui disparaît au redémarrage, avec une horloge synchronisée et une chaîne de conservation. `auditd` doit être ciblé et exporté hors de la machine ; les SLO et alertes doivent être liés à un symptôme et à une action. Confinement, éradication et rétablissement sont des étapes distinctes : ne nettoyez jamais avant d'avoir préservé la preuve.

## 3. La construction mentale

![Carte du chapitre : Module 10 : Audit, observabilité et réponse à incident](assets/parcours/10-audit-incident.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **10.1 Que collecter, dans quel ordre et avec quelle horloge**
- **10.2 `auditd` et durcissement vérifiable**
- **10.3 Observabilité, SLI, SLO et alertes actionnables**
- **10.4 Conduire une réponse à incident**
- **10.5 Exercice de synthèse et pièges de l'incident**

## 4. Le mécanisme réel

### 10.1 Que collecter, dans quel ordre et avec quelle horloge

En réponse à incident, l'**ordre de volatilité** guide la collecte : ce qui disparaît le plus vite se collecte en premier. Les registres CPU et la mémoire passent avant les processus, les sockets et les tables de connexions, puis viennent les fichiers temporaires, les journaux, le disque et enfin les sauvegardes. Un redémarrage, un `kill -9` ou un `nft flush ruleset` prématuré détruit des preuves et peut rouvrir une porte. La règle pratique est : **isoler d'abord, capturer ensuite ce qui risque de disparaître, analyser enfin**. Le confinement lui-même doit rester réversible et tracé.

Les sources Linux utiles sont nombreuses. `journalctl` couvre les services, le noyau (`-k`) et les journaux systemd, avec des filtres par unité, priorité, période ou PID. `/var/log/` contient les journaux applicatifs, l'authentification, `audit/audit.log` et les rotations. `auditd` trace les appels système, les écritures de fichiers, les exécutions et les changements d'identité. `/proc/<pid>/` expose `cmdline`, `exe`, `cwd`, `environ`, `fd`, `maps`, `status` et `cgroup`. `ss`, `ip`, `nft`, `lsof` donnent l'état réseau et les fichiers ouverts. systemd fournit les unités, timers, cgroups et résultats de services, et les métriques (Prometheus, `sar`, `iostat`) montrent la dérive dans le temps.

Une chronologie fiable repose sur des horloges synchronisées. Notez le fuseau, l'heure exacte et la source de temps au début de la collecte (`date --iso-8601=seconds`, `timedatectl`, `chronyc tracking`), puis travaillez en UTC dans le rapport. `journalctl -o short-precise` ajoute les microsecondes ; `-o json` expose `__REALTIME_TIMESTAMP` (heure murale) et `_MONOTONIC_TIMESTAMP` (depuis le démarrage), avec `_BOOT_ID`, `_PID`, `_UID` et `_SYSTEMD_UNIT` pour recoller les entrées. À l'intérieur d'un même démarrage, l'horloge monotone ordonne les événements même si NTP ajuste l'heure murale ; entre machines, seule une synchronisation NTP ou chrony permet de comparer. Si l'heure a sauté pendant l'incident, documentez l'ampleur du saut avant de conclure qu'un événement en a précédé un autre.

Le journal systemd peut être **volatile** (en RAM dans `/run/log/journal`) et disparaître au redémarrage. Pour un serveur, activez la persistance (`Storage=persistent`) et bornez `SystemMaxUse` et `MaxRetentionSec`. Un journal local n'est pas infalsifiable : un attaquant root peut le modifier ou l'effacer. Pour un audit sérieux, exportez en continu vers un collecteur distant protégé en écriture. Vérifiez aussi les angles morts : `logrotate` qui fait tourner un fichier pendant la collecte, limitation de débit de journald qui supprime des messages, `auditd` arrêté ou disque plein, horloge non synchronisée. Un fichier `~/.bash_history` est une preuve faible : le shell n'est pas toujours bash et l'attaquant peut l'effacer.

### 10.2 `auditd` et durcissement vérifiable

**auditd** applique des règles noyau qui tracent des événements comme `execve`, les accès à des fichiers sensibles, les changements d'attributs ou les authentifications. Les règles sont chargées par `augenrules` depuis `/etc/audit/rules.d/*.rules` ou appliquées à chaud avec `auditctl`. Une règle `-w /etc/shadow -p wa -k identity` surveille les écritures et changements d'attribut sur un fichier avec une clé utilisable dans les recherches. Une règle d'exécution peut cibler les processus root : `-a always,exit -F arch=b64 -S execve -F euid=0 -k root_exec`. `ausearch -k identity`, `aureport --auth --summary` et `aureport --failed` restituent les événements.

Le volume est le premier ennemi. Une règle `execve` non filtrée sur chaque processus génère énormément d'événements : à 500 événements par seconde de 500 octets, on obtient 250 Ko/s, soit environ 21,6 Go par jour. Filtrez par `euid`, `auid`, chemin ou clé, et testez le volume avant de généraliser. Sur un système mixte, ajoutez `arch=b32` pour ne pas manquer les binaires 32 bits, et pensez à `execveat`. Les règles doivent être écrites dans `/etc/audit/rules.d/` puis chargées avec `augenrules --load` pour survivre au redémarrage ; un `auditctl -w` tapé à la main disparaît au reboot. La ligne `-e 2` rend les règles immuables jusqu'au prochain redémarrage, ce qui empêche un attaquant de les effacer à chaud.

Le journal d'audit a ses propres limites. `auditctl -s` affiche `enabled`, `backlog_limit`, `backlog` et `lost` : un compteur `lost` non nul signifie que le buffer noyau a débordé et que des événements manquent. Dans `auditd.conf`, bornez `max_log_file`, `num_logs`, `max_log_file_action` et choisissez `space_left_action` et `disk_full_action` : arrêter l'audit, passer en mode dégradé ou arrêter la machine sont des arbitrages entre disponibilité et preuve. Exportez vers un collecteur distant plutôt que de compter sur le disque local, qu'un root compromis peut altérer.

Le durcissement vérifiable complète l'audit. Recensez les binaires setuid (`find / -xdev -perm -4000 -type f`), les capabilities (`getcap -r /`), les règles sudo (`visudo -c`, `sudo -l -U`), les clés `authorized_keys`, les tâches cron, les timers systemd, les unités chargées et les comptes sans mot de passe. Chaque élément doit avoir une justification et un propriétaire. Une baseline enregistrée permet ensuite de détecter les écarts : un nouveau binaire setuid, une nouvelle clé SSH ou une règle sudo ajoutée sont des signaux forts. Auditer sans comparer à une référence se limite à du journalisme d'événements.

### 10.3 Observabilité, SLI, SLO et alertes actionnables

Une bonne alerte est **actionnable** : elle indique un service, un symptôme utilisateur et une action possible. « CPU à 90 % » n'est pas une alerte utile ; « taux d'erreur HTTP 5xx supérieur à 1 % pendant 5 minutes » ou « certificat expirant dans moins de 7 jours » le sont. Définissez des **SLI** (Service Level Indicators), des **SLO** (Service Level Objectives) et un **budget d'erreur**. Un SLO de 99,9 % de disponibilité sur 30 jours laisse `30 × 24 × 60 × 0,001 = 43,2` minutes d'indisponibilité, soit 0,1 % des requêtes en erreur.

Le budget d'erreur se consomme à des rythmes différents. Une panne totale de 5 minutes consomme 11,6 % du budget mensuel ; une dégradation à 1 % d'erreurs pendant 24 heures consomme `0,01 × 24 × 60 / 43,2 ≈ 33 %` du budget. Les alertes de **burn rate** détectent les deux régimes : un seuil élevé sur une fenêtre courte (par exemple un burn rate supérieur à 14,4 sur 1 heure, soit 2 % du budget en une heure) attrape les pannes aiguës ; un seuil plus bas sur une fenêtre longue (6 sur 6 heures, soit 5 % du budget) attrape les dégradations lentes. Vérifiez les calculs avec les fenêtres réelles de votre outil, qui peut lisser les compteurs.

Les métriques système ne suffisent pas : corrélez-les avec les journaux et les traces. Une latence p95 qui monte peut venir d'une base, d'un proxy, d'un handshake TLS ou d'un disque ; les journaux applicatifs et les identifiants de requête permettent de relier la cause. Chaque alerte doit avoir un propriétaire, un runbook et un test. Une alerte qui ne déclenche jamais d'action est du bruit qui épuise l'astreinte ; supprimez-la ou transformez-la en tableau de bord. Après un incident, ajoutez la détection qui aurait réduit le temps de détection, mais retirez aussi ce qui a produit des faux positifs.

L'analogie des voyants d'une voiture est utile : un voyant rouge lié à une action précise aide à s'arrêter et à réparer ; une console couverte d'indicateurs sans priorité finit ignorée. Pour un service critique, préférez quelques signaux liés au parcours utilisateur (disponibilité, latence, erreurs, saturation des ressources critiques, expiration des certificats) plutôt qu'une centaine de métriques techniques sans contexte.

### 10.4 Conduire une réponse à incident

Le cycle de réponse comporte six étapes. **Détecter et qualifier** : impact, périmètre, début, gravité, services et actifs touchés. **Contenir** : isoler la machine, le compte ou le conteneur sans détruire les preuves. **Collecter et analyser** : établir une chronologie, examiner processus, sockets, fichiers modifiés, comptes, règles et journaux. **Éradiquer** : corriger la cause, révoquer les accès, reconstruire si nécessaire. **Rétablir** : redéployer depuis une source saine, vérifier et surveiller de près. **Apprendre** : postmortem sans blâme, actions datées et responsables, mise à jour des runbooks et des détections.

Le confinement doit être réversible et tracé. Sur le réseau, une table `nft` dédiée qui autorise l'IP de gestion et la télémétrie puis bloque le reste est préférable à un `ip link set down` qui coupe aussi l'accès distant et la collecte. Attention : bloquer les nouvelles connexions ne coupe pas une session déjà établie (`ct state established`) ; un `conntrack -D` ciblé peut être nécessaire pour forcer la coupure d'un flux précis. Ne faites pas `nft flush ruleset`, qui ouvrirait des ports et effacerait des compteurs. Sur un processus, `kill -STOP` le gèle en conservant sa mémoire et ses sockets, alors que `kill -9` détruit l'espace d'adressage et ferme les connexions. `systemctl stop` ou un redémarrage de conteneur peut effacer des fichiers temporaires ou une couche éphémère ; préférez un snapshot ou une pause selon le runtime.

La préservation des preuves précède l'éradication. Collectez `ss -tinp`, `lsof -nP`, `/proc/<pid>/exe` (si le binaire est marqué `(deleted)`), les fichiers ouverts via `/proc/<pid>/fd`, `gcore` si le dump mémoire est autorisé, et les journaux dans un répertoire en `0700` créé avec `umask 077`. Calculez une empreinte `sha256sum` de chaque élément et consignez la **chaîne de conservation** : qui a collecté quoi, quand, sur quelle machine, avec quelle commande. Un hash calculé sur la machine compromise ne prouve que l'intégrité de la copie ; refaites le calcul sur une machine de confiance. Comparez `ps` et `/proc` pour repérer les écarts, vérifiez les ports en écoute, les unités et timers systemd, les crontabs, les clés SSH, les binaires setuid et les capabilities.

La collecte de preuves réseau suit le même ordre : sockets et conntrack d'abord, puis journaux et fichiers, puis image disque ou sauvegarde. Pour un compte compromis, verrouillez l'accès (`passwd -l`, `usermod -L`), tuez les sessions, retirez les clés `authorized_keys`, révoquez les jetons et sessions côté fournisseur d'identité, et vérifiez les groupes et règles sudo. Pour un service web, corrélez les journaux d'accès, les erreurs applicatives, les requêtes anormales et les accès aux fichiers ; pour un poste, examinez les processus, les connexions sortantes et les persistances. Le rapport doit distinguer les faits observés, les hypothèses et les actions, avec une chronologie en UTC, les commandes exécutées et les décisions de confinement et leurs effets.

Le **postmortem** sans blâme transforme l'incident en amélioration. Il identifie les causes systémiques (détection tardive, runbook incomplet, droit trop large, sauvegarde non testée) et produit des actions avec un responsable et une échéance. Une reconstruction depuis une image saine est souvent plus sûre qu'un nettoyage en profondeur après une compromission root, mais elle coûte des données et du temps ; ce choix doit être explicite. Dans tous les cas, mettez à jour les règles de détection et les runbooks, pas seulement le bug initial.

### 10.5 Exercice de synthèse et pièges de l'incident

L'atelier de synthèse simule une compromission ou une panne complexe : détecter, qualifier, contenir, préserver les preuves, analyser, éradiquer et rédiger un rapport. Une démarche efficace consiste à ouvrir un journal de bord dès le début, à noter chaque commande et son résultat, et à séparer les observations des interprétations. Avant toute action destructive, demandez : cette action peut-elle attendre la collecte ? Est-elle réversible ? Qui doit être informé ? Sur un système en production, la rapidité ne doit pas se payer par la perte de la chronologie.

Les pièges sont nombreux : redémarrer avant de collecter, se fier à un journal local volatile, oublier le fuseau et la source de temps, activer une règle d'audit trop large qui sature le journal, confondre confinement et suppression de preuves, ou nettoyer un système avant d'avoir compris la porte d'entrée. Un autre piège est de publier des secrets ou des données personnelles dans le rapport ; minimisez et expurgez. Enfin, ne considérez pas un incident clos tant que la cause n'est pas corrigée, les accès révoqués, les systèmes restaurés vérifiés et les détections mises à jour.

| Étape | Question clé | Livrable |
|---|---|---|
| Détecter | Que voit l'utilisateur, depuis quand ? | Fiche d'incident, gravité |
| Contenir | Comment limiter la propagation sans détruire ? | Décision et heure |
| Préserver | Qu'est-ce qui disparaît si on redémarre ? | Copie, hash, manifeste |
| Analyser | Quelle chronologie et quelle cause initiale ? | Faits, hypothèses, preuves |
| Éradiquer | Quelle porte d'entrée et quelle persistance ? | Mesure corrective |
| Rétablir | Le service est-il sain et surveillé ? | Vérification post-retour |
| Apprendre | Quelle action évite la récidive ? | Postmortem, actions datées |

## 5. L'application

**Objectifs du chapitre**

- Collecter des preuves reproductibles sans détruire l'état (journald, auditd, `/proc`, réseau, fichiers).
- Construire une chronologie d'incident à partir de logs, métriques, processus, sockets et règles.
- Distinguer confinement, éradication, rétablissement et postmortem.
- Mettre en place une hygiène d'audit durable : journal persistant, rétention, alertes, changements tracés.

**Mise en pratique guidée**

- **10.4 TP 6 : Audit Linux/réseau et incident simulé** — réaliser un audit de base, simuler un service suspect, collecter des preuves, contenir puis nettoyer.

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Collecter des preuves reproductibles sans détruire l'état (journald, auditd, `/proc`, réseau, fichiers).
> - Construire une chronologie d'incident à partir de logs, métriques, processus, sockets et règles.
> - Distinguer confinement, éradication, rétablissement et postmortem.
> - Mettre en place une hygiène d'audit durable : journal persistant, rétention, alertes, changements tracés.

**Durée** : 4 h · **Prérequis** : modules 1 à 9 · **TP associé** : TP 6.

## 10.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 9, savoir lire des journaux `systemd`, utiliser `ss`, `ip` et `ps` ; les notions d'auditd et de preuve sont introduites ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Audit / observabilité | Enregistrer les événements de sécurité / mesurer l'état du système | L'audit prouve qui a fait quoi ; les métriques montrent quand le système dérive |
| `auditd` | Service noyau qui trace appels système, fichiers, exécutions et authentifications | Une règle bien ciblée détecte une modification sensible ; trop large, il perd des événements |
| Règle d'audit (`-w`, `-p`, `-k`) | Surveille un fichier, des permissions et associe une clé | Une règle mal écrite peut être surchargée par une autre ou manquer une exécution |
| `journald` | Collecte des journaux système et applicatifs | Un journal seulement volatile disparaît au redémarrage |
| Persistance / export distant | Journal écrit sur disque et copié hors de la machine | Une machine compromise peut modifier ou effacer ses journaux locaux |
| Horodatage UTC / temps réel / monotone | Date absolue / heure murale / compteur depuis le boot | Sans base de temps commune, la chronologie d'incident devient incohérente |
| Ordre de volatilité | Collecter d'abord ce qui disparaît le plus vite (mémoire, sockets, processus, disque) | Un redémarrage détruit des preuves irremplaçables |
| Chaîne de conservation | Traçabilité des détenteurs et manipulations d'une preuve | Prouve qu'un élément n'a pas été altéré avant l'analyse |
| Confinement | Empêcher la propagation ou l'action malveillante | Contenir ne veut pas dire supprimer : on préserve les preuves |
| Éradication / rétablissement | Supprimer la cause et restaurer un état sain | Nettoyer avant de comprendre peut permettre une réinfection |
| Preuve / hash | Élément collecté et empreinte d'intégrité | Permet de vérifier qu'un fichier ou une capture n'a pas changé |
| SLI / SLO / budget d'erreur | Indicateur / objectif / marge de dégradation | Déclenche une alerte utile et arbitre les changements |
| Postmortem / action corrective | Analyse sans blâme et mesures datées | Transforme l'incident en amélioration vérifiable |
| Break-glass / moindre privilège | Accès exceptionnel tracé / droits minimaux | Protège les comptes et permet de révoquer un accès d'urgence |

### Schéma : cycle d'incident et ordre de collecte

```text
préparation (journaux persistants, horloge, accès, procédures)
   -> détection (auditd, métriques, alerte SLO, plainte)
   -> qualification (impact, actifs, gravité)
   -> confinement (isolement réseau, kill switch, suspension)
   -> collecte de preuves (ordre de volatilité : mémoire/processus/sockets
      -> journaux -> disque -> configuration), hash + chaîne de conservation
   -> éradication (corriger la cause)
   -> rétablissement (restaurer, vérifier, surveiller)
   -> postmortem (chronologie, causes systémiques, actions)
```

> **En production / hedge fund** : Les journaux d'audit et de trading sont envoyés hors de l'hôte vers un stockage à écriture protégée, avec une horloge synchronisée et une rétention conforme. Les preuves sont copiées, hashées et consignées avant tout redémarrage ou nettoyage. Le confinement est réversible et documenté ; une intervention d'urgence utilise un compte break-glass dont l'usage est alerté et revu. Les exercices d'incident sont répétés pour mesurer le temps de détection et de collecte.
>
> **Erreur de débutant** : Redémarrer ou « nettoyer » avant de collecter, se fier uniquement à un journal local volatile, ou oublier de noter le fuseau et la source de temps. Activer une règle `auditd` sur tout le système sature le journal et masque l'événement utile ; confondre confinement et suppression fait disparaître la preuve.
>
> **À savoir expliquer** : L'ordre de volatilité des preuves, la différence entre confinement, éradication et rétablissement, comment construire une chronologie fiable avec des horloges cohérentes, et comment une piste d'audit reste intègre. Expliquez aussi pourquoi les journaux doivent être exportés et pourquoi un postmortem sans blâme produit de meilleures actions.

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

### 10.1.1 Horloges, corrélation et ordre de volatilité

Une chronologie fiable repose sur des horloges synchronisées. Notez le fuseau et l'heure exacte au début de la collecte (`date --iso-8601=seconds`, `timedatectl`, `chronyc tracking`), et travaillez en UTC dans le rapport. `journalctl -o short-precise` ajoute les microsecondes ; `journalctl -o json` expose `__REALTIME_TIMESTAMP` (horloge murale) et `_MONOTONIC_TIMESTAMP` (monotone depuis le boot), tandis que `_BOOT_ID`, `_PID`, `_UID`, `_SYSTEMD_UNIT` permettent de recoller les entrées. À l'intérieur d'un même boot, l'horloge monotone ordonne les événements même si NTP ajuste l'heure murale ; entre machines, seule la synchronisation NTP/chrony (idéalement à quelques millisecondes) permet de comparer, et un décalage d'horloge ou un redémarrage décale la chronologie. Si l'heure a sauté pendant l'incident, documentez l'ampleur du saut (`chronyc tracking`, `journalctl -t systemd-timesyncd`) avant de conclure qu'un événement a précédé un autre.

L'ordre de volatilité se traduit en collecte : d'abord l'état qui disparaît au reboot ou à la mort du processus (table de connexions `ss -tinp`, voisinage `ip neigh`, conntrack `conntrack -L`, processus et `/proc/<pid>`), puis les journaux et fichiers, enfin les sauvegardes et l'image disque. Créez un répertoire de preuves `0700` avec `umask 077`, et pour chaque fichier notez la commande, l'heure et une empreinte : `sha256sum /tmp/evidence/* > manifest.sha256`. Copiez les journaux avant qu'ils ne tournent (`logrotate`) et vérifiez les angles morts : journal volatile dans `/run/log/journal`, limitation de débit de `journald` (`RateLimitBurst`, messages « Suppressed … »), `auditd` arrêté ou disque plein, horloge non synchronisée. Un fichier `~/.bash_history` est une preuve faible (l'attaquant l'efface, le shell n'est pas forcément bash) ; `auditd` et les journaux distants sont plus robustes. Enfin, un hash calculé sur la machine compromise ne prouve que la copie : refaites le calcul sur une machine de confiance et conservez la chaîne de conservation (qui a manipulé quoi, quand, où).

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

### 10.2.1 Concevoir les règles et dimensionner le journal d'audit

Une règle `-w /chemin -p wa -k clé` surveille l'inode ou le répertoire indiqué : sur un répertoire, elle voit les créations, suppressions et renommages d'entrées, mais pas le contenu de chaque fichier enfant ; pour le contenu, ciblez les fichiers ou utilisez une règle d'appel système avec `-F path=`. Les règles d'exécution (`-a always,exit -F arch=b64 -S execve,execveat -F euid=0 -k root_exec`) sont plus riches mais plus coûteuses : sans filtre, chaque processus du système génère un événement. Filtrez par `euid`, `auid` (l'UID de connexion réel, souvent `>=1000` et `!=unset` pour ignorer les démons), par chemin ou par clé, et testez le volume avant de généraliser. Attention à `arch=b64` : sur un système mixte, ajoutez `arch=b32` pour ne pas rater les binaires 32 bits, et pensez à `execveat`. Placez `-e 2` en dernière ligne pour rendre les règles immuables jusqu'au reboot ; sinon il suffit d'un `auditctl -d` pour effacer une preuve. Les règles doivent être écrites dans `/etc/audit/rules.d/*.rules` puis chargées par `augenrules --load` pour survivre au redémarrage : un `auditctl -w` tapé à la main est perdu au reboot.

Le journal d'audit a ses propres limites : `auditctl -s` affiche `backlog_limit`, `lost`, `backlog` et `enabled` ; un `lost` non nul signifie que le buffer noyau a débordé et que des événements manquent, pas que le système est sain. Ordre de grandeur : 500 événements/s de 500 octets produisent 250 Ko/s, soit environ 21,6 Go par jour ; un `execve` non filtré sur un serveur occupé atteint facilement ce volume. Dans `auditd.conf`, bornez `max_log_file`, `num_logs`, `max_log_file_action`, et choisissez `space_left_action`/`disk_full_action` : arrêter l'audit, basculer en mode dégradé ou arrêter la machine sont des arbitrages de disponibilité contre preuve. Exportez vers un collecteur distant (`audispd`/plugin, syslog, SIEM) plutôt que de compter sur le seul disque local, qu'un root compromis peut modifier. Pour analyser, `ausearch -k identity -i --start today` interprète les UID et l'heure, `aureport --summary` et `aureport --failed` donnent une vue synthétique, et `ausearch -m EXECVE -i` reconstruit les arguments, mais un attaquant root peut avoir altéré le journal local : c'est encore un argument pour la copie hors machine.

## 10.3 Observabilité et réponse à incident

Une bonne alerte est **actionnable**, liée à un service et à un symptôme utilisateur : taux d'erreur HTTP, latence p95, saturation mémoire/CPU, disque plein, échec de certificat, perte de paquets, redémarrages de service. Les métriques système seules ne suffisent pas ; corrélez avec les logs et les traces. Définissez des **SLI/SLO** simples (disponibilité, latence, taux d'erreur) et des budgets d'erreur ; une alerte qui ne déclenche jamais d'action est du bruit.

Les étapes d'une réponse :

1. **Détecter et qualifier** : impact, périmètre, début, gravité, services touchés.
2. **Contenir** : isoler la machine ou le compte (règles réseau, suspension, snapshot), sans détruire les preuves ; préserver les logs avant rotation.
3. **Analyser** : chronologie, processus, sockets, fichiers modifiés, comptes, règles pare-feu, journaux d'authentification, artefact initial.
4. **Éradiquer** : corriger la cause (mise à jour, clé révoquée, image reconstruite), supprimer la persistance.
5. **Rétablir** : redéployer depuis une source saine, vérifier, surveiller de près.
6. **Apprendre** : postmortem sans blâme, actions datées et responsables, mise à jour des runbooks et des règles de détection.

Pour la collecte de preuves, horodatez et calculez l’empreinte des fichiers exportés (`sha256sum`), notez l'heure système et le fuseau, copiez les journaux avant qu'ils ne tournent (`logrotate`), et conservez la chaîne de conservation. Ne publiez pas de secrets ou de données personnelles dans le rapport ; minimisez.

### 10.3.1 Confinement, préservation des preuves et arbitrages d'éradication

Le confinement doit être **réversible et tracé**, pas destructeur. Sur le réseau, préférez une table `nft` dédiée qui autorise votre IP de gestion et les flux de télémétrie, puis bloque le reste, plutôt qu'un `ip link set down` qui coupe aussi l'accès à distance et la collecte ; notez que bloquer les nouvelles connexions ne coupe pas une session déjà établie (`ct state established`), et que `conntrack -D` ciblé peut être nécessaire pour forcer la coupure d'un flux précis. Ne faites pas `nft flush ruleset` : vous ouvririez des ports et effaceriez des compteurs. Sur un hôte ou une VM, un snapshot de la mémoire/disque avant arrêt préserve l'état ; sur un processus, `kill -STOP` le gèle en conservant sa mémoire et ses sockets, alors que `kill -9` détruit l'espace d'adressage, ferme les connexions et peut révéler à l'attaquant la détection ; `systemctl stop` équivaut souvent à un arrêt destructif. Un `docker restart` recrée le processus et peut effacer des fichiers temporaires ou des preuves dans la couche éphémère ; préférez `crictl inspect`, la copie de l'overlay ou `docker pause` selon le runtime, et conservez l'image et son digest. Un compte compromis ne se limite pas au mot de passe : verrouillez l'accès (`passwd -l`, `usermod -L`), tuez les sessions (`pkill -u`), retirez les clés `authorized_keys`, révoquez les jetons et sessions côté IdP/OIDC, et vérifiez les groupes et règles `sudoers`.

La préservation de l'état mémoire et des connexions précède souvent l'éradication : `ss -tinp`, `lsof -nP`, `cp /proc/<pid>/exe` (si le binaire est `(deleted)`, `readlink /proc/<pid>/exe` le montre), copie des fichiers ouverts supprimés via `/proc/<pid>/fd`, `gcore` si le dumping mémoire est autorisé, et copie des journaux dans un répertoire `0700` avec hash. Comparez aussi `ps` et `/proc` (un rootkit peut masquer des PID), les ports en écoute, les unités et timers `systemd`, les crontabs, les clés SSH, les binaires SUID et les capabilities : ce sont les points de persistance classiques. Un fichier `touch -d` peut falsifier le `mtime`, mais le `ctime` (changement d'inode) est plus difficile à masquer sans outil bas niveau ; un `find / -xdev -newer ...` sur `/`, `/etc`, `/var` et les répertoires de l'application reste un bon point de départ, en excluant `/proc`, `/sys` et `/run`.

Plusieurs arbitrages se posent : reconstruire la machine depuis une image saine plutôt que la nettoyer (plus sûr en cas de compromission root, mais coûteux en données et en temps), invalider toutes les sessions et clés (plus sûr, mais casse les intégrations), ou étendre l'isolement (plus sûr, mais maintient le service indisponible). Dans le rapport, distinguez clairement les faits observés, les hypothèses et les actions ; une chronologie en UTC, les preuves avec commande et sortie, les décisions de confinement et leurs effets, les actions correctives avec responsable et échéance. Le postmortem doit aussi mettre à jour les détections et les runbooks, pas seulement corriger le bug initial.

### 10.3.2 SLI, SLO, budget d'erreur et alertes qui réveillent

Un SLO se traduit en budget d'erreur chiffré : 99,9 % de disponibilité sur 30 jours laisse `30 × 24 × 60 × 0,001 = 43,2` minutes d'indisponibilité, ou 0,1 % des requêtes en erreur. Une panne complète de 5 minutes consomme 11,6 % du budget mensuel ; deux telles pannes ne suffisent pas encore à le brûler, mais une dégradation à 1 % d'erreurs pendant 24 heures consomme `0,01 × 24 × 60 / 43,2 = 33 %` du budget. Les alertes de **burn rate** détectent les deux régimes : un seuil élevé sur une fenêtre courte (par exemple burn rate > 14,4 sur 1 h, soit 2 % du budget en une heure) attrape les pannes aiguës, un seuil plus bas sur une fenêtre longue (6 sur 6 h, soit 5 % du budget) attrape les dégradations lentes. Vérifiez les calculs avec les fenêtres réelles de votre outil, qui peut lisser les compteurs.

Une alerte « CPU à 90 % » n'est pas actionnable : elle ne dit ni quel service souffre, ni depuis quand, ni quoi faire. Préférez un symptôme lié au SLO (taux d'erreur 5xx, latence p95, échec de certificat, saturation disque imminente) accompagné d'un runbook : quel tableau de bord ouvrir, quelle requête lancer, quel rollback ou bascule appliquer, qui appeler. Reliez chaque alerte à un propriétaire et testez-la en la déclenchant volontairement (jeu d'essai ou mode test) pour vérifier qu'elle arrive et qu'elle est comprise. Après un incident, ajoutez la détection qui aurait réduit le temps de détection, mais supprimez aussi l'alerte qui a généré du bruit sans action : le budget de temps de l'astreinte est une ressource aussi limitée que le budget d'erreur.

## 10.4 TP 6 : Audit Linux/réseau et incident simulé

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

### Lecture pas à pas du TP 6 et de la collecte de preuves

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Bloc de photographie initiale | Enregistre date, noyau, identité, services en échec, sockets, processus, ruleset, liens, `last`, capabilities et fichiers récents | Rapport horodaté dans `$OUT` | Écraser un fichier existant ou ne pas noter la source de temps et l'identité |
| `systemd-run --unit=lab-listener ...` | Lance un service transitoire isolé (limite mémoire) qui écoute sur 4444 | Unité active, processus visible | Utiliser un service persistant brouille le nettoyage et l'audit |
| `systemctl status`, `ss -ltnp`, `curl :4444` | Confirme le service suspect et son port avant collecte | PID, port 4444 en écoute, code HTTP | Supprimer le service avant d'avoir collecté ses preuves |
| `/proc/$PID/cmdline`, `exe`, `cwd`, `fd`, `cgroup` | Relève le binaire, l'environnement d'exécution, les fichiers ouverts et le cgroup | Preuves d'exécution cohérentes avec l'unité | Certains liens `/proc` sont sensibles : à collecter et protéger, pas à afficher partout |
| `journalctl _PID=...` / `-u lab-listener` | Extrait les journaux corrélés au processus et à l'unité | Lignes horodatées, filtre correct | Un PID réutilisé peut mélanger des événements : inclure l'heure |
| Table `lab_incident` dédiée | Ajoute un filtrage `drop tcp dport 4444` sans modifier les tables existantes | `curl` échoue par timeout, ruleset existant intact | Utiliser `flush ruleset` ou une priorité mal choisie casse d'autres flux |
| `auditctl -w /tmp/audit-lab -p wa -k lab` puis `ausearch -k lab` | Surveille un fichier de test et relit les événements d'audit | Événements `open`/`write`/`attr` avec la clé `lab` | `auditd` absent ou règle non chargée : le test ne prouve rien ; surveiller tout `/` sature le journal |
| `systemctl stop lab-listener`, `nft delete table inet lab_incident`, `rm` | Nettoie uniquement les ressources créées par l'atelier | Service arrêté, table supprimée, fichier de test effacé | Supprimer une table ou un fichier préexistant par erreur |
| Rapport d'incident | Rédige chronologie UTC/locale, preuves (commande + sortie), confinement, impact, actions, angles morts | Rapport exploitable et vérifiable | Oublier les preuves non collectées à temps ou mélanger les fuseaux |

Dans le TP 6, la collecte doit précéder le nettoyage. Le confinement prouve qu'on peut arrêter un service suspect sans casser le reste du système ; l'éradication et le nettoyage viennent après la préservation des preuves. Notez aussi ce que vous n'avez pas pu voir (journal volatile, absence d'export distant, règles `auditd` manquantes) : ces angles morts sont des actions correctives.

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
<!-- DETAIL:FIN -->
