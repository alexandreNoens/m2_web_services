# Journal de décisions — Groupe : Alexandre Noens

## Étape 0

### 1. Quel langage, quel framework, quelle base ? Pourquoi ceux-là pour une API de cette taille ?

- Langage: Python
- Framework: FastAPI
- Base de données: PostgreSQL

Pourquoi ce choix pour une API de taille petite/moyenne (5 besoins):
- FastAPI est rapide à mettre en place et génère la documentation OpenAPI automatiquement.
- Validation des données intégrée (Pydantic), utile pour éviter des erreurs d'entrée.
- Python + FastAPI est très adapté pour livrer vite un contrat clair et testable.
- PostgreSQL est robuste, simple à exploiter pour les commandes/paiements et scalable sans complexité inutile.

Alternatives écartées:
- Microservices: trop complexe pour 5 routes principales.
- NoSQL: moins pertinent ici car les données sont relationnelles (utilisateur, commande, restaurant, paiement).

### 2. Quelles sont vos ressources, et quelles routes pour les 5 besoins du sujet ?

Ressources principales:
- orders
- payments
- users
- restaurants (portée de création de commande)

Routes retenues:
- Lister les commandes: GET /v1/orders
- Consulter une commande: GET /v1/orders/{orderId}
- Créer une commande dans un restaurant: POST /v1/restaurants/{restaurantId}/orders
- Payer une commande: POST /v1/orders/{orderId}/payments
- Consulter le profil d'un utilisateur: GET /v1/users/{userId}/profile

### 3. Que renvoie chaque route quand tout va bien ? Et quand ça se passe mal ?

Règle générale:
- Succès: codes 2xx + JSON métier
- Erreur métier: code HTTP adapté + corps application/problem+json
- Validation des entrées: 422 au même format application/problem+json que les autres erreurs

Par route:
- GET /v1/orders
  - OK: 200 avec { data: [...], nextCursor }
  - Erreurs: 422 (paramètres invalides), 500 (erreur serveur)

- GET /v1/orders/{orderId}
  - OK: 200 avec la commande complète
  - Erreurs: 404 (commande introuvable), 422 (identifiant invalide), 500

- POST /v1/restaurants/{restaurantId}/orders
  - OK: 201 avec la commande créée
  - Erreurs: 404 (restaurant/utilisateur/article introuvable), 409 (restaurant fermé ou article indisponible), 422 (entrée invalide), 500
  - Les prix et le montant total sont calculés par le serveur à partir des articles en base.

- POST /v1/orders/{orderId}/payments
  - OK: 201 avec le paiement créé
  - Erreurs: 402 (paiement refusé), 404 (commande introuvable), 409 (clé réutilisée pour une autre requête ou commande annulée), 422 (entrée invalide ou clé absente), 500
  - Le client génère une clé d'idempotence et l'envoie dans le header Idempotency-Key.
  - La clé est stockée avec le paiement en base et reste conservée pour toute la durée de l'exercice.
  - La même requête avec la même clé renvoie exactement la même réponse 201, sans créer un autre paiement.
  - Une clé différente correspond à un nouveau paiement, même si la commande a déjà été payée.

- GET /v1/users/{userId}/profile
  - OK: 200 avec uniquement id, firstName, lastName et createdAt
  - Erreurs: 404 (utilisateur introuvable), 422 (identifiant invalide), 500
  - L'email, le téléphone et le mot de passe haché restent en base et ne sont jamais renvoyés.

Convention de formats:
- Prix: tous les champs terminés par Cents sont des entiers en centimes d'euro, currency = EUR
- Dates: date-time RFC 3339 (ex: 2026-11-20T14:30:00Z)

## Étape 1

### 1. Organisation de l'API

- Toutes les routes sont placées sous `/v1` pour rendre la version explicite.
- Les URL décrivent des ressources avec des noms et aucun verbe; l'action est portée par la méthode HTTP.
- Le code est une seule application FastAPI, suffisante pour les cinq besoins sans ajouter de microservices.
- SQLAlchemy gère le modèle relationnel et PostgreSQL est lancé dans Docker; FastAPI reste lancé localement pour faciliter le développement.

