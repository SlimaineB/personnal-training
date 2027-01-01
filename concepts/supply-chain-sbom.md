# Chaîne d'approvisionnement logicielle et SBOM

## Comprendre

La **chaîne d'approvisionnement logicielle** (*supply chain*) désigne tout ce qui entre dans un artefact : code source, dépendances, compilateurs, images de base, workflows CI et dépôts. Un attaquant n'a pas besoin de compromettre votre code : une dépendance transitive, un script d'installation ou un runner CI suffit.

Un **SBOM** (*Software Bill of Materials*) décrit les composants livrés et leurs relations. Ce n'est pas une preuve de sécurité : c'est une carte qui permet de savoir où et comment répondre quand une vulnérabilité tombe.

## Maîtriser

- Verrouiller les dépendances (`lockfile`), activer les dépôts vérifiés et surveiller les scripts d'installation.
- Produire un SBOM au build, le signer et le rattacher à l'artefact ; conserver aussi les métadonnées de build (SLSA, provenance).
- Vérifier les signatures et l'origine avant déploiement (Sigstore, attestations, politiques d'admission).
- Gérer les vulnérabilités avec priorisation et **VEX** : distinguer « composant présent » et « vulnérabilité exploitable dans ce contexte ».
- Moindre privilège sur la CI : jetons à courte durée, environnements protégés, dépendances de workflow épinglées.

## Approfondir

La question utile n'est pas seulement « avons-nous un SBOM ? » mais « pouvons-nous répondre en quelques minutes à : cet artefact donné contient-il le composant X, construit par quel build, avec quel accès ? ». Les formats SPDX et CycloneDX ont des forces différentes ; choisissez selon l'écosystème et l'outillage. Les attaques récentes ciblent les mainteneurs, les scripts post-install, les versions publiées puis retirées et les workflows réutilisables. Défendez en profondeur : verrouillage, quarantaine, revue, provenance, signature, admission et capacité de reconstruire ou de révoquer. Un inventaire incomplet donne une fausse assurance : couvrez images, binaires, bibliothèques et modèles.
