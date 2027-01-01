# Module 4 : Order entry, gateways et contrôles de risque

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir** : Un ordre est un contrat identifié : `ClOrdID` stable, persistance avant envoi, état local explicite, timeout égale état inconnu et non échec. Les contrôles pré-trade s'appliquent avant l'envoi, dans un ordre déterministe, sur la position projetée, et refusent en cas de doute. Le kill switch et le risque sont des actifs de sécurité indépendants du chemin de décision ; la réconciliation et les preuves sont permanentes, pas des rattrapages.

## 3. La construction mentale

![Order entry et contrôles de risque](assets/diagrams/order-entry-risk.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 La passerelle idempotente et le cycle de vie de l'ordre**
- **4.2 Le catalogue des contrôles pré-trade**
- **4.3 Throttles, fat finger et bandes de prix**
- **4.4 Crédit, kill switch, sécurité et réconciliation**
- **Pièges fréquents de l'order entry**

## 4. Le mécanisme réel

### 4.1 La passerelle idempotente et le cycle de vie de l'ordre

Une **passerelle d'ordres** (order entry gateway) traduit une intention interne en message pour la venue (FIX, OUCH, API propriétaire), gère la session, les séquences, les accusés et les rejets, puis suit l'état de l'ordre. Son exigence première est l'**idempotence** : rejouer la même requête ne doit pas créer un second effet. Pour cela, chaque intention reçoit un **`ClOrdID`** (Client Order ID, identifiant client unique et stable) persisté avant l'envoi, puis corrélé à l'**`OrderID`** attribué par la venue et à l'**`ExecID`** propre à chaque exécution. Un accusé **inconnu** (timeout, coupure réseau) ne signifie pas que l'ordre a échoué : il signifie que l'état est inconnu. On interroge la venue ou on réconcilie, on ne réémet jamais avec un nouvel identifiant.

La machine d'état locale doit être explicite : reçu, rejeté pré-trade, envoi en cours, envoyé, accepté, partiellement exécuté, annulation en cours, remplacement en cours, terminé, inconnu ou orphelin. Chaque transition porte une **preuve** : identifiant, horodatage, payload ou hash, compteur de séquence, motif de rejet. Deux règles d'or : le passage à « envoyé » ne se fait qu'après **persistance** de l'intention dans un journal durable (WAL, Write-Ahead Log, ou outbox), et le passage à « accepté » ne se fait que sur un accusé de la venue, jamais sur une supposition. Un crash entre l'envoi et l'écriture disque est exactement le scénario qui rend un ordre introuvable ; c'est pourquoi on écrit avant d'envoyer, pas après.

```text
intention (ClOrdID=ABC)
  -> contrôles pré-trade (position projetée, notionnel, débit, prix, kill switch)
  -> WAL / outbox : PENDING
  -> envoi à la venue
       succès  -> ACK (OrderID) -> ACCEPTED -> PARTIAL / FILLED / CANCELLED
       timeout -> état INCONNU : ne pas réémettre, interroger, réconcilier
       rejet   -> motif tracé, compteurs et position inchangés
```

Les **identifiants** sont la colonne vertébrale de tout cela. Le `ClOrdID` doit être unique par session ou par jour selon la règle de la venue, généré de façon résistante aux collisions après redémarrage (préfixe d'instance, partie persistée, suffixe aléatoire éventuel), jamais recyclé pour une autre intention. Les identifiants secondaires (`SecondaryClOrdID`, `ClOrdLinkID`) regroupent des ordres pour annuler un ensemble ou gérer une stratégie. Les identifiants internes (stratégie, compte, trader, algorithme, version de décision) rattachent l'ordre à une décision et à une preuve d'audit, sans y mettre de données personnelles inutiles. Les pièges d'idempotence classiques sont un cache en mémoire perdu au redémarrage, une clé fondée sur un compteur qui repart à zéro, un retry qui génère un nouveau `ClOrdID`, ou une exécution partielle rejouée qui double la quantité. L'idempotence se construit à plusieurs niveaux : clé stable, journal durable, cache persistant, déduplication à la réception (`PossDupFlag`, même `ExecID`), et mise à jour de position transactionnelle avec l'enregistrement de l'exécution.

### 4.2 Le catalogue des contrôles pré-trade

Les **contrôles pré-trade** sont la dernière barrière avant qu'une intention ne devienne un ordre réel. Ils doivent être **déterministes**, **ordonnés**, **journalisés**, **testés** et **fail-closed** : si la donnée nécessaire est absente, périmée ou incohérente, on rejette ou on met en attente, on n'accepte jamais par défaut. La notion centrale est la **position projetée** : position courante plus ordres ouverts plus nouvel ordre. Contrôler la seule position courante ignore les ordres en vol et laisse passer une exposition réelle. Le **notionnel** (prix multiplié par quantité, converti dans la devise de référence) et l'**exposition** nette ou brute complètent la vue portefeuille.

| Contrôle | Donnée nécessaire | Défaillance typique | Preuve conservée |
| --- | --- | --- | --- |
| Quantité max / lot | Paramètres instrument, limites | Lot non vérifié | Valeur, seuil, décision |
| Notionnel max | Prix, quantité, devise, taux | Devise ou unité erronée | Notionnel calculé, devise |
| Position projetée | Position + ordres ouverts + fills | Fill non appliqué | Position avant/après, formule |
| Exposition nette/brute | Positions, prix, corrélations | Prix périmé, produit oublié | Snapshot de risque versionné |
| Prix aberrant | Référence bid/ask, dernier, VWAP | Référence absente ou périmée | Écart en % ou en ticks |
| Tick / lot | Référentiel instrument | Version de référentiel périmée | Version et valeurs |
| Débit | Compteurs par fenêtre | Horloge, rafale, retry | Compteur, limite, action |
| Session / instrument | Calendrier, statut de session | Halt non reçu | Statut, horodatage |
| Instrument autorisé | Liste blanche versionnée | Liste non mise à jour | Version de la liste |
| Crédit / marge | Buying power, exposition | Valorisation retardée | Solde, exposition, règle |
| Kill switch | État global du dispositif | État non partagé entre nœuds | État, source, horodatage |

La chaîne doit avoir un **ordre documenté** : validation syntaxique, tick et lot, instrument et session, quantité, prix, notionnel, position projetée, débit, crédit, kill switch. Cet ordre influence les motifs de rejet et la charge ; il doit être testé et versionné. Les limites et seuils se déploient comme du code, avec revue, approbation et traçabilité ; toute exception est tracée et expire. Un contrôle qui échoue renvoie un motif clair et laisse l'état inchangé, jamais « on envoie pour voir ».

### 4.3 Throttles, fat finger et bandes de prix

Les **throttles** limitent le débit à plusieurs granularités : global, par session, par compte, par symbole, par type de message. Un **token bucket** (seau à jetons) ou une **fenêtre glissante** lisse les rafales tout en autorisant une capacité de burst. Le throttle s'applique avant l'envoi réseau, avec une file bornée et une politique explicite quand elle est pleine : rejet immédiat, attente avec timeout, ou priorisation. Attention aux interactions : un throttle par processus ne protège pas la venue si plusieurs instances partagent la même session ; un throttle trop serré empêche parfois de réduire une position risquée. Distinguez les messages **critiques** (annulation, kill switch) et **best-effort** (nouveaux ordres) : réservez une voie ou un quota aux annulations. Un throttle invisible est un risque caché ; mesurez rejets et temps d'attente.

Le **fat finger** est une erreur de saisie ou de paramétrage : quantité en trop, prix décalé d'une décimale, mauvaise devise, mauvais instrument, mauvais côté. Les contrôles efficaces se cumulent : écart au **prix de référence** (best bid/ask, dernier trade, VWAP, moyenne), au-delà d'un seuil en ticks ou en pourcentage ; **notionnel** et taille relative à la liquidité ou au volume de la journée ; **cohérence côté-prix** (un achat très au-dessus du marché, une vente très en dessous) ; **double validation** (four-eyes) au-delà d'un seuil ; **kill switch automatique** si le taux de rejets, la volatilité ou les pertes dépassent un seuil. Un contrôle trop laxiste laisse passer une perte massive ; trop strict, il rejette des ordres légitimes. Calibrez par instrument et par régime de marché, testez sur des scénarios historiques et tracez toute dérogation. Les règles de la venue : tick size (pas de cotation), lot size (quantité minimale), **bandes de prix** dynamiques, **post-only** qui rejette s'il croise, IOC/FOK, stop, doivent être vérifiées avant l'envoi : une mauvaise gestion des arrondis ou d'un rejet post-only en boucle transforme une stratégie en générateur de messages.

### 4.4 Crédit, kill switch, sécurité et réconciliation

Le **contrôle de crédit** pré-trade vérifie que l'ordre peut être exécuté sans dépasser les limites du compte : pouvoir d'achat, marge intraday, exposition nette et brute, concentration, limites de perte. Il utilise la position projetée et, pour les dérivés, le notionnel, la marge requise, les sensibilités (delta, gamma, vega) et des scénarios de stress. Les pièges sont la valorisation retardée (un prix périmé sous-estime le risque), les positions non rapprochées, les devises multiples et les limites partagées entre stratégies. Le calcul doit rester cohérent avec le moteur de risque officiel ; conservez un snapshot des entrées (prix, position, limites) pour chaque décision.

Le **kill switch** est un arrêt d'urgence des nouveaux ordres. Il doit être **indépendant** du composant de trading : chemin, processus, autorisation et stockage distincts, testé régulièrement, avec un état visible et partagé entre nœuds. Il laisse passer les annulations, les interrogations de statut et la réconciliation. Un kill switch qui vit dans le même processus que la stratégie peut être désactivé par la même panne ou la même compromission. La **sécurité de la passerelle** suit la même logique : moindre privilège (une stratégie n'envoie que sur ses instruments et comptes), authentification forte des opérateurs, séparation des rôles, revue à quatre yeux pour les limites sensibles, secrets dans un coffre et jamais dans le code ou les logs, messages protégés en intégrité et confidentialité, mode dégradé sûr si le risque devient indisponible (refuser les nouveaux ordres plutôt que continuer sans contrôle).

La **réconciliation** compare en permanence les journaux locaux, les accusés et exécutions de la venue, les positions et soldes, et les enregistrements de compensation. Elle tourne au démarrage, après chaque reconnexion et à cadence régulière. Les écarts sont classés et traités : quantité, prix, statut, frais, horodatage, identifiant ; chacun a un statut (ouvert, expliqué, corrigé, accepté avec justification), un propriétaire, une échéance et une preuve. Une correction de position financière est validée par un humain autorisé et tracée. La **conformité** impose de conserver ordres, amendements, annulations, rejets, contrôles et changements de configuration dans des journaux horodatés, attribuables et protégés contre l'altération.

### Pièges fréquents de l'order entry

- **Réémettre un ordre en timeout avec un nouveau `ClOrdID`** : doublon et position fantôme garantis.
- **Mettre à jour la position avant l'accusé** ou traiter un accusé local comme une acceptation de la venue.
- **Vérifier le risque sur la position courante** en oubliant les ordres ouverts et les fills non rapprochés.
- **Laisser un contrôle passer quand sa donnée est absente** : c'est une faille, pas une optimisation.
- **Placer le kill switch dans le processus fautif** ou derrière une seule identité compromise.
- **Corriger un écart de position sans trace** ou effacer les journaux pour « repartir propre ».

## 5. L'application

**Objectifs du chapitre**

- Décrire le cycle d'un ordre et les messages d'envoi, d'amendement et d'annulation.
- Concevoir une passerelle idempotente, avec des identifiants stables et une réconciliation.
- Implémenter des contrôles pré-trade : quantité, notionnel, position, débit, prix et kill switch.
- Réaliser le TP 4 : appliquer une chaîne de contrôles et expliquer chaque rejet.

**Mise en pratique guidée**

- **4.2 TP 4 : Chaîne de contrôles pré-trade** — appliquer des limites de quantité, notionnel, position et débit, puis mettre à jour la position des ordres acceptés.
  - Étapes : Complément : idempotence de bout en bout et reprise après accusé perdu

## 6. La vérification

1. Pourquoi une passerelle doit-elle être idempotente ?
2. Quels contrôles pré-trade sont indispensables avant un envoi ?
3. Comment un kill switch doit-il être testé ?
4. Que compare une réconciliation ?
5. Pourquoi un ordre marché sans protection est-il dangereux ?

> **À retenir**
> Une passerelle d'ordres est un **système de contrôle et de trace**, pas un simple traducteur de messages. Idempotence, contrôles pré-trade, kill switch testé et réconciliation sont des exigences de sécurité et de conformité.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Décrire le cycle d'un ordre et les messages d'envoi, d'amendement et d'annulation.
> - Concevoir une passerelle idempotente, avec des identifiants stables et une réconciliation.
> - Implémenter des contrôles pré-trade : quantité, notionnel, position, débit, prix et kill switch.
> - Réaliser le TP 4 : appliquer une chaîne de contrôles et expliquer chaque rejet.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 3, connaître le cycle d'un ordre et les messages FIX/OUCH, et savoir ce qu'est une position ; les notions d'idempotence et de contrôle pré-trade sont expliquées ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Order entry / passerelle | Composant qui traduit une intention en message venue et suit l'état de l'ordre | Point unique où se jouent identifiants, séquences, retries et rejets |
| `ClOrdID` | Identifiant client unique d'une intention d'ordre | Permet d'éviter les doublons et de retrouver l'ordre après reconnexion |
| `OrderID` / `ExecID` | Identifiant de l'ordre côté venue / identifiant d'une exécution | Nécessaires à la corrélation et à la réconciliation |
| Idempotence | Rejouer la même requête ne crée pas un second effet | Un retry après timeout ne doit jamais créer un deuxième ordre |
| Accusé inconnu | On ne sait pas si la venue a reçu l'ordre (timeout, coupure) | Ne pas renvoyer aveuglément : interroger, réconcilier ou attendre |
| Outbox / WAL | Journal durable des intentions et des transitions avant envoi | Permet de reprendre après crash sans perdre ni dupliquer un ordre |
| Contrôle pré-trade | Vérification avant envoi : quantité, notionnel, position, prix, débit, session | Dernière barrière avant un ordre potentiellement dangereux |
| Position projetée | Position actuelle + ordres ouverts + nouvel ordre | Un contrôle sur la position seule ignore les ordres en vol |
| Throttle / token bucket | Limitation du débit d'ordres et lissage des rafales | Protège la session venue et le risk ; un rejet pour débit doit être tracé |
| Fat finger / prix aberrant | Ordre à un prix ou une taille manifestement anormal | Un prix mal saisi peut traverser tout le carnet |
| Kill switch | Dispositif d'arrêt des nouveaux ordres, indépendant du chemin normal | Limite la perte quand la logique ou le risque dysfonctionne |
| Réconciliation | Comparaison ordres/positions/exécutions internes et venue | Détecte les écarts après reconnexion, rejeu ou accusé perdu |
| Fail-closed | En cas de doute ou de panne d'un contrôle, refuser l'envoi | Le mode par défaut d'un contrôle de risque doit être le refus |

### Schéma : envoyer sans créer de doublon

```text
intention interne (ClOrdID=ABC)
   -> contrôles pré-trade (position projetée, notionnel, débit, prix, kill switch)
   -> écriture WAL/outbox : PENDING
   -> envoi à la venue
        | succès -> ACK (OrderID) -> états ACKNOWLEDGED -> FILLED/PARTIAL/CANCELLED
        | timeout/accusé inconnu -> NE PAS RENVOYER avec un nouveau ClOrdID
        |                          -> requête d'état / reconnexion / réconciliation
        + rejet -> motif tracé, position inchangée, compteurs ajustés
```

> **En production / hedge fund** : Les limites pré-trade sont versionnées, revues et déployées comme du code ; toute exception est tracée et expire. Les contrôles s'exécutent dans un ordre déterministe et le motif de rejet est conservé avec l'état de la position au moment du contrôle. Le kill switch possède un chemin et une autorisation distincts, testés régulièrement, et la réconciliation tourne au démarrage, après reconnexion et à intervalle régulier.
>
> **Erreur de débutant** : Réessayer un ordre en timeout avec un nouveau `ClOrdID`, mettre à jour la position avant l'accusé, ou vérifier le risque après avoir envoyé « pour voir ». Un contrôle qui lit une position locale non réconciliée peut laisser passer une exposition réelle.
>
> **À savoir expliquer** : Pourquoi un `ClOrdID` stable rend l'envoi idempotent, comment on traite un accusé perdu, dans quel ordre s'enchaînent les contrôles pré-trade, et pourquoi la position projetée inclut les ordres en vol. Expliquez aussi la différence entre un rejet risk, un rejet venue et un kill switch.

Une **passerelle d'ordres** traduit une intention interne en message venue (FIX, OUCH, API propriétaire), gère la session, les séquences, les accusés et les rejets, puis met à jour l'état de l'ordre. Elle doit être **idempotente** : un retry ne doit pas créer un deuxième ordre. Pour cela, un identifiant client unique (`ClOrdID`) est associé à une intention, et la passerelle conserve la correspondance avec l'identifiant venue (`OrderID`).

Les **types d'ordres** varient : marché, limite, stop, iceberg, pegged, post-only, IOC/FOK. Chaque type a une sémantique de prix et de quantité, et des règles de rejet. Un ordre « market » sans protection peut traverser le carnet et créer une perte massive ; un ordre limite mal arrondi peut être rejeté ou mal classé. Les règles de tick size, de lot size et de prix limite sont spécifiques à la venue.

Les **contrôles pré-trade** s'exécutent avant l'envoi : quantité maximale, notionnel maximal, position projetée, exposition par symbole, débit d'ordres, prix aberrant, instrument autorisé, session ouverte, compte autorisé, et kill switch. Ils doivent être **déterministes**, **journalisés** et **testés**. Un contrôle qui échoue doit rejeter avec un motif clair, pas envoyer l'ordre « pour voir ».

### Cycle de vie et machine d'état de la passerelle

Une passerelle d'ordres doit modéliser explicitement les états, les transitions et les événements qui les déclenchent. Un état local optimiste (« envoyé donc accepté ») est la cause racine de nombreux doublons et positions fausses.

| État local | Déclencheur d'entrée | Transition | Preuve conservée |
| --- | --- | --- | --- |
| Reçu | Intention interne validée | Contrôles pré-trade | Identifiant interne, timestamp, paramètres |
| Rejeté pré-trade | Échec d'un contrôle | Aucun envoi | Règle, seuil, valeur, motif |
| Envoi en cours | Passage des contrôles | Écriture WAL/outbox puis envoi | ClOrdID, session, payload ou hash |
| Envoyé | Message remis au transport | Attente d'accusé | Compteur de séquence, timestamp d'émission |
| Accepté | ExecutionReport(New) | Ordre actif | OrderID venue, quantité restante |
| Partiellement exécuté | ExecutionReport(Partial) | Ordre actif | Cumul exécuté, dernier ExecID |
| En cours d'annulation | CancelRequest envoyé | Attente de réponse | ClOrdID d'origine, CancelClOrdID |
| En cours de remplacement | ReplaceRequest envoyé | Attente de réponse | Ancien/nouvel OrderID, version |
| Terminé | Fill, Cancel, Reject, Expire | Fermeture | État final, motif, horodatage |
| Inconnu / Orphelin | Timeout sans accusé | Réconciliation obligatoire | Dernier état connu, tentative |

Le passage à l'état « Envoyé » ne doit se faire qu'après **persistance** de l'intention et de l'identifiant, sinon un crash entre l'envoi et l'écriture disque rend l'ordre impossible à retrouver. Le passage à « Accepté » ne doit se faire que sur un accusé de la venue, jamais sur une supposition locale. Un **timeout** ne signifie pas que l'ordre a échoué : il signifie que l'état est inconnu. La passerelle doit alors interroger la venue (OrderStatusRequest ou réconciliation) avant toute réémission.

### Identifiants et corrélation

Les identifiants sont la colonne vertébrale de l'idempotence, de la réconciliation et de l'audit. Il faut distinguer :

- **ClOrdID** : identifiant client unique porté par le message d'ordre. Il doit être **stable pour une intention donnée** et **jamais réutilisé** pour une intention différente. Beaucoup de venues l'exigent unique par session ou par jour ; d'autres l'utilisent dans une fenêtre glissante. Utilisez une génération déterministe ou un UUID/ULID stocké avec l'intention, pas un compteur en mémoire volatile.
- **OrderID** : identifiant attribué par la venue, à conserver dans la table de correspondance. Il change ou reste stable selon les règles de replace ; ne l'écrasez pas avant l'accusé du remplacement.
- **ExecID** : identifiant unique d'une exécution. C'est la clé de déduplication des fills et de la réconciliation des positions. Un ExecID réutilisé ou manquant est un incident.
- **SecondaryClOrdID / ClOrdLinkID** : identifiants de regroupement (paire, stratégie, panier). Utiles pour annuler un ensemble, à documenter avec la venue.
- **Identifiants internes** : stratégie, compte, trader, algorithme, version de décision. Ils rattachent l'ordre à une décision et à une preuve d'audit, mais ne doivent pas contenir de données personnelles superflues.

La génération doit résister aux collisions après redémarrage : préfixe par instance/session, partie temporelle ou séquentielle persistée, suffixe aléatoire éventuel. Un ClOrdID réutilisé après un timeout peut faire croire à la venue qu'il s'agit d'un doublon ou d'un nouvel ordre selon sa politique : c'est un comportement à tester contractuellement.

### Idempotence : mécanismes et pièges

L'idempotence signifie qu'appliquer la même intention plusieurs fois produit le même état final qu'une seule application. Elle se construit à plusieurs niveaux :

1. **Clé d'idempotence** : identifiant stable de l'intention (par exemple ClOrdID) persisté avant l'envoi.
2. **Journal d'intention (WAL/outbox)** : écrire l'ordre et son identifiant dans un journal durable avant de l'envoyer. Après crash, relire le journal et réconcilier, sans recréer une nouvelle intention.
3. **Cache de déduplication** : conserver le statut et l'identifiant venue par ClOrdID ; un retry avec le même ClOrdID retourne le statut existant au lieu d'envoyer à nouveau.
4. **Déduplication à la réception** : côté venue ou adaptateur, filtrer les messages rejoués (`PossDupFlag`, même ClOrdID, même ExecID).
5. **Effets de bord atomiques** : la mise à jour de position, de PnL et d'état doit être transactionnelle avec l'enregistrement de l'exécution ; sinon un crash entre les deux crée un écart.

Les pièges classiques : un cache en mémoire perdu au redémarrage ; une clé basée sur un compteur qui redémarre à zéro ; un retry qui génère un **nouveau** ClOrdID pour le même ordre ; un cancel traité comme un nouvel ordre ; une exécution partielle rejouée qui double la quantité ; un « exactly-once » supposé au niveau transport alors que la venue est at-least-once. Testez systématiquement les scénarios : perte d'accusé, accusé dupliqué, fill arrivé avant l'accusé de création, crash entre envoi et persistance, reconnexion avec resend.

### Types d'ordres avancés et règles de rejet

Les règles de validation varient fortement selon le type d'ordre et la venue :

- **Tick size** : pas de cotation minimum ; un prix qui n'est pas un multiple du tick est rejeté ou arrondi selon la politique. Attention aux arrondis directionnels : un arrondi au plus proche peut transformer un ordre agressif en ordre passif ou l'inverse.
- **Lot size / step size** : quantité minimale et incrément ; un ordre de quantité non multiple est rejeté. Certaines venues autorisent des fractions ou des quantités aléatoires pour limiter l'inférence.
- **Bandes de prix** : limites dynamiques ou statiques par rapport au dernier prix ou à la meilleure limite ; un prix hors bande est refusé. En cas de volatilité, la bande peut être élargie ou le marché suspendu.
- **Post-only** : l'ordre ne doit pas croiser. Un post-only qui croise peut être rejeté (et non repricé) ; si votre stratégie réessaie immédiatement, vous créez une boucle de rejets et de messages.
- **IOC/FOK** : la quantité affichée n'est pas la quantité garantie ; un FOK peut échouer entièrement, un IOC peut laisser un reliquat. La stratégie doit gérer l'absence de fill et le reliquat.
- **Stop / stop-limit** : le prix de déclenchement n'est pas une garantie d'exécution ; un gap peut exécuter à un prix très différent. Un stop-limit peut rester non exécuté dans un marché qui s'effondre.
- **Pegged / iceberg** : le repricing et le rechargement génèrent des messages nombreux ; vérifiez les limites de débit et le comportement en cas de modification de la référence. La priorité d'un ordre repricé est souvent perdue.
- **Self-trade prevention** : la venue peut annuler ou rejeter un ordre qui se croiserait avec un ordre du même compte. Une stratégie qui ne le prévoit pas peut voir ses ordres disparaître ou ses fills changer.

### Contrôles pré-trade : catalogue et matrice

| Contrôle | Portée | Donnée nécessaire | Défaillance typique | Preuve à conserver |
| --- | --- | --- | --- | --- |
| Quantité max | Ordre | Paramètres instrument, limites | Lot/tick non vérifiés | Valeur, seuil, décision |
| Notionnel max | Ordre | Prix, quantité, devise, taux | Devise ou unité erronée | Notionnel calculé, devise |
| Position projetée | Compte/symbole | Position actuelle + ordres ouverts + fills | Fill non appliqué | Position avant/après, formule |
| Exposition nette/brute | Portefeuille | Positions, prix, corrélations | Prix périmé, oubli d'un produit | Snapshot de risque versionné |
| Prix aberrant | Ordre | Référence (bid/ask, dernier, VWAP) | Référence absente ou stale | Écart en % ou ticks |
| Tick/lot | Ordre | Référentiel instrument | Version de référentiel périmée | Version, valeurs |
| Débit | Session/stratégie/symbole | Compteurs fenêtre | Horloge, rafale, retry | Compteur, limite, action |
| Session/instrument | Ordre | Calendrier, statut de session | Halt non reçu | Statut, timestamp |
| Instrument autorisé | Compte | Liste blanche, restrictions | Liste non mise à jour | Liste versionnée |
| Kill switch | Global | État du switch | État non partagé entre nœuds | État, source, timestamp |
| Crédit/marge | Compte | Buying power, marge intraday | Valorisation retardée | Solde, exposition, règle |

La chaîne de contrôles doit être **ordonnée** et **déterministe** : par exemple validation syntaxique, tick/lot, instrument/session, quantité, prix, notionnel, position projetée, débit, crédit, kill switch. L'ordre influence les motifs de rejet et la charge ; documentez-le et testez-le. Chaque contrôle doit être **fail-closed** : si la donnée nécessaire est indisponible ou périmée, l'ordre est rejeté ou mis en attente, pas accepté par défaut. Un contrôle qui « passe si la donnée est absente » est une faille.

### Throttles, shaping et backpressure

Les limites de débit s'appliquent à plusieurs granularités : globale, par session, par compte, par symbole, par type de message. Un **token bucket** ou un **sliding window** permet de lisser les rafales tout en autorisant une capacité de burst. Le throttle doit être appliqué **avant** l'envoi réseau, avec une file bornée et une politique explicite quand elle est pleine : rejet immédiat, mise en attente avec timeout, ou priorisation par stratégie.

Attention aux interactions : un throttle par stratégie peut être contourné par plusieurs processus ou comptes ; un throttle local ne protège pas la venue si plusieurs instances partagent la même session ; un throttle trop serré pendant une rafale de cancel/repricing peut empêcher de réduire une position risquée. Distinguez les messages **critiques** (cancel, kill switch) des messages **best-effort** (nouveaux ordres) et réservez une voie ou un quota pour les annulations. Mesurez les rejets de throttle et les temps d'attente ; un throttle invisible est un risque caché.

### Fat finger, prix aberrants et bandes de référence

Le **fat finger** est une erreur de saisie ou de paramétrage (quantité en trop, prix décalé d'une décimale, mauvaise devise, mauvais instrument). Les contrôles efficaces combinent plusieurs signaux :

- **Écart au prix de référence** : comparer au meilleur bid/ask, au dernier trade, au VWAP ou à une moyenne mobile ; rejeter au-delà d'un seuil en ticks ou en pourcentage. Choisissez la référence selon l'instrument et la liquidité, et gérez l'absence de référence (instrument nouvellement listé, marché fermé).
- **Notionnel et taille relative** : un notionnel élevé par rapport au budget ou à la liquidité attendue ; comparer à la taille moyenne des ordres de la stratégie et au volume de la journée.
- **Cohérence de côté et de prix** : un achat très au-dessus du marché ou une vente très en dessous doit déclencher une alerte, même si le prix est dans la bande statique.
- **Double validation** : pour les ordres au-delà d'un seuil, exiger une confirmation humaine ou une seconde signature applicative (four-eyes), avec traçabilité de l'approbation.
- **Kill switch automatique** : si le taux de rejets, la volatilité ou les pertes dépassent un seuil, bloquer temporairement la stratégie et exiger une revue.

Un contrôle trop laxiste laisse passer une erreur coûteuse ; trop strict, il rejette des ordres légitimes. Calibrez les seuils par instrument et par régime, testez-les sur des scénarios historiques et tracez toute dérogation.

### Crédit, marge et limites d'exposition

Le contrôle de crédit pré-trade vérifie que l'ordre peut être exécuté sans dépasser les limites de compte : buying power, marge intraday, exposition nette et brute, concentration par émetteur ou secteur, limites de perte. Il doit utiliser une **position projetée** incluant les ordres ouverts et les fills non encore rapprochés. Pour les produits dérivés, il faut le notionnel, la marge requise, les grecs (delta, gamma, vega) et les scénarios de stress ; pour les actions, le cash, le prêt de titres et le risque de règlement.

Les pièges sont la **valorisation retardée** (un prix de référence périmé sous-estime le risque), les **positions non rapprochées**, les **devises multiples** (taux de change et conversion), les **produits composés** (options, futures, CFD) et les **limites partagées** entre plusieurs stratégies. Le calcul de crédit doit être cohérent avec le moteur de risque officiel ; sinon, vous prenez des positions que le back-office refusera ou que la marge ne couvre pas. Conservez un snapshot des entrées de risque (prix, position, limites) pour chaque décision.

### Sécurité de la passerelle

La passerelle est un composant à privilèges élevés : elle peut créer des ordres et engager du capital. Elle doit appliquer le **moindre privilège** (une stratégie ne peut envoyer que sur ses instruments et comptes), l'**authentification forte** des opérateurs, la **séparation des rôles** (développement, déploiement, trading, risque), et la **revue à quatre yeux** pour les changements de limites ou de configuration sensibles. Les secrets (clés API, mots de passe FIX, certificats) doivent être dans un coffre ou un gestionnaire de secrets, jamais dans le code, les variables d'environnement lisibles ou les logs.

Les messages et journaux doivent être protégés en intégrité et en confidentialité : signature ou MAC si le canal n'est pas de bout en bout protégé, chiffrement au repos pour les données client, contrôle d'accès en lecture. Les changements de code et de configuration doivent être versionnés, revus et déployables de façon reproductible. Prévoyez un mode **dégradé** sûr : si la passerelle perd la connexion au moteur de risque, elle refuse les nouveaux ordres et tente d'annuler les ordres ouverts selon la politique, plutôt que de continuer sans contrôle.

## 4.1 Cycle de vie, idempotence et réconciliation

Le **kill switch** peut être global, par stratégie, par symbole ou par venue. Il doit pouvoir annuler les ordres ouverts et bloquer les nouveaux, même si le composant de décision est défaillant. Testez-le régulièrement, y compris le chemin de secours et la reprise. Un kill switch non testé est une fausse sécurité.

La **réconciliation** compare l'état interne, les accusés venue, les exécutions et les positions. Les écarts doivent être détectés, expliqués et corrigés. Un ordre inconnu ou une exécution non rapprochée est un incident, pas un détail comptable. Conservez les messages bruts et les décisions de contrôle pour l'audit.

### Réconciliation : niveaux, cadence et taxonomie des écarts

La réconciliation opère à plusieurs niveaux et cadences. **Intraday** : vérifier périodiquement que les ordres ouverts, les quantités restantes et les exécutions correspondent aux messages de la venue ; détecter les ordres orphelins (connus de la venue, inconnus localement) et les ordres fantômes (locaux, absents de la venue). **Fin de journée** : rapprocher l'ensemble des ordres, les fills, les positions, le cash et les frais avec le back-office et le dépositaire. **Post-incident** : rejouer les journaux pour expliquer chaque écart et produire une piste d'audit.

| Niveau | Source locale | Source de vérité | Différence typique | Action |
| --- | --- | --- | --- | --- |
| Ordres | Table d'ordres, WAL | Accusés et statuts venue | OrderID manquant, statut divergence | Rejouer, corriger, alerter |
| Exécutions | Cache ExecID | Fills venue / back-office | ExecID dupliqué ou absent | Dédupliquer, enquêter |
| Positions | Position projetée | Positions courtier/dépositaire | Fill non appliqué, cancel tardif | Recalculer, geler le trading si écart matériel |
| Cash / marge | Trésorerie interne | Relevés broker | Frais, FX, règlement | Rapprochement comptable |
| Référentiel | Instruments locaux | Référentiel venue | Tick/lot, symbole, devise | Mettre à jour, bloquer l'instrument |

La taxonomie des écarts doit être **actionnable** : `duplicate_fill`, `missing_fill`, `late_cancel`, `orphan_order`, `unknown_order`, `position_mismatch`, `currency_mismatch`, `stale_reference`. Chaque écart a un propriétaire, un seuil de matérialité et une procédure. Un écart de position au-delà d'un seuil doit déclencher un **gel** des nouvelles prises de risque et une escalade, pas une correction silencieuse.

### Kill switch : conception, portée et preuve

Un kill switch doit être **fail-safe** : en cas de doute, il bloque. Il combine un **arrêt des nouveaux ordres** (global, par stratégie, par symbole, par compte) et une **annulation des ordres ouverts** (cancel all) avec une politique pour les ordres en cours d'exécution. Il doit fonctionner même si le moteur de décision est mort : le mécanisme d'arrêt ne peut pas dépendre du composant défaillant. Prévoyez un déclenchement manuel (bouton, commande signée, double confirmation) et des déclencheurs automatiques (limite de perte, taux de rejets, latence anormale, écart de réconciliation, perte de flux).

La **preuve** du kill switch comprend : horodatage, source, portée, liste des ordres annulés et statut final, et confirmation de l'état final par la venue. Un kill switch sans journal de preuve est difficile à défendre en audit. Testez-le en conditions réalistes (rafale, connexion dégradée, redémarrage), mesurez le temps de blocage et de cancel, vérifiez l'idempotence et la procédure de réarmement.

### Conformité, conservation et preuves

La conservation doit couvrir au minimum : l'ordre brut et ses amendements/annulations, les identifiants, les timestamps d'événement et de réception, les décisions de contrôle (règle, seuil, valeur, résultat), les exécutions, les changements de configuration et les accès opérateurs. Les journaux doivent être **immuables** (WORM, stockage objet avec verrouillage ou journal append-only signé), horodatés avec une source traçable et protégés contre la suppression. La durée de rétention dépend de la réglementation et du contrat ; prévoyez aussi l'archivage et la restitution pour les demandes d'audit.

Évitez les données personnelles et secrets dans les journaux techniques ; pseudonymisez les identifiants si nécessaire et limitez l'accès. Un audit réussi permet de **reconstruire** une décision et de la relier à un ordre, un compte et une règle à une date donnée.

## 4.2 TP 4 : Chaîne de contrôles pré-trade

**Objectif** : appliquer des limites de quantité, notionnel, position et débit, puis mettre à jour la position des ordres acceptés.

```python
from __future__ import annotations


limits = {
    "max_qty": 1_000,
    "max_notional_cents": 20_000_000,
    "max_position": 1_500,
    "max_orders_per_s": 3,
}
position = 1_200
accepted_count = 0
orders = [
    {"id": "O1", "side": "B", "qty": 200, "price_cents": 15_025},
    {"id": "O2", "side": "B", "qty": 500, "price_cents": 15_025},
    {"id": "O3", "side": "S", "qty": 400, "price_cents": 15_020},
    {"id": "O4", "side": "B", "qty": 1_001, "price_cents": 15_000},
    {"id": "O5", "side": "B", "qty": 100, "price_cents": 15_000},
    {"id": "O6", "side": "B", "qty": 100, "price_cents": 15_000},
]
for order in orders:
    reason = None
    signed_qty = order["qty"] if order["side"] == "B" else -order["qty"]
    notional = order["qty"] * order["price_cents"]
    if order["qty"] > limits["max_qty"]:
        reason = "quantite"
    elif notional > limits["max_notional_cents"]:
        reason = "notionnel"
    elif position + signed_qty > limits["max_position"]:
        reason = "position"
    elif accepted_count >= limits["max_orders_per_s"]:
        reason = "debit"
    if reason:
        print(f"{order['id']}: REJET motif={reason}")
        continue
    position += signed_qty
    accepted_count += 1
    print(f"{order['id']}: ACCEPTE position={position} notionnel={notional}")
print(f"position_finale={position} acceptes={accepted_count}")
```

**Travail demandé** :

1. Pourquoi le contrôle de position doit-il utiliser la position **projetée** et non seulement la position actuelle ? Quels cas limites ?
2. Un ordre est accepté, puis la connexion tombe avant l'accusé. Comment éviter un doublon au retry ?
3. Ajoutez un contrôle de prix aberrant par rapport à la meilleure limite et un contrôle de tick size. Quels seuils choisissez-vous ?
4. Le kill switch est déclenché pendant une rafale. Quelles opérations sont autorisées, lesquelles sont bloquées, et comment prouver l'état final ?
5. Quels journaux et identifiants conservez-vous pour réconcilier un ordre rejeté par la venue ?

**Résultat attendu** : `O1` accepté, `O2` rejeté pour position, `O3` accepté, `O4` rejeté pour quantité, `O5` accepté, `O6` rejeté pour débit, `position_finale=1100`, `acceptes=3`. Les rejets doivent être tracés avec le motif et l'état de la position au moment du contrôle.

### Complément : idempotence de bout en bout et reprise après accusé perdu

```python
from __future__ import annotations

idempotency_store: dict[str, dict[str, object]] = {}
sent_to_venue: list[dict[str, object]] = []


def submit(clord_id: str, symbol: str, qty: int) -> dict[str, object]:
    if clord_id in idempotency_store:
        record = idempotency_store[clord_id]
        record["retries"] = int(record["retries"]) + 1
        print(f"{clord_id}: deja_conserve statut={record['status']} retries={record['retries']}")
        return record
    record = {"clord_id": clord_id, "symbol": symbol, "qty": qty, "status": "SENT", "retries": 0}
    idempotency_store[clord_id] = record
    sent_to_venue.append(record)
    print(f"{clord_id}: envoye_venue qty={qty}")
    return record


submit("C-100", "AAPL", 100)
submit("C-100", "AAPL", 100)
idempotency_store["C-100"]["status"] = "ACCEPTED"
submit("C-100", "AAPL", 100)
submit("C-200", "AAPL", 50)

print(f"messages_envoyes_venue={len(sent_to_venue)} cles={sorted(idempotency_store)}")
print(f"statuts={ {k: v['status'] for k, v in idempotency_store.items()} }")
```

**Lecture** : le troisième appel avec `C-100` est un retry après perte d'accusé : la passerelle retourne l'état existant sans renvoyer de message à la venue. Seuls deux messages atteignent la venue. En production, le magasin d'idempotence doit être **durable** (base ou journal), sinon un redémarrage entre l'envoi et l'accusé recrée un doublon. La clé doit être générée avant l'envoi et réutilisée strictement ; changer de clé sur un retry annule la garantie.

### Lecture pas à pas du TP 4 et de la chaîne pré-trade

| Ordre / contrôle | Ce qu'il vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| O1 | Quantité, prix et position projetée dans les limites | Accepté | Un ordre accepté sans mise à jour de la position projetée laisse passer le suivant |
| O2 | Exposition après ajout de l'ordre | Rejeté pour position | Vérifier la position actuelle seule au lieu de la position projetée |
| O3 | Ordre suivant conforme après le rejet de O2 | Accepté | Incrémenter la position lors d'un rejet fausse tous les contrôles suivants |
| O4 | Quantité maximale par ordre | Rejeté pour quantité | Comparer en flottant ou oublier l'arrondi au lot |
| O5 | Ordre limite dans les bandes de prix | Accepté | Un prix aberrant doit être rejeté avant l'envoi |
| O6 | Débit d'ordres (throttle) | Rejeté pour débit | Le rejet doit être tracé et ne doit pas consommer la position |
| État final | Somme des seuls ordres acceptés | `position_finale=1100`, `acceptes=3` | Mettre à jour la position avant l'accusé ou sur un ordre rejeté |
| Journal | Conserve l'ordre, le motif et l'état au moment du contrôle | Un enregistrement par décision | Un rejet sans état de position ne permet pas l'audit |

Le TP 4 doit être déterministe : pour un même état initial et les mêmes ordres, l'ordre des contrôles et les motifs de rejet sont identiques. Le complément sur l'accusé perdu rappelle qu'un timeout ne prouve pas le rejet : on interroge la venue ou on réconcilie, on ne renvoie pas avec un nouveau `ClOrdID`.

### Dépannage

- **Doublons après retry** : identifiant non stable, cache d'idempotence absent ou non persistant.
- **Position incohérente** : exécutions partielles non appliquées, annulations non traitées ou réconciliation incomplète.
- **Rejets massifs** : limite trop stricte, tick size, lot size, session fermée ou prix hors limites.

## 4.3 Quiz

1. Pourquoi une passerelle doit-elle être idempotente ?
2. Quels contrôles pré-trade sont indispensables avant un envoi ?
3. Comment un kill switch doit-il être testé ?
4. Que compare une réconciliation ?
5. Pourquoi un ordre marché sans protection est-il dangereux ?

> **À retenir**
> Une passerelle d'ordres est un **système de contrôle et de trace**, pas un simple traducteur de messages. Idempotence, contrôles pré-trade, kill switch testé et réconciliation sont des exigences de sécurité et de conformité.
<!-- DETAIL:FIN -->
