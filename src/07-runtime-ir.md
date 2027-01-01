# Module 8 : Runtime, détection et réponse à incident

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

La prévention réduit la surface, elle ne garantit jamais qu'une charge légitime ne sera pas détournée. Une image signée peut exécuter un code compromis, un jeton volé peut servir depuis un autre pays, un mainteneur peut publier une version malveillante, une pull request de fork peut empoisonner un cache. La sécurité à l'exécution répond à trois questions : qu'est-ce qui est anormal, puis-je le prouver, que fait-on dans les quinze minutes ? Elle exige une télémétrie corrélée, des règles testées, des playbooks courts et des horloges réglementaires connues avant l'incident.

## 2. L'intuition

> **À retenir**
> - Une alerte n'a de valeur que corrélée : normalisez les champs, horodatez en UTC et reliez SCM, CI, registre, cloud et runtime.
> - Écrivez des détections à faible bruit, possédées et testées sur des cas légitimes et hostiles ; une règle sans runbook est ignorée.
> - En incident, isolez, révoquez, préservez avant d'analyser ; un jeton OIDC court peut ouvrir une session cloud durable.
> - Les délais réglementaires partent de la connaissance ou de la classification : entraînez la qualification et la rédaction à froid.
> - Tabletops, purple team et post-mortems sans blâme transforment chaque écart en détection ou en contrôle amélioré.

## 3. La construction mentale

