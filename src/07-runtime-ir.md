# Module 8 — Runtime, détection et réponse à incident

> **Objectifs**
>
> - Concevoir une télémétrie de sécurité exploitable : sources, normalisation, conservation, intégrité.
> - Écrire des détections à faible bruit (Falco, Sigma, règles SIEM) et les relier à des procédures.
> - Conduire la réponse à incident sur des scénarios de supply chain et de runtime : secret fuité, jeton CI volé, paquet malveillant, image compromise, cluster attaqué.
> - Maîtriser les obligations de notification (NIS2, CRA, DORA, RGPD) et les intégrer dans un playbook.
> - Organiser des exercices sur table et des boucles d'amélioration continue.

**Durée** : 2 h 30 · **Prérequis** : Modules 2, 4, 6 · **TP associé** : TP 8.

## 8.1 « Shift right » : détecter ce qui passe les contrôles

Les contrôles préventifs échouent toujours quelque part : une image signée saine exécute une charge compromise, un jeton volé est utilisé depuis un pays inattendu, un mainteneur légitime publie une version malveillante. La sécurité à l'exécution consiste à répondre à trois questions : **qu'est-ce qui est anormal ?**, **est-ce que je peux le prouver ?**, **que fait-on dans les 15 minutes ?**

### Sources de télémétrie à couvrir

| Source | Événements clés | Remarques |
|---|---|---|
| Fournisseur SCM (GitHub/GitLab) | Changements de workflows, de règles de branche, d'environnements, d'accès, de webhooks, nouvelles clés/pat, exports d'audit | Journal d'audit exporté en continu vers le SIEM, alertes sur événements critiques |
| CI/CD | Débuts/fins de jobs, acteurs, ref, permissions demandées, secrets lus, publications, artefacts, échecs d'OIDC | Les logs de jobs peuvent contenir des données sensibles : accès restreint et masquage |
| Registres | Pousses d'images/paquets, dépassement de tags, suppression, changements de propriétaires | Alertes sur pousses inattendues, tags réécrits, paquets hors pipeline |
| Cloud | Journaux d'audit du plan de contrôle, événements de sécurité (GuardDuty/SCC/Defender), flux réseau, changements IAM | Agrégés dans un compte de logs isolé, immuables |
| Kubernetes | Audit API server, événements, logs de contrôleurs, télémétrie réseau (Cilium), runtime (Falco/Tetragon), admission | Corréler avec les métadonnées de workload et le digest d'image |
| Identités | Connexions SSO, MFA, échecs, création de jetons, usage de bris de glace | Détection des voyages impossibles et des nouveaux appareils |
|Applicatif | Événements d'authentification, autorisation, erreurs, accès aux données, WAF | Format structuré, sans secrets ni PII inutiles |
| Endpoint / poste développeur | Processus, extensions IDE, accès fichiers sensibles, installations de paquets | Souvent le maillon faible ; EDR et allowlist d'extensions |

**Principes de conception** :

- **Centraliser et corréler** : un SIEM ou un lac de données de sécurité, avec un modèle de temps commun. Sans corrélation entre SCM, CI, registre et cloud, une attaque de supply chain est un ensemble d'événements isolés.
- **Intégrité et rétention** : journaux envoyés en quasi-temps réel vers un compte/système non modifiable par l'attaquant (écriture seule, verrouillage d'objet, rétention conforme). Conservez le journal d'audit du SCM et de la CI au moins plusieurs mois (souvent 12 mois ou plus selon les obligations).
- **Minimisation** : ne journalisez pas de secrets, de jetons ni de données personnelles inutiles. Un journal compromis ne doit pas devenir une fuite supplémentaire.
- **Détection as code** : règles versionnées, testées, revues, déployées par pipeline (Sigma, Falco, requêtes SIEM). Chaque détection a un propriétaire, un cas d'usage, un niveau de sévérité et une procédure.

### Exemple de règle comportementale Falco

