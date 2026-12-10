# Preuves - Etape 6

La limitation autorise 100 requetes par adresse IP sur une fenetre glissante de
60 secondes. A partir de la 101e requete, le middleware renvoie `429` avant le
routage et avant la creation de la session SQLAlchemy. La reponse conserve le
format d'erreur commun `application/problem+json` et fournit `Retry-After`.

## Verification avec Make

L'API et PostgreSQL doivent etre demarres. Depuis ce dossier :

```bash
make check
make rate-limit
```

`make check` utilise une adresse loopback propre a l'execution et verifie que :

- une boucle de 200 requetes produit exactement 100 reponses `200` et 100 reponses `429` ;
- le refus utilise `application/problem+json` avec le meme schema que les autres erreurs ;
- le header `Retry-After` contient un nombre de secondes strictement positif ;
- une seconde adresse IP obtient encore une reponse `200`.

Les adresses `127.0.0.x` et `127.0.1.x` representent deux clients locaux
distincts sans faire confiance a un header `X-Forwarded-For` falsifiable.

## Capture demandee

Executer `make rate-limit` puis capturer le terminal. La commande affiche le
nombre de reponses par statut, les headers utiles et le corps de la reponse
`429`, puis le statut obtenu par un second client. La capture n'est pas generee
automatiquement.

![Un compteur à l'entrée](compteur_a_l'entree.png)

## Absence d'acces a la base

Le middleware de limitation est place avant l'appel `call_next`. Lorsqu'une
adresse a atteint sa limite, il construit et retourne directement la reponse
`429`. FastAPI ne resout donc pas la dependance `get_db` de la route et aucune
session ni requete PostgreSQL n'est creee pour la requete refusee.

## Deploiement sur trois serveurs

Le compteur actuel vit dans la memoire du processus, ce qui convient a
l'instance unique de l'exercice. Avec trois serveurs, il faudrait utiliser Redis
comme compteur partage et une operation atomique pour que les trois instances
appliquent ensemble la meme limite. Cette decision est egalement consignee dans
le journal de decisions.
