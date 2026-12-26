# Module 7 — Fréquence, énergie, BIOS et politiques CPU

> **Objectifs**
>
> - Comprendre P-states, C-states, turbo, avenants de fréquence et leur impact sur la latence et l'incertitude.
> - Choisir un governor et des réglages de fréquence adaptés à un serveur HFT, avec les bons outils.
> - Lire et régler les politiques BIOS/UEFI : C-states, turbo, SMT, VT-d/IOMMU, SR-IOV, NPS/SNC, profil énergétique.
> - Comprendre les mitigations CPU (Spectre/Meltdown, etc.) et leur coût sur les changements de contexte, appels système et transitions.
> - Mesurer le throttling thermique, la fréquence effective et la stabilité avec `turbostat`, `cpupower`, `perf`.
> - Intégrer ces réglages dans une politique reproductible et sécurisée.

**Durée** : 3 h · **Prérequis** : Modules 2 et 6.

## 7.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module réutilise la relation entre cycles, fréquence et temps (chapitre **Préliminaires**, P.1), les notions de SMT, de topologie et de mitigations (Module 2), et l'ordonnancement (Module 6). Voici les termes de fréquence et d'énergie employés ensuite.

| Terme | Définition simple |
|---|---|
| **P-state** | couple fréquence/tension d'un cœur ; P0 est le plus rapide, les P-states plus élevés sont plus lents et économes. |
| **DVFS** (*Dynamic Voltage and Frequency Scaling*) | ajustement dynamique de la tension et de la fréquence ; une fréquence plus haute exige une tension plus haute. |
| **PLL** (*Phase-Locked Loop*) | circuit qui verrouille l'horloge sur la fréquence demandée ; sa stabilisation prend un temps non nul après un changement. |
| **Turbo / Precision Boost** | fréquence au-delà de la fréquence de base, autorisée selon le nombre de cœurs actifs, la puissance et la température. |
| **C-state** | état de veille d'un cœur ou du paquet : C0 actif, C1 halt léger, C2/C3/C6 plus profonds (réveil plus lent). |
| **Latence de sortie de C-state** | temps nécessaire pour revenir à C0 et traiter une interruption ; dépend de la profondeur et du CPU. |
| **Busy-poll** | le thread reste actif au lieu de dormir : le cœur reste en C0/C1, le réveil est immédiat mais le CPU est consommé à 100 %. |
| **Uncore** | partie du CPU hors cœurs : anneau/interconnexion, LLC, contrôleur mémoire ; sa fréquence se règle parfois séparément. |
| **Governor `cpufreq`** | politique logicielle qui choisit le P-state (`performance`, `powersave`, `schedutil`, `ondemand`…). |
| **`intel_pstate` / `amd-pstate`** | pilotes de fréquence ; en mode actif, le matériel (HWP) choisit la fréquence, en mode passif un governor logiciel la demande. |
| **HWP / EPP** | *Hardware P-States* (Speed Shift) : transitions gérées par le matériel ; *Energy Performance Preference* : curseur performance/énergie (`performance`, `balance_performance`, `balance_power`, `power`). |
| **PL1 / PL2 / PPT / TDC / EDC** | limites de puissance : PL1 soutenue, PL2 en rafale côté Intel ; PPT/TDC/EDC côté AMD (puissance, courant, courant électrique). |
| **Throttling** | réduction automatique de fréquence par le matériel/firmware quand une limite thermique, de puissance ou de courant est atteinte. |
| **`APERF` / `MPERF`** | compteurs matériels des cycles réels / des cycles de référence ; leur rapport donne la fréquence effective utilisée par `turbostat`. |
| **`TSC` / `TSC_MHz`** | compteur d'horodatage invariant du processeur ; sa fréquence nominale sert de référence à `perf` et `turbostat`. |
| **`Bzy_MHz` / `Avg_MHz` / `Busy%`** | fréquence pendant les cycles actifs / fréquence moyenne sur l'intervalle (inactivité incluse) / part du temps où le cœur n'est pas idle. |
| **ASPM** | gestion d'énergie des liens PCIe : le lien se met en veille et paie un réveil au premier transfert. |
| **IOMMU / VT-d** | unité de traduction DMA pour les périphériques ; `iommu=pt` utilise une traduction d'identité pour les périphériques assignés. |
| **SR-IOV** | découpage d'un périphérique PCIe en fonctions virtuelles pour plusieurs invités/flux. |
| **NPS / SNC** | découpage NUMA au niveau BIOS (AMD NUMA Per Socket / Intel Sub-NUMA Clustering). |
| **SMI** | *System Management Interrupt* : interruption du firmware (gestion, thermique, BMC) invisible du noyau, qui gèle tous les cœurs. |
| **Mitigation / KPTI / IBRS / retpoline** | correctifs matériels, microcode ou noyau contre les attaques par canal auxiliaire (Spectre, Meltdown, etc.) ; ils ajoutent un coût aux transitions et aux branches indirectes. |
| **Microcode** | firmware interne du CPU, chargé par le BIOS ou le noyau ; il peut corriger des failles et modifier les performances. |
| **P-core / E-core** | cœurs performance / efficacité des CPU hybrides : performances, fréquences et latences différentes. |

**Pourquoi ce module compte.** Le temps d'un programme est `cycles / fréquence` : si la fréquence baisse de 3,6 GHz à 2,4 GHz, **tous** les cycles du chemin critique coûtent 50 % plus cher, même si le code n'a pas changé. Un C-state profond ajoute une latence de réveil au premier événement après une période de calme ; une limite de puissance fait throttler après quelques minutes de charge ; une option BIOS (ASPM, IOMMU, SMI) peut créer des pics que le code ne peut pas voir. En HFT, la stabilité de la fréquence et l'absence de transitions imprévisibles valent souvent mieux qu'un turbo maximal qui varie avec la charge. Ce module explique comment ces mécanismes fonctionnent, comment les mesurer et quels compromis sont acceptables.

