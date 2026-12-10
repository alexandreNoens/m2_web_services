# Preuves - Etape 5

La table `users` conserve les donnees necessaires au compte : `email`, `phone`
et `password_hash`. Le profil public suit une liste d'autorisation et ne renvoie
que `id`, `firstName`, `lastName` et `createdAt`. Une commande contient seulement
`userId`, sans objet utilisateur imbrique.

## Verification avec Make

L'API et PostgreSQL doivent etre demarres. Depuis ce dossier :

```bash
make check
make show-proof
```

`make check` verifie automatiquement que :

- les trois colonnes sensibles existent dans la table `users` ;
- le profil renvoie exactement les quatre champs publics attendus ;
- ni l'e-mail, ni le telephone, ni le mot de passe hache ne sont exposes ;
- une commande renvoie `userId`, sans utilisateur complet ni valeur sensible.

## Capture demandee

Executer `make show-proof` puis capturer le terminal. La sortie affiche la liste
des colonnes et un utilisateur en base, puis le profil public et une commande.
Elle permet de voir cote a cote que les donnees sensibles existent bien mais ne
figurent dans aucune reponse HTTP.

![Champs en base et reponses publiques sans fuite](profil_sans_fuite.png)

## Protection dans le code

La route de profil selectionne explicitement les colonnes autorisees :

```sql
SELECT users.id, users.first_name, users.last_name, users.created_at
FROM users
WHERE users.id = :user_id;
```

Le resultat est ensuite valide par le schema `UserProfile`, qui contient la meme
liste d'autorisation. Une colonne ajoutee demain au modele ou a la table n'est
donc pas chargee par cette requete et n'est pas serialisee automatiquement.