```yaml
- rule: Shell interactif dans un conteneur applicatif
  desc: Détecte le lancement d'un shell avec TTY dans un conteneur
  condition: spawned_process and container and shell_procs and proc.tty != 0
  output: >-
    Shell dans un conteneur (user=%user.name pod=%k8s.pod.name ns=%k8s.ns.name
    image=%container.image.repository proc=%proc.name cmdline=%proc.cmdline)
  priority: WARNING
  tags: [container, shell]
```

Les règles par défaut de Falco couvrent déjà de nombreux comportements (shell, écriture de binaires, accès à `/etc`, `setuid`, montage, etc.). L'essentiel du travail consiste à **réduire le bruit** (règles par namespace/application, exceptions justifiées), **enrichir le contexte** (digest d'image, identité, propriétaire) et **router** chaque alerte vers une procédure. Une alerte qui n'a pas de runbook est une alerte qui sera ignorée.

## 8.2 Playbooks : les cinq scénarios qui comptent

### Scénario A — Jeton CI/runner compromis

**Symptômes** : activité inattendue depuis un runner (appels cloud, pousses de paquets, accès secrets), jeton OIDC utilisé hors fenêtre de job, nouveau processus ou connexion sortante inconnue dans un job.

1. **Isoler** : mettre le runner hors service (ou le tuer), bloquer ses identités, suspendre les workflows du dépôt.
2. **Révoquer** : jetons OIDC (courte durée, mais révoquer les sessions cloud dérivées), PAT, jetons de publication, secrets exposés au job ; faire tourner les secrets voisins lisibles depuis le runner.
3. **Préserver** : snapshot disque/mémoire si possible, journaux du runner, logs du job, journaux cloud/SCM/registre, artefacts produits.
4. **Évaluer la propagation** : quels registres, dépôts, rôles cloud, coffres étaient accessibles depuis ce runner ? chercher des pousses ou modifications non autorisées.
5. **Contenir la publication** : geler les publications, contacter les mainteneurs/registres si des versions malveillantes ont été publiées, préparer un avis de sécurité.
6. **Reconstruire** : recréer les runners à partir d'une image saine, réappliquer les configurations, vérifier l'absence de persistance (hooks, webhooks, clés ajoutées, workflows modifiés, membres ajoutés).

### Scénario B — Version malveillante publiée (dépendance ou paquet interne)

**Symptômes** : alerte d'un registre ou d'un chercheur, comportement anormal à l'installation, publication inattendue depuis votre pipeline, script d'installation modifié.

1. **Identifier l'ampleur** : quelles versions, quels écosystèmes, quels consommateurs (via SBOM et journaux d'installation), quelle fenêtre temporelle.
2. **Bloquer** : quarantaine dans le registre privé/proxy, blocage de version dans les lockfiles, révocation des jetons de publication.
3. **Éradiquer côté consommateurs** : nettoyer les runners et postes touchés (le malveillant peut avoir volé des secrets), faire tourner tous les secrets présents pendant l'exécution (npm, PyPI, cloud, Vault, SSH, K8s).
4. **Publier** : version corrigée, avis de sécurité, YANK/dépréciation des versions fautives, communication aux clients.
5. **Revoir la chaîne** : le workflow de publication a-t-il exécuté du code non fiable ? le cache a-t-il été empoisonné ? les jetons étaient-ils trop larges ? le délai d'adoption a-t-il été respecté ?

### Scénario C — Image compromise ou charge malveillante en production

**Symptômes** : alerte d'admission contournée, signature invalide, alerte Falco (shell, minage, connexion sortante), pic d'erreurs, comportement cryptographique anormal.

