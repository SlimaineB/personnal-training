# PKI, X.509 et mTLS

## Comprendre

Une **PKI** (*Public Key Infrastructure*) relie des identités à des clés publiques par des certificats signés. Le certificat X.509 dit « cette clé publique appartient à cette entité », et une chaîne de confiance remonte jusqu'à une autorité racine.

**mTLS** (*mutual TLS*) demande au client et au serveur de présenter chacun un certificat. Le serveur ne se contente plus de vérifier son propre certificat : il authentifie aussi l'appelant, ce qui déplace une partie de l'autorisation dans la couche transport.

## Maîtriser

- Chaîne : racine → intermédiaire → feuille. Ne déployez jamais la clé de la racine sur les serveurs.
- Vérifier les usages (`extendedKeyUsage`), les noms (`SAN`), la période de validité, la révocation (CRL/OCSP) et la politique de renouvellement.
- Automatiser la rotation (ACME, cert-manager, Vault PKI) et surveiller l'expiration avant qu'elle ne devienne un incident.
- Pour mTLS, décider ce que l'identité du client autorise : le certificat prouve une identité, pas un rôle métier.
- Les certificats de service doivent être courts, renouvelés automatiquement et liés à la charge (SPIFFE, par exemple).

## Approfondir

Les environnements à grande échelle séparent l'autorité de certification de l'émission courante, gardent les clés privées dans un HSM/KMS quand le risque le justifie et publient des points de révocation joignables. Les erreurs classiques sont un SAN absent, une chaîne intermédiaire incomplète, une horloge décalée, une confiance trop large ou un renouvellement non testé. mTLS ne remplace pas l'autorisation fine ni la protection contre le vol de clé : associez identité, politique, rotation et journalisation. Vérifiez aussi le comportement en cas de révocation indisponible pour éviter de transformer une panne OCSP en panne globale.
