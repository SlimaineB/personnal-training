# Module 6 — Réseau, sockets et I/O faible latence

> **Objectifs**
>
> - Comprendre le chemin d'un paquet de la NIC à l'application et les sources de latence.
> - Écrire un récepteur/émetteur POSIX UDP efficace, non bloquant et sans allocations.
> - Choisir entre pile noyau classique, `epoll`, `io_uring`, busy polling et kernel bypass.
> - Configurer les options sockets utiles et comprendre leurs pièges.
> - Horodater et mesurer un flux sans casser le déterminisme.

**Durée** : 3 h · **Prérequis** : modules 1 à 5 et bases réseau Linux.

## 6.0 Comprendre les concepts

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
    std::cout << "prets=" << n << " errno=" << errno << "\n";
    ::close(fd);
    ::close(ep);
    return 0;
}
```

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
