# Preuves - Étape 9

La position courante d'un livreur est remplacée avec
`PUT /v1/couriers/{courierId}/location` et lue avec `GET` sur la même ressource.
Une seule ligne est conservée en base pour chaque livreur.

Chaque livreur dispose de son propre quota de 30 positions sur une fenêtre
glissante de 60 secondes. L'envoi normal toutes les cinq secondes représente 12
positions par minute et reste donc sous la limite.

## Vérification avec Make

Installer les dépendances du projet, puis lancer :

```bash
make -C preuves/etape_9 check
```

La commande démarre PostgreSQL, rejoue le seed et lance une instance Uvicorn
dédiée sur le port `8099`. Elle vérifie automatiquement que :

- 50 envois du premier livreur produisent 30 réponses `200` et 20 réponses `429` ;
- le refus respecte `application/problem+json` et fournit `Retry-After` ;
- le second livreur peut encore enregistrer sa position avec une réponse `200` ;
- les deux positions courantes peuvent être lues ;
- le premier livreur conserve son 30e point, pas les 20 points refusés.

Le serveur de preuve est arrêté automatiquement, même en cas d'échec. Le port
peut être modifié, par exemple avec `make -C preuves/etape_9 check PORT=8100`.

## Démonstration avec deux livreurs

Pour afficher le bilan, la réponse `429` et les deux positions à capturer :

```bash
make -C preuves/etape_9 two-couriers
```

![Démonstration avec deux livreurs](demonstration_avec_deux_livreurs.png)
