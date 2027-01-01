# Policy as Code (OPA, Rego, Gatekeeper, Kyverno)

## Comprendre

**Policy as Code** consiste à écrire les règles d'une organisation sous forme de code versionné, testable et exécutable par une machine. Au lieu d'une revue manuelle, la politique devient une porte dans la CI, dans le plan Terraform ou dans l'admission Kubernetes.

**OPA** (*Open Policy Agent*) évalue des politiques écrites en **Rego** sur des documents JSON/YAML. **Gatekeeper** intègre OPA dans Kubernetes ; **Kyverno** propose des politiques YAML natives de Kubernetes. Le but n'est pas seulement de refuser une configuration, mais aussi de la corriger, de l'auditer et de produire une preuve.

## Maîtriser

- Écrire des règles avec un objectif clair, des messages compréhensibles et des exceptions documentées.
- Tester les politiques avec des cas positifs et négatifs (`opa test`, `kyverno test`) avant de les déployer.
- Choisir le point d'application : CI (feedback rapide), plan (prévention avant création), admission (contrôle final), runtime (détection).
- Passer progressivement de `Audit` à `Enforce` ; surveiller les rejets et les faux positifs.
- Versionner politiques et données d'inventaire ; ne pas mettre d'exception cachée dans un webhook.

## Approfondir

Rego n'est pas un langage généraliste : pensez déclaratif, écrivez des fonctions réutilisables et évitez les calculs coûteux. Une politique qui refuse tout ce qui n'est pas explicitement autorisé (allow-list) est souvent plus sûre qu'une liste d'interdictions. Les politiques doivent être testées contre l'état réel du cluster, les versions d'API et les objets générés par les contrôleurs. La gouvernance compte autant que la technologie : propriétaire, revue, délai d'exception, métriques d'application et procédure de contournement d'urgence. Enfin, attention aux politiques qui bloquent les mises à jour de sécurité ou les contrôleurs système : prévoyez des namespaces et des exemptions explicites.
