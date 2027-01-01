# Module 7 — Fréquence, énergie, BIOS et politiques CPU

> [← Module 6](07-module-6-ordonnancement.md) · [Index](README.md) · [Module 8 →](09-module-8-coherence.md)

## 📖 Leçon du jour

Le temps d'un programme, c'est `cycles / fréquence`. Si la fréquence baisse de 3,6 GHz à 2,4 GHz, **tous** les cycles de ton chemin critique coûtent 50 % plus cher, même si ton code n'a pas changé d'une virgule. À la fin de ce chapitre, tu sauras expliquer P-states, C-states et turbo, choisir un governor, régler les options BIOS/UEFI qui comptent, comprendre le coût des mitigations, et **mesurer** la fréquence réelle, l'énergie et la stabilité avec `cpupower`, `turbostat` et `perf`.

**Durée** : 3 h · **Prérequis** : modules 2 et 6.

---

## 🏎️ L'analogie du prof : la voiture de course et son régulateur

Un processeur n'est pas un moteur qui tourne à régime constant : c'est une **voiture de course avec un régulateur intelligent**.

- Les **P-states** sont les rapports de boîte et la richesse du mélange : rouler vite coûte plus de carburant, et changer de rapport prend un instant (la PLL se verrouille).
- Les **C-states** sont le **start-stop** : moteur coupé au feu rouge, économie réelle, mais redémarrage plus lent quand on redescend en C6 qu'en C1.
- Le **turbo** est l'**overboost** : grisant sur un tour lancé, mais il dépend de la température, du nombre de cylindres actifs et du débit de carburant autorisé (PL1/PL2).
- Le **governor** est le régulateur de vitesse : `performance` garde le pied dedans, `powersave` retient la voiture, `schedutil` adapte selon la route.
- L'**uncore** est la boîte de vitesses et l'essieu : si sa fréquence baisse, la voiture transmet moins vite même si le moteur hurle.
- Le **SMT** est un cockpit avec deux pilotes qui partagent le même volant et le même tableau de bord.
- Le **throttling thermique** est la bride qui s'enclenche quand le moteur surchauffe.
- Les **mitigations** sont les arceaux et les airbags : ils alourdissent un peu la voiture, mais ils protègent.

En HFT, on ne cherche pas le tour le plus rapide : on cherche le **chrono le plus régulier**. Une fréquence plafonnée mais stable bat souvent un turbo qui oscille.

---

## 7.1 P-states, C-states et turbo

### P-states : le couple fréquence/tension

Un **P-state** est un couple fréquence/tension d'un cœur : P0 est le plus rapide (et le plus gourmand), les P-states plus élevés sont plus lents et plus économes. La fréquence n'est pas fixe : elle dépend du governor, du nombre de cœurs actifs, de la température, des limites de puissance (PL1/PL2 côté Intel, PPT/TDC/EDC côté AMD) et de la qualité du silicium.

Le mécanisme physique est le **DVFS** (*Dynamic Voltage and Frequency Scaling*) : une fréquence plus haute exige une tension plus haute, et la puissance dynamique croît approximativement comme **`C × V² × f`**. Une transition de P-state enchaîne donc un changement de tension et de fréquence, puis la stabilisation de la **PLL** : cela prend des microsecondes à quelques dizaines de microsecondes selon le saut. Le nombre de cœurs actifs compte parce que le budget de puissance du paquet est partagé : un cœur seul peut atteindre un turbo élevé, mais quand tous les cœurs travaillent, PL1/PL2 ou la température imposent une fréquence plus basse. Un benchmark mono-thread à 4,5 GHz ne prédit donc pas la fréquence d'une charge qui occupe 16 cœurs.

**Exemple chiffré.** Un chemin critique de 1 000 cycles dure **278 ns** à 3,6 GHz (`1 000 / 3,6 GHz`) et **312 ns** à 3,2 GHz : **34 ns** de plus par événement, soit **12 %** de latence en plus sans une ligne de code modifiée. Si une rafale déclenche brièvement le turbo à 4,0 GHz (250 ns) puis que la limite de puissance ramène le paquet à 3,0 GHz (333 ns), la mesure faite à froid ne prédit pas la latence soutenue.

### C-states : le sommeil a un prix

Un **C-state** est un état de veille d'un cœur ou du paquet. **C0** = actif ; **C1** = halt léger (réveil rapide, état et caches conservés) ; **C2/C3/C6** = sommeil plus profond (réveil plus lent, économies d'énergie). Ordres de grandeur indicatifs, à vérifier avec `cpupower idle-info` sur ton CPU :

