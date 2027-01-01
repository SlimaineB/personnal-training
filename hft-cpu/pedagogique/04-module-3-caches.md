# Module 3 — Caches et localité

> [← Module 2](03-module-2-microarchitecture.md) · [Index](README.md) · [Module 4 →](05-module-4-tlb.md)

**Durée** : 4 h · **Prérequis** : modules 1 et 2 · **TP associé** : TP 2.

> **Avertissement** : les tailles, latences et nombres de voies cités sont des ordres de grandeur. Un cache L1 fait souvent 32 à 64 Kio sur x86, la ligne fait généralement 64 octets sur x86 mais peut être différente sur d'autres architectures. Vérifie ta machine (`lscpu -C`, `getconf LEVEL1_DCACHE_LINESIZE`) avant de conclure.

## L'idée générale : rapprocher les données du calcul

Un cœur moderne exécute une instruction en moins d'une nanoseconde, mais une lecture en mémoire DRAM prend souvent 80 à 130 ns, soit l'équivalent de 250 à 400 cycles à 3 GHz. Autrement dit, chaque accès mémoire peut coûter plus de temps que des centaines d'opérations arithmétiques. Sans intermédiaire, le processeur passerait son temps à attendre.

Le cache est cet intermédiaire : une petite mémoire très rapide placée entre le cœur et la DRAM. On ne peut pas rendre toute la mémoire rapide et bon marché, alors on construit une hiérarchie : de tout petits blocs ultra-rapides près du cœur, des blocs plus gros et plus lents ensuite, puis la DRAM. Ce compromis ne fonctionne que parce que les programmes réutilisent souvent les mêmes données et accèdent souvent à des zones voisines.

C'est ce qu'on appelle la **localité** :

- **Localité temporelle** : une donnée lue a de bonnes chances d'être relue bientôt.
- **Localité spatiale** : quand on lit un octet, on a de bonnes chances de lire bientôt les octets voisins.

Le résultat pratique est contre-intuitif : en performance système, la manière dont les données sont rangées et parcourues pèse souvent plus lourd que le nombre d'opérations de l'algorithme. Deux programmes qui font exactement le même travail algorithmique peuvent s'exécuter à des vitesses très différentes selon qu'ils parcourent un tableau contigu ou une liste de pointeurs dispersés.

![Hiérarchie des caches et unité de transfert](diagrams/hierarchie-caches.svg)

## Pourquoi le cache existe : du principe aux chiffres

### L'intuition

Imagine un cuisinier dans un restaurant. S'il doit descendre à l'entrepôt au sous-sol pour chercher une gousse d'ail, puis y redescendre pour le sel, le service est impossible. Alors on organise les choses :

- sur le plan de travail : les ingrédients qu'il utilise dans la seconde (L1) ;
- dans le réfrigérateur du poste : ceux du service en cours (L2) ;
- dans la chambre froide commune : la réserve du restaurant (L3) ;
- à l'entrepôt : la réserve principale (DRAM).

Le cuisinier ne descend à l'entrepôt que lorsque l'ingrédient manque partout dans les niveaux proches. Plus l'ingrédient est loin, plus l'attente est longue. Et il ne descend jamais chercher une seule gousse : il rapporte une cagette. La cagette, c'est la **ligne de cache** : l'unité de transfert est plus grande que l'octet demandé.

| Niveau | Taille typique par cœur | Latence approximative | Partagé entre |
|---|---|---|---|
| Registres | quelques centaines d'octets | 0 à 1 cycle | thread |
| L1 données / instructions | 32 à 64 Kio | 4 à 6 cycles | cœur physique (SMT) |
| L2 | 0,5 à 2 Mio | 12 à 18 cycles | cœur physique (SMT) |
| L3 / LLC (*Last Level Cache*) | 16 à 128 Mio | 40 à 80 cycles | cœurs du socket ou du CCD |
| DRAM locale | plusieurs Gio | 80 à 130 ns, soit 250 à 400 cycles | nœud NUMA |
| DRAM distante | plusieurs Gio | 130 à 250 ns | autre nœud NUMA |

Les unités varient : 1 Kio vaut 1024 octets, 1 Mio vaut 1024 Kio. Les valeurs exactes dépendent du CPU, de la génération, du BIOS et de la configuration. Retiens surtout l'écart : un accès L1 se compte en cycles, un accès DRAM se compte en centaines de cycles.

### Le mécanisme réel