### 2. Données de démonstration

- Le script `python -m app.seed` génère 20 restaurants, 100 utilisateurs, 100 articles et 5 000 commandes.
- Un générateur pseudo-aléatoire avec une graine fixe et des UUID v5 rend les identifiants reproductibles.
- Le seed remet volontairement les tables à zéro afin que chaque démonstration parte du même état.
- Certains restaurants sont fermés, certains articles indisponibles et les commandes ont plusieurs statuts pour fournir des données réalistes.

Alternatives écartées:
- Faker: dépendance inutile pour les quelques champs nécessaires à cette étape.
- UUID v4 pour le seed: les identifiants changeraient à chaque lancement et rendraient les commandes curl difficiles à reproduire.
- Base en mémoire: elle ne prouverait pas l'utilisation de PostgreSQL et perdrait toutes les données au redémarrage.

### 3. Comportements retenus

- La liste est triée de la plus récente à la plus ancienne et utilise un curseur Base64 opaque contenant la date et l'identifiant de la dernière commande.
- Le serveur lit les prix des articles en base et calcule lui-même le total lors de la création.
- Les paiements stockent la clé d'idempotence et une empreinte de la requête; même clé et même requête renvoient le même paiement.
- Toutes les erreurs exposées par l'API, y compris les erreurs de validation FastAPI, utilisent `application/problem+json`.
- Les informations sensibles de l'utilisateur existent en base pour vérifier qu'elles ne sont pas exposées par la route de profil.

## Étape 2

### Format et codes d'erreur

- Toutes les erreurs utilisent `application/problem+json` et les cinq champs `type`, `title`, `status`, `detail` et `instance`, conformément au format Problem Details (RFC 9457).
- Les erreurs métier passent par une exception `ApiProblem`; les erreurs de validation et les erreurs HTTP de FastAPI sont converties par des gestionnaires globaux afin de garantir la même forme partout.
- Une ressource absente renvoie 404, une entrée invalide (dont un panier vide ou du JSON illisible) renvoie 422, et un conflit avec l'état courant renvoie 409.
- Le champ `detail` indique au client la valeur ou l'état à corriger, tandis que `instance` identifie la route concernée.

Alternatives écartées:
- Le corps FastAPI par défaut `{ "detail": ... }`, car il n'a pas la même forme que les erreurs métier.
- Un code 500 pour une erreur de syntaxe JSON, car la requête du client est invalide et le serveur n'est pas en faute.

## Étape 3

### Règles de pagination

- La liste renvoie 20 commandes par défaut et accepte au maximum 100 commandes.
- Une demande supérieure à 100 est refusée avec une erreur `422` plutôt que plafonnée silencieusement. Le client sait ainsi que son paramètre est invalide.
- La pagination utilise un curseur opaque plutôt qu'un numéro de page. Son coût ne dépend pas du nombre de pages déjà parcourues et les insertions récentes ne décaleraient pas les pages suivantes.
- L'ordre est stable : `created_at DESC, id DESC`. L'identifiant départage les commandes qui ont exactement la même date.
- La requête lit `limit + 1` lignes. La ligne supplémentaire n'est pas renvoyée : elle sert uniquement à savoir si `nextCursor` doit être produit.

Requête SQL envoyée à PostgreSQL pour une page après un curseur :

```sql
SELECT orders.id, orders.restaurant_id, orders.user_id, orders.status,
       orders.total_amount_cents, orders.currency, orders.created_at,
       orders.updated_at
FROM orders
WHERE (orders.created_at, orders.id) < (:cursor_created_at, :cursor_id)
ORDER BY orders.created_at DESC, orders.id DESC
LIMIT :limit_plus_one;
```

Un index composite dans le même ordre permet à PostgreSQL de se positionner directement après le curseur :

```sql
CREATE INDEX ix_orders_created_at_id_desc
ON orders (created_at DESC, id DESC);
```

Alternatives écartées:
- `OFFSET`, car la base doit parcourir les lignes ignorées sur une page profonde et parce que des insertions peuvent décaler les résultats.
- Lire toutes les commandes puis découper la liste en Python, car la quantité de données lue augmenterait avec la taille de la table.
- Plafonner silencieusement une demande supérieure à 100, car cela masquerait une erreur du client.