![Carte du chapitre : Module 8 : Runtime, détection et réponse à incident](assets/parcours/07-runtime-ir.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Construire une télémétrie corrélable**
- **Écrire et tester des détections à faible bruit**
- **Playbooks : les cinq scénarios qui comptent**
- **Notifications réglementaires : connaître ses horloges avant l'incident**
- **Exercices, purple team et amélioration continue**

## 4. Le mécanisme réel

### Construire une télémétrie corrélable

Un incident de supply chain ne laisse pas un log spectaculaire, mais une traînée entre dépôt, CI, registre, cloud et runtime. Trois jours avant, une pull request de fork modifie un fichier anodin ; le jour J, un job restaure un cache inattendu, lit une variable d'environnement, demande un jeton OIDC et publie une version avec une provenance en apparence valide. Chaque source isolée paraît normale. Ce qui révèle l'attaque, c'est la **corrélation** : même acteur, même dépôt, même fenêtre, même digest.

Le pipeline de détection se construit en quatre étages qu'il faut savoir diagnostiquer séparément. La **collecte** récupère les événements à la source : audit du SCM, journaux de jobs, audit Kubernetes, journaux cloud, télémétrie réseau, EDR. La **normalisation** aligne les champs dans un schéma commun : horodatage UTC fiable, type d'acteur, dépôt, workflow, digest, adresse IP, résultat. L'**enrichissement** ajoute ce que le journal brut ignore : propriétaire du dépôt, environnement, sévérité de l'image, identité humaine derrière un jeton, correspondance entre un identifiant de run et une session cloud. La **détection** applique règles et corrélations sur une fenêtre, avec un seuil et un état. Si une alerte ne sort pas, la cause est souvent dans l'un de ces étages : connecteur arrêté, rétention source trop courte, champ absent, fenêtre mal réglée.

| Source | Signaux à surveiller | Point d'attention |
|---|---|---|
| SCM | Changements de workflow, de règles de branche, d'environnements, de webhooks, nouveaux jetons | Export d'audit continu vers le SIEM |
| CI/CD | Acteurs, ref, permissions demandées, secrets lus, caches restaurés, publications, échecs OIDC | Les logs peuvent contenir des données sensibles : accès restreint, masquage |
| Registres | Pousses inattendues, tags réécrits, suppressions, changements de propriétaire, provenance | Alerter sur les publications hors pipeline |
| Cloud | Audit du plan de contrôle, événements de sécurité, changements IAM, flux réseau | Agrégés dans un compte de logs isolé et immuable |
| Kubernetes | Audit API, événements, admission, télémétrie réseau et runtime | Corréler avec le digest d'image et le propriétaire du workload |
| Identités | Connexions SSO, MFA, nouveaux appareils, usage d'un compte de secours | Détecter les voyages impossibles et les jetons anormaux |
| Postes et endpoints | Processus, extensions IDE, installations de paquets, accès fichiers | Souvent le maillon faible : EDR et allowlist d'extensions |

Trois principes conditionnent la valeur du dispositif. L'**intégrité et la rétention** : les journaux partent en quasi-temps réel vers un système que l'attaquant ne peut ni modifier ni effacer, hors du périmètre d'identité de la production, avec une rétention qui couvre vos obligations. La **minimisation** : pas de secrets ni de données personnelles inutiles, masquage à l'ingestion et non à l'affichage, car un journal compromis ne doit pas devenir une fuite supplémentaire. La **détection as code** : règles versionnées, revues, testées et déployées par pipeline, chacune avec un propriétaire, une sévérité et une procédure de triage. La qualité prime sur la quantité : une règle qui produit deux cents alertes par jour sera ignorée. Mesurez les faux positifs, le temps de triage et la part d'alertes qui mènent à une action réelle.

### Écrire et tester des détections à faible bruit

Une règle de détection est une condition testable sur un événement, enrichie d'un contexte et suivie d'une procédure. Les outils diffèrent moins que la discipline : **Falco** observe les processus, les accès fichiers et les connexions dans les conteneurs ; **Sigma** décrit la logique indépendamment du SIEM et se convertit vers Splunk, Elastic ou KQL ; **Tetragon** ajoute l'application en ligne de politiques eBPF et un blocage. Le travail utile consiste à réduire le bruit, enrichir les alertes et router chaque cas vers un runbook.

Prenons un shell interactif dans un conteneur. La règle détecte un shell avec TTY et rapporte Pod, namespace, image, digest, processus et parent. Mais un attaquant qui exécute `sh -c` sans TTY passe sous une condition filtrée sur le TTY ; inversement, une règle trop large attrape chaque script de démarrage et chaque opération légitime. Le bon critère est souvent « processus inattendu pour ce workload » : construisez une **baseline** par application (binaire attendu, chemins d'écriture, destinations de sortie) et alertez sur l'écart. Testez chaque règle avec un cas légitime (`kubectl exec` documenté, healthcheck) et un cas hostile (shell interactif, lecture de `/proc/self/environ`, connexion externe). Vérifiez que l'agent ne perd pas d'événements sous charge et que l'alerte contient le nœud et le digest.

Pour la chaîne d'approvisionnement, la même logique s'applique aux métadonnées. Une règle Sigma peut signaler une publication de paquet interne qui ne provient pas du workflow de release attendu : elle sélectionne l'action de publication dans le namespace interne, puis exclut le cas où l'acteur est le workflow de release sur un tag de version. Elle doit être testée sur quatre scénarios au moins : publication par le workflow légitime sur un tag (silence), publication par un humain (alerte), publication par un job de pull request (alerte), paquet hors du namespace interne (silence). Ajoutez des règles pour les modifications de protection de branche, les ajouts de mainteneurs, les nouveaux webhooks et les demandes de jeton OIDC hors fenêtre de job. Sans un schéma d'événements complet (acteur, dépôt, workflow, ref, identifiant de run) ces règles ne peuvent pas répondre à « qui a fait quoi, où et quand ».

> **Piège**
> Un audit du SCM sans les champs d'acteur, de dépôt, de workflow et de référence ne permet pas de reconstituer une action. Définissez votre schéma d'événements avant de choisir l'outil de SIEM, puis testez la collecte par des requêtes réelles : latence, champs manquants, doublons.

### Playbooks : les cinq scénarios qui comptent

Un **playbook** est un document court, testé, avec des rôles, des actions ordonnées, des critères de décision et des preuves à collecter. Sa structure tient en une page : déclencheur, rôles, actions des 0-15 minutes, 15-60 minutes et 1-4 heures, preuves, escalade, notifications, critères de fin, contacts. Il ne remplace pas le jugement, mais il évite de chercher un numéro à trois heures du matin. Cinq scénarios couvrent l'essentiel des incidents DevSecOps.

**A. Jeton CI ou runner compromis.** Les symptômes sont une activité inattendue depuis un runner : appels cloud, pousses de paquets, accès secrets, publication depuis un job de pull request ou utilisation d'un jeton OIDC hors fenêtre. Dans les quinze premières minutes, désactivez les workflows concernés ou retirez le runner du service sans l'éteindre si vous voulez préserver la mémoire, puis révoquez les identités dérivées : sessions cloud, jetons de publication, PAT, secrets exposés au job. Un jeton OIDC court ne suffit pas : la session cloud qu'il a permis d'obtenir peut vivre des heures. Côté AWS, attacher une politique de révocation des sessions anciennes fonctionne, mais sa propagation prend quelques minutes et elle doit rester attachée assez longtemps ; changer la politique de confiance empêche seulement les nouvelles assomptions. Listez ensuite les persistances créées depuis l'heure de compromission (rôles, clés, utilisateurs, politiques) et vérifiez snapshots, buckets et secrets de données. Entre 15 et 60 minutes, cartographiez les permissions du jeton et cherchez toute modification hors pipeline ; entre 1 et 4 heures, gelez les publications, prévenez les mainteneurs et les registres, préparez un avis de sécurité et une version corrigée.

**B. Version malveillante publiée.** Identifiez versions, fenêtre, consommateurs via SBOM et journaux d'installation, et mécanisme d'exécution. Mettez la version en quarantaine dans le registre ou le proxy, bloquez-la dans les lockfiles, révoquez les jetons de publication et publiez un avis. Supprimer une version ne guérit pas les consommateurs touchés : considérez que tous les secrets de leurs jobs d'installation ont fuité et faites-les tourner. Cherchez hooks, workflows modifiés et paquets ajoutés, puis corrigez la cause : cache empoisonné, code non fiable au build, jeton trop large.

**C. Image compromise en production.** Confirmez le workload, le digest, le nœud et l'identité. Cordonnez le nœud, isolez le Pod par une politique réseau de quarantaine si le CNI l'applique réellement, ou supprimez-le seulement après capture. Préservez logs précédents, événements, audit, image et état du nœud ; ne détruisez pas le Pod avant d'avoir collecté. Puis analysez le chemin d'arrivée : admission contournée, registre compromis, pipeline détourné, vulnérabilité applicative, identité trop permissive. Reconstruisez depuis un digest vérifié et faites tourner les secrets.

**D. Fuite de secret ou d'identité.** Révoquez d'abord, enquêtez ensuite, nettoyez l'historique en dernier. Recherchez l'usage dans les journaux d'audit, puis faites tourner tous les secrets qui partageaient le même périmètre de confiance.

**E. Compte cloud ou cluster compromis.** Isolez l'identité et préservez un chemin d'administration de secours, cartographiez les ressources créées ou modifiées, supprimez la persistance (clés, rôles, webhooks, DaemonSets, CronJobs, webhooks d'admission), restaurez depuis des sauvegardes saines et vérifiées, puis notifiez.

```bash
kubectl cordon node-worker-2
kubectl label pod app-7f9c8d -n app quarantine=true --overwrite
aws iam attach-role-policy --role-name gha-app-release \
  --policy-arn arn:aws:iam::aws:policy/AWSRevokeOlderSessions
```

> **Règle d'or**
> Pendant les trente premières minutes, isolez, révoquez et préservez. L'analyse profonde vient après. Un incident de supply chain se propage par les identifiants : chaque minute sans rotation est une minute où l'attaquant peut publier ou lire à nouveau.

### Notifications réglementaires : connaître ses horloges avant l'incident

Les délais courent à partir de la **connaissance** de l'incident ou de sa **classification**, pas de la fin de l'analyse. Préparez les modèles, les contacts et les rôles avant : une personne d'astreinte qualifie dans les trente premières minutes, une personne rédige l'alerte initiale pendant que les techniciens contiennent, un responsable conformité valide le canal et le contenu juridique.

| Cadre | Concernés | Première échéance | Suite | Canal |
|---|---|---|---|---|
| NIS2 | Entités essentielles et importantes | Alerte précoce sous 24 h | Notification sous 72 h, rapport final sous 1 mois | CSIRT ou autorité nationale |
| CRA | Fabricants de produits avec éléments numériques | Alerte précoce sous 24 h | Notification sous 72 h ; rapport final 14 jours après correctif pour une vulnérabilité exploitée, 1 mois pour un incident grave | Plateforme ENISA transmise au CSIRT |
| DORA | Entités financières et prestataires TIC critiques | Notification initiale dans les 4 h suivant la classification, et au plus tard 24 h après la connaissance | Rapport intermédiaire à 72 h, rapport final sous 1 mois | Autorité compétente |
| RGPD | Violation de données personnelles | 72 h pour notifier l'autorité, sauf risque improbable | Information des personnes si risque élevé, registre interne dans tous les cas | CNIL ou autorité nationale |
| AI Act | Selon le rôle et l'échéancier applicable | Selon les obligations du système et de l'acteur | — | Autorités nationales ou Bureau IA |

Le piège est de confondre les points de départ. Pour DORA, les 4 heures partent de la classification comme incident majeur, tandis que le plafond de 24 heures part de la connaissance : si la qualification traîne, le plafond peut devenir contraignant avant les 4 heures. Exemple : détection à 10 h 05, classification à 11 h 20, notification initiale au plus tard à 15 h 20 et de toute façon avant 10 h 05 le lendemain. Pour NIS2 et le CRA, l'alerte de 24 heures part de la connaissance de l'incident significatif ou de la vulnérabilité activement exploitée. Ouvrez une fiche dès le premier signal et notez l'heure de connaissance, l'heure de qualification et la décision de notifier. Le premier rapport n'a pas à contenir la cause racine : il doit être factuel, daté et cohérent avec ce que vous savez. Un événement peut relever de plusieurs cadres (par exemple RGPD, NIS2 et CRA pour une violation de données due à un incident de supply chain) : désignez un responsable qui maintient la cohérence des faits entre les canaux.

### Exercices, purple team et amélioration continue

La préparation se vérifie par des exercices. Un **tabletop** de quatre-vingt-dix minutes réunit technique, juridique, communication et direction autour d'un scénario réaliste : par exemple un paquet interne compromis qui exfiltre des jetons : et teste décisions, rôles et délais, pas les outils. Faites-le au moins deux fois par an en faisant tourner les rôles. Un exercice **purple team** confronte des attaques scénarisées à la détection et à la réponse : le résultat attendu est une détection nouvelle ou améliorée, pas seulement un rapport. Les entités concernées par DORA ajoutent des TLPT encadrés par les autorités. Après chaque événement ou exercice, un **post-mortem sans blâme** produit chronologie, contrôles manquants ou efficaces, actions avec propriétaire et échéance, et mise à jour des playbooks et règles. Un incident sans mise à jour des détections se reproduira.

Mesurez ce qui progresse réellement : temps de détection, temps de confinement, délai de rotation des secrets, délai de publication d'un avis et de notification, part des alertes ayant conduit à une action, couverture des scénarios testés, temps de restauration et fraîcheur des playbooks. Un compte rendu de tabletop utile tient en une page : scénario, participants, chronologie horodatée des décisions, écarts constatés (par exemple « la révocation des sessions cloud a pris 45 minutes faute de commande connue »), cinq à dix actions datées et une date de re-test. Sans actions datées, l'exercice est du théâtre.

## 5. L'application

**Objectifs du chapitre**

- Concevoir une télémétrie de sécurité exploitable : sources, normalisation, corrélation, conservation, intégrité.
- Écrire des détections à faible bruit (Falco, Sigma, requêtes SIEM) et les relier à des procédures.
- Conduire la réponse à incident sur les scénarios de supply chain et de runtime : jeton CI volé, paquet malveillant, image compromise, secret fuité, compte cloud ou cluster compromis.
- Maîtriser les obligations de notification (NIS2, CRA, DORA, RGPD, AI Act) et les intégrer dans un playbook avec des horloges.
- Organiser des exercices sur table, des exercices purple team et une boucle d'amélioration continue.
- Produire dans le TP un playbook d'une page, animer un exercice sur table et écrire une détection testable.

**Mise en pratique guidée**

- **8.5 TP 8 : Playbook, exercice sur table et détection** — produire un playbook testable, animer un exercice de 60 à 90 minutes, et écrire des détections vérifiées sur des cas positifs et négatifs.
  - Étapes : Partie 1 : Playbook « jeton de publication volé » (30 min, en binôme)

## 6. La vérification

1. Pourquoi la corrélation entre SCM, CI, registre et runtime est-elle indispensable pour détecter une attaque de supply chain ?
2. Pourquoi les journaux de sécurité doivent-ils être stockés dans un compte ou un système que l'attaquant ne peut pas modifier ?
3. Quelles sont les trois premières actions face à une compromission de runner, et pourquoi dans cet ordre ?
4. Pourquoi un jeton OIDC éphémère ne suffit-il pas à limiter l'impact après une compromission ?
5. En quoi un playbook diffère-t-il d'un plan de continuité ou d'un document juridique ? Que doit-il contenir ?
6. Expliquez l'horloge DORA : quand court le délai de 4 h et quand court celui de 24 h ?
7. Quels sont les deux délais de rapport au CRA après une vulnérabilité activement exploitée ou un incident grave ?
8. Pourquoi un tabletop doit-il produire des actions datées, et pourquoi les règles de détection doivent-elles être testées sur des cas négatifs ?

<details>
<summary>Réponses</summary>

1. Parce que l'attaque se déroule en plusieurs étapes et systèmes (PR, cache, release, publication, consommation) :
    - Chaque source ne voit qu'un fragment, et sans corrélation (même acteur, même `run_id`, même dépôt, même fenêtre temporelle) on ne reconstitue pas la chaîne ni l'ampleur.

2. Parce qu'un administrateur compromis ou un attaquant avec les mêmes droits pourrait supprimer ou altérer les journaux pour effacer ses traces.
    - Le stockage doit être en écriture seule, avec verrouillage d'objet et rétention conforme, dans un périmètre d'identité séparé.

3. Isoler (désactiver workflows/runner), révoquer (identités et sessions dérivées), préserver (logs, mémoire, disque, artefacts).
    - On isole pour arrêter la propagation, on révoque pour invalider ce que l'attaquant peut déjà faire, on préserve pour pouvoir enquêter et prouver.

4. Parce que le jeton permet d'obtenir une session cloud ou un jeton de publication de plus longue durée :
    - L'attaquant peut exfiltrer des secrets, créer des identités ou publier avant l'expiration.
    - Il faut révoquer les sessions dérivées et les secrets exposés.

5. Un playbook est un mode opératoire court, testé, orienté action, avec rôles, commandes, critères de décision, preuves et notifications.
    - Il ne remplace ni les obligations légales ni la stratégie de continuité, mais il les rend exécutables sous stress.

6. Le délai de 4 h court à partir de la **classification** de l'incident comme majeur :
    - Le délai de 24 h court à partir de la **connaissance** de l'incident.
    - La notification initiale doit intervenir au plus tard au premier des deux termes.

7. Pour le CRA : alerte précoce sous 24 h, notification sous 72 h, puis rapport final sous 14 jours après correctif/mitigation disponible pour une vulnérabilité exploitée, ou sous 1 mois pour un incident grave.

8. Parce qu'un tabletop sans actions datées ne change rien :
    - Les actions transforment les constats en améliorations mesurables.
    - Les cas négatifs vérifient que la règle ne déclenche pas sur des activités légitimes, ce qui préserve la confiance dans les alertes et évite la fatigue.


> **À retenir**
> - Détecter suppose de **corréler** SCM, CI, registre, cloud et runtime, avec des journaux intègres et conservés.
> - Chaque alerte critique a un **propriétaire et un runbook** ; chaque playbook est **testé**.
> - En incident de supply chain : **isoler, révoquer, préserver, propager la rotation, geler les publications**.
> - Les obligations **NIS2, CRA, DORA, RGPD** se préparent à froid : rôles, modèles, contacts et qualification.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Concevoir une télémétrie de sécurité exploitable : sources, normalisation, corrélation, conservation, intégrité.
> - Écrire des détections à faible bruit (Falco, Sigma, requêtes SIEM) et les relier à des procédures.
> - Conduire la réponse à incident sur les scénarios de supply chain et de runtime : jeton CI volé, paquet malveillant, image compromise, secret fuité, compte cloud ou cluster compromis.
> - Maîtriser les obligations de notification (NIS2, CRA, DORA, RGPD, AI Act) et les intégrer dans un playbook avec des horloges.
> - Organiser des exercices sur table, des exercices purple team et une boucle d'amélioration continue.
> - Produire dans le TP un playbook d'une page, animer un exercice sur table et écrire une détection testable.

**Durée** : 4 h · **Prérequis** : Modules 2, 4, 6 · **TP associé** : TP 8.

## 8.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 2, 4 et 6, Linux (processus, `/proc`, réseau, journaux), Kubernetes (audit, événements, Pods), notions de logs centralisés et d'enquête.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Prévention / détection** | Empêcher une action / savoir qu'elle a eu lieu ou est en cours | Une prévention contournée doit rester visible ; l'absence d'alerte n'est pas absence d'activité |
> | **Télémétrie** | Sources d'observation : audit API, syscalls, réseau, métriques, logs applicatifs | Des sources non horodatées de façon fiable ne se corrèlent pas |
> | **Baseline** | Comportement normal documenté d'une charge ou d'un utilisateur | Une baseline figée devient obsolète après un déploiement |
> | **Règle de détection** | Condition testable sur un événement, avec seuil, contexte et niveau | Une règle sans propriétaire ni procédure de triage est inutilisable |
> | **Faux positif / faux négatif** | Alerte injustifiée / événement manqué | Trop de faux positifs entraîne la fatigue d'alerte et masque les vrais incidents |
> | **MITRE ATT&CK** | Base de techniques adverses organisées par tactique | Couvrir des techniques sans les relier à vos actifs ne mesure pas votre risque |
> | **IoC / TTP** | Indicateur technique (hash, IP, domaine) / tactique, technique, procédure | Les IoC expirent vite ; les TTP sont plus durables et guident la chasse |
> | **Incident** | Événement confirmé affectant confidentialité, intégrité ou disponibilité | Un « presque incident » doit être qualifié et documenté |
> | **Qualification / triage** | Évaluer gravité, périmètre, preuves et priorité d'action | Confondre alerte et incident brule du temps et des ressources |
> | **Confinement** | Limiter la propagation sans détruire les preuves (isolation réseau, cordon, révocation) | Supprimer/redémarrer un Pod peut effacer la mémoire et les logs utiles |
> | **Préservation des preuves / chaîne de custody** | Collecte horodatée, hashée et traçable des preuves | Une preuve copiée sans métadonnées ni journal d'accès est contestable |
> | **Éradication / rétablissement** | Retirer la cause / restaurer un service sain vérifié | Restaurer sans vérifier la persistance réintroduit la compromission |
> | **Postmortem sans blâme** | Analyse des causes, de la détection et des actions correctives | Un postmortem sans action datée et testée est un récit |
> | **Playbook** | Procédure concise : déclencheur, rôles, actions, critères de sortie, preuves | Un playbook trop long est inutilisable sous stress |
> | **Exercice sur table / purple team** | Simulation de scénario / collaboration attaque-détection | Un exercice sans mesure des délais et des manques ne produit pas d'amélioration |
> | **Notification réglementaire** | Obligation d'informer autorités/clients dans des délais définis (RGPD, NIS2, DORA, sectoriel) | Le délai court souvent dès la connaissance raisonnable de l'incident, pas de l'analyse complète |
>
> **Analogie de départ** : la prévention est la serrure, la détection est l'alarme, l'investigation est la scène de crime, le playbook est la procédure des pompiers, le postmortem est l'enquête qui change les normes de construction. Le confinement est une porte coupe-feu : elle arrête le feu sans asperger d'eau les pièces à conviction.
>
> **Cycle pas à pas** : 1) préparer (rôles, contacts, accès, logs) ; 2) détecter et qualifier (que sait-on, avec quelle certitude ?) ; 3) préserver et confiner ; 4) éradiquer et restaurer ; 5) notifier selon la matrice légale ; 6) postmortem et amélioration testée. À chaque étape, écrivez l'heure, la décision et la preuve.