Quand le cœur exécute `mov rax, [rbx]`, l'unité d'adresse calcule d'abord une adresse effective, puis le TLB (*Translation Lookaside Buffer*) traduit l'adresse virtuelle en adresse physique. Le cache L1 est ensuite consulté. S'il contient la ligne demandée, c'est un **hit** : la donnée arrive en quelques cycles. Sinon, c'est un **miss** : la requête descend vers L2, puis vers L3, puis vers le contrôleur mémoire qui lit la DRAM. La ligne remonte ensuite les niveaux et est installée dans ceux qui en ont besoin.

Pendant un miss L1, le cœur ne charge pas toute la ligne dans L1 sans rien faire d'autre. La requête est enregistrée dans un **MSHR** (*Miss Status Holding Register*). D'autres chargements indépendants peuvent continuer pendant que la ligne manquante est cherchée. C'est le **parallélisme mémoire** : plusieurs attentes se superposent.

Cette précision est capitale pour comprendre les performances réelles :

- Un accès **dépendant** ne peut pas être demandé avant le retour du précédent. Les miss s'additionnent en série.
- Plusieurs accès **indépendants** peuvent se recouvrir, à condition que les MSHR et les ports mémoire ne saturent pas.

### Exemple chiffré : tableau contigu contre liste chaînée

Prenons 20 `uint64_t`, soit 160 octets utiles.

**Version tableau contigu** : 160 octets tiennent dans 3 lignes de 64 octets. Après le premier chargement, les éléments suivants sont dans les mêmes lignes ou dans des lignes que le préfetcheur matériel a déjà commencé à charger. Le coût initial de la DRAM existe, mais il est partagé et recouvert par le défilement séquentiel.

**Version liste chaînée dispersée** : chaque nœud contient l'adresse du suivant. Pour connaître l'adresse du nœud 2, il faut d'abord avoir chargé le nœud 1. Imaginons que 15 nœuds manquent le cache et coûtent 100 ns chacun, et que 5 touchent la LLC à 25 ns. Le temps est alors :

`15 × 100 ns + 5 × 25 ns = 1 500 ns + 125 ns = 1 625 ns`

Soit environ 1,6 µs, ou encore environ 4 875 cycles à 3 GHz, pour lire seulement 160 octets utiles. Le débit utile apparent est d'environ 160 octets / 1,625 µs, soit moins de 100 Mo/s, alors que la DRAM peut fournir plusieurs Gio/s en rafale. Le problème n'est pas le débit brut : c'est la chaîne de dépendances.

### Ce que cela change pour ton code

Trois conséquences pratiques :

1. **La disposition compte.** Regrouper les données utiles ensemble et les parcourir séquentiellement évite des centaines de cycles perdus par élément.
2. **Les pointeurs coûtent souvent plus cher qu'ils n'en ont l'air.** Chaque déréférencement ajoute un accès dépendant et souvent imprévisible.
3. **Un miss n'a pas un coût fixe.** Un miss L2, un miss LLC, un accès DRAM locale ou distante, un transfert depuis un autre cœur n'ont pas la même facture. Un miss peut aussi être recouvert par le parallélisme mémoire.

### Les pièges dès maintenant

- Croire que « L1 coûte 1 ns » : on parle plutôt de quelques cycles, et un cycle dépend de la fréquence.
- Croire qu'un cache miss est toujours un désastre : hors du chemin critique, c'est souvent tolérable.
- Croire que le compilateur suffira : il peut vectoriser ou réordonner, mais il ne peut pas deviner ton motif d'accès métier.

## Comment le cache retrouve une donnée : ligne, ensemble, voie et tag

### L'intuition

Un cache ne peut pas comparer l'adresse demandée à toutes les lignes qu'il contient : ce serait trop lent. Il utilise donc un rangement intermédiaire, comme une armoire avec des rangées numérotées. Une adresse détermine d'abord une **rangée** (l'ensemble), puis on vérifie seulement les quelques case de cette rangée (les voies) pour voir si l'une contient la bonne adresse.

Une ligne de 64 octets contient 64 octets consécutifs. Une adresse de 32 bits se décompose alors en trois parties :

- les 6 bits de poids faible donnent l'**offset** dans la ligne (0 à 63) ;
- les bits suivants donnent l'**index d'ensemble** ;
- les bits restants forment le **tag**, conservé avec la ligne pour vérifier qu'elle correspond bien à l'adresse.

Un cache à `N` voies contient `N` lignes par ensemble. C'est un cache **associatif par ensembles** (*N-way set associative*). Plus `N` est grand, moins les conflits sont fréquents, mais plus la vérification des tags coûte de logique et d'énergie. Un cache à 1 voie est dit à correspondance directe ; un cache entièrement associatif n'a qu'un seul ensemble, mais il est trop coûteux pour un L1.

### Calcul concret

