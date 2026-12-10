# Rendu — API Miamzy

Bonjour,

Voici mon rendu pour le projet d'API REST.

**Dépôt Git :** [alexandreNoens/m2_web_services](https://github.com/alexandreNoens/m2_web_services)

Le dépôt contient les réponses aux études de cas, le journal de décisions, le
contrat OpenAPI, les preuves des étapes du projet, ainsi que les instructions
pour installer, lancer et tester l'API. Les prompts utilisés avec une IA sont
également fournis dans `PROMPTS.md`.

## Lancer l'API

Prérequis : Python 3.11 et Docker Compose.

Depuis la racine du dépôt :

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
docker compose up -d --wait postgres
.venv/bin/python -m app.seed
.venv/bin/uvicorn app.main:app --reload
```

L'API est disponible sur <http://localhost:8000> et sa documentation
interactive sur <http://localhost:8000/docs>.

## Lancer les tests

Dans un autre terminal, depuis la racine du dépôt :

```bash
DATABASE_URL=postgresql+psycopg://miamzy:miamzy@localhost:5432/miamzy \
  .venv/bin/python -m pytest -v --disable-warnings tests/test_integration.py
```

Les preuves et commandes de vérification par étape sont dans le dossier
[`preuves/`](preuves/).
