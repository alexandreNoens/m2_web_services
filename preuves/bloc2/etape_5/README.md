# Preuves - Bloc 2, étape 5 : autorisation par rôle

Les commandes démarrent PostgreSQL et une instance Uvicorn dédiée, rejouent le
seed, puis obtiennent les jetons des trois comptes de démonstration sans les
afficher. Elles contrôlent les trois résultats exigés pour la route admin et la
livraison par le seul livreur affecté.

## Commandes

Depuis ce dossier :

```bash
make check
make proof
```

`make check` vérifie que `GET /v1/admin/orders` retourne `401` sans jeton,
`403` pour un client et `200` avec des commandes de plusieurs clients pour
l'administrateur. Il vérifie aussi qu'un client reçoit `403` sur la livraison et
que le livreur affecté fait passer la commande de démonstration à `delivered`.

`make proof` produit la sortie ci-dessous, sans jeton ni mot de passe.

## Capture

- [Résultat rejouable des contrôles de rôle](autorisation_roles.pdf)
