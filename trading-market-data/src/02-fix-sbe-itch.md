# Module 2 — FIX, FIXT, SBE, ITCH et OUCH

> **Objectifs**
>
> - Lire et produire des messages FIX/FIXT en comprenant les sessions, les séquences et les heartbeats.
> - Distinguer les protocoles texte et binaires, et choisir un encodage selon la latence et le contrat.
> - Reconnaître les messages de market data et d'ordre (ITCH/OUCH, SBE) et leurs champs critiques.
> - Réaliser le TP 2 : construire, parser et valider un message FIX synthétique.

**Durée** : 4 h · **Prérequis** : module 1, réseau, formats de données · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

**FIX** est un protocole texte standardisé pour les sessions d'ordres et d'exécution. Chaque message est une suite de champs `tag=valeur` séparés par SOH (ou `|` dans les exemples), avec un en-tête (`8` BeginString, `9` BodyLength, `35` MsgType), un corps et une queue (`10` CheckSum). Les tags portent la sémantique : `11` ClOrdID, `55` Symbol, `54` Side, `38` OrderQty, `40` OrdType, `44` Price, `150` ExecType, `39` OrdStatus. Un message mal formé, un checksum faux ou une séquence inattendue doit être rejeté et tracé.

Une **session FIX** gère l'ouverture (`Logon`), les heartbeats (`0`), les test requests (`1`), les resets de séquence (`4`) et la déconnexion (`5`). Les numéros de séquence entrants et sortants doivent être strictement contrôlés ; un gap déclenche une demande de resend ou une reconnexion selon la politique. Les heartbeats détectent une connexion morte, mais un heartbeat trop agressif consomme du réseau et du CPU. Les `PossDupFlag` et `OrigSendingTime` permettent de gérer les rejeux.

**FIXT** ajoute des extensions et des profils pour des marchés spécifiques. **SBE** (*Simple Binary Encoding*) encode les messages en binaire avec un schéma versionné : champs à offset fixe, longueurs, enums et blocs répétitifs. Il réduit la taille et le coût de parsing, mais impose une gestion stricte du schéma, de l'endianness et des versions. Un décalage de schéma peut produire des valeurs absurdes sans erreur explicite.

**ITCH** est un protocole de market data souvent binaire, avec des messages d'ajout, modification, annulation, exécution et statut. **OUCH** est un protocole d'ordre binaire. Les deux utilisent des identifiants et des séquences ; la perte d'un message doit être détectée et corrigée par snapshot ou replay. Les messages de marché sont généralement diffusés en multicast, tandis que les ordres passent par des sessions dédiées.

Le choix d'encodage dépend du contrat et du profil : FIX est lisible, interopérable et riche, mais plus coûteux à parser ; SBE/ITCH/OUCH sont compacts et rapides, mais moins lisibles et plus sensibles au schéma. Beaucoup de plateformes utilisent FIX pour le contrôle et le post-trade, et un binaire pour le chemin critique.

## 2.1 Sécurité et contrôle des messages

Ne faites jamais confiance à un message externe : validez la longueur, les champs obligatoires, les types, les enums, les plages de prix et de quantité, et la cohérence des identifiants. Rejetez les messages trop grands, les tags inconnus critiques, les séquences dupliquées et les timestamps aberrants. Journalisez le message brut (ou une empreinte) et la décision de validation, avec une rétention conforme.

Une session FIX doit être authentifiée et, si le réseau n'est pas dédié, chiffrée. Les credentials ne doivent pas être dans le code ou les logs. Un **kill switch** doit pouvoir annuler les ordres ouverts et bloquer les nouveaux envois, indépendamment du composant défaillant.

## 2.2 TP 2 — Construire et parser un message FIX

**Objectif** : générer un `NewOrderSingle` synthétique, calculer le checksum, le parser et vérifier les champs critiques.

```python
from __future__ import annotations


fields = [
    "35=D",
    "49=CLIENT",
    "56=VENUE",
    "34=1",
    "52=20261224-10:00:00.000",
    "11=ORD-0001",
    "55=AAPL",
    "54=1",
    "38=100",
    "40=2",
    "44=150.25",
]
body = "|".join(fields)
prefix = f"8=FIX.4.4|9={len(body)}|"
checksum = sum((prefix + body + "|").encode("ascii")) % 256
message = f"{prefix}{body}|10={checksum:03d}"


def parse_fix(raw: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for part in raw.split("|"):
        if "=" not in part:
            raise ValueError(f"champ invalide: {part!r}")
        tag, value = part.split("=", 1)
        parsed[tag] = value
    return parsed


parsed = parse_fix(message)
required = {"8", "9", "35", "11", "55", "54", "38", "44", "10"}
missing = required - parsed.keys()
valid_checksum = parsed["10"] == f"{checksum:03d}"
print(f"type={parsed['35']} id={parsed['11']} symbole={parsed['55']}")
print(f"side={parsed['54']} qty={parsed['38']} prix={parsed['44']}")
print(f"checksum={parsed['10']} valide={valid_checksum} manquants={sorted(missing)}")
print(f"statut={'OK' if not missing and valid_checksum else 'REJET'}")
```

**Travail demandé** :

1. Pourquoi le `BodyLength` et le checksum sont-ils calculés sur des portions différentes du message ? Quel risque si l'un est faux ?
2. Ajoutez un champ `59=1` (TimeInForce) et vérifiez que le checksum change. Pourquoi un simple ajout de champ peut-il casser un parser naïf ?
3. Un message arrive avec `34=5` alors que la séquence attendue est `34=4`. Quelles actions et quels logs ?
4. Comparez FIX et SBE pour un flux de 500 000 messages/s : taille, CPU, lisibilité, schéma, diagnostic.
5. Quels champs devez-vous journaliser pour reconstituer un ordre après incident, sans stocker de données sensibles inutiles ?

**Résultat attendu** : `type=D id=ORD-0001 symbole=AAPL`, `side=1 qty=100 prix=150.25`, `checksum` valide, `manquants=[]`, `statut=OK`. La valeur exacte du checksum dépend de l'encodage et du séparateur ; vérifiez toujours avec le message complet.

### Dépannage

- **Checksum faux** : séparateur, encodage, champs ajoutés ou longueur incorrecte.
- **Session qui boucle** : séquence, heartbeats, logon ou credentials ; inspectez les deux côtés et les logs bruts.
- **Champ illisible** : tag inconnu, valeur vide, mauvais type ou schéma SBE incompatible.

## 2.3 Quiz

1. Quels champs composent l'en-tête et la queue FIX ?
2. À quoi servent les heartbeats et les test requests ?
3. Pourquoi les numéros de séquence sont-ils critiques ?
4. Quel est l'intérêt de SBE, et quel risque introduit-il ?
5. Pourquoi faut-il valider un message avant de l'utiliser ?

> **À retenir**
> Un message de trading est un **contrat versionné** : champs obligatoires, séquence, checksum, schéma et validation. Le format binaire réduit le coût mais augmente l'exigence de discipline sur les schémas et les versions.
