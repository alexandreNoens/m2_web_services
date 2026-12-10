# Preuves - Étape 5

La table `users` conserve les données nécessaires au compte : `email`, `phone`
et `password_hash`. Le profil public suit une liste d'autorisation et ne renvoie
que `id`, `firstName`, `lastName` et `createdAt`. Une commande contient seulement
`userId`, sans objet utilisateur imbriqué.

## Vérification avec Make

L'API et PostgreSQL doivent être démarrés. Depuis ce dossier :

```bash
make check
make show-proof
```

`make check` vérifie automatiquement que :

- les trois colonnes sensibles existent dans la table `users` ;
- le profil renvoie exactement les quatre champs publics attendus ;
- ni l'e-mail, ni le téléphone, ni le mot de passe haché ne sont exposés ;
- une commande renvoie `userId`, sans utilisateur complet ni valeur sensible.

## Capture demandée

Exécuter `make show-proof` puis capturer le terminal. La sortie affiche la liste
des colonnes et un utilisateur en base, puis le profil public et une commande.
Elle permet de voir côte à côte que les données sensibles existent bien mais ne
figurent dans aucune réponse HTTP.

![Champs en base et réponses publiques sans fuite](profil_sans_fuite.png)

## Protection dans le code

La route de profil sélectionne explicitement les colonnes autorisées :

```sql
SELECT users.id, users.first_name, users.last_name, users.created_at
FROM users
WHERE users.id = :user_id;
```

Le résultat est ensuite validé par le schéma `UserProfile`, qui contient la même
liste d'autorisation. Une colonne ajoutée demain au modèle ou à la table n'est
donc pas chargée par cette requête et n'est pas sérialisée automatiquement.
