# Miamzy API

API REST de livraison de repas réalisée avec FastAPI et PostgreSQL. Le projet
couvre les cinq besoins suivants :

- lister les commandes avec une pagination par curseur ;
- consulter une commande ;
- créer une commande dans un restaurant ;
- payer une commande avec une clé d'idempotence ;
- consulter le profil public d'un utilisateur ;
- enregistrer et lire la position courante d'un livreur.

Le contrat de l'API se trouve dans [`openapi.yml`](openapi.yml). Toutes les
routes sont versionnées sous `/v1`, les prix sont exprimés en centimes d'euro et
les dates utilisent le format RFC 3339.

## Technologies

- Python 3.11
- FastAPI
- SQLAlchemy
- PostgreSQL 16 dans Docker
- Uvicorn

## Prérequis

- Python 3.11 ou une version compatible
- Docker avec Docker Compose
- `curl`, `make` et `jq` pour rejouer les preuves

## Installation

Créer l'environnement Python et installer les dépendances :

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Créer le fichier de configuration local, puis définir un mot de passe PostgreSQL
et une clé JWT aléatoire d'au moins 32 caractères. Le fichier `.env` est ignoré
par Git et ne doit jamais être partagé :

```bash
cp .env.example .env
openssl rand -base64 48
```

Reporter la clé générée dans `JWT_SECRET`, choisir `POSTGRES_PASSWORD`, puis
construire `DATABASE_URL` avec les mêmes identifiants. Avant de lancer Python,
charger ces variables dans le terminal :

```bash
set -a; source .env; set +a
```

Démarrer PostgreSQL :

```bash
docker compose up -d postgres
```

Initialiser la base avec 20 restaurants et 5 000 commandes :

```bash
.venv/bin/python -m app.seed
```

Le seed est rejouable. Il remet la base dans un état de démonstration connu et
affiche les identifiants utilisables pour les appels de test.

## Lancement

```bash
.venv/bin/uvicorn app.main:app --reload
```

L'API est alors disponible sur `http://localhost:8000` et sa documentation
interactive sur `http://localhost:8000/docs`.

## Tester les routes

### Étape 1 — Routes principales

Les commandes de vérification de l'étape 1 sont regroupées dans un `Makefile` :

```bash
make -C preuves/etape_1 help
make -C preuves/etape_1 check
make -C preuves/etape_1 list-orders
make -C preuves/etape_1 get-order
make -C preuves/etape_1 create-order
make -C preuves/etape_1 pay-order
make -C preuves/etape_1 get-profile
```

Les captures et les sorties textuelles correspondantes sont disponibles dans
[`preuves/etape_1`](preuves/etape_1/README.md).

### Étape 2 — Scénarios d'erreur

Les trois scénarios d'erreur de l'étape 2 peuvent être vérifiés avec :

```bash
make -C preuves/etape_2 check
make -C preuves/etape_2 missing-order
make -C preuves/etape_2 empty-cart
make -C preuves/etape_2 invalid-json
```

Les emplacements des captures correspondantes sont préparés dans
[`preuves/etape_2`](preuves/etape_2/README.md).

### Étape 3 — Pagination

La pagination bornée et la lecture d'une page suivante de l'étape 3 se vérifient avec :

```bash
make -C preuves/etape_3 check
make -C preuves/etape_3 default-page
make -C preuves/etape_3 next-page
make -C preuves/etape_3 oversized-page
make -C preuves/etape_3 explain
```

La requête SQL, son plan d'exécution et la procédure de capture sont documentés
dans [`preuves/etape_3`](preuves/etape_3/README.md).

### Étape 4 — Idempotence des paiements

L'idempotence des paiements de l'étape 4 se vérifie avec :

```bash
make -C preuves/etape_4 check
make -C preuves/etape_4 replay-payment
make -C preuves/etape_4 different-key
make -C preuves/etape_4 missing-key
```

Ces commandes comparent trois rejeux, contrôlent directement le contenu de la
table `payments`, testent une clé différente et vérifient le refus d'une requête
sans clé. La procédure de capture est documentée dans
[`preuves/etape_4`](preuves/etape_4/README.md).

### Étape 5 — Protection des données utilisateur

La protection des données utilisateur de l'étape 5 se vérifie avec :

```bash
make -C preuves/etape_5 check
make -C preuves/etape_5 show-proof
```

La seconde commande affiche côte à côte les champs et un utilisateur en base,
le profil public et une commande. La procédure est documentée dans
[`preuves/etape_5`](preuves/etape_5/README.md).