Un processeur ne tourne pas à une fréquence fixe. Il ajuste sa fréquence et sa tension par paliers (**P-states**) selon la charge, la température et les limites de puissance ; il peut aussi entrer dans des états de veille profonds (**C-states**) quand il est inactif. Un réveil depuis un C-state profond coûte du temps, et un turbo agressif peut augmenter le débit moyen tout en créant de la variabilité : en HFT, une fréquence stable est souvent préférable à une fréquence maximale qui oscille.

La **fréquence uncore** (anneau, contrôleur mémoire, LLC) peut être réglée séparément des cœurs. Si elle baisse, la latence de la LLC et de la DRAM augmente même si les cœurs restent rapides : un benchmark qui ne regarde que la fréquence CPU peut manquer le goulot. Sur les CPU hybrides (P-cores/E-cores), les cœurs n'ont ni les mêmes performances ni les mêmes latences ; il faut vérifier que le thread critique ne migre pas vers un E-core.

Le **BIOS/UEFI**, le microcode et les paramètres noyau déterminent une partie du comportement que Linux ne peut pas corriger : turbo, C-states, SMT, ASPM, NMI watchdog, SMM/management, IOMMU, alimentation mémoire. Chaque réglage a un compromis entre latence, jitter, énergie, sécurité et stabilité. Le module propose de raisonner en **profil de machine** : définir la charge, mesurer avant/après, documenter la décision et vérifier qu'une mise à jour de BIOS ou de microcode n'a pas modifié la baseline. La fréquence n'est qu'un paramètre parmi d'autres dans la recherche de déterminisme.

## 7.1 P-states, C-states et turbo

**P-state** (performance state) : couple fréquence/tension d'un cœur. Les états plus élevés (P0) sont les plus rapides et consomment plus. La fréquence n'est pas fixe : elle dépend du governor, du nombre de cœurs actifs, de la température, des limites de puissance (PL1/PL2, PPT/TDP) et de la qualité du silicium.

Le mécanisme physique sous-jacent est la mise à l'échelle dynamique de tension et de fréquence (DVFS). Pour tenir une fréquence plus élevée, il faut une tension plus élevée, et la puissance dynamique croît approximativement comme le produit de la capacité, de la tension au carré et de la fréquence. Une transition de P-state implique donc une séquence de changement de fréquence et de tension, avec un temps de stabilisation des verrous à retard de phase (PLL) ; le matériel ou le firmware peut refuser un couple fréquence/tension trop agressif. Le nombre de cœurs actifs intervient parce que le budget de puissance du paquet est partagé : un cœur seul peut monter à un turbo élevé, mais quand tous les cœurs travaillent, la limite PL1/PL2 ou la température impose une fréquence plus basse. Un benchmark mono-thread qui montre 4,5 GHz ne prédit donc pas la fréquence d'une charge qui occupe 16 cœurs. De même, la montée en fréquence après une période d'inactivité n'est pas instantanée : un thread qui sort d'un état de repos peut s'exécuter à une fréquence intermédiaire pendant quelques centaines de microsecondes avant que le turbo ne s'établisse, ce qui allonge les premiers événements d'une rafale. Dans un système HFT, on préfère souvent une fréquence plafonnée mais stable, ou un governor qui maintient la fréquence haute en continu, pour que le temps par cycle ne dépende pas de l'historique de charge.

### Mécanisme pas à pas : une demande de fréquence vers la fréquence réelle

1. **Demande** : le governor (ou le matériel via HWP) constate une charge, une politique `performance` ou une température, et choisit un P-state cible (par exemple 3,2 GHz au lieu de 3,6 GHz).
2. **Négociation tension/fréquence** : le contrôleur de tension change la tension en premier (pour rester stable à fréquence plus haute) ou l'abaisse après la baisse de fréquence, puis la PLL se verrouille sur la nouvelle horloge. La transition prend des microsecondes à quelques dizaines de microsecondes, avec un temps de latence qui dépend du saut.
3. **Contraintes de paquet** : la fréquence accordée peut être inférieure à la demande si trop de cœurs sont actifs, si `PL1`/`PL2`/`PPT` est atteint, ou si la température approche le seuil de throttling. Le matériel peut aussi maintenir la fréquence haute pendant un temps (`PL2` en rafale) puis la réduire : c'est ce qui explique qu'un benchmark court soit plus rapide qu'une charge soutenue.
4. **Limite de puissance** : la puissance dynamique est environ `C × V² × f` ; passer de 3,2 à 3,6 GHz peut exiger une tension plus élevée et une puissance nettement supérieure, dépassant le budget. Le throttling thermique intervient après une montée en température, avec une constante de temps de l'ordre de la seconde à la minute selon le refroidissement.
5. **Effet mesurable** : `scaling_cur_freq` (souvent une demande ou une estimation) peut afficher 3,6 GHz alors que `turbostat` mesure `Bzy_MHz` à 3,1 GHz. Seule la mesure matérielle des compteurs `APERF`/`MPERF` (ou le rapport `cycles/ref-cycles` de `perf`) montre la vraie fréquence pendant la charge.

**Exemple chiffré.** Un chemin critique de 1 000 cycles dure 278 ns à 3,6 GHz (1 000 / 3,6 GHz) et 312 ns à 3,2 GHz : **34 ns** de plus par événement, soit 12 % de latence en plus sans une ligne de code modifiée. Si une rafale de marché déclenche brièvement le turbo à 4,0 GHz puis que la limite de puissance ramène le paquet à 3,0 GHz après 30 secondes, le même chemin passe de 250 ns à 333 ns : la mesure faite à froid ne prédit pas la latence soutenue. C'est pourquoi on documente la fréquence pendant la mesure et on teste au moins 30 minutes avec une charge représentative.