Soit un cache de 48 Kio, 12 voies, 64 octets par ligne :

- nombre total de lignes : `48 × 1024 / 64 = 768` lignes ;
- nombre d'ensembles : `768 / 12 = 64` ensembles ;
- l'index d'ensemble prend `log2(64) = 6` bits ;
- l'offset prend `log2(64) = 6` bits.

Prenons deux adresses physiques, exprimées en octets :

- `A = 0x00004000`, soit 16 384 en décimal ;
- `B = 0x00010000`, soit 65 536 en décimal.

Pour `A` : offset = `16 384 mod 64 = 0` ; numéro de ligne = `16 384 / 64 = 256` ; ensemble = `256 mod 64 = 0` ; tag = `256 / 64 = 4`.

Pour `B` : offset = `0` ; numéro de ligne = `65 536 / 64 = 1 024` ; ensemble = `1 024 mod 64 = 0` ; tag = `1 024 / 64 = 16`.

Les deux adresses visent le même ensemble, mais avec des tags différents. Avec 12 voies, deux adresses peuvent cohabiter sans problème. Le conflit réel apparaît quand plus de 12 lignes concurrentes visent le même ensemble. Par exemple, les 13 adresses `0x4000 + k × 0xC000` pour `k = 0..12` visent toutes l'ensemble 0, car `0xC000` vaut 48 Kio. Même si tous les autres ensembles sont vides, l'une des 13 lignes doit être évincée.

C'est un **conflit d'ensemble** (*conflict miss*) : le cache n'est pas plein, mais un ensemble précis est saturé. Une boucle qui parcourt un tableau avec un pas de 48 Kio, 64 Kio ou 1 Mio peut créer ce phénomène. Changer l'ordre de parcours, décaler un buffer ou ajouter un petit décalage peut suffire à faire disparaître le conflit.

### Le mécanisme complet d'une recherche

1. Le CPU calcule l'adresse physique (après traduction TLB si nécessaire).
2. Il extrait l'offset, l'ensemble et le tag.
3. Il lit en parallèle le tag et l'état de toutes les voies de l'ensemble.
4. Si un tag correspond et que la ligne est valide, c'est un hit. L'offset sélectionne les octets utiles.
5. Sinon, c'est un miss : la ligne est demandée au niveau inférieur, puis installée dans une voie libre ou à la place d'une ligne évincée selon la politique de remplacement (LRU, pseudo-LRU, etc.).

### Conséquences et pièges

Un cache n'est pas une boîte de taille `N` où n'importe quelle donnée peut aller n'importe où : l'associativité et la répartition par ensembles créent des conflits spatiaux. Un tableau de 40 Kio peut déjà produire des conflits dans un cache de 48 Kio si ses accès se concentrent sur un même ensemble. Les tailles et les lignes varient selon l'architecture ; les pas critiques dépendent donc de la machine.

## Que se passe-t-il quand le CPU lit ? Le chemin pas à pas

### L'intuition

Une requête mémoire est comme une commande passée à une chaîne de fournisseurs : d'abord le placard local, puis la réserve de l'étage, puis l'entrepôt régional, puis le fournisseur. Plus la commande descend, plus elle attend. Mais plusieurs commandes indépendantes peuvent être en cours en même temps ; une commande dépendante d'une autre doit attendre son arrivée.

### Le déroulement réel

Soit l'instruction `mov rax, [rbx]` où `rbx` contient l'adresse d'un élément de tableau :

1. **Traduction** : l'unité d'adresse calcule l'adresse effective ; le TLB traduit le virtuel vers le physique. Si la traduction manque, un parcours des tables de pages s'ajoute avant tout accès au cache.
2. **L1 données** : le cache est consulté. S'il contient la ligne, c'est un hit de quelques cycles. La ligne est locale et aucune communication externe n'est nécessaire.
3. **Miss L1** : la requête est confiée à un MSHR. Le L2 du cœur est consulté. Si la ligne y est, elle remonte en L1 et l'attente s'arrête là. Les autres chargements indépendants peuvent continuer.
4. **Miss L2** : la requête descend vers la LLC. Une autre tranche du socket ou un autre CCD peut être consulté. Si un autre cœur détient la ligne dans un état modifié, le protocole de cohérence la transfère directement : le transfert cache-à-cache peut être plus rapide qu'un accès DRAM, mais il dépend de la distance entre les cœurs.
5. **Miss LLC** : le contrôleur mémoire lit la ligne en DRAM. Une ligne locale coûte typiquement 80 à 130 ns ; une ligne distante sur un autre nœud NUMA coûte davantage. La ligne remonte ensuite les niveaux traversés. Si une ligne sale a été évincée, elle est écrite en retour vers la mémoire ou le cache inférieur.
6. **Reprise** : la donnée arrive, la micro-opération se termine et l'instruction se retire. L'ordre exact et les latences varient selon le CPU et le chemin de cohérence.

