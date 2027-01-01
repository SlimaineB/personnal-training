# Module 7 : Sécurité, supply chain et chaîne d'outils

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

La mémoire sûre de Rust ne protège ni d'une dépendance malveillante, ni d'une erreur de logique, ni d'un secret journalisé, ni d'un script de build compromis. Un projet Rust moderne est un assemblage de dizaines ou de centaines de crates, de proc-macros et de workflows CI : chaque maillon est une surface d'attaque. Ce module adopte une posture d'audit : connaître les menaces, réduire et verrouiller les dépendances, écrire du code qui résiste aux entrées hostiles, et rendre la chaîne de livraison traçable.

## 2. L'intuition

> **À retenir**
> - La sûreté mémoire ne couvre ni les dépendances, ni la logique, ni les secrets, ni la chaîne de build.
> - Verrouillez (`--locked`), auditez (`audit`, `deny`, revue des `build.rs`) et réduisez le graphe.
> - Validez et bornez toute entrée avant d'allouer, décoder ou récurser ; protégez les secrets.
> - CI : format, lint, tests, audit, fuzzing/Miri ciblés, artefacts reproductibles et signés.

## 3. La construction mentale

![Carte du chapitre : Module 7 : Sécurité, supply chain et chaîne d'outils](assets/parcours/07-securite-supply-chain.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Menaces sur un projet Rust**
- **Dépendances et build : verrouiller, auditer, réduire**
- **Écrire du code sûr face à des entrées hostiles**
- **CI/CD, build reproductible et réponse à incident**

## 4. Le mécanisme réel

<!-- CONCEPT:supply-chain-sbom -->

### Menaces sur un projet Rust

**Définitions.** La **chaîne d'approvisionnement** (supply chain) regroupe les dépendances, outils, scripts de build, registres, caches et workflows qui produisent un artefact ; une faille dans un maillon compromet le binaire final. Le **typosquatting** consiste à publier un crate au nom proche d'un crate populaire (`serde_json` vs `serde_jason`) pour piéger une faute de frappe. Une version **yankée** n'est plus proposée aux nouvelles résolutions mais reste utilisable par les lockfiles existants. La **feature unification** fusionne les features demandées par plusieurs dépendances pour un même build : une feature activée par un voisin peut élargir le code compilé de manière inattendue. Un **build.rs** est un script exécuté à la compilation avec les droits de l'utilisateur ou du runner CI ; une **proc-macro** s'exécute dans le compilateur et peut lire des fichiers, lancer des processus ou exfiltrer des données.

**Analogie.** Un projet est une **cuisine de traiteur** qui livre des repas à des clients. Les crates sont les fournisseurs, `Cargo.lock` est le bon de commande exact, `build.rs` est un livreur qui entre dans la cuisine pendant la préparation, et le SBOM est la liste des lots servis. Une serrure sur la porte d'entrée ne sert à rien si un fournisseur compromis ajoute un ingrédient pendant la cuisson : il faut contrôler les fournisseurs, les livraisons et la traçabilité des plats sortis.

**Menaces typiques.** Un mainteneur de dépendance voit son compte compromis et publie une version malveillante ; une dépendance tire une dépendance transitive vulnérable ; un `build.rs` lit des variables d'environnement contenant un jeton CI ; un cache CI empoisonné réutilise un artefact non relu ; une feature « all » active une bibliothèque native fragile ; un avis RustSec concerne une crate utilisée en profondeur ; un registre miroir ou un dépôt Git non épinglé change sous vos pieds. Les dépendances ne sont pas seulement du code : ce sont des personnes, des comptes, des scripts et des artefacts.

**Surface d'attaque.** Les données externes (réseau, fichiers, CLI, FFI) sont évidemment hostiles, mais la chaîne de build l'est aussi : un crate de développement n'est pas compilé dans le binaire final, mais son `build.rs` s'exécute pendant les tests et la CI. Les secrets (jetons, clés) fuient par les logs, les variables d'environnement affichées, les core dumps, les messages d'erreur ou les copies mémoire non effacées. Une attaque par déni de service peut venir d'une entrée qui déclenche une allocation disproportionnée (longueur 32 bits annoncée avant tout contenu, JSON imbriqué profondément, bombe zip 1000:1) ou une récursion non bornée.

**Pièges.** Croire qu'un crate très téléchargé est automatiquement sûr ; croire que `Cargo.lock` rend une dépendance inoffensive ; croire que Rust protège des injections, des autorisations manquantes ou des failles cryptographiques. Le `--locked` fige les versions, pas leur contenu : une version peut être yankée ou un dépôt Git peut être réécrit si la source n'est pas épinglée par commit.

### Dépendances et build : verrouiller, auditer, réduire

**Définitions et outils.** `Cargo.lock` enregistre les versions exactes et les sommes de contrôle ; `--locked` fait échouer Cargo si le build devait modifier le lockfile, ce qui garantit que la CI teste exactement les versions relues. Les **avis RustSec** sont une base de vulnérabilités connues dans les crates ; `cargo audit` compare le lockfile aux avis et signale aussi les versions yankées. `cargo deny` applique une politique configurable dans `deny.toml` (avis, licences autorisées, sources, versions multiples, doublons). `cargo vet` et `cargo crev` organisent des attestations de revue humaine des dépendances. `cargo tree` affiche le graphe réel avec les features et les versions multiples.

**Analogie.** `cargo tree -d` est le **plan des fournisseurs** : il révèle qu'une même marchandise arrive en trois versions incompatibles, chacune tirant ses propres sous-traitants. `cargo audit` compare la liste des lots livrés aux rappels de sécurité publiés ; il ne voit que ce qui est déjà connu et publié, pas une porte dérobée inédite.

| Geste | But | Limite |
|---|---|---|
| `cargo tree -d` | repérer les versions multiples | ne juge pas la qualité |
| `cargo audit` | avis RustSec et versions yankées | ne voit que le publié |
| `cargo deny check` | politique licences/sources/avis | dépend de la configuration |
| `cargo vet` / `crev` | revue humaine attestée | coût de maintien |
| revue de `build.rs` | détecter scripts hostiles | manuelle, chronophage |
| `cargo metadata` | inventaire exact des crates | pas une évaluation de risque |

**Politique de dépendances.** Minimisez le nombre de crates et préférez les bibliothèques bien maintenues, à licence compatible et à historique lisible. Épinglez les sources Git par commit (`rev = "..."`) et vérifiez les registres miroirs. Auditez les `build.rs` et les proc-macros des dépendances critiques, ou remplacez-les par une alternative sans script. Révisez les mises à jour par lots plutôt qu'une par jour : c'est plus efficace et cela limite les surprises. Utilisez `--locked` en CI et dans les builds reproductibles. Pour les dépendances internes, un workspace et une politique de propriété claire réduisent l'inventaire.

**Feature unification.** Les features Cargo sont **additives** : activer une feature ne peut qu'ajouter du code ou des dépendances. Par conséquent, une feature demandée par une dépendance transitive s'applique à votre build. Auditez avec `cargo tree -e features` les features réellement actives, en particulier celles qui activent du code natif, du réseau ou de l'`unsafe`. Ne concevez pas vos propre features de manière à casser la compilation si deux d'entre elles sont actives en même temps.

**Pièges.** Un `cargo audit` vert ne signifie pas « aucune vulnérabilité », seulement « aucune connue dans la base ». Un avis peut concerner une fonctionnalité que vous n'utilisez pas : lisez la portée, ne mettez pas à jour aveuglément. Un lockfile jamais mis à jour accumule des versions obsolètes ; un lockfile mis à jour sans revue laisse entrer du code neuf. Ne commitez jamais de jeton dans `.cargo/config.toml`.

### Écrire du code sûr face à des entrées hostiles

**Validation aux frontières.** Toute donnée externe doit être validée avant d'être utilisée pour dimensionner une allocation, indexer, décoder ou lancer une récursion. Définissez des bornes explicites : taille maximale de message (par exemple 1 Mio), longueur maximale de chaîne, profondeur maximale d'imbrication (par exemple 32), nombre maximal d'éléments. Refusez tôt avec une erreur typée. **Ne faites jamais confiance à une longueur annoncée** : un en-tête qui dit « 4 milliards d'octets » ne doit pas provoquer `Vec::with_capacity(4_000_000_000)` avant d'avoir lu le contenu ; allouez par blocs plafonnés ou utilisez `try_reserve` pour transformer l'échec d'allocation en erreur.

**Bombes de désérialisation.** Un format autorisant la récursion (JSON, XML, structures arborescentes) peut provoquer un débordement de pile ; un format de compression peut se décompresser avec un ratio énorme ; un texte peut contenir des millions de délimiteurs. Limitez la profondeur, la taille décompressée, le nombre de tokens et le temps de traitement. Un parseur zéro-copie reste vulnérable s'il accepte une entrée de 10 Gio.

**Secrets.** Un secret (mot de passe, clé, jeton) ne doit apparaître ni dans les logs, ni dans `Debug`, ni dans les messages d'erreur, ni dans les variables d'environnement exposées au build. `secrecy` masque le `Debug` et restreint l'accès explicite (`expose_secret`) ; `zeroize` efface la mémoire à la destruction. Attention : `String` et `Vec` peuvent être réalloués et laisser des copies ; `zeroize` fonctionne sur les buffers que vous contrôlez. Les secrets ne doivent pas être passés en arguments de ligne de commande (visibles dans `ps`) ; utilisez un fichier ou un descripteur. Prévoyez la rotation et ne réutilisez jamais un secret entre environnements.

**Cryptographie applicative.** Utilisez des bibliothèques éprouvées (`RustCrypto`, `ring`, wrappers audités) plutôt que d'écrire votre propre primitive. Un **AEAD** (chiffrement authentifié avec données associées, par exemple AES-GCM ou ChaCha20-Poly1305) chiffre et authentifie en même temps. Un **nonce** ne doit jamais être réutilisé avec la même clé : utilisez un compteur unique ou un nonce aléatoire de taille suffisante (par exemple 96 bits pour AES-GCM) et documentez la stratégie. Les mots de passe se stockent avec une fonction de dérivation lente (Argon2id, scrypt, bcrypt), jamais avec un simple hachage rapide. Comparez les secrets en temps constant (`subtle`), pas avec `==` qui peut fuiter par le temps d'exécution.

**Débordements et paniques.** En release, les débordements d'entiers enveloppent ; si une longueur ou un index peut déborder, utilisez `checked_add`/`checked_sub`, `try_into` et des bornes explicites. Une panique dans un handler de requête peut être acceptable si elle est isolée, mais une panique dans une bibliothèque ou à travers une FFI ne l'est pas. Enfin, les erreurs doivent être **génériques côté client** et **détaillées côté journal** : ne renvoyez pas une trace de pile ou un chemin de fichier à un attaquant.

**Pièges.** Valider après avoir alloué ; utiliser `unwrap()` sur un `parse()` d'entrée ; journaliser un corps de requête contenant des données personnelles ou des jetons ; implémenter un « chiffrement maison » ; réutiliser un IV/nonce ; comparer des tokens avec `==` ; oublier que le mode debug peut afficher des structures entières. Enfin, les tests de sécurité doivent inclure des cas hostiles (taille maximale, profondeur maximale, UTF-8 invalide, chaîne sans terminateur) et pas seulement des cas nominaux.

### CI/CD, build reproductible et réponse à incident

**Définitions.** Un **build reproductible** produit les mêmes octets à partir des mêmes entrées, options et versions d'outils ; on le vérifie en comparant les empreintes (hashes) de deux builds indépendants. Un **SBOM** (Software Bill of Materials) est l'inventaire des composants et de leurs versions. La **provenance** (par exemple SLSA) atteste du dépôt, du commit et du workflow qui ont produit un artefact ; les signatures (Sigstore/cosign) lient un artefact à une identité. Un **cache CI** réutilise des compilations ou des téléchargements ; s'il est partagé ou empoisonné, il peut injecter du code.

**Pipeline minimal.** À chaque changement : `cargo fmt --check` ; `cargo clippy --all-targets -- -D warnings` ; `cargo test --locked` ; `cargo audit` et `cargo deny check` ; pour les zones sensibles, fuzzing court, Miri et sanitizers ; construction avec `--locked --release` et options de reproductibilité documentées ; génération d'un SBOM et signature de l'artefact. Les secrets CI doivent être limités aux jobs qui en ont besoin, avec des permissions minimales et sans exposition aux pull requests non fiables. Les actions et images doivent être épinglées par digest ou commit, pas par tag mouvant.

**Reproductibilité.** Fixez la chaîne d'outils (`rust-toolchain.toml` avec une version et des composants précis), le lockfile, les variables d'environnement pertinentes et le répertoire de build. Évitez les chemins absolus et les dates injectées dans le binaire ; si la date de build est nécessaire, passez-la par une variable contrôlée. Vérifiez la reproductibilité par un second build dans un conteneur propre, pas dans le même cache.

**Réponse à un avis de sécurité.** Identifiez la version et la fonctionnalité concernées, la portée réelle dans votre graphe (`cargo tree -i crate`), les conditions d'exploitation et les atténuations possibles. Décidez : mise à jour, rétrogradation, désactivation de feature, correctif local documenté avec échéance. Testez le changement, déployez avec un retour arrière prévu, puis mettez à jour le lockfile et la documentation. N'improvisez pas un correctif cryptographique sous pression : isolez l'incident, limitez l'exposition et communiquez.

**TP d'audit.** Prenez un projet réel ou fourni, produisez un rapport structuré : inventaire des dépendances et versions multiples, résultats d'`audit`/`deny`, revue des `build.rs` et proc-macros, features actives, entrées non validées, secrets potentiels, état de la CI, reproductibilité, plan de remédiation priorisé. La checklist détaillée se trouve dans les annexes du cours.

**Pièges.** Un pipeline vert ne garantit pas l'absence de faille ; il garantit que les contrôles prévus ont passé. Un artefact signé peut avoir été construit depuis un code compromis : la signature prouve l'origine, pas l'innocuité. Un cache partagé entre branches ouvre la porte à l'empoisonnement. Enfin, ne stockez pas les journaux de build contenant des secrets : nettoyez les variables et les sorties.

## 5. L'application

**Objectifs du chapitre**

- Sécuriser la chaîne de build et les dépendances : Cargo.lock, audit, licences, vulnérabilités, crates malveillantes, build scripts.
- Écrire du code Rust résistant : validation des entrées, gestion des secrets, crypto via bibliothèques éprouvées, erreurs sûres, permissions.
- Utiliser les outils : `cargo audit`, `cargo deny`, `cargo vet`/`cargo crev`, `cargo fuzz`, Miri, sanitizers, Clippy, `cargo-geiger`.
- Organiser la CI/CD : builds reproductibles, tests multi-cibles, SBOM, signatures, déploiement minimal.
- Comprendre les menaces spécifiques à Rust et les limites des outils.
- Réaliser l'audit de sécurité d'un projet (lien avec le TP 6).

**Mise en pratique guidée**

- **7.5 TP associé : Audit complet (TP 6, Module 8)** — Sécuriser la chaîne de build et les dépendances : Cargo.lock, audit, licences, vulnérabilités, crates malveillantes, build scripts.

## 6. La vérification

1. Pourquoi `Cargo.lock` est-il important pour les applications, et pourquoi `--locked` en CI ?
2. Pourquoi un `build.rs` est-il une surface d'attaque, et comment limiter le risque ?
3. Pourquoi `cargo audit` ne suffit-il pas à garantir la sécurité ?
4. Pourquoi ne faut-il jamais implémenter sa propre crypto, et que vérifier dans une bibliothèque crypto ?
5. Pourquoi la désérialisation peut-elle provoquer un déni de service, et comment s'en protéger ?

<details>
<summary>Réponses</summary>

1. Parce qu'il fixe les versions exactes des dépendances transitives, assurant des builds reproductibles et évitant qu'une mise à jour surprenante introduise une régression ou une vulnérabilité
    - `--locked` échoue si le lock n'est pas à jour ou si Cargo devrait le modifier, garantissant que la CI teste exactement les versions verrouillées.

2. Parce qu'il s'exécute à la compilation avec les droits de l'utilisateur/CI et peut exécuter du code arbitraire, lire des secrets, écrire des fichiers, accéder au réseau
    - Limitez les dépendances qui en contiennent, auditez-les, isolez la CI, minimisez les secrets et utilisez des environnements éphémères.

3. Parce qu'il ne connaît que les avis publiés dans la base RustSec :
    - Une vulnérabilité non encore signalée, une crate malveillante, un bug logique, un `unsafe` incorrect ou une mauvaise configuration ne sont pas détectés.

4. Parce que la crypto est facile à mal implémenter (nonces, padding, constant-time, aléa, side-channels) et que les erreurs sont souvent invisibles
    - Utilisez des bibliothèques éprouvées, vérifiez les versions/avis, l'usage correct des API (AEAD, RNG cryptographique, gestion des nonces/clés), les tests et la documentation.

5. Parce qu'une entrée peut demander des allocations énormes, une récursion profonde, des structures complexes ou un temps de calcul excessif :
    - Limitez les tailles/profondeur, utilisez des lecteurs bornés, validez avant d'allouer, configurez des timeouts et des limites de ressources, testez avec fuzzing.


> **À retenir**
> - **La sûreté mémoire de Rust ne protège pas des dépendances, de la logique, des secrets ni de la chaîne de build.**
> - **`Cargo.lock` + `--locked`, `cargo audit`/`deny`, revue des `build.rs`/proc-macros, SBOM et builds reproductibles.**
> - **Crypto éprouvée, validation aux frontières, moindre privilège, pas de secrets dans les logs/core.**
> - **CI : fmt, clippy, tests, audit, fuzzing/Miri/sanitizers pour les zones sensibles, artefacts signés.**

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Sécuriser la chaîne de build et les dépendances : Cargo.lock, audit, licences, vulnérabilités, crates malveillantes, build scripts.
> - Écrire du code Rust résistant : validation des entrées, gestion des secrets, crypto via bibliothèques éprouvées, erreurs sûres, permissions.
> - Utiliser les outils : `cargo audit`, `cargo deny`, `cargo vet`/`cargo crev`, `cargo fuzz`, Miri, sanitizers, Clippy, `cargo-geiger`.
> - Organiser la CI/CD : builds reproductibles, tests multi-cibles, SBOM, signatures, déploiement minimal.
> - Comprendre les menaces spécifiques à Rust et les limites des outils.
> - Réaliser l'audit de sécurité d'un projet (lien avec le TP 6).

**Durée** : 4 h · **Prérequis** : Modules 1-6.

## 7.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir créer un projet Cargo, lire un `Cargo.toml` et lancer `cargo build`, `cargo test` et `cargo tree`. Les notions de CI, de conteneur et de variables d'environnement sont utiles pour la seconde moitié du module.

Avant d'auditer un projet, fixez ces mots :

- **Chaîne d'approvisionnement (supply chain)** : ensemble des dépendances, outils, scripts de build, registres et workflows qui produisent un artefact. Une faille dans un maillon compromet le binaire final.
- **`Cargo.lock` / `--locked`** : le lockfile fige les versions exactes ; `--locked` échoue si Cargo devrait le modifier, ce qui garantit que la CI teste exactement les versions relues.
- **Avis RustSec / `cargo audit`** : base de vulnérabilités connues dans les crates ; `audit` compare le lockfile aux avis, mais ne voit que ce qui est publié.
- **`cargo deny`** : politique configurable (avis, licences, sources, versions multiples) dans `deny.toml`.
- **Yank / typosquatting** : une version yankée n'est plus proposée aux nouvelles résolutions ; le typosquatting publie un nom proche d'un crate populaire.
- **`build.rs` / proc-macro** : code exécuté pendant la compilation avec les droits de l'utilisateur ou du runner CI ; surface d'attaque majeure.
- **Feature unification** : les features Cargo sont additives et fusionnées pour un même build ; une feature activée par une dépendance peut en activer une autre chez un voisin.
- **`cargo vet` / `cargo crev`** : curation et attestations de revue humaine des versions de dépendances.
- **SBOM / provenance** : inventaire des composants et preuve du commit/workflow ayant produit un artefact (SLSA, signatures Sigstore).
- **Build reproductible** : mêmes entrées et mêmes options produisent les mêmes octets, vérifiable par comparaison de hashes.
- **DoS / bombe de désérialisation** : entrée qui provoque une allocation, une récursion ou un temps de calcul disproportionné (longueur 32 bits, JSON profond, zip qui se décompresse 1000:1).
- **Secret / `zeroize` / `secrecy`** : valeur sensible qui ne doit pas apparaître dans les logs, l'environnement, les core dumps ou les copies mémoire ; `zeroize` efface, `secrecy` masque `Debug` et restreint l'accès.
- **AEAD / nonce** : chiffrement authentifié (AES-GCM, ChaCha20-Poly1305) ; un nonce ne doit jamais être réutilisé avec la même clé.

**Analogie** : un projet Rust est une **cuisine de traiteur** qui livre des repas à des clients. Les crates sont les fournisseurs, `Cargo.lock` est le bon de commande exact, `build.rs` est un livreur qui entre dans la cuisine pendant la préparation, et le SBOM est la liste des lots servis. Une serrure sur la porte d'entrée ne sert à rien si un fournisseur compromis ajoute un ingrédient pendant la cuisson : il faut contrôler les fournisseurs, les livraisons et la traçabilité des plats sortis.

```text
développeur ──▶ Cargo.toml/Cargo.lock ──▶ registre / dépôt Git
                                             │
                                    build.rs + proc-macros
                                             ▼
CI (runner, secrets, cache) ──▶ compilation ──▶ binaire + SBOM + signature
                                                   │
                                                   ▼
                                      déploiement (moindre privilège)
```

Une application Rust dépend de dizaines ou centaines de crates, chacune avec ses propres dépendances, scripts de build et macros procédurales. La **supply chain** ne se limite donc pas aux vulnérabilités connues : un crate peut être malveillant, un mainteneur peut être compromis, une version peut changer de comportement, et un `build.rs` ou une macro procédurale s'exécute pendant la compilation avec accès au système de fichiers et au réseau selon l'environnement. Le fichier `Cargo.lock` fixe les versions exactes ; encore faut-il l'auditer et le mettre à jour volontairement.

Les outils complètent cette lecture : `cargo audit`/`cargo deny` signalent les avis et les licences, l'analyse de dépendances montre l'arbre, la curation et les délais d'adoption réduisent le risque de typosquatting ou de version piégée, et l'épinglage par hash/commit est utile pour les dépôts critiques. Les tests de sécurité ne suffisent pas : **fuzzing** cherche des crashs et des invariants, Miri/sanitizers cherchent les erreurs mémoire et de concurrence, et les tests de propriétés vérifient des comportements. La cryptographie doit venir de bibliothèques éprouvées, avec des clés gérées hors du code.

Enfin, la chaîne de build fait partie du périmètre : CI, runners, caches, secrets, publication, signatures. Une dépendance compromise dans un job qui détient un jeton de publication peut transformer une bibliothèque en porte d'entrée. Le module relie donc **choix des dépendances**, **outillage de vérification**, **gestion des secrets** et **séparation des identités** dans une même démarche de moindre privilège.

## 7.1 Menaces sur un projet Rust

Rust élimine de nombreuses classes de bugs (débordements mémoire, UAF, data races en code sûr), mais pas :

- **dépendances compromises** : typosquatting, mainteneur malveillant, compte piraté, `build.rs` exécutant du code à la compilation, proc-macros malveillantes ;
- **vulnérabilités dans les dépendances** (crates C/C++ via FFI, bibliothèques crypto, parseurs) ;
- **logique applicative** : validation insuffisante, autorisation, injection, désérialisation, courses logiques, déni de service ;
- **`unsafe`/FFI** : UB, fuites, contournement des invariants ;
- **secrets** : dans le code, les logs, les variables d'environnement, les binaires, les core dumps ;
- **chaîne d'outils** : toolchain compromise, `rustup`/plugins, registre, build non reproductible, artefacts non signés ;
- **déploiement** : conteneur sur-privilégié, images de base vulnérables, ports exposés, fichiers de config faibles.

Le code sûr réduit la surface mais ne remplace pas la revue de sécurité, les tests et le durcissement.

## 7.2 Dépendances et build

**Cargo.lock** : pour les applications (binaires), committez `Cargo.lock` et utilisez `--locked` en CI pour garantir des versions exactes. Pour les bibliothèques, `Cargo.lock` n'est pas publié/consommé de la même manière, mais l'audit des dépendances reste nécessaire. Épinglez les versions (`=x.y.z` seulement si nécessaire), évitez les dépendances inutiles, préférez les crates maintenues et à surface réduite.

**`cargo audit`** : compare `Cargo.lock` aux avis (RustSec Advisory Database) et signale les vulnérabilités connues ; intégrez-le en CI, avec une politique pour les exceptions (`audit.toml`). Il ne détecte que les avis connus : absence de vulnérabilité signalée ≠ sûreté.

**`cargo deny`** : politique complète : avis (advisories), licences autorisées/interdites, sources autorisées (registre, git), doublons de versions, dépendances inutilisées ; configuration dans `deny.toml`. Utile en CI pour bloquer les régressions de licence/sécurité.

Un `deny.toml` minimal, prêt à adapter, ressemble à ceci :

```toml
[advisories]
yanked = "deny"
ignore = [
    # "RUSTSEC-2024-0000", # exception datée et justifiée dans la revue
]

[licenses]
allow = ["MIT", "Apache-2.0", "BSD-3-Clause", "ISC", "Unicode-3.0"]
confidence-threshold = 0.93

[bans]
multiple-versions = "warn"
wildcards = "deny"

[sources]
unknown-registry = "deny"
unknown-git = "deny"
allow-registry = ["https://github.com/rust-lang/crates.io-index"]
```

Vérifiez les versions de commandes : selon la version de `cargo-deny`, certaines clés ont changé de table ou de nom (`yanked`, `multiple-versions`, `sources`). Lancez localement les commandes suivantes et corrigez d'abord les erreurs, pas les avertissements que vous ne comprenez pas :

```bash
cargo deny check advisories licenses bans sources
cargo audit --deny warnings
cargo tree -d
cargo tree -i openssl-sys
cargo metadata --format-version 1 --no-deps > metadata.json
```

**Lecture pas à pas des commandes.** `cargo deny check advisories licenses bans sources` applique chaque section de `deny.toml` au graphe résolu : un avis non ignoré, une licence hors liste ou un registre inconnu fait échouer la commande. `cargo audit --deny warnings` fait de même pour RustSec seul et transforme les avertissements en code de sortie non nul pour la CI. `cargo tree -d` liste les crates présentes en plusieurs versions ; deux versions de `ring` ou `tokio` signifient deux copies à patcher. `cargo tree -i openssl-sys` répond à « qui tire cette dépendance ? » et permet de voir si c'est une dépendance de build, de dev ou de production. `cargo metadata` exporte le graphe et les manifestes pour un outil de SBOM. En cas d'échec, corrigez d'abord `Cargo.lock` ou la politique, puis relancez ; ne mettez pas un `ignore` sans justification datée.

`cargo audit` et `cargo deny` lisent le graphe de dépendances résolu dans `Cargo.lock` ; ils ne voient pas les dépendances systèmes (OpenSSL, glibc, bibliothèques C liées), les outils de build, ni le code de votre propre projet. Un `cargo tree -i <crate>` permet de savoir pourquoi une dépendance vulnérable est présente et si elle est réellement compilée dans la cible de production ; une dépendance de développement exposée uniquement aux tests n'a pas le même risque qu'une dépendance runtime, mais elle reste une surface d'attaque pour la CI si un `build.rs` ou une proc-macro s'exécute. Enfin, les avis RustSec ont parfois des délais de publication et des faux positifs ; documentez les exceptions dans `deny.toml` avec une date de revue et un propriétaire, et ne laissez pas une liste d'`ignore` grossir sans contrôle.

**`cargo vet`/`cargo crev`** : vérification/attestation de revue des dépendances (qui a audité quelle version) ; utile pour les organisations qui doivent justifier leur chaîne de dépendances. Coût de maintenance, à adapter à la criticité du projet.

**Build scripts (`build.rs`) et proc-macros** : ils s'exécutent **à la compilation** avec les droits de l'utilisateur et peuvent lancer du code arbitraire, télécharger des ressources, lire des variables d'environnement. Limitez les dépendances qui en contiennent, lisez-les, préférez `cargo-vet`/revue pour les crates sensibles, et en CI utilisez un environnement isolé/éphémère avec des secrets minimaux. `cargo-geiger` compte les usages d'`unsafe` dans les dépendances (indice, pas verdict).

**Registre et sources** : utilisez le registre officiel (crates.io) et un miroir/vendor contrôlé si nécessaire (`cargo vendor`, `[source]` configuré), surtout pour les builds hors ligne/reproductibles. Vérifiez les noms de crates (typosquatting), les mainteneurs, l'activité et le dépôt source. Les dépendances git doivent être épinglées par révision (`rev`), pas par branche.

**SBOM** : générez un inventaire des composants (`cargo cyclonedx`/`cargo sbom` selon outils, `cargo metadata`) avec les versions, licences et hashes ; stockez-le avec l'artefact pour la réponse aux incidents.

### 7.2.1 Lire l'arbre réel : features, versions multiples et portée

Le manifeste ne montre que les dépendances directes ; ce qui est compilé est la fermeture transitive. Une crate qui déclare 15 dépendances directes en embarque couramment 150 à 250, et chaque dépendance apporte son propre `build.rs`, ses proc-macros et ses features. Les features Cargo sont **additives et unifiées** pour une compilation donnée : si un crate active `rustls-tls` sur un client HTTP et qu'un autre active `native-tls`, les deux piles TLS peuvent être compilées et liées, avec leurs racines de certificats et leur code cryptographique. `default-features = false` réduit la surface, mais seulement si vous réactivez explicitement le strict nécessaire et vérifiez avec `cargo tree -e features` ce qui reste actif.

Trois lectures complètent l'audit. `cargo tree -d` montre les **versions multiples** d'une même crate : deux versions de `syn`, `tokio` ou `ring` signifient deux copies compilées, deux surfaces à mettre à jour et parfois des types incompatibles entre bibliothèques. `cargo tree -i <crate>` remonte les parents d'une dépendance vulnérable et indique si elle est tirée par une dépendance de développement, une cible `cfg(windows)` ou le chemin de production. `cargo tree --edges normal` exclut les dépendances de build et de test pour voir ce qui est réellement lié au binaire ; attention toutefois, une dépendance de build s'exécute pendant la compilation et reste critique pour la CI. Sur un service qui embarque 30 dépendances directes et 300 transitives, une seule mise à jour de `Cargo.lock` peut changer des dizaines de versions : relisez le diff du lockfile en revue, pas seulement `Cargo.toml`.

Le diagnostic d'un avis RustSec suit ce chemin : identifier la version touchée dans `Cargo.lock`, vérifier avec `cargo tree -i` quel parent l'impose et si l'arête est normale, build ou dev, puis vérifier si la fonctionnalité vulnérable est activée. Une dépendance transitive peut être absente de la cible de production (`--target x86_64-unknown-linux-gnu`) tout en restant présente dans le lockfile ; cela change la priorité, pas la nécessité de documenter et de planifier la mise à jour. À l'inverse, une dépendance de dev qui s'exécute en CI sur des runners avec secrets reste une surface d'attaque.

### 7.2.2 Confiance, registre et curation des dépendances

crates.io garantit qu'une version publiée n'est pas modifiée a posteriori (elle peut seulement être retirée de l'index par un *yank* pour les nouvelles résolutions), donc le contenu d'une version épinglée est stable ; le risque se déplace vers les **nouvelles versions** et la **prise de contrôle** d'un mainteneur ou d'un compte. Un attaquant peut publier une version malveillante d'un crate existant, ajouter un `build.rs` ou une proc-macro à une mise à jour mineure, ou créer un nom proche d'un crate populaire (typosquatting, suffixe `-rs`, variantes). Le délai d'adoption et la lecture du changelog réduisent ce risque, mais ne remplacent pas une politique : version épinglée dans le lockfile, mise à jour groupée et testée, revue des nouveaux `build.rs` et proc-macros, et liste blanche des sources.

Une source peut aussi être détournée par configuration : un `.cargo/config.toml` versionné peut remplacer crates.io par un miroir ou un registre alternatif (`replace-with`, `registries`). Un dépôt ou une PR qui modifie cette configuration peut faire télécharger du code arbitraire à la CI ; revoyez ce fichier comme un fichier d'exécution, pas comme un réglage anodin. Pour les dépendances Git, épinglez un `rev` (SHA) et non une branche ; pour les builds hors ligne, `cargo vendor` copie les sources avec un `.cargo-checksum.json` vérifié par Cargo. `cargo deny` peut restreindre les registres autorisés (`[sources]`), et une revue du diff de `.cargo/config.toml` fait partie des contrôles de PR.

`cargo vet` et `cargo crev` formalisent la **curation** : ils enregistrent qui a revu quelle version et avec quel niveau de confiance (`safe-to-deploy`, `safe-to-run`, exemptions, audits). Ils ne rendent pas une dépendance sûre ; ils rendent la décision auditable et obligent à traiter les changements de version. Le coût est humain et proportionnel au nombre de dépendances : commencez par les crates qui traitent les entrées, les secrets ou l'`unsafe`, utilisez les audits publiés par d'autres organisations quand vous leur faites confiance, et revoyez les exemptions à échéance. Les outils comme `cargo-geiger` donnent un indice de surface, pas un verdict : une crate sans `unsafe` peut avoir une faille logique, et une crate crypto réputée en contient pour de bonnes raisons.

Enfin, `cargo install` en CI installe du code qui s'exécute avec les droits du job : épinglez la version et utilisez `--locked`, ou installez depuis un artefact vérifié. Les actions de workflow et les outils de build font partie de la même chaîne de confiance que les dépendances du projet.

## 7.3 Écrire du code sûr

**Validation aux frontières** : validez toutes les entrées externes (réseau, fichiers, CLI, variables d'environnement, désérialisation) : tailles maximales, encodages, types, plages, nombre d'éléments, profondeur de structures imbriquées (éviter le stack overflow/DoS), timeouts. Utilisez des types qui représentent les invariants (newtypes, enums, `TryFrom`) plutôt que de revalider partout. Ne faites pas confiance aux données même internes si elles viennent d'un autre service.

**Désérialisation** : `serde` est sûr par défaut mais peut être un vecteur de DoS (structures profondes, allocations massives, `deny_unknown_fields` selon les cas, tailles limites, `serde_json` avec `StreamDeserializer`/bounded reader). Pour les formats binaires, validez les longueurs avant d'allouer ; attention aux crates qui allouent selon une taille fournie par l'entrée. `#[serde(deny_unknown_fields)]` peut aider à la validation stricte ; désactivez les features inutiles.

**Crypto** : n'implémentez pas de crypto vous-même ; utilisez des bibliothèques éprouvées (`RustCrypto` pour les primitives, `ring`, `aws-lc-rs`, `rustls` pour TLS, `libsodium`/`sodiumoxide` pour des constructions de haut niveau) avec des API sûres (AEAD, `rand`/`getrandom` pour l'aléa cryptographique, pas `rand` par défaut sans `OsRng`). Vérifiez les versions, les avis, les usages (nonce unique, clés, rotation), et ne réutilisez jamais un nonce. Pour les mots de passe, utilisez Argon2/scrypt/PBKDF2 avec paramètres recommandés, pas un hash rapide.

**Secrets** : ne les journalisez jamais ; utilisez des types qui ne les affichent pas en `Debug`/`Display` (newtype avec `Debug` redacted), chargez-les depuis des sources sûres (variables d'environnement avec prudence, fichiers avec permissions, Vault/KMS/HSM, secrets Kubernetes), limitez leur durée de vie, effacez (au mieux) les buffers (`zeroize` pour les types sensibles), désactivez les core dumps, attention aux swap/KSM/`/proc`. `secrecy`/`zeroize` aident mais ne garantissent pas l'effacement de toutes les copies (mémoire, logs, crates).

**Paniques et déni de service** : une panique dans une tâche Tokio est isolée mais consomme des ressources ; dans un thread FFI, elle peut être catastrophique. `unwrap()` sur une entrée utilisateur, `expect()` non justifié, indexation directe, tranches non vérifiées, récursion non bornée, désérialisation de structures profondes, boucles sur des tailles fournies par l'utilisateur → DoS. Configurez `panic = "abort"` en production si vous préférez un crash propre à un état incohérent, ou gérez les paniques par tâche avec supervision ; dans tous les cas, testez et alertez.

**Permissions et sandbox** : le processus doit tourner avec le minimum de privilèges (utilisateur non root, capabilities supprimées, seccomp/AppArmor/SELinux, système de fichiers en lecture seule, pas de réseau sortant si inutile). Pour les bibliothèques qui exécutent du code ou du WASM, utilisez un sandbox (Wasmtime avec limites de mémoire/CPU, isolation, pas d'accès OS par défaut). Rust n'est pas une sandbox par lui-même.

### 7.3.1 Bornes, largeurs et amplification : valider avant d'allouer

La règle qui évite la majorité des dénis de service applicatifs tient en une phrase : **ne jamais dimensionner une allocation ou une récursion à partir d'un entier non fiable sans borne supérieure**. Un préfixe de longueur codé sur 32 bits peut annoncer jusqu'à 4 294 967 295 octets : si le code fait `vec![0u8; longueur]`, une requête de 4 octets demande environ 4 Gio. Sur 64 connexions simultanées, cela fait 256 Gio avant même que le timeout ne se déclenche ; en pratique l'allocateur échoue et le processus s'arrête, car l'échec d'allocation n'est pas rattrapable par `catch_unwind`. L'amplification est du même ordre avec un payload compressé (1 Mio qui se décompresse en 1 Gio, ratio 1000:1) ou une structure récursive profonde (`[[[[...` de 10 000 niveaux) qui épuise la pile. `serde_json` impose par défaut une limite de profondeur pour cette raison ; ne la désactivez pas sur des entrées externes. Les formats binaires sans délimiteur de profondeur et les bibliothèques qui lisent une longueur avant d'allouer demandent la même vigilance.

La validation doit donc se faire **en flux** : lire l'en-tête, vérifier la longueur contre un maximum métier et contre le budget mémoire restant, vérifier les débordements d'addition (`checked_add`), puis seulement lire ou allouer le corps. Voici un extracteur minimal qui ne panique pas sur un préfixe partiel, ne dépasse pas 8 Kio et distingue « en attente » de « erreur » :

```rust
const MAX_TRAME: usize = 8 * 1024;

#[derive(Debug, PartialEq, Eq)]
enum ErreurTrame {
    TropGrande(usize),
    Incoherente,
}

fn extraire_trame(buf: &[u8]) -> Result<Option<&[u8]>, ErreurTrame> {
    if buf.len() < 4 {
        return Ok(None);
    }
    let longueur = u32::from_be_bytes([buf[0], buf[1], buf[2], buf[3]]) as usize;
    if longueur > MAX_TRAME {
        return Err(ErreurTrame::TropGrande(longueur));
    }
    let fin = 4usize
        .checked_add(longueur)
        .ok_or(ErreurTrame::Incoherente)?;
    if buf.len() < fin {
        return Ok(None);
    }
    Ok(Some(&buf[4..fin]))
}

fn main() {
    let mut buffer = Vec::new();
    buffer.extend_from_slice(&3u32.to_be_bytes());
    buffer.extend_from_slice(b"abc");
    assert_eq!(extraire_trame(&buffer), Ok(Some(&b"abc"[..])));
    assert_eq!(extraire_trame(&[0, 0]), Ok(None));
    let annonce = u32::MAX.to_be_bytes();
    assert_eq!(
        extraire_trame(&annonce),
        Err(ErreurTrame::TropGrande(u32::MAX as usize))
    );
    println!("trame valide");
}
```

**Lecture pas à pas de l'extracteur.** `extraire_trame` commence par `buf.len() < 4` : sans en-tête complet, elle retourne `Ok(None)` pour demander plus d'octets, pas une erreur. Elle lit la longueur en big-endian avec `u32::from_be_bytes`, puis la compare à `MAX_TRAME` **avant** tout calcul de taille ou allocation. `checked_add` protège le calcul `4 + longueur` sur les plateformes 32 bits ; un dépassement devient `Incoherente`. Si le buffer ne contient pas encore toute la trame, elle retourne encore `Ok(None)` ; sinon elle renvoie une slice `&buf[4..fin]` qui emprunte le buffer validé. Les tests couvrent une trame valide, un en-tête partiel et une longueur maximale : dans ce dernier cas, aucune allocation n'a lieu.

> **Erreur de débutant** : faire `vec![0u8; longueur]` ou `Vec::with_capacity(longueur)` juste après avoir lu un entier de longueur dans une requête. Un préfixe de quatre octets peut demander 4 Gio : l'allocation échoue et fait tomber le processus, ou pire, déclenche une pression mémoire qui tue les voisins. Vérifiez la longueur contre un maximum métier et le budget mémoire **avant** d'allouer, et lisez le corps en flux seulement une fois la trame complète et validée.

Le test `annonce` montre que le rejet a lieu avant toute allocation : `longueur` n'est qu'un entier comparé à `MAX_TRAME`. Le `checked_add` protège la borne supérieure sur les architectures 32 bits où l'addition pourrait déborder malgré la limite. Dans un vrai adaptateur, le buffer d'entrée doit lui-même être borné (par exemple ne grandir que jusqu'à `4 + MAX_TRAME`) et le code ne doit pas allouer la charge utile tant que la trame n'est pas complète ; `BytesMut::split_to` permet ensuite de découper la trame validée sans recopier tout le buffer. Les autres frontières suivent le même principe : refuser les chemins absolus et `..` après normalisation ou via `openat2`, vérifier les redirections et les noms d'hôtes pour le SSRF, utiliser `try_into()` plutôt que `as` pour les conversions de tailles et de signes, et borner le nombre d'en-têtes, de champs et d'éléments imbriqués.

### 7.3.2 Secrets : fuites involontaires, effacement et rotation

Un secret fuit rarement par un attaquant qui casse le chiffrement ; il fuit par un `#[derive(Debug)]` sur une structure de configuration, un message d'erreur qui inclut l'URL de connexion avec le mot de passe, un champ de log structuré, un core dump ou une variable d'environnement. Côté système, les arguments de ligne de commande sont visibles dans `ps` et `/proc/<pid>/cmdline`, l'environnement est lisible par le même utilisateur dans `/proc/<pid>/environ` et hérité par les sous-processus, et les fichiers de configuration doivent avoir des permissions restrictives (0600). Les secrets compilés dans le binaire sont extractibles avec `strings` : aucune clé de production ne doit être intégrée à l'image ou au dépôt.

En mémoire, `String` et `Vec` ne sont pas effacés au `drop` : le contenu reste dans l'allocateur, peut être réutilisé par une autre allocation, copié dans un `Clone` ou un `format!`, et se retrouve éventuellement dans un core dump ou la swap. La crate `zeroize` écrit de façon volatile avec une barrière compilateur pour empêcher l'élimination par optimisation ; la crate `secrecy` enveloppe une valeur sensible, masque son `Debug` et limite l'accès à une méthode explicite d'exposition. Aucune des deux ne peut effacer les copies que vous avez créées vous-même (logs, chaînes intermédiaires, autres crates) : la discipline consiste à limiter le nombre de copies et leur durée de vie. Un type métier avec un `Debug` manuel et une méthode d'accès explicite suffit souvent à éviter l'affichage accidentel :

```rust
use std::fmt;

struct Secret(String);

impl Secret {
    fn new(valeur: &str) -> Self {
        Self(valeur.to_owned())
    }

    fn exposer(&self) -> &str {
        &self.0
    }
}

impl fmt::Debug for Secret {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("Secret(<redacted>)")
    }
}

fn main() {
    let jeton = Secret::new("jeton-de-test-123");
    assert_eq!(format!("{jeton:?}"), "Secret(<redacted>)");
    assert!(!format!("{jeton:?}").contains("jeton-de-test-123"));
    assert_eq!(jeton.exposer(), "jeton-de-test-123");
}
```

**Lecture pas à pas du type `Secret`.** Le tuple struct `Secret(String)` est privé : le code extérieur ne peut pas lire la chaîne directement. `new` copie la valeur dans un `String` possédé ; `exposer` est la seule porte de sortie explicite. L'implémentation manuelle de `Debug` affiche `Secret(<redacted>)` au lieu du contenu, donc un `#[derive(Debug)]` sur une structure de configuration qui contient un `Secret` ne fuit rien. Le test vérifie le contrat d'affichage et l'accès explicite ; il ne prétend pas effacer la mémoire. Pour l'effacement, ajoutez `zeroize` sur le buffer et limitez les copies (`to_string`, `format!`, logs) car chaque copie crée un nouveau secret à effacer.

Le test vérifie que le `Debug` ne contient pas la valeur ; il ne prétend pas effacer la mémoire, ce que `zeroize` fait mieux au prix d'une dépendance et de contraintes sur les types. En exploitation, ajoutez la **rotation** et la moindre exposition : jetons courts, clés par usage, identifiant de clé dans les journaux plutôt que la clé, coffre ou KMS pour les clés de production, désactivation des core dumps pour les processus qui manipulent des secrets. En cas de fuite, la rotation et l'invalidation des sessions priment sur le nettoyage des logs déjà copiés.

### 7.3.3 Crypto applicative : nonces, dérivation de clés et comparaison

La plupart des bugs crypto applicatifs ne viennent pas de l'algorithme mais de son **mode d'emploi**. Avec un chiffrement authentifié (AES-GCM, ChaCha20-Poly1305), la sécurité repose sur l'unicité du couple `(clé, nonce)` : réutiliser un nonce avec la même clé révèle le XOR des messages clairs et permet des attaques sur l'authentification, pas seulement une simple perte de confidentialité. Un compteur de nonces doit être persistant et réservé par instance ; après un redémarrage ou une restauration de snapshot, repartir de zéro avec la même clé reproduit le nonce. Si vous tirez les nonces au hasard sur 96 bits, le nombre de messages par clé est borné par le paradoxe des anniversaires : à 2^32 messages la probabilité de collision est d'environ 2^-33, et à 10 000 messages par seconde on atteint 2^32 en cinq jours. Utilisez un compteur 64 bits avec une clé par période, un nonce plus long (XChaCha20-Poly1305, 192 bits) ou changez de clé bien avant la limite. N'utilisez jamais un chiffrement non authentifié seul pour des données adverses, et n'agissez pas sur un message clair avant que la vérification d'authenticité ait réussi.

Pour les mots de passe, un hash rapide comme SHA-256 se calcule des milliards de fois par seconde sur GPU ; utilisez une fonction lente et gourmande en mémoire (Argon2id, scrypt ou bcrypt selon les contraintes) avec un sel aléatoire unique par mot de passe et des paramètres calibrés sur votre matériel. Un Argon2id à 64 Mio et trois itérations coûte quelques centaines de millisecondes de CPU par tentative : c'est acceptable pour une connexion, mais 100 connexions par seconde exigent alors des dizaines de cœurs rien que pour le hachage, donc dimensionnez et limitez le débit avant d'augmenter les paramètres. Pour les jetons et les MAC, comparez en temps constant (`subtle`, `hmac::verify`) : une comparaison `==` qui s'arrête au premier octet différent fuit un préfixe, difficile à exploiter à travers le réseau mais exploitable en local, sur des services à forte répétition ou avec un attaquant qui mesure la variance. Pour l'aléa, `getrandom`/`OsRng` fournit la source système (clés, nonces, jetons) ; les générateurs reproductibles comme `StdRng` ou `SmallRng` sont réservés aux tests et aux simulations. Enfin, côté TLS, ne désactivez jamais la vérification du certificat et du nom d'hôte (`danger_accept_invalid_certs`, `NoCertificateVerification`) : ces options de test copiées en production annulent la protection. `rustls` avec un magasin de racines explicite, les versions TLS récentes et les suites par défaut est un bon point de départ ; `lingering` sur les clés et certificats reste un sujet d'exploitation à part entière.

### 7.3.4 Débordements, paniques et limites d'exécution

En mode `release`, Rust désactive par défaut la vérification des débordements d'entiers : une multiplication sur `u32` peut donc envelopper silencieusement. Un calcul de taille `largeur * hauteur * 4` avec `largeur = hauteur = 1 << 15` donne `4 294 967 296`, soit `2^32`, qui vaut `0` après enveloppement ; le code croit avoir alloué zéro octet puis écrit des mégaoctets, ce qui provoque une panique s'il reste en code sûr vérifié ou un dépassement mémoire en `unsafe`/FFI. Les tests en debug détectent le débordement, la production non. Utilisez `checked_mul`, `saturating_mul` si l'écrêtage est acceptable, `try_into()` pour les conversions, et activez `overflow-checks = true` dans le profil de release pour les services exposés à des entrées non fiables. Le coût est mesurable (souvent quelques pour cent, à vérifier au benchmark) ; le gain est qu'un bug arithmétique devient une erreur ou une panique au lieu d'une corruption silencieuse.

Le choix de gestion des paniques est un arbitrage explicite. Avec `panic = "abort"`, une panique dans une tâche ou un thread termine le processus, ce qui évite de propager un état incohérent ou de dérouler à travers une frontière C, mais empêche aussi `catch_unwind` et la supervision d'une tâche Tokio de contenir l'incident. Avec `unwind`, Tokio capture la panique d'une tâche dans son `JoinHandle` et les verrous standard deviennent empoisonnés, ce qui oblige à traiter l'erreur ou à décider consciemment de récupérer. Une panique ne doit jamais traverser `extern "C"` : l'ABI C ne connaît pas l'unwinding et le résultat est un comportement indéfini ou un abort ; rattrapez-la dans le callback avec `catch_unwind` et renvoyez un code d'erreur. Les limites d'exécution complètent cette défense : timeouts de lecture/écriture, taille maximale de requête, nombre maximal de connexions, plafonds de tâches et de canaux, limites cgroups (mémoire, CPU, pids) et `ulimit` pour les fichiers ouverts. Sans timeout d'inactivité, 5 000 connexions lentes qui gardent chacune 16 Kio de buffer immobilisent environ 80 Mio et autant de sockets ; l'attaquant n'a qu'à ouvrir de nouvelles connexions si le plafond est absent. Un profil de release durci pour un service réseau ressemble à ceci, à valider par vos mesures :

```toml
[profile.release]
overflow-checks = true
panic = "abort"
lto = "thin"
codegen-units = 1
```

## 7.4 CI/CD et build reproductible

- **Toolchain épinglée** : `rust-toolchain.toml` (version stable/nightly, composants) ; Dependabot/Renovate pour les mises à jour, avec tests.
- **CI** : `cargo fmt --check`, `cargo clippy --all-targets --all-features -- -D warnings`, `cargo test`, tests d'intégration, `cargo audit`/`cargo deny`, `cargo doc` (si pertinent), tests sur les cibles supportées, `cargo build --release --locked`.
- **Builds reproductibles** : versions épinglées, `Cargo.lock`, `--locked`, `SOURCE_DATE_EPOCH`, éviter les chemins/artefacts non déterministes, vérifier les hashes ; pour les binaires distribués, signer et publier les attestations (SLSA/provenance, signatures Sigstore/cosign selon l'écosystème).
- **Mise en cache** : caches CI (cargo registry, target) vérifiés ; ne mettez jamais de secrets dans les caches/artefacts ; attention aux PR non fiables (workflows `pull_request_target` dangereux).
- **Déploiement** : images minimales/distroless, utilisateur non root, système de fichiers en lecture seule, limites de ressources (mémoire/CPU/pids), journaux sans secrets, santé/readiness, mises à jour de sécurité.
- **Observabilité sécurité** : journalisation des erreurs d'authentification, des accès refusés, des paniques, des timeouts, avec corrélation et sans données sensibles ; alertes sur anomalies.

Un job CI minimal, copiable dans GitHub Actions ou adaptable à GitLab, enchaîne les contrôles dans un ordre utile : d'abord le formatage et la compilation, puis les tests, ensuite les contrôles de dépendances, et seulement à la fin la publication. Les étapes d'audit doivent échouer le job (`set -e` ou code de sortie non nul) ; un rapport archivé en artefact permet de comprendre une régression sans relancer localement.

```yaml
name: rust-ci
on: [push, pull_request]
jobs:
  verifier:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: dtolnay/rust-toolchain@stable
        with:
          components: rustfmt, clippy
      - run: cargo fmt --all -- --check
      - run: cargo clippy --all-targets --all-features --locked -- -D warnings
      - run: cargo test --all-features --locked
      - run: cargo build --release --locked
      - run: cargo install cargo-audit cargo-deny --locked
      - run: cargo audit --deny warnings
      - run: cargo deny check
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: rapports
          path: |
            Cargo.lock
            deny.toml
```

**Lecture pas à pas du workflow.** `actions/checkout` récupère le commit ; l'action toolchain installe Rust avec `rustfmt` et `clippy`. Les étapes `cargo fmt --check`, `clippy -D warnings`, `test --locked` et `build --release --locked` échouent au premier écart : le job ne publie rien. `cargo install cargo-audit cargo-deny --locked` installe les outils avec leurs propres dépendances figées ; mieux vaut idéalement les obtenir d'une image ou d'un artefact vérifié. `cargo audit` et `cargo deny check` bloquent sur les avis ou licences interdites. `upload-artifact` avec `if: always()` conserve les rapports même en cas d'échec. Ce workflow n'a ni permissions minimales explicites ni épinglage des actions par SHA : à ajouter pour un dépôt sensible.

Ce workflow n'est pas une garantie : il exécute du code de dépendances et de `build.rs` dans le runner. Pour un projet sensible, séparez les jobs, limitez les permissions (`permissions: contents: read`), n'utilisez pas `pull_request_target` avec du code non fiable, épinglez les actions tierces par SHA plutôt que par tag, et ne mettez aucun secret dans les jobs de PR. Pour la publication d'un binaire, ajoutez une signature/attestation de provenance et vérifiez que l'artefact publié correspond au commit testé. Enfin, mettez à jour la toolchain et les dépendances de façon planifiée (Renovate/Dependabot) : un projet sans vulnérabilité aujourd'hui peut en avoir une demain via une dépendance transitive, et un audit ponctuel ne remplace pas une surveillance continue.

### 7.4.1 Reproductibilité, provenance et pièges du cache CI

Un build est reproductible si deux constructions du même commit, avec les mêmes entrées, produisent des octets identiques. Les sources de non-déterminisme sont nombreuses : version de rustc, `Cargo.lock`, features activées, variables d'environnement lues par un `build.rs`, chemins absolus inscrits dans les messages de panique ou les informations de debug, horodatage injecté dans un binaire, ordre de parallélisme ou données téléchargées pendant la compilation. Fixez la toolchain (`rust-toolchain.toml` + version exacte), utilisez `cargo build --release --locked`, définissez `SOURCE_DATE_EPOCH` si votre outillage le respecte et `--remap-path-prefix` pour ne pas exposer le chemin de la machine de build. Puis vérifiez réellement le résultat : construisez deux fois dans deux conteneurs propres et comparez `sha256sum` des artefacts ; une différence localisée avec `diffoscope` révèle rapidement un chemin, un timestamp ou un fichier généré. La provenance (attestations SLSA/in-toto, signatures Sigstore/cosign) répond à une autre question : elle prouve quel commit et quel workflow ont produit l'artefact, à condition que la clé de signature ne soit pas accessible au job qui compile n'importe quelle PR.

Le cache CI est une surface d'attaque souvent oubliée. Une clé de cache doit inclure `Cargo.lock`, la version de rustc et la cible ; un cache partagé entre branches ou entre PR non fiables peut contenir des dépendances ou des sorties de `build.rs` modifiées. Ne mettez jamais de secrets, de fichiers `~/.cargo/credentials` ni de répertoires `target` issus d'une exécution non fiable dans un job privilégié. Préférez des runners éphémères, des permissions minimales et des actions tierces épinglées par leur SHA de commit (un tag comme `@v4` est mutable). Le workflow donné plus haut peut servir de base, mais remplacez l'installation non épinglée des outils par des versions fixées et relisez le diff du lockfile avant de publier. Enfin, rappelez-vous que la CI exécute du code arbitraire de vos dépendances : un job de test qui détient un jeton de publication transforme une dépendance compromise en compromission de l'artefact publié.

### 7.4.2 Réagir à un avis de sécurité sans improviser

Lorsqu'un avis touche une de vos dépendances, la première question n'est pas « peut-on ignorer ? » mais « quelle version est verrouillée, qui la tire, et le code vulnérable est-il atteint ? ». Confirmez la plage de versions corrigée, inspectez `Cargo.toml`/`Cargo.lock` et `cargo tree -i`, puis vérifiez les features et les cibles concernées. Si l'avis porte sur un `build.rs` ou une proc-macro compromise publiée puis retirée, traitez la CI comme compromise : les secrets présents pendant la compilation (jetons de registre, clés cloud, variables d'environnement) doivent être révoqués et remplacés, pas seulement la dépendance mise à jour. Pour une vulnérabilité d'exécution, mettez à jour avec `cargo update -p <crate> --precise <version-corrigée>`, relisez le diff du lockfile, lancez les tests et l'audit, reconstruisez avec `--locked`, régénérez le SBOM et republiez un artefact signé.

Si un correctif n'est pas disponible, un `[patch]` ou la désactivation temporaire d'une feature peut réduire l'exposition, mais doit être daté et suivi comme une dette ; une exception dans `deny.toml` n'est pas une correction et doit porter une justification, un propriétaire et une date de réévaluation. Documentez la décision dans le rapport d'incident avec l'empreinte des artefacts déployés et la liste des environnements touchés. Enfin, vérifiez qu'aucune version yankée ou vulnérable ne reste dans les images ou binaires en circulation : le SBOM stocké avec chaque artefact permet de retrouver les déploiements concernés sans reconstruire l'historique à la main.

> **En production / DevOps** : séparez les identités qui compilent, qui signent et qui déploient. Un runner de PR ne doit avoir aucun secret de publication ; un job de release doit être déclenché depuis une branche protégée et signer l'artefact avec une clé inaccessible aux builds de PR. Activez `overflow-checks = true`, des timeouts réseau, des limites de concurrence et des profils `panic = "abort"` ou supervisés selon que vous préférez un crash propre ou une reprise contenue. En incident supply chain, révoquez d'abord les jetons exposés puis remplacez la dépendance : mettre à jour le lockfile ne suffit pas si la CI a déjà été compromise.

## 7.5 TP associé : Audit complet (TP 6, Module 8)

Le TP 6 propose l'audit d'un projet Rust réel (le vôtre ou un projet open source) : inventaire des dépendances, `cargo audit`/`deny`, revue des `unsafe`/FFI, analyse des entrées, secrets, build, CI, tests (fuzzing/Miri/sanitizers), performance. Le corrigé (annexe E) donne la grille et les points de contrôle.

**Lecture pas à pas de l'audit.** Commencez par `cargo tree --depth 1` et le diff de `Cargo.lock` pour cartographier les dépendances directes et les changements récents. Lancez ensuite `cargo audit` puis `cargo deny check` et notez chaque échec avec sa cause (avis, licence, source). Ouvrez les `build.rs` et les proc-macros des crates qui touchent les entrées ou les secrets ; vérifiez le `.cargo/config.toml` pour un miroir inattendu. Passez au code : cherchez `unsafe`, `extern "C"`, `unwrap`, `expect`, indexations et conversions `as`, puis vérifiez les bornes de taille et les timeouts. Terminez par la CI et le déploiement : qui détient les secrets, quelles actions sont épinglées par SHA, l'artefact est-il signé et le SBOM conservé ? Classez chaque constat avec preuve, impact et correctif.

> **À savoir expliquer** : pourquoi `cargo audit` ne voit pas un `build.rs` malveillant ni une faille logique, pourquoi `Cargo.lock` + `--locked` sont indispensables en CI, pourquoi une entrée de longueur 32 bits ne doit jamais dimensionner une allocation, et pourquoi un nonce réutilisé casse la confidentialité et l'authentification.

## 7.6 Vérifiez votre compréhension

1. Pourquoi `Cargo.lock` est-il important pour les applications, et pourquoi `--locked` en CI ?
2. Pourquoi un `build.rs` est-il une surface d'attaque, et comment limiter le risque ?
3. Pourquoi `cargo audit` ne suffit-il pas à garantir la sécurité ?
4. Pourquoi ne faut-il jamais implémenter sa propre crypto, et que vérifier dans une bibliothèque crypto ?
5. Pourquoi la désérialisation peut-elle provoquer un déni de service, et comment s'en protéger ?

**Éléments de réponse**

1. Parce qu'il fixe les versions exactes des dépendances transitives, assurant des builds reproductibles et évitant qu'une mise à jour surprenante introduise une régression ou une vulnérabilité
    - `--locked` échoue si le lock n'est pas à jour ou si Cargo devrait le modifier, garantissant que la CI teste exactement les versions verrouillées.

2. Parce qu'il s'exécute à la compilation avec les droits de l'utilisateur/CI et peut exécuter du code arbitraire, lire des secrets, écrire des fichiers, accéder au réseau
    - Limitez les dépendances qui en contiennent, auditez-les, isolez la CI, minimisez les secrets et utilisez des environnements éphémères.

3. Parce qu'il ne connaît que les avis publiés dans la base RustSec :
    - Une vulnérabilité non encore signalée, une crate malveillante, un bug logique, un `unsafe` incorrect ou une mauvaise configuration ne sont pas détectés.

4. Parce que la crypto est facile à mal implémenter (nonces, padding, constant-time, aléa, side-channels) et que les erreurs sont souvent invisibles
    - Utilisez des bibliothèques éprouvées, vérifiez les versions/avis, l'usage correct des API (AEAD, RNG cryptographique, gestion des nonces/clés), les tests et la documentation.

5. Parce qu'une entrée peut demander des allocations énormes, une récursion profonde, des structures complexes ou un temps de calcul excessif :
    - Limitez les tailles/profondeur, utilisez des lecteurs bornés, validez avant d'allouer, configurez des timeouts et des limites de ressources, testez avec fuzzing.


> **À retenir**
> - **La sûreté mémoire de Rust ne protège pas des dépendances, de la logique, des secrets ni de la chaîne de build.**
> - **`Cargo.lock` + `--locked`, `cargo audit`/`deny`, revue des `build.rs`/proc-macros, SBOM et builds reproductibles.**
> - **Crypto éprouvée, validation aux frontières, moindre privilège, pas de secrets dans les logs/core.**
> - **CI : fmt, clippy, tests, audit, fuzzing/Miri/sanitizers pour les zones sensibles, artefacts signés.**
<!-- DETAIL:FIN -->