## Étape 4

### Règles d'idempotence des paiements

- Le client fabrique une clé unique pour chaque intention de paiement et l'envoie dans le header obligatoire `Idempotency-Key`.
- La clé est conservée avec le paiement dans PostgreSQL sans expiration pour toute la durée de l'exercice.
- La première requête crée le paiement et renvoie `201`. Les rejeux avec la même clé et la même requête renvoient le même paiement et le même statut `201`.
- Une clé différente représente une nouvelle intention et crée donc un nouveau paiement, même pour une commande déjà payée.
- Une requête sans clé est refusée en `422 application/problem+json`; une clé déjà associée à une autre requête est refusée en `409`.

La table `payments` impose une contrainte d'unicité sur `idempotency_key`. Cette
contrainte garantit un seul enregistrement même si deux requêtes utilisant la
même clé arrivent simultanément. Après un conflit d'insertion, l'API recharge et
renvoie le paiement créé par la première transaction.

Une empreinte SHA-256 de `order_id`, `method` et `card_token` est stockée avec la
clé. Elle permet de distinguer un rejeu légitime d'une réutilisation accidentelle
de la clé pour une autre requête sans conserver de donnée de carte brute.

Alternatives écartées:
- Une clé générée par le serveur, car elle ne protégerait pas le premier appel contre la perte de sa réponse et le rejeu par le client.
- Renvoyer une erreur lors d'un rejeu identique, car le client devrait alors deviner si le paiement a réellement été effectué.
- Un cache en mémoire, car son contenu serait perdu au redémarrage et ne serait pas partagé entre plusieurs instances de l'API.

## Étape 5

### Champs du profil public

- La table `users` contient `email`, `phone` et `password_hash` pour les besoins internes, mais aucun de ces champs ne fait partie du profil public.
- La route de profil renvoie uniquement `id`, `firstName`, `lastName` et `createdAt` au moyen du schéma dédié `UserProfile`.
- La requête SQL sélectionne explicitement ces quatre colonnes. Une colonne ajoutée plus tard à la table ne sera donc ni chargée ni exposée automatiquement.
- Les routes de commandes renvoient uniquement la référence `userId`, jamais un objet utilisateur complet.

Alternatives écartées:
- Sérialiser directement le modèle ORM `User`, car une évolution de la sérialisation pourrait exposer une nouvelle colonne par accident.
- Charger toutes les colonnes puis supprimer les champs sensibles du dictionnaire, car une liste d'exclusion doit être maintenue à chaque ajout de donnée privée.

## Étape 6

### Règles de limitation du trafic

- Les requêtes sont comptées par adresse IP, car l'API ne possède pas encore d'authentification, d'utilisateur connecté ni de clé d'API.
- Chaque adresse peut effectuer 100 requêtes sur une fenêtre glissante de 60 secondes. Cette limite laisse une marge importante à l'usage normal des cinq routes tout en freinant une boucle accidentelle.
- La 101e requête est refusée avec `429 application/problem+json`. Le header `Retry-After` et le détail de la réponse indiquent le nombre de secondes à attendre.
- Le contrôle est un middleware exécuté avant le routage, la résolution de `Depends(get_db)` et toute requête SQL. Une requête refusée retourne donc immédiatement sans ouvrir de session ni toucher PostgreSQL.
- Chaque adresse possède son propre compteur : un client qui a atteint sa limite ne bloque pas les autres clients.

Le compteur en mémoire est adapté à l'instance unique utilisée pour cet exercice. Si l'API tourne sur trois serveurs, chaque processus aurait sinon un compteur différent et un client pourrait dépasser la limite en changeant d'instance. Il faudrait alors stocker le compteur dans Redis, partagé par les trois serveurs, et appliquer la fenêtre glissante avec une opération atomique pour éviter les courses entre instances.

Alternatives écartées:
- Compter par utilisateur ou clé d'API, car aucune authentification n'existe encore.
- Effectuer le contrôle dans chaque route, car cela dupliquerait le code et risquerait de laisser certaines routes sans protection.
- Effectuer le contrôle après l'accès à la base, car les requêtes refusées consommeraient inutilement des connexions et du temps SQL.