### Ce que le matériel ne peut pas masquer

Deux charges indépendantes peuvent avancer ensemble. Une chaîne de pointeurs dépendants, non : l'adresse suivante dépend de la donnée précédente. C'est pour cela qu'une liste chaînée de 20 nœuds dispersés peut coûter 20 × 100 ns alors qu'un tableau contigu de même taille tient dans 3 lignes.

Le nombre de MSHR limite aussi le nombre de requêtes en vol. Si une boucle génère plus de misses que de MSHR disponibles, certaines demandes attendent, même si elles sont indépendantes. Le préfetcheur aide sur les motifs réguliers, mais il ne devine pas les graphes de pointeurs arbitraires.

### Conséquences pour la conception

Quand tu évalues une structure de données, ne compte pas seulement « combien d'éléments je lis ». Compte aussi :

- combien de lignes de cache sont touchées par événement ;
- combien de ces accès sont dépendants les uns des autres ;
- quelle taille de travail tient dans L1, L2, LLC ;
- si le motif est séquentiel, régulier ou aléatoire.

Un tableau de 20 éléments contigus et une liste de 20 éléments dispersés ont le même nombre d'éléments, mais pas le même nombre de lignes ni le même graphe de dépendances.

## Localité, structures : AoS, SoA, chaud et froid

### L'intuition

Ranger des objets pour un accès rapide ne se résume pas à les mettre « dans un tableau ». Il faut choisir ce qu'on regroupe dans une même boîte.

Imagine deux façons de classer des dossiers clients :

- **AoS** (*Array of Structures*, tableau de structures) : un dossier complet par client, avec nom, adresse, téléphone, historique et notes.
- **SoA** (*Structure of Arrays*, structure de tableaux) : un tiroir pour les noms, un tiroir pour les adresses, un tiroir pour les téléphones.

Si tu dois faire une campagne de courrier qui n'utilise que les adresses, la séparation SoA évite de manipuler des milliers de fiches inutiles. Si tu dois traiter un dossier client au complet, le dossier complet AoS évite d'aller chercher dans trois tiroirs différents.

### Mécanisme et calcul sur un carnet d'ordres

Prenons 100 000 niveaux de prix. Chaque entrée contient un prix `int64_t` (8 octets), une quantité `uint32_t` (4), un nombre d'ordres `uint16_t` (2), un côté et des flags (2), un horodatage 64 bits (8) et un pointeur vers l'historique (8). Le total aligné fait 32 octets par entrée.

En AoS, le tableau occupe `100 000 × 32 = 3 200 000` octets, soit 3,2 Mo. Si un calcul ne lit que les prix, il charge tout de même 32 octets par entrée, donc 4 fois plus de lignes qu'utile. En SoA, le tableau des seuls prix occupe `100 000 × 8 = 800 000` octets. Sur un cœur dont le L2 fait 1 Mio, le SoA des prix peut tenir presque entièrement dans le L2, tandis que l'AoS de 3,2 Mo déborde vers la LLC. Le gain ne vient pas seulement du nombre d'octets : il vient du niveau de cache qui contient le tableau.

En revanche, si la stratégie lit toujours prix, quantité, côté et nombre d'ordres ensemble pour chaque niveau, un AoS compact de 16 octets (sans pointeur d'historique, sans horodatage) place exactement les champs utiles dans la même ligne et évite deux flux séparés. Le bon choix dépend du **motif d'accès**, pas d'une mode.

### Séparer le chaud du froid et éviter les pointeurs

Dans un nœud d'ordre, les champs utilisés à chaque événement sont chauds ; les champs d'audit, d'historique ou de journalisation sont froids. Déplacer les champs froids dans une structure annexe évite qu'ils occupent la ligne de cache du chemin critique et qu'ils fassent grandir chaque enregistrement.

Chaque pointeur ajoute aussi une nouvelle adresse à charger, souvent dans une autre ligne et sans relation de voisinage avec le reste. Un tableau contigu indexé par un entier compact, ou un pool d'objets avec des indices, remplace un pointeur par un accès à la même région mémoire. L'insertion peut être un peu plus coûteuse, mais la lecture est plus prévisible et le préfetcheur peut suivre le flux.

### Comment choisir sans se tromper