La sécurité runtime part d'une distinction entre **prévention** et **détection**. Les contrôles préventifs (admission, RBAC, NetworkPolicy, images signées, moindre privilège) réduisent la surface, mais une application légitime peut être compromise et agir avec ses droits. La détection observe les comportements : processus, syscalls, connexions, écritures, accès aux secrets et à l'API, et compare à une **baseline** pour distinguer l'activité normale de l'anomalie.

La **détection engineering** consiste à écrire des règles actionnables, à les tester, à mesurer leur taux de faux positifs et à les maintenir. Les signaux viennent de sources complémentaires : journaux d'audit Kubernetes, événements, journaux applicatifs et réseau, agents eBPF/Falco, métriques. Les référentiels comme **MITRE ATT&CK** aident à couvrir les techniques plutôt qu'à empiler des règles isolées. Une alerte doit avoir un propriétaire, un contexte, un seuil et une procédure de triage.

La **réponse à incident** suit un cycle : préparation, détection, qualification, confinement, collecte de preuves, éradication, restauration, postmortem. Il faut préserver les preuves avant de supprimer ou redémarrer, révoquer les identités compromises, isoler les charges et communiquer avec les parties prenantes. L'immutabilité des conteneurs et des nœuds facilite la récupération, mais elle n'excuse pas l'absence de sauvegardes et de tests de restauration. Le module entraîne à un exercice complet, de la télémétrie au rapport d'incident.