## Étape 7

### Évolution compatible pour les codes promotionnels

- Le corps existant de création de commande accepte un nouveau champ facultatif `promoCode`. Les champs, routes et réponses existants ne sont ni renommés ni supprimés.
- Cette évolution est additive et non cassante : les applications installées qui n'envoient pas `promoCode` obtiennent exactement le même calcul et la même réponse. La route reste donc en version `/v1` et une version 2 n'est pas nécessaire.
- Les codes sont conservés dans la table dédiée `promo_codes`. Une contrainte borne leur pourcentage entre 0 et 100. Le seed fournit le code actif `BIENVENUE10`, qui applique une remise de 10 %.
- Le serveur calcule d’abord le sous-total depuis les prix en base, puis la remise en centimes entiers avec `sous_total * pourcentage // 100`. La division entière arrondit la remise au centime inférieur et aucun nombre flottant n'est utilisé.
- Un code inconnu ou inactif est refusé en `422 application/problem+json`. Le paiement réutilise ensuite le total final déjà enregistré sur la commande et n'applique pas une seconde remise.

Alternatives écartées:
- Rendre `promoCode` obligatoire, car cela casserait les anciennes applications.
- Créer `/v2`, car aucun champ existant ne change de sens et le nouvel attribut est facultatif.
- Coder `BIENVENUE10` directement dans la route, car une table permet d'activer ou désactiver les promotions sans modifier le code applicatif.
- Ajouter des colonnes à `orders`, car le mécanisme actuel `create_all` ne migre pas une table existante et le résultat attendu est déjà porté par `total_amount_cents`.

## Étape 8

### Six tests comme filet de sécurité

- Les tests sont des intégrations avec `TestClient` et la vraie base PostgreSQL. Ils exercent les routes, la sérialisation, SQLAlchemy et les contraintes de base ensemble.
- Une seule commande démarre PostgreSQL, rejoue le seed déterministe puis lance exactement six tests avec `pytest`.
- Les protections prioritaires sont le paiement idempotent, la liste bornée, le profil sans fuite et l'erreur 404 imposés par le sujet. La page suivante et les codes promotionnels complètent la couverture des évolutions les plus risquées.
- Chaque test contrôle le corps, les champs ou les effets en base au-delà du statut HTTP. Le paiement vérifie notamment une seule ligne en base après trois rejeux.
- La suite réinitialise la base au début et nettoie ses créations afin de rester rejouable et indépendante d'un serveur Uvicorn local.

Alternatives écartées:
- Six tests limités aux codes HTTP, car ils resteraient verts si un total, un secret ou un second paiement était incorrect.
- Des mocks ou SQLite, car ils ne prouveraient ni la contrainte d'unicité PostgreSQL ni les vrais effets persistants.
- Reprendre tous les scripts `curl` comme tests, car une suite pytest fournit des assertions lisibles, un rapport unique et un échec localisé.

## Étape 9

### Position courante et limite par livreur

- La position courante est la ressource `/v1/couriers/{courierId}/location`. `PUT` la crée ou la remplace et `GET` permet au client de la lire.
- Une seule ligne est conservée par livreur dans `courier_locations`, avec `courier_id` comme clé primaire. Garder tout l'historique toutes les cinq secondes augmenterait rapidement le volume sans être nécessaire au suivi en temps réel demandé.
- La latitude et la longitude sont validées par Pydantic et par des contraintes PostgreSQL. L'horodatage `updatedAt` est produit par le serveur au format RFC 3339.
- Chaque livreur peut envoyer 30 positions sur une fenêtre glissante de 60 secondes. L'usage normal de 12 positions par minute conserve ainsi une marge, tandis qu'une rafale de 50 positions produit 20 refus `429`.
- Le compteur est indexé par `courierId` et est contrôlé avant la première lecture SQL de la route. Un livreur limité n’utilise donc pas le quota des autres livreurs.
- Une réponse `429 application/problem+json` fournit `Retry-After`, `X-RateLimit-Limit` et `X-RateLimit-Remaining`.

