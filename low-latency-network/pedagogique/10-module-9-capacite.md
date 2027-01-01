# Module 9 — Capacité, benchmarks et validation

> [← Module 8](09-module-8-securite.md) · [Index](README.md) · [Module 10 →](11-module-10-runbook.md)

## 📖 Leçon du jour

« Notre système tient 500 000 messages par seconde. » Très bien. **À quelle latence ? Avec quel taux d'erreur ? Sur quelle durée ? Selon quel profil de trafic ? Et comment le sais-tu ?** Un chiffre de capacité sans protocole est un slogan. Dans ce module, tu vas apprendre à mesurer une capacité **honnête**, à éviter l'omission coordonnée, et à distinguer la **capacité sûre** du **point de rupture**.

**Durée** : 4 h 30 · **TP associé** : TP 6 (capacité et latence de queue).

---

## 🍽️ 1. Le problème : la capacité d'un restaurant n'est pas « 500 clients »

Imagine un restaurant. « 500 clients » ne veut rien dire sans savoir :

- **à quelle heure** ils arrivent (charge moyenne ou pic ?) ;
- **combien** arrivent en même temps (concurrence) ;
- **combien de temps** ils attendent avant d'être servis (file) ;
- **quelle marge** la cuisine garde pour un imprévu.

En réseau, c'est pareil. On confond souvent :

