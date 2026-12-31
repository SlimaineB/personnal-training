# Module 1 — Fondations et budget de latence

> [← Chapitre 0](01-preliminaires.md) · [Index](README.md) · [Module 2 →](03-module-2-nic-pcie-irq.md)

## 📖 Leçon du jour

Tu vas apprendre à **décomposer une latence** en étapes mesurables, à distinguer **latence, débit, jitter et tail latency**, et à construire un **budget de latence** par composant. Objectif : ne plus optimiser au hasard.

**Durée** : 4 h · **TP associé** : TP 1 (budget et percentiles).

---

## 🚚 L'analogie du prof : le service de livraison

Imagine un service de livraison de colis :

- **Préparer** un colis (emballer, étiqueter) prend 5 minutes → c'est le **temps de service**.
- Mais si 200 colis attendent devant l'ouvrier, le client attendra peut-être 2 heures → c'est le **temps d'attente dans une file**.
- La moyenne de préparation (5 minutes) ne dit rien de ce que vit le client (2 heures).

En réseau, c'est pareil : un paquet subit des **services** (décodage, décision) et des **attentes** (dans le ring de la NIC, dans le socket, dans la file applicative). La latence totale = **somme des services + somme des attentes**.

```mermaid
flowchart LR
    S1["Service<br/>décodage<br/>qq µs"] --> W1["Attente<br/>dans le ring<br/>µs à ms"]
    W1 --> S2["Service<br/>décision<br/>qq µs"]
    S2 --> W2["Attente<br/>buffer socket<br/>µs à ms"]
    W2 --> S3["Service<br/>émission<br/>qq µs"]
    style W1 fill:#fff7e8,stroke:#9a5b06
    style W2 fill:#fff7e8,stroke:#9a5b06
```

> Le p99 raconte les moments où une file s'est formée. C'est souvent l'addition de plusieurs petites attentes qui domine le total.

---

## 📐 Ce que mesurent vraiment latence, débit et jitter (1.0–1.1)

| Grandeur | Définition simple | Exemple | Piège |
|----------|-------------------|---------|-------|
| **Latence** | Temps entre un événement et son effet observable | tick reçu → ordre envoyé | ne pas dire *laquelle* on mesure |
| **Débit** | Événements ou octets traités par seconde | 1 Mpps, 10 Gbit/s | un débit énorme peut cacher une latence pourrie |
| **Jitter** | Variation rapide de la latence autour de sa tendance | 100 µs de moyenne, entre 80 et 800 µs | une moyenne stable peut cacher un gros jitter |
| **Tail latency** | Latence des percentiles élevés (p99, p999, p9999) | p99 = 10 ms | une moyenne de 100 µs n'est pas « un système à 100 µs » |
| **Service** | Temps de traitement effectif | décodage 5 µs | optimiser le code si la file domine = mauvais poste |
| **Attente** | Temps passé dans une file | 2 ms dans un socket buffer | c'est souvent là que se joue le p99 |

### Le p99, expliqué simplement

Le **p99** est le délai en dessous duquel tombent 99 % des mesures. Si un système a 100 µs de moyenne et 10 ms au p99, alors **une fois sur cent**, l'ordre part avec 10 ms de retard : inacceptable pour un trader.

```mermaid
xychart-beta
    title "Distribution de latence — la moyenne cache la queue"
    x-axis "Latence" ["50µs", "100µs", "200µs", "500µs", "1ms", "2ms", "5ms", "10ms"]
    y-axis "Part des paquets (%)" 0 --> 60
    bar [5, 50, 25, 12, 5, 2, 0.9, 0.1]
```

---

## 🎯 Décomposer le chemin et poser un budget (1.1)

