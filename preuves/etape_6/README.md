# Preuves - Étape 6

La limitation autorise 100 requêtes par adresse IP sur une fenêtre glissante de
60 secondes. À partir de la 101e requête, le middleware renvoie `429` avant le
routage et avant la création de la session SQLAlchemy. La réponse conserve le
format d'erreur commun `application/problem+json` et fournit `Retry-After`.

## Vérification avec Make

L'API et PostgreSQL doivent être démarrés. Depuis ce dossier :

```bash
make check
make rate-limit
```

`make check` utilise une adresse loopback propre à l’exécution et vérifie que :

- une boucle de 200 requêtes produit exactement 100 réponses `200` et 100 réponses `429` ;
- le refus utilise `application/problem+json` avec le même schéma que les autres erreurs ;
- le header `Retry-After` contient un nombre de secondes strictement positif ;
- une seconde adresse IP obtient encore une réponse `200`.

Les adresses `127.0.0.x` et `127.0.1.x` représentent deux clients locaux
distincts sans faire confiance à un header `X-Forwarded-For` falsifiable.

## Capture demandée

Exécuter `make rate-limit` puis capturer le terminal. La commande affiche le
nombre de réponses par statut, les headers utiles et le corps de la réponse
`429`, puis le statut obtenu par un second client. La capture n'est pas générée
automatiquement.

![Un compteur à l'entrée](compteur_a_l'entree.png)

## Absence d'accès à la base

Le middleware de limitation est placé avant l'appel `call_next`. Lorsqu'une
adresse a atteint sa limite, il construit et retourne directement la réponse
`429`. FastAPI ne résout donc pas la dépendance `get_db` de la route et aucune
session ni requête PostgreSQL n'est créée pour la requête refusée.

## Déploiement sur trois serveurs

Le compteur actuel vit dans la mémoire du processus, ce qui convient à
l'instance unique de l'exercice. Avec trois serveurs, il faudrait utiliser Redis
comme compteur partagé et une opération atomique pour que les trois instances
appliquent ensemble la même limite. Cette décision est également consignée dans
le journal de décisions.