Le compteur dédié vit en mémoire comme le limiteur général de l'étape 6. Avec plusieurs instances de l'API, il devrait être déplacé dans Redis et mis à jour atomiquement afin que tous les serveurs partagent le même quota par livreur.

Alternatives écartées:
- `POST` pour ajouter chaque point, car le besoin demande la position actuelle et non un historique de positions.
- Une limite par adresse IP, car plusieurs livreurs peuvent partager une même connexion mobile ou un même relais réseau.
- Une limite de 12 positions par minute exactement, car elle ne laisserait aucune marge aux rejeux et aux variations de cadence.

## Bloc 2 — Étape 1 : Comptes et rôles

| Rôle | Droits actuels | Droits prévus aux étapes suivantes |
| --- | --- | --- |
| `client` | Créer son compte | Commander, payer, consulter son profil et ses commandes |
| `courier` | Aucun accès supplémentaire avant l'authentification | Consulter ses livraisons et les marquer livrées |
| `admin` | Aucun accès supplémentaire avant l'authentification | Consulter toutes les commandes et administrer les comptes |

- La route publique `POST /v1/auth/register` crée systématiquement un rôle `client`. Un champ `role` envoyé par le client est volontairement ignoré : une inscription ne permet donc pas de s'attribuer les privilèges d'un livreur ou d'un administrateur.
- Les rôles `courier` et `admin` sont créés uniquement par le seed et seront, en production, attribués par un administrateur via un processus interne. Une route publique de création d'administrateur a été écartée, car elle permettrait une élévation de privilèges.
- Les mots de passe sont hachés avec bcrypt et son coût par défaut. bcrypt est volontairement lent, ce qui ralentit les tentatives de force brute. SHA-256 a été écarté car il est rapide et conçu pour l'intégrité, pas pour le stockage de mots de passe.
- Le schéma de réponse d'inscription ne contient jamais `password` ni `password_hash`. Le seed contient deux clients, un livreur et un administrateur; leurs mots de passe sont aussi des hachages bcrypt.

## Bloc 2 — Étape 2 : Connexion et JWT

- `POST /v1/auth/login` reçoit l'e-mail et le mot de passe, recherche le compte
  avec l'e-mail normalisé puis vérifie son hachage avec bcrypt. Une erreur ne
  distingue jamais un compte absent d'un mauvais mot de passe : les deux cas
  renvoient le même `401` et le même document Problem Details.
- Le JWT est signé avec HS256 et expire 15 minutes après son émission. Son payload
  contient seulement `sub` (UUID du compte), `role`, `iat` et `exp`. Il ne contient
  ni mot de passe, ni hachage, ni e-mail, ni téléphone.
- La dépendance d'authentification utilise `jwt.decode` avec l'algorithme HS256
  explicitement autorisé et exige les claims `sub`, `role`, `iat` et `exp`. Un
  header absent, un format Bearer invalide ou une expiration produit `401` avant
  l'exécution de la route métier.
- L'inscription et la connexion sont les seules routes publiques. Toutes les
  routes existantes du TP 1 requièrent un Bearer JWT valide. Les restrictions par
  propriétaire et par rôle seront ajoutées aux étapes 4 et 5.

Alternatives écartées:
- Mettre les données du profil dans le JWT, car un JWT signé reste lisible par son
  détenteur et ces données ne sont pas nécessaires à l'authentification.
- Une durée de vie longue ou sans expiration, car un jeton volé resterait utilisable
  trop longtemps.
- Décoder le payload sans valider sa signature, car son contenu pourrait alors être
  falsifié.

## Bloc 2 — Étape 3 : Vérification cryptographique du JWT

- La dépendance d'authentification vérifie explicitement la signature et
  l'expiration avec `jwt.decode`. Elle n'extrait jamais le payload pour établir
  l'identité avant cette vérification.
