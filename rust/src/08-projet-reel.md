# Module 8 : Concevoir un projet Rust réel

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un service ou un outil Rust réussi n'est pas seulement du code qui compile : c'est une architecture dont le **domaine** est isolé, des **frontières** validées, des ressources bornées et une exploitation observables. Ce dernier module assemble les briques des modules précédents dans une démarche de conception : séparer les responsabilités, traiter un flux réseau avec framing et limites, dimensionner la concurrence avec Little, instrumenter sans fuiter de secrets, puis tester et auditer ce qui compte.

## 2. L'intuition

> **À retenir**
> - Domaine au centre, adaptateurs autour, dépendances qui pointent vers l'intérieur.
> - Framing, limites, backpressure, timeouts et arrêt propre sont non négociables pour un service réseau.
> - Logs structurés, métriques peu cardinales, traces corrélées, jamais de secrets.
> - Tests différentiels, propriétés et fuzzing pour les parseurs ; Miri/sanitizers pour l'`unsafe` ; audit outillé et revue humaine.

## 3. La construction mentale

![Carte du chapitre : Module 8 : Concevoir un projet Rust réel](assets/parcours/08-projet-reel.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Architecture : domaine, adaptateurs et composition**
- **Parsing zéro-copie et traitement de flux**
- **Réseau, concurrence et observabilité**
- **Tests, revue et audit**
- **Livraison, exploitation et pièges de bout en bout**

## 4. Le mécanisme réel

### Architecture : domaine, adaptateurs et composition

**Définitions.** Le **domaine** contient les types et règles métier, sans I/O, sans runtime et sans format de transport ; il doit rester testable seul. Un **adaptateur** traduit le réseau, le stockage, la CLI ou la FFI en types du domaine et inversement. La **composition** (`main`) charge la configuration, construit les adaptateurs et câble le domaine ; c'est le seul endroit qui connaît tous les composants. Une **frontière de confiance** est le point où des données ou du code externe entrent dans le système : réseau, fichier, CLI, FFI, dépendance. Un **workspace** Cargo regroupe plusieurs crates ; la direction des dépendances doit être explicite, idéalement `domaine` ne dépend de personne, `adaptateurs` dépend du domaine, `app` dépend des deux, et `#![forbid(unsafe_code)]` s'applique hors FFI.

**Analogie.** Un service est un **aéroport**. Le domaine est le règlement de sécurité et les types de billets valides ; les adaptateurs sont les guichets (réseau, stockage, CLI) qui traduisent les demandes ; `main` est la tour de contrôle qui câble les services. Une frontière de confiance est le contrôle des passeports : on ne laisse pas entrer un bagage non contrôlé dans la zone sûre. La backpressure est le nombre limité de places dans la salle d'embarquement : au-delà, on ferme l'accès ou on fait attendre en amont plutôt que d'empiler les passagers sur la piste.

**Workspace type.** On peut viser par exemple trois crates : `domaine` (types, invariants, aucune dépendance externe), `infra` (réseau, stockage, sérialisation, traduction d'erreurs), `app` (configuration, `main`, câblage). Les dépendances pointent vers l'intérieur : `app -> infra -> domaine`. Un test du domaine ne compile pas de serveur ni de base de données ; un changement de protocole reste dans `infra`. Cette séparation réduit aussi le temps de compilation incrémental, car le cœur change moins souvent que les adaptateurs.

**Typestate et états invalides.** Représentez les phases par des types plutôt que par des booléens ou des entiers : `Client<NonConnecte>` et `Client<Connecte>`, avec des marqueurs `PhantomData`, rendent les transitions invalides impossibles à compiler. Ne multipliez pas les phases pour autant : gardez celles qui portent un invariant réel (authentifié, validé, payé). Un `enum` fermé de commandes ou d'états reste souvent plus lisible qu'une hiérarchie de traits.

**Taxonomie d'erreurs.** Distinguez trois familles : **erreur de domaine** (règle métier violée, réponse 4xx ou message utilisateur précis), **erreur d'infrastructure** (base indisponible, timeout, réseau : 5xx ou retry avec backoff borné), **bug interne** (invariant cassé : journal d'alerte, 500 générique). La frontière traduit chaque famille en réponse externe sûre et en cause interne journalisée avec un identifiant de corrélation. `thiserror` convient aux bibliothèques ; `anyhow` au binaire ; les deux peuvent coexister si la conversion est explicite.

**Configuration.** Chargez la configuration au démarrage, validez-la et transformez-la en une structure typée ; refusez de démarrer si une valeur requise manque ou est incohérente. Distinguez valeurs par défaut, fichier, variables d'environnement et arguments, avec une priorité documentée. Ne lisez pas l'environnement au milieu d'une requête : cela rend les tests et le comportement imprévisibles. Les secrets viennent d'un fichier ou d'un magasin dédié, pas de la ligne de commande.

**Pièges.** Mettre la logique métier dans les handlers HTTP ; faire dépendre le domaine d'un framework ; exposer directement des types de transport dans le domaine ; démarrer un serveur avec une configuration invalide détectée seulement à la première requête ; journaliser des données personnelles ou des jetons. Un autre piège classique est l'adaptateur qui « fuit » : un `sqlx::Error` remonte jusqu'au client, révélant le schéma ou la requête SQL.

### Parsing zéro-copie et traitement de flux

**Définitions.** Le **framing** définit où commence et où finit un message dans un flux d'octets ; TCP n'a pas de notion de message. Une **lecture partielle** (`partial read`) signifie qu'une lecture renvoie moins que demandé, voire un seul octet : c'est normal. Un **budget mémoire** est la quantité maximale de données qu'une connexion, une file ou le processus accepte d'accumuler. Un parseur **zéro-copie** produit des vues (`&str`, `&[u8]`, indices) sur le buffer d'entrée au lieu de nouvelles allocations.

**Analogie.** Un flux TCP est un **ruban de papier** qui arrive par morceaux : on ne peut pas supposer qu'une phrase entière est là à chaque lecture. Le framing est la règle qui dit « une phrase se termine par un point » ou « les quatre premiers octets donnent la longueur ». Le buffer est une table de travail de taille fixe ; quand une phrase est incomplète, on attend le morceau suivant ; quand elle dépasse la taille maximale, on coupe la connexion au lieu de laisser la table déborder.

**Protocole line-based borné.** Un serveur lit dans un buffer de 64 Kio, cherche `\n`, traite la ligne complète, puis compacte le reste (`copy_within`) ou fait glisser un curseur. Si aucune ligne n'est trouvée et que le buffer est plein, il répond par une erreur ou ferme : c'est la borne contre les lignes géantes. Une ligne vide est valide ou ignorée selon la spécification ; une ligne en UTF-8 invalide renvoie une erreur de protocole, pas une panique. La taille maximale et le temps d'inactivité sont des paramètres explicites, testés.

**Budget mémoire chiffré.** 1 000 connexions simultanées avec un buffer de 64 Kio immobilisent 64 Mio, même si elles n'envoient rien ; avec un buffer de 8 Kio, 8 Mio. Le choix est un compromis entre mémoire et nombre de fragments à recoller. Ajoutez à cela les files de requêtes (par exemple 1 024 entrées de 2 Kio, soit 2 Mio) et les tampons d'écriture : le budget total se calcule avant la mise en production, pas après le premier OOM.

**Zéro-copie et lifetimes.** Un parseur peut renvoyer `enum Commande<'a> { Lire(&'a str), Ecrire { cle: &'a str, valeur: &'a str } }` ; les champs pointent dans la ligne du buffer. La ligne doit rester vivante pendant le traitement, ce qui est le cas si l'on traite puis jette avant de réutiliser le buffer. Si les données doivent être conservées au-delà (file asynchrone, stockage), copiez seulement le nécessaire (`to_owned`) ou utilisez un `Arc<str>`. Pour un parseur de nombres, vérifiez les bornes avec `str::parse` ou `checked_*` plutôt qu'un cast.

**Tests d'un parseur.** Testez une entrée valide, une ligne vide, un champ manquant, un octet nul, un UTF-8 invalide, une ligne exactement à la taille maximale, une ligne une de plus, et un flux coupé au milieu d'un message. Ajoutez un test différentiel contre une implémentation naïve si la spécification est subtile, et un fuzzing court sur la fonction de parsing. Un parseur zéro-copie est vulnérable aux mêmes entrées hostiles que les autres : la performance ne dispense pas des bornes.

**Pièges.** Utiliser `read_to_string` sans limite sur un socket ; supposer qu'un `read` renvoie tout le message ; allouer un `String` par ligne dans un serveur à fort débit ; gérer `\r\n` sans décider de la convention ; oublier que `\n` peut se trouver à l'intérieur d'un champ binaire ; conserver des `&str` vers un buffer réutilisé. Chacun de ces pièges est une source de bug fonctionnel ou de sécurité.

### Réseau, concurrence et observabilité

**Little et dimensionnement.** La loi de Little `L = λ × W` relie le nombre moyen de requêtes en vol `L`, le débit `λ` et le temps de séjour moyen `W`. Un service à 2 000 requêtes/s et 20 ms de traitement moyen a environ 40 requêtes en vol ; un timeout de 2 s peut en accumuler jusqu'à 4 000 si le débit ne baisse pas. Pour dimensionner un pool de workers ou un sémaphore, prenez le débit cible et la latence au percentile élevé, pas seulement la moyenne. Un pool trop petit sérialise et fait monter la latence ; trop grand, il consomme mémoire et amplifie la contention.

**Backpressure et arrêt.** Chaque file est bornée ; chaque connexion a un timeout d'inactivité et une échéance de requête ; chaque opération coûteuse (base, appel externe) passe par un sémaphore. Quand le système sature, rejetez tôt (`503` ou fermeture) plutôt que d'empiler. À l'arrêt, cessez d'accepter, laissez les requêtes en cours finir dans un délai maximal (par exemple 10 s), puis annulez et libérez. Le **drain** doit être testé : un serveur qui ne s'arrête jamais bloque les déploiements.

**Observabilité.** Trois signaux complémentaires : **logs structurés** (clé/valeur, niveau, horodatage, identifiant de corrélation), **métriques** peu cardinales (compteurs d'erreurs par classe, histogrammes de latence, jauges de files et de connexions) et **traces** distribuées pour suivre une requête. N'utilisez jamais l'identifiant utilisateur ou l'URL brute comme étiquette de métrique : la cardinalité explose. Masquez ou omettez les secrets et les données personnelles dans les logs. Un journal d'audit séparé peut être nécessaire pour les actions sensibles.

**SLO et alertes.** Un **SLO** (objectif de niveau de service) définit par exemple 99,9 % de requêtes réussies en moins de 200 ms sur 30 jours glissants. Le **budget d'erreur** correspondant est de 0,1 %, soit environ 43 minutes par mois. Alertez sur les symptômes (taux d'erreur, latence p99, saturation des files) et sur la consommation rapide du budget, pas seulement sur le CPU. Un tableau de bord qui montre le budget restant aligne l'exploitation et le développement.

**Concurrence et partage.** Préférez des tâches possédant leurs données et des canaux bornés aux structures partagées. Si un état doit être partagé, utilisez `Arc` pour l'immutable, un verrou court ou un acteur dédié pour le mutable. Évitez de tenir un verrou à travers un `.await` ; utilisez `tokio::sync::Mutex` seulement si c'est nécessaire, et mesurez le temps d'attente. Un pool de workers peut être supervisé par un `JoinSet` borné, avec remontée des paniques et redémarrage contrôlé.

**Pièges.** Les tâches détachées qui échouent en silence ; les files non bornées ; les retries sans backoff ni jitter qui amplifient une panne ; les timeouts absents sur les appels sortants ; les logs en texte libre non corrélables ; les métriques à cardinalité élevée ; l'arrêt brutal qui perd les requêtes acceptées. Enfin, un service qui ne mesure pas sa latence réelle ne peut pas tenir un SLO.

### Tests, revue et audit

**Pyramide et coût.** Les tests unitaires du domaine sont nombreux, rapides et déterministes ; les tests d'intégration montent les adaptateurs (base en conteneur, serveur sur port éphémère) ; les tests de bout en bout sont rares et lents. Chaque niveau prouve une propriété différente. Un test unitaire prouve une règle ; un test d'intégration prouve un câblage ; un test de charge prouve un comportement sous contrainte. Ne cherchez pas à tout prouver au niveau le plus coûteux.

| Type de test | Ce qu'il prouve | Coût | Limite |
|---|---|---|---|
| unitaire | logique, cas limites | faible | ne voit pas l'intégration |
| intégration | câblage, protocole, I/O | moyen | dépend de l'environnement |
| propriété | invariants sur des entrées variées | moyen | nécessite de bonnes propriétés |
| différentiel | équivalence avec une référence | moyen | la référence peut être fausse |
| fuzzing | robustesse aux entrées hostiles | élevé en temps | ne prouve pas l'absence de bug |
| Miri | UB dans le code exercé | très lent | couverture limitée |
| sanitizers | erreurs mémoire/UB à l'exécution | élevé | dépend des chemins testés |
| Loom | entrelacements sur un modèle | très ciblé | ne remplace pas les tests réels |
| mutation | qualité des tests | moyen | coûteux à grande échelle |

**Tests de propriétés et différentiels.** Pour un parseur, générez des entrées aléatoires structurées et vérifiez des invariants : le parseur ne panique pas, la concaténation des champs reconstruit l'entrée, les bornes sont respectées. Un test différentiel compare votre parseur rapide à une implémentation naïve lente sur les mêmes entrées : toute divergence est un bug (ou une ambiguïté de spécification à documenter). Le fuzzing complète en explorant les cas malformés sans logique métier.

**Tests de concurrence et d'annulation.** Testez l'arrêt pendant une requête, l'annulation d'un futur à mi-parcours, la panique d'un worker, la saturation de la file et le timeout d'un client lent. Utilisez des timeouts dans les tests pour qu'un blocage échoue au lieu de geler la CI. Pour les structures verrouillées, écrivez un test de stress avec plusieurs threads et un invariant vérifiable (somme conservée, nombre de messages). Loom aide sur de petits modèles d'atomes et de verrous, mais ne remplace pas un test d'intégration réaliste.

**Revue de code.** Lisez d'abord les **frontières** : entrées externes validées ? bornes ? erreurs traduites ? secrets absents des logs ? Ensuite la **concurrence** : verrous tenus trop longtemps, `.await` sous verrou, tâches non supervisées, files non bornées. Puis la **propriété** : clones inutiles, allocations dans les boucles chaudes, `unwrap` sur entrée externe, `unsafe` sans `SAFETY`. Enfin les tests : cas hostiles, timeouts, assertions sur les erreurs, pas seulement le chemin heureux. Le style vient après ; `rustfmt` et `clippy` s'en chargent en grande partie.

**Audit outillé et manuel.** L'audit combine `cargo audit`, `cargo deny`, `cargo tree -d`, revue des `build.rs` et proc-macros, inventaire des features, vérification des secrets dans le dépôt et l'historique, et revue manuelle des zones sensibles. Les outils trouvent des motifs connus ; la revue trouve les erreurs de conception. Le rapport doit classer les constats par gravité et proposer une remédiation avec échéance et test de non-régression.

**Pièges.** Écrire des tests qui n'assertent rien ; tester uniquement le succès ; utiliser `sleep` pour synchroniser des threads ; mocker le domaine au point de ne plus tester que le mock ; considérer une couverture de 100 % comme une garantie ; oublier de tester les messages d'erreur et les codes de statut. Un test doit échouer pour la bonne raison quand le code est cassé : vérifiez-le par mutation ou en cassant volontairement l'implémentation.

### Livraison, exploitation et pièges de bout en bout

**Chaîne de livraison.** Le binaire est construit avec `--locked --release`, des options de reproductibilité documentées et une chaîne d'outils épinglée. La CI exécute format, lint, tests, audit et, pour les zones sensibles, fuzzing/Miri/sanitizers. L'artefact est accompagné d'un SBOM, d'une provenance et d'une signature ; le déploiement se fait par étapes (canari, pourcentage progressif) avec des indicateurs de santé et un retour arrière testé. Les migrations de données sont compatibles avec l'ancienne et la nouvelle version pendant le déploiement.

**Exploitation.** Un service expose un endpoint de santé (vivacité et disponibilité distinctes), des métriques et des logs corrélés. Les alertes visent les symptômes visibles par l'utilisateur et la saturation imminente, pas chaque exception. Un runbook documente les gestes d'incident : identifier le périmètre, atténuer (désactiver une feature, réduire la charge, revenir en arrière), communiquer, puis corriger et ajouter un test. Les configurations de production sont versionnées et revues comme du code.

**Sécurité en production.** Moindre privilège pour le processus et le conteneur, système de fichiers en lecture seule si possible, limites de ressources (mémoire, CPU, fichiers ouverts), TLS vérifié côté client avec des certificats renouvelables, en-têtes de sécurité aux frontières HTTP, et rotation des secrets. Ne désactivez pas la vérification TLS pour « faire marcher » un appel interne : corrigez la chaîne de confiance. Limitez les ports d'écoute et les sorties réseau au strict nécessaire.

**Pièges transversaux.** Un service qui ne démarre pas si une dépendance externe est absente au lieu de servir en mode dégradé ou d'échouer proprement ; une configuration par défaut dangereuse en production (mode debug, auth désactivée) ; un retour arrière impossible faute de compatibilité de schéma ; des logs non structurés impossibles à agréger ; des métriques qui ne mesurent pas la bonne unité (secondes vs millisecondes) ; des tests de charge qui ne correspondent pas au profil réel. Enfin, la dette de dépendances non mises à jour se transforme en incident le jour où une faille critique tombe.

**Synthèse du parcours.** Vous savez maintenant concevoir des types qui portent les invariants, gérer la propriété et les erreurs, choisir entre threads et async, borner les ressources, mesurer avant d'optimiser, isoler l'`unsafe` et sécuriser la chaîne de livraison. La pratique consiste à appliquer ces réflexes sur un petit projet complet : un service line-based ou un outil d'analyse de fichiers, avec domaine séparé, adaptateurs testés, limites explicites, métriques et audit automatisé.

## 5. L'application

**Objectifs du chapitre**

- Concevoir l'architecture d'un service ou outil Rust : frontières, modules, types, dépendances, erreurs et extensibilité.
- Construire un pipeline de parsing zéro-copie, un serveur réseau robuste, une observabilité exploitable et un déploiement sûr.
- Organiser les tests (unitaires, intégration, propriétés, fuzzing, Miri/sanitizers, charge) et la revue de code.
- Mener un audit complet et prioriser les corrections.
- Réaliser le TP 6 : audit d'un projet Rust réel et plan de remédiation.

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Pourquoi les types du domaine ne doivent-ils pas dépendre de Tokio ou de la base de données ?
2. Pourquoi un flux TCP doit-il être « framé », et que se passe-t-il sans framing ?
3. Pourquoi une architecture à crates multiples peut-elle améliorer la sécurité et la vitesse de build ?
4. Quels tests privilégier pour un parseur binaire, et pourquoi ?
5. Pourquoi `cargo audit` et Clippy ne suffisent-ils pas pour un audit de sécurité ?

<details>
<summary>Réponses</summary>

1. Parce que le domaine doit rester testable, réutilisable et indépendant des choix d'infrastructure :
    - Les dépendances I/O/runtime dans le domaine couplent la logique métier à un runtime et rendent les tests plus lourds et les changements plus coûteux.
    - Les adaptateurs traduisent les entrées/sorties.

2. Parce que TCP est un flux d'octets sans frontières de messages : les lectures peuvent contenir un message partiel, plusieurs messages ou des octets d'un message suivant.
    - Sans framing (longueur, délimiteur, codec), le parseur ne sait pas où commence/finit un message et peut désynchroniser ou allouer sans limite.

3. Parce que les dépendances d'une crate `core` sans I/O sont plus petites et plus faciles à auditer :
    - Les frontières empêchent les dépendances lourdes (Tokio, TLS, base) de contaminer le domaine, réduisent les features et découpent les compilations
    - La crate `unsafe`/FFI peut être isolée et testée séparément.

4. Des tests de propriétés (aller-retour, invariants, absence de panique sur entrées arbitraires), du fuzzing avec corpus et comparaison à une implémentation de référence, des tests de cas limites et de tailles invalides, et Miri/sanitizers si `unsafe`
    - Parce que les parseurs binaires sont exposés à des entrées malformées et que les bugs y sont souvent des cas limites ou des dépassements.

5. Parce qu'ils ne détectent que les problèmes connus ou certains motifs : un `cargo audit` ne voit pas les vulnérabilités inconnues, la logique, les secrets, les mauvaises configurations, les `build.rs` malveillants ou l'absence de limites
    - Clippy analyse la forme du code, pas les exigences de sécurité ni le comportement à l'exécution.


> **À retenir**
> - **Domaine au centre, adaptateurs autour, dépendances minimales et verrouillées.**
> - **Framing, limites, backpressure, timeouts et arrêt propre** sont non négociables pour un service réseau.
> - **Observabilité structurée et sans secrets** : logs, métriques, traces, corrélation.
> - **Tests différentiels + propriétés + fuzzing** pour les parseurs ; Miri/sanitizers pour l'`unsafe` ; audit outillé ET revue manuelle.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Concevoir l'architecture d'un service ou outil Rust : frontières, modules, types, dépendances, erreurs et extensibilité.
> - Construire un pipeline de parsing zéro-copie, un serveur réseau robuste, une observabilité exploitable et un déploiement sûr.
> - Organiser les tests (unitaires, intégration, propriétés, fuzzing, Miri/sanitizers, charge) et la revue de code.
> - Mener un audit complet et prioriser les corrections.
> - Réaliser le TP 6 : audit d'un projet Rust réel et plan de remédiation.

**Durée** : 5 h · **Prérequis** : Modules 1-7 · **TP associé** : TP 6.

## 8.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : avoir assimilé ownership, erreurs typées, concurrence, async et sécurisation de la chaîne de build (modules 1 à 7). Le module ne demande pas de connaître un framework web ou une base de données : il porte sur la conception d'un service ou d'un outil Rust.

Avant de dessiner l'architecture, fixez ces mots :

- **Domaine** : types et règles métier, sans I/O, sans runtime et sans format de transport. Il doit rester testable seul.
- **Adaptateur** : couche qui traduit le réseau, le stockage, la CLI ou la FFI en types du domaine et inversement.
- **Composition** : `main` ou binaire qui charge la configuration, construit les adaptateurs et câble le domaine.
- **Frontière de confiance** : point où des données ou du code externe entrent dans le système (réseau, fichier, CLI, FFI, dépendance). C'est là que la validation et les limites sont obligatoires.
- **Workspace / direction des dépendances** : ensemble de crates où `domaine` ne dépend de personne, `adaptateurs` dépend du domaine et `app` dépend des deux ; idéalement `#![forbid(unsafe_code)]` hors FFI.
- **Typestate** : encodage d'une phase dans un paramètre de type (`Client<NonConnecte>`, `Client<Connecte>`) avec des marqueurs zéro taille (`PhantomData`) pour interdire les transitions invalides à la compilation.
- **Taxonomie d'erreurs** : distinction entre erreur de domaine (4xx), erreur d'infrastructure (5xx/retry) et bug interne (500/alerte), avec messages externes sûrs et causes internes journalisées.
- **Framing / partial read** : TCP est un flux d'octets ; il faut délimiter les messages (longueur, délimiteur) et gérer un en-tête ou un corps lu en plusieurs morceaux.
- **Backpressure / Little** : files et sémaphores bornés ; `L = λ × W` donne le nombre moyen de requêtes en vol et aide à dimensionner la concurrence.
- **Observabilité** : logs structurés, métriques peu cardinales, traces corrélées ; jamais de secrets dans les champs.
- **SLO / budget d'erreur** : objectif de disponibilité ou de latence ; les alertes visent les symptômes et la consommation du budget, pas seulement le CPU.
- **Tests différentiels / propriétés / fuzzing / Miri / Loom / mutation** : outils complémentaires ; chacun prouve une propriété différente et a un coût différent.

**Analogie** : un service est un **aéroport**. Le domaine est le règlement de sécurité et les types de billets valides ; les adaptateurs sont les guichets (réseau, stockage, CLI) qui traduisent les demandes ; `main` est la tour de contrôle qui câble les services. Une frontière de confiance est le contrôle des passeports : on ne laisse pas entrer un bagage non contrôlé dans la zone sûre. La backpressure est le nombre limité de places dans la salle d'embarquement : au-delà, on ferme l'accès ou on fait attendre en amont plutôt que d'empiler les passagers sur la piste.

```text
                 ┌─────────────────────────────────────┐
   réseau/CLI ──▶│ adaptateurs : framing, validation,   │
   fichiers/FFI  │ stockage, TLS, traduction d'erreurs   │
                 └───────────────┬─────────────────────┘
                                 ▼
                 ┌─────────────────────────────────────┐
                 │ domaine : types, invariants, règles │
                 │ erreurs typées, aucune I/O          │
                 └───────────────┬─────────────────────┘
                                 ▲
                 ┌───────────────┴─────────────────────┐
                 │ app/main : config, câblage, tâches,  │
                 │ observabilité, arrêt propre          │
                 └─────────────────────────────────────┘
```

Un projet Rust réel se conçoit par **frontières** : quels modules possèdent les données, quels types traversent les couches, où se trouvent les erreurs et comment les tâches communiquent. L'ownership influence l'architecture plus qu'en C++ ou en Java : un buffer réseau peut être prêté à un parseur zéro-copie, mais il faut décider qui le conserve pendant la durée de vie des vues qu'il produit. Les types et les erreurs doivent rendre les états invalides difficiles à représenter, pas seulement compiler.

Le **runtime** et le modèle de concurrence font partie du design. Un serveur Tokio, un pool de threads bloquants, un canal borné et un mécanisme d'annulation doivent être choisis ensemble ; les limites de concurrence et la backpressure évitent qu'un pic de trafic ne se transforme en saturation mémoire. Les erreurs sont catégorisées (erreur utilisateur, dépendance, bug interne) et enrichies à la frontière du service sans exposer de détails sensibles. L'observabilité (logs structurés, métriques, traces) est prévue dès le départ, car elle conditionne le diagnostic en production.

Enfin, un projet se livre : tests unitaires, intégration, propriétés, fuzzing, benchmarks, revue de code, CI, packaging, vérification des dépendances et déploiement progressif. Le module propose une méthode de revue et de conception qui relie **sûreté**, **performance**, **sécurité** et **exploitabilité**. Rust n'est pas un objectif en soi : c'est un ensemble d'outils pour rendre les invariants explicites et vérifiables, y compris après le déploiement.

## 8.1 Architecture et frontières

Un projet Rust lisible sépare **le domaine** (types et règles métier), **les adaptateurs** (réseau, stockage, CLI, FFI) et **la composition** (`main`, configuration, câblage). Les types du domaine ne dépendent pas de Tokio, de la base de données ni du format de transport : ils manipulent des données valides et expriment les invariants (newtypes, enums, constructeurs validants). Les adaptateurs traduisent les entrées externes en types du domaine et les erreurs du domaine en réponses/erreurs d'infrastructure.

**Modules et visibilité** : découpez par responsabilité, pas par type (`parser`, `orderbook`, `transport`, `config`, `telemetry`, `ffi`). Exposez une API minimale (`pub(crate)` par défaut, `pub` seulement pour ce qui doit l'être) ; les frontières de modules sont aussi des frontières de sûreté (concentrer `unsafe` dans un module). Utilisez des **newtypes** pour éviter de mélanger identifiants, unités et chaînes (`OrderId`, `Price`, `Quantity`, `ClientId`) et des **enums** pour les états/messages fermés. Les traits servent aux frontières qui doivent varier (stockage, horloge, transport) ou aux génériques de performance ; n'abusez pas des traits objets (`dyn`) dans les chemins chauds (indirection, vtable, allocations).

**Dépendances** : minimisez-les, évaluez la maintenance, la licence, les `build.rs`, les features et la surface `unsafe` ; préférez la bibliothèque standard ou de petites crates ciblées. Verrouillez `Cargo.lock`, activez seulement les features nécessaires, et isolez les dépendances lourdes derrière des adaptateurs. Séparez les crates (workspace) quand les frontières sont réelles : `core`/domaine sans I/O, `adapters`, `app`/binaire, `ffi` ; cela accélère les builds et clarifie les dépendances.

**Configuration** : chargez et validez au démarrage (types, plages, fichiers, secrets), échouez tôt avec un message clair, prévoyez des valeurs par défaut sûres et une configuration d'exemple. Ne lisez pas l'environnement au fond des fonctions ; injectez la configuration ou un contexte. Documentez les variables et les options dans le README et `--help`.

**Erreurs** : erreurs typées dans le domaine (`thiserror` ou enums manuels), contexte aux frontières (`anyhow` pour les binaires/outils, jamais pour une API de bibliothèque), conversion explicite vers les codes HTTP/exit codes, pas de panique pour une entrée utilisateur. Journalisez l'erreur avec son contexte et un identifiant de corrélation, sans secret.

### 8.1.1 Workspace, direction des dépendances et frontières vérifiables

Un workspace Cargo matérialise les frontières en crates : par exemple `crates/domaine` (types, règles, aucune I/O, aucune dépendance à Tokio), `crates/adaptateurs` (réseau, stockage, TLS, parseurs de transport), `crates/app` (binaire, configuration, câblage), `crates/ffi` (couche `unsafe` isolée). La règle de dépendance est unidirectionnelle : `domaine` ne connaît personne, `adaptateurs` dépend de `domaine`, `app` dépend des deux, et `ffi` est une feuille que l'on peut tester séparément. On peut alors mettre `#![forbid(unsafe_code)]` dans les crates hors FFI, restreindre leur arbre via `cargo tree -p domaine --edges normal`, et vérifier en CI qu'aucune crate de transport n'a fui dans le domaine. Le gain est autant de sûreté que de temps de compilation : une crate de domaine avec une dizaine de dépendances se teste en quelques secondes et se recompile sans reconstruire Tokio, TLS ou le pilote de base de données, alors que le binaire en embarque typiquement des centaines.

L'orphan rule influence le découpage : un trait défini dans `domaine` peut être implémenté dans `adaptateurs` pour un type local à `adaptateurs` (le type est local), mais vous ne pouvez pas implémenter `serde::Serialize` pour un type de `sqlx` dans `domaine` si aucun des deux n'est local. Dans ce cas, un newtype dans l'adaptateur règle le problème et garde le type du domaine indépendant du format. Attention aux fuites d'infrastructure dans les signatures : exposer `tokio::sync::Mutex`, `sqlx::Error` ou `reqwest::Response` depuis le domaine couple les appelants au runtime et rend les tests lourds. Enfin, les features Cargo sont unifiées à l'échelle du build : activer une feature dans `app` peut modifier la compilation de `domaine` dans le même workspace, et `cargo test --workspace` peut compiler un ensemble différent de `cargo build -p app`. Le résolveur v2 et des features additives réduisent les surprises, mais testez ce que vous livrez, pas seulement la somme des crates.

### 8.1.2 États invalides, typestate et taxonomie d'erreurs

Le compilateur ne peut pas empêcher toutes les mauvaises utilisations si l'API expose trop d'états combinatoires. Le **typestate** encode une phase dans un paramètre de type : `Client<NonConnecte>` n'a pas de méthode `envoyer`, `authentifier(self, ...)` consomme le client non connecté et retourne un `Client<Connecte>`. Les marqueurs sont des types zéro taille (`PhantomData`), donc le coût à l'exécution est nul, et l'ordre des opérations est vérifié à la compilation :

```rust
use std::marker::PhantomData;

struct NonConnecte;
struct Connecte;

struct Client<Etat> {
    adresse: String,
    jeton: Option<String>,
    _etat: PhantomData<Etat>,
}

impl Client<NonConnecte> {
    fn nouveau(adresse: &str) -> Self {
        Self {
            adresse: adresse.to_owned(),
            jeton: None,
            _etat: PhantomData,
        }
    }

    fn authentifier(self, jeton: &str) -> Client<Connecte> {
        Client {
            adresse: self.adresse,
            jeton: Some(jeton.to_owned()),
            _etat: PhantomData,
        }
    }
}

impl Client<Connecte> {
    fn envoyer(&self, requete: &str) -> String {
        format!(
            "{} -> {} (jeton {})",
            self.adresse,
            requete,
            self.jeton.as_deref().unwrap_or("?")
        )
    }
}

fn main() {
    let client = Client::nouveau("https://exemple.invalid");
    // client.envoyer("GET /"); // ne compile pas : méthode absente sur Client<NonConnecte>
    let client = client.authentifier("jeton-de-test");
    assert!(client.envoyer("GET /").contains("GET /"));
}
```

**Lecture pas à pas du typestate.** `Client<Etat>` porte un paramètre de type qui n'apparaît que dans `PhantomData<Etat>` : à l'exécution, ce champ est de taille nulle. `Client::nouveau` n'est défini que pour `Client<NonConnecte>` et retourne ce type ; `authentifier(self, ...)` consomme le client non connecté et construit un `Client<Connecte>` en déplaçant `adresse` et en ajoutant le jeton. La méthode `envoyer` n'existe que sur `Client<Connecte>` : décommenter l'appel avant `authentifier` produit une erreur de méthode absente, pas une erreur d'exécution. Après `authentifier`, le premier `client` est déplacé et ne peut plus être utilisé. Ce motif garantit la séquence sans coût runtime, mais il complique les collections hétérogènes et les messages d'erreur : réservez-le aux protocoles où une transition hors séquence est critique.

Ce motif est précieux pour un handshake, une transaction, un parseur ou une machine à états protocolaire où une transition hors séquence est un bug de sécurité. Ses coûts sont réels : les paramètres génériques envahissent les signatures et les messages d'erreur, on ne peut pas ranger des clients dans deux états dans un même `Vec` sans enum, et le dynamique (`dyn`) est difficile. Pour un état piloté par la configuration ou des entrées externes, un `enum` runtime avec validation au constructeur est plus simple et se teste plus facilement ; réservez le typestate aux invariants d'ordre critiques et exposez à la frontière un enum ou un constructeur validant.

La taxonomie des erreurs mérite le même soin. Distinguez au minimum trois catégories, car leur traitement diffère :

| Catégorie | Exemple | Représentation | Réponse et journal |
|---|---|---|---|
| Domaine | prix négatif, stock insuffisant | `enum` typée, sans détail interne | 4xx ou code de sortie dédié, message utilisateur maîtrisé |
| Infra/dépendance | timeout base, TLS refusé, disque plein | erreur de l'adaptateur avec `source()` | 503/retry seulement si l'opération est idempotente, log avec corrélation |
| Bug interne | invariant cassé, index hors borne | panique ou `Result` impossible à obtenir | 500, alerte, pas de retry automatique, pas de fuite de détail |

Une bibliothèque expose des erreurs typées et ne doit pas imposer `anyhow` à ses appelants ; le binaire ou le handler HTTP ajoute le contexte, journalise la chaîne de causes et projette vers le protocole. Ne transformez pas `Err` en `500` indifférencié : vous perdez la distinction entre une requête invalide et une panne de dépendance, et vous poussez l'utilisateur à réessayer une requête qui ne réussira jamais. À l'inverse, ne réessayez pas une écriture non idempotente après un timeout dont vous ne savez pas si elle a abouti : soit vous utilisez une clé d'idempotence, soit vous rendez l'échec visible. Enfin, ne journalisez pas `?err` brut à la frontière s'il peut contenir un mot de passe dans une URL ou une requête SQL ; construisez un message sécurisé et gardez la cause technique dans le log interne.

## 8.2 Parsing zéro-copie et traitement de flux

Pour un parseur (protocole, CSV, logs, messages binaires), délimitez les couches :

1. **Découpage** : lire des octets depuis un buffer (`Bytes`, `&[u8]`, `BufRead`) et trouver les frontières (ligne, longueur, délimiteur) avec `memchr`/`split`/codec ; valider les tailles maximales avant de progresser.
2. **Validation** : vérifier structure, encodage, champs obligatoires, plages ; retourner des erreurs typées avec position/contexte ; ne jamais paniquer sur une entrée.
3. **Interprétation** : produire soit des vues empruntant le buffer (`&'a str`, slices, `Cow`), soit des types du domaine possédés si nécessaire. Attention aux durées de vie : les vues ne peuvent pas survivre au buffer ; si vous devez stocker au-delà, copiez ou utilisez `Bytes`/`Arc` selon le modèle de propriété.

**Buffer et framing** : pour le TCP, un flux n'est pas une suite de messages : il faut un framing (longueur préfixée, ligne, codec). Tokio `Framed` + `LengthDelimitedCodec` ou `LinesCodec` avec taille max, ou un parseur manuel avec buffer croissant borné. Gérez les messages partiels (attendre plus d'octets), les messages multiples dans un read, les tailles invalides (fermer, journaliser, limiter). Évitez de concaténer des `Vec<u8>` à chaque read ; utilisez un buffer circulaire ou `BytesMut` et découpez par `split_to`.

**Zéro-copie vs simplicité** : commencez par une version claire, mesurez, puis introduisez les vues/Cow là où le profiling montre des allocations dominantes. Un parseur zéro-copie est plus difficile à faire correctement (durées de vie, échappements, erreurs) ; gardez des tests différentiels contre une version naïve et du fuzzing. Ne conservez jamais une `&str` vers un buffer réutilisé.

> **Erreur de débutant** : appeler `BufReader::lines()` ou `read_until` sans limite de taille, ou stocker une `&str` produite par un parseur zéro-copie dans une structure qui survit au buffer. La première erreur transforme une ligne de 1 Gio en allocation fatale ; la seconde ne compile généralement pas, mais un contournement avec `unsafe` ou `transmute` créerait une référence pendante. Définissez toujours une taille maximale par trame et par buffer, rejetez tôt (`413` ou fermeture), et possédez (`String`, `Bytes`) dès que la donnée doit dépasser la durée de vie du buffer d'entrée.

**Streaming et mémoire bornée** : traitez des fichiers/ensembles ligne par ligne ou par lots (`chunks`, `BufReader::lines` avec limite, itérateurs), évitez de charger tout en mémoire ; pour les traitements longs, fournissez une progression, un arrêt propre et des métriques. Pour les gros messages, fixez un budget et rejetez tôt (HTTP 413, code fermé) plutôt que d'allouer.

### 8.2.1 Framing, partial reads et budget mémoire

TCP est un flux d'octets : un `read` peut rendre un demi-en-tête, trois messages ou un octet du message suivant. Sans framing explicite, le parseur interprète des octets arbitraires comme des frontières et se désynchronise ; un attaquant peut exploiter cette confusion pour injecter un message ou provoquer une attente infinie. Trois familles de framing dominent : la **longueur préfixée** (un entier fixe indique la taille du corps, simple mais il faut valider la taille avant d'allouer), le **délimiteur** (ligne terminée par `\n`, CSV, protocole texte ; il faut gérer les échappements, les lignes vides et une longueur maximale), et la **taille fixe** (messages courts, mais gaspillage et évolution difficile). Un codec Tokio comme `Framed` avec `LengthDelimitedCodec` ou `LinesCodec` évite de réécrire l'état de découpage ; configurez toujours explicitement la taille maximale de trame ou de ligne, car la valeur par défaut n'est pas adaptée à votre budget mémoire.

Le budget se calcule avant de choisir un codec. Si 10 000 connexions conservent chacune 16 Kio de buffer, cela fait 160 Mio rien qu'en buffers, sans compter les tâches, les structures de connexion et les buffers du noyau ; avec une limite de trame d'1 Mio et 1 000 connexions, on atteint 1 Gio. Une limite de trame ne protège donc que si le nombre de connexions simultanées est lui aussi borné (sémaphore, quota par IP, limite de tâches). Pour un grand nombre de petites requêtes, un buffer de 8 à 16 Kio et une trame maximale de quelques dizaines de Kio suffisent souvent ; pour un transfert de fichiers, préférez un flux borné ou un protocole de type `Content-Length` avec écriture en morceaux, plutôt que de charger la pièce en mémoire. Les réponses ont le même problème : `write_all` peut être partiellement effectué, et une écriture lente ne doit pas bloquer tous les clients ni accumuler des messages dans une file non bornée.

Deux subtilités de concurrence frappent les adaptateurs réseau. D'abord, `read_exact` et les lectures en plusieurs morceaux ne sont pas des opérations atomiques du point de vue de l'annulation : si un timeout ou un `select!` abandonne le futur après avoir consommé une partie du flux, ces octets sont perdus pour l'appel suivant. Soit vous gardez l'état de lecture dans une structure qui survit à l'annulation, soit vous laissez la tâche de lecture propriétaire du flux et communiquez par canal, soit vous acceptez de fermer la connexion. Ensuite, une boucle qui lit des trames doit traiter tous les messages complets présents dans le buffer avant de relire (plusieurs trames par `read`), et refuser une trame de longueur nulle si elle n'a pas de sens métier, sous peine de boucle chaude ou de protocole désynchronisé. Testez avec des lectures fragmentées (un octet à la fois, `duplex`, `read_buf` aléatoire), des clients lents et des trames trop grandes. En production, instrumentez le nombre de trames rejetées, les octets bufferisés et le temps passé en attente d'un en-tête : une hausse de la mémoire par connexion ou des rejets `too large` précède souvent un incident plus grave.

### Exemple complet : parseur zéro-copie testable

Voici un mini-projet compilable qui applique la séparation domaine/adaptateur et le parsing emprunté. Créez-le avec `cargo new demo_parse`, puis remplacez `src/main.rs` par :

```rust
#[derive(Debug, PartialEq, Eq)]
pub struct Commande<'a> {
    pub nom: &'a str,
    pub valeur: &'a str,
}

pub fn parser_ligne(ligne: &str) -> Result<Commande<'_>, &'static str> {
    let ligne = ligne.trim_end_matches(|c| c == '\r' || c == '\n');
    let (nom, valeur) = ligne.split_once('=').ok_or("séparateur '=' manquant")?;
    if nom.is_empty() {
        return Err("nom vide");
    }
    if valeur.contains('\0') {
        return Err("octet nul interdit");
    }
    Ok(Commande { nom, valeur })
}

fn main() {
    let ligne = "mode=prod\n";
    match parser_ligne(ligne) {
        Ok(c) => println!("nom={} valeur={}", c.nom, c.valeur),
        Err(e) => eprintln!("erreur: {e}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ligne_nominale() {
        assert_eq!(
            parser_ligne("mode=prod\r\n"),
            Ok(Commande { nom: "mode", valeur: "prod" })
        );
    }

    #[test]
    fn ligne_invalide() {
        assert!(parser_ligne("sans_separateur").is_err());
        assert!(parser_ligne("=valeur").is_err());
    }
}
```

**Lecture pas à pas du parseur.** `Commande<'a>` ne possède aucune chaîne : `nom` et `valeur` sont des slices du buffer d'entrée. `ligne.trim_end_matches(...)` enlève d'abord `\r` et `\n` sans allouer, puis `split_once('=')` rend deux vues autour du premier séparateur ou `None`. Les validations (`nom` non vide, pas d'octet nul) retournent des erreurs statiques avant de construire la valeur ; le `?` propage l'absence de séparateur. Le test nominal vérifie que `\r\n` est bien retiré et que les champs restent empruntés à la chaîne de test, qui vit assez longtemps. En production, remplacez le `&'static str` par un enum d'erreurs et ajoutez la limite de taille de ligne dans l'adaptateur, pas dans ce parseur sans I/O.

Exécutez et testez :

```bash
cargo run --quiet
cargo test --quiet
```

La sortie de `cargo run` doit être `nom=mode valeur=prod`, et les deux tests doivent passer. Ce code n'alloue aucune `String` pour les champs : `Commande<'a>` emprunte le buffer d'entrée, et le compilateur refuse de retourner une `Commande` qui survivrait à la chaîne passée à `parser_ligne`. C'est exactement le contrat d'un parseur zéro-copie : le domaine manipule des vues tant que le buffer est vivant, et l'adaptateur (lecture fichier, socket, CLI) décide s'il doit conserver une copie avec `to_owned()` ou `String`. Pour un vrai service, remplacez `main` par un adaptateur qui lit des lignes avec `BufRead`, limite la taille de chaque ligne (par exemple 4 Kio), rejette les entrées trop longues et transforme les erreurs en réponse ou code de sortie ; gardez `parser_ligne` sans I/O pour qu'il reste testable et réutilisable. Ajoutez ensuite des tests de propriétés (`proptest`) qui vérifient qu'aucune entrée arbitraire ne provoque de panique et que `parser_ligne(format!("{nom}={valeur}"))` restitue les champs attendus. Ce petit exemple montre aussi pourquoi les lifetimes ne sont pas un obstacle : elles rendent explicite la durée de vie du buffer et empêchent une utilisation après libération, sans coût à l'exécution.

## 8.3 Réseau, concurrence et observabilité

**Serveur réseau** : écoute, accept, limite de connexions (`Semaphore`), une tâche par connexion ou un pool/event-loop selon la charge, timeouts de lecture/écriture/idle, limites de framing, arrêt propre (SIGINT/SIGTERM, drain avec délai, fermeture des canaux). Utilisez TLS via `rustls` (configuré correctement : versions, suites, certificats, ALPN, mTLS si nécessaire) ou terminez TLS au proxy selon l'architecture ; ne réimplémentez pas la crypto.

**Concurrence** : partagez l'état immuable via `Arc`/références, utilisez des canaux bornés pour les messages et la backpressure, des `Semaphore` pour les ressources, des `JoinSet`/supervision pour les tâches, et des `CancellationToken` pour l'arrêt. Évitez les verrous tenus à travers `.await` ; si nécessaire, `tokio::sync::Mutex` et sections critiques courtes. Pour les opérations bloquantes, `spawn_blocking` avec un pool borné. Pour les charges CPU, un pool dédié/Rayon ; ne mélangez pas calculs longs et I/O sur les mêmes workers.

**Observabilité** : utilisez `tracing` (spans, champs structurés, niveaux, filtres) plutôt que des `println!` ; logs JSON en production, identifiant de corrélation, latence/débit/erreurs, saturation des files/du pool, version du binaire, sans secrets. Exposez des métriques (compteurs, histogrammes) via Prometheus/OpenTelemetry ou un endpoint interne ; instrumentez les frontières (requête, message, appel externe) sans surcharger le hot path. Alertes sur symptômes (latence de queue, taux d'erreur, saturation), pas seulement sur CPU. Tracez les erreurs avec leur chaîne de causes ; échantillonnez les traces en production.

**Déploiement** : binaire statique ou image minimale (distroless), utilisateur non root, système de fichiers en lecture seule, limites CPU/mémoire/pids, healthchecks, arrêt propre, logs sur stdout/stderr, configuration par environnement/fichier, secrets montés et non dans l'image. Fournissez une procédure de rollback et des métriques de démarrage (version, config validée).

### 8.3.1 Dimensionner la concurrence, la backpressure et l'arrêt

La loi de Little donne un ordre de grandeur solide pour dimensionner un service : le nombre moyen de requêtes en vol `L` vaut le débit `λ` multiplié par le temps de séjour `W`. À 2 000 requêtes/s et 150 ms de traitement, il y a en moyenne 300 requêtes en cours ; un `Semaphore` fixé à 400 laisse 33 % de marge pour les pics et les queues. Si le débit entrant monte à 3 000/s alors que la capacité de service reste à 2 000/s, la file croît de 1 000 requêtes/s et un file non bornée finit par consommer toute la mémoire ; une file bornée transforme la saturation en refus contrôlé (503/429 avec `Retry-After`) ou en ralentissement du producteur. Le taux d'utilisation `ρ = λ × W / capacité` approche 1 quand la file explose : à 80 % de charge, le temps d'attente augmente déjà fortement, et les histogrammes de latence le montrent mieux que la moyenne. Côté CPU, si une requête consomme 2 ms de calcul et que le débit est de 2 000/s, il faut 4 cœurs à 100 % juste pour le calcul : un pool de 8 workers n'est pas un luxe, c'est la marge nécessaire aux pics et au ramasse-miettes des allocations.

Les opérations bloquantes ont leur propre budget. `spawn_blocking` sort du pool async mais utilise un pool dont la taille par défaut est limitée (512 threads dans Tokio, selon configuration). Si 1 000 requêtes/s appellent une fonction C qui bloque 100 ms, il faut environ `1 000 × 0,1 = 100` threads bloquants simultanés ; à 5 000/s et 100 ms, on atteint 500 threads et le pool sature. Dans ce cas, la vraie réponse est de réduire le temps bloquant, d'augmenter un pool dédié avec borne, ou de passer par de l'I/O asynchrone, pas de lancer des threads sans limite. Pour un calcul CPU long, un pool dédié ou une file de travaux évite de voler les workers réseau qui doivent continuer à accepter et router les requêtes.

L'arrêt propre suit une séquence précise : passer la sonde de readiness à échec pour retirer l'instance du load balancer, cesser d'accepter de nouvelles connexions, laisser les requêtes en cours terminer jusqu'à une échéance de drainage, puis forcer la fermeture et quitter. Dans Kubernetes, le délai de grâce est de 30 s par défaut : un drainage de 20 à 25 s laisse une marge avant le `SIGKILL`. Les requêtes en vol doivent déjà avoir leur propre budget (par exemple 2 s), sinon un client lent retient un worker pendant tout le drainage. Pour HTTP/2, la fermeture gracieuse envoie `GOAWAY` et attend la fin des flux ; pour un protocole maison, prévoyez une trame de fermeture ou un `CancellationToken` partagé. Attention aux tâches détachées : un `spawn` sans `JoinSet`, sans canal de résultat ni journal d'erreur n'est pas attendu par l'arrêt et peut disparaître au milieu d'une écriture. Les tests d'arrêt envoient `SIGTERM` sous charge, vérifient que les réponses en cours aboutissent, qu'aucune nouvelle connexion n'est acceptée et que le code de sortie est propre ; un second signal peut forcer la sortie immédiate. Enfin, l'annulation d'un `select!` ou d'un `timeout` abandonne le futur : une écriture partielle, une transaction ouverte ou un verrou doivent être nettoyés par un `Drop` correct ou rendus idempotents, sinon la reprise laisse un état incohérent.

### 8.3.2 Observabilité : mesurer ce qui coûte et ce qui alerte

Un service lisible en incident expose trois signaux complémentaires : des **logs structurés** avec des champs stables (`request_id`, route normalisée, statut, latence, version), des **métriques** agrégées peu cardinales (taux, erreurs, durées, saturation) et des **traces** corrélées par un identifiant propagé. Le volume se dimensionne : 3 000 requêtes/s avec deux lignes de 300 octets par requête produisent environ 1,8 Mo/s, soit 155 Go par jour avant indexation ; passer à une ligne par requête ou échantillonner les logs de debug change l'ordre de grandeur de la facture et du temps de recherche. Ne journalisez jamais les en-têtes d'autorisation, les corps de requête sensibles ou les jetons ; utilisez un identifiant de corrélation et un identifiant d'utilisateur opaque si nécessaire. En Rust, `tracing` avec `#[instrument(skip(secret))]` et des champs explicites évite les pièges du formatage libre ; vérifiez aussi que le `Debug` des structures journalisées ne contient pas de secret.

La cardinalité des métriques est la principale cause d'explosion des coûts. Une métrique de latence étiquetée par route, statut et région peut avoir quelques milliers de séries, ce qui est gérable ; ajouter `user_id`, `request_id` ou une URL brute avec paramètres crée des millions de séries et fait échouer le stockage. Normalisez les routes (`/utilisateurs/{id}` plutôt que l'identifiant), bornez les valeurs des étiquettes et séparez les métriques des événements détaillés. Pour la latence, utilisez un histogramme avec des buckets adaptés à votre SLO (par exemple 5 ms à 2 s) et regardez p50, p99 et p999 ; la moyenne masque les queues. Un objectif de disponibilité à 99,9 % sur 30 jours autorise environ 43 minutes d'indisponibilité (0,001 × 43 200 minutes), et 99,95 % environ 21,6 minutes. Les alertes doivent viser les symptômes et la consommation du budget d'erreur (taux d'erreur et latence sur plusieurs fenêtres), pas seulement le CPU : un CPU élevé avec une latence normale peut être un service qui travaille bien, tandis qu'un CPU bas avec une latence qui explose signale un blocage, un verrou, une I/O ou une résolution DNS. Tracez les requêtes à un taux d'échantillonnage raisonnable (1 % en tête, conservation des erreurs en fin de chaîne si l'infrastructure le permet) et joignez l'identifiant de trace aux logs d'erreur : en incident, on veut relier la plainte utilisateur à une trace et à l'état d'une file, pas chercher dans des millions de lignes non corrélées. Journalisez aussi les paniques et les rejets de backpressure avec un compteur : ce sont souvent les premiers signes d'un problème de capacité.

> **En production / DevOps** : avant la mise en production, vérifiez trois choses sur le service : une limite de connexions et de taille de message est active, l'arrêt propre draine les requêtes dans le budget Kubernetes, et les métriques exposent latence, erreurs, saturation et files sans étiquette à forte cardinalité. Testez un client lent, une trame géante et un `SIGTERM` sous charge ; ce sont les scénarios qui distinguent un service robuste d'une démonstration qui ne tient que le cas nominal. Placez les secrets dans un montage ou un coffre, jamais dans l'image, et gardez un SBOM et un artefact signé pour chaque release.

## 8.4 Tests, revue et audit

**Pyramide** : tests unitaires du domaine et du parseur (cas normaux, limites, erreurs), tests d'intégration du serveur (port éphémère, client réel, timeouts, arrêt), tests de propriétés (`proptest`) pour les parseurs/encodeurs (aller-retour, invariants, pas de panique), fuzzing (`cargo-fuzz`) aux frontières binaires/réseau, Miri pour les modules `unsafe`, sanitizers pour la FFI, tests de charge pour la latence/backpressure. Tests déterministes : horloge/timers injectés (`tokio::time::pause`), pas de `sleep` arbitraire, pas de dépendance à l'ordre des tests. Couverture utile (pas un objectif absolu) et tests de régression pour chaque bug.

**Revue de code** : cherchez les invariants et les frontières (entrées non validées, `unwrap`/indexation, tailles non bornées, `unsafe` sans `SAFETY`, dépendances ajoutées, fuites de secrets, tâches non supervisées, annulation dangereuse, verrous à travers `.await`, erreurs avalées). Utilisez Clippy (`-D warnings` selon le contexte), fmt, `cargo deny`/audit en CI, et une checklist de revue (annexe B).

**Audit complet (TP 6)** : pour un projet donné (le vôtre ou open source) :

1. **Cartographier** : architecture, données sensibles, frontières de confiance, dépendances directes/transitives, zones `unsafe`/FFI, `build.rs`/proc-macros, points d'entrée réseau/fichier/CLI.
2. **Outils** : `cargo audit`, `cargo deny check`, `cargo geiger` (si installé), `cargo tree -d`, `cargo metadata`, `cargo outdated` (information), Clippy, tests, Miri/sanitizers sur les zones concernées.
3. **Revue manuelle ciblée** : validation des entrées, tailles/limites, crypto/RNG, secrets (`grep` ciblé, historique git, logs), permissions/déploiement, CI, gestion des erreurs/paniques, dépendances et `build.rs`.
4. **Dynamique** : fuzzing des parseurs, tests de charge/DoS (payloads profonds, grandes tailles), vérification des timeouts et de l'arrêt, observation des logs (pas de secrets).
5. **Rapport** : constats classés par sévérité (critique/élevé/moyen/faible) avec preuve, impact, correctif, effort ; quick wins vs refontes ; plan de vérification et de suivi. Ne confondez pas absence de vulnérabilité signalée et absence de risque ; documentez les risques acceptés.

Le corrigé du TP 6 (annexe E) fournit une grille de notation et un exemple de rapport.

**Lecture pas à pas du TP 6.** Travaillez sur un projet assez petit pour être lu en entier, ou sur une seule frontière d'un gros projet (parseur réseau, module FFI, pipeline de dépendances). Écrivez d'abord une cartographie d'une page : types du domaine, adaptateurs, points d'entrée, secrets, dépendances directes et `build.rs`. Récoltez les preuves automatiques (`cargo tree`, `audit`, `deny`, tests, Clippy) dans un dossier daté, puis relisez manuellement les cinq zones à plus fort impact : validation des entrées, tailles et conversions, `unsafe`/FFI, secrets/logs, CI et permissions. Pour chaque constat, notez la ligne exacte, reproduisez le problème par un test ou une commande, estimez l'impact et proposez un correctif avec son effort. Terminez par un plan en deux vagues : quick wins sous une journée et refontes structurantes ; vérifiez chaque correctif par un test de régression.

### 8.4.1 Ce que chaque test prouve, et combien il coûte

Les tests unitaires du domaine et du parseur sont la base : ils sont rapides, déterministes et locally ciblés, mais ils ne voient ni la configuration, ni le réseau, ni le comportement sous charge. Les tests d'intégration du serveur, sur un port éphémère (`127.0.0.1:0`), vérifient le câblage réel, les timeouts et l'arrêt ; ils sont plus lents et doivent rester peu nombreux. Les tests de propriétés explorent des entrées générées et réduisent automatiquement un contre-exemple, ce qui est excellent pour un parseur ou un encodeur, mais ils ne valent que par l'oracle : un test qui compare l'encodeur et le décodeur de la même implémentation peut passer alors que les deux partagent le même bug. Ajoutez une implémentation de référence naïve et un test différentiel pour les formats délicats.

Le fuzzing guidé par la couverture trouve des paniques, des débordements et des invariants violés sur des entrées que personne n'écrit à la main ; un fuzzer peut exécuter des milliers à des dizaines de milliers d'entrées par seconde selon le harnais, donc une nuit représente des centaines de millions d'exécutions, à condition de conserver le corpus et de le rejouer en régression. Il ne prouve pas l'absence de bug et ne trouve que ce que l'oracle exprime : si le parseur retourne une valeur fausse sans paniquer, ajoutez des assertions ou des tests de propriétés. Miri détecte l'UB, les violations d'aliasing et de provenance dans le code `unsafe`, mais il est souvent des dizaines à des centaines de fois plus lent, ignore le code C d'une FFI réelle et ne remplace pas les sanitizers (ASan/UBSan/TSan) exécutés sur des tests d'intégration. Pour un algorithme concurrent, Loom explore des entrelacements, au prix d'une explosion combinatoire : limitez le nombre de threads et d'opérations, ciblez les primitives critiques. Enfin, `cargo mutants` ou le test de mutation mesurent la qualité des assertions en modifiant le code et en vérifiant qu'un test échoue ; c'est coûteux à chaque commit, réservez-le à des modules critiques ou à des campagnes planifiées.

La règle pratique est de répartir les coûts : tests unitaires et propriétés rapides à chaque PR (objectif de quelques minutes), fuzzing/Miri/sanitizers et charge en nightly ou avant release, tests de régression ajoutés pour chaque bug corrigé. Rendez les tests déterministes en injectant l'horloge (`tokio::time::pause`), en fixant les graines, en évitant les `sleep` arbitraires et en isolant les ports et répertoires temporaires. Un test qui échoue une fois sur dix en CI consomme plus de temps qu'il n'en économise : cherchez la course ou l'hypothèse sur l'ordonnancement avant de le marquer « flaky ».

### 8.4.2 Revue de code : lire les frontières avant le style

Une revue utile commence par la question « qu'est-ce qui a changé dans les frontières de confiance ? », pas par l'indentation. Lisez d'abord les types et signatures publics : un nouveau `pub`, un champ exposé, une erreur élargie ou un paramètre `&mut` modifient le contrat. Ensuite les points d'entrée : une entrée externe est-elle validée avant allocation ou indexation, les tailles et profondeurs sont-elles bornées, les conversions utilisent-elles `try_into` plutôt que `as`, les chemins et redirections sont-ils contrôlés ? Passez aux blocs `unsafe` et `extern "C"` : chaque bloc doit avoir un commentaire `SAFETY` qui énonce les invariants (alignement, initialisation, aliasing, durée de vie, `Send`), et la revue doit vérifier que ces invariants tiennent aussi en cas d'erreur ou de panique. Cherchez ensuite les signaux de concurrence : verrou standard tenu à travers un `.await`, tâche `spawn` sans supervision, `select!` qui annule une écriture partielle, `JoinHandle` ignoré, canal non borné, `RwLock` ou `Mutex` dans un chemin chaud.

Côté dépendances, regardez le diff de `Cargo.lock`, l'arrivée d'un `build.rs` ou d'une proc-macro, l'activation d'une feature par défaut et toute modification de `.cargo/config.toml`. Une dépendance ajoutée pour économiser dix lignes de code peut valoir des centaines de milliers de lignes non auditées et un nouveau `build.rs` ; demandez pourquoi la bibliothèque standard ou une crate déjà présente ne suffit pas. Les signaux faibles dans le code applicatif méritent aussi une question : un `unwrap()` sur une valeur issue d'une entrée, un `clone()` ajouté dans une boucle chaude pour faire taire le borrow checker, un `#[allow(clippy::...)]` sans justification, un `let _ =` qui avale une erreur, un log qui ajoute un champ potentiellement sensible, une panique dans un callback FFI. Beaucoup de ces lignes compilent et passent les tests heureux ; elles ne se voient qu'en revue ou en incident.

La taille de la revue compte : au-delà de quelques centaines de lignes, l'attention chute et les frontières se noient dans le bruit. Préférez des PR découpées par intention (types/domaine, adaptateur, tests, dépendances) et laissez l'outillage traiter le formatage, Clippy, l'audit et les tests pour concentrer la lecture humaine sur les invariants. Une revue de sécurité n'est pas une chasse aux fautes de style : elle doit pouvoir répondre à « quel est le pire scénario avec une entrée malveillante, un client lent ou une dépendance compromise, et où est la limite qui l'empêche ? ».

> **À savoir expliquer** : pourquoi le domaine ne doit dépendre ni de Tokio ni du format de transport, pourquoi TCP exige un framing et des bornes, pourquoi un `Semaphore` et un canal borné limitent la mémoire, et pourquoi `cargo audit` + Clippy ne remplacent ni la revue des frontières ni le fuzzing.

## 8.5 Vérifiez votre compréhension

1. Pourquoi les types du domaine ne doivent-ils pas dépendre de Tokio ou de la base de données ?
2. Pourquoi un flux TCP doit-il être « framé », et que se passe-t-il sans framing ?
3. Pourquoi une architecture à crates multiples peut-elle améliorer la sécurité et la vitesse de build ?
4. Quels tests privilégier pour un parseur binaire, et pourquoi ?
5. Pourquoi `cargo audit` et Clippy ne suffisent-ils pas pour un audit de sécurité ?

**Éléments de réponse**

1. Parce que le domaine doit rester testable, réutilisable et indépendant des choix d'infrastructure :
    - Les dépendances I/O/runtime dans le domaine couplent la logique métier à un runtime et rendent les tests plus lourds et les changements plus coûteux.
    - Les adaptateurs traduisent les entrées/sorties.

2. Parce que TCP est un flux d'octets sans frontières de messages : les lectures peuvent contenir un message partiel, plusieurs messages ou des octets d'un message suivant.
    - Sans framing (longueur, délimiteur, codec), le parseur ne sait pas où commence/finit un message et peut désynchroniser ou allouer sans limite.

3. Parce que les dépendances d'une crate `core` sans I/O sont plus petites et plus faciles à auditer :
    - Les frontières empêchent les dépendances lourdes (Tokio, TLS, base) de contaminer le domaine, réduisent les features et découpent les compilations
    - La crate `unsafe`/FFI peut être isolée et testée séparément.

4. Des tests de propriétés (aller-retour, invariants, absence de panique sur entrées arbitraires), du fuzzing avec corpus et comparaison à une implémentation de référence, des tests de cas limites et de tailles invalides, et Miri/sanitizers si `unsafe`
    - Parce que les parseurs binaires sont exposés à des entrées malformées et que les bugs y sont souvent des cas limites ou des dépassements.

5. Parce qu'ils ne détectent que les problèmes connus ou certains motifs : un `cargo audit` ne voit pas les vulnérabilités inconnues, la logique, les secrets, les mauvaises configurations, les `build.rs` malveillants ou l'absence de limites
    - Clippy analyse la forme du code, pas les exigences de sécurité ni le comportement à l'exécution.


> **À retenir**
> - **Domaine au centre, adaptateurs autour, dépendances minimales et verrouillées.**
> - **Framing, limites, backpressure, timeouts et arrêt propre** sont non négociables pour un service réseau.
> - **Observabilité structurée et sans secrets** : logs, métriques, traces, corrélation.
> - **Tests différentiels + propriétés + fuzzing** pour les parseurs ; Miri/sanitizers pour l'`unsafe` ; audit outillé ET revue manuelle.
<!-- DETAIL:FIN -->
