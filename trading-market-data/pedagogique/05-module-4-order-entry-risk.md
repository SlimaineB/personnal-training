# Module 4 — Order entry, gateways et contrôles de risque

> [← Module 3](04-module-3-market-data-carnets.md) · [Index](README.md) · [Module 5 →](06-module-5-ticks-stockage.md)

## 📖 Leçon du jour

Tu vas construire le composant qui transforme une décision en ordre réel : sans doublon, sans laisser passer un prix aberrant, et capable de s'arrêter. Une passerelle d'ordres est un **système de contrôle et de trace** avant d'être un traducteur de messages : identifiants stables, machine d'état explicite, idempotence de bout en bout, contrôles pré-trade ordonnés et fail-closed, réconciliation, kill switch prouvable.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 3 · **TP associé** : TP 4.

---

## 🏭 L'analogie du prof : le bon de commande numéroté

Le service achats émet un **bon numéroté** (`ClOrdID`), vérifie budget et seuils avant l'envoi (`pré-trade`), recopie le bon dans un **registre** (`WAL/outbox`), puis le fournisseur renvoie un numéro propre (`OrderID`) et un bordereau par livraison partielle (`ExecID`). Si la ligne coupe, un débutant rédige un **nouveau bon avec un nouveau numéro** : le fournisseur peut recevoir deux commandes. Le pro rappelle avec le **même numéro** pour demander l'état. Le **kill switch** est le disjoncteur général ; l'**inventaire** du soir, la réconciliation.

---

## 4.1 Le chemin d'un ordre : de l'intention à l'exécution

La passerelle traduit une intention en message venue (FIX, OUCH, API propriétaire), gère session, séquences, accusés et rejets, puis met à jour l'état. Chemin nominal : **intention** (`ClOrdID` stable) → **contrôles pré-trade** → **WAL/outbox `PENDING`** → **envoi**. Trois issues : `ACK` (`OrderID`, puis `FILLED`/`PARTIAL`/`CANCELLED`), rejet (motif tracé, position inchangée, compteurs ajustés), ou **timeout / accusé inconnu** : **ne jamais renvoyer avec un nouveau `ClOrdID`** ; on interroge la venue (`OrderStatusRequest`), on se reconnecte, on réconcilie.

```mermaid
flowchart LR
    I["Intention<br/>ClOrdID stable"] --> V["Validation"]
    V --> TL["Tick / lot"]
    TL --> IS["Instrument / session"]
    IS --> Q["Quantité max"]
    Q --> P["Prix / bandes"]
    P --> N["Notionnel max"]
    N --> POS["Position projetée"]
    POS --> D["Débit"]
    D --> C["Crédit / marge"]
    C --> K{"Kill switch ?"}
    K -->|"inactif"| W["WAL / outbox<br/>PENDING puis envoi"]
    K -->|"actif"| RJ["Rejet tracé<br/>position inchangée"]
    W --> A["ACK OrderID"]
    W --> T["Timeout<br/>état inconnu"]
    T --> R["OrderStatusRequest<br/>ou réconciliation"]
    V -.->|"échec"| RJ
    P -.->|"échec"| RJ
    style K fill:#eef8f8,stroke:#0e7c86
```