- Seul HS256 est accepté dans une liste d'algorithmes fermée. Un header `alg:
  none`, un autre algorithme, une signature absente ou une signature faite avec
  une autre clé sont donc refusés en `401`.
- Les claims `sub`, `role`, `iat` et `exp` restent obligatoires. Les contrôles
  d'autorisation des étapes ultérieures ne reçoivent qu'un payload vérifié.
- Les preuves rejouent la modification locale du rôle vers `admin`, un jeton non
  signé et un jeton produit avec une clé aléatoire distincte. Les jetons et les
  clés ne sont pas écrits dans les sorties ni les captures.

## Bloc 2 — Étape 4 : Autorisation par propriétaire

- L'identité de l'appelant est exclusivement le claim `sub` du JWT déjà vérifié.
  Aucun `userId` envoyé dans un chemin ou dans un corps JSON ne décide de
  l'utilisateur utilisé dans une requête SQL.
- `GET /v1/orders` ajoute systématiquement le filtre `orders.user_id = sub`.
  `GET /v1/orders/{orderId}` et `POST /v1/orders/{orderId}/payments` cherchent
  aussi la commande avec ces deux critères. Un identifiant tiers ne peut donc ni
  être lu ni payé.
- La route historique de création conserve le champ requis `userId` pour ne pas
  casser le contrat TP 1, mais elle ignore sa valeur et associe la commande au
  `sub` vérifié. Une tentative d'usurpation dans le corps reste ainsi sans effet.
- Le profil ne peut être lu que lorsque son identifiant correspond au `sub`
  vérifié. Une ressource tierce reçoit `404` avec le même document Problem
  Details qu'une ressource absente. Ce choix évite de confirmer l'existence d'un
  compte ou d'une commande à un autre client.
- Les droits spécifiques des livreurs et administrateurs restent hors du périmètre
  de cette étape : ils seront centralisés à l'étape 5.

Alternatives écartées:
- Faire confiance à `userId` dans le corps de création, car un client pourrait
  créer une commande au nom d'un autre compte.
- Répondre `403` pour une ressource tierce, car cela divulgue qu'elle existe.
- Filtrer la liste seulement dans Python après la requête SQL, car les commandes
  d'autres clients seraient alors chargées inutilement.

## Bloc 2 — Étape 5 : Autorisation par rôle

- Les contrôles de rôle passent par la fabrique de dépendances `require_roles`.
  Toute nouvelle route réservée doit déclarer explicitement ses rôles autorisés ;
  un rôle absent ou non prévu reçoit `403 application/problem+json`.
- `GET /v1/admin/orders` est réservé au rôle `admin`. Il reprend la pagination
  par curseur existante afin de permettre à l'administrateur de parcourir toutes
  les commandes sans charger la table entière en une réponse.
- `PATCH /v1/orders/{orderId}/delivery` est réservé au rôle `courier`. La
  commande est cherchée avec l'identité du livreur issue du `sub` vérifié et son
  affectation `courier_id` : l'identifiant de livreur ne vient jamais de l'URL ou
  du corps de la requête.
- L'affectation est une colonne nullable, ajoutée sans recréer les données
  existantes. Le seed assigne une partie des commandes payées au compte livreur
  de démonstration. Seule une commande payée peut devenir `delivered`.

Alternatives écartées:
- Contrôler le rôle dans chaque route avec une condition manuelle, car ce code
  se dupliquerait et une nouvelle route pourrait oublier le refus.
- Accepter n'importe quel livreur pour marquer une commande livrée, car un
  livreur pourrait modifier une livraison qui ne lui est pas attribuée.

## Bloc 2 — Étape 6 : Protection contre le force brute

- Les échecs sont comptés par compte existant, dans les colonnes persistantes
  `failed_login_attempts` et `login_locked_until`. Le compteur reste donc actif
  après le redémarrage de l'API, contrairement à un compteur mémoire.
- Cinq échecs consécutifs sont autorisés et journalisés avec l'adresse e-mail,
  jamais avec le mot de passe. Le sixième appel, puis tout appel pendant les 15
  minutes de blocage, renvoie `429 application/problem+json` avec
  `Retry-After`. Un bon mot de passe ne contourne pas ce blocage.
- Une connexion réussie remet le compteur à zéro. Lorsqu'un blocage expire, le
  compteur est aussi remis à zéro avant de traiter la nouvelle tentative.
- Ce contrôle par compte est distinct du rate limit global par adresse IP du TP
  1. Le premier empêche l'essai systématique de mots de passe sur une même
  cible; le second limite le volume total de requêtes depuis une source.

Alternatives écartées:
- Compter uniquement par IP, car un attaquant pourrait changer d'adresse et un
  réseau partagé bloquerait des utilisateurs légitimes.
- Conserver le compteur uniquement en mémoire, car un redémarrage suffirait à
  annuler le blocage.
- Réinitialiser le compteur dès le cinquième échec, car cela laisserait
  immédiatement repartir une nouvelle série d'essais.

## Bloc 2 — Étape 7 : Validation stricte des écritures

- Tous les schémas de requête d'écriture héritent de `ApiModel`, qui refuse les
  propriétés non prévues. Une tentative d'envoyer un statut de commande ou un
  montant total est donc refusée en `422` avant la route métier.
- Une commande contient entre 1 et 100 lignes et chaque quantité est comprise
  entre 1 et 100. Ces limites évitent un panier vide, négatif ou
  déraisonnablement volumineux.
- `unitPriceCents` reste accepté dans une ligne de commande pour tolérer les
  anciens clients qui calculaient un prix localement, mais sa valeur est ignorée.
  Le prix affiché, le total, la devise et le statut sont toujours produits par
  le serveur à partir du menu et des règles métier.
- Le champ `role` de l'inscription est accepté uniquement pour démontrer qu'il
  est ignoré : la route crée systématiquement un `client`. Aucune route cliente
  ne permet de définir un rôle.

## Bloc 2 — Étape 8 : Recherche sans injection SQL

- `GET /v1/restaurants` est une route publique de catalogue. Le paramètre `q`
  est obligatoire, borné entre 1 et 100 caractères, et cherche une sous-chaîne
  du nom sans distinction de casse.
- La recherche utilise l'expression SQLAlchemy
  `Restaurant.name.ilike(f"%{q}%")`. SQLAlchemy produit un paramètre lié pour
  la valeur de `q`; cette valeur ne devient donc jamais une instruction SQL.
  La chaîne `' OR '1'='1` est traitée comme du texte et ne retourne aucun
  restaurant du seed.
- Les accès SQL du projet ont été examinés : les requêtes métier passent par les
  expressions SQLAlchemy. Le SQL brut d'`ensure_schema` contient uniquement des
  migrations statiques, sans donnée provenant d'une requête HTTP.

Alternatives écartées:
- Concaténer `q` dans une chaîne SQL, car un guillemet pourrait alors modifier
  le prédicat exécuté par PostgreSQL.
- Interdire la recherche publique, car un catalogue de restaurants doit être
  consultable avant l'authentification et cette route n'expose que son nom, son
  identifiant et son état d'ouverture.

## Bloc 2 — Étape 9 : Secrets hors du code

- Les secrets actifs sont le mot de passe PostgreSQL, la chaîne de connexion
  `DATABASE_URL` qui le contient et `JWT_SECRET`. Ils vivent exclusivement dans
  le fichier local `.env`, ignoré par Git. `.env.example` ne contient aucune
  valeur secrète et sert de modèle à un nouveau membre du groupe.
- L'application ne possède aucun secret par défaut : elle s'arrête au démarrage
  sans `DATABASE_URL`, sans `JWT_SECRET` ou avec une clé JWT de moins de 32
  caractères. La clé locale a été générée avec `openssl rand -base64 48`.
- Docker Compose lit les identifiants PostgreSQL depuis les mêmes variables
  d'environnement. Ainsi, l'API et la base ne dupliquent pas de mot de passe
  dans des fichiers suivis.
- L'audit `git log --all -S'JWT_SECRET = "'` a identifié l'ancienne clé de
  développement dans le commit `424d38b`. Elle a été retirée du code courant et
  remplacée par une nouvelle clé aléatoire, différente et locale. Comme une
  réécriture de l'historique partagé est destructive, le commit est conservé
  mais sa clé est considérée révoquée et ne peut plus signer de jeton accepté.

Alternatives écartées:
- Conserver une valeur de secours pour le développement, car elle finirait dans
  le dépôt et serait utilisable si la configuration de production était absente.
- Réécrire les branches et commits existants, car cela casserait les références
  partagées du projet; la rotation immédiate invalide l'ancienne clé.

## Bloc 2 — Étape 10 : Jeton partenaire limité

- Un accès partenaire est créé uniquement par un administrateur. Il est persisté
  dans `partner_accesses` avec un nom, un restaurant unique, sa date de création
  et une éventuelle date de révocation.
- Le JWT partenaire signé contient le rôle `partner`, le scope fermé
  `orders:read`, l'identifiant du restaurant et le `jti` de l'accès persisté.
  La dépendance vérifie ces claims après la validation cryptographique usuelle,
  puis vérifie que l'accès existe, n'est pas révoqué et vise le même restaurant.
- La lecture partenaire passe exclusivement par
  `GET /v1/partner/restaurants/{restaurantId}/orders`. Le chemin est comparé à
  l'autorisation persistée avant la requête SQL. Un autre restaurant reçoit 403.
- `DELETE /v1/admin/partner-accesses/{accessId}` pose la date de révocation de
  cet accès seulement. Les autres partenaires restent actifs et tout jeton de
  l'accès révoqué est refusé immédiatement, sans attendre son expiration.

Alternatives écartées:

- Un jeton sans identifiant persisté, car il ne serait pas révocable avant son
  expiration.
- Réutiliser les routes client de commandes, car elles permettent d'autres
  actions et leur sémantique est limitée au propriétaire connecté.

## Bloc 2 — Étape 11 : Tests de sécurité

- Les six scénarios de sécurité vivent dans `tests/test_security.py`, séparés
  des tests de régression du TP 1 afin que chaque attaque soit immédiatement
  identifiable dans le rapport pytest.
- Chaque scénario utilise la vraie application FastAPI et PostgreSQL après un
  seed déterministe. Les attaques de lecture et d'écriture comparent les comptes
  de commandes, paiements et restaurants avant et après le refus ; le paiement
  d'une commande tierce vérifie aussi que son statut est inchangé.
- Le force brute vérifie les cinq refus `401`, le `429` avec `Retry-After` et le
  blocage du bon mot de passe. Son compteur persistant est l'effet volontaire de
  la protection et il est remis à zéro à la fin du test.
- La commande racine `make test` démarre PostgreSQL, rejoue le seed et exécute
  tous les fichiers de `tests/`. Elle couvre donc ensemble le TP 1 et le bloc 2.

Alternatives écartées:

- Limiter les tests de sécurité aux seuls codes HTTP, car un refus pourrait
  masquer une écriture en base effectuée avant le contrôle.
- Faire tourner les tests de sécurité contre une base en mémoire ou des mocks,
 car les autorisations et les effets persistants doivent être vérifiés avec le
 même PostgreSQL que l'API.

## Bloc 2 — Étape 12 : Écran d'autorisation partenaire

- Un accès partenaire existant représente l'application qui demande l'accès.
  Le client authentifié voit son nom sur une page HTML et choisit explicitement
  `Refuser` ou `Autoriser`.
- Une autorisation crée un consentement persistant lié à un seul client et à un
  seul accès partenaire. Le JWT émis contient le scope fermé
  `user-orders:read`, l'identifiant du client et le `jti` du consentement, sans
  information sensible supplémentaire.
- La route partenaire dédiée compare l'identifiant du chemin à celui du
  consentement avant de lire les commandes. Le jeton ne peut donc pas lire les
  commandes d'un autre client ni appeler les routes d'écriture cliente.
- Le client révoque son propre consentement avec une route dédiée. La dépendance
  vérifie son état en base à chaque requête : la révocation prend effet sans
  attendre l'expiration du JWT.

Alternatives écartées:

- Un jeton autonome sans consentement persisté, car il resterait valide jusqu'à
  son expiration après le retrait de l'accord.
- Réutiliser le jeton partenaire limité au restaurant de l'étape 10, car il
  donne accès à toutes les commandes du restaurant et ne répond pas au
  consentement individuel du client.