Commence par écrire le hot path le plus lisible possible. Ensuite, pour chaque événement, liste les champs réellement lus et calcule combien d'octets utiles par ligne de 64 octets sont utilisés. Si un seul champ est lu sur de grandes séries, essaie le SoA. Si plusieurs champs chauds sont lus ensemble, un AoS compact sans champs froids est souvent meilleur. Vérifie `sizeof` : un enregistrement de 48 ou 72 octets traverse deux lignes et ajoute un accès par objet. Puis mesure avec la taille de travail réelle, car un tableau qui tient déjà dans L2 masque les bénéfices d'une réorganisation.

### Les pièges

- « SoA est toujours plus rapide » : faux si le motif lit plusieurs champs ensemble et que l'AoS compact tient dans une ligne.
- « Un pointeur, c'est juste 8 octets » : c'est aussi un accès dépendant et souvent un accès à une autre page.
- « Aligner sur 64 octets règle tout » : l'alignement ne change ni la capacité du cache ni les conflits d'ensemble.

## Plusieurs cœurs : cohérence, false sharing et true sharing

### L'idée

Chaque cœur possède ses propres caches L1 et L2. Si deux cœurs modifient la même variable, ils ne peuvent pas travailler chacun sur leur copie sans se contredire. Le matériel maintient donc l'illusion d'une mémoire unique grâce à un protocole de **cohérence de cache**. Le principe de base : avant d'écrire dans une ligne, un cœur doit en obtenir la propriété exclusive ; les autres caches doivent invalider leur copie.

### L'analogie du tableau partagé

Imagine deux collègues qui remplissent un tableau blanc. Pour écrire dans un coin, chacun doit posséder la feuille entière, pas seulement son coin. Si l'un écrit dans un coin et l'autre dans un autre coin de la même feuille, ils passent leur temps à se réclamer la feuille. S'ils avaient chacun leur feuille, ils écriraient en parallèle sans se déranger.

Le cache travaille par lignes de 64 octets : deux variables différentes situées dans la même ligne sont comme deux coins de la même feuille. Le matériel ne sait pas que ce sont deux variables indépendantes ; il voit une seule ligne à déplacer.

### Le protocole MESI en pratique

Les protocoles courants (MESI, MOESI, MESIF selon les architectures) font passer chaque ligne par quelques états :

| État | Signification |
|---|---|
| **M** (*Modified*) | ligne modifiée dans ce cache uniquement ; la DRAM peut être périmée |
| **E** (*Exclusive*) | ligne propre, présente uniquement dans ce cache |
| **S** (*Shared*) | ligne propre, présente dans plusieurs caches |
| **I** (*Invalid*) | ligne absente ou invalide dans ce cache |
| **O** (*Owned*, variante MOESI) | ligne modifiée et partagée ; le propriétaire fournit la donnée aux autres |

Les noms et les variantes diffèrent selon Intel, AMD et les autres implémentations, mais le mécanisme essentiel reste le même. Suivons une variable `x` lue puis écrite par le cœur A, puis par le cœur B :

1. A lit `x` : la ligne n'est pas dans son cache. Elle est chargée depuis la LLC ou la DRAM et installée en **E** ou **S** selon qu'un autre cache la détient déjà.
2. A écrit `x` : si la ligne est en **S**, A doit envoyer une demande d'exclusivité (**RFO**, *Read For Ownership*) pour invalider les copies des autres cœurs. Si elle est déjà en **E**, A passe directement en **M** sans trafic externe.
3. B lit `x` : B demande la ligne. Le contrôleur de cohérence la trouve chez A en état **M**. A fournit la donnée et passe en **S** (ou en **O** selon le protocole), B l'installe en **S**. La donnée n'a pas besoin d'aller jusqu'à la DRAM : c'est un transfert cache-à-cache.
4. B écrit `x` : B doit obtenir l'exclusivité. Il envoie une RFO, A invalide sa copie, B passe en **M** et écrit.
5. Éviction : si une ligne **M** quitte tous les caches, elle est écrite vers la mémoire ou le cache inférieur. Une ligne **S** ou **E** propre peut être abandonnée sans écriture.

### False sharing ou true sharing : deux problèmes différents

Le **true sharing** est un partage réel : plusieurs threads utilisent la même donnée, par exemple un compteur global ou un carnet partagé. Le coût est intrinsèque au partage ; on le réduit par découpage (*sharding*), par des compteurs par cœur agrégés plus tard, ou par passage de messages.

Le **false sharing** est un partage accidentel : deux threads écrivent des variables différentes situées dans la même ligne de cache. Chaque écriture invalide la ligne chez l'autre, alors qu'aucune donnée logique n'est partagée. C'est un problème de disposition mémoire, pas de synchronisation.

