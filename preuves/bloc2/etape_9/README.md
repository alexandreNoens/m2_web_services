# Preuves - Bloc 2, étape 9 : secrets hors du code

La configuration locale est dans `.env`, ignoré par Git. Le fichier
`.env.example` ne contient aucune valeur secrète. Avant les commandes, créer et
charger `.env` conformément à la section Installation du README principal.

## Commandes

Depuis ce dossier :

```bash
make check
make proof
```

`make check` vérifie que `DATABASE_URL` est défini, que `JWT_SECRET` contient au
moins 32 caractères, que `.env` est ignoré et qu'aucune valeur de secours n'est
codée dans l'application ou Docker Compose. `make proof` ajoute l'audit Git en
n'affichant que les identifiants et messages des commits, jamais les secrets.

## Historique et rotation

L'audit trouve l'ancienne clé de développement dans le commit `424d38b`. Cette
clé a été retirée du code actif et remplacée par une clé aléatoire locale. Elle
est donc révoquée : elle ne peut plus être acceptée par l'API. Le détail de ce
choix est dans [`DECISIONS.md`](../../../DECISIONS.md).

## Capture

- [Résultat rejouable de la configuration et de l'audit](historique_et_configuration.png)