- **le débit maximal observé** (le pic de la soirée) ;
- la **capacité sûre** (ce qu'on peut tenir tous les jours avec le budget de latence) ;
- le **point de rupture** (là où la file explose ou les erreurs deviennent inacceptables).

> **Idée clé :** la capacité sûre est la charge maximale qui respecte le **budget de latence** et le **taux d'erreur**, avec une **marge**. Ce n'est pas le chiffre le plus flatteur du benchmark.

---

## 🔁 2. Charge ouverte vs charge fermée : le piège numéro un

### Les deux modes

```text
CHARGE OUVERTE — le générateur envoie à cadence fixe, quoi qu'il arrive
  t=0   envoi 1
  t=1ms envoi 2
  t=2ms envoi 3   ← même si la réponse de l'envoi 1 n'est pas revenue
  t=3ms envoi 4       il continue d'envoyer : la file se révèle

CHARGE FERMÉE — chaque client attend sa réponse avant d'envoyer la suivante
  envoi 1 → réponse (5 ms) → envoi 2 → réponse (5 ms) → ...
  si le service ralentit à 50 ms, le débit baisse tout seul
  → la latence mesurée reste artificiellement basse
```

| Mode | Variable contrôlée | Ce qu'il révèle | Piège |
|------|--------------------|-----------------|-------|
| **Ouverte à débit constant** | débit d'émission | latence et file sous débit imposé | générateur en retard, coordinated omission |
| **Ouverte en rafales** | profil temporel | absorption des pics, drops | rafale non reproductible |
| **Fermée à N clients** | concurrence | débit maximal, saturation | latence flatteuse quand ça ralentit |
| **Fermée à durée fixe** | temps de réflexion | coût par requête | ne teste pas un débit cible |
| **Mixte** | plusieurs classes | priorités, head-of-line | interprétation complexe |

**Règle :** pour prouver qu'un système tient un **SLO de latence à débit imposé**, utilise une **charge ouverte**. La charge fermée est utile pour mesurer la concurrence et la saturation, pas pour promises un p99 à débit donné.

---

## 🕳️ 3. L'omission coordonnée (*coordinated omission*)

C'est le biais le plus courant et le plus dangereux des benchmarks de latence.

### Le scénario

Un générateur doit envoyer une requête **toutes les 1 ms**. À `t = 100 ms`, le système se fige pendant **100 ms** (GC, pause kernel, saturation, bascule). Pendant ce temps, le générateur :

- en charge fermée, ou bloqué sur un appel, n'envoie **rien** ;
- à `t = 200 ms`, il envoie **une** requête, qui répond en 1 ms.

Résultat naïf : « latence = 1 ms ». En réalité, **99 requêtes** qui auraient dû partir ont été retardées de 0 à 100 ms. Le p99 réel est de l'ordre de **100 ms**, pas de 1 ms.

```mermaid
sequenceDiagram
    participant G as Générateur
    participant S as Système
    Note over G,S: cadence prévue : une requête par ms
    G->>S: requête t=0
    S-->>G: réponse en 1 ms
    G->>S: requête t=1
    S-->>G: réponse en 1 ms
    Note over S: gel de 100 ms (t=2 → t=102)
    Note over G: en boucle fermée, G n'envoie rien<br/>pendant le gel
    G->>S: requête suivante à t=102
    S-->>G: réponse en 1 ms
    Note over G: mesure naïve : p99 = 1 ms
    Note over G: réalité : 99 requêtes auraient attendu jusqu'à 100 ms
```

### La correction

On mesure la latence depuis l'instant **planifié**, pas depuis l'instant réel d'envoi :

```text
latence_corrigée = fin − t_planifié
```

ou, pour chaque requête, on ajoute le retard d'émission à la latence observée. Avec un histogramme, on enregistre aussi les valeurs intermédiaires pour les requêtes omises (par exemple avec `recordValueWithExpectedInterval` dans HdrHistogram).

**Règles :**

1. Documente toujours si tes chiffres sont **corrigés** ou **bruts**.
2. Ne compare jamais un p99 corrigé avec un p99 brut.
3. Vérifie que le générateur tient lui-même sa cadence (CPU, dérive d'émission, files internes). Un générateur en retard fabrique de l'omission coordonnée sans le vouloir.

---

## 📊 4. Lire les percentiles sans se raconter d'histoires

### Combien d'échantillons ?

Pour affirmer qu'un p99 est sous un seuil avec une confiance de 95 %, il faut avoir observé assez d'événements. Si la probabilité de dépassement est de 1 %, la probabilité de n'en voir aucun sur `n` requêtes est `0,99^n`.

| Objectif | Ordre de grandeur | Pourquoi |
|----------|-------------------|-----------|
| p99 | quelques milliers d'échantillons | 100 échantillons = ~1 point au-dessus du seuil : bruit |
| p999 | ~1 million d'échantillons | sinon le p999 n'a aucun sens statistique |
| p9999 | dizaines de millions | réservé aux systèmes très cadencés |

Pour être observé avec 95 % de chances : ~299 requêtes pour un dépassement à 1 % (p99), ~2 996 pour 0,1 % (p999). **Avec 12 échantillons, ne parle pas de p999.**

### HdrHistogram : garder la distribution sans stocker chaque valeur

Un **HdrHistogram** stocke les valeurs dans des buckets logarithmiques à précision configurable (souvent 3 chiffres significatifs). Il couvre une large plage (µs à secondes), se **fusionne** entre threads et machines, et calcule p50, p99, p999, max et moyenne en mémoire bornée.

Points de vigilance :

- choisis l'unité et la précision **avant** la mesure ;
- vérifie l'erreur d'arrondi maximale ;
- un histogramme brut sans correction d'omission coordonnée reste biaisé ;
- un histogramme corrigé sans cadence attendue documentée n'est pas reproductible.

### Les pièges statistiques

- **Moyenner des percentiles** : le p99 moyen de dix machines n'est pas le p99 global. Seule la fusion des histogrammes le donne.
- **Comparer des fenêtres ou des charges différentes** : p99 minute vs p99 heure.
- **Oublier le warm-up** : JIT, caches, connexions, tables.
- **Confondre corrélation et causalité** : un gain peut venir d'un changement de charge.
- **Biais de sélection** : tester dix réglages et retenir le meilleur.
- **Sous-estimer la variance** : un gain de 5 µs avec une dispersion de 20 µs n'est pas démontré.

---

## 📐 5. Théorie des files : pourquoi ça explose près de 100 %

### M/M/1 : le modèle de base

Hypothèses : arrivées de Poisson, temps de service exponentiel, un serveur, file infinie.

```text
ρ = λ / μ                 (utilisation ; λ = arrivées/s, μ = service/s)
W = ρ / (μ − λ)           (temps d'attente moyen)
```

Avec un temps de service moyen de 10 µs (`μ = 100 000/s`) :

| Utilisation ρ | Attente moyenne |
|--------------:|----------------:|
| 50 % | 10 µs |
| 75 % | 30 µs |
| 90 % | 90 µs |
| 95 % | 190 µs |
| 99 % | 990 µs |

Quand ρ → 1, l'attente **diverge** : chaque point de charge supplémentaire coûte de plus en plus cher. C'est pour ça qu'un système à 95 % n'a plus de marge pour les rafales.

### M/D/1 : service constant

Si le temps de service est constant (déterministe), l'attente est environ **deux fois plus faible** que M/M/1 pour la même utilisation : 45 µs à 90 % au lieu de 90 µs. Leçon : **réduire la variance du temps de service** (préallocation, pas d'allocation dans le chemin chaud, lots bornés) rapporte souvent plus qu'augmenter le débit nominal.

### G/G/1 et la formule de Kingman

En réalité, les arrivées sont en rafale et les services variables. L'approximation de Kingman :

```text
Wq ≈ ρ/(1−ρ) × (Ca² + Cs²)/2 × (1/μ)
```

où `Ca²` et `Cs²` sont les carrés des coefficients de variation des arrivées et des services. Deux systèmes au même ρ peuvent avoir des queues très différentes si l'un est plus variable. **Lisser les arrivées (pacing) et réduire la variabilité du service** est souvent plus efficace que baisser la charge moyenne.

### Files finies : le compromis attente / perte

Une file réelle est **bornée**. Pour M/M/1/K (K places) :

```text
P_blocage = (1−ρ) ρ^K / (1−ρ^(K+1))     si ρ ≠ 1
débit utile = λ (1 − P_blocage)
```

Augmenter K absorbe plus de rafales mais laisse les paquets attendre plus longtemps. Augmenter λ au-delà d'un certain point n'augmente plus le débit utile : ça ne fait que croître la perte.

| Modèle | Hypothèse | Enseignement |
|--------|-----------|--------------|
| M/M/1 | Poisson, service exponentiel | la queue diverge quand ρ → 1 |
| M/D/1 | service constant | réduire la variance divise l'attente |
| M/M/c | c serveurs | le pooling aide, mais chaque serveur reste saturé à ρ → 1 |
| M/M/1/K | file finie | la perte remplace l'attente : dimensionner le compromis |
| G/G/1 (Kingman) | variabilité générale | variabilité et rafales dominent |

```mermaid
xychart-beta
    title "Attente moyenne vs utilisation (service = 10 µs)"
    x-axis "Utilisation (%)" [50, 75, 90, 95, 99]
    y-axis "Attente (µs)" 0 --> 1000
    line [10, 30, 90, 190, 990]
```

> **Attention :** ces modèles servent à **raisonner** et choisir des ordres de grandeur. Le trafic de marché est bursty, les services ne sont pas exponentiels et les files sont finies. Le benchmark sert à **décider**.

---

## 🎯 6. Capacité sûre, marge et saturation locale

### Capacité sûre vs point de rupture

```text
charge nominale ≤ capacité sûre < point de rupture
                  ↑ marge pour rafales,
                    pannes, maintenance
```

Une règle courante est de viser **60 à 70 %** de la capacité mesurée pour le trafic nominal, avec un test explicite du mode dégradé (perte d'un pair, d'un lien, d'un cœur). Cette marge n'est pas du gaspillage : elle retarde l'entrée dans la zone où le p99 s'envole et laisse le temps de réagir.

### La saturation est souvent locale avant d'être globale

Même si le total de la machine est à 55 %, la saturation peut être :

- un **cœur** qui traite les IRQ ;
- une **queue RSS** qui concentre un flux ;
- un **ring** trop petit ;
- une **file applicative par session** ;
- un **buffer partagé** de switch ;
- un **mempool** presque vide.

D'où la règle : mesure **par cœur, par file, par flux, par étage**, pas seulement le total.

### Head-of-line blocking applicatif

Un message lent ou un traitement bloquant dans une file unique retarde tous les messages derrière lui, y compris ceux qui ont un budget plus serré. Sépare les classes de trafic (market data, ordres, contrôle) par file, cœur ou priorité, et vérifie que la priorisation ne crée pas de famine.

### Le comportement en saturation doit être conçu

En saturation, le système doit :

- ralentir l'amont (backpressure) ;
- borner les files ;
- rejeter explicitement avec un code d'erreur ou déclencher le kill switch ;
- préserver l'audit ;
- rester diagnosticable.

Un système qui « tient » jusqu'à 100 % puis perd des messages **sans le signaler** échoue, même si sa moyenne est bonne.

---

## 🧪 7. Construire un benchmark reproductible

### Les 7 exigences

1. **Générateur indépendant** : processus ou machine séparés, CPU et réseau dimensionnés, horloge synchronisée. Vérifie sa capacité maximale à vide.
2. **Profil réaliste** : distribution des tailles, rafales (ouverture, annonce), sessions multiples, messages de contrôle, erreurs/reprises.
3. **Warm-up** : période de montée en charge **exclue** des mesures.
4. **Durée suffisante** : minutes à heures ; un **soak** révèle fuites, fragmentation, dérives, logs qui remplissent le disque.
5. **Trois axes mesurés** : débit, latence (histogramme + percentiles), ressources (CPU, mémoire, drops, cycles/paquet).
6. **Répétition** : 5 à 10 runs, variance run-to-run, intervalle de confiance. Alterne A/B/A/B pour annuler la dérive temporelle.
7. **Archivage** : versions du code, noyau, pilote, firmware, config, topologie, charge, graine, résultats bruts.

### Chaos contrôlé

Un test de **chaos** cible une propriété précise avec une hypothèse, un périmètre, une durée, un critère d'arrêt et un rollback :

- perte de paquets, latence et jitter (`tc netem`) ;
- coupure de lien, saturation CPU, disque plein ;
- saut d'horloge, arrêt du Grandmaster PTP ;
- arrêt d'un processus, redémarrage d'un switch ;
- saturation du mempool, flux inattendu, règles de flow en limite.

Le chaos n'est pas aléatoire : il vérifie qu'une propriété tient.

### Critères d'acceptation typiques

Pour un flux de marché, à `λ` messages/s pendant 1 heure :

- p99 de bout en bout ≤ budget ;
- p999 ≤ budget × 1,5 ;
- zéro drop NIC, zéro gap non récupéré ;
- taux d'erreur applicatif ≤ 10⁻⁶ ;
- CPU par cœur ≤ 70 %, mémoire stable ;
- offset PTP dans le seuil ;
- rollback testé.

Pour un flux d'ordres, ajoute : aucune perte d'ordre, aucune duplication, latence de session FIX dans le budget, comportement de saturation vérifié (blocage des nouveaux ordres plutôt qu'effondrement silencieux).

---

## 🧮 8. TP 6 — Modéliser la latence de queue et choisir une cible

### Énoncé

Un service de traitement a un temps de service moyen de **20 µs**. On injecte une charge ouverte de plus en plus élevée.

| Charge λ (messages/s) | Capacité μ (messages/s) | ρ = λ/μ | Attente M/M/1 | Attente M/D/1 |
|----------------------:|------------------------:|--------:|--------------:|--------------:|
| 25 000 | 50 000 | 0,50 | 20 µs | 10 µs |
| 37 500 | 50 000 | 0,75 | 60 µs | 30 µs |
| 45 000 | 50 000 | 0,90 | 180 µs | 90 µs |
| 47 500 | 50 000 | 0,95 | 380 µs | 190 µs |
| 49 500 | 50 000 | 0,99 | 1 980 µs | 990 µs |

### Questions

1. Pourquoi l'attente double-t-elle quand ρ passe de 90 % à 95 % ?
2. Le budget d'attente est de **150 µs**. Quelle charge maximale choisis-tu en M/M/1 ? En M/D/1 ?
3. Quelle est la différence entre « capacité sûre » et « point de rupture » ici ?
4. Pourquoi un service réel peut-il avoir une attente supérieure à M/M/1 ?
5. Que mesures-tu pour vérifier que le gain vient bien du réglage et non du hasard ?

<details>
<summary>Voir les réponses</summary>

1. Parce que l'attente est proportionnelle à `ρ/(1−ρ)`. À 90 %, le facteur vaut 9 ; à 95 %, il vaut 19 : la marge restante (1−ρ) a été divisée par deux.
2. En M/M/1 : `ρ/(1−ρ) × 20 µs ≤ 150 µs` → `ρ/(1−ρ) ≤ 7,5` → `ρ ≤ 0,882` → λ ≤ ~44 100 msg/s. En M/D/1, l'attente est divisée par 2 : `ρ/(1−ρ) ≤ 15` → `ρ ≤ 0,9375` → λ ≤ ~46 875 msg/s.
3. Le point de rupture est la charge où la file explose ou les erreurs deviennent inacceptables (proche de μ). La capacité sûre est plus basse : elle inclut la marge pour rafales, variabilité et pannes, et respecte le budget.
4. Parce que les arrivées sont corrélées/rafales et les services variables (Kingman), que les files sont partagées et que des traitements bloquants ou des accès mémoire distants augmentent la variance. M/M/1 suppose Poisson + exponentiel.
5. Plusieurs runs (5–10), même charge, même topologie, warm-up, histogrammes fusionnés, intervalle de confiance, A/B/A/B. On conclut seulement si le gain dépasse la variance run-to-run.

</details>

---

## 🧮 9. Exercices supplémentaires

### Exercice A — Capacité poll-mode et marge

Un serveur a 8 cœurs à 3,2 GHz. Le profil DPDK consomme 180 cycles/paquet ; le profil kernel 1 200 cycles/paquet. Cible : 10 Mpps.

1. Capacité théorique par cœur pour chaque profil.
2. Nombre de cœurs pour la cible.
3. Quelle marge gardes-tu ? Pourquoi ?
4. Pourquoi un flux unique change-t-il la réponse ?

<details>
<summary>Voir les réponses</summary>

1. DPDK : `3,2e9 / 180 ≈ 17,78 Mpps` ; kernel : `3,2e9 / 1200 ≈ 2,67 Mpps`.
2. DPDK : 1 cœur théorique ; kernel : 4 cœurs théoriques (`10 / 2,67 ≈ 3,75`).
3. Vise 60–70 % : DPDK 1 cœur peut suffire pour le flux, mais il faut au moins un cœur système/observabilité et une réserve ; kernel 4 cœurs théoriques → 6 cœurs pour rester autour de 62 %, plus le système. La marge absorbe les rafales, la perte d'un pair et les pics.
4. Parce qu'un flux unique reste sur un seul lcore : sa capacité est celle d'un cœur, pas de la somme des cœurs. La moyenne « flotte » peut être basse alors que le cœur du flux est à 80–90 %.

</details>

### Exercice B — Omission coordonnée

Un générateur doit envoyer 1 requête/ms pendant 1 s. Le système gèle 50 ms. En boucle fermée, le générateur n'envoie que 950 requêtes et mesure un p99 de 2 ms.

1. Pourquoi le p99 réel est-il très supérieur ?
2. Comment corriger la mesure ?
3. Combien de requêtes ont été « omises » ?

<details>
<summary>Voir les réponses</summary>

1. Pendant le gel, les requêtes qui auraient dû partir ne sont jamais envoyées : leurs latences potentielles (jusqu'à ~50 ms) ne sont pas comptées. Le p99 porte sur les seules requêtes réellement parties après le gel.
2. Mesurer depuis l'instant planifié (`t_planifié + i/λ`) et enregistrer la latence corrigée (ou ajouter le retard d'émission). Utiliser un histogramme qui impute les requêtes omises à leur intervalle attendu.
3. 50 ms à 1 requête/ms = environ 50 requêtes omises.

</details>

---

## ⚠️ 10. Pièges classiques

- **Mesurer en boucle fermée** puis annoncer un SLO à débit imposé.
- **Oublier l'omission coordonnée** ou corriger sans le dire.
- **Utiliser un générateur qui sature** avant le système testé.
- **Pas de warm-up**, 30 s de mesure, un seul run.
- **Ne regarder que la moyenne** ou que le p50.
- **Conclure sur un p999 avec 12 échantillons.**
- **Confondre capacité sûre et débit maximal observé.**
- **Oublier la saturation locale** (un cœur, une file).
- **Ne pas tester la saturation** : un système qui s'effondre silencieusement n'est pas validé.
- **Comparer des runs dont la variance dépasse le gain.**

---

## 🧠 Quiz de sortie

1. Pourquoi la charge ouverte révèle-t-elle mieux la queue que la charge fermée ?
2. Qu'est-ce que l'omission coordonnée ? Comment la corrige-t-on ?
3. Pourquoi un p999 sur 1 000 échantillons n'a-t-il pas de sens ?
4. Que signifie ρ = 0,95 et pourquoi est-ce dangereux ?
5. Quelle est la différence entre capacité sûre et point de rupture ?
6. Pourquoi un flux unique peut-il saturer un cœur alors que la machine est à 20 % ?
7. Pourquoi faut-il tester le comportement en saturation ?
8. Pourquoi un générateur en boucle fermée peut-il sous-estimer le p99 même sans gel visible ?

<details>
<summary>Voir les réponses</summary>

1. En charge ouverte, le débit d'émission est imposé indépendamment des réponses : si le service ralentit, les requêtes continuent d'arriver et la file se forme, ce qui se voit dans la latence. En charge fermée, le débit baisse quand le service ralentit, ce qui masque la queue.
2. C'est le fait de ne pas mesurer les requêtes qui auraient dû être envoyées pendant une pause du système. On corrige en mesurant depuis l'instant planifié et en enregistrant les valeurs imputées pour les requêtes omises.
3. Parce qu'il faudrait environ 3 000 observations pour espérer voir un dépassement à 0,1 % avec une bonne confiance ; avec 1 000, on estime un point situé au-delà du maximum observé.
4. Le serveur est occupé 95 % du temps ; la marge restante est de 5 %, l'attente moyenne vaut 19 fois le temps de service et la moindre rafale fait exploser la file.
5. La capacité sûre est la charge maximale qui tient le budget de latence et le taux d'erreur avec une marge ; le point de rupture est la charge où la file explose ou les erreurs deviennent inacceptables. La capacité sûre est toujours en dessous.
6. Parce que RSS colle un flux unique à une seule file et donc à un seul cœur. Ce cœur peut être à 100 % même si les autres sont presque vides.
7. Parce qu'un système peut « tenir » en moyenne puis perdre des messages ou s'effondrer sans le signaler. Il faut vérifier que la saturation produit un rejet propre, tracé, avec backpressure ou kill switch.
8. Parce que lorsque le service ralentit, le générateur envoie moins vite (il attend la réponse) : les requêtes qui auraient dû s'accumuler ne sont jamais créées, même sans gel net. La distribution observée est donc biaisée vers le bas.

</details>

---

## ✅ Ce que tu sais faire maintenant

- Distinguer charge ouverte et fermée, et choisir le bon mode pour la question posée.
- Expliquer et corriger l'omission coordonnée.
- Lire un histogramme, un p99 et un p999 avec un effectif suffisant.
- Utiliser M/M/1, M/D/1, Kingman et les files finies pour raisonner.
- Définir capacité sûre, marge, point de rupture et comportement en saturation.
- Concevoir un benchmark reproductible avec warm-up, soak, chaos et intervalles de confiance.

> **À retenir :** un chiffre de capacité n'existe qu'avec **son protocole** : charge ouverte, profil, durée, versions, topologie, percentile, erreurs et variance. La capacité que tu publies est la **capacité sûre**, pas le record du jour.

---

[← Module 8](09-module-8-securite.md) · [Index](README.md) · [Module 10 →](11-module-10-runbook.md)
