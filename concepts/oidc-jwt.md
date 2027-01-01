# OIDC, OAuth 2.0 et validation JWT

## Comprendre

**OAuth 2.0** est un cadre d'autorisation : une application obtient un jeton d'accès limité pour agir sur une ressource, sans connaître le mot de passe de l'utilisateur. **OIDC** (*OpenID Connect*) ajoute une couche d'identité au-dessus d'OAuth 2.0 : elle délivre un **ID token** signé qui dit qui est l'utilisateur.

Un **JWT** (*JSON Web Token*) est un format de jeton signé, pas un protocole de sécurité à lui seul. Un JWT valide n'est pas forcément un JWT acceptable : il faut vérifier sa signature, son émetteur, son audience, sa date d'expiration et ses usages.

## Maîtriser

- Pour un ID token : vérifier la signature avec les clés JWKS de l'émetteur, `iss`, `aud`, `exp`, `nbf`, `iat` et le nonce si utilisé.
- Pour un jeton d'accès opaque ou JWT : ne pas confondre authentification de l'utilisateur et autorisation de l'appel ; vérifier les scopes et l'audience côté ressource.
- Ne jamais accepter `alg: none` ni faire confiance à l'algorithme annoncé dans l'en-tête sans liste blanche.
- Stocker les jetons avec précaution : cookies `HttpOnly`, `Secure`, `SameSite` ou mémoire contrôlée selon le client ; éviter `localStorage` pour les sessions sensibles.
- Préférer le flux **authorization code + PKCE** pour les applications publiques ; réserver client credentials aux charges de service.

## Approfondir

Les erreurs fréquentes sont la validation incomplète (signature oui, audience non), la mauvaise clé (confusion entre émetteurs), la non-vérification de `exp`, l'acceptation de jetons d'un autre public ou le stockage dans un endroit lisible par XSS. Les jetons doivent être courts, révocables par conception ou par identité de session, et les clés de signature renouvelées. Les bibliothèques bien maintenues valident la chaîne de confiance ; ne réécrivez pas la vérification à la main. Enfin, distinguez la fédération d'identité (qui est l'utilisateur) de la délégation de droits (ce que l'application peut faire) : les deux ne se testent pas avec les mêmes menaces.