**C-state** (idle state) : état de veille d'un cœur ou d'un paquet. C0 = actif ; C1 = halt léger (réveil rapide) ; C2/C3/C6 = sommeil plus profond (réveil plus lent, économies d'énergie). Un cœur en C6 qui doit traiter une IRQ met plus de temps à se réveiller ; en busy-poll, il reste en C0/C1 et le réveil est immédiat, au prix d'une consommation élevée.

La profondeur d'un C-state est un compromis entre énergie et temps de sortie. En C1, le cœur arrête son horloge interne mais conserve l'état architectural et les caches ; la sortie prend quelques dizaines de cycles. En C6, le cœur peut éteindre une grande partie de ses unités, y compris les caches L1/L2 selon les générations, et le réveil nécessite de restaurer l'état, de rallumer les horloges et éventuellement de recharger des données : la latence de sortie se compte alors en centaines de cycles, voire en microsecondes sur certains états de paquet. Pour un thread qui traite un événement toutes les 100 µs, entrer en C6 entre deux événements puis en sortir coûte plus cher que de rester en C1, et la décision dépend du taux d'arrivée : si les événements sont espacés de plusieurs millisecondes, le C-state profond économise beaucoup d'énergie pour un coût amorti ; s'ils sont rapprochés, il détruit la latence. Les heuristiques `menu`/`teo` du noyau tentent de prédire la durée d'inactivité avant de choisir un état, mais elles se trompent sur des charges irrégulières. C'est pourquoi on limite souvent les C-states des cœurs critiques à C1, tout en laissant les autres cœurs utiliser les états profonds pour limiter la consommation et la chaleur. Vérifiez les latences et les résidus avec `cpupower idle-info`, qui expose pour chaque état la latence de sortie et le temps de résidence ; un état avec une latence élevée mais une résidence quasi nulle sur vos cœurs critiques est probablement inutile à conserver, tandis qu'un C1 avec une résidence importante et une latence faible est un bon compromis.

### Mécanisme pas à pas : entrer et sortir d'un C-state

1. **Inactivité détectée** : quand aucun thread runnable n'existe sur le cœur, l'ordonnanceur appelle l'idle loop. Le governor `menu` ou `teo` estime la durée probable d'inactivité à partir de l'historique et des timers programmés.
2. **Choix de l'état** : si l'inactivité estimée est longue, le noyau programme l'entrée dans un C-state profond (C3/C6) ; sinon il reste en C1 ou en polling (C0). L'entrée sauvegarde l'état nécessaire et coupe horloges et alimentations partielles.
3. **Arrivée d'une IRQ ou d'un réveil** : le matériel reçoit l'interruption, sort le cœur du C-state, restaure l'état, rétablit les horloges et saute vers le gestionnaire. La latence de sortie s'ajoute avant même que le gestionnaire ne s'exécute.
4. **Coût après sortie** : selon la profondeur, les caches L1/L2 peuvent avoir été conservés ou vidés, le TLB et le prédicteur sont froids, et la fréquence peut repartir d'un P-state bas avant de remonter. Le coût réel dépasse donc la latence nominale de sortie.
5. **Choix de configuration** : limiter les C-states sur les cœurs critiques (`processor.max_cstate=1`, `intel_idle.max_cstate=1`, ou BIOS) supprime les sorties profondes ; garder les C-states profonds sur les autres cœurs réduit la consommation et la chaleur du paquet, ce qui protège la fréquence des cœurs critiques.

Ordres de grandeur indicatifs de latence de sortie (à vérifier avec `cpupower idle-info` sur votre CPU) :

| État | Latence typique | Remarque |
|---|---|---|
| C0 | 0 | cœur actif |
| C1 | quelques dizaines de cycles | halt léger, état et caches conservés |
| C2/C3 | ~100 à quelques centaines de cycles | veille plus profonde |
| C6 | plusieurs centaines de cycles à quelques µs | caches/état partiellement perdus, fréquence à reconstruire |

**Exemple chiffré.** Un thread traite un événement toutes les 100 µs et s'endort entre deux. S'il entre en C6 avec une sortie de 2 µs, il perd 2 % du temps par événement et, surtout, le premier accès après le réveil rate ses caches : la latence de queue augmente de plusieurs microsecondes. S'il reste en C1 avec une sortie de 0,1 µs (100 ns), le coût est négligeable devant les 100 µs d'intervalle. À l'inverse, si les événements sont espacés de 100 ms, la même sortie de 2 µs ne représente que 0,002 % et le C6 économise une énergie considérable. La bonne politique dépend donc du **taux d'arrivée** et de la **queue**, pas d'un dogme « C-state désactivé partout ».

**Erreur fréquente** : croire que `scaling_governor=performance` suffit à garantir la fréquence maximale, ou que désactiver les C-states sur tous les cœurs est toujours gagnant. Le premier ne protège ni du throttling ni des limites de puissance ; le second chauffe le paquet et peut au contraire déclencher du throttling. Autre erreur : interpréter `Avg_MHz` comme la fréquence d'exécution alors qu'il inclut l'inactivité (`Bzy_MHz` est la fréquence pendant les cycles actifs). **Lien HFT** : ce qui compte est la fréquence **pendant le traitement de l'événement** et la latence de réveil ; mesurez les deux avec `turbostat` et la distribution de latence applicative.

**Turbo Boost / Precision Boost** : la fréquence maximale dépend de la charge, de la température et du nombre de cœurs actifs. Un cœur seul peut atteindre une fréquence plus haute que tous les cœurs chargés. En HFT, on cherche la **stabilité** : une fréquence qui change en cours de journée (turbo, throttling thermique, limite de puissance) modifie les cycles par événement et rend les mesures et les budgets incertains. On privilégie souvent une fréquence fixe (turbo désactivé ou plafonné, governor `performance`, P-state fixe) sur les cœurs critiques, même si le débit maximal théorique est un peu plus bas.

**HWP** (*Hardware P-States*, Intel Speed Shift) : le matériel gère les transitions de fréquence plus rapidement que le governor logiciel. Avec HWP, `intel_pstate` en mode actif expose des réglages `energy_performance_preference` et `no_turbo`. Selon les plateformes, HWP peut réagir plus vite et être plus efficace ; pour un HFT, on vérifie que la fréquence reste stable et on compare `intel_pstate=active`/`passive`/`disable` avec `cpufrequtils` si nécessaire.

**Limites de puissance** : `PL1` (puissance soutenue) et `PL2` (burst) côté Intel, `PPT/TDC/EDC` côté AMD. Un pic de charge peut faire baisser la fréquence si la limite de puissance est atteinte. Vérifiez via `turbostat` ou les fichiers `/sys/class/powercap/` (interface RAPL), si exposés.

## 7.2 Governors et réglages

**Governors `cpufreq` courants** :

- `performance` : demande la fréquence maximale autorisée ; adapté aux cœurs critiques et aux serveurs à faible variation de charge. Ne garantit pas une fréquence constante si turbo/limites thermiques/puissance entrent en jeu.
- `powersave` : peut rester à la fréquence minimale (attention, le nom prête à confusion : ce n'est pas « adapter intelligemment » sur tous les pilotes) ; à réserver aux cœurs non critiques ou aux portables.
- `schedutil` : pilote la fréquence à partir de la charge CPU et des signaux du scheduler (intégré au noyau récent). Bon compromis pour une charge générale, mais la fréquence peut fluctuer.
- `ondemand`/`conservative` : historiques, souvent déconseillés sur serveurs modernes (latence de réaction, dépendance au tick).

**Outils** :

```bash
cpupower frequency-info
cpupower frequency-set -g performance
cpupower frequency-set -f 3.5GHz        # si le pilote le permet
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors
cat /sys/devices/system/cpu/intel_pstate/no_turbo
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference 2>/dev/null
```

**Lecture pas à pas des commandes de fréquence.**

- `cpupower frequency-info` : synthèse du pilote (`driver`), des limites (`hardware limits`, `available frequency steps`), du governor et de la fréquence courante. Commencez par vérifier le pilote : `intel_pstate`, `amd-pstate`, `acpi-cpufreq` ou `intel_cpufreq` n'offrent pas les mêmes réglages ni la même réactivité. `current policy` et `current CPU frequency` reflètent souvent une demande ou une estimation ; ne les confondez pas avec une mesure matérielle.
- `cpupower frequency-set -g performance` : demande le governor `performance` sur tous les CPU (ou `-c 0,2` pour cibler). Ce n'est pas persistant après redémarrage et ne garantit pas une fréquence fixe face au turbo/limites de puissance/thermique. Vérifiez le résultat dans `scaling_governor` et surtout avec `turbostat`.
- `cpupower frequency-set -f 3.5GHz` : demande une fréquence fixe, seulement si le pilote l'autorise (souvent en mode `userspace` ou passif). Vérifiez `scaling_available_frequencies` et `scaling_driver` ; un échec silencieux ou un arrondi à une fréquence voisine est fréquent. Une fréquence fixe ne protège pas du throttling si le refroidissement est insuffisant.
- `cat .../scaling_driver` / `scaling_governor` / `scaling_available_governors` : identifient le pilote actif, le governor appliqué à ce CPU et les choix réellement disponibles. Lisez-les **par CPU** si vous avez configuré des politiques différentes ; un réglage global peut être ignoré sur certains cœurs.
- `cat .../intel_pstate/no_turbo` : `0` signifie turbo autorisé, `1` interdit (seulement si `intel_pstate` est actif). Attention : désactiver le turbo abaisse aussi le débit maximal ; à réserver aux cas où la stabilité primer sur le pic de fréquence.
- `cat .../energy_performance_preference` : visible avec HWP/EPP. `performance` pousse vers la fréquence haute, `balance_performance` est un compromis, `power` favorise l'économie. L'effet réel se mesure avec `turbostat` et la latence ; ce n'est pas un synonyme de governor.

Pour fixer de façon persistante : `tuned` (profil personnalisé ou `latency-performance`), unités systemd `cpupower.service`, ou configuration du BIOS. Évitez les scripts ad hoc non versionnés : documentez la configuration dans votre dépôt d'exploitation et vérifiez-la après chaque mise à jour ou redémarrage.

Lire les réglages ne suffit pas à connaître la fréquence réelle. `scaling_cur_freq` indique souvent la fréquence demandée ou une estimation du dernier état connu, pas la fréquence instantanée mesurée ; `scaling_governor` indique la politique, pas son résultat. Pour obtenir une mesure effective, utilisez `turbostat`, qui lit les compteurs matériels `APERF`/`MPERF` et calcule `Bzy_MHz` (fréquence effective pendant l'intervalle), `Avg_MHz` et le pourcentage de temps passé en C-states. Une valeur `Bzy_MHz` proche de la fréquence de base alors que le governor est `performance` peut signaler une limite de puissance, un throttling thermique ou une absence de turbo ; une valeur supérieure à la fréquence de base confirme que le turbo est actif. Avec `perf stat -e cycles,instructions,ref-cycles`, le rapport `cycles / ref-cycles` donne une estimation de la fréquence relative du cœur par rapport à la fréquence de référence du TSC : si `ref-cycles` reste constant et que `cycles` double, la fréquence effective a doublé. Cette estimation est utile quand `turbostat` n'est pas disponible (VM, MSR non exposés), mais elle repose sur la qualité des compteurs et ne remplace pas une mesure matérielle. Vérifiez aussi les résidences C-states : un cœur censé être en performance qui passe 60 % de son temps en C6 ne se comporte pas comme un cœur actif, et la latence de réveil de ses IRQ sera dégradée.

**`intel_pstate`** :

- mode `active` avec HWP : le matériel choisit la fréquence ; `energy_performance_preference` (`performance`, `balance_performance`, `balance_power`, `power`) oriente.
- mode `passive` : `intel_pstate` expose des governors `powersave`/`performance` compatibles `cpufreq` ; utile si vous voulez un contrôle logiciel.
- `intel_pstate=disable` : utilise `acpi-cpufreq` (governors `ondemand`, `performance`, etc.). Sur les CPU récents, le mode actif/passif est généralement préférable ; le choix se mesure.

**AMD** : `amd-pstate` (`active`/`passive`, EPP) sur les générations récentes ; vérifiez le pilote avec `cpupower frequency-info` et les réglages BIOS (CPB/Core Performance Boost, PPC, etc.).

**C-states** : pour réduire les latences de réveil, on limite souvent les C-states profonds sur les cœurs critiques :

```text
processor.max_cstate=1 intel_idle.max_cstate=1
```

ou via BIOS (C6 désactivé / *C-state control*). Attention : `processor.max_cstate` peut être ignoré selon le pilote ; `intel_idle.max_cstate` s'applique au pilote `intel_idle`. Vérifiez les états résiduels :

```bash
cpupower idle-info
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/name
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/usage
```

En pratique, en busy-poll le cœur n'entre pas en C-state profond ; le réglage C-state importe surtout pour les cœurs qui dorment (attente d'IRQ, autres services).

**Fréquence et latence** : plus de fréquence réduit le temps d'exécution et la latence pour un même nombre de cycles ; mais chaleur et limites de puissance peuvent faire baisser la fréquence soutenue. Un serveur HFT bien refroidi avec une fréquence fixe modérée peut être plus prévisible qu'un serveur qui turbo puis throttle. Mesurez la fréquence effective pendant la charge (`turbostat --interval 1`, `perf stat -e cycles,instructions,ref-cycles,msr/aperf/,msr/mperf/` selon accès) et non seulement la fréquence demandée.

## 7.3 BIOS/UEFI : les réglages qui comptent

Les réglages BIOS varient selon le constructeur ; retenez les familles :

- **Profil d'alimentation** : `Performance`/`Maximum Performance` vs `Balanced`/`Power Saving`. Évite les états d'économie qui augmentent la latence.
- **Turbo/Boost** : activé pour le débit, désactivé ou plafonné pour la stabilité (à choisir selon l'usage et la charge réelle). Si activé, vérifiez l'absence de throttling thermique/limite de puissance.
- **C-states** : désactiver C6 ou limiter les C-states profonds pour les cœurs critiques ; garder C1 pour permettre un relâchement sans pénalité de réveil.
- **SMT/Hyper-Threading** : un thread frère SMT partage L1/L2, les unités d'exécution et le TLB. Pour le HFT, on désactive souvent SMT sur les cœurs critiques (ou globalement) pour éliminer la contention et les attaques par similarité de cache (voir mitigations). Si vous gardez SMT, isolez les **deux** threads frères pour la même charge ou laissez-les pour des tâches non critiques, jamais un thread critique avec un thread quelconque.
- **IOMMU/VT-d et SR-IOV** : nécessaires pour le passage direct de périphériques aux VM (VFIO), DPDK, AF_XDP zéro-copie, etc. L'IOMMU ajoute une traduction DMA (coût faible mais non nul) ; il faut vérifier sa configuration (`iommu=pt` en mode passthrough pour les performances, selon la plateforme et la sécurité). SR-IOV permet des fonctions virtuelles pour séparer les flux réseau.
- **NPS/SNC (AMD/Intel)** : la topologie NUMA exposée au système d'exploitation. Un mode plus granulaire (NPS4, SNC2) rapproche cœurs et mémoire mais multiplie les nœuds à gérer. Le choix dépend du nombre de sockets, de la localité de la charge et du logiciel ; documentez-le et mesurez.
- **VT-x/AMD-V** : nécessaire pour les VM ; si vous exécutez en VM pour du HFT, acceptez la perte de déterminisme liée à l'hyperviseur (steal time, co-tenants, latence d'interruption virtuelle).
- **LLC Dead Line Alloc / Directory/Snoop** : options avancées de gestion LLC et cohérence ; suivre les recommandations du constructeur, ne pas bricoler sans mesures.
- **Power/Performance Bias, Energy Efficient Turbo, Hardware P-State** : profil énergétique ; privilégier performance et comportement stable.
- **CEC/ErP, Fan control, thermal** : un refroidissement inadéquat provoque du throttling ; configurer les courbes de ventilation pour éviter les baisses de fréquence, ou au moins surveiller.
- **Secure Boot, TPM, mesures NVDIMM** : à considérer pour la sécurité et la conformité ; ne désactivez pas les fonctions de sécurité sans décision documentée.
- **Mise à jour BIOS/microcode** : les correctifs de sécurité et de stabilité sont importants ; testez avant déploiement. `microcode` peut être chargé par le BIOS ou par l'OS (`intel-ucode`/`amd-ucode`), vérifiez `dmesg | grep -i microcode` et `/sys/devices/system/cpu/vulnerabilities/`.

Trois réglages méritent un examen particulier. D'abord l'**ASPM** (Active State Power Management) : sur un lien PCIe, l'ASPM permet de mettre le lien en état de faible consommation quand il est inactif ; le réveil du lien ajoute une latence de plusieurs centaines de nanosecondes à quelques microsecondes au premier TLP après une période d'inactivité. Sur un flux réseau soutenu, le lien reste actif et l'effet est faible ; sur un flux en rafales espacées, chaque rafale paie le réveil. Désactiver l'ASPM sur les liens NIC/SSD critiques est courant, mais vérifiez la consommation et la compatibilité. Ensuite l'**IOMMU** : en mode passthrough (`iommu=pt`), les périphériques assignés utilisent une traduction d'identité, ce qui préserve l'isolation sans imposer le coût de traduction complet ; en mode traduit, chaque DMA passe par les tables de pages de l'IOMMU et un TLB d'I/O, avec un coût généralement faible mais non nul et des invalidations possibles. N'activez ou ne désactivez pas l'IOMMU sans comprendre le modèle de sécurité de la machine. Enfin les **SMI** (System Management Interrupts) et l'activité du BMC/IPMI : le firmware peut interrompre tous les cœurs pour gérer un événement de gestion, d'alimentation ou de simulation clavier/vidéo, avec une latence invisible pour l'OS et parfois de plusieurs millisecondes. Un BMC exposé ou un firmware bavard peut ainsi créer des pics que ni `perf` ni `ftrace` n'attribuent à un thread. Surveillez les événements SMI si votre plateforme l'expose, mettez à jour le firmware et isolez le réseau de management. Les courbes de ventilation et les limites thermiques doivent être réglées pour éviter que la fréquence baisse au milieu d'une session ; un serveur dont les ventilateurs sont en mode silencieux peut throttler après quelques minutes de charge et produire une dégradation progressive de la latence.

**Attention au BIOS et à l'audit** : modifiez un réglage à la fois, notez la version du BIOS, la configuration et les mesures avant/après. Un serveur HFT est souvent partagé entre plusieurs équipes ; ces changements doivent être approuvés et réversibles.

## 7.4 Mitigations CPU et sécurité

Les vulnérabilités de type Spectre/Meltdown et leurs variantes ont conduit à des **mitigations** qui réduisent les performances dans certains scénarios : changements de contexte, appels système, transitions utilisateur/noyau (KPTI), prédiction de branchement (IBRS/IBPB, retpoline, eIBRS), échantillonnage (MDS/L1TF), etc. Les coûts varient fortement selon le CPU, le microcode et la charge. Pour un HFT :

- Les **appels système** et les **interruptions** sont plus coûteux avec KPTI ; c'est une raison de plus pour réduire les appels système sur le hot path, utiliser le polling et regrouper les opérations.
- **Ne désactivez pas les mitigations** sur un système exposé à du code non fiable ou multi-tenant. Si vous évaluez une désactivation pour un serveur dédié et strictement isolé, c'est une décision de sécurité documentée, avec analyse de risque et validation ; la valeur par défaut doit rester sécurisée.
- Vérifiez l'état :

```bash
cat /sys/devices/system/cpu/vulnerabilities/*
lscpu | grep -i -E 'bugs|mitigation'
cat /sys/devices/system/cpu/retbleed  # selon version
```

- Les performances relatives des mitigations dépendent du microcode et du BIOS ; comparez avec et sans sur votre matériel, mais dans un environnement de test isolé.
- Les bibliothèques et le noyau doivent être à jour : une faille non corrigée est un risque plus grave qu'une perte de quelques pourcents de performance.

Pour quantifier l'effet sur votre charge, ne vous contentez pas d'un benchmark synthétique. Construisez deux profils de test sur la même machine, l'un avec la politique par défaut, l'autre avec l'option que vous évaluez, et mesurez au minimum : un appel système en boucle (`getpid`, `read` sur un tube, `recvmsg`) pour le coût des transitions ; une commutation de contexte entre deux threads épinglés ; un calcul pur sans appels système comme témoin ; et le chemin applicatif complet avec des IRQ. Le coût de KPTI apparaît surtout sur les transitions et les commutations, pas sur le calcul pur ; celui de Spectre v2 sur les branchements indirects ; celui de MDS sur les commutations. Un écart de 2 à 5 % sur le calcul pur avec 20 à 50 % sur les appels système est un schéma fréquent. Si le gain d'une désactivation est significatif sur votre chemin critique, comparez-le au risque : un serveur dédié qui n'exécute qu'un code maîtrisé et ne reçoit pas de données exécutables a une surface réduite, mais le traitement de données de marché, les bibliothèques tierces et la mise à jour logicielle restent des vecteurs. La décision doit être écrite, datée, associée à une version de microcode et réévaluée après mise à jour, car un correctif matériel peut changer à la fois la vulnérabilité et le coût.

**Autres aspects sécurité et isolation** : verrouillez le BIOS (mot de passe administrateur), activez le démarrage sécurisé si compatible, désactivez les périphériques inutiles, segmentez le réseau de trading, surveillez les accès physiques et les accès BMC/IPMI (réseau dédié, mots de passe forts, journalisation). Un serveur HFT est une cible : des réglages de performance ne doivent pas ouvrir de brèche (par exemple un BMC exposé sur Internet, un accès root partagé, des logs contenant des données sensibles).

## 7.5 Mesurer fréquence, énergie et stabilité

```bash
turbostat --interval 1        # fréquences réelles, PkgWatt, températures, C-states (Intel)
turbostat --quiet --interval 1 --show Core,CPU,Avg_MHz,Busy%,Bzy_MHz,TSC_MHz,PkgWatt,RAMWatt,Temp
cpupower monitor              # selon plateforme
cat /proc/cpuinfo | grep -m1 'cpu MHz'
grep -E 'cpu MHz' /proc/cpuinfo | sort -u | head
cat /sys/class/thermal/thermal_zone*/temp
cat /sys/class/hwmon/hwmon*/temp*_input 2>/dev/null
cat /sys/devices/system/cpu/cpu*/thermal_throttle/core_throttle_count
cat /sys/devices/system/cpu/cpu*/thermal_throttle/package_throttle_count
```

**Lecture pas à pas des commandes de mesure.**

- `turbostat --interval 1` : affiche une ligne par seconde avec les fréquences, la puissance et les C-states. Sans droits root ou sans accès aux MSR, il échoue ou affiche des valeurs manquantes ; utilisez `sudo` sur machine de test.
- `turbostat --quiet --interval 1 --show Core,CPU,Avg_MHz,Busy%,Bzy_MHz,TSC_MHz,PkgWatt,RAMWatt,Temp` : limite les colonnes pour rendre la sortie lisible. `--quiet` supprime l'en-tête répété ; `--interval 1` fixe la période. `--show` est plus robuste que de parser une sortie par défaut qui change selon la version et le CPU. `PkgWatt`/`RAMWatt` viennent de RAPL et peuvent être absents ou imprécis selon la plateforme ; `Temp` est une température en °C.
- `cpupower monitor` : autre lecture des compteurs selon la plateforme/pilote ; comparez les colonnes avec `turbostat` pour vérifier la cohérence.
- `cat /proc/cpuinfo | grep -m1 'cpu MHz'` et `grep -E 'cpu MHz' /proc/cpuinfo | sort -u | head` : ces valeurs sont souvent des estimations instantanées ou des fréquences de base, et peuvent différer d'un cœur à l'autre. Elles ne remplacent pas `turbostat` ; utilisez-les seulement comme contrôle grossier.
- `cat /sys/class/thermal/thermal_zone*/temp` et `/sys/class/hwmon/hwmon*/temp*_input` : températures en milli-degrés Celsius (parfois en degrés selon le pilote ; vérifiez l'échelle). Utile pour corréler une baisse de fréquence avec la température, en complément de `turbostat`.
- `cat /sys/devices/system/cpu/cpu*/thermal_throttle/core_throttle_count` et `package_throttle_count` : compteurs de throttling thermique par cœur et par paquet. Une valeur qui augmente pendant la charge prouve un throttling ; un compteur constant alors que `Bzy_MHz` baisse oriente plutôt vers une limite de puissance (`PL1`/`PL2`/`PPT`) ou une politique de fréquence.
- `perf stat -e cycles,instructions,ref-cycles` : le rapport `cycles/ref-cycles` donne une fréquence relative par rapport à la fréquence de référence du TSC ; `instructions/cycles` reste l'IPC. Ce n'est pas une mesure absolue : `turbostat` lit `APERF`/`MPERF` et donne la fréquence réelle.

`turbostat` nécessite des droits et un support MSR ; en VM, les informations peuvent être absentes ou non fiables. `perf stat` peut aider à voir la fréquence effective via `cycles`/`ref-cycles` (le rapport cycles/ref-cycles donne une indication de la fréquence relative, pas une valeur absolue).

Interprétons une ligne de `turbostat` typique : `CPU Avg_MHz Bzy_MHz TSC_MHz Busy% PkgWatt Temp`. Si `Avg_MHz` vaut 1 800 et `Bzy_MHz` 3 600 alors que `Busy%` est de 50 %, cela signifie que le cœur a travaillé à 3,6 GHz pendant la moitié du temps et est resté inactif (C-states) le reste, donnant une moyenne de 1,8 GHz ; la fréquence pendant l'exécution réelle est donc 3,6 GHz, pas 1,8. À l'inverse, si `Bzy_MHz` vaut 3 600 et `Busy%` 100 % mais que `Avg_MHz` baisse à 2 900 après vingt minutes, cherchez une limite de puissance (`PkgWatt` proche du plafond), une température élevée ou un throttling. `TSC_MHz` doit rester constant ; une variation apparente signale un problème de mesure ou de virtualisation. Pour un test de stabilité, mesurez pendant au moins trente minutes avec une charge représentative, en échantillonnant `turbostat`, `thermal_throttle` et la latence applicative ; comparez le début et la fin de la fenêtre. Un système stable peut avoir une fréquence plus basse qu'un système qui turbo puis throttle, mais il produit des distributions de latence plus étroites. Documentez la fréquence de base, la fréquence turbo observée, la température ambiante et le refroidissement : sans ces éléments, une mesure de latence n'est pas reproductible.

**Test de stabilité** : lancez une charge représentative (pas seulement un idle) pendant plusieurs heures, avec surveillance de la fréquence, de la température, du throttling et des latences. Un système peut être stable à froid et throttler après 20 minutes. Prévoyez des alertes sur température/fréquence/throttling et un plan de remplacement ou de dégagement thermique.

### Programme complet prêt à copier

Ce programme exécute une charge CPU pure dépendante et mesure le débit en millions d'itérations par seconde. Il sert de témoin reproductible pendant que `turbostat` ou `perf stat` observe la fréquence et le throttling.

```c
#include <stdint.h>
#include <stdio.h>
#include <time.h>

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

int main(void) {
    const uint64_t n = 300000000ULL;
    uint64_t x = 1;
    double t0 = now();
    for (uint64_t i = 0; i < n; i++) {
        x = x * 6364136223846793005ULL + 1;
        __asm__ volatile("" : "+r"(x));
    }
    double dt = now() - t0;
    printf("duree=%.3f s debit=%.1f Mops/s checksum=%llu\n",
           dt, n / dt / 1e6, (unsigned long long)x);
    return 0;
}
```

**Lecture pas à pas du programme `burn.c`.**

- `const uint64_t n = 300000000ULL;` : nombre d'itérations ; à ~1 cycle par itération dépendante, cela dure quelques dixièmes de seconde à quelques secondes selon la fréquence. Assez long pour stabiliser la fréquence, assez court pour répéter.
- `x = x * 6364136223846793005ULL + 1;` : générateur congruentiel simple, **entièrement dépendant** de la valeur précédente de `x`. Le CPU ne peut pas paralléliser les itérations : le débit mesure directement la vitesse d'exécution du cœur et la fréquence réelle. Un calcul indépendant donnerait un débit limité par les ports d'exécution, moins sensible à la fréquence.
- `__asm__ volatile("" : "+r"(x));` : barrière vide qui force le compilateur à garder `x` dans un registre et à ne pas supprimer ni vectoriser la boucle. Sans elle, `-O2` pourrait calculer une forme fermée ou éliminer le travail.
- `clock_gettime(CLOCK_MONOTONIC, ...)` : mesure la durée réelle, pas les cycles ; c'est `perf stat`/`turbostat` qui fournissent la fréquence. Le `printf` affiche les Mops/s (`n / dt / 1e6`) et un checksum pour vérifier que la boucle a bien tourné.
- Un débit qui baisse de manière durable pendant le test, alors que le binaire et l'affinité ne changent pas, signale une baisse de fréquence (throttling, limite de puissance) ou une contention CPU ; corrélez avec `Bzy_MHz`, `PkgWatt`, `Temp` et les compteurs `thermal_throttle`.

Compilez et observez la fréquence pendant l'exécution :

```bash
gcc -O2 -Wall -Wextra -o /tmp/burn /tmp/burn.c
taskset -c 0 /tmp/burn
perf stat -e cycles,ref-cycles,instructions,task-clock,context-switches \
  -r 3 taskset -c 0 /tmp/burn
lscpu | grep -E 'Model name|MHz'
```

**Lecture pas à pas des commandes de test.**

- `gcc -O2 -Wall -Wextra -o /tmp/burn /tmp/burn.c` : compile avec optimisation ; vérifiez qu'aucun avertissement ne signale une boucle vide ou un type inattendu. Une compilation `-O0` changerait complètement le débit et ne mesurerait plus la même chose.
- `taskset -c 0 /tmp/burn` : exécute sur le CPU 0 pour éviter les migrations et fixer la fréquence observée. Si le CPU 0 est aussi utilisé par des services, choisissez un cœur dédié et notez-le dans le rapport.
- `perf stat -e cycles,ref-cycles,instructions,task-clock,context-switches -r 3 taskset -c 0 /tmp/burn` : `-r 3` répète trois fois et affiche la dispersion ; `task-clock` est le temps CPU effectif, `context-switches` doit être faible sur un thread épinglé. `cycles/ref-cycles` est le rapport de fréquence relative : si `ref-cycles` reste stable et que `cycles` augmente, la fréquence a monté. Comparez les trois runs et pas seulement la moyenne.
- `lscpu | grep -E 'Model name|MHz'` : relève le modèle et les fréquences annoncées (souvent fréquence de base/min/max). Ce sont des valeurs déclaratives, pas la fréquence observée sous charge.
- Le `turbostat` lancé dans un autre terminal doit être corrélé **au même moment** que le burn : notez l'horodatage ou utilisez deux terminaux côte à côte. Après trente minutes, comparez le début et la fin : débit, `Bzy_MHz`, `Busy%`, `PkgWatt`, `Temp`, compteurs de throttling. Un système stable peut avoir une fréquence plus basse qu'un système qui turbo puis throttle ; ce qui compte pour le HFT est la **largeur de la distribution de latence** pendant la charge soutenue.

Dans un autre terminal, lancez `turbostat --quiet --interval 1 --show Core,CPU,Avg_MHz,Busy%,Bzy_MHz,TSC_MHz,PkgWatt,RAMWatt,Temp` et comparez `cycles/ref-cycles` avec `Bzy_MHz`/la fréquence de base. Le rapport `cycles/ref-cycles` est une indication relative : seule `turbostat` (ou les compteurs matériels de fréquence selon la plateforme) donne la fréquence réelle. Répétez le test trente minutes et vérifiez que le débit et `Bzy_MHz` ne chutent pas après les premières minutes ; si c'est le cas, suspectez un plafond de puissance ou un problème thermique.

## 7.6 Vérifiez votre compréhension

1. Pourquoi la fréquence observée peut-elle différer de la fréquence demandée ? Quels facteurs la font varier ?
2. Pourquoi un busy-poll réduit-il l'importance des C-states profonds, sans les rendre inutiles pour les autres cœurs ?
3. Pourquoi désactiver SMT peut-il améliorer la latence d'un cœur critique, et que faut-il vérifier si on le garde ?
4. Pourquoi faut-il se méfier d'un serveur qui « turbo » au démarrage puis throttle sous charge ?
5. Que change `iommu=pt` et dans quel cas est-il utilisé ?
6. Pourquoi les mitigations CPU augmentent-elles le coût des appels système, et quelle est la bonne approche pour un système HFT ?

**Éléments de réponse**

1. La fréquence dépend du governor, de HWP, du turbo (nombre de cœurs actifs, température, limites de puissance PL1/PL2/PPT), du throttling thermique et de la qualité du silicium
    - Un cœur seul peut atteindre une fréquence supérieure à tous les cœurs chargés.

2. Un cœur qui poll reste actif en C0/C1 et n'a pas de réveil depuis un sommeil profond :
    - Mais les autres cœurs (IRQ, noyau, autres services) bénéficient toujours des C-states, et un thread non poll qui dort subit leur coût.

3. Parce que SMT partage L1/L2, TLB et unités d'exécution entre threads frères :
    - Un thread frère non contrôlé crée de la contention et des fuites de cache.
    - Si SMT est conservé, il faut isoler et contrôler les deux threads frères ou accepter la variabilité.

4. Parce que les limites de puissance et la température réduisent la fréquence soutenue :
    - Les mesures à froid ne représentent pas la charge continue, et la latence augmente quand la fréquence baisse.

5. Il active l'IOMMU en mode passthrough : les traductions DMA utilisent l'identité pour les périphériques assignés, ce qui réduit le surcoût tout en gardant l'isolation
    - Utilisé pour VFIO, DPDK, AF_XDP et l'assignation de périphériques, selon la plateforme et la politique de sécurité.

6. Parce que KPTI et les autres mitigations ajoutent du travail aux transitions utilisateur/noyau et aux changements de contexte :
    - La bonne approche est de réduire les appels système sur le hot path, de garder les mitigations activées par défaut, et de n'évaluer une désactivation que sur un système strictement dédié avec analyse de risque documentée.


> **À retenir**
> - **Fréquence stable > fréquence maximale** : préférez un governor `performance`, un turbo maîtrisé ou une fréquence fixe, et surveillez le throttling.
> - **C-states profonds** = latence de réveil ; busy-poll ou limitation des C-states sur les cœurs critiques.
> - **SMT** partage les ressources : isolez les deux threads frères ou désactivez-le pour le critique.
> - **BIOS/UEFI** fait partie de la configuration de performance et de sécurité : versionnez, mesurez, documentez.
> - **Gardez les mitigations** sauf décision de sécurité explicite et validée ; réduisez plutôt les transitions.