1. **Confirmer** : identifier le workload, le digest, le nœud, l'identité, l'heure de démarrage, les signaux réseau.
2. **Contenir** : `cordon` du nœud concerné, suppression du Pod (si stateless), application d'une politique réseau de quarantaine, révocation des identifiants de charge de travail.
3. **Préserver** : logs du Pod, événements K8s, journaux d'audit, capture réseau si nécessaire, image et SBOM.
4. **Analyser** : comment l'image est-elle arrivée là ? signature non vérifiée ? registre compromis ? pipeline détourné ? vulnérabilité applicative exploitée ?
5. **Reconstruire** : redéployer à partir d'un digest vérifié, rotation des secrets, surveillance renforcée.

### Scénario D — Fuite de secret ou d'identité

Voir Module 2 : révoquer d'abord, enquêter ensuite, nettoyer l'historique en dernier. Ajoutez la recherche d'usage dans les journaux d'audit et la notification aux propriétaires des systèmes concernés.

### Scénario E — Compromission de compte cloud ou de cluster

1. **Isoler** : révoquer les sessions, désactiver les clés, bloquer l'identité compromise, restreindre la politique réseau du compte/cluster, préserver l'accès de l'équipe d'incident via un chemin de bris de glace.
2. **Cartographier** : quelles ressources ont été créées, modifiées, exfiltrées ? nouveaux rôles, clés, utilisateurs, règles de pare-feu, buckets, snapshots ?
3. **Éradiquer** : supprimer la persistance (clés, rôles, webhooks, workloads, DaemonSets, admission webhooks, CronJobs), faire tourner les secrets.
4. **Restaurer** : depuis des sauvegardes saines vérifiées, pas depuis des snapshots potentiellement compromis.
5. **Notifier** : selon la matrice réglementaire (section 8.3).

> **Règle d'or**
> Pendant les 30 premières minutes, privilégiez **isoler, révoquer, préserver**. Les analyses profondes viennent après. Un incident de supply chain se propage par les identifiants : chaque minute sans rotation est une minute où l'attaquant peut pousser une nouvelle version malveillante.

## 8.3 Notifications réglementaires : la matrice à connaître

Les délais courent à partir de la **connaissance** de l'incident ou de sa **classification**. Préparez les modèles, les contacts et les rôles **avant** l'incident.

| Cadre | Qui est concerné | Première échéance | Suite | Canal |
|---|---|---|---|---|
| **NIS2** (entités essentielles/importantes) | Selon transposition nationale | **Alerte précoce sous 24 h** | Notification d'incident sous **72 h**, rapport final sous **1 mois** (et rapport intermédiaire sur demande) | CSIRT national / autorité compétente |
| **CRA** (fabricants de produits avec éléments numériques) | Vulnérabilités activement exploitées et incidents graves | **Alerte précoce sous 24 h** | Notification sous **72 h** ; rapport final **14 jours** après correctif/mitigation disponible pour une vulnérabilité exploitée, **1 mois** pour un incident grave | Plateforme unique de signalement d'ENISA (transmise au CSIRT) ; applicable depuis le 11 septembre 2026 |
| **DORA** (entités financières et prestataires TIC critiques) | Incidents TIC majeurs | Notification initiale **dans les 4 h suivant la classification** et au plus tard **24 h après la connaissance** | Rapport intermédiaire sous **72 h** après la notification initiale ; rapport final sous **1 mois** après le rapport intermédiaire | Autorité compétente (RTS 2025/301) |
| **RGPD** | Violation de données personnelles | **72 h** pour notifier l'autorité de contrôle (sauf risque improbable) | Notification aux personnes concernées si risque élevé ; documentation interne dans tous les cas | CNIL ou autorité nationale |
| **AI Act** | Selon les rôles et les obligations applicables | Selon les dispositions applicables et l'échéancier en vigueur (voir Module 10) | — | Autorités nationales / Bureau IA |

> **Piège**
> Les délais réglementaires ne sont pas un plan d'incident. Ils supposent que vous savez **qualifier** l'incident (grave ? majeur ? significatif ?), que vous avez un contact et un mandataire, et que vous pouvez rédiger un premier rapport en quelques heures. Organisez la qualification et la rédaction comme une compétence d'astreinte, pas comme une improvisation juridique au milieu de la nuit.

