# Module 6 : DNS, TLS et HTTP de bout en bout

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Une requête web ou API traverse plusieurs couches avant le premier octet utile : résolution de nom, établissement TCP, handshake TLS, requête HTTP, traitement serveur. Confondre ces étapes fait perdre un temps considérable, car un échec DNS, TCP, TLS et HTTP ne se corrige pas au même endroit. Ce chapitre expose le rôle du DNS, les contrôles de TLS, les différences entre versions HTTP et une méthode de diagnostic ordonnée qui s'appuie sur les temps par phase.

## 2. L'intuition

> **À retenir** : diagnostiquez toujours DNS, TCP, TLS puis HTTP, avec une commande qui prouve chaque étape. `NXDOMAIN`, `SERVFAIL` et timeout sont trois échecs différents. TLS vérifie chaîne, SAN, dates et usages ; ne désactivez jamais la vérification en production. `curl -w` localise la phase lente mieux que n'importe quelle supposition.

## 3. La construction mentale

![Carte du chapitre : Module 6 : DNS, TLS et HTTP de bout en bout](assets/parcours/06-dns-tls-http.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **6.1 La résolution de noms sur Linux**
- **6.2 TLS : identité, chiffrement et vérification**
- **6.3 HTTP : versions, proxy et timeouts**
- **6.4 Diagnostiquer DNS, TLS et HTTP dans l'ordre**
- **6.5 Pièges et bonnes pratiques applicatives**

## 4. Le mécanisme réel

<!-- CONCEPT:pki-mtls -->

### 6.1 La résolution de noms sur Linux

Quand une application appelle `getaddrinfo()`, la glibc consulte `nsswitch.conf` (par exemple `hosts: files dns myhostname`), puis `/etc/hosts`, puis les résolveurs de `/etc/resolv.conf`. Avec systemd-resolved, `resolv.conf` pointe souvent vers `127.0.0.53`, et `resolvectl` montre les serveurs par lien et les domaines de routage. Un conteneur ou un service peut avoir un `resolv.conf` différent de celui de votre shell : vérifiez celui du processus (`/proc/<pid>/root/etc/resolv.conf`) avant de conclure.

Le **DNS** (Domain Name System) est une base distribuée hiérarchique. Un résolveur **récursif** interroge les serveurs racine, puis le serveur du TLD, puis le serveur faisant autorité, et met la réponse en cache pendant le **TTL** (Time To Live). Le client est généralement un simple **stub** qui pose une requête récursive. Les enregistrements principaux sont `A` (IPv4), `AAAA` (IPv6), `CNAME` (alias), `MX` (courrier), `TXT` (textes de vérification ou SPF), `SRV` (service et port), `NS` (serveurs autoritaires), `SOA` (série et TTL négatif) et `CAA` (autorités de certification autorisées). Une réponse négative suit souvent le `minimum` du `SOA`.

Les options de `resolv.conf` ont un effet mesurable : `ndots:5` fait essayer les suffixes de `search` avant un nom absolu, ce qui multiplie les requêtes pour un FQDN sans point final ; `timeout` et `attempts` bornent les essais ; `rotate` répartit la charge. `getent hosts example.com` montre ce que voit la bibliothèque système, tandis que `dig example.com` interroge explicitement un serveur DNS. Les deux peuvent différer à cause d'un cache, d'un `hosts` ou d'un résolveur local. En production, un TTL long ralentit une migration, et un TTL court augmente la charge sur les autorités.

Les codes d'erreur ne sont pas interchangeables : `NXDOMAIN` signifie que le nom n'existe pas selon le serveur autoritaire ; `SERVFAIL` indique que le résolveur n'a pas pu obtenir une réponse valide (DNSSEC invalide, serveur amont injoignable, boucle) ; un **timeout** signifie qu'aucune réponse n'est arrivée à temps, à cause d'un pare-feu, d'un serveur en panne ou d'une perte. `dig +trace` suit la délégation depuis la racine et aide à comprendre une zone mal déléguée. Une réponse UDP trop grande peut porter le bit `TC` (truncated) et forcer un nouvel essai en TCP ; EDNS0 annonce une taille de buffer, souvent autour de 1232 octets pour éviter la fragmentation.

### 6.2 TLS : identité, chiffrement et vérification

**TLS** (Transport Layer Security) fournit confidentialité, intégrité et authentification du serveur. Le handshake négocie la version, les suites cryptographiques et les clés de session ; TLS 1.3 réduit le handshake à un aller-retour, avec une option 0-RTT réservée aux requêtes idempotentes car elle est exposée au rejeu. Les clés de session dérivent d'un échange Diffie-Hellman éphémère, ce qui apporte la confidentialité persistante, et le chiffrement utilise des modes AEAD comme AES-GCM ou ChaCha20-Poly1305.

Le serveur présente un **certificat** qui contient sa clé publique, son nom et les usages autorisés, signé par une autorité de certification (CA). Le client vérifie quatre choses : la chaîne de certification remonte à une racine de confiance présente dans son magasin (`/etc/ssl/certs`), le nom demandé figure dans le **SAN** (Subject Alternative Name), les dates de validité encadrent l'instant présent, et l'usage étendu autorise l'authentification serveur. Le **SNI** (Server Name Indication) permet au client d'indiquer le nom souhaité avant le certificat, ce qui autorise plusieurs sites sur une même adresse IP ; l'**ALPN** négocie le protocole applicatif (`h2`, `http/1.1`).

L'analogie est celle d'une carte d'identité vérifiée à l'entrée : la signature de l'émetteur, la photo (le nom) et la date de validité comptent autant que le chiffrement de la conversation. Un certificat peut être cryptographiquement valide mais refusé parce qu'un intermédiaire manque dans la chaîne envoyée par le serveur, parce que le SAN ne couvre pas `api.example.com` alors que le CN mentionne `www`, ou parce que l'horloge du client est décalée. `openssl s_client -connect example.com:443 -servername example.com -showcerts` montre la chaîne, la version, la suite et le code `Verify return code: 0 (ok)`.

Le **mTLS** (mutual TLS) ajoute un certificat client : le serveur vérifie aussi l'identité du client, ce qui est courant entre services ou pour des accès sensibles. Il exige une gestion rigoureuse de la distribution, de la rotation et de la révocation. Les listes de révocation (CRL) et le protocole OCSP sont souvent en échec ouvert ; des certificats courts avec renouvellement automatisé réduisent le risque. Ne désactivez jamais la vérification TLS en production (`curl -k`) pour « faire passer » une requête : cela masque une attaque de l'homme du milieu et empêche de détecter une expiration.

### 6.3 HTTP : versions, proxy et timeouts

HTTP est un protocole requête-réponse avec méthodes (`GET`, `POST`, etc.), en-têtes, codes de statut et corps. HTTP/1.1 réutilise une connexion **keep-alive** mais traite une requête à la fois ; HTTP/2 multiplexe plusieurs flux sur une connexion TCP, compresse les en-têtes avec HPACK et applique un contrôle de flux par flux, mais peut souffrir du blocage en tête de file lorsque TCP perd un segment ; HTTP/3 déplace le multiplexage sur QUIC/UDP avec des flux indépendants et des handshakes plus courts. `curl --http2` et le champ `%{http_version}` de `curl -w` montrent la version réellement négociée.

Un **proxy** ou un équilibreur de charge ajoute un saut, des timeouts et parfois du buffering. Un proxy HTTPS établit un tunnel `CONNECT hôte:443` : il voit la cible et le SNI, mais TLS reste de bout en bout. Les variables `http_proxy`, `https_proxy`, `no_proxy` et `ALL_PROXY` changent le chemin ; un proxy mal configuré produit des erreurs de connexion ou un `407 Proxy Authentication Required`. Les codes HTTP orientent le diagnostic : `401`/`403` concernent l'authentification ou l'autorisation, `404` la ressource, `429` une limite de débit, `502`/`503`/`504` un problème de proxy ou d'amont, et un timeout peut venir du réseau, du DNS, d'un pare-feu ou d'une application bloquée.

`curl -w` décompose le temps par phase : `time_namelookup` (DNS), `time_connect` (TCP), `time_appconnect` (TLS), `time_pretransfer` et `time_starttransfer` (premier octet). C'est l'outil le plus direct pour localiser la lenteur. Si `time_connect` domine, cherchez un routage, un SYN perdu ou un pare-feu ; si `time_appconnect` domine, inspectez TLS, la chaîne et les certificats ; si `time_starttransfer` domine, l'application ou une dépendance en amont est lente. Un exemple chiffré : avec un RTT de 20 ms, un handshake TCP coûte un RTT, TLS 1.3 un autre RTT, soit 40 ms avant la requête ; une API qui répond en 150 ms côté serveur perçoit donc environ 190 ms de latence totale si la connexion n'est pas réutilisée.

Les timeouts doivent être bornés explicitement : `--connect-timeout` limite l'établissement, `--max-time` la requête complète. Un client sans timeout peut attendre indéfiniment sur un flux bloqué. `--resolve example.com:443:203.0.113.10` force une adresse IP sans modifier le DNS, ce qui permet d'isoler un cache ou une répartition. `-L` suit les redirections, `-D -` affiche les en-têtes, et `-o /dev/null` ne conserve pas le corps. Pour un diagnostic, activez `-v` ou `--trace-time` et comparez plusieurs résolutions ou plusieurs backends.

### 6.4 Diagnostiquer DNS, TLS et HTTP dans l'ordre

La règle est de suivre les couches dans l'ordre : nom, TCP, TLS, HTTP. On vérifie d'abord ce que voit l'application avec `getent hosts <nom>` ou `resolvectl query <nom>`, puis on interroge un serveur précis avec `dig @<serveur> <nom>`. On teste ensuite le port avec `nc -vz <ip> <port>` ou `curl` avec un court `--connect-timeout`, puis TLS avec `openssl s_client`, et seulement ensuite la requête HTTP complète. Sauter une étape fait accuser TLS alors que le port est filtré, ou accuser le DNS alors que le certificat est expiré.

Un scénario chiffré : `curl -w '%{time_namelookup} %{time_connect} %{time_appconnect} %{time_starttransfer} %{time_total}'` retourne `0.002 1.020 1.080 1.090 1.100`. Le DNS est rapide, le TCP prend environ une seconde : le SYN est probablement perdu ou filtré, ou le serveur met du temps à répondre. Si le résultat est plutôt `0.002 0.040 1.060 1.070 1.080`, le TCP est sain et le TLS est lent, ce qui oriente vers une chaîne de certificats, une révocation lente ou un algorithme coûteux. Si `time_starttransfer` domine, le réseau et TLS sont hors de cause et il faut regarder l'application, la base ou le proxy.

Les erreurs typiques se classent par couche. DNS : `NXDOMAIN`, `SERVFAIL`, timeout, cache périmé, `ndots` et suffixes de recherche. TCP : `Connection refused` (port fermé ou `RST`), `No route to host`, timeout (pare-feu `drop`, routage, MTU). TLS : chaîne incomplète, nom absent du SAN, certificat expiré, horloge décalée, `SNI` incorrect, échec mTLS. HTTP : code d'erreur, redirection en boucle, proxy mal configuré, en-tête trop grand, réponse tronquée. Pour chaque couche, préférez une commande qui prouve l'étape suivante : `nc` prouve le port, `openssl s_client` prouve le handshake, `curl` prouve la réponse applicative.

| Étape | Commande de preuve | Échec observé |
|---|---|---|
| Résolution | `getent hosts`, `dig`, `resolvectl query` | `NXDOMAIN`, `SERVFAIL`, timeout |
| Port TCP | `nc -vz`, `ss -tn` | Refus, timeout, route |
| TLS | `openssl s_client -showcerts` | Chaîne, SAN, date, mTLS |
| Requête HTTP | `curl -sS -D - -o /dev/null` | Code, redirection, proxy |
| Temps par phase | `curl -w`, `--trace-time` | Phase dominante |

### 6.5 Pièges et bonnes pratiques applicatives

Le piège principal est de désactiver la vérification TLS ou de forcer un en-tête `Host` pour masquer une erreur de nom. Un autre est de conclure « DNS cassé » parce que `curl` échoue, sans distinguer les phases ; `dig` peut répondre parfaitement alors que le port est filtré. Les caches sont une source fréquente de confusion : un changement d'enregistrement reste invisible jusqu'à l'expiration du TTL, et un cache négatif peut prolonger une panne après correction. Les proxys ajoutent des variables d'environnement invisibles dans les scripts ; vérifiez le proxy effectif avant de déboguer une connexion directe.

La performance se travaille aussi par couches : réutiliser les connexions et les sessions TLS réduit les RTT, un pool bien dimensionné évite les handshakes inutiles, et un cache DNS local bien configuré réduit les temps de résolution. Attention aux timeouts désynchronisés entre client, proxy et serveur : si le proxy ferme une connexion inactive au bout de 60 secondes alors que le client la garde plus longtemps, la réutilisation échoue en `RST` et les requêtes non idempotentes ne doivent pas être rejouées à l'aveugle.

Enfin, distinguez ce que TLS protège de ce qu'il ne protège pas : il chiffre le transport et authentifie le serveur, mais ne remplace ni l'autorisation applicative, ni la validation des entrées, ni la rotation des secrets. Un certificat valide ne prouve pas que l'application est saine. De même, HTTP/2 et HTTP/3 améliorent le multiplexage mais ne suppriment pas les limites du serveur ni la latence applicative.

## 5. L'application

**Objectifs du chapitre**

- Comprendre la résolution de noms Linux : `nsswitch.conf`, `resolv.conf`, `systemd-resolved`, cache et TTL.
- Lire les enregistrements DNS et diagnostiquer NXDOMAIN, SERVFAIL, timeouts et boucles de résolution.
- Expliquer TLS 1.3, chaîne de certification, SNI, ALPN, mTLS et vérification d'un certificat.
- Diagnostiquer une requête HTTP avec `curl`, `openssl s_client`, `tcpdump` et les logs du serveur.

**Mise en pratique guidée**

- **6.4 Atelier : diagnostiquer DNS, TLS et HTTP dans l'ordre** — suivre une panne de bout en bout avec des preuves.

## 6. La vérification

1. Pourquoi `getent hosts` et `dig` peuvent-ils donner des résultats différents ?
2. Quelle différence entre `NXDOMAIN`, `SERVFAIL` et un timeout DNS ?
3. Pourquoi un certificat valide pour `www.example.com` est-il refusé pour `api.example.com` ? Quel champ le contrôle ?
4. À quoi servent SNI et ALPN lors d'un handshake TLS ?
5. Pourquoi HTTP/2 peut-il être plus lent qu'HTTP/3 sur un réseau avec perte de paquets ?

<details>
<summary>Réponses</summary>

1. `getent` suit `nsswitch.conf` (`/etc/hosts`, DNS, résolveur système) tandis que `dig` interroge directement un serveur DNS et ne consulte pas `/etc/hosts` par défaut ; leurs caches et options diffèrent.
2. `NXDOMAIN` est une réponse autoritaire indiquant que le nom n'existe pas ; `SERVFAIL` indique un échec de résolution (DNSSEC, upstream, boucle) ; un timeout signifie qu'aucune réponse n'est revenue dans le délai.
3. Parce que le nom demandé n'est pas dans le `subjectAltName` du certificat. `CN` seul n'est plus suffisant pour les navigateurs modernes ; il faut un SAN `DNS:api.example.com`.
4. SNI indique au serveur quel nom de site le client cherche à joindre avant de présenter le certificat ; ALPN négocie le protocole applicatif (`h2`, `http/1.1`, `h3`) pendant le handshake.
5. Parce que HTTP/2 multiplexe sur une seule connexion TCP : une perte de paquet bloque la livraison de tous les flux (head-of-line TCP), alors que QUIC/HTTP/3 gère chaque flux indépendamment au-dessus d'UDP.

</details>

> **À retenir**
>
> - **Séparez DNS, TCP, TLS et HTTP** : à chaque couche sa commande et sa preuve (`dig`/`getent`, `nc`/`ss`, `openssl s_client`, `curl -v`).
> - **TLS vérifie une chaîne, un SAN et une date** ; `-k` ou `verify=False` masquent le problème au lieu de le résoudre.
> - **`resolv.conf` et `nsswitch.conf`** varient selon le processus et le conteneur ; vérifiez ceux du service concerné.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre la résolution de noms Linux : `nsswitch.conf`, `resolv.conf`, `systemd-resolved`, cache et TTL.
> - Lire les enregistrements DNS et diagnostiquer NXDOMAIN, SERVFAIL, timeouts et boucles de résolution.
> - Expliquer TLS 1.3, chaîne de certification, SNI, ALPN, mTLS et vérification d'un certificat.
> - Diagnostiquer une requête HTTP avec `curl`, `openssl s_client`, `tcpdump` et les logs du serveur.

**Durée** : 4 h · **Prérequis** : module 5 · **Atelier inclus**.

## 6.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 5, savoir lire une adresse IP et un port, et utiliser `curl` ou `dig` au moins une fois ; le handshake TLS et HTTP sont expliqués étape par étape.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| DNS / résolveur | Annuaire distribué nom → adresse / serveur qui interroge la hiérarchie et met en cache | Une résolution lente ou un cache périmé ajoute de la latence ou envoie vers la mauvaise adresse |
| Résolveur récursif / faisant autorité | Interroge racine, TLD et zones / détient la réponse officielle d'une zone | Un `SERVFAIL` ou timeout ne dit pas si le client, le récursif ou l'autorité est fautif |
| TTL | Durée de vie d'une réponse en cache | Après un changement, le trafic peut rester sur l'ancienne adresse jusqu'à expiration |
| A / AAAA / CNAME | Enregistrement IPv4 / IPv6 / alias vers un autre nom | Une réponse multiple ou un alias mal ciblé change la latence et la disponibilité |
| NXDOMAIN / SERVFAIL | Le nom n'existe pas / le résolveur n'a pas pu répondre | Deux causes différentes : ne pas conclure à un problème réseau unique |
| TLS | Protocole qui chiffre, intègre et authentifie une connexion | Protège l'ordre ou la requête, mais ne remplace pas l'autorisation applicative |
| Chaîne de certification | Certificat serveur → intermédiaires → CA racine de confiance | Une chaîne incomplète fait échouer le client même si le certificat est valide |
| SAN / SNI | Noms autorisés dans le certificat / nom envoyé en clair pour choisir le certificat | Un certificat bon pour `www` ne couvre pas `api`, même sur la même IP |
| ALPN | Négociation du protocole applicatif pendant TLS (h2, http/1.1) | Détermine si la connexion utilise HTTP/2 ou HTTP/1.1 |
| mTLS | TLS mutuel avec certificat client et serveur | Authentifie les sessions de trading dans les deux sens |
| HTTP/1.1, HTTP/2, HTTP/3 | Protocoles de requête/réponse, multiplexés ou sur QUIC/UDP | Les files HOL, la réutilisation de connexion et le proxy changent la latence |
| keep-alive / proxy | Réutilisation d'une connexion TCP / intermédiaire qui retransmet la requête | Réduit le coût des handshakes mais ajoute des timeouts et du buffering |
| `curl -w` | Expose les temps par phase : DNS, TCP, TLS, premier octet, total | Localise la couche lente sans deviner |

### Schéma : diagnostic dans l'ordre des couches

```text
nom -> getent/dig -> résolveur -> racine -> TLD -> autorité -> cache (TTL)
                                   | échec : NXDOMAIN, SERVFAIL, timeout
                                   v
IP -> route -> TCP (SYN/SYN-ACK/ACK) -> TLS (ClientHello/SNI/ALPN/certificat)
                                         | échec : chaîne, SAN, date, mTLS
                                         v
HTTP requête -> proxy/serveur -> réponse -> TTFB -> total
coût total ≈ DNS + TCP + TLS + attente serveur (+ réseau/proxy)
```

> **En production / hedge fund** : Sur le chemin critique, on évite une résolution DNS à chaque requête : les IP sont résolues et renouvelées de façon contrôlée, le TTL est surveillé, et les clients réutilisent les connexions TCP/TLS. Les certificats, leur expiration, leur chaîne et les SAN sont supervisés ; les sessions vers la venue sont en mTLS. Un proxy ou un load balancer doit être inclus dans le budget de latence et ses timeouts documentés.
>
> **Erreur de débutant** : Désactiver la vérification TLS « pour que ça marche », oublier le cache négatif/positif après un changement DNS, ou conclure « DNS cassé » alors que `curl` échoue au TCP ou au TLS. Un nom résolu vers une IP ne garantit pas que le port, le certificat et le serveur HTTP répondent.
>
> **À savoir expliquer** : L'ordre de diagnostic DNS → TCP → TLS → HTTP, la différence entre NXDOMAIN, SERVFAIL et timeout, le rôle de SNI, SAN, ALPN et mTLS, et pourquoi HTTP/2 peut souffrir du HOL sur une perte. Expliquez aussi pourquoi le DNS et les handshakes coûtent de la latence en production.

Le **DNS** est une base distribuée hiérarchique : les résolveurs récursifs interrogent les serveurs racine, les TLD et les serveurs faisant autorité, puis mettent en cache les réponses pendant leur **TTL**. Sur Linux, `/etc/resolv.conf`, `nsswitch.conf` et des résolveurs locaux (systemd-resolved, dnsmasq) déterminent l'ordre de résolution ; `ndots`, les domaines de recherche et les timeouts expliquent des résolutions lentes ou inattendues. Un cache DNS peut masquer un changement ou prolonger une panne : après une migration, le TTL compte autant que l'enregistrement.

**TLS** fournit confidentialité, intégrité et authentification du serveur via un certificat et une chaîne de confiance (CA racine, intermédiaires, nom, dates, usages). Le handshake négocie version, suites cryptographiques et clés de session ; **mTLS** ajoute l'authentification du client. Les erreurs classiques viennent d'une chaîne incomplète, d'un nom différent (SNI, SAN), d'une horloge décalée ou d'une révocation non vérifiée. TLS ne protège que le transport : il ne remplace pas l'autorisation applicative.

**HTTP** ajoute méthodes, en-têtes, statuts, corps, keep-alive, compression et versions (HTTP/1.1, HTTP/2, HTTP/3/QUIC). Un proxy ou un load balancer peut modifier les timeouts, la taille des en-têtes, le buffering et la réutilisation de connexions. Le diagnostic doit suivre l'ordre : résolution DNS, connectivité TCP, handshake TLS, requête HTTP, réponse et temps par étape. Le module montre comment utiliser `dig`, `curl`, `openssl` et les journaux pour localiser précisément la couche fautive.

## 6.1 La résolution de noms sur Linux

Une application appelle `getaddrinfo()`. La glibc consulte `nsswitch.conf` (`hosts: files dns myhostname` selon la distribution), puis `/etc/hosts`, puis les résolveurs de `/etc/resolv.conf`. Avec `systemd-resolved`, `resolv.conf` pointe souvent vers `127.0.0.53` et le résolveur gère cache, DNS par lien et `resolvectl`. Un conteneur ou un service peut avoir un `resolv.conf` différent : vérifiez toujours celui du processus (`/proc/<pid>/root/etc/resolv.conf`) et pas seulement celui de votre shell.

```bash
cat /etc/nsswitch.conf | grep '^hosts'
cat /etc/resolv.conf
resolvectl status 2>/dev/null | head -40
getent hosts example.com
```

Les options de `resolv.conf` comptent : `ndots:5` force l'essai des suffixes de recherche avant le nom absolu, ce qui génère des requêtes inutiles pour un FQDN sans point final ; `timeout` et `attempts` déterminent le temps avant échec ; `rotate` répartit les requêtes entre serveurs. Pour un nom externe, préférez un FQDN terminé par un point dans les scripts (`example.com.`) ou réglez `ndots` avec discernement.

Les enregistrements utiles sont `A`/`AAAA` (adresse), `CNAME` (alias), `MX` (mail), `TXT` (SPF/DKIM/vérification), `SRV` (service/port/cible), `NS` (serveurs autoritaires), `SOA` (série, TTL négatif), `CAA` (autorités de certification autorisées). Le TTL indique combien de temps un cache peut conserver la réponse ; il est ignoré par les caches négatifs selon le `SOA` minimum.

```bash
dig example.com A +noall +answer
dig example.com AAAA +short
dig example.com MX +short
dig +trace example.com 2>/dev/null | head -30
dig @1.1.1.1 example.com A
dig +norecurse @a.iana-servers.net example.com A
```

`SERVFAIL` indique que le résolveur a échoué (DNSSEC invalide, upstream injoignable, boucle) ; `NXDOMAIN` est une réponse autoritaire « le nom n'existe pas » ; un timeout n'est pas la même chose qu'un NXDOMAIN. `dig +trace` suit la délégation depuis la racine. `resolvectl query` peut montrer quel serveur a répondu.

**Pièges** : un cache local (systemd-resolved, navigateur, résolveur applicatif) peut masquer un changement DNS ; `dig` interroge un serveur précis et ne prouve pas ce que voit l'application ; un `search` multiple et `ndots` élevé peuvent transformer un nom court en plusieurs requêtes ; les conteneurs Kubernetes ont un `ndots:5` et des suffixes `svc.cluster.local` qui expliquent des résolutions lentes.

### 6.1.1 Anatomie d'une résolution récursive et rôle du cache

Un résolveur **récursif** fait le travail pour le client : il demande au serveur racine la délégation du TLD (`NS`, parfois avec des enregistrements « glue »), interroge le serveur du TLD qui délègue le domaine, puis le serveur faisant autorité qui répond `A`/`AAAA`. Le client est un simple **stub** : une requête récursive, une réponse finale. Les serveurs racine sont répliqués par anycast sous une même adresse.

Chaque réponse porte un **TTL** que le résolveur décrémente en cache ; une réponse négative (`NXDOMAIN`/`NODATA`) suit le `minimum` du `SOA` pour éviter de marteler les autorités. Les requêtes voyagent en UDP ; si la réponse est trop grande, le bit `TC` force un nouvel essai en TCP, et EDNS0 annonce une taille de buffer (souvent 1232 octets contre la fragmentation). `resolv.conf` essaie les résolveurs séquentiellement avec `timeout`/`attempts`, et `systemd-resolved` gère un DNS par lien avec des domaines de routage (`~corp.example`). Avec `ndots:5`, un nom sans point final déclenche d'abord les suffixes de `search`, ce qui multiplie les requêtes avant le FQDN absolu.

## 6.2 TLS : identité, chiffrement et vérification

TLS protège l'intégrité et la confidentialité d'une connexion et authentifie le serveur par un certificat. Le client vérifie que le certificat est signé par une autorité de confiance (`/etc/ssl/certs`), que le nom demandé figure dans le `subjectAltName` (SAN) et que la date de validité est bonne. Le **SNI** permet à un serveur d'héberger plusieurs noms sur une même IP ; l'**ALPN** négocie le protocole applicatif (`h2`, `http/1.1`). TLS 1.3 réduit le handshake à un aller-retour (0-RTT possible mais avec des risques de rejeu).

```bash
openssl s_client -connect example.com:443 -servername example.com -alpn h2 </dev/null
openssl s_client -connect example.com:443 -servername example.com -showcerts </dev/null | head -60
openssl x509 -in /etc/ssl/certs/ca-certificates.crt -noout -subject -issuer 2>/dev/null | head
```

Dans la sortie de `s_client`, vérifiez `Verify return code: 0 (ok)`, `protocol`, `cipher`, `ALPN protocol` et la chaîne de certificats. Un certificat auto-signé échoue à la vérification sauf si sa CA est ajoutée explicitement (`--cacert` ou `SSL_CERT_FILE`). Ne désactivez pas la vérification en production (`curl -k`, `verify=False`) : cela masque une attaque par homme du milieu et empêche de détecter une expiration.

**mTLS** ajoute un certificat client : le serveur demande et vérifie un certificat côté client. C'est utile pour les communications entre services et zéro confiance, mais il faut gérer la distribution, la rotation et la révocation (CRL/OCSP, ou certificats courts avec SPIFFE/SPIRE). Le nom du serveur peut différer de l'hôte contacté : vérifiez le SAN et utilisez `--resolve` ou un fichier `--connect-to` pour tester sans modifier `/etc/hosts`.

### 6.2.1 TLS 1.3, chaîne de confiance et modes d'échec

En TLS 1.3, le client envoie un `ClientHello` avec versions, part de clé éphémère (`key_share`), SNI et ALPN ; le serveur répond `ServerHello` avec sa part, puis certificat, preuve de possession de la clé et fin de handshake voyagent chiffrés. Le handshake tient en un aller-retour ; l'option 0-RTT autorise des données rejouables, donc à réserver aux requêtes idempotentes. Les clés de session dérivent d'un Diffie-Hellman éphémère (confidentialité persistante) et le chiffrement utilise AEAD (AES-GCM ou ChaCha20-Poly1305).

La validation d'un certificat cumule quatre contrôles : chaîne signée jusqu'à une racine du magasin de confiance, nom présent dans le `subjectAltName`, dates `notBefore`/`notAfter` valides, et `extendedKeyUsage` autorisant `serverAuth`. Un certificat peut être cryptographiquement sain mais refusé si l'hôte omet l'intermédiaire : `openssl s_client -showcerts` montre la chaîne et `openssl verify -CAfile` la vérifie hors ligne. Une horloge décalée donne un faux « expiré », et un SAN `www.example.com` ne couvre pas `api.example.com` malgré un `CN` court. La révocation CRL/OCSP est souvent en échec ouvert : certificats courts et rotation automatisée limitent le risque.

## 6.3 HTTP : versions, proxy et timeouts

`curl -v` montre la résolution, la connexion TCP, le handshake TLS, la requête et les en-têtes de réponse. Pour une URL HTTPS, `curl` utilise le proxy (`http_proxy`, `https_proxy`, `no_proxy`, `ALL_PROXY`) ou la configuration système ; un proxy mal configuré produit des erreurs `Failed to connect to ... port ...` ou des `407 Proxy Authentication Required`. Vérifiez le proxy effectif et la résolution séparément.

```bash
curl -v --max-time 10 https://example.com/ 2>&1 | head -60
curl -sS -D - -o /dev/null https://example.com/
curl --http1.1 -sS -o /dev/null -w '%{http_version} %{http_code} %{time_total}s\n' https://example.com/
curl --http2 -sS -o /dev/null -w '%{http_version} %{http_code} %{time_total}s\n' https://example.com/
curl --resolve example.com:443:93.184.216.34 https://example.com/ -o /dev/null
```

HTTP/1.1 utilise des connexions keep-alive ou une requête par connexion ; HTTP/2 multiplexe plusieurs flux sur une connexion TCP avec HPACK, mais peut souffrir du **head-of-line blocking TCP** ; HTTP/3 repose sur QUIC/UDP et réduit cette dépendance. Les timeouts (`--connect-timeout`, `--max-time`), la taille maximale de réponse et la gestion des redirections (`-L`) évitent des diagnostics interminables.

Codes et symptômes : `401/403` (authentification/autorisation), `404` (ressource), `429` (rate limit), `502/503/504` (proxy/upstream), `timeout` (réseau, DNS, firewall ou application bloquée), `SSL certificate problem` (chaîne, SAN, date, magasin de confiance). Ne concluez jamais « c'est le réseau » avant d'avoir isolé : `getent hosts <nom>`, `nc -vz <ip> <port>`, `curl`, puis capture des paquets.

### 6.3.1 Décomposer latence, proxy et multiplexage

`curl -w` découpe le temps : `time_namelookup` (DNS), `time_connect` (TCP), `time_appconnect` (TLS), `time_pretransfer` et `time_starttransfer` (premier octet applicatif). Si `time_connect` domine, cherchez routage, SYN perdu ou pare-feu ; si `time_appconnect` domine, inspectez TLS et certificats ; si `time_starttransfer` domine, l'application ou une base en amont est lente. Un proxy HTTPS établit un tunnel `CONNECT hôte:443` : il voit la cible et le SNI, mais TLS reste de bout en bout ; vérifiez `https_proxy` et `no_proxy` séparément du DNS.

HTTP/1.1 réutilise une connexion keep-alive mais traite une requête à la fois. HTTP/2 multiplexe des flux, compresse les en-têtes avec HPACK et applique un contrôle de flux par flux ; une perte TCP bloque tous les flux (head-of-line). HTTP/3 déplace ce multiplexage dans QUIC sur UDP, avec des flux indépendants et des handshakes plus courts. `--resolve` force une IP sans modifier DNS pour isoler un cache ou une répartition ; `--connect-timeout` et `--max-time` bornent les phases bloquantes.

## 6.4 Atelier : diagnostiquer DNS, TLS et HTTP dans l'ordre

**Objectif** : suivre une panne de bout en bout avec des preuves.

1. Vérifiez la résolution et la route indépendamment de l'application :

```bash
dig +short app.example.com
getent ahosts app.example.com
ip route get 198.51.100.20
curl -v --connect-timeout 3 https://app.example.com/ 2>&1 | head -40
```

2. Générez un certificat auto-signé avec SAN et lancez un serveur TLS local pour comprendre la vérification :

```bash
openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -keyout /tmp/lab.key -out /tmp/lab.crt \
  -subj '/CN=lab.local' -addext 'subjectAltName=DNS:lab.local'
openssl s_server -accept 8443 -cert /tmp/lab.crt -key /tmp/lab.key -www &
SPID=$!
sleep 1
curl -v --resolve lab.local:8443:127.0.0.1 https://lab.local:8443/ --max-time 5 2>&1 | head -40
curl -v --cacert /tmp/lab.crt --resolve lab.local:8443:127.0.0.1 https://lab.local:8443/ --max-time 5 2>&1 | head -20
kill $SPID
```

Sans `--cacert`, `curl` doit refuser le certificat (auto-signé). Avec `--cacert`, il doit réussir si le SAN est `lab.local`. Regardez aussi `openssl s_client -connect 127.0.0.1:8443 -servername lab.local </dev/null` avant de tuer le serveur, ou relancez-le dans un autre terminal.

3. Testez HTTP/1.1 et HTTP/2 sur un site public, puis comparez les temps de connexion, TLS et premier octet avec `curl -w` :

```bash
curl -sS -o /dev/null -w 'dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}\n' https://example.com/
```

4. **Scénario de panne** : un client reçoit `curl: (6) Could not resolve host`. Vérifiez `resolv.conf`, `getent`, `dig` vers le résolveur, puis `dig` directement vers un serveur public. Si `dig` public fonctionne mais pas le résolveur local, suspectez DNS local/policy/conteneur ; si rien ne fonctionne, vérifiez route, pare-feu UDP/TCP 53 et le proxy. Rédigez la séquence de commandes qui prouve chaque hypothèse.

**Critères de réussite** : vous savez distinguer un échec DNS, un échec TCP (port fermé/filtré), un échec TLS (chaîne/SAN/date) et un échec HTTP applicatif, avec une commande et une preuve pour chaque couche.

### Lecture pas à pas de l'atelier 6 et des commandes de diagnostic

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `dig +short` / `getent ahosts` | Interroge le résolveur et suit l'ordre de `nsswitch.conf` | Une ou plusieurs adresses, ou un échec explicite | `dig` et `getent` peuvent utiliser des résolveurs ou caches différents |
| `ip route get <ip>` | Montre la route réellement choisie et l'interface de sortie | Route cohérente avec l'IP résolue | Une route absente ou via une interface `down` échoue avant TCP |
| `curl -v --connect-timeout 3` | Déroule la séquence DNS, TCP, TLS et HTTP | Messages `Connected to`, `TLS handshake`, en-tête HTTP | Un timeout global masque la phase fautive : lisez les lignes intermédiaires |
| `openssl req ... -addext SAN` | Crée un certificat auto-signé pour `lab.local` | Fichiers `lab.crt` et `lab.key` | Sans SAN correct, le client refuse même avec le bon CN |
| `openssl s_server` + `curl --resolve` | Sert TLS localement et force la résolution vers `127.0.0.1` | `curl --cacert lab.crt` réussit ; sans `--cacert`, il refuse | Tester sur `127.0.0.1` sans `--resolve` casse le nom vérifié |
| `curl -w 'dns=... tcp=... tls=... ttfb=...'` | Mesure le coût de chaque phase | Les temps montrent quelle phase domine | Un TTFB élevé peut venir du serveur ou d'un proxy, pas du réseau |
| Scénario `Could not resolve host` | Compare `resolv.conf`, `getent`, `dig` local/public et la route | Isole cache, résolveur, zone ou pare-feu 53 | Le nom peut être en cache négatif ou bloqué par une politique DNS |
| Critère de réussite | Produit une preuve par couche | Commande + sortie distinguant DNS, TCP, TLS et HTTP | Ne pas conclure « réseau » sans avoir éliminé les couches suivantes |

Dans l'atelier, commencez par vérifier que l'horloge est correcte avant d'incriminer TLS : un certificat peut être refusé pour une date invalide. Pour un échec HTTP derrière proxy, vérifiez aussi les variables `HTTP_PROXY`/`HTTPS_PROXY` et les timeouts du proxy.

## 6.5 Quiz

1. Pourquoi `getent hosts` et `dig` peuvent-ils donner des résultats différents ?
2. Quelle différence entre `NXDOMAIN`, `SERVFAIL` et un timeout DNS ?
3. Pourquoi un certificat valide pour `www.example.com` est-il refusé pour `api.example.com` ? Quel champ le contrôle ?
4. À quoi servent SNI et ALPN lors d'un handshake TLS ?
5. Pourquoi HTTP/2 peut-il être plus lent qu'HTTP/3 sur un réseau avec perte de paquets ?

<details>
<summary>Réponses</summary>

1. `getent` suit `nsswitch.conf` (`/etc/hosts`, DNS, résolveur système) tandis que `dig` interroge directement un serveur DNS et ne consulte pas `/etc/hosts` par défaut ; leurs caches et options diffèrent.
2. `NXDOMAIN` est une réponse autoritaire indiquant que le nom n'existe pas ; `SERVFAIL` indique un échec de résolution (DNSSEC, upstream, boucle) ; un timeout signifie qu'aucune réponse n'est revenue dans le délai.
3. Parce que le nom demandé n'est pas dans le `subjectAltName` du certificat. `CN` seul n'est plus suffisant pour les navigateurs modernes ; il faut un SAN `DNS:api.example.com`.
4. SNI indique au serveur quel nom de site le client cherche à joindre avant de présenter le certificat ; ALPN négocie le protocole applicatif (`h2`, `http/1.1`, `h3`) pendant le handshake.
5. Parce que HTTP/2 multiplexe sur une seule connexion TCP : une perte de paquet bloque la livraison de tous les flux (head-of-line TCP), alors que QUIC/HTTP/3 gère chaque flux indépendamment au-dessus d'UDP.

</details>

> **À retenir**
>
> - **Séparez DNS, TCP, TLS et HTTP** : à chaque couche sa commande et sa preuve (`dig`/`getent`, `nc`/`ss`, `openssl s_client`, `curl -v`).
> - **TLS vérifie une chaîne, un SAN et une date** ; `-k` ou `verify=False` masquent le problème au lieu de le résoudre.
> - **`resolv.conf` et `nsswitch.conf`** varient selon le processus et le conteneur ; vérifiez ceux du service concerné.
<!-- DETAIL:FIN -->