### Étape 6 — Limitation du trafic

La limitation du trafic de l'étape 6 se vérifie avec :

```bash
make -C preuves/etape_6 check
make -C preuves/etape_6 rate-limit
```

La boucle envoie 200 requêtes depuis une même adresse, compte les statuts `200`
et `429`, affiche `Retry-After`, puis vérifié qu'une autre adresse reste admise.
La procédure est documentée dans [`preuves/etape_6`](preuves/etape_6/README.md).

### Étape 7 — Codes promotionnels

L'évolution compatible des codes promotionnels de l'étape 7 se vérifie avec :

```bash
make -C preuves/etape_7 check
make -C preuves/etape_7 without-promo
make -C preuves/etape_7 with-promo
```

Les deux dernières commandes affichent la même commande sans puis avec
`BIENVENUE10`. Le contrôle automatique vérifie les totaux exacts, la forme de
réponse historique et le refus d'un code inconnu. Les captures sont documentées
dans [`preuves/etape_7`](preuves/etape_7/README.md).

### Étape 8 — Tests d'intégration automatisés

Le filet de sécurité automatisé de l'étape 8 se lance avec une seule commande :

```bash
make -C preuves/etape_8 check
```

La commande démarre PostgreSQL, rejoue le seed et exécute six tests d'intégration
sur la pagination, le double paiement, les données privées, les erreurs et les
codes promotionnels. L'API Uvicorn n'a pas besoin d'être lancée pour ces tests.
Pour lancer directement le fichier de tests depuis la racine du projet :

```bash
docker compose up -d --wait postgres
.venv/bin/python -m pytest -v --disable-warnings tests/test_integration.py
```

La procédure et le sabotage volontaire sont documentés dans
[`preuves/etape_8`](preuves/etape_8/README.md).

### Étape 9 — Simulation de deux livreurs

La simulation de deux livreurs de l'étape 9 se lance avec :

```bash
make -C preuves/etape_9 check
make -C preuves/etape_9 two-couriers
```

La preuve envoie 50 positions pour un premier livreur, contrôle les réponses
`429`, puis vérifié qu'un second livreur peut toujours enregistrer et lire sa
position. Elle démarre une instance Uvicorn dédiée afin de rester rejouable. La
procédure est documentée dans [`preuves/etape_9`](preuves/etape_9/README.md).

### Bloc 2 — Étape 1 : comptes et rôles

Cette étape sécurise la création des comptes avant l'ajout de l'authentification
JWT des étapes suivantes. La table `users` contient désormais un rôle contrôlé :
`client`, `courier` ou `admin`. Une migration additive ajoute cette colonne aux
bases existantes sans recréer les données du TP 1.

`POST /v1/auth/register` crée un utilisateur et renvoie `201`. Le rôle est fixé
côté serveur à `client` : une valeur `role` envoyée dans le corps est ignorée.
Le mot de passe est haché avec bcrypt avant l'écriture en base, et aucune réponse
ne contient `password` ni `password_hash`.

Le seed crée deux clients (`user1@example.test`, `user2@example.test`), un
livreur (`user3@example.test`) et un administrateur (`user4@example.test`). Le
mot de passe de démonstration est `MiamzyDemo123!` pour ces comptes.

```bash
curl -X POST http://localhost:8000/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"firstName":"Alice","lastName":"Martin","email":"alice@example.test","phone":"0612345678","password":"MotDePasseSolide123!","role":"admin"}'
make -C preuves/bloc2/etape_1 accounts
make -C preuves/bloc2/etape_1 check
```

Les commandes de preuve affichent la table des utilisateurs avec les préfixes
bcrypt et vérifient qu'une tentative d'inscription avec le rôle `admin` produit
bien un compte `client`. La capture est disponible dans
[`preuves/bloc2/etape_1`](preuves/bloc2/etape_1/README.md) et le tableau complet
des droits est documenté dans [`DECISIONS.md`](DECISIONS.md).

### Bloc 2 — Étape 2 : connexion et JWT

`POST /v1/auth/login` accepte un e-mail et un mot de passe puis renvoie un JWT
Bearer signé, valable 15 minutes. Le jeton contient uniquement l'identifiant du
compte, son rôle, ses dates d'émission et d'expiration : aucun mot de passe,
e-mail ou téléphone n'y figure. Les mauvaises combinaisons e-mail/mot de passe
renvoient toutes la même erreur `401`.

Toutes les routes métier existantes requièrent désormais le header
`Authorization: Bearer <jeton>`. Les routes d'inscription et de connexion restent
publiques. Un jeton absent ou expiré renvoie `401 application/problem+json`.

