# SLO et budget d'erreur

## Comprendre

Un **SLI** est un indicateur mesuré (taux de succès, latence, fraîcheur). Un **SLO** est l'objectif qu'on se fixe sur ce SLI, par exemple 99,9 % des requêtes réussies sur 30 jours. Le **budget d'erreur** est le complément : 0,1 % de temps ou de requêtes peut échouer sans violer l'objectif.

Le budget n'autorise pas à ne pas réparer : il sert à arbitrer entre fiabilité et vitesse de changement. Un déploiement qui consomme le budget doit ralentir ou être conditionné à des garde-fous.

## Maîtriser

- Écrire un SLI avec une fenêtre, une source de vérité, une formule et des exclusions explicites.
- Calculer le budget : 99,9 % sur 30 jours ≈ 43 min 12 s d'indisponibilité cumulée.
- Relier le budget au **burn rate** : brûler 1× le budget prend 30 jours ; brûler 14,4× le consomme en ~50 heures.
- Déclencher des alertes multi-fenêtres (court et long) pour capter les incidents rapides et les dérives lentes.
- Distinguer SLO de disponibilité, de latence et de fraîcheur ; ne pas mélanger plusieurs populations dans un même SLI.

## Approfondir

Un SLO n'est utile que si l'indicateur est mesuré côté client ou au plus près de l'expérience réelle. Les données internes mentent quand le load balancer ou le cache absorbent les échecs. Définir la fenêtre glissante et le traitement des faibles volumes évite les alertes absurdes. Le burn rate se calcule sur des fenêtres glissantes et doit s'accompagner d'une action : geler les déploiements, renforcer l'astreinte, prioriser la dette. Enfin, réviser les SLO après un incident ou un changement d'architecture : un SLO jamais violé peut être trop laxiste, un SLO toujours violé n'est pas un objectif.