| État | Latence de sortie typique | Remarque |
|---|---|---|
| C0 | 0 | cœur actif |
| C1 | quelques dizaines de cycles | halt léger, état et caches conservés |
| C2/C3 | ~100 à quelques centaines de cycles | veille plus profonde |
| C6 | plusieurs centaines de cycles à quelques µs | caches et état partiellement perdus, fréquence à reconstruire |

Quand aucun thread n'est runnable, l'idle loop appelle le governor `menu` ou `teo`, qui estime la durée d'inactivité avant de choisir l'état. Une IRQ ou un réveil sort le cœur du C-state, restaure l'état et rétablit les horloges : cette latence s'ajoute **avant** le gestionnaire. Et le coût réel dépasse la latence nominale : selon la profondeur, les caches L1/L2 sont vidés ou perdus, le TLB et le prédicteur sont froids, et la fréquence repart parfois d'un P-state bas.

**Exemple chiffré.** Un thread traite un événement toutes les **100 µs** et s'endort entre deux. S'il entre en C6 avec une sortie de **2 µs**, il perd 2 % du temps par événement et surtout il rate ses caches au réveil : la queue de latence grimpe de plusieurs microsecondes. S'il reste en C1 avec une sortie de **0,1 µs** (100 ns), le coût est négligeable devant les 100 µs. À l'inverse, si les événements sont espacés de **100 ms**, la même sortie de 2 µs ne représente que **0,002 %** et le C6 économise beaucoup d'énergie.

En **busy-poll**, le cœur reste en C0/C1 : le réveil est immédiat, mais la consommation est maximale. La bonne politique dépend du **taux d'arrivée** et de la **queue**, pas d'un dogme « C-states désactivés partout ».

```mermaid
flowchart LR
    A["Demande du governor<br/>ou HWP"] --> B["Choix du P-state cible<br/>3,2 GHz au lieu de 3,6"]
    B --> C["Négociation tension/fréquence<br/>PLL verrouille l'horloge"]
    C --> D{"Contraintes du paquet<br/>cœurs actifs, PL1/PL2, température"}
    D -->|"OK"| E["Fréquence accordée<br/>proche de la demande"]
    D -->|"Limite atteinte"| F["Throttling<br/>fréquence réduite"]
    E --> G["Mesure réelle<br/>APERF/MPERF, turbostat Bzy_MHz"]
    F --> G
    P["scaling_cur_freq<br/>souvent une demande ou une estimation"] -.-> G
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#e8f1fb,stroke:#1d4ed8
    style C fill:#fff7e8,stroke:#9a5b06
    style D fill:#fff7e8,stroke:#9a5b06
    style E fill:#e8f7f1,stroke:#047857
    style F fill:#fdecec,stroke:#b91c1c
    style G fill:#f3e8ff,stroke:#6b21a8
    style P fill:#f3e8ff,stroke:#6b21a8
```

```mermaid
flowchart TD
    A["Événement toutes les 100 µs"] --> B{"Le cœur dort-il entre deux ?"}
    B -->|"Non, busy-poll"| C["Reste en C0 ou C1<br/>réveil immédiat<br/>100 % de CPU"]
    B -->|"Oui"| D["Governor menu ou teo<br/>estime la durée d'inactivité"]
    D --> E["C1<br/>sortie en dizaines de cycles<br/>état et caches conservés"]
    D --> F["C6<br/>sortie en centaines de cycles<br/>à quelques µs"]
    F --> G["Coût : 2 µs par événement<br/>soit 2 % de 100 µs<br/>et caches froids"]
    E --> H["Coût : environ 100 ns<br/>négligeable devant 100 µs"]
    C --> I["Latence minimale<br/>énergie maximale"]
    G --> J["Économie d'énergie<br/>mais queue de latence"]
    H --> K["Bon compromis<br/>si les événements sont rapprochés"]
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#fff7e8,stroke:#9a5b06
    style C fill:#e8f7f1,stroke:#047857
    style D fill:#fff7e8,stroke:#9a5b06
    style E fill:#e8f7f1,stroke:#047857
    style F fill:#fdecec,stroke:#b91c1c
    style G fill:#fdecec,stroke:#b91c1c
    style H fill:#e8f7f1,stroke:#047857
    style I fill:#e8f7f1,stroke:#047857
    style J fill:#f3e8ff,stroke:#6b21a8
    style K fill:#f3e8ff,stroke:#6b21a8
```

📐 **[Schéma : P-states, C-states, turbo et énergie](diagrams/frequence-energie.svg)**

### Turbo, HWP et limites de puissance