Voici le scénario typique. Le cœur 0 possède la ligne en **M** et incrémente son compteur. Le cœur 1 veut incrémenter le sien, situé dans la même ligne : il envoie une RFO, le cœur 0 rétrograde et fournit la ligne, puis le cœur 1 incrémente. Le cœur 0 reprend ensuite la ligne, et ainsi de suite. Si un aller-retour de propriété coûte environ 60 cycles et que deux cœurs incrémentent en alternance 1 million de fois au total, on peut dépenser environ 60 millions de cycles, soit à peu près 20 ms à 3 GHz. Avec deux compteurs sur des lignes distinctes, chaque incrément reste local et le coût par opération retombe à quelques cycles ; le total est ensuite agrégé.

Ce chiffre est une illustration : le coût réel dépend du socket, du nombre de sauts, de l'architecture et de l'ordonnancement. Mais l'ordre de grandeur explique pourquoi le false sharing peut dominer un benchmark.

### Le code correct

```cpp
// Mauvais : a et b sont probablement dans la même ligne de 64 octets
struct BadCounters {
    std::atomic<uint64_t> a{0};
    std::atomic<uint64_t> b{0};
};

// Bon : chaque compteur occupe sa propre ligne
struct alignas(64) PaddedCounter {
    std::atomic<uint64_t> value{0};
};

struct GoodCounters {
    PaddedCounter a;
    PaddedCounter b;
};

static_assert(sizeof(GoodCounters) % 64 == 0);
```

`std::atomic` garantit l'atomicité des opérations, pas l'isolation des lignes de cache. `std::memory_order_relaxed` suffit pour un compteur dont seul le total final importe, mais il ne supprime pas le ping-pong de cohérence. En C++17, `std::hardware_destructive_interference_size` peut fournir une taille recommandée si l'implémentation la définit ; `alignas(64)` reste explicite et courant sur x86. Vérifie toujours les adresses réelles et la taille des structures, surtout si tu compiles pour une autre architecture.

### Les pièges du partage

- **Mettre du padding partout** : cela gonfle l'empreinte mémoire et dégrade la localité et la pression sur le TLB. Le padding se justifie pour les variables écrites fréquemment par des cœurs différents.
- **Croire qu'une lecture partagée coûte cher** : plusieurs cœurs peuvent lire la même ligne en état **S** sans invalidation tant que personne n'écrit.
- **Tester sans vrai parallélisme** : si les threads ne travaillent pas en même temps, ou tournent sur le même cœur physique, le false sharing n'apparaît pas. Vérifie l'affinité et évite les frères SMT dans un test de partage entre cœurs physiques.
- **Oublier le coût NUMA** : une RFO vers un autre socket traverse une interconnexion plus lente qu'une RFO intra-socket. Le même code peut donc avoir un coût différent selon le placement des threads et des pages.

![Cohérence entre caches et états MESI](diagrams/coherence-caches.svg)

## Anticiper et contourner : prefetch et écritures non temporelles

### Prefetch : commander à l'avance

Le **préfetcheur matériel** observe les motifs d'accès. S'il détecte un flux séquentiel ou un pas régulier, il charge les lignes suivantes avant qu'elles soient demandées. C'est pour cela qu'un balayage contigu est si efficace : le matériel transforme une série de misses en un flux continu.

Pour les motifs irréguliers, on peut utiliser un **prefetch logiciel** :

```cpp
for (size_t i = 0; i < n; ++i) {
    if (i + 8 < n) __builtin_prefetch(&items[i + 8], 0, 1);
    process(items[i]);
}
```

Le paramètre `0` indique une lecture, `1` une écriture, et le dernier paramètre est un indice de localité. La distance se choisit avec une hypothèse simple : si un accès DRAM coûte 300 cycles et que le corps de la boucle prend 20 cycles par élément, il faut environ `300 / 20 = 15` itérations d'avance pour que la ligne soit arrivée à temps. Trop tôt, la ligne peut être évincée avant usage ou occuper un MSHR inutilement ; trop tard, elle n'a rien masqué. L'idéal dépend de la fréquence, de la latence réelle et des préfetcheurs matériels déjà actifs.

Dans une liste chaînée, l'adresse du nœud suivant dépend du chargement du nœud courant. Un `prefetch(node->next)` ne peut donc partir qu'après avoir déjà chargé `node`, et ne masque pas la dépendance. La bonne réponse est souvent structurelle : transformer la liste en tableau contigu, ou dérouler le parcours par blocs en chargeant plusieurs adresses en parallèle quand le graphe le permet.

### Écritures non temporelles : contourner le cache pour les gros flux

