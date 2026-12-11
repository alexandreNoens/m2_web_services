# Preuves - Bloc 2, étape 6 : protection contre le force brute

Les commandes démarrent PostgreSQL et une instance Uvicorn dédiée, rejouent le
seed, puis effectuent six connexions erronées sur le même compte. Les cinq
premières reçoivent `401`; la sixième reçoit `429` avec `Retry-After`. Un essai
avec le bon mot de passe pendant le blocage reçoit aussi `429`.

## Commandes

Depuis ce dossier :

```bash
make check
make proof
```

`make check` vérifie les statuts, le header `Retry-After` et le refus du bon mot
de passe. Ni les mots de passe ni les jetons ne sont affichés par la preuve.

## Capture

- [Résultat rejouable des six tentatives](force_brute.txt)