Le **turbo Boost / Precision Boost** dépasse la fréquence de base selon le nombre de cœurs actifs, la température et la puissance. La montée n'est pas instantanée : après une période d'inactivité, un thread peut s'exécuter à une fréquence intermédiaire pendant quelques centaines de microsecondes avant que le turbo s'établisse. En HFT, on privilégie souvent une **fréquence stable** (turbo désactivé ou plafonné, governor `performance`, P-state fixe) sur les cœurs critiques.

Avec **HWP** (*Hardware P-States*, Intel Speed Shift), le matériel gère les transitions plus vite qu'un governor logiciel ; `intel_pstate` en mode actif expose `energy_performance_preference` (EPP) et `no_turbo`. Les limites **PL1** (soutenue) et **PL2** (rafale) côté Intel, **PPT/TDC/EDC** côté AMD, peuvent faire chuter la fréquence dès qu'un pic de charge est atteint. Vérifie-les via `turbostat` ou `/sys/class/powercap/` (interface RAPL) quand elle est exposée.

> ⚠️ **Piège** : `scaling_governor=performance` ne garantit ni la fréquence maximale ni une fréquence constante : le turbo, la température et les limites de puissance peuvent toujours réduire `Bzy_MHz`. Et désactiver les C-states sur **tous** les cœurs chauffe le paquet et peut déclencher du throttling : limite-les sur les cœurs critiques, laisse les autres respirer.

---

## 7.2 Governors et réglages

| Governor | Comportement | Usage |
|---|---|---|
| `performance` | demande la fréquence maximale autorisée | cœurs critiques, serveurs à charge stable ; ne garantit pas la constance face au turbo et aux limites |
| `powersave` | peut rester à la fréquence minimale (le nom prête à confusion) | cœurs non critiques, portables |
| `schedutil` | pilote la fréquence à partir de la charge et des signaux de l'ordonnanceur | bon compromis général, mais la fréquence fluctue |
| `ondemand` / `conservative` | historiques, dépendants du tick, réaction lente | souvent déconseillés sur serveurs modernes |

```bash
cpupower frequency-info
cpupower frequency-set -g performance
cpupower frequency-set -f 3.5GHz        # si le pilote le permet
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors
cat /sys/devices/system/cpu/intel_pstate/no_turbo
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference
```

**Lecture pas à pas des commandes de fréquence.**

- `cpupower frequency-info` donne une synthèse : pilote (`driver`), `hardware limits`, `available frequency steps`, governor et fréquence courante. Commence par identifier le pilote : `intel_pstate`, `amd-pstate`, `acpi-cpufreq` ou `intel_cpufreq` n'offrent ni les mêmes réglages ni la même réactivité.
- `cpupower frequency-set -g performance` demande `performance` sur tous les CPU (ou `-c 0,2` pour cibler). Ce n'est **pas persistant** après redémarrage et cela ne garantit pas une fréquence fixe face au turbo, aux limites de puissance ou à la thermique. Vérifie dans `scaling_governor`, puis surtout avec `turbostat`.
- `cpupower frequency-set -f 3.5GHz` demande une fréquence fixe, seulement si le pilote l'autorise (souvent en mode `userspace` ou passif). Vérifie `scaling_available_frequencies` et `scaling_driver` : un échec silencieux ou un arrondi à une fréquence voisine est fréquent.
- Lire `scaling_driver`, `scaling_governor` et `scaling_available_governors` te dit quel pilote agit, quelle politique est appliquée et quels choix existent réellement. Lis-les **par CPU** si tu as différencié les politiques.
- `intel_pstate/no_turbo` : `0` signifie turbo autorisé, `1` interdit (seulement si `intel_pstate` est actif). Désactiver le turbo abaisse aussi le débit maximal : à réserver aux cas où la stabilité prime sur le pic de fréquence.
- `energy_performance_preference` (visible avec HWP/EPP) : `performance`, `balance_performance`, `balance_power` ou `power`. Ce n'est pas un governor ; l'effet réel se mesure avec `turbostat` et la latence.

**`intel_pstate`** : en mode `active` avec HWP, le matériel choisit la fréquence et l'EPP l'oriente ; en mode `passive`, il expose des governors `powersave`/`performance` compatibles `cpufreq` ; `intel_pstate=disable` bascule sur `acpi-cpufreq`. Sur les CPU récents, le mode actif ou passif est généralement préférable, mais le choix se mesure. Côté AMD, `amd-pstate` (`active`/`passive`, EPP) existe sur les générations récentes : vérifie le pilote et les réglages BIOS (CPB, PPC, etc.).

