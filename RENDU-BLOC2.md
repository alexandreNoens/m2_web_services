# Rendu - Bloc 2, API Miamzy

Bonjour,

Voici mon rendu pour le TP du bloc 2 : « Attaquer, puis sécuriser ».

**Dépôt Git :** [alexandreNoens/m2_web_services](https://github.com/alexandreNoens/m2_web_services)

## Livrables

- Les réponses aux neuf études de cas sont dans `REPONSES-BLOC2.md`.
- Le journal des décisions est dans `DECISIONS.md`.
- Le contrat de l'API est dans `openapi.yml`.
- Les preuves de chaque étape sont dans `preuves/bloc2/`.
- Les prompts utilisés avec une IA sont dans `PROMPTS.md`.

## Lancer l'API

Prérequis : Python 3.11 et Docker Compose.

Depuis la racine du dépôt, créer `.env` à partir de `.env.example`, puis renseigner
`DATABASE_URL`, `JWT_SECRET` et les variables PostgreSQL.

```bash
set -a; source .env; set +a
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
docker compose up -d --wait postgres
.venv/bin/python -m app.seed
.venv/bin/uvicorn app.main:app --reload
```

L'API est disponible sur <http://localhost:8000> et sa documentation interactive
sur <http://localhost:8000/docs>.

## Lancer les tests

Depuis la racine du dépôt :

```bash
make test
```

Cette commande démarre PostgreSQL, recharge les données de démonstration et lance
les tests du TP 1 et du bloc 2.

Les commandes de vérification et les captures par étape sont documentées dans
[`preuves/bloc2/`](preuves/bloc2/).
