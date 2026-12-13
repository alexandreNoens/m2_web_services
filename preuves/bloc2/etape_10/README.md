# Preuves - Bloc 2, étape 10 : jeton partenaire limité

Les commandes démarrent PostgreSQL et une instance Uvicorn dédiée, puis rejouent
le seed. Elles émettent un jeton partenaire sans jamais l'afficher. Ce jeton est
limité à un restaurant et au scope de lecture des commandes.

## Commandes

Depuis ce dossier :

```bash
make check
make proof
```

`make check` vérifie la lecture autorisée, le refus sur un autre restaurant, les
refus de création et de paiement, puis le refus immédiat après révocation.

## Capture

- [Résultat rejouable des appels partenaire](appels_partenaire.png)
