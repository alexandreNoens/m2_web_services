# Preuves - Bloc 2, étape 11 : tests de sécurité

Les six attaques sont automatisées dans
[`tests/test_security.py`](../../../tests/test_security.py). Chaque test vérifie
le refus HTTP et, lorsqu'une ressource métier est visée, l'absence de modification
en base.

## Commandes

Depuis la racine du dépôt, une seule commande démarre PostgreSQL, rejoue le seed
et lance les tests du TP 1 comme ceux du bloc 2 :

```bash
make test
```

Depuis ce dossier, la même suite peut être lancée et sa sortie capturée :

```bash
make check
make proof
```

## Attaques couvertes

- JWT absent, expiré et dont le rôle est modifié ;
- paiement de la commande d'un autre client ;
- accès d'un client à la liste administrateur ;
- force brute suivi d'un essai avec le bon mot de passe ;
- injection SQL dans la recherche de restaurants ;
- élévation de rôle lors de l'inscription.

## Capture

- [Sortie rejouable des tests de sécurité](tests_securite.png)
