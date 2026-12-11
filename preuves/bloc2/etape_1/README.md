# Preuves - Bloc 2, étape 1 : comptes et rôles

Ce dossier fournit une preuve rejouable des comptes de démonstration et du
hachage des mots de passe. Il complète le tableau rôles/droits consigné dans
[`DECISIONS.md`](../../../DECISIONS.md).

## Commandes

Depuis ce dossier :

```bash
make setup
make accounts
make check
```

- `make setup` démarre PostgreSQL puis rejoue le seed dans un état connu.
- `make accounts` affiche les quatre comptes nécessaires à l'étape avec leur
  rôle et uniquement le préfixe du hachage bcrypt. Aucun mot de passe n'est
  affiché.
- `make check` exécute le test automatisé : l'envoi de `"role": "admin"` à
  l'inscription produit toujours un compte `client`, dont le mot de passe est
  haché et absent de la réponse HTTP.

## Capture demandée

La capture [`table_utilisateurs.png`](table_utilisateurs.png) a été générée à
partir du résultat de `make accounts`. Relancer cette commande après chaque
modification des données avant de refaire la capture. Le résultat attendu est
de la forme suivante :

```text
          email           |  role   | password_hash_prefix
--------------------------+---------+----------------------
 user1@example.test       | client  | $2b$12$
 user2@example.test       | client  | $2b$12$
 user3@example.test       | courier | $2b$12$
 user4@example.test       | admin   | $2b$12$
```

Le préfixe `$2b$` identifie bcrypt. La valeur complète n'est pas montrée dans
la capture pour éviter de diffuser un hachage inutilement, mais elle reste en
base et le test vérifie qu'elle ne correspond pas au mot de passe en clair.
