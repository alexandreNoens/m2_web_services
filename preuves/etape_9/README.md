# Preuves - Etape 9

La position courante d'un livreur est remplacee avec
`PUT /v1/couriers/{courierId}/location` et lue avec `GET` sur la meme ressource.
Une seule ligne est conservee en base pour chaque livreur.

Chaque livreur dispose de son propre quota de 30 positions sur une fenetre
glissante de 60 secondes. L'envoi normal toutes les cinq secondes represente 12
positions par minute et reste donc sous la limite.

## Verification avec Make

Installer les dependances du projet, puis lancer :

```bash
make -C preuves/etape_9 check
```

La commande demarre PostgreSQL, rejoue le seed et lance une instance Uvicorn
dediee sur le port `8099`. Elle verifie automatiquement que :

- 50 envois du premier livreur produisent 30 reponses `200` et 20 reponses `429` ;
- le refus respecte `application/problem+json` et fournit `Retry-After` ;
- le second livreur peut encore enregistrer sa position avec une reponse `200` ;
- les deux positions courantes peuvent etre lues ;
- le premier livreur conserve son 30e point, pas les 20 points refuses.

Le serveur de preuve est arrete automatiquement, meme en cas d'echec. Le port
peut etre modifie, par exemple avec `make -C preuves/etape_9 check PORT=8100`.

## Demonstration avec deux livreurs

Pour afficher le bilan, la reponse `429` et les deux positions a capturer :

```bash
make -C preuves/etape_9 two-couriers
```

![Demonstration avec deux livreurs](demonstration_avec_deux_livreurs.png)