```bash
TOKEN=$(curl -sS -X POST http://localhost:8000/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"user1@example.test","password":"MiamzyDemo123!"}' | jq -r .accessToken)
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/v1/orders?limit=1
make -C preuves/bloc2/etape_2 check
make -C preuves/bloc2/etape_2 login
```

Les preuves de connexion, de refus sans jeton et de refus d'un jeton expiré sont
documentées dans [`preuves/bloc2/etape_2`](preuves/bloc2/etape_2/README.md).

### Bloc 2 — Étape 3 : vérification cryptographique du JWT

Chaque Bearer est décodé avec validation obligatoire de sa signature, de
l'algorithme HS256 autorisé et de son expiration. Une modification du payload,
un jeton non signé ou un jeton signé avec une autre clé reçoit `401
application/problem+json`.

```bash
make -C preuves/bloc2/etape_3 check
make -C preuves/bloc2/etape_3 role-tampered
make -C preuves/bloc2/etape_3 unsigned-token
make -C preuves/bloc2/etape_3 other-key-token
```

Les preuves rejouables et les trois captures sans jeton ni clé sont dans
[`preuves/bloc2/etape_3`](preuves/bloc2/etape_3/README.md).

### Bloc 2 — Étape 4 : autorisation par propriétaire

Le `sub` du JWT vérifié est l'unique source de l'identité du client. La liste
`GET /v1/orders` est filtrée sur cette identité. La lecture, le paiement d'une
commande et la lecture d'un profil tiers renvoient `404` afin de ne pas révéler
si la ressource existe. Lors de la création d'une commande, la valeur `userId`
historique est ignorée et la commande est toujours rattachée au client du JWT.

```bash
make -C preuves/bloc2/etape_4 check
make -C preuves/bloc2/etape_4 proof
```

La preuve compare les accès de deux clients et ne montre ni JWT ni mot de passe.
Elle est documentée dans
[`preuves/bloc2/etape_4`](preuves/bloc2/etape_4/README.md).

### Bloc 2 — Étape 5 : autorisation par rôle

Les contrôles de rôle sont centralisés dans `require_roles`. La route
`GET /v1/admin/orders` permet à l'administrateur de parcourir toutes les
commandes ; un client reçoit `403` et un appel sans jeton reçoit `401`.
`PATCH /v1/orders/{orderId}/delivery` est réservé au livreur affecté à la
commande, qui doit être payée avant sa livraison.

```bash
make -C preuves/bloc2/etape_5 check
make -C preuves/bloc2/etape_5 proof
```

La preuve compare les trois accès à la route admin et le refus d'un client sur
la livraison. Elle est documentée dans
[`preuves/bloc2/etape_5`](preuves/bloc2/etape_5/README.md).

### Bloc 2 — Étape 6 : protection contre le force brute

`POST /v1/auth/login` compte les échecs consécutifs pour un compte existant.
Après cinq échecs, le compte est bloqué pendant 15 minutes. Durant ce délai,
une connexion, même avec le bon mot de passe, retourne `429
application/problem+json` avec le header `Retry-After`. Les mots de passe ne
sont jamais écrits dans les journaux.

Le blocage est stocké avec le compte et complète le rate limit global du TP 1
(`100` requêtes par adresse IP et par minute) : aucun des deux contrôles ne
remplace l'autre.

```bash
make -C preuves/bloc2/etape_6 check
make -C preuves/bloc2/etape_6 proof
```

La série des six essais et le refus du bon mot de passe sont documentés dans
[`preuves/bloc2/etape_6`](preuves/bloc2/etape_6/README.md).

### Bloc 2 — Étape 7 : validation stricte des écritures

Les corps JSON d'écriture sont des listes blanches : un champ inattendu, comme
`status`, est refusé en `422`. Les quantités de commande doivent être comprises
entre 1 et 100. Un ancien `unitPriceCents` envoyé dans une ligne est ignoré ;
le prix et le total restent calculés depuis le menu en base.

```bash
make -C preuves/bloc2/etape_7 check
make -C preuves/bloc2/etape_7 proof
```

La preuve rejoue les quatre cas demandés sans afficher de jeton ni de mot de
passe. Elle est documentée dans
[`preuves/bloc2/etape_7`](preuves/bloc2/etape_7/README.md).

### Bloc 2 — Étape 8 : recherche sans injection SQL

