# Miamzy API

API REST de livraison de repas realisee avec FastAPI et PostgreSQL. Le projet
couvre les cinq besoins suivants :

- lister les commandes avec une pagination par curseur ;
- consulter une commande ;
- creer une commande dans un restaurant ;
- payer une commande avec une cle d'idempotence ;
- consulter le profil public d'un utilisateur ;
- enregistrer et lire la position courante d'un livreur.

Le contrat de l'API se trouve dans [`openapi.yml`](openapi.yml). Toutes les
routes sont versionnees sous `/v1`, les prix sont exprimes en centimes d'euro et
les dates utilisent le format RFC 3339.

## Technologies

- Python 3.11
- FastAPI
- SQLAlchemy
- PostgreSQL 16 dans Docker
- Uvicorn

## Prerequis

- Python 3.11 ou une version compatible
- Docker avec Docker Compose
- `curl`, `make` et `jq` pour rejouer les preuves

## Installation

Creer l'environnement Python et installer les dependances :

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Demarrer PostgreSQL :

```bash
docker compose up -d postgres
```

Initialiser la base avec 20 restaurants et 5 000 commandes :

```bash
.venv/bin/python -m app.seed
```

Le seed est rejouable. Il remet la base dans un etat de demonstration connu et
affiche les identifiants utilisables pour les appels de test.

## Lancement

```bash
.venv/bin/uvicorn app.main:app --reload
```

L'API est alors disponible sur `http://localhost:8000` et sa documentation
interactive sur `http://localhost:8000/docs`.

## Tester les routes

Les commandes de verification de l'etape 1 sont regroupees dans un `Makefile` :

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

Les trois scenarios d'erreur de l'etape 2 peuvent etre verifies avec :

```bash
make -C preuves/etape_2 check
make -C preuves/etape_2 missing-order
make -C preuves/etape_2 empty-cart
make -C preuves/etape_2 invalid-json
```

Les emplacements des captures correspondantes sont prepares dans
[`preuves/etape_2`](preuves/etape_2/README.md).

La pagination bornee et la lecture d'une page suivante de l'etape 3 se verifient avec :

```bash
make -C preuves/etape_3 check
make -C preuves/etape_3 default-page
make -C preuves/etape_3 next-page
make -C preuves/etape_3 oversized-page
make -C preuves/etape_3 explain
```

La requete SQL, son plan d'execution et la procedure de capture sont documentes
dans [`preuves/etape_3`](preuves/etape_3/README.md).

L'idempotence des paiements de l'etape 4 se verifie avec :

```bash
make -C preuves/etape_4 check
make -C preuves/etape_4 replay-payment
make -C preuves/etape_4 different-key
make -C preuves/etape_4 missing-key
```

Ces commandes comparent trois rejeux, controlent directement le contenu de la
table `payments`, testent une cle differente et verifient le refus d'une requete
sans cle. La procedure de capture est documentee dans
[`preuves/etape_4`](preuves/etape_4/README.md).

La protection des donnees utilisateur de l'etape 5 se verifie avec :

```bash
make -C preuves/etape_5 check
make -C preuves/etape_5 show-proof
```

La seconde commande affiche cote a cote les champs et un utilisateur en base,
le profil public et une commande. La procedure est documentee dans
[`preuves/etape_5`](preuves/etape_5/README.md).

La limitation du trafic de l'etape 6 se verifie avec :

```bash
make -C preuves/etape_6 check
make -C preuves/etape_6 rate-limit
```

La boucle envoie 200 requetes depuis une meme adresse, compte les statuts `200`
et `429`, affiche `Retry-After`, puis verifie qu'une autre adresse reste admise.
La procedure est documentee dans [`preuves/etape_6`](preuves/etape_6/README.md).

L'evolution compatible des codes promotionnels de l'etape 7 se verifie avec :

```bash
make -C preuves/etape_7 check
make -C preuves/etape_7 without-promo
make -C preuves/etape_7 with-promo
```

Les deux dernieres commandes affichent la meme commande sans puis avec
`BIENVENUE10`. Le controle automatique verifie les totaux exacts, la forme de
reponse historique et le refus d'un code inconnu. Les captures sont documentees
dans [`preuves/etape_7`](preuves/etape_7/README.md).

Le filet de securite automatise de l'etape 8 se lance avec une seule commande :

```bash
make -C preuves/etape_8 check
```

La commande demarre PostgreSQL, rejoue le seed et execute six tests d'integration
sur la pagination, le double paiement, les donnees privees, les erreurs et les
codes promotionnels. L'API Uvicorn n'a pas besoin d'etre lancee pour ces tests.
La procedure et le sabotage volontaire sont documentes dans
[`preuves/etape_8`](preuves/etape_8/README.md).

La simulation de deux livreurs de l'etape 9 se lance avec :

```bash
make -C preuves/etape_9 check
make -C preuves/etape_9 two-couriers
```

La preuve envoie 50 positions pour un premier livreur, controle les reponses
`429`, puis verifie qu'un second livreur peut toujours enregistrer et lire sa
position. Elle demarre une instance Uvicorn dediee afin de rester rejouable. La
procedure est documentee dans [`preuves/etape_9`](preuves/etape_9/README.md).

## Arret

Arreter le serveur Uvicorn avec `Ctrl+C`, puis PostgreSQL avec :

```bash
docker compose down
```