## 8.1 « Shift right » : détecter ce qui passe les contrôles

Les contrôles préventifs échouent toujours quelque part : une image signée saine exécute une charge compromise, un jeton volé est utilisé depuis un pays inattendu, un mainteneur légitime publie une version malveillante, une PR de fork empoisonne un cache. La sécurité à l'exécution consiste à répondre à trois questions : **qu'est-ce qui est anormal ?**, **est-ce que je peux le prouver ?**, **que fait-on dans les 15 minutes ?**

Un incident de supply chain moderne ne laisse pas un seul log spectaculaire. Il laisse une **traînée** répartie entre le SCM, la CI, le registre, le cloud et le runtime :

| Temps | Signal | Source | Ce qu'il faut avoir pour le voir |
|---|---|---|---|
| J-3 | PR de fork avec un titre ou un fichier suspect | SCM (audit, events, logs de workflow) | Journalisation des métadonnées de PR et des modifications de fichiers |
| J-3 | Workflow `pull_request_target` déclenché, cache écrit | CI (logs de job, audit des actions, métriques de cache) | Logs de workflow exportés, inventaire des caches, alerte sur `pull_request_target` |
| J | Job de release restaure un cache inattendu | CI | Logs de restauration de cache et comparaison des clés |
| J | Processus lit `/proc/<pid>/mem` ou `/proc/self/environ` | Runtime (Falco, eBPF) | Règle d'accès aux environnements/mémoire de processus |
| J | Jeton OIDC demandé et utilisé pour publier | SCM/registre | Audit des demandes OIDC, journaux de publication |
| J | Version publiée par le workflow légitime avec provenance valide | Registre | Comparaison au diff attendu, métadonnées de version, alertes sur publication inattendue |
| J+ | Consommateurs installent la version malveillante | Endpoint, CI des consommateurs | Télémétrie des postes/runners, logs d'installation, sondes réseau |

La détection consiste à **relier ces signaux** et à les transformer en alertes avec un propriétaire et une procédure. Sans corrélation, chaque signal est un événement isolé que personne ne regarde.

Le pipeline de détection se construit en quatre étages qu'il faut distinguer pour diagnostiquer pourquoi une alerte ne sort pas. La **collecte** récupère les événements à la source (export d'audit SCM, logs de jobs, audit Kubernetes, télémétrie réseau, EDR) ; si un connecteur ne tourne pas ou si la rétention source est trop courte, l'événement est perdu avant d'arriver au SIEM. La **normalisation** met les champs dans un schéma commun (horodatage UTC, type d'acteur, dépôt, workflow, digest, adresse IP, résultat) ; sans cela, une requête multi-source devient impossible. L'**enrichissement** ajoute le contexte qui manque au journal brut : propriétaire du dépôt, environnement, sévérité de l'image, identité humaine derrière un jeton, correspondance entre un `run_id` CI et une session cloud. La **détection** applique des règles et des corrélations sur une fenêtre, avec un seuil et un état. Exemple de requête mentale : « une session cloud issue d'un rôle de release a été ouverte dans les 10 minutes suivant un job déclenché par `pull_request` sur le même dépôt » combine trois sources et détecte un vol de jeton que chaque source seule ne signale pas. Pensez aussi aux angles morts : les logs de jobs peuvent être purgés après quelques jours, les résolveurs DNS ne sont pas toujours collectés, et un attaquant qui reste dans les limites d'usage normales ne déclenche aucun seuil. Mesurez la latence d'ingestion et faites des tests de bout en bout (un événement synthétique doit arriver dans l'alerte) plutôt que de supposer que le connecteur fonctionne.

### Sources de télémétrie à couvrir

| Source | Événements clés | Remarques |
|---|---|---|
| Fournisseur SCM (GitHub/GitLab) | Changements de workflows, de règles de branche, d'environnements, d'accès, de webhooks, nouvelles clés/PAT, exports d'audit | Journal d'audit exporté en continu vers le SIEM, alertes sur événements critiques |
| CI/CD | Débuts/fins de jobs, acteurs, ref, permissions demandées, secrets lus, publications, artefacts, échecs d'OIDC, restaurations de cache | Les logs de jobs peuvent contenir des données sensibles : accès restreint et masquage |
| Registres | Pousses d'images/paquets, dépassement de tags, suppression, changements de propriétaires, provenance | Alertes sur pousses inattendues, tags réécrits, paquets hors pipeline |
| Cloud | Journaux d'audit du plan de contrôle, événements de sécurité (GuardDuty/SCC/Defender), flux réseau, changements IAM | Agrégés dans un compte de logs isolé, immuables |
| Kubernetes | Audit API server, événements, logs de contrôleurs, télémétrie réseau (Cilium), runtime (Falco/Tetragon), admission | Corréler avec les métadonnées de workload et le digest d'image |
| Identités | Connexions SSO, MFA, échecs, création de jetons, usage de bris de glace | Détection des voyages impossibles et des nouveaux appareils |
| Applicatif | Événements d'authentification, autorisation, erreurs, accès aux données, WAF | Format structuré, sans secrets ni PII inutiles |
| Endpoint / poste développeur | Processus, extensions IDE, accès fichiers sensibles, installations de paquets | Souvent le maillon faible ; EDR et allowlist d'extensions |

### Principes de conception

- **Centraliser et corréler** : un SIEM ou un lac de données de sécurité, avec un modèle de temps commun (NTP fiable, UTC, identifiants de corrélation comme `run_id`, `workflow_ref`, `digest`, `pod_uid`, `repository_id`). Sans corrélation entre SCM, CI, registre et cloud, une attaque de supply chain est un ensemble d'événements isolés.
- **Intégrité et rétention** : journaux envoyés en quasi-temps réel vers un compte/système non modifiable par l'attaquant (écriture seule, verrouillage d'objet, rétention conforme). Conservez le journal d'audit du SCM et de la CI au moins plusieurs mois (souvent 12 mois ou plus selon les obligations). Un attaquant qui obtient un accès administrateur cherchera d'abord à effacer les journaux : le compte de logs ne doit pas être dans le même périmètre d'identité que la production.
- **Minimisation** : ne journalisez pas de secrets, de jetons ni de données personnelles inutiles. Un journal compromis ne doit pas devenir une fuite supplémentaire. Masquez les champs sensibles à l'ingestion, pas seulement à l'affichage.
- **Détection as code** : règles versionnées, testées, revues, déployées par pipeline (Sigma, Falco, requêtes SIEM). Chaque détection a un propriétaire, un cas d'usage, un niveau de sévérité et une procédure.
- **Qualité avant quantité** : une règle qui produit 200 alertes par jour sera ignorée. Mesurez le taux de faux positifs, le temps de triage et le taux d'alertes ayant conduit à une action. Coupez ou ajustez les règles qui ne servent pas.

### Exemple de règle Falco

```yaml
- rule: Shell interactif dans un conteneur applicatif
  desc: Détecte le lancement d'un shell avec TTY dans un conteneur
  condition: spawned_process and container and proc.name in (bash, sh, dash, zsh) and proc.tty != 0
  output: >-
    Shell dans un conteneur (user=%user.name pod=%k8s.pod.name ns=%k8s.ns.name
    image=%container.image.repository digest=%container.image.digest
    proc=%proc.name cmdline=%proc.cmdline parent=%proc.pname)
  priority: WARNING
  tags: [container, shell]
```

Les règles par défaut de Falco couvrent déjà de nombreux comportements (shell, écriture de binaires, accès à `/etc`, `setuid`, montage, etc.). L'essentiel du travail consiste à **réduire le bruit** (règles par namespace/application, exceptions justifiées), **enrichir le contexte** (digest d'image, identité, propriétaire) et **router** chaque alerte vers une procédure. Une alerte qui n'a pas de runbook est une alerte qui sera ignorée.