Un événement de marché traverse une chaîne de domaines : support physique et switches, carte réseau, bus PCIe, noyau ou chemin de contournement, puis application (décodage, carnet d'ordres, décision, risque, sérialisation, émission).

Poser un **budget de latence**, c'est attribuer à chaque étage une enveloppe chiffrée, un propriétaire, un instrument de mesure et une marge, puis vérifier que la somme reste sous l'objectif global.

### Exemple chiffré : budget de 500 µs pour un flux d'ordres

```mermaid
gantt
    title Budget de latence — 500 µs entre réception du tick et envoi de l'ordre
    dateFormat X
    axisFormat %L µs
    section Chemin
    Propagation + switches :a1, 0, 60
    Réception NIC + PCIe   :a2, after a1, 80
    Pile réseau + remontée :a3, after a2, 90
    Logique applicative    :a4, after a3, 200
    Sérialisation + émission :a5, after a4, 40
    Marge rafales          :a6, after a5, 30
```

![Budget de latence — exemple de 500 µs](diagrams/budget-latence.svg)

| Étage | Budget | Ce qui s'y passe |
|-------|-------:|------------------|
| Propagation + switches | 60 µs | signal dans les câbles et switchs |
| Réception NIC + PCIe | 80 µs | DMA, écriture en RAM, bus PCIe |
| Pile réseau + remontée | 90 µs | noyau, socket, réveil du processus |
| Logique applicative + risque | 200 µs | décodage, carnet, décision, contrôle des risques |
| Sérialisation + émission | 40 µs | préparation du paquet, envoi vers la NIC |
| **Marge rafales** | **30 µs** | imprévus |
| **Total** | **500 µs** | objectif de bout en bout |

**Pourquoi c'est utile :** si le p99 passe de 450 µs à 1,2 ms, tu peux interroger chaque étage avec **sa** métrique et voir lequel a consommé la marge. Sans budget, on optimise au hasard et on déplace souvent le goulot.

Un budget s'écrit en **distribution**, pas seulement en moyenne :

> « p50 < 150 µs, p99 < 500 µs, p999 < 1 ms », avec la charge, la fenêtre et la topologie associées.

---

## 🧮 Files d'attente, loi de Little et intuition des percentiles (1.2)

### Loi de Little

```
L = λ × W
```

- `L` : nombre moyen d'éléments dans le système ;
- `λ` : débit moyen (événements/s) ;
- `W` : temps moyen passé dans le système.

**Exemple de cohérence :** une file de réception contient 4 Mo et le débit est de 1,25 Go/s (10 Gbit/s) → temps moyen de vidange ≈ `4 Mo / 1,25 Go/s ≈ 3,2 ms`. Si l'application prétend traiter en 300 µs, il y a contradiction : soit le débit réel est plus faible, soit la file n'est pas vidée au rythme annoncé, soit la mesure ne couvre pas le même périmètre.

La loi de Little ne prouve pas la cause, mais elle signale vite une incohérence.

### Théorie des files : pourquoi ça explose près de 100 %

Notons `ρ` (rho) l'utilisation moyenne d'un serveur = débit / capacité de service. Dans le modèle simple M/M/1 :

```
Wq = ρ / (1 − ρ) × (1/μ)
```

où `1/μ` est le temps de service moyen. Avec un service de 10 µs :

| Utilisation ρ | Attente moyenne |
|---------------:|----------------:|
| 50 % | 10 µs |
| 90 % | 90 µs |
| 95 % | 190 µs |
| 99 % | 990 µs |

```mermaid
xychart-beta
    title "Attente moyenne vs utilisation (service = 10 µs)"
    x-axis "Utilisation (%)" [50, 75, 90, 95, 99]
    y-axis "Attente (µs)" 0 --> 1000
    line [10, 30, 90, 190, 990]
```

**Le modèle M/D/1** (temps de service constant) divise l'attente par environ 2 : 45 µs à 90 % au lieu de 90 µs. Leçon d'ingénierie : **réduire la variance du temps de service** (préallocation, pas d'allocation dynamique, lots bornés) rapporte souvent plus qu'augmenter le débit nominal.

### Files en cascade

```
paquet ──► [ ring NIC ] ──► [ file noyau ] ──► [ socket buffer ] ──► [ file appli ]
```

Le p99 final reflète le **premier étage saturé**. Mesurer la profondeur de chaque file et son débit est souvent plus instructif qu'un profil CPU.

---

## 📏 Mesurer sans se tromper (1.3–1.5)

### Combien d'échantillons ?

La précision d'un percentile dépend du nombre d'observations :

| Objectif | Ordre de grandeur |
|----------|-------------------|
| p99 | au moins quelques milliers d'échantillons ; 100 c'est très bruité |
| p99.9 | viser ~1 million d'échantillons pour une garantie sérieuse |

Conserve toujours **l'effectif** à côté du percentile : un p99 calculé minute par minute sur 6 000 messages est bruité ; un p99 horaire lisse un incident de 30 secondes.

### Le piège majeur : la coordinated omission

Un générateur en boucle **fermée** envoie une requête, attend la réponse, puis envoie la suivante. Si le système gèle 100 ms, aucune requête n'est planifiée pendant ce gel : les requêtes qui **auraient dû** partir ne sont jamais comptées, et la queue est sous-estimée de plusieurs ordres de grandeur.

```mermaid
sequenceDiagram
    participant G as Générateur fermé
    participant S as Système
    Note over G,S: t = 0 ms
    G->>S: requête 1
    S-->>G: réponse en 1 ms
    G->>S: requête 2
    S-->>G: réponse en 1 ms
    Note over S: gel de 100 ms (aucune requête envoyée !)
    G->>S: requête 3 après le gel
    S-->>G: réponse en 1 ms
    Note over G: La mesure naïve annonce p99 = 1 ms.
    Note over G: En réalité, des requêtes auraient attendu ~100 ms.
```

**Le remède : la charge ouverte.** Le générateur planifie les envois à des instants fixes :

```
t_i = t_0 + i / λ
```

indépendamment des réponses. Si le service ralentit, les requêtes continuent d'arriver et la file grandit → la vraie dégradation est révélée.

Vérifie aussi que le générateur tient sa propre cadence (CPU, dérive d'émission, ses propres files). Documente toujours si un percentile est **corrigé** ou **brut**, et ne compare jamais un chiffre corrigé avec un chiffre brut.

### Les pièges statistiques classiques

- ❌ **Moyenner des percentiles** : le p99 moyen de dix machines n'est pas le p99 global. Seuls des histogrammes fusionnables (HDRHistogram, DDSketch, t-digest, buckets identiques) le permettent.
- ❌ **Comparer des fenêtres ou des charges différentes.**
- ❌ **Oublier le warm-up** (montée en charge où caches, connexions et JIT se stabilisent).
- ❌ **Confondre corrélation et causalité** : un gain peut venir d'un changement de charge, pas du réglage.

### Les quatre domaines de temps

| Horloge | Usage | Attention |
|---------|-------|-----------|
| **TSC** | compteur de cycles CPU | vérifier constance et synchro entre sockets |
| **CLOCK_MONOTONIC** | durées locales | ne saute pas |
| **CLOCK_REALTIME** | heure murale | peut sauter (NTP, leap second) |
| **PHC** | horloge matérielle de la NIC | détaillée au module 5 |

> Comparer deux temps issus de domaines différents sans conversion produit des **latences négatives** ou des distributions absurdes.

### Protocole de mesure minimal (7 points)

1. Définir exactement la latence mesurée (service, ingestion, aller-retour) et ses bornes.
2. Nommer chaque point de capture (timestamp NIC, entrée noyau, entrée/sortie applicative, réponse).
3. Documenter la charge (débit, profil de rafale, tailles, mélange, pertes, durée des paliers).
4. Documenter les horloges (source, offset, dérive, holdover).
5. Fixer boucle ouverte, fréquence, durée, warm-up et répétitions.
6. Archiver les versions (noyau, pilote, firmware, CPU, Turbo, NUMA, IRQ, switch, MTU).
7. Publier percentiles, histogramme, dépassements, distribution par cœur/queue/flux, et **incertitude**.

> Un même débit moyen injecté selon trois profils (régulier, poissonnien, rafales d'1 ms) donne des p99 très différents. Caractérise les **profils**, pas seulement la moyenne.

---

## 🧠 Exercices mentaux

**1.** Un système a une latence moyenne de 100 µs et un p99 de 10 ms. Un trader dit « mon système est à 100 µs ». A-t-il raison ?

> **Réponse :** Non. Une fois sur cent, l'ordre part avec 10 ms de retard. Le p99 raconte la vraie expérience.

**2.** Un service de 10 µs tourne à 90 % d'utilisation. Quelle est l'attente moyenne (modèle M/M/1) ? Et à 95 % ?

> **Réponse :** À 90 % : 90 µs. À 95 % : 190 µs. Chaque point au-delà de 90 % coûte de plus en plus cher.

**3.** Combien d'échantillons pour un p999 sérieux ? Et pourquoi un p99 sur 100 messages est-il trompeur ?

> **Réponse :** De l'ordre d'un million pour un p999 avec une bonne garantie. Sur 100 messages, un p99 repose sur ~1 point : c'est du bruit.

**4.** Pourquoi un générateur en boucle fermée sous-estime-t-il la queue ?

> **Réponse :** Pendant un gel, il n'envoie rien. Il ne compte donc pas les requêtes qui auraient dû attendre. C'est l'omission coordonnée (coordinated omission). La charge ouverte corrige cela.

**5.** Tu mesures une latence avec une horloge CLOCK_REALTIME pendant un ajustement NTP. Que peux-tu obtenir ?

> **Réponse :** Des latences négatives ! Il faut utiliser une horloge monotone pour les durées, ou un domaine de temps cohérent.

---

## ⚠️ Pièges classiques

- Optimiser le code de 20 µs alors qu'un message attend 2 ms dans un buffer de socket.
- Moyenner des percentiles ou comparer des mesures dont on ignore l'effectif.
- Utiliser une charge en boucle fermée sans s'en rendre compte.
- Additionner des p99 entre étages : on additionne des temps **sur un même message**, pas des percentiles.
- Oublier le warm-up, ou comparer un p99 minute à un p99 horaire.

---

## ✅ Ce que tu sais faire maintenant

- Décomposer une latence de bout en bout et poser un budget par étage avec marge.
- Expliquer la différence entre service et attente, et pourquoi le p99 compte plus que la moyenne.
- Utiliser la loi de Little comme contrôle de cohérence et la théorie des files pour anticiper l'explosion près de 100 %.
- Mesurer honnêtement : charge ouverte, échantillons suffisants, horloges cohérentes, protocole documenté.

> **À retenir :**
> La latence est une distribution et un budget de bout en bout. Sépare temps de service et temps d'attente, surveille la profondeur des files, mesure en charge ouverte avec des timestamps prévus pour corriger l'omission coordonnée, et documente horloges, effectifs et versions avant de comparer quoi que ce soit.

---

[← Chapitre 0](01-preliminaires.md) · [Index](README.md) · [Module 2 →](03-module-2-nic-pcie-irq.md)