Pour fixer de façon persistante, utilise `tuned` (profil personnalisé ou `latency-performance`), une unité systemd `cpupower.service` ou le BIOS. Évite les scripts ad hoc non versionnés : documente la configuration et vérifie-la après chaque redémarrage ou mise à jour.

**Limiter les C-states** sur les cœurs critiques :

```text
processor.max_cstate=1 intel_idle.max_cstate=1
```

`processor.max_cstate` peut être ignoré selon le pilote ; `intel_idle.max_cstate` s'applique au pilote `intel_idle`. Vérifie les états résiduels :

```bash
cpupower idle-info
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/name
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/usage
```

> 🛠️ **Commande — modifier la politique, mode d'emploi et rollback** : note d'abord `cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor` (la valeur par défaut dépend du pilote et de la distribution : souvent `schedutil` ou `powersave`). Après le test `sudo cpupower frequency-set -g performance`, reviens avec `sudo cpupower frequency-set -g <governor_initial>` ou redémarre. Pour `no_turbo`, relevez la valeur initiale (souvent `0`) et restaurez-la : `echo 0 | sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo`. Les paramètres `max_cstate` se retirent de la ligne de commande du noyau (sauvegarde GRUB, régénération, redémarrage) ou se restaurent via le profil BIOS par défaut. Une fréquence fixe ne protège pas du throttling si le refroidissement est insuffisant.

> ⚠️ **Piège** : `scaling_cur_freq` et `/proc/cpuinfo` affichent souvent une **demande** ou une estimation, pas la fréquence instantanée mesurée. Seule la lecture matérielle `APERF`/`MPERF` via `turbostat` (ou le rapport `cycles`/`ref-cycles` de `perf`, relatif) montre la fréquence réelle pendant la charge.

---

## 7.3 BIOS/UEFI : les réglages qui comptent

Les noms varient selon le constructeur ; retiens les **familles** :

| Réglage | Ce qu'il faut savoir |
|---|---|
| Profil d'alimentation | `Performance`/`Maximum Performance` plutôt que `Balanced`/`Power Saving` : évite les états d'économie qui ajoutent de la latence |
| Turbo / Boost | activé pour le débit, désactivé ou plafonné pour la stabilité ; si activé, vérifie l'absence de throttling |
| C-states | désactiver C6 ou limiter les états profonds sur les cœurs critiques ; garder C1 pour un relâchement sans pénalité |
| SMT / Hyper-Threading | un thread frère partage L1/L2, les unités d'exécution et le TLB ; désactive SMT sur les cœurs critiques (ou globalement) ou isole les **deux** threads frères |
| IOMMU / VT-d, SR-IOV | nécessaires pour VFIO, DPDK, AF_XDP zéro-copie ; `iommu=pt` en mode passthrough selon la plateforme et la sécurité ; SR-IOV découpe le périphérique en fonctions virtuelles |
| NPS / SNC | topologie NUMA exposée (AMD NPS, Intel SNC) : plus granulaire rapproche cœurs et mémoire mais multiplie les nœuds à gérer |
| VT-x / AMD-V | nécessaire aux VM ; en VM, accepte la perte de déterminisme (steal time, co-tenants, interruptions virtuelles) |
| LLC Dead Line Alloc, Directory/Snoop | options avancées de gestion LLC et cohérence : suivre le constructeur, ne pas bricoler sans mesure |
| Power/Performance Bias, Energy Efficient Turbo | privilégier performance et comportement stable |
| Ventilation, thermique | un refroidissement insuffisant provoque du throttling : règle les courbes ou surveille-les |
| Secure Boot, TPM | à considérer pour la sécurité et la conformité ; ne désactive pas sans décision documentée |
| BIOS et microcode | les correctifs de sécurité et de stabilité comptent ; teste avant déploiement, vérifie `dmesg \| grep -i microcode` |

Trois réglages méritent un examen particulier :