## 8.4 Exercices, purple team et amélioration continue

- **Exercices sur table (tabletop)** : 90 minutes, scénario réaliste, participants techniques + juridique + communication + direction. On teste les décisions, les rôles et les délais, pas les outils. Exemple : « un paquet npm interne auquel toutes les équipes sont abonnées publie une version qui exfiltre les jetons vers un VPS ; le mainteneur dit que son compte a été compromis ». Faites-le au moins deux fois par an.
- **Red team / purple team** : des attaques scénarisées contre la chaîne (PR malveillante, compromission de runner, usurpation d'identité, injection de dépendance) permettent de vérifier la détection et la réponse. Les résultats alimentent les règles de détection et les contrôles préventifs.
- **TLPT** (pour les entités concernées par DORA) : tests d'intrusion pilotés par la menace, avec un périmètre incluant souvent la production, réalisés par des testeurs qualifiés.
- **Post-mortem sans blâme** : chronologie, cause racine, contrôles qui ont manqué ou fonctionné, actions avec propriétaire et échéance, mise à jour des playbooks et des détections. Un incident sans mise à jour des détections se reproduira.
- **Métriques de réponse** : temps de détection (MTTD), temps de containement, temps de rotation des secrets, temps de publication d'un avis, délai de notification, pourcentage d'alertes ayant conduit à une action.

## 8.5 TP 8 — Playbook et exercice sur table

**Objectif** : produire un playbook testable et animer un exercice de 60 à 90 minutes.

**Partie 1 — Playbook « jeton de publication volé » (30 minutes, en binôme)**

Rédigez un playbook d'une page pour le scénario suivant : votre CI publie un paquet interne sur un registre ; une alerte de sécurité indique qu'une version inconnue a été publiée un samedi à 3 h du matin. Le journal du workflow montre qu'un job de PR a utilisé un jeton de publication.

Incluez : déclencheurs, rôles (incident commander, technique, communication, juridique), 10 premières actions, preuves à collecter, critères de passage à l'échelle, projets de notification (interne, clients, registre, autorité si applicable), critères de fin. Toute action doit être réalisable en moins de 15 minutes par la personne d'astreinte.

**Partie 2 — Exercice sur table (60 minutes)**

- **Mise en situation (5 min)** : lisez le scénario à voix haute. Un participant joue l'incident commander, un autre la personne d'astreinte technique, un autre la communication, un autre le juridique/conformité.
- **Injections (40 min)** : l'animateur ajoute des événements toutes les 5 minutes (« un client signale que le paquet a exécuté un script », « le journal d'audit du registre montre 3 versions publiées », « la direction demande si le RGPD s'applique », « le compte de messagerie du mainteneur a été utilisé pour modifier le dépôt »).
- **Débriefing (15 min)** : ce qui a fonctionné, ce qui a manqué, actions. Notez en particulier les délais de décision et la qualité des preuves.

**Partie 3 — Détection (optionnel)**

Écrivez une règle (Sigma ou requête SIEM) qui alerte sur une publication de paquet hors workflow de release, et une règle qui alerte sur l'ajout d'un nouveau mainteneur ou la modification d'une règle de branche. Testez-les sur des journaux d'exemple.

**Critères de réussite** : playbook d'une page, rôles nommés, actions ordonnées par priorité, preuves définies, points de notification identifiés, débriefing avec au moins 5 actions datées.

> **À retenir**
> - Détecter suppose de **corréler** SCM, CI, registre, cloud et runtime, avec des journaux intègres et conservés.
> - Chaque alerte critique a un **propriétaire et un runbook** ; chaque playbook est **testé**.
> - En incident de supply chain : **isoler, révoquer, préserver, propager la rotation, geler les publications**.
> - Les obligations **NIS2, CRA, DORA, RGPD** se préparent à froid : rôles, modèles, contacts et qualification.