📐 **[Schéma : chemin d'un ordre, états et chaîne de contrôles pré-trade](diagrams/order-entry-risk.svg)**

| Événement | L'ordre est-il parti ? | Position touchée ? | À faire |
|---|---|---|---|
| **Rejet risk** (pré-trade) | Non | Non | Tracer règle, seuil, valeur, motif |
| **Rejet venue** | Oui | Non | Corréler l'`OrderID` et le motif, mettre à jour l'état |
| **Kill switch** | Non pour les nouveaux, annule les ouverts | Figée sur le périmètre | Prouver l'état final auprès de la venue |

> ⚠️ **Piège** : réessayer un ordre en timeout avec un **nouveau `ClOrdID`**, mettre à jour la position **avant** l'accusé, ou vérifier le risque **après** avoir envoyé « pour voir ». Un contrôle qui lit une position locale non réconciliée laisse passer une exposition réelle.

> 💡 **Idée clé** : un **timeout ne signifie pas que l'ordre a échoué**, mais que son état est **inconnu**.

---

## 4.2 Cycle de vie et machine d'état de la passerelle

États, transitions et événements déclencheurs doivent être explicites : l'état local optimiste (« envoyé donc accepté ») est la cause racine de nombreux doublons et positions fausses.

| État local | Déclencheur d'entrée | Preuve conservée |
|---|---|---|
| Reçu | Intention validée | Identifiant interne, timestamp, paramètres |
| Rejeté pré-trade | Échec d'un contrôle | Règle, seuil, valeur, motif |
| Envoi en cours | Contrôles passés | `ClOrdID`, session, payload ou hash |
| Envoyé | Message remis au transport | Compteur de séquence, timestamp d'émission |
| Accepté | `ExecutionReport(New)` | `OrderID` venue, quantité restante |
| Partiellement exécuté | `ExecutionReport(Partial)` | Cumul exécuté, dernier `ExecID` |
| En cours d'annulation | `CancelRequest` envoyé | `ClOrdID` d'origine, `CancelClOrdID` |
| En cours de remplacement | `ReplaceRequest` envoyé | Ancien/nouvel `OrderID`, version |
| Terminé | Fill, Cancel, Reject, Expire | État final, motif, horodatage |
| Inconnu / Orphelin | Timeout sans accusé | Dernier état connu, tentative |

Deux règles de fer : le passage à **« Envoyé »** n'a lieu qu'**après persistance** de l'intention et de l'identifiant (sinon un crash rend l'ordre introuvable) ; le passage à **« Accepté »** n'a lieu que sur un **accusé de la venue**, jamais sur une supposition. Un timeout bascule en « Inconnu / Orphelin » → réconciliation avant toute réémission.

> 🏦 **En production** : limites versionnées, revues et déployées comme du code, exceptions tracées et **expirantes** ; contrôles déterministes, motif de rejet conservé avec l'état de la position ; kill switch à chemin et autorisation distincts, testé ; réconciliation au démarrage, après reconnexion et à intervalle régulier.

---

## 4.3 Identifiants et corrélation

- **`ClOrdID`** : unique par intention, **stable pour une intention donnée** et **jamais réutilisé** pour une autre. Beaucoup de venues l'exigent **unique par session ou par jour**, d'autres dans une **fenêtre glissante**. Génère-le de façon déterministe (UUID/ULID stocké avec l'intention, préfixe instance/session, partie temporelle ou séquentielle persistée, suffixe aléatoire), jamais via un compteur en mémoire volatile. Un `ClOrdID` réutilisé après timeout peut être vu comme doublon ou nouvel ordre selon la politique de la venue : à tester contractuellement.
- **`OrderID`** : attribué par la venue, conservé dans la table de correspondance. Il change ou reste stable selon les règles de *replace* : ne l'écrase pas avant l'accusé du remplacement.
- **`ExecID`** : unique par exécution, clé de déduplication des fills et de réconciliation des positions. `ExecID` réutilisé ou manquant = **incident**.
- **`SecondaryClOrdID` / `ClOrdLinkID`** : regroupement (paire, stratégie, panier), utile pour annuler un ensemble ; sémantique à documenter avec la venue.
- **Identifiants internes** : stratégie, compte, trader, algorithme, version de décision ; pour l'audit, sans données personnelles superflues.

---

## 4.4 Idempotence : cinq étages, une seule règle

Appliquer la même intention plusieurs fois doit produire le **même état final** qu'une seule application :

1. **Clé d'idempotence** : `ClOrdID` stable, persisté avant l'envoi.
2. **Journal d'intention (WAL/outbox)** : écrire l'ordre et son identifiant dans un journal durable avant l'envoi ; après crash, relire et réconcilier sans recréer d'intention.
3. **Cache de déduplication** : statut et identifiant venue par `ClOrdID` ; un retry retourne le statut existant au lieu de renvoyer.
4. **Déduplication à la réception** : filtrer les messages rejoués (`PossDupFlag`, même `ClOrdID`, même `ExecID`).
5. **Effets de bord atomiques** : position, PnL et état mis à jour transactionnellement avec l'enregistrement de l'exécution.

```mermaid
sequenceDiagram
    participant S as Stratégie
    participant G as Passerelle
    participant W as WAL / outbox
    participant V as Venue
    S->>G: submit ClOrdID C-100
    G->>W: persiste intention PENDING
    G->>V: NewOrderSingle C-100
    Note over G,V: timeout, accusé perdu
    S->>G: retry avec le même ClOrdID C-100
    G->>G: clé déjà connue, statut SENT
    G-->>S: retourne le statut existant, aucun renvoi
    G->>V: OrderStatusRequest C-100
    V-->>G: ExecutionReport New, OrderID
    G->>W: état ACCEPTED
```

```python
def submit(clord_id: str, symbol: str, qty: int) -> dict[str, object]:
    if clord_id in idempotency_store:
        record = idempotency_store[clord_id]
        record["retries"] = int(record["retries"]) + 1
        return record
    record = {"clord_id": clord_id, "symbol": symbol, "qty": qty, "status": "SENT", "retries": 0}
    idempotency_store[clord_id] = record
    sent_to_venue.append(record)
    return record

submit("C-100", "AAPL", 100)   # envoyé
submit("C-100", "AAPL", 100)   # déjà conservé, statut SENT, retries=1
idempotency_store["C-100"]["status"] = "ACCEPTED"
submit("C-100", "AAPL", 100)   # retry après perte d'accusé, retries=2
submit("C-200", "AAPL", 50)    # nouvelle intention, envoyée
```

Résultat : `messages_envoyes_venue=2`, `cles=['C-100', 'C-200']`, statuts `C-100: ACCEPTED`, `C-200: SENT`. Seuls **deux** messages atteignent la venue ; le magasin d'idempotence doit être **durable** en production, sinon un redémarrage entre envoi et accusé recrée un doublon.

> ⚠️ **Piège** : cache perdu au redémarrage ; clé issue d'un compteur reparti à zéro ; retry avec un **nouveau** `ClOrdID` ; cancel traité comme un ordre ; partiel rejoué qui double la quantité ; « exactly-once » supposé alors que la venue est **at-least-once**. À tester : perte d'accusé, accusé dupliqué, fill **avant** l'accusé de création, crash entre envoi et persistance, reconnexion avec resend.

---

## 4.5 Types d'ordres avancés et règles de rejet

- **Tick size** : pas de cotation minimum ; prix non multiple rejeté ou arrondi. Un arrondi au plus proche peut inverser agressif/passif.
- **Lot / step size** : quantité minimale et incrément ; non multiple = rejet. Certaines venues acceptent fractions ou quantités aléatoires pour limiter l'inférence.
- **Bandes de prix** : limites dynamiques ou statiques vs dernier prix ou meilleure limite ; hors bande = refus. En volatilité, la bande s'élargit ou le marché est suspendu.
- **Post-only** : ne doit pas croiser ; s'il croise, il peut être **rejeté** (non repricé) ; réessayer crée une boucle de rejets.
- **IOC / FOK** : quantité affichée non garantie ; FOK peut échouer entièrement, IOC laisser un reliquat.
- **Stop / stop-limit** : le déclenchement ne garantit pas le prix ; un gap peut exécuter très différemment, un stop-limit rester inexécuté dans un marché qui s'effondre.
- **Pegged / iceberg** : repricing et rechargement = beaucoup de messages ; vérifie le débit et la perte de priorité au repricing.
- **Self-trade prevention** : la venue peut annuler ou rejeter un ordre croisant un ordre du même compte.

> ⚠️ **Piège** : un ordre **market sans protection** peut traverser tout le carnet ; un ordre limite mal arrondi est rejeté ou mal classé.

---

## 4.6 Contrôles pré-trade : le catalogue

| Contrôle | Donnée nécessaire | Défaillance typique | Preuve conservée |
|---|---|---|---|
| Quantité max | Paramètres instrument, limites | Lot/tick non vérifiés | Valeur, seuil, décision |
| Notionnel max | Prix, quantité, devise, taux | Devise ou unité erronée | Notionnel calculé, devise |
| Position projetée | Position actuelle + ordres ouverts + fills | Fill non appliqué | Position avant/après, formule |
| Exposition nette/brute | Positions, prix, corrélations | Prix périmé, produit oublié | Snapshot de risque versionné |
| Prix aberrant | Référence bid/ask, dernier, VWAP | Référence absente ou stale | Écart en % ou en ticks |
| Tick/lot | Référentiel instrument | Référentiel périmé | Version, valeurs |
| Débit | Compteurs de fenêtre | Horloge, rafale, retry | Compteur, limite, action |
| Session/instrument | Calendrier, statut de session | Halt non reçu | Statut, timestamp |
| Instrument autorisé | Liste blanche, restrictions | Liste non mise à jour | Liste versionnée |
| Kill switch | État du switch | État non partagé entre nœuds | État, source, timestamp |
| Crédit/marge | Buying power, marge intraday | Valorisation retardée | Solde, exposition, règle |

La chaîne est **ordonnée** et **déterministe** : par exemple validation syntaxique, tick/lot, instrument/session, quantité, prix, notionnel, position projetée, débit, crédit, kill switch. L'ordre influence les **motifs de rejet** et la charge : documente-le et teste-le. Chaque contrôle est **fail-closed** : donnée indisponible ou périmée → rejet ou mise en attente, **pas acceptation par défaut**. Un contrôle qui « passe si la donnée est absente » est une faille.

> 💡 **Idée clé** : la **position projetée** = position actuelle **+ ordres ouverts + fills + nouvel ordre**. La position seule ignore les ordres en vol.

---

## 4.7 Débit, fat finger et crédit

**Throttles, shaping, backpressure.** Limites par granularité : globale, session, compte, symbole, type de message. Le **token bucket** ou la **sliding window** lisse les rafales en autorisant un *burst*. Applique le throttle **avant** l'envoi réseau, avec une file **bornée** et une politique explicite si elle est pleine : rejet immédiat, attente avec timeout, priorisation par stratégie. Pièges : un throttle par stratégie se contourne par plusieurs processus ou comptes ; un throttle local ne protège pas la venue si plusieurs instances partagent la session ; un throttle trop serré pendant une rafale de cancel/repricing empêche de **réduire** une position risquée. Distingue les messages **critiques** (cancel, kill switch) des **best-effort** (nouveaux ordres) et réserve-leur une voie ou un quota. Mesure rejets et attentes : un throttle invisible est un risque caché.

**Fat finger et prix aberrants.** Combinaison de signaux : **écart au prix de référence** (meilleur bid/ask, dernier trade, VWAP, moyenne mobile ; seuil en ticks ou pourcentage, en gérant l'absence de référence) ; **notionnel et taille relative** au budget, à la taille moyenne de la stratégie et au volume du jour ; **cohérence côté/prix** (achat très au-dessus du marché ou vente très en dessous → alerte même dans la bande statique) ; **double validation** au-delà d'un seuil (humaine ou *four-eyes*, approbation tracée) ; **kill switch automatique** sur taux de rejets, volatilité ou pertes. Trop laxiste, il laisse passer une erreur coûteuse ; trop strict, il rejette des ordres légitimes : calibre par instrument et par régime, teste sur des scénarios historiques, trace toute dérogation.

**Crédit, marge, exposition.** Vérifie que l'ordre peut s'exécuter sans dépasser *buying power*, marge intraday, exposition nette et brute, concentration par émetteur ou secteur, limites de perte, sur une **position projetée** incluant ordres ouverts et fills non rapprochés. Dérivés : notionnel, marge requise, grecs (delta, gamma, vega), stress ; actions : cash, prêt de titres, risque de règlement. Pièges : valorisation retardée, positions non rapprochées, devises multiples, produits composés (options, futures, CFD), limites partagées entre stratégies. Le calcul reste cohérent avec le moteur de risque officiel ; conserve un **snapshot** (prix, position, limites) par décision.

---

## 4.8 Sécurité de la passerelle

Composant à **privilèges élevés** (il engage du capital) : **moindre privilège** (une stratégie n'envoie que sur ses instruments et comptes), **authentification forte** des opérateurs, **séparation des rôles** (développement, déploiement, trading, risque), **revue à quatre yeux** pour les limites et configurations sensibles. Les **secrets** (clés API, mots de passe FIX, certificats) vivent dans un coffre, jamais dans le code, des variables d'environnement lisibles ou les logs. Protège l'intégrité et la confidentialité : signature ou MAC si le canal n'est pas protégé de bout en bout, chiffrement au repos, contrôle d'accès en lecture. Code et configuration versionnés, revus, déployables de façon reproductible. **Mode dégradé sûr** : si la passerelle perd le moteur de risque, elle refuse les nouveaux ordres et tente d'annuler les ordres ouverts selon la politique.

---

## 4.9 Réconciliation, kill switch et preuves

La **réconciliation** compare état interne, accusés venue, exécutions et positions. Un ordre inconnu ou une exécution non rapprochée est un **incident**, pas un détail comptable.

| Niveau | Différence typique | Action |
|---|---|---|
| Ordres (table, WAL vs accusés et statuts venue) | `OrderID` manquant, statut divergent | Rejouer, corriger, alerter |
| Exécutions (cache `ExecID` vs fills venue/back-office) | `ExecID` dupliqué ou absent | Dédupliquer, enquêter |
| Positions (projetée vs courtier/dépositaire) | Fill non appliqué, cancel tardif | Recalculer, geler si écart matériel |
| Cash / marge (trésorerie vs relevés broker) | Frais, FX, règlement | Rapprochement comptable |
| Référentiel (local vs venue) | Tick/lot, symbole, devise | Mettre à jour, bloquer l'instrument |

Cadence : **intraday** (ordres ouverts, quantités restantes, exécutions ; détecter **orphelins** connus de la venue mais pas localement et **fantômes** locaux absents de la venue), **fin de journée** (tous les ordres, fills, positions, cash, frais avec back-office et dépositaire), **post-incident** (rejouer les journaux pour expliquer chaque écart). Taxonomie **actionnable** : `duplicate_fill`, `missing_fill`, `late_cancel`, `orphan_order`, `unknown_order`, `position_mismatch`, `currency_mismatch`, `stale_reference`. Chaque écart a un propriétaire, un seuil de matérialité et une procédure ; au-delà du seuil : **gel** des nouvelles prises de risque et escalade, **pas de correction silencieuse**.

Le **kill switch** (global, par stratégie, par symbole, par compte ou par venue) est **fail-safe** : en cas de doute, il bloque. Il combine **arrêt des nouveaux ordres** et **annulation des ordres ouverts** (*cancel all*), avec une politique pour les ordres en cours d'exécution, et fonctionne **même si le moteur de décision est mort**. Déclenchement **manuel** (bouton, commande signée, double confirmation) ou **automatique** (limite de perte, taux de rejets, latence anormale, écart de réconciliation, perte de flux). **Preuve** : horodatage, source, portée, liste des ordres annulés avec statut final, confirmation de l'état final **par la venue**. Teste-le en conditions réalistes (rafale, connexion dégradée, redémarrage), mesure les temps de blocage et de cancel, vérifie l'idempotence et le réarmement. Un kill switch non testé est une fausse sécurité.

**Conformité et preuves.** Conserve : ordre brut et amendements/annulations, identifiants, timestamps d'événement et de réception, décisions de contrôle (règle, seuil, valeur, résultat), exécutions, changements de configuration, accès opérateurs. Journaux **immuables** (WORM, stockage objet verrouillé, append-only signé), horodatés avec une source traçable, protégés contre la suppression. La rétention dépend de la réglementation et du contrat ; prévois archivage et restitution pour les audits. Évite données personnelles et secrets dans les journaux techniques, pseudonymise, limite l'accès. Un audit réussi permet de **reconstruire** une décision et de la relier à un ordre, un compte et une règle.

---

## 4.10 TP 4 — chaîne de contrôles pré-trade, idempotence et reprise

**Objectif** : appliquer des limites de quantité, notionnel, position et débit, puis mettre à jour la position des seuls ordres acceptés. Réglages : `max_qty = 1_000`, `max_notional_cents = 20_000_000`, `max_position = 1_500`, `max_orders_per_s = 3`, `position = 1_200`, six ordres `O1` à `O6`.

```python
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
```

| Ordre | Ce que la chaîne vérifie | Sortie attendue | Piège associé |
|---|---|---|---|
| `O1` | `200 × 15 025 = 3 005 000` centimes ; `1 200 + 200 = 1 400 ≤ 1 500` | Accepté, position 1 400 | Accepter sans mettre à jour la position |
| `O2` | Notionnel `7 512 500` OK, mais `1 400 + 500 = 1 900 > 1 500` | Rejeté **position** | Lire la position seule au lieu de la projetée |
| `O3` | Vente de 400 : `1 400 − 400 = 1 000` | Accepté, position 1 000 | Mettre à jour la position sur un rejet |
| `O4` | `1 001 > 1 000` | Rejeté **quantité** | Comparer en flottant, oublier l'arrondi au lot |
| `O5` | `100 × 15 000 = 1 500 000` ; `1 000 + 100 = 1 100` | Accepté, position 1 100 | Prix aberrant à rejeter **avant** l'envoi |
| `O6` | Quantité, notionnel et position passent, mais `accepted_count = 3 ≥ 3` | Rejeté **débit** | Rejet tracé, sans consommer la position |
| État final | Somme des seuls ordres acceptés | `position_finale=1100`, `acceptes=3` | Mettre à jour avant l'accusé |
| Journal | Ordre, motif et état au moment du contrôle | Un enregistrement par décision | Rejet sans état de position = audit impossible |

Le TP doit être **déterministe** : même état initial et mêmes ordres → mêmes contrôles et mêmes motifs. Questions : position projetée et cas limites ; accusé perdu et doublon au retry ; ajout d'un prix aberrant par rapport à la meilleure limite et d'un tick size ; kill switch pendant une rafale (autorisé, bloqué, preuve) ; journaux et identifiants pour un rejet venue. Le complément « accusé perdu » (section 4.4) montre qu'un timeout ne prouve pas le rejet : on interroge la venue ou on réconcilie, **jamais de renvoi avec un nouveau `ClOrdID`**.

**Dépannage.** Doublons après retry → identifiant non stable, cache absent ou non persistant. Position incohérente → exécutions partielles non appliquées, annulations non traitées, réconciliation incomplète. Rejets massifs → limite trop stricte, tick size, lot size, session fermée, prix hors limites.

---

## 🧠 Vérifie ta compréhension

**1.** Pourquoi une passerelle doit-elle être idempotente, et que risque un retry qui changerait de `ClOrdID` ?

<details><summary>Voir la réponse</summary>

Parce qu'un timeout ou une coupure laisse un **accusé inconnu** : le retry ne doit ni créer un second ordre ni doubler la position. Avec un `ClOrdID` stable persisté avant l'envoi, la passerelle retrouve l'état existant et retourne le statut sans réémettre ; changer de clé sur un retry annule la garantie et peut créer un doublon côté venue.

</details>

**2.** Un ordre est parti, puis la connexion tombe avant l'accusé. Que fais-tu, dans l'ordre ?

<details><summary>Voir la réponse</summary>

Je passe l'ordre en **Inconnu / Orphelin**, je conserve la tentative et le dernier état connu, puis j'interroge la venue (`OrderStatusRequest`) ou je réconcilie après reconnexion. Je ne renvoie **jamais** avec un nouveau `ClOrdID` : si la venue a reçu l'ordre, la réémission créerait un second ordre ; l'état local n'est mis à jour qu'après l'accusé ou la réponse de la venue.

</details>

**3.** Quels contrôles pré-trade sont indispensables, et pourquoi l'ordre de la chaîne compte-t-il ?

<details><summary>Voir la réponse</summary>

Validation syntaxique, tick/lot, instrument autorisé et session, quantité max, prix aberrant et bandes, notionnel max, position projetée, débit, crédit/marge, kill switch. La chaîne doit être déterministe, journalisée et fail-closed : l'ordre fixe le motif quand plusieurs règles échouent et la charge des contrôles ; si la donnée manque, on rejette ou on met en attente, on ne laisse pas passer.

</details>

**4.** Différencie un rejet risk, un rejet venue et un kill switch.

<details><summary>Voir la réponse</summary>

Le **rejet risk** intervient avant l'envoi : aucun message ne part, position et compteurs ne sont pas engagés, on trace règle, seuil, valeur et motif. Le **rejet venue** arrive après l'envoi : la venue a refusé l'ordre (tick, lot, bande, session, post-only…), il faut corréler son motif et mettre à jour l'état. Le **kill switch** est un dispositif d'arrêt indépendant du chemin normal : il bloque les nouveaux ordres sur son périmètre et annule les ouverts, avec preuve d'état final.

</details>

**5.** Que compare la réconciliation, à quels moments, et quel écart déclenche un gel ?

<details><summary>Voir la réponse</summary>

Elle compare ordres, exécutions, positions, cash/marge et référentiel internes aux accusés, fills et relevés de la venue ou du back-office. Elle tourne en **intraday** (orphelins et fantômes), en **fin de journée** (back-office, dépositaire) et en **post-incident** (rejeu des journaux). Un écart de position au-delà de son seuil de matérialité déclenche un **gel des nouvelles prises de risque** et une escalade, jamais une correction silencieuse.

</details>

**6.** Comment prouves-tu qu'un kill switch a fonctionné, et pourquoi un ordre marché sans protection est-il dangereux ?

<details><summary>Voir la réponse</summary>

La preuve contient horodatage, source, portée, liste des ordres annulés avec statut final et confirmation de l'état final par la venue ; on la teste en rafale, en connexion dégradée et après redémarrage, en mesurant temps de blocage et de cancel. Un ordre marché sans protection peut traverser tout le carnet et créer une perte massive : il faut bandes de prix, contrôle de prix aberrant et types d'ordres à prix protégé.

</details>

---

## ✅ Synthèse

- Chemin d'un ordre : intention → **contrôles pré-trade** → **WAL/outbox `PENDING`** → envoi → `ACK`, rejet ou timeout ; un timeout est un **état inconnu**, pas un échec.
- Machine d'état explicite : « Envoyé » seulement **après persistance**, « Accepté » seulement sur **accusé de la venue**.
- **`ClOrdID` stable et jamais réutilisé** (souvent unique par session ou par jour), `OrderID` de la venue, `ExecID` clé de déduplication ; génération résistante au redémarrage.
- Idempotence à **cinq niveaux** ; dans le complément du TP, seuls **2 messages** atteignent la venue (`C-100`, `C-200`).
- Contrôles **ordonnés, déterministes, fail-closed**, avec **position projetée** = position + ordres ouverts + fills + nouvel ordre.
- Débit : **token bucket** ou fenêtre glissante, file bornée, quota réservé aux annulations et au kill switch.
- Réconciliation à trois cadences, taxonomie actionnable (`duplicate_fill`, `missing_fill`, `late_cancel`, `orphan_order`, `unknown_order`, `position_mismatch`, `currency_mismatch`, `stale_reference`), **gel** au-delà du seuil.
- Kill switch **fail-safe**, indépendant du moteur de décision, qui bloque et annule, avec **preuve** horodatée et test régulier ; journaux **immuables** pour la conformité.
- TP 4 : `O1` accepté, `O2` rejeté position, `O3` accepté, `O4` rejeté quantité, `O5` accepté, `O6` rejeté débit, **`position_finale=1100`**, **`acceptes=3`**.

> **À retenir** : une passerelle d'ordres est un **système de contrôle et de trace**, pas un simple traducteur de messages.

> [← Module 3](04-module-3-market-data-carnets.md) · [Index](README.md) · [Module 5 →](06-module-5-ticks-stockage.md)