- **ASPM** (gestion d'énergie des liens PCIe) : le lien se met en veille et le réveil ajoute **plusieurs centaines de nanosecondes à quelques microsecondes** au premier TLP après une période d'inactivité. Sur un flux en rafales espacées, chaque rafale paie ce réveil. Le désactiver sur les liens NIC/SSD critiques est courant ; vérifie la consommation et la compatibilité.
- **IOMMU** : en mode passthrough (`iommu=pt`), les périphériques assignés utilisent une traduction d'identité, ce qui préserve l'isolation sans le coût complet de traduction. En mode traduit, chaque DMA passe par les tables de l'IOMMU et un TLB d'I/O : coût faible mais non nul, avec des invalidations possibles. Ne change pas l'IOMMU sans comprendre le modèle de sécurité de la machine.
- **SMI et BMC/IPMI** : le firmware peut interrompre **tous** les cœurs pour la gestion, l'alimentation ou une émulation clavier/vidéo, avec une latence invisible pour l'OS et parfois de **plusieurs millisecondes**. Un BMC exposé ou un firmware bavard crée des pics que ni `perf` ni `ftrace` n'attribuent à un thread : mets à jour le firmware et isole le réseau de management.

> ⚠️ **Piège** : ne change qu'**un réglage à la fois**, note la version du BIOS, la configuration et les mesures avant/après. Exporte ou photographie le profil BIOS avant modification : c'est ton rollback. Un serveur HFT est souvent partagé entre équipes : ces changements doivent être approuvés et réversibles.

---

## 7.4 Mitigations CPU et sécurité

Spectre, Meltdown et leurs variantes ont conduit à des **mitigations** qui coûtent en performance : **KPTI** (séparation des tables de pages noyau/utilisateur) alourdit les changements de contexte, appels système et interruptions ; **IBRS/IBPB**, **retpoline**, **eIBRS** encadrent la prédiction de branchement ; **MDS/L1TF** concernent l'échantillonnage et les fuites de buffers. Les coûts varient fortement selon le CPU, le microcode et la charge.

- Les appels système et les interruptions sont plus coûteux avec KPTI : raison de plus pour **réduire les appels système** sur le hot path, utiliser le polling et regrouper les opérations.
- **Ne désactive pas les mitigations** sur un système exposé à du code non fiable ou multi-tenant. Pour un serveur strictement dédié et isolé, une désactivation est une **décision de sécurité documentée**, avec analyse de risque et validation ; la valeur par défaut doit rester sécurisée.
- Les bibliothèques et le noyau doivent être à jour : une faille non corrigée est un risque plus grave qu'une perte de quelques pourcents.

```bash
cat /sys/devices/system/cpu/vulnerabilities/*
lscpu | grep -i -E 'bugs|mitigation'
ls /sys/devices/system/cpu/retbleed 2>/dev/null   # selon version
```

**Mesurer l'effet sur ta charge**, pas seulement sur un benchmark synthétique : construis deux profils sur la même machine, l'un avec la politique par défaut, l'autre avec l'option évaluée, et mesure au minimum un appel système en boucle (`getpid`, `read` sur un tube, `recvmsg`), une commutation de contexte entre deux threads épinglés, un calcul pur sans appel système (témoin) et le chemin applicatif complet avec IRQ. Le coût de KPTI apparaît surtout sur les **transitions** et les commutations, celui de Spectre v2 sur les branchements indirects, celui de MDS sur les commutations. Un écart de **2 à 5 % sur le calcul pur** avec **20 à 50 % sur les appels système** est un schéma fréquent. Le gain éventuel doit être comparé au risque : même un serveur dédié traite des données de marché, des bibliothèques tierces et des mises à jour. Écris, date et revalide la décision après chaque mise à jour de microcode.

```bash
# Valeur par défaut : mitigations actives (mitigations=auto)
cat /proc/cmdline | grep -o 'mitigations=[^ ]*' || echo "défaut: auto"
# Test de laboratoire seulement : ajouter mitigations=off à la ligne de commande
# Rollback : retirer l'option, régénérer GRUB, redémarrer, puis vérifier :
cat /sys/devices/system/cpu/vulnerabilities/*
```

> ⚠️ **Piège** : `mitigations=off` sur une machine de production exposée est une faute de sécurité, pas une optimisation. Et un « gain » mesuré à froid sans recharger la même charge, la même horloge et le même microcode n'est pas une preuve.

**Autres aspects sécurité** : verrouille le BIOS (mot de passe administrateur), active Secure Boot si compatible, désactive les périphériques inutiles, segmente le réseau de trading, surveille les accès physiques et BMC/IPMI (réseau dédié, mots de passe forts, journalisation). Des réglages de performance ne doivent pas ouvrir de brèche (BMC exposé, root partagé, logs sensibles).

---

## 7.5 Mesurer fréquence, énergie et stabilité

```bash
turbostat --interval 1
turbostat --quiet --interval 1 --show Core,CPU,Avg_MHz,Busy%,Bzy_MHz,TSC_MHz,PkgWatt,RAMWatt,Temp
cpupower monitor
grep -m1 'cpu MHz' /proc/cpuinfo
grep 'cpu MHz' /proc/cpuinfo | sort -u | head
cat /sys/class/thermal/thermal_zone*/temp
cat /sys/class/hwmon/hwmon*/temp*_input 2>/dev/null
cat /sys/devices/system/cpu/cpu*/thermal_throttle/core_throttle_count
cat /sys/devices/system/cpu/cpu*/thermal_throttle/package_throttle_count
```

**Lecture pas à pas des commandes de mesure.**

- `turbostat --interval 1` affiche une ligne par seconde avec fréquences, puissance et C-states. Sans droits root ni accès aux MSR, il échoue ou affiche des valeurs manquantes : utilise `sudo` sur machine de test. En VM, les informations peuvent être absentes ou non fiables.
- `turbostat --quiet --interval 1 --show ...` limite les colonnes. `--quiet` supprime l'en-tête répété, `--interval 1` fixe la période, et `--show` est plus robuste que de parser la sortie par défaut, qui change selon la version et le CPU. `PkgWatt`/`RAMWatt` viennent de RAPL (absents ou imprécis selon la plateforme) ; `Temp` est en °C.
- `cpupower monitor` offre une autre lecture des compteurs selon la plateforme ; compare les colonnes avec `turbostat` pour vérifier la cohérence.
- `cpu MHz` dans `/proc/cpuinfo` : valeurs souvent estimées ou de base, variables d'un cœur à l'autre ; contrôle grossier seulement.
- `/sys/class/thermal/thermal_zone*/temp` et `hwmon` : températures en milli-degrés Celsius (parfois en degrés selon le pilote, vérifie l'échelle), utiles pour corréler une baisse de fréquence avec la température.
- Les compteurs `thermal_throttle` par cœur et par paquet : une valeur qui **augmente** pendant la charge prouve un throttling thermique. Un compteur constant alors que `Bzy_MHz` baisse oriente plutôt vers une limite de puissance (PL1/PL2/PPT) ou une politique de fréquence.
- `perf stat -e cycles,instructions,ref-cycles` : `cycles / ref-cycles` donne une fréquence **relative** par rapport à la fréquence de référence du TSC ; `instructions / cycles` reste l'IPC. Ce n'est pas une mesure absolue : `turbostat` lit `APERF`/`MPERF` et donne la fréquence réelle.

**Interpréter une ligne de `turbostat`.** Si `Avg_MHz` vaut 1 800 et `Bzy_MHz` 3 600 avec `Busy%` à 50 %, le cœur a travaillé à 3,6 GHz pendant la moitié du temps et est resté inactif le reste : la fréquence pendant l'exécution réelle est **3,6 GHz, pas 1,8**. À l'inverse, si `Bzy_MHz` vaut 3 600 et `Busy%` 100 % mais que `Avg_MHz` baisse à 2 900 après vingt minutes, cherche une limite de puissance (`PkgWatt` proche du plafond), une température élevée ou un throttling. `TSC_MHz` doit rester constant ; une variation apparente signale un problème de mesure ou de virtualisation.

> ⚠️ **Piège MSR** : `turbostat` lit les compteurs matériels via `/dev/cpu/*/msr` (module `msr`). **N'écris jamais** dans les MSR avec `wrmsr` ou un outil maison sans documentation du constructeur : une mauvaise valeur peut figer la machine, et il n'y a pas de rollback à chaud. Sur une VM, les MSR ne sont souvent pas exposés : replie-toi sur `perf stat` (`cycles`/`ref-cycles`), en gardant en tête que c'est une indication relative.

### Expérimentation : le programme `burn.c`

Ce programme exécute une charge CPU pure et dépendante et mesure le débit en millions d'itérations par seconde. C'est un **témoin reproductible** pendant que `turbostat` ou `perf stat` observe la fréquence et le throttling.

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

```bash
gcc -O2 -Wall -Wextra -o /tmp/burn /tmp/burn.c
taskset -c 0 /tmp/burn
perf stat -e cycles,ref-cycles,instructions,task-clock,context-switches \
  -r 3 taskset -c 0 /tmp/burn
lscpu | grep -E 'Model name|MHz'
# Dans un autre terminal, pendant la charge :
turbostat --quiet --interval 1 --show Core,CPU,Avg_MHz,Busy%,Bzy_MHz,TSC_MHz,PkgWatt,RAMWatt,Temp
```

**Lecture pas à pas de `burn.c`.**

- `const uint64_t n = 300000000ULL;` : à environ 1 cycle par itération dépendante, cela dure de quelques dixièmes de seconde à quelques secondes selon la fréquence. Assez long pour stabiliser la fréquence, assez court pour répéter.
- `x = x * 6364136223846793005ULL + 1;` : générateur congruentiel **entièrement dépendant** de la valeur précédente : le CPU ne peut pas paralléliser les itérations, le débit mesure donc directement la vitesse d'exécution du cœur et la fréquence réelle. Un calcul indépendant serait limité par les ports d'exécution, moins sensible à la fréquence.
- `__asm__ volatile("" : "+r"(x));` : barrière vide qui force le compilateur à garder `x` dans un registre et à ne pas supprimer ni vectoriser la boucle. Sans elle, `-O2` pourrait calculer une forme fermée ou éliminer le travail.
- `clock_gettime(CLOCK_MONOTONIC, ...)` mesure la durée réelle ; `printf` affiche les Mops/s (`n / dt / 1e6`) et un checksum pour vérifier que la boucle a bien tourné.
- Un débit qui baisse durablement, à binaire et affinité identiques, signale une baisse de fréquence (throttling, limite de puissance) ou une contention : corrèle avec `Bzy_MHz`, `PkgWatt`, `Temp` et les compteurs `thermal_throttle`.

**Lecture pas à pas des commandes.**

- `gcc -O2 -Wall -Wextra -o /tmp/burn /tmp/burn.c` compile avec optimisation ; vérifie qu'aucun avertissement ne signale une boucle vide. Une compilation `-O0` changerait complètement le débit et ne mesurerait plus la même chose.
- `taskset -c 0 /tmp/burn` exécute sur le CPU 0 pour éviter les migrations ; si le CPU 0 est utilisé par des services, choisis un cœur dédié et note-le dans le rapport.
- `perf stat ... -r 3 ...` répète trois fois et affiche la dispersion ; `task-clock` est le temps CPU effectif, `context-switches` doit rester faible sur un thread épinglé. Compare les trois runs, pas seulement la moyenne.
- `lscpu | grep -E 'Model name|MHz'` relève le modèle et les fréquences annoncées (souvent base/min/max) : ce sont des valeurs **déclaratives**, pas la fréquence observée sous charge.
- Le `turbostat` lancé dans un autre terminal doit être corrélé **au même moment** que le burn : note l'horodatage ou garde deux terminaux côte à côte. Après trente minutes, compare le début et la fin du débit, de `Bzy_MHz`, `Busy%`, `PkgWatt`, `Temp` et des compteurs de throttling.

**Test de stabilité** : lance une charge représentative (pas seulement de l'idle) pendant au moins trente minutes, idéalement plusieurs heures, avec surveillance de la fréquence, de la température, du throttling et des latences applicatives. Un système peut être stable à froid et throttler après 20 minutes. Prépare des alertes sur température, fréquence et throttling, et documente fréquence de base, turbo observé, température ambiante et refroidissement : sans ces éléments, une mesure de latence n'est pas reproductible.

> 💡 **Idée clé** : un système stable peut avoir une fréquence plus basse qu'un système qui turbo puis throttle, mais il produit des distributions de latence plus **étroites**. En HFT, la largeur de la distribution compte plus que le pic de fréquence.

---

## 7.6 Les pièges du module 7

| Piège | Réalité |
|---|---|
| « `performance` = fréquence maximale garantie » | turbo, PL1/PL2, température et microcode peuvent toujours réduire la fréquence |
| « `Avg_MHz` = fréquence d'exécution » | il inclut l'inactivité ; `Bzy_MHz` est la fréquence pendant les cycles actifs |
| « `scaling_cur_freq` = fréquence réelle » | c'est souvent une demande ou une estimation ; `turbostat` mesure `APERF`/`MPERF` |
| « Désactiver les C-states partout est toujours gagnant » | cela chauffe le paquet et peut déclencher du throttling ; limite-les aux cœurs critiques |
| « Un benchmark de 10 s suffit » | la limite de puissance et la thermique se voient après plusieurs minutes ; teste au moins 30 min |
| « Désactiver SMT est gratuit » | c'est un choix de débit, de sécurité et de topologie ; si SMT reste actif, isole les deux threads frères |
| « Les mitigations sont un coût inutile » | elles protègent des fuites réelles ; ne les désactive que sur un système dédié, avec décision écrite |
| « Je peux écrire un MSR pour aller plus vite » | une écriture MSR erronée peut figer la machine sans rollback à chaud |

---

## 🧠 Vérifie ta compréhension

1. Pourquoi la fréquence observée peut-elle différer de la fréquence demandée ? Quels facteurs la font varier ?

<details><summary>Voir la réponse</summary>

La fréquence dépend du governor, de HWP, du turbo (nombre de cœurs actifs, température, limites PL1/PL2/PPT), du throttling thermique et de la qualité du silicium. Un cœur seul peut atteindre une fréquence supérieure à celle de tous les cœurs chargés. Enfin, `scaling_cur_freq` n'est souvent qu'une demande ou une estimation : seule la mesure `APERF`/`MPERF` de `turbostat` donne la fréquence réelle.

</details>

2. Pourquoi un busy-poll réduit-il l'importance des C-states profonds, sans les rendre inutiles pour les autres cœurs ?

<details><summary>Voir la réponse</summary>

Un cœur qui poll reste actif en C0/C1 : il n'a pas de réveil depuis un sommeil profond, donc pas de latence de sortie ni de caches froids. Mais les autres cœurs (IRQ, noyau, autres services) bénéficient toujours des C-states pour économiser l'énergie et limiter la chaleur du paquet ; un thread non poll qui dort subit leur coût.

</details>

3. Pourquoi désactiver SMT peut-il améliorer la latence d'un cœur critique, et que faut-il vérifier si on le garde ?

<details><summary>Voir la réponse</summary>

Parce que SMT partage L1/L2, le TLB et les unités d'exécution entre threads frères : un thread frère non contrôlé crée de la contention et des fuites de cache. Si SMT est conservé, il faut isoler et contrôler les **deux** threads frères ou accepter la variabilité ; on ne laisse jamais un thread critique cohabiter avec un thread quelconque.

</details>

4. Pourquoi faut-il se méfier d'un serveur qui « turbo » au démarrage puis throttle sous charge ?

<details><summary>Voir la réponse</summary>

Parce que les limites de puissance et la température réduisent la fréquence soutenue : les mesures à froid ne représentent pas la charge continue, et la latence augmente quand la fréquence baisse. Il faut tester au moins 30 minutes avec une charge représentative et surveiller `Bzy_MHz`, `PkgWatt`, `Temp` et les compteurs `thermal_throttle`.

</details>

5. Que change `iommu=pt` et dans quel cas est-il utilisé ?

<details><summary>Voir la réponse</summary>

Il active l'IOMMU en mode passthrough : les traductions DMA des périphériques assignés utilisent une traduction d'identité, ce qui réduit le surcoût tout en gardant l'isolation. On l'utilise pour VFIO, DPDK, AF_XDP et l'assignation de périphériques, selon la plateforme et la politique de sécurité.

</details>

6. Pourquoi les mitigations CPU augmentent-elles le coût des appels système, et quelle est la bonne approche pour un système HFT ?

<details><summary>Voir la réponse</summary>

Parce que KPTI et les autres mitigations ajoutent du travail aux transitions utilisateur/noyau et aux changements de contexte. La bonne approche est de réduire les appels système sur le hot path, de garder les mitigations activées par défaut, et de n'évaluer une désactivation que sur un système strictement dédié avec analyse de risque documentée et mesure avant/après.

</details>

---

## ✅ Synthèse

- **Fréquence stable > fréquence maximale** : governor `performance`, turbo maîtrisé ou fréquence fixe, et surveillance du throttling.
- **P-states** : la fréquence dépend de la tension, du nombre de cœurs actifs, des limites de puissance et de la température ; `C × V² × f` explique pourquoi monter coûte cher.
- **C-states profonds = latence de réveil** : busy-poll ou limitation des C-states sur les cœurs critiques (C0/C1), C-states profonds conservés ailleurs pour l'énergie et la chaleur.
- **Mesure** : `turbostat` (`Bzy_MHz`, `Busy%`, `Avg_MHz`, `PkgWatt`, `Temp`) pour la fréquence réelle, `thermal_throttle` pour le throttling, `perf stat` (`cycles`/`ref-cycles`) en repli relatif.
- **SMT** partage les ressources : isole les deux threads frères ou désactive-le pour le critique.
- **BIOS/UEFI** fait partie de la configuration de performance et de sécurité : versionne, change un réglage à la fois, mesure, documente, exporte le profil avant modification.
- **Mitigations** : garde-les sauf décision de sécurité explicite et validée ; réduis plutôt les transitions et les appels système, et revalide après chaque mise à jour de microcode.
- **Rollback** : governor initial noté, `no_turbo` remis à `0`, options `max_cstate` ou `mitigations=off` retirées puis GRUB régénéré, profil BIOS par défaut restauré, aucune écriture MSR.

> ✅ **À retenir** : ce qui compte en HFT, c'est la fréquence **pendant le traitement de l'événement** et la **largeur de la distribution de latence**. Documente toujours la fréquence de base, le turbo observé, la température ambiante et le refroidissement.