Une règle Falco s'évalue sur des événements noyau enrichis par le contexte du conteneur : l'agent doit identifier le processus, son conteneur, son Pod et son namespace. Une règle qui ne précise pas le namespace ou l'image déclenchera sur les opérateurs système et les jobs de maintenance, au point de masquer une vraie alerte. Testez chaque règle avec un comportement légitime (un `kubectl exec` documenté, un healthcheck qui lit un fichier) et un comportement hostile (shell interactif, lecture de `/proc/self/environ`, connexion vers une IP externe). Notez les limites du déclencheur : un attaquant qui exécute `sh -c` sans TTY ne déclenche pas une règle filtrée sur `proc.tty != 0` ; inversement, une règle trop large attrape chaque script de démarrage. Pour les charges utiles automatiques, le critère n'est pas « shell ou pas » mais « processus inattendu pour ce workload » : construisez une petite baseline par application (binaire attendu, chemins d'écriture, destinations de sortie) et laissez l'alerte sur l'écart. Enfin, vérifiez que l'agent ne perd pas d'événements sous charge (tampons saturés, drop) et que les métadonnées de l'alerte permettent de retrouver le nœud et le digest : une alerte sans contexte coûte plus de temps qu'elle n'en fait gagner.

### Exemple de règle Sigma : publication hors workflow de release

Sigma est un format de règle indépendant du SIEM, convertible vers Splunk, Elastic, Sentinel/KQL, etc. Exemple pour une publication de paquet interne hors du workflow de release attendu :

```yaml
title: Publication de paquet interne hors workflow de release
id: 3f1c2a9e-7b6d-4e2f-9a11-5c0d8e7b4a21
status: experimental
description: Une publication sur le registre interne n'est pas attribuée au workflow de release attendu.
logsource:
  product: acme_registry      # logsource personnalisée, à mapper sur vos champs SIEM
  service: publish
detection:
  selection:
    action: package_publish
    package.name|startswith: "@acme/"
  filter_release:
    actor.type: "github-actions"
    actor.workflow: "release.yml"
    actor.ref|startswith: "refs/tags/v"
  condition: selection and not filter_release
falsepositives:
  - Publication manuelle de secours annoncée et approuvée
level: high
tags:
  - attack.t1195.002
  - attack.defense_evasion
```

Testez la logique sur quatre cas : publication par le workflow de release sur tag `v1.4.2` (ne doit pas alerter), publication par un humain (alerte), publication par un job de PR (alerte), publication d'un paquet hors namespace `@acme/` (ne doit pas alerter). Ajoutez une règle pour les modifications de protection de branche et les ajouts de mainteneurs :

```yaml
title: Modification d'une protection de branche
id: 9b2e4d77-1c3a-4f0e-8d55-6a7b9c0d1e2f
status: experimental
description: Un acteur a modifié ou contourné une règle de protection de branche.
logsource:
  product: github
  service: audit
detection:
  selection:
    action|startswith: "protected_branch."
  condition: selection
level: high
falsepositives:
  - Changement de gouvernance planifié et documenté
```

> **Piège**
> Les journaux d'audit ne sont complets que si vous collectez les bons champs. Un audit GitHub sans `actor`, `repository`, `workflow_ref`, `run_id` et `ref` ne permet pas de répondre à « qui a fait quoi, dans quel workflow, sur quelle référence ? ». Définissez votre schéma d'événements avant de choisir l'outil, et testez la collecte par des requêtes réelles (temps de latence, champs manquants, doublons).

## 8.2 Playbooks : les cinq scénarios qui comptent

Un playbook est un document court, testé, avec des rôles, des actions ordonnées, des critères de décision et des preuves. Il ne remplace pas le jugement, mais il évite de chercher un numéro de téléphone à 3 h du matin. Structure type : **déclencheur, rôles, 10 premières actions (0-15 min, 15-60 min, 1-4 h), preuves, escalade, notifications, critères de fin, contacts**.

### Scénario A : Jeton CI/runner compromis

**Symptômes** : activité inattendue depuis un runner (appels cloud, pousses de paquets, accès secrets), jeton OIDC utilisé hors fenêtre de job, nouveau processus ou connexion sortante inconnue dans un job, publication déclenchée par un job de PR.

**Horloge 0-15 min : isoler et préserver** :

1. Désactiver les workflows concernés ou suspendre le runner (`gh api -X PUT repos/acme/app/actions/workflows/release.yml/disable` ; sur un runner auto-hébergé, le retirer du service sans l'éteindre si possible pour préserver la mémoire).
2. Révoquer les identités dérivées : sessions cloud issues du jeton OIDC (attacher une politique de révocation ou modifier la politique de confiance du rôle pour invalider les sessions), jetons de publication, PAT, secrets présents dans le job. Un jeton OIDC éphémère ne suffit pas : la session cloud qu'il a permis d'obtenir peut durer des heures.
3. Préserver : snapshot disque/mémoire du runner si possible, journaux du job, journaux cloud/SCM/registre, artefacts produits, liste des secrets exposés à ce job (variables d'environnement, volumes montés, fichiers de credentials).

```bash
# Exemple : invalider les sessions d'un rôle AWS via la politique gérée de révocation
aws iam attach-role-policy --role-name gha-app-release \
  --policy-arn arn:aws:iam::aws:policy/AWSRevokeOlderSessions
# Exemple : désactiver une clé d'accès (si des clés statiques existent encore)
aws iam update-access-key --user-name ci-deploy --access-key-id AKIA... --status Inactive
```

La révocation d'une session AWS mérite un mot d'explication, car l'action intuitive (« supprimer le rôle » ou « changer la politique de confiance ») ne suffit pas toujours. Les identifiants STS déjà émis restent valides jusqu'à leur expiration ; attacher une politique qui refuse les requêtes dont `aws:TokenIssueTime` est antérieur à l'heure de l'incident (c'est le principe de `AWSRevokeOlderSessions`) invalide les sessions existantes, mais la propagation peut demander quelques minutes et la politique doit rester attachée assez longtemps pour couvrir la durée maximale des sessions. Changer la politique de confiance empêche de nouvelles assomptions mais n'annule pas les sessions en cours. Si l'attaquant a utilisé la session pour créer un autre rôle, une clé d'accès ou un utilisateur, révoquer le rôle d'origine ne supprime pas ces persistances : il faut lister les événements `CreateRole`, `CreateAccessKey`, `CreateUser`, `AttachRolePolicy` et `PutRolePolicy` depuis l'heure de la compromission, puis les traiter un par un. Vérifiez aussi les ressources de données (snapshots partagés, politiques de bucket, clés KMS) et les secrets stockés dans Systems Manager ou Secrets Manager, car une session avec les droits de lecture peut les avoir exfiltrés sans laisser de trace au-delà des journaux d'audit. Enfin, un jeton OIDC volé peut être échangé contre une session cloud, mais il peut aussi être utilisé pour lire Vault ou un registre : révoquez toutes les identités dérivées, pas seulement celle qui a déclenché l'alerte.

**Horloge 15-60 min : évaluer la propagation** :

- Quels registres, dépôts, rôles cloud, coffres et clusters étaient accessibles depuis ce runner ? Lister les permissions du jeton et des identités cloud associées.
- Chercher des pousses ou modifications non autorisées : nouvelles versions de paquets, tags d'images, releases, modifications de workflows, webhooks, clés SSH, PAT, membres ajoutés, rôles IAM créés.
- Comparer les artefacts publiés aux builds attendus : digests, SBOM, diff de contenu, provenance. Une provenance valide ne prouve pas l'absence de compromission (Module 5).

**Horloge 1-4 h : contenir la publication** :

- Geler les publications du dépôt et des registres concernés ; contacter les mainteneurs et les registres si des versions malveillantes ont été publiées ; préparer un avis de sécurité et une version corrigée.
- Identifier les consommateurs des versions suspectes via les SBOM et les journaux d'installation ; prioriser les organisations exposées.

### Scénario B : Version malveillante publiée (dépendance ou paquet interne)

**Symptômes** : alerte d'un registre ou d'un chercheur, comportement anormal à l'installation, publication inattendue depuis votre pipeline, script d'installation modifié.

1. **Identifier l'ampleur** : versions et écosystèmes concernés, fenêtre temporelle, consommateurs (SBOM, journaux d'installation, registres internes), mécanisme d'exécution (script d'installation, import, binaire, charge utile distante).
2. **Bloquer** : quarantaine dans le registre privé/proxy, blocage de version dans les lockfiles, révocation des jetons de publication, désactivation du trusted publishing si le workflow est suspect. Publier un avis de sécurité et, dans la mesure du possible, déprécier/yanker les versions fautives. Attention : supprimer une version ne supprime pas l'infection chez les consommateurs déjà touchés.
3. **Éradiquer côté consommateurs** : les runners et postes touchés ont probablement exposé leurs secrets (variables d'environnement, fichiers de credentials, jetons). Faire tourner **tous** les secrets présents pendant l'exécution : npm, PyPI, cloud, Vault, SSH, Kubernetes, variables CI. Rechercher la persistance (hooks, workflows modifiés, clés ajoutées, packages installés).
4. **Revoir la chaîne** : le workflow de publication a-t-il exécuté du code non fiable ? Le cache a-t-il été empoisonné ? Les jetons étaient-ils trop larges ? Le délai d'adoption a-t-il été respecté ? Le registre interne a-t-il appliqué une quarantaine ?
5. **Publier et prouver** : version corrigée signée, attestation de provenance, SBOM; communication aux clients et aux autorités si le CRA s'applique.

### Scénario C : Image compromise ou charge malveillante en production

**Symptômes** : alerte d'admission contournée, signature invalide, alerte Falco (shell, minage, connexion sortante), pic d'erreurs, comportement cryptographique anormal, tentative d'accès à l'API Kubernetes.

1. **Confirmer** : identifier le workload, le digest, le nœud, l'identité, l'heure de démarrage, les signaux réseau. Vérifier que l'image correspond au digest attendu et que la signature/provenance est valide ; si l'admission a été contournée, chercher la faille dans le webhook ou dans un compte administrateur.
2. **Contenir** : cordonner le nœud concerné (`kubectl cordon <node>`), isoler le Pod par une politique réseau de quarantaine (ou supprimer le Pod s'il est stateless, après capture), révoquer les identifiants de charge de travail (jetons projetés, credentials cloud), bloquer la sortie réseau du namespace.
3. **Préserver** : logs du Pod (y compris logs précédents), événements Kubernetes, journaux d'audit, capture réseau si nécessaire, image et SBOM, état du nœud (snapshot disque, mémoire si possible). Ne détruisez pas le Pod avant d'avoir collecté les preuves.
4. **Analyser** : comment l'image est-elle arrivée là ? Signature non vérifiée ? Registre compromis ? Pipeline détourné ? Vulnérabilité applicative exploitée ? Identité de workload trop permissive ? Le Pod a-t-il appelé l'API Kubernetes ou le cloud ?
5. **Reconstruire** : redéployer à partir d'un digest vérifié, rotation des secrets, surveillance renforcée, revue des politiques d'admission et de réseau.

```bash
# Contention et préservation (exemple ; adapter les noms)
kubectl cordon node-worker-2
kubectl label pod app-7f9c8d -n app quarantine=true --overwrite
kubectl apply -n app -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: quarantaine
  namespace: app
spec:
  podSelector:
    matchLabels: {quarantine: "true"}
  policyTypes: [Ingress, Egress]
  ingress: []
  egress: []
EOF
kubectl logs -n app app-7f9c8d --previous > pod-app-previous.log
kubectl get events -n app --sort-by=.lastTimestamp > events-app.txt
kubectl get pod -n app app-7f9c8d -o yaml > pod-app.yaml
```

Chaque geste de contention a un effet précis et une limite. `kubectl cordon` empêche le scheduler de placer de nouveaux Pods sur le nœud mais laisse le Pod suspect tourner et continuer à communiquer ; il faut donc appliquer la politique réseau de quarantaine **si le CNI l'applique réellement**, ou supprimer le Pod après capture. Le label `quarantine=true` n'isole rien à lui seul : il sélectionne la politique, et la politique n'a d'effet que sur un CNI compatible (voir Module 6). Supprimer le Pod détruit ses couches éphémères et possiblement la seule preuve en mémoire ; si l'attaquant a utilisé une charge en mémoire ou des fichiers dans `emptyDir`, faites un snapshot du nœud ou collectez les processus avant. Côté preuve, `kubectl logs --previous` ne fonctionne que si le conteneur a redémarré ; pour un conteneur encore vivant, copiez les journaux avant suppression. Recueillez aussi les événements d'admission et les journaux du webhook : si l'image ne correspond pas au digest signé, la question est de savoir si l'admission a été contournée par un compte privilégié, désactivée ou si le digest a été remplacé dans le manifeste par un `docker pull` ultérieur. Ne redémarrez pas le nœud avant d'avoir décidé ce que vous voulez préserver ; un redémarrage efface la mémoire et peut compliquer l'analyse, même s'il est parfois nécessaire pour éradiquer une persistance au niveau du nœud.

`kubectl drain` peut supprimer des Pods et des données éphémères : ne l'utilisez qu'après avoir décidé ce que vous voulez préserver, et jamais comme première action réflexe sur un nœud suspect.

### Scénario D : Fuite de secret ou d'identité

Voir Module 2 : **révoquer d'abord, enquêter ensuite, nettoyer l'historique en dernier**. Ajoutez la recherche d'usage dans les journaux d'audit (dates, IP, user-agent, opérations), la notification aux propriétaires des systèmes concernés, et la rotation de tous les secrets qui partageaient le même périmètre de confiance (un secret peut en entraîner d'autres : clés de déploiement, webhooks, connexions de base, jetons cloud). Documentez l'incident et la rotation dans un registre.

### Scénario E : Compromission de compte cloud ou de cluster

1. **Isoler** : révoquer les sessions, désactiver les clés, bloquer l'identité compromise, restreindre la politique réseau du compte/cluster, préserver l'accès de l'équipe d'incident via un chemin de bris de glace.
2. **Cartographier** : quelles ressources ont été créées, modifiées, exfiltrées ? Nouveaux rôles, clés, utilisateurs, règles de pare-feu, buckets, snapshots, webhooks, DaemonSets, CronJobs, admission webhooks ?
3. **Éradiquer** : supprimer la persistance (clés, rôles, webhooks, workloads, DaemonSets, admission webhooks, CronJobs), faire tourner les secrets.
4. **Restaurer** : depuis des sauvegardes saines vérifiées, pas depuis des snapshots potentiellement compromis. Testez la restauration avant de basculer la production.
5. **Notifier** : selon la matrice réglementaire (section 8.3).

> **Règle d'or**
> Pendant les 30 premières minutes, privilégiez **isoler, révoquer, préserver**. Les analyses profondes viennent après. Un incident de supply chain se propage par les identifiants : chaque minute sans rotation est une minute où l'attaquant peut pousser une nouvelle version malveillante.

## 8.3 Notifications réglementaires : la matrice à connaître

Les délais courent à partir de la **connaissance** de l'incident ou de sa **classification**. Préparez les modèles, les contacts et les rôles **avant** l'incident. Trois règles pratiques : une personne d'astreinte **qualifie** l'incident dans les 30 premières minutes ; une personne chargée de la **rédaction** prépare l'alerte initiale pendant que les techniciens contiennent ; un **responsable conformité** valide le canal et le contenu juridique.

| Cadre | Qui est concerné | Première échéance | Suite | Canal |
|---|---|---|---|---|
| **NIS2** (entités essentielles/importantes) | Selon transposition nationale ; 24 des 27 États membres avaient transposé en décembre 2026 ; paquet simplification du 20 janvier 2026 à surveiller | **Alerte précoce sous 24 h** | Notification d'incident sous **72 h**, rapport final sous **1 mois** (et rapport intermédiaire sur demande) | CSIRT national / autorité compétente |
| **CRA** (fabricants de produits avec éléments numériques) | Vulnérabilités activement exploitées et incidents graves ; en vigueur depuis le 10 décembre 2024, signalement depuis le **11 septembre 2026**, application complète le **11 décembre 2027** | **Alerte précoce sous 24 h** | Notification sous **72 h** ; rapport final **14 jours** après correctif/mitigation disponible pour une vulnérabilité exploitée, **1 mois** pour un incident grave | Plateforme unique de signalement d'ENISA (transmise au CSIRT) |
| **DORA** (entités financières et prestataires TIC critiques) | Incidents TIC majeurs ; applicable depuis le 17 janvier 2025 ; RTS signalement : Règlement délégué (UE) 2025/301, applicable le 12 mars 2025 | Notification initiale **dans les 4 h suivant la classification** et au plus tard **24 h après la connaissance** | Rapport intermédiaire sous **72 h** après la notification initiale ; rapport final sous **1 mois** après le rapport intermédiaire | Autorité compétente |
| **RGPD** | Violation de données personnelles | **72 h** pour notifier l'autorité de contrôle (sauf risque improbable) | Notification aux personnes concernées si risque élevé ; documentation interne dans tous les cas (registre des violations) | CNIL ou autorité nationale |
| **AI Act** | Selon les rôles et les obligations applicables ; GPAI depuis le 2 août 2025 ; application générale/transparence art. 50 et pouvoirs d'exécution au 2 août 2026 ; AI Omnibus (UE) 2026/1744 en vigueur le 27 juillet 2026 ; annexe III au 2 décembre 2027 ; annexe I au 2 août 2028 ; marquage synthétique au 2 décembre 2026 | Selon les dispositions applicables et l'échéancier en vigueur (voir Module 10) | — | Autorités nationales / Bureau IA |

**Sanctions à connaître pour dimensionner la gouvernance** : NIS2 prévoit jusqu'à **10 M€ ou 2 % du chiffre d'affaires mondial** pour les entités essentielles et **7 M€ ou 1,4 %** pour les entités importantes ; le RGPD jusqu'à 4 % du chiffre d'affaires mondial ou 20 M€ ; le CRA et DORA ont leurs propres régimes de sanctions. Ces montants expliquent pourquoi les playbooks et les preuves ne sont pas optionnels.

**Exemple d'horloge DORA** : détection à 10 h 05, classification « incident TIC majeur » à 11 h 20 → notification initiale au plus tard à **15 h 20** (4 h après classification) et de toute façon avant **10 h 05 le lendemain** (24 h après connaissance). Rapport intermédiaire à 15 h 20 + 72 h, rapport final un mois après. Préparez le formulaire, les identifiants de l'entité et les contacts à l'avance.

Ces horloges ne se déclenchent pas toutes au même instant, et confondre les points de départ est une erreur classique. Pour DORA, le délai de 4 h part de la **classification** comme incident TIC majeur, tandis que le plafond de 24 h part de la **connaissance** ; si la qualification prend du retard, le plafond de 24 h peut devenir contraignant avant les 4 h. Pour NIS2 et le CRA, l'alerte précoce de 24 h part de la connaissance de l'incident significatif ou de la vulnérabilité activement exploitée, et les délais suivants courent selon le texte applicable. En pratique, ouvrez une fiche d'incident dès le premier signal, notez l'heure de connaissance, l'heure de qualification et la décision de notifier, même si vous n'avez pas encore le diagnostic complet. Le premier rapport n'a pas à contenir la cause racine : il doit être factuel, cohérent avec ce que vous savez, et daté. Préparez à l'avance les éléments réutilisables (identité légale de l'entité, contact du CSIRT, coordonnées du point de contact, modèle de description d'impact, décision qui notifie). Enfin, un même événement peut relever de plusieurs cadres (par exemple une violation de données personnelles due à un incident de supply chain : RGPD + NIS2 + CRA) ; ne traitez pas les notifications comme des silos, désignez un responsable qui maintient la cohérence des faits entre les canaux.

> **Piège**
> Les délais réglementaires ne sont pas un plan d'incident. Ils supposent que vous savez **qualifier** l'incident (grave ? majeur ? significatif ?), que vous avez un contact et un mandataire, et que vous pouvez rédiger un premier rapport en quelques heures. Organisez la qualification et la rédaction comme une compétence d'astreinte, pas comme une improvisation juridique au milieu de la nuit. Un incident technique peut déclencher plusieurs cadres à la fois : cartographiez vos obligations par entité et par produit **avant** l'incident.

## 8.4 Exercices, purple team et amélioration continue

- **Exercices sur table (tabletop)** : 90 minutes, scénario réaliste, participants techniques + juridique + communication + direction. On teste les décisions, les rôles et les délais, pas les outils. Exemple : « un paquet npm interne auquel toutes les équipes sont abonnées publie une version qui exfiltre les jetons vers un VPS ; le mainteneur dit que son compte a été compromis ». Faites-le au moins deux fois par an, et faites tourner les rôles.
- **Red team / purple team** : des attaques scénarisées contre la chaîne (PR malveillante, compromission de runner, usurpation d'identité, injection de dépendance, empoisonnement de cache) permettent de vérifier la détection et la réponse. Les résultats alimentent les règles de détection et les contrôles préventifs. Un exercice purple team réussi produit des détections nouvelles ou améliorées, pas seulement un rapport.
- **TLPT** (pour les entités concernées par DORA) : tests d'intrusion pilotés par la menace, avec un périmètre incluant souvent la production, réalisés par des testeurs qualifiés et encadrés par les autorités.
- **Post-mortem sans blâme** : chronologie, cause racine, contrôles qui ont manqué ou fonctionné, actions avec propriétaire et échéance, mise à jour des playbooks et des détections. Un incident sans mise à jour des détections se reproduira.
- **Métriques de réponse** : temps de détection (MTTD), temps de containment, temps de rotation des secrets, temps de publication d'un avis, délai de notification, pourcentage d'alertes ayant conduit à une action, couverture des scénarios testés. Suivez aussi le **temps de restauration** et le taux de playbooks à jour.

**Exemple de compte rendu de tabletop** : scénario, participants et rôles, chronologie des décisions (avec horodatage), injections et réactions, écarts constatés (par exemple « la révocation des sessions cloud a pris 45 minutes car personne ne connaissait la commande »), actions SMART (5 à 10 maximum), date de re-test. Un tabletop sans actions datées est un théâtre.

## 8.5 TP 8 : Playbook, exercice sur table et détection

**Objectif** : produire un playbook testable, animer un exercice de 60 à 90 minutes, et écrire des détections vérifiées sur des cas positifs et négatifs.

### Partie 1 : Playbook « jeton de publication volé » (30 min, en binôme)

Rédigez un playbook d'une page pour le scénario suivant : votre CI publie un paquet interne sur un registre ; une alerte de sécurité indique qu'une version inconnue a été publiée un samedi à 3 h du matin. Le journal du workflow montre qu'un job de PR a utilisé un jeton de publication.

Le playbook doit tenir sur une page et contenir :

```markdown
# Playbook — Publication non autorisée d'un paquet interne
Déclencheur :
Rôles : incident commander / astreinte technique / communication / juridique-conformité / registre-mainteneur
Critères de gravité (P1/P2/P3) :

## 0-15 min — Isoler, révoquer, préserver
1. ... (commande ou action, responsable, durée cible)
...
## 15-60 min — Évaluer la propagation
...
## 1-4 h — Contenir, corriger, notifier
...
## Preuves à collecter
...
## Escalade et notifications (interne, clients, registre, autorité)
...
## Critères de fin d'incident
...
```

Contraintes : toute action doit être réalisable en moins de 15 minutes par la personne d'astreinte (commandes prêtes ou liens vers les procédures) ; les actions sont ordonnées par priorité ; les preuves sont nommées précisément ; les notifications sont décidées avec le juridique/conformité (NIS2/CRA/DORA/RGPD selon le cas).

### Partie 2 : Exercice sur table (60 min)

**Mise en situation (5 min)** : lisez le scénario à voix haute. Un participant joue l'incident commander, un autre l'astreinte technique, un autre la communication, un autre le juridique/conformité. Un observateur note les décisions et les délais.

**Injections (40 min)** : l'animateur ajoute un événement toutes les 5 minutes. Exemples :

- « Un client signale que le paquet a exécuté un script sur ses runners. »
- « Le journal d'audit du registre montre 3 versions publiées, dont une avec une provenance valide. »
- « Le job de PR avait `id-token: write` et a restauré un cache de release. »
- « La direction demande si le RGPD s'applique et si le CRA impose une notification sous 24 h. »
- « Le compte de messagerie du mainteneur a été utilisé pour modifier le dépôt. »
- « Un journal montre une connexion sortante vers une IP inconnue depuis un runner. »
- « Un second paquet, publié par le même mainteneur, a été téléchargé 500 fois. »

Questions à trancher pendant l'exercice : qui qualifie l'incident, avec quels critères et en combien de temps ? qui révoque les jetons et comment ? quelles preuves sont conservées et par qui ? qui rédige les notifications et sous quelle horloge ? comment gère-t-on la communication client ? quand arrête-t-on l'incident ?

**Débriefing (15 min)** : ce qui a fonctionné, ce qui a manqué, actions. Notez en particulier les délais de décision, la qualité des preuves, la connaissance des commandes de révocation et la coordination technique/juridique. Produisez au moins **5 actions datées** avec propriétaire.

### Partie 3 : Détection et tests (optionnel, 30 min)

Créez `rules/package_publish_outside_release.yml` (section 8.1) et `rules/branch_protection_change.yml`. Validez la syntaxe et convertissez-les :

```bash
uv tool install sigma-cli    # ou pipx install sigma-cli
sigma check rules/
sigma convert -t splunk rules/package_publish_outside_release.yml | head -30
sigma convert -t sentinel rules/package_publish_outside_release.yml | head -30
```

**Résultat attendu** : `sigma check` ne signale pas d'erreur de syntaxe (des avertissements sur la logsource personnalisée sont possibles) ; la conversion produit une requête avec la sélection `action=package_publish`, le préfixe `@acme/` et l'exclusion du workflow `release.yml` sur un tag `v*`.

Testez ensuite la logique sur des journaux d'exemple. Pour chaque cas, indiquez « alerte » ou « pas d'alerte » et justifiez :

| Cas | `actor.type` | `actor.workflow` | `actor.ref` | `package.name` | Attendu |
|---|---|---|---|---|---|
| 1 | `github-actions` | `release.yml` | `refs/tags/v1.4.2` | `@acme/app` | Pas d'alerte |
| 2 | `human` | — | — | `@acme/app` | Alerte |
| 3 | `github-actions` | `pr.yml` | `refs/pull/42/merge` | `@acme/app` | Alerte |
| 4 | `github-actions` | `release.yml` | `refs/heads/main` | `@acme/app` | Alerte |
| 5 | `human` | — | — | `left-pad` | Pas d'alerte |

Ajoutez un test pour un faux positif probable (publication manuelle approuvée) et décidez : exception temporaire avec expiration, demande d'approbation, ou changement du processus de release ? Documentez votre choix.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `sigma check` signale une logsource inconnue | Logsource personnalisée non standard | Conserver la règle comme détection interne, mapper les champs dans le SIEM, ou utiliser une logsource du catalogue si disponible |
| La conversion Sigma échoue | Plugin de backend manquant | Installer le plugin (`sigma plugin install splunk` ou équivalent) ou tester avec un backend disponible |
| Falco ne déclenche pas sur le shell | TTY absent (`kubectl exec` sans `-it`), règle non chargée, ou driver eBPF | Utiliser `-it`, vérifier les logs Falco et les règles chargées |
| Les logs de workflow ne sont pas dans le SIEM | Export non configuré ou rétention trop courte | Mettre en place le streaming d'audit et l'export des logs de jobs ; vérifier les champs `run_id`, `workflow_ref`, `actor` |
| L'horloge de l'exercice dérive | Rôles non attribués ou qualification non définie | Désigner un incident commander et un décideur de qualification ; afficher les horloges réglementaires |
| Les preuves sont écrasées par la rotation des logs | Rétention trop courte, absence de copie | Exporter avant rotation, activer l'immutabilité (WORM) sur le compte de logs |

**Critères de réussite** : playbook d'une page, rôles nommés, actions ordonnées par priorité et réalisables en moins de 15 minutes, preuves définies, points de notification identifiés avec horloges, débriefing avec au moins 5 actions datées, règles de détection testées sur cas positifs et négatifs.

## 8.6 Vérifiez votre compréhension

1. Pourquoi la corrélation entre SCM, CI, registre et runtime est-elle indispensable pour détecter une attaque de supply chain ?
2. Pourquoi les journaux de sécurité doivent-ils être stockés dans un compte ou un système que l'attaquant ne peut pas modifier ?
3. Quelles sont les trois premières actions face à une compromission de runner, et pourquoi dans cet ordre ?
4. Pourquoi un jeton OIDC éphémère ne suffit-il pas à limiter l'impact après une compromission ?
5. En quoi un playbook diffère-t-il d'un plan de continuité ou d'un document juridique ? Que doit-il contenir ?
6. Expliquez l'horloge DORA : quand court le délai de 4 h et quand court celui de 24 h ?
7. Quels sont les deux délais de rapport au CRA après une vulnérabilité activement exploitée ou un incident grave ?
8. Pourquoi un tabletop doit-il produire des actions datées, et pourquoi les règles de détection doivent-elles être testées sur des cas négatifs ?

**Éléments de réponse**

1. Parce que l'attaque se déroule en plusieurs étapes et systèmes (PR, cache, release, publication, consommation) :
    - Chaque source ne voit qu'un fragment, et sans corrélation (même acteur, même `run_id`, même dépôt, même fenêtre temporelle) on ne reconstitue pas la chaîne ni l'ampleur.

2. Parce qu'un administrateur compromis ou un attaquant avec les mêmes droits pourrait supprimer ou altérer les journaux pour effacer ses traces.
    - Le stockage doit être en écriture seule, avec verrouillage d'objet et rétention conforme, dans un périmètre d'identité séparé.

3. Isoler (désactiver workflows/runner), révoquer (identités et sessions dérivées), préserver (logs, mémoire, disque, artefacts).
    - On isole pour arrêter la propagation, on révoque pour invalider ce que l'attaquant peut déjà faire, on préserve pour pouvoir enquêter et prouver.

4. Parce que le jeton permet d'obtenir une session cloud ou un jeton de publication de plus longue durée :
    - L'attaquant peut exfiltrer des secrets, créer des identités ou publier avant l'expiration.
    - Il faut révoquer les sessions dérivées et les secrets exposés.

5. Un playbook est un mode opératoire court, testé, orienté action, avec rôles, commandes, critères de décision, preuves et notifications.
    - Il ne remplace ni les obligations légales ni la stratégie de continuité, mais il les rend exécutables sous stress.

6. Le délai de 4 h court à partir de la **classification** de l'incident comme majeur :
    - Le délai de 24 h court à partir de la **connaissance** de l'incident.
    - La notification initiale doit intervenir au plus tard au premier des deux termes.

7. Pour le CRA : alerte précoce sous 24 h, notification sous 72 h, puis rapport final sous 14 jours après correctif/mitigation disponible pour une vulnérabilité exploitée, ou sous 1 mois pour un incident grave.

8. Parce qu'un tabletop sans actions datées ne change rien :
    - Les actions transforment les constats en améliorations mesurables.
    - Les cas négatifs vérifient que la règle ne déclenche pas sur des activités légitimes, ce qui préserve la confiance dans les alertes et évite la fatigue.


> **À retenir**
> - Détecter suppose de **corréler** SCM, CI, registre, cloud et runtime, avec des journaux intègres et conservés.
> - Chaque alerte critique a un **propriétaire et un runbook** ; chaque playbook est **testé**.
> - En incident de supply chain : **isoler, révoquer, préserver, propager la rotation, geler les publications**.
> - Les obligations **NIS2, CRA, DORA, RGPD** se préparent à froid : rôles, modèles, contacts et qualification.
<!-- DETAIL:FIN -->
