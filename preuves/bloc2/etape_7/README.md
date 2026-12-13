# Preuves - Bloc 2, étape 7 : validation stricte des écritures

Les commandes démarrent PostgreSQL et une instance Uvicorn dédiée, puis rejouent
le seed. Elles vérifient une quantité négative, un statut non prévu, un prix
client ignoré et une tentative d'élévation de rôle sans afficher le JWT.

## Commandes

Depuis ce dossier :

```bash
make check
make proof
```

`make check` contrôle les deux refus `422`, le calcul serveur de `1780` centimes
malgré `unitPriceCents: 1`, et le rôle `client` malgré `role: admin`.

## Capture

- [Résultat rejouable des quatre requêtes](validation_ecritures.png)