Pour écrire de gros volumes qui ne seront pas relus de sitôt, comme des journaux, des snapshots ou des buffers d'export, on peut utiliser des **stores non temporels** (`movntdq`, `_mm_stream_si128`, `_mm256_stream_si256` selon l'instruction et l'alignement). L'idée est d'éviter de polluer L1, L2 et L3 avec des données qui n'ont pas de réutilisation proche, et d'éviter une RFO par ligne.

En contrepartie, il faut respecter l'alignement demandé par l'instruction (souvent 16 ou 32 octets selon le type de store), écrire par blocs cohérents et émettre une barrière `sfence` avant de considérer les écritures comme visibles. Si la donnée est relue peu après, le store non temporel force un aller-retour mémoire et coûte plus cher qu'un store ordinaire. `CLFLUSH` et `CLWB` servent à vider explicitement une ligne pour la persistance ou l'isolation, mais leur coût les exclut du hot path ordinaire.

## Mesurer les caches plutôt que croire

Les compteurs de performance répondent à des questions précises, à condition de lire des ratios et de comparer ce qui est comparable. Voici une commande de base :

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses,\
LLC-loads,LLC-load-misses,dTLB-load-misses \
taskset -c 4 ./bench

perf c2c record -F 1000 -- taskset -c 4,6 ./bench
perf c2c report --stdio
```

Les noms d'événements changent selon le CPU. Vérifie avec `perf list | grep -i cache` et remplace les événements génériques par des événements natifs quand tu veux une mesure fiable. `cache-references` et `cache-misses` ne désignent pas forcément le même niveau sur toutes les machines.

### Lire un `perf stat` en ratios

Exemple de sortie :

```text
2 000 000 000      cycles
4 000 000 000      instructions
1 000 000 000      L1-dcache-loads
  500 000 000      L1-dcache-load-misses
   50 000 000      LLC-loads
   10 000 000      LLC-load-misses
  700 000 000      dTLB-load-misses
