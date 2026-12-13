# Preuves - Bloc 2, étape 3 : vérification cryptographique du JWT

Les commandes démarrent PostgreSQL et une instance Uvicorn dédiée, puis rejouent
le seed. Elles construisent les jetons d'attaque uniquement en mémoire et ne les
affichent jamais.

## Commandes

Depuis ce dossier :

```bash
make check
make role-tampered
make unsigned-token
make other-key-token
```

`make check` vérifie que chaque requête reçoit `401 application/problem+json`.
Les trois attaques sont une modification locale du rôle sans nouvelle signature,
un JWT avec `alg: none` et un JWT HS256 signé avec une clé aléatoire différente.

## Captures

- [Rôle modifié refusé](role_modifie.png)
- [Jeton non signé refusé](jeton_non_signe.png)
- [Autre clé refusée](autre_cle.png)

Ces captures reprennent les sorties des cibles `make` correspondantes, sans
exposer de JWT ni de clé de signature.
