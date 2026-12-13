# Preuves - Bloc 2, étape 2 : connexion et JWT

Ce dossier vérifie la connexion bcrypt, l'émission d'un JWT court et le refus
des requêtes non authentifiées. Les commandes lancent une instance Uvicorn
locale dédiée et rejouent le seed : elles ne dépendent donc pas d'un serveur
démarré manuellement.

## Commandes

Depuis ce dossier :

```bash
make check
make login
make missing-token
make expired-token
```

- `make check` contrôle un `200` de connexion, un JWT Bearer valide au plus 15
  minutes, puis les `401` sans jeton et avec un jeton expiré.
- `make login` affiche le type et la durée du jeton. La valeur du JWT est
  volontairement masquée : un jeton est un justificatif d'accès.
- `make missing-token` et `make expired-token` affichent les documents Problem
  Details de refus correspondants.

## Captures demandées

Les trois captures suivantes ont été générées à partir des sorties des commandes
ci-dessus. Aucun jeton n'y est visible.

- [`connexion.png`](connexion.png) : sortie de `make login`.
- [`sans_jeton.png`](sans_jeton.png) : sortie de `make missing-token`.
- [`jeton_expire.png`](jeton_expire.png) : sortie de `make expired-token`.

Les sorties montrent respectivement une connexion réussie sans exposer le JWT,
un `401` sans header Authorization, puis un `401` avec un JWT dont `exp` est
déjà passé.