`GET /v1/restaurants?q=piz` est une recherche publique par nom. La requête
SQLAlchemy utilise `Restaurant.name.ilike(f"%{q}%")`, qui transmet la valeur de
`q` comme paramètre SQL et ne la concatène jamais au code SQL. Le seed contient
quatre pizzerias pour une démonstration déterministe.

```bash
make -C preuves/bloc2/etape_8 check
make -C preuves/bloc2/etape_8 proof
```

La preuve contrôle que `q=piz` retourne les quatre pizzerias et que
`q=' OR '1'='1` retourne une liste vide. Elle affiche aussi la ligne qui
construit la requête. Les résultats sont documentés dans
[`preuves/bloc2/etape_8`](preuves/bloc2/etape_8/README.md).

### Bloc 2 — Étape 9 : secrets hors du code

La connexion PostgreSQL et la clé de signature JWT sont obligatoirement lues
depuis l'environnement. `app/database.py` refuse de démarrer sans
`DATABASE_URL` et `app/main.py` refuse une `JWT_SECRET` absente ou de moins de
32 caractères. Docker Compose utilise les variables `POSTGRES_DB`,
`POSTGRES_USER` et `POSTGRES_PASSWORD` du fichier local `.env`.

```bash
make -C preuves/bloc2/etape_9 check
make -C preuves/bloc2/etape_9 proof
```

La preuve contrôle que les valeurs sont présentes uniquement dans `.env`, que
ce fichier est ignoré, que la clé locale est assez longue et affiche l'audit
Git sans révéler de secret. La rotation de l'ancienne clé historique est
documentée dans [`DECISIONS.md`](DECISIONS.md) et la sortie est disponible dans
[`preuves/bloc2/etape_9`](preuves/bloc2/etape_9/README.md).

### Bloc 2 — Étape 10 : jeton partenaire limité

Un administrateur crée un accès partenaire nommé, limité en lecture aux commandes
d'un seul restaurant. Le JWT porte le scope `orders:read`, l'identifiant du
restaurant et un identifiant d'accès (`jti`) contrôlé en base à chaque lecture.
Le jeton partenaire ne peut ni créer ni payer une commande. La révocation de cet
identifiant retire immédiatement l'accès sans affecter les autres partenaires.

```bash
make -C preuves/bloc2/etape_10 check
make -C preuves/bloc2/etape_10 proof
```

La preuve crée un jeton sans l'afficher, contrôle la lecture autorisée, les
refus d'écriture et d'accès à un autre restaurant, puis vérifie la révocation.
Les sorties sont disponibles dans
[`preuves/bloc2/etape_10`](preuves/bloc2/etape_10/README.md).

### Bloc 2 — Étape 11 : tests de sécurité

Les attaques de sécurité sont regroupées dans six tests dédiés : JWT absent,
expiré ou modifié, paiement de la commande d'un autre client, accès administrateur
par un client, force brute, injection SQL et élévation de rôle à l'inscription.
Les tests vérifient le refus et les effets persistants lorsque l'attaque cible une
ressource métier.

Une seule commande démarre PostgreSQL, rejoue le seed et lance les tests du TP 1
et du bloc 2 :

```bash
make test
```

Les comptes de démonstration sont recréés par le seed : `user1` et `user2` sont
clients, `user3` est livreur et `user4` est administrateur. Leur e-mail est de la
forme `userN@example.test` et leur mot de passe de démonstration est
`MiamzyDemo123!`.

La sortie de preuve est documentée dans
[`preuves/bloc2/etape_11`](preuves/bloc2/etape_11/README.md).

### Bloc 2 — Étape 12 : écran d'autorisation partenaire

Un client connecté ouvre `GET /v1/consents/partner-accesses/{accessId}` pour
voir l'écran « Cette application souhaite lire vos commandes : Refuser /
Autoriser ». L'écran utilise le jeton de la session du client, conservé côté
navigateur, et ne l'affiche jamais. `POST .../authorize` émet alors un jeton
partenaire limité à la lecture des commandes de ce seul client.

Le client peut retirer son accord avec `DELETE
/v1/consents/partner-accesses/{accessId}`. La vérification du consentement est
faite en base à chaque lecture partenaire, donc le jeton déjà émis est refusé
immédiatement après révocation.

```bash
make -C preuves/bloc2/etape_12 check
make -C preuves/bloc2/etape_12 proof
```

Le parcours autorisation, accès limité et révocation est documenté dans
[`preuves/bloc2/etape_12`](preuves/bloc2/etape_12/README.md).

## Arrêt

Arrêter le serveur Uvicorn avec `Ctrl+C`, puis PostgreSQL avec :

```bash
docker compose down
```