```

Ici, le rapport instructions/cycles vaut 2 : environ deux instructions par cycle. Le taux de miss L1 est de `500 M / 1 000 M = 50 %`. Mais la question utile est : où vont ces misses ? Les 50 M de requêtes LLC montrent que seuls 10 % des misses L1 atteignent la LLC ; parmi ces requêtes, 10 M manquent la LLC, soit 20 % des requêtes LLC et 2 % des misses L1. Beaucoup de misses L1 mais peu de misses LLC signifient souvent que les données tiennent dans la LLC : le coût est de l'ordre de 40 à 80 cycles, pas de 300 cycles. Une réorganisation pour améliorer la localité L2 peut alors suffire.

Le compteur `dTLB-load-misses` ajoute une dimension : un accès aléatoire peut manquer le cache et la traduction de page en même temps. Le module 4 traite ce point en détail. Enfin, croise toujours les compteurs avec la latence observée, en particulier la latence p99 sur le chemin critique : un miss hors du chemin critique n'a pas le même poids qu'un miss dans la boucle de décision.

`perf c2c` sert au partage entre cœurs : il échantillonne les accès et compte les **HITM** (*Hit Modified*), c'est-à-dire des lignes modifiées chez un cœur puis demandées par un autre. Un rapport vide ne prouve rien : l'événement peut ne pas être supporté, l'échantillonnage peut être trop faible, ou les threads peuvent ne pas s'exécuter réellement en parallèle. Vérifie aussi que tu lances le test sur des cœurs physiques distincts et que `perf_event_paranoid` autorise la mesure.

### Les pièges de la mesure

- Un benchmark qui parcourt 4 Mio en boucle dans un cache chaud flatte beaucoup le code ; mesure avec la taille et le motif réels.
- Un run unique est fragile : alterne A/B sur la même machine, avec la même affinité et si possible la même fréquence.
- Un miss recouvert par le parallélisme mémoire coûte moins qu'un miss dépendant ; le taux de miss seul ne dit pas tout.
- Un résultat inattendu peut venir du compilateur qui a supprimé une boucle, vectorisé un parcours ou aligné différemment une structure. Regarde l'assembleur ou utilise une barrière de compilation quand la mesure porte sur une opération précise.

## Mettre en pratique : TP 2 en quatre gestes

Le TP complet est dans le module 3 du cours par chapitre et dans le cours complet. Voici la démarche à garder en tête :

1. **Reproduire le false sharing** : deux threads incrémentent deux compteurs atomiques dans la même ligne, sur deux cœurs physiques distincts. Observe le temps total, sa variance et les HITM avec `perf c2c`.
2. **Corriger et comparer** : place chaque compteur sur une ligne distincte avec `alignas(64)`, vérifie `sizeof` et les adresses, puis recommence avec le même nombre d'itérations et la même affinité.
3. **Faire apparaître les paliers de cache** : parcours un tableau de 64, 4 096, 65 536 puis 4 000 000 d'éléments de 8 octets. Touche le tableau avant de mesurer, sinon tu mesures des défauts de page.
4. **Confronter séquentiel et aléatoire** : compare un parcours séquentiel et un parcours aléatoire sur un tableau de 64 Mio, puis tente un prefetch logiciel sur l'indice suivant. Le préfetcheur matériel suit les flux réguliers ; il ne devine pas les chaînes dépendantes.

Le critère de réussite n'est pas seulement un chiffre plus petit. C'est ta capacité à expliquer quel mécanisme a produit l'écart, pourquoi le padding aide ici mais pas ailleurs, et pourquoi le préfetcheur aide sur un flux séquentiel mais pas sur une chaîne de pointeurs.

## Les pièges du module, en une page

| Piège | Ce qu'il faut comprendre |
|---|---|
| « 48 Kio de cache, donc 48 Kio de données sans conflit » | les ensembles et l'alignement créent des conflits bien avant que le cache soit plein |
| « `std::atomic` protège du false sharing » | l'atomicité ne change pas l'isolation des lignes de cache |
| « Il faut aligner et padder partout » | seulement lorsque l'écriture concurrente partage une ligne ; sinon le coût en mémoire et en localité dépasse le gain |
| « Un miss cache coûte toujours 100 ns » | un miss L2, L3, DRAM locale, DRAM distante ou transfert cache-à-cache ont des coûts très différents |
| « Le prefetch accélère tous les accès » | il est inutile sur un flux déjà géré par le matériel et inefficace sur une dépendance de pointeurs |
| « SoA est toujours supérieur » | si le motif lit tous les champs chauds ensemble, un AoS compact sans champs froids peut gagner |
| « Mon benchmark sur 4 Mio représente la production » | la taille et le motif réels changent complètement le régime de cache |

## 🧠 Vérifie ta compréhension

**1.** Deux variables `a` et `b` sont déclarées l'une après l'autre. Deux threads écrivent chacun dans une seule d'entre elles, sans verrou. Pourquoi les performances peuvent-elles s'effondrer, et comment le vérifier ?

<details><summary>Voir la réponse</summary>

Les deux variables sont probablement dans la même ligne de 64 octets. Le protocole de cohérence travaille à la ligne : chaque écriture de l'un invalide la copie de l'autre, qui doit reprendre la ligne en exclusivité (RFO). C'est du false sharing. On le détecte avec un microbenchmark à deux threads sur des cœurs physiques distincts, `perf stat` et surtout `perf c2c` (compteur HITM). On le corrige en séparant les variables sur des lignes différentes (`alignas(64)`, padding ou tableau par thread), puis en vérifiant les adresses et `sizeof`.

</details>

**2.** Un cache fait 48 Kio, 12 voies, 64 octets par ligne. Combien a-t-il d'ensembles ? Deux adresses distantes de 48 Kio peuvent-elles se disputer le même ensemble, et faut-il forcément les padding ?

<details><summary>Voir la réponse</summary>

`48 × 1024 / 64 = 768` lignes, donc `768 / 12 = 64` ensembles. Deux adresses séparées de 48 Kio ont le même index d'ensemble mais des tags différents : avec 12 voies, elles peuvent cohabiter si l'ensemble n'est pas saturé. Le conflit devient inévitable quand plus de 12 lignes concurrentes visent ce même ensemble, par exemple une boucle qui parcourt 13 adresses de pas 48 Kio. Un padding peut décaler les adresses et supprimer le conflit, mais il faut le mesurer et vérifier qu'il ne dégrade pas la localité globale.

</details>

## À retenir

Le cache existe parce que la DRAM est environ cent fois plus lente que le L1 : tout l'enjeu est de faire tenir les données utiles dans les niveaux proches et de les y amener à l'avance. Une ligne fait souvent 64 octets, et cette granularité explique à la fois la localité spatiale, les conflits d'ensembles et le false sharing. Un accès dépendant paie toute la latence ; des accès indépendants peuvent se recouvrir grâce aux MSHR et au parallélisme mémoire. La disposition des structures (AoS ou SoA, champs chauds ou froids, indices plutôt que pointeurs) pèse souvent plus que l'algorithme, et quand plusieurs cœurs écrivent dans une même ligne, le protocole de cohérence transforme un accès local en transaction coûteuse. Enfin, rien ne remplace la mesure : `perf stat` donne les ratios, `perf c2c` révèle les HITM, et la latence réelle sur le hot path arbitre.
