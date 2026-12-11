# Preuves - Bloc 2, étape 8 : recherche sans injection SQL

Les commandes démarrent PostgreSQL et une instance Uvicorn dédiée, puis rejouent
le seed. Elles recherchent les pizzerias avec `q=piz`, puis envoient la chaîne
d'injection SQL demandée. La sortie affiche également la ligne SQLAlchemy qui
construit la requête paramétrée.

## Commandes

Depuis ce dossier :

```bash
make check
make proof
```

`make check` vérifie que quatre pizzerias sont trouvées et que
`q=' OR '1'='1` retourne une liste vide.

## Capture

- [Résultat rejouable des deux recherches et de la requête](recherche_sans_injection.png)
