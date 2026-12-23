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

## 7.1 P-states, C-states et turbo

**P-state** (performance state) : couple fréquence/tension d'un cœur. Les états plus élevés (P0) sont les plus rapides et consomment plus. La fréquence n'est pas fixe : elle dépend du governor, du nombre de cœurs actifs, de la température, des limites de puissance (PL1/PL2, PPT/TDP) et de la qualité du silicium.

**C-state** (idle state) : état de veille d'un cœur ou d'un paquet. C0 = actif ; C1 = halt léger (réveil rapide) ; C2/C3/C6 = sommeil plus profond (réveil plus lent, économies d'énergie). Un cœur en C6 qui doit traiter une IRQ met plus de temps à se réveiller ; en busy-poll, il reste en C0/C1 et le réveil est immédiat, au prix d'une consommation élevée.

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

Pour fixer de façon persistante : `tuned` (profil personnalisé ou `latency-performance`), unités systemd `cpupower.service`, ou configuration du BIOS. Évitez les scripts ad hoc non versionnés : documentez la configuration dans votre dépôt d'exploitation et vérifiez-la après chaque mise à jour ou redémarrage.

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

`turbostat` nécessite des droits et un support MSR ; en VM, les informations peuvent être absentes ou non fiables. `perf stat` peut aider à voir la fréquence effective via `cycles`/`ref-cycles` (le rapport cycles/ref-cycles donne une indication de la fréquence relative, pas une valeur absolue).

**Test de stabilité** : lancez une charge représentative (pas seulement un idle) pendant plusieurs heures, avec surveillance de la fréquence, de la température, du throttling et des latences. Un système peut être stable à froid et throttler après 20 minutes. Prévoyez des alertes sur température/fréquence/throttling et un plan de remplacement ou de dégagement thermique.

## 7.6 Vérifiez votre compréhension

1. Pourquoi la fréquence observée peut-elle différer de la fréquence demandée ? Quels facteurs la font varier ?
2. Pourquoi un busy-poll réduit-il l'importance des C-states profonds, sans les rendre inutiles pour les autres cœurs ?
3. Pourquoi désactiver SMT peut-il améliorer la latence d'un cœur critique, et que faut-il vérifier si on le garde ?
4. Pourquoi faut-il se méfier d'un serveur qui « turbo » au démarrage puis throttle sous charge ?
5. Que change `iommu=pt` et dans quel cas est-il utilisé ?
6. Pourquoi les mitigations CPU augmentent-elles le coût des appels système, et quelle est la bonne approche pour un système HFT ?

**Éléments de réponse**

1. La fréquence dépend du governor, de HWP, du turbo (nombre de cœurs actifs, température, limites de puissance PL1/PL2/PPT), du throttling thermique et de la qualité du silicium ; un cœur seul peut atteindre une fréquence supérieure à tous les cœurs chargés.
2. Un cœur qui poll reste actif en C0/C1 et n'a pas de réveil depuis un sommeil profond ; mais les autres cœurs (IRQ, noyau, autres services) bénéficient toujours des C-states, et un thread non poll qui dort subit leur coût.
3. Parce que SMT partage L1/L2, TLB et unités d'exécution entre threads frères ; un thread frère non contrôlé crée de la contention et des fuites de cache. Si SMT est conservé, il faut isoler et contrôler les deux threads frères ou accepter la variabilité.
4. Parce que les limites de puissance et la température réduisent la fréquence soutenue ; les mesures à froid ne représentent pas la charge continue, et la latence augmente quand la fréquence baisse.
5. Il active l'IOMMU en mode passthrough : les traductions DMA utilisent l'identité pour les périphériques assignés, ce qui réduit le surcoût tout en gardant l'isolation ; utilisé pour VFIO, DPDK, AF_XDP et l'assignation de périphériques, selon la plateforme et la politique de sécurité.
6. Parce que KPTI et les autres mitigations ajoutent du travail aux transitions utilisateur/noyau et aux changements de contexte ; la bonne approche est de réduire les appels système sur le hot path, de garder les mitigations activées par défaut, et de n'évaluer une désactivation que sur un système strictement dédié avec analyse de risque documentée.

> **À retenir**
> - **Fréquence stable > fréquence maximale** : préférez un governor `performance`, un turbo maîtrisé ou une fréquence fixe, et surveillez le throttling.
> - **C-states profonds** = latence de réveil ; busy-poll ou limitation des C-states sur les cœurs critiques.
> - **SMT** partage les ressources : isolez les deux threads frères ou désactivez-le pour le critique.
> - **BIOS/UEFI** fait partie de la configuration de performance et de sécurité : versionnez, mesurez, documentez.
> - **Gardez les mitigations** sauf décision de sécurité explicite et validée ; réduisez plutôt les transitions.
