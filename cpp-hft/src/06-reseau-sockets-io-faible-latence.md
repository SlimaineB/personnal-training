# Module 6 : Réseau, sockets et I/O faible latence

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le moteur HFT reçoit le marché par le réseau et y envoie ses ordres. Le chemin d'un paquet, les options de socket et le mode d'attente des données décident d'une partie majeure de la latence de bout en bout. Ce chapitre relie le socket POSIX au flux d'événements et montre comment choisir entre pile noyau classique, `epoll`, `io_uring`, busy polling et contournement du noyau.

## 2. L'intuition

> **À retenir** : le réseau apporte coût, variance et pertes. UDP multicast pour le marché, TCP ou protocole séquencé pour l'ordre, buffers dimensionnés, vérification de taille avant lecture, détection des gaps et des doublons, politique bornée de réordonnancement. Choisissez l'interface d'I/O en fonction du budget de latence mesuré, pas de la mode ; horodatez au plus tôt avec une horloge monotone.

## 3. La construction mentale

![Carte du chapitre : Module 6 : Réseau, sockets et I/O faible latence](assets/parcours/06-reseau-sockets-io-faible-latence.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Du paquet à l'application : le pipeline réseau**
- **Sockets POSIX, UDP/TCP et options**
- **Multicast, séquencement et perte**
- **epoll, io_uring, busy polling, kernel bypass et horodatage**

## 4. Le mécanisme réel

### Du paquet à l'application : le pipeline réseau

Un paquet traverse une chaîne : PHY, NIC, écriture en mémoire par **DMA** (*Direct Memory Access*), notification au pilote, file de réception, traitement des *softirqs*, puis remise à l'application via un buffer ou un appel système. Chaque étape a un coût et une variance : coalescence des interruptions, réveil du thread, copie mémoire, appel système, planificateur, cache froid. La différence entre un traitement moyen et un traitement déterministe se joue souvent dans les rares paquets qui attendent une interruption ou un réveil.

Le transport typique du market data est **UDP multicast** : un émetteur vers un groupe d'abonnés, sans connexion, sans ordre ni livraison garantis. L'order entry utilise souvent TCP (flux ordonné et fiable, avec réassemblage et contrôle de congestion), parfois un protocole binaire sur UDP avec séquencement applicatif, ou des liaisons spécialisées. Le code doit donc gérer des **datagrammes** (un paquet UDP et ses limites), le *framing* applicatif, la perte, les gaps de séquence, la duplication, le tri et la reconnexion. Un datagramme peut être tronqué si le buffer de réception est trop petit : `recvfrom` rend alors la taille tronquée sans erreur, d'où l'importance de connaître la taille maximale du protocole et la MTU (*Maximum Transmission Unit*, souvent 1 500 octets sur Ethernet, jusqu'à 9 000 en jumbo).

Les sources de latence se classent en trois familles : le **coût** (copies, appels système, calcul), la **variance** (réveils, migrations, interruptions, planification) et les **pertes** (buffer plein, drops NIC, gaps). Le choix de l'interface d'I/O agit sur les trois. `recvfrom` bloquant est simple mais paie le réveil ; `epoll` gère beaucoup de flux mais ajoute un appel système ; le busy polling réduit le réveil mais consomme un cœur ; AF_XDP ou DPDK contourne la pile noyau mais exige matériel, pilotes et ingénierie. Commencez par mesurer la pile classique et ne complexifiez que si le budget l'exige.

### Sockets POSIX, UDP/TCP et options

Un socket est une extrémité de communication représentée par un **descripteur** (`int`), à fermer avec `close` sur tous les chemins, y compris d'erreur. Un socket UDP se crée avec `socket(AF_INET, SOCK_DGRAM, 0)` ; on associe une adresse et un port avec `bind`, on reçoit avec `recvfrom` et on émet avec `sendto`. Un socket TCP utilise `SOCK_STREAM`, puis `connect` côté client ou `bind`/`listen`/`accept` côté serveur. Le socket peut être créé non bloquant avec `SOCK_NONBLOCK` ou `O_NONBLOCK` : les opérations rendent alors `EAGAIN`/`EWOULDBLOCK` au lieu d'attendre. Vérifiez chaque appel et distinguez `EINTR` (interruption, à réessayer) d'une vraie erreur.

```cpp
// Motif minimal, sans gestion d'erreur complète :
// fd = socket(AF_INET, SOCK_DGRAM, 0);
// bind(fd, (sockaddr*)&addr, sizeof(addr)); // DNS: htons(port), htonl(adresse)
// n = recvfrom(fd, buf, sizeof(buf), MSG_DONTWAIT, &from, &from_len);
// n < 0 && errno == EAGAIN -> aucun datagramme disponible
// close(fd);
```

Les conversions d'adresse et de port passent par l'**endianness réseau** (big-endian) : `htons` pour le port, `htonl` pour l'adresse IPv4, `inet_pton` pour convertir une chaîne. La structure `sockaddr_in` se remplit après zéro-initialisation (`{}`), et `bind` reçoit un `reinterpret_cast<sockaddr*>` vers la vue générique : ce cast est l'un des rares légitimes car les types sont conçus pour l'aliasing. Un `std::unique_ptr` avec deleter `close` évite d'oublier la fermeture.

| Option | Effet | Précaution |
|---|---|---|
| `SO_REUSEADDR` / `SO_REUSEPORT` | réutiliser un port, répartir des flux | attention aux doubles abonnements multicast |
| `TCP_NODELAY` | désactive Nagle pour les petits messages TCP | plus de paquets, mais latence réduite |
| `SO_RCVBUF` / `SO_SNDBUF` | tailles de buffers noyau | dimensionner selon débit et rafales, mesurer |
| `SO_BUSY_POLL` | polling actif côté noyau | consomme du CPU, dépend du pilote |
| `SO_TIMESTAMPING` / `SO_TIMESTAMPNS` | horodatage noyau ou matériel | vérifier source et précision |
| `IP_ADD_MEMBERSHIP` | rejoindre un groupe multicast | préciser l'interface et le filtre |

Deux pièges classiques : confondre `recv` sur UDP avec un flux TCP (un datagramme est une unité indivisible, pas un octet-stream), et croire qu'un `recvfrom` qui rend `n` garantit la taille maximale du protocole. En UDP, un buffer de 2 048 octets tronque silencieusement un datagramme de 9 000. En TCP, `recv` peut rendre moins d'octets que demandé : le framing applicatif doit accumuler jusqu'à une longueur complète, sinon le parseur lit un message incomplet. Enfin, une socket non bloquante dont on ignore `EAGAIN` boucle ou plante ; une socket bloquante dans le hot path fait pire encore.

### Multicast, séquencement et perte

Un flux **multicast** est identifié par un groupe et un port ; l'application rejoint le groupe et reçoit les datagrammes émis par la source, tandis que les switches et NIC dupliquent le flux. UDP ne garantit ni ordre ni livraison : les protocoles de marché ajoutent un numéro de **séquence**, des messages de *heartbeat*, des *snapshots* et des fins de session. Le récepteur doit appliquer une discipline stricte, dans cet ordre :

1. Vérifier la taille minimale du datagramme et le type de message avant toute lecture de champ.
2. Lire la séquence et détecter gaps, doublons et messages hors ordre.
3. Appliquer une politique bornée : buffer de réordonnancement de taille fixe, demande de retransmission, chargement d'un snapshot, ou déclaration d'instrument **incomplet**.
4. Ne jamais allouer par message : buffers pré-alloués, parseur dans une arène.
5. Horodater à l'arrivée, si possible au niveau NIC, avant tout traitement coûteux.

Le nombre de séquences manquantes se calcule par différence : si la séquence attendue est 1 000 et que le message reçu porte 1 003, il manque 1 001 et 1 002. Un buffer de réordonnancement doit avoir une taille maximale et une politique claire quand il est plein : rejeter le plus ancien, marquer l'instrument incomplet ou déclencher une resynchronisation. Un flux externe ne doit jamais faire grandir une structure sans borne. Un **snapshot** est un état complet à un instant, échangé sur un canal séparé ou encapsulé ; il permet de repartir d'un carnet cohérent quand le gap est trop ancien ou le buffer insuffisant.

Les pièges de robustesse : un doublon doit être ignoré sans réappliquer son effet (sinon une quantité est décrémentée deux fois) ; un message hors ordre (séquence inférieure mais nouvelle) est souvent ignoré ou bufferisé selon le protocole ; un saut de session réinitialise les séquences et impose un snapshot ; une perte prolongée ne doit jamais bloquer indéfiniment le moteur, mais mener à un mode dégradé et à une alerte. Ces règles seront codées au chapitre 10 et testées par fuzzing et scénarios synthétiques.

### epoll, io_uring, busy polling, kernel bypass et horodatage

`epoll` surveille plusieurs descripteurs et rend ceux qui sont prêts. On crée l'instance avec `epoll_create1(0)`, on ajoute un descripteur avec `epoll_ctl(..., EPOLL_CTL_ADD, fd, &ev)` où `ev.events = EPOLLIN` et `ev.data.fd = fd`, puis on appelle `epoll_wait(ep, events, max, timeout)` qui rend le nombre d'événements prêts (0 si timeout, -1 en erreur). Une boucle réelle parcourt les `events[i]`, lit chaque socket non bloquante jusqu'à `EAGAIN`, et traite `EPOLLERR`/`EPOLLHUP` par une fermeture ou une reconnexion. `EPOLLIN` n'est qu'une indication de lisibilité, pas une garantie qu'un datagramme complet est disponible ; l'ordre des événements n'est pas garanti.

```text
epoll_create1(0) -> ep
epoll_ctl(ep, EPOLL_CTL_ADD, fd, {EPOLLIN, fd})
n = epoll_wait(ep, events, 8, timeout_ms)
```

`epoll` est adapté à de nombreuses connexions ou à des flux hétérogènes (réseau, timers, signaux) ; pour un flux unique critique, une boucle de `recvfrom` non bloquante peut être plus simple et plus déterministe. **`io_uring`** soumet des opérations asynchrones (lecture, écriture, `recv`, `send`, timeouts) via des anneaux partagés et réduit les appels système ; il est utile pour des charges mixtes mais n'est pas automatiquement plus rapide qu'`epoll` ou le busy polling sur un flux unique. Vérifiez la version du noyau, les restrictions de sécurité (`io_uring_disabled`) et les politiques de l'entreprise.

Le **busy polling** consiste à interroger activement plutôt qu'à attendre une interruption :

| Niveau | Principe | Avantage | Coût / risque |
|---|---|---|---|
| Pile noyau + IRQ | interruption à l'arrivée | simple, économe | réveil, softirq, ordonnanceur, variance |
| Busy polling noyau (`SO_BUSY_POLL`) | le noyau poll la NIC pendant `recv` | moins de réveils | CPU consommé, support pilote |
| AF_XDP / DPDK | accès direct aux files NIC depuis l'espace utilisateur | latence et débit élevés | matériel, pilotes, huge pages, isolation |

**AF_XDP** associe un socket XDP à une UMEM et à des anneaux (RX/TX/FILL/COMPLETION) ; **DPDK** prend en charge les files et le polling dans une application dédiée. Dans les deux cas, l'application devient responsable de la configuration des queues, du DMA, de la mémoire et de la supervision : ce n'est pas un flag de compilation mais un sous-système à part entière, à intégrer avec l'horodatage, la sécurité et le runbook.

Pour l'**horodatage**, la référence du *tick-to-trade* est souvent l'horodatage matériel de la NIC ou du switch, synchronisé par PTP. Côté C++, `clock_gettime(CLOCK_MONOTONIC_RAW)` via vDSO coûte quelques dizaines de nanosecondes et ne recule pas ; `CLOCK_REALTIME` sert à corréler avec les logs, à condition d'accepter les ajustements d'heure. `SO_TIMESTAMPING` peut fournir un horodatage matériel associé au paquet ; lisez la documentation de votre NIC et de votre noyau. N'utilisez pas `gettimeofday` pour des durées (il peut reculer), ne comparez pas des horloges non synchronisées sans documenter l'incertitude, et n'instrumentez jamais chaque paquet avec une écriture disque ou un log synchrone : compteurs par cœur, histogrammes en mémoire et thread de télémétrie hors du chemin critique.

Les pièges de sécurité et de robustesse ferment le chapitre : ne jamais interpréter un datagramme sans vérifier taille, bornes et valeurs ; rejeter explicitement un message trop grand plutôt que de le tronquer ; traiter `EINTR` ; fermer les descripteurs par RAII ; ne pas désactiver les protections du compilateur ou de la pile pour « gagner quelques nanosecondes » sans analyse de risque et mesure. Un parseur réseau est une surface hostile : le chapitre 10 en fait un principe de conception.

## 5. L'application

**Objectifs du chapitre**

- Comprendre le chemin d'un paquet de la NIC à l'application et les sources de latence.
- Écrire un récepteur/émetteur POSIX UDP efficace, non bloquant et sans allocations.
- Choisir entre pile noyau classique, `epoll`, `io_uring`, busy polling et kernel bypass.
- Configurer les options sockets utiles et comprendre leurs pièges.
- Horodater et mesurer un flux sans casser le déterminisme.

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Pourquoi un buffer de réception UDP trop petit peut-il produire un bug silencieux ?
2. Quelle option réduit le délai d'envoi de petits messages TCP, et quel est son inconvénient ?
3. Pourquoi `SO_BUSY_POLL` n'est-il pas gratuit ?
4. Quand `epoll` est-il préférable à une boucle de polling sur un socket unique ?
5. Pourquoi un log synchrone dans le callback de réception ruine-t-il la latence de queue ?

<details>
<summary>Réponses</summary>

1. Le datagramme est tronqué à la taille du buffer et l'application peut interpréter un message incomplet comme valide si elle ne vérifie pas la taille et les champs de longueur.
2. `TCP_NODELAY` désactive Nagle et envoie immédiatement ; il augmente le nombre de petits paquets et la charge réseau/CPU.
3. Le thread ou le noyau consomme des cycles à poller en continu ; cela réduit la disponibilité des cœurs, chauffe le CPU et peut déclencher throttling.
4. Quand il faut surveiller plusieurs flux ou gérer des connexions nombreuses et hétérogènes ; pour un flux unique très critique, une boucle non bloquante dédiée peut être plus déterministe.
5. L'écriture disque, le formatage, les verrous et les allocations ajoutent une latence et une variance imprévisibles sur chaque message, et peuvent bloquer le thread producteur/consommateur.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre le chemin d'un paquet de la NIC à l'application et les sources de latence.
> - Écrire un récepteur/émetteur POSIX UDP efficace, non bloquant et sans allocations.
> - Choisir entre pile noyau classique, `epoll`, `io_uring`, busy polling et kernel bypass.
> - Configurer les options sockets utiles et comprendre leurs pièges.
> - Horodater et mesurer un flux sans casser le déterminisme.

**Durée** : 3 h · **Prérequis** : modules 1 à 5 et bases réseau Linux.

## 6.0 Comprendre les concepts

**Prérequis et vocabulaire.** Il faut être à l'aise avec les appels système (`open`/`read`/`write`/`close`), les descripteurs de fichier, `errno` et les types de largeur fixe (modules C.8 et 2). Vocabulaire réseau : *socket* (extrémité d'une communication, représentée par un descripteur), *descripteur* (`int` rendu par `socket`, à fermer avec `close`), *UDP* (datagrammes sans connexion, sans ordre ni livraison garantis), *TCP* (flux ordonné et fiable, avec réassemblage et contrôle de congestion), *multicast* (un émetteur vers un groupe d'abonnés), *datagramme* (un paquet UDP et ses limites), *MTU* (taille maximale d'une unité de transmission), *port* (identifiant de service), *endianness réseau* (big-endian, conversions `htons`/`htonl`), *socket non bloquant* (`SOCK_NONBLOCK`/`O_NONBLOCK`, rend `EAGAIN` au lieu d'attendre), *`epoll`* (multiplication de descripteurs surveillés), *busy polling* (interroger activement au lieu d'attendre une interruption), *kernel bypass* (AF_XDP/DPDK, contourner la pile noyau) et *variance de queue* (pics de latence p99/p99.9). Le module 5 a fourni les files sans verrou ; ce module branche le moteur sur le **réseau**.

Le chemin réseau d'un serveur HFT est un pipeline : le paquet arrive au PHY, traverse la NIC, est écrit en mémoire par DMA, notifié au pilote, puis remis à l'application via une file ou un buffer. Chaque étape a un coût et une variance : coalescence des interruptions, traitement des softirqs, copies mémoire, appels système, planification du thread, cache froid. La différence entre un traitement « moyen » et un traitement déterministe se joue souvent dans les rares paquets qui attendent une interruption ou un réveil.

Pour le market data, le transport typique est **UDP multicast** (un flux par canal, plusieurs abonnés) ; pour l'order entry, on trouve TCP, des protocoles binaires sur UDP avec séquencement applicatif, ou des liaisons spécialisées. Le code C/C++ doit donc gérer des datagrammes, le framing applicatif, la perte, les gaps de séquence, la duplication, le tri et la reconnexion. Les protocoles et les ordres exacts sont détaillés dans le module 7 et dans le cours *Trading & Market Data Infrastructure*.

Le choix de l'interface d'I/O est un arbitrage : `recvfrom` bloquant est simple mais paie le réveil ; `epoll` gère beaucoup de flux mais ajoute un appel système ; busy polling sur un socket UDP réduit le réveil mais consomme un cœur ; AF_XDP/DPDK contourne la pile noyau mais exige du matériel, des pilotes et une ingénierie lourde. Commencez par mesurer la pile classique et ne complexifiez que si le budget l'exige.

## 6.1 Sockets POSIX : UDP, TCP et options

Un socket UDP se crée avec `socket(AF_INET, SOCK_DGRAM, 0)`. Pour recevoir, `bind` associe une adresse et un port ; `recvfrom` remplit un buffer et l'adresse source. Pour émettre, `sendto` cible une adresse. Un socket TCP se crée avec `SOCK_STREAM`, puis `connect` (client) ou `bind`/`listen`/`accept` (serveur). Vérifiez chaque appel et gérez `EINTR` sur les opérations bloquantes.

```cpp
#include <arpa/inet.h>
#include <cerrno>
#include <cstring>
#include <iostream>
#include <sys/socket.h>
#include <unistd.h>

int main() {
    int fd = ::socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) {
        std::perror("socket");
        return 1;
    }
    int reuse = 1;
    ::setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse));

    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(9999);
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    if (::bind(fd, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) < 0) {
        std::perror("bind");
        ::close(fd);
        return 1;
    }

    char buffer[2048];
    sockaddr_in from{};
    socklen_t from_len = sizeof(from);
    ssize_t n = ::recvfrom(fd, buffer, sizeof(buffer), MSG_DONTWAIT,
                           reinterpret_cast<sockaddr*>(&from), &from_len);
    if (n < 0) {
        if (errno == EAGAIN || errno == EWOULDBLOCK) {
            std::cout << "aucun datagramme disponible\n";
        } else {
            std::perror("recvfrom");
        }
    } else {
        std::cout << "recu " << n << " octets\n";
    }
    ::close(fd);
    return 0;
}
```

**Lecture guidée.** `#include <arpa/inet.h>` fournit `htons`, `htonl`, `INADDR_LOOPBACK` et les conversions d'adresses ; `<sys/socket.h>` fournit `socket`, `bind`, `setsockopt`, `recvfrom`, `sockaddr` et `socklen_t` ; `<unistd.h>` fournit `close`. `::socket(AF_INET, SOCK_DGRAM, 0)` crée un socket IPv4 de type datagramme (UDP) ; le préfixe `::` force la fonction de l'espace global (utile si un `using namespace std` a été ajouté). Le retour est un descripteur `fd >= 0` ou `-1` avec `errno`. `::setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse))` passe l'adresse d'un `int` et sa taille ; `SOL_SOCKET` indique le niveau socket, `SO_REUSEADDR` permet de réutiliser rapidement une adresse locale en `TIME_WAIT`. `sockaddr_in addr{};` initialise toute la structure à zéro, puis `sin_family = AF_INET`, `sin_port = htons(9999)` (conversion du port hôte vers l'ordre réseau big-endian) et `sin_addr.s_addr = htonl(INADDR_LOOPBACK)` (127.0.0.1). `::bind(fd, reinterpret_cast<sockaddr*>(&addr), sizeof(addr))` est le motif POSIX : `sockaddr_in` est une vue spécialisée de la structure générique `sockaddr`, d'où le `reinterpret_cast` sur un pointeur dont l'alignement est compatible ; si `bind` rend `< 0`, le code affiche l'erreur et ferme `fd` avant de sortir. `char buffer[2048];` est un tampon sur la pile (RSI) ; `sockaddr_in from{};` recevra l'adresse de l'émetteur ; `socklen_t from_len = sizeof(from);` est passé **par adresse** car `recvfrom` écrit la longueur réelle de l'adresse source. `::recvfrom(fd, buffer, sizeof(buffer), MSG_DONTWAIT, reinterpret_cast<sockaddr*>(&from), &from_len)` tente une lecture non bloquante : s'il n'y a aucun datagramme, `n == -1` et `errno == EAGAIN` ou `EWOULDBLOCK` ; le code le distingue d'une vraie erreur (`std::perror`). Si `n > 0`, `n` est le nombre d'octets utiles dans `buffer`. Comme aucun paquet n'est envoyé, l'exécution normale affiche :

```text
aucun datagramme disponible
```

`::close(fd)` libère le descripteur sur tous les chemins. En production, enveloppez le descripteur dans un `std::unique_ptr` avec un deleter `::close` pour ne pas oublier les fermetures en cas d'erreur. Un tampon de 2048 octets tronquerait silencieusement un datagramme plus grand : connaissez la taille maximale de votre protocole (et du MTU) et préférez un tampon dimensionné en conséquence.

Options utiles :

- `TCP_NODELAY` : désactive l'algorithme de Nagle pour les petits messages TCP ; réduit la latence mais peut augmenter le nombre de paquets.
- `SO_REUSEADDR` / `SO_REUSEPORT` : partage ou réutilisation de port ; attention à la répartition des flux et aux doubles abonnements multicast.
- `SO_RCVBUF` / `SO_SNDBUF` : tailles de buffers ; dimensionnez selon le débit et la rafale, pas au hasard.
- `SO_BUSY_POLL` : polling actif côté noyau (si supporté) ; réduit la latence de réveil mais consomme du CPU.
- `SO_TIMESTAMPING` / `SO_TIMESTAMPNS` : horodatage noyau ou matériel ; vérifiez la source et la précision.
- `IP_ADD_MEMBERSHIP` : rejoindre un groupe multicast ; sur plusieurs interfaces, précisez l'interface et le filtre.

**Erreur classique** : confondre `recv` sur UDP et flux TCP. Un datagramme UDP peut être tronqué si le buffer est trop petit ; `recvfrom` retourne alors la taille tronquée sans erreur. Prévoyez la taille maximale (par exemple 1500/9000 octets ou plus selon le MTU) et vérifiez le protocole.

## 6.2 Multicast, séquencement et perte

Un flux multicast est identifié par un groupe et un port ; l'application rejoint le groupe et reçoit les datagrammes émis par la source. Les switches et NIC dupliquent le flux, mais UDP ne garantit ni ordre ni livraison. Les protocoles de marché ajoutent un numéro de séquence, des messages de heartbeat, de snapshot et de fin de session.

Le récepteur doit :

1. Vérifier la taille minimale du datagramme et le type de message.
2. Lire le numéro de séquence et détecter les gaps, doublons et messages hors ordre.
3. Appliquer la politique de récupération : buffer de réordonnancement borné, demande de retransmission, snapshot, ou déclaration d'instrument incomplet.
4. Ne jamais allouer par message : buffers pré-alloués, parser dans une arène.
5. Horodater à l'arrivée (et si possible au niveau NIC) avant tout traitement coûteux.

## 6.3 `epoll`, `io_uring` et boucles d'événements

`epoll` surveille plusieurs descripteurs et retourne ceux qui sont prêts. Il est adapté à un serveur gérant de nombreuses connexions ou à des flux hétérogènes (réseau, timers, signaux). Pour un flux unique à très faible latence, le busy polling sur un socket non bloquant peut être plus simple et plus déterministe.

```cpp
#include <cerrno>
#include <iostream>
#include <sys/epoll.h>
#include <sys/socket.h>
#include <unistd.h>

int main() {
    int ep = ::epoll_create1(0);
    if (ep < 0) return 1;
    int fd = ::socket(AF_INET, SOCK_DGRAM | SOCK_NONBLOCK, 0);
    if (fd < 0) { ::close(ep); return 1; }
    epoll_event ev{};
    ev.events = EPOLLIN;
    ev.data.fd = fd;
    if (::epoll_ctl(ep, EPOLL_CTL_ADD, fd, &ev) < 0) {
        std::perror("epoll_ctl");
    }
    epoll_event events[8];
    int n = ::epoll_wait(ep, events, 8, 0);
    if (n < 0) {
        std::perror("epoll_wait");
    } else {
        std::cout << "prets=" << n << "\n";
    }
    ::close(fd);
    ::close(ep);
    return 0;
}
```

**Lecture guidée.** `::epoll_create1(0)` crée un descripteur `ep` qui représente une instance `epoll` (un ensemble de descripteurs surveillés) ; en cas d'échec il rend `-1`, et on sort sans rien fermer. `::socket(AF_INET, SOCK_DGRAM | SOCK_NONBLOCK, 0)` crée un socket UDP **non bloquant** dès la création : les lectures suivantes rendraient `EAGAIN` au lieu de dormir. `epoll_event ev{};` zéro-initialise l'événement ; `ev.events = EPOLLIN;` demande à être notifié quand le descripteur est lisible ; `ev.data.fd = fd;` attache le descripteur à l'événement pour le retrouver dans `events[i].data.fd`. `::epoll_ctl(ep, EPOLL_CTL_ADD, fd, &ev)` ajoute `fd` à l'ensemble ; les autres opérations sont `EPOLL_CTL_MOD` et `EPOLL_CTL_DEL`. `epoll_event events[8];` est un tableau de réception des événements prêts. `::epoll_wait(ep, events, 8, 0)` attend au plus `8` événements avec un timeout de `0` milliseconde (retour immédiat) : il rend le nombre d'événements prêts, `0` si aucun, `-1` en cas d'erreur ou d'interruption (`errno`). Ici personne n'a envoyé de paquet, donc `n` vaut `0` et le programme affiche `prets=0`. N'affichez pas `errno` sans erreur : la valeur n'est significative que si l'appel a rendu `-1`. `::close(fd)` puis `::close(ep)` libèrent les deux descripteurs.

En boucle réelle, on utilise un timeout (ou `-1` pour attendre indéfiniment), on parcourt `for (int i = 0; i < n; ++i) { int fd = events[i].data.fd; ... }`, et chaque lecture non bloquante boucle jusqu'à `EAGAIN` pour vider la file du socket. Un événement `EPOLLERR` ou `EPOLLHUP` doit déclencher la fermeture ou la reconnexion ; `EPOLLIN` n'est qu'une indication de lisibilité, pas une garantie qu'un datagramme complet est disponible. Pour un unique flux critique, une boucle de `recvfrom` non bloquant peut être plus simple qu'`epoll` ; pour plusieurs sockets, timers ou signaux, `epoll` évite de parcourir tous les descripteurs. `epoll_wait` retourne les descripteurs prêts dans un ordre non garanti et n'est pas un mécanisme de temps réel dur.

`io_uring` permet de soumettre des opérations asynchrones (lecture, écriture, `recv`, `send`, timeouts) via des anneaux partagés et de réduire les appels système. Il est utile pour des charges mixtes, mais sa latence et sa complexité ne le rendent pas automatiquement supérieur à `epoll` ou au busy polling pour un flux unique. Vérifiez la version du noyau, les restrictions de sécurité (`io_uring_disabled`) et les politiques de l'entreprise.

## 6.4 Busy polling et kernel bypass

Trois niveaux d'optimisation :

| Niveau | Principe | Avantage | Coût / risque |
|---|---|---|---|
| Pile noyau + IRQ | Interruption à l'arrivée | Simple, économe | Réveil, softirq, ordonnanceur, variance |
| Busy polling noyau (`SO_BUSY_POLL`) | Le noyau poll la NIC pendant `recv` | Moins de réveils | CPU consommé, support pilote |
| AF_XDP / DPDK | Accès direct aux files NIC depuis l'espace utilisateur | Latence et débit élevés | Matériel, pilotes, huge pages, isolation, complexité |

AF_XDP associe un socket XDP à une UMEM et à des anneaux (RX/TX/FILL/COMPLETION) ; DPDK prend en charge les files et le polling dans une application dédiée. Dans les deux cas, l'application devient responsable de la configuration des queues, des filtres, du DMA, de la mémoire et de la supervision. Ce n'est pas un « flag de compilation » : c'est un sous-système à part entière, à tester et à intégrer avec l'horodatage, la sécurité et le runbook.

## 6.5 Horodatage et mesure

Pour le tick-to-trade, l'horloge de référence est souvent l'horodatage matériel de la NIC ou du switch, synchronisé par PTP. Côté C++, vous pouvez lire `clock_gettime(CLOCK_MONOTONIC_RAW)` via vDSO (coût de quelques dizaines de nanosecondes) ou `clock_gettime(CLOCK_REALTIME)` pour corréler avec des logs, mais la précision et la dérive dépendent de la configuration. Pour les sockets, `SO_TIMESTAMPING` peut fournir un timestamp matériel associé au paquet ; lisez la documentation de votre NIC et de votre noyau.

Ne prenez pas un timestamp avec `gettimeofday` pour des durées ; il peut reculer. Ne comparez pas des horloges non synchronisées entre deux machines sans documenter l'incertitude. Enfin, instrumenter chaque paquet avec une écriture disque ou un log synchrone détruit la latence : utilisez des compteurs par cœur, des histogrammes en mémoire et un thread de télémétrie hors du chemin critique.

## 6.6 Pièges de sécurité et de robustesse

- Un datagramme externe ne doit jamais être interprété sans vérifier sa taille, ses bornes et ses valeurs.
- Un buffer de réception trop petit tronque silencieusement un message ; préférez une taille maximale documentée et un rejet explicite.
- `recvfrom` peut retourner `EINTR` ; ne confondez pas interruption et erreur fatale.
- Les descripteurs et sockets doivent être fermés sur tous les chemins, y compris les erreurs : RAII (`std::unique_ptr` avec destructeur custom) aide à éviter les fuites.
- Ne désactivez pas les protections du compilateur ou de la pile pour « gagner quelques nanosecondes » sans analyse de risque et mesure.

## 6.7 Vérifiez votre compréhension

1. Pourquoi un buffer de réception UDP trop petit peut-il produire un bug silencieux ?
2. Quelle option réduit le délai d'envoi de petits messages TCP, et quel est son inconvénient ?
3. Pourquoi `SO_BUSY_POLL` n'est-il pas gratuit ?
4. Quand `epoll` est-il préférable à une boucle de polling sur un socket unique ?
5. Pourquoi un log synchrone dans le callback de réception ruine-t-il la latence de queue ?

**Éléments de réponse**

1. Le datagramme est tronqué à la taille du buffer et l'application peut interpréter un message incomplet comme valide si elle ne vérifie pas la taille et les champs de longueur.
2. `TCP_NODELAY` désactive Nagle et envoie immédiatement ; il augmente le nombre de petits paquets et la charge réseau/CPU.
3. Le thread ou le noyau consomme des cycles à poller en continu ; cela réduit la disponibilité des cœurs, chauffe le CPU et peut déclencher throttling.
4. Quand il faut surveiller plusieurs flux ou gérer des connexions nombreuses et hétérogènes ; pour un flux unique très critique, une boucle non bloquante dédiée peut être plus déterministe.
5. L'écriture disque, le formatage, les verrous et les allocations ajoutent une latence et une variance imprévisibles sur chaque message, et peuvent bloquer le thread producteur/consommateur.
<!-- DETAIL:FIN -->
