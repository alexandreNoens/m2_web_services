# Preuves - Étape 8

La suite contient exactement six tests d'intégration. Elle utilise FastAPI avec
la vraie base PostgreSQL, sans dépendre d'un serveur Uvicorn déjà lancé. Chaque
exécution rejoue le seed et remet donc la base locale dans son état de
démonstration.

## Vérification avec Make

Installer d'abord les dépendances du projet, puis lancer une seule commande :

```bash
.venv/bin/pip install -r requirements.txt
make -C preuves/etape_8 check
```

Le `Makefile` démarre PostgreSQL, réinitialise les données et exécute les six
tests. Ils vérifient au-delà des codes HTTP :

- la liste renvoie au maximum 100 commandes et refuse les limites 101 et 100 000 avec le format d'erreur commun ;
- le curseur renvoie une page suivante ordonnée, sans doublon avec la première ;
- trois rejeux du même paiement donnent une réponse identique et une seule ligne en base ;
- les secrets présents dans `users` sont absents du profil et des commandes ;
- une commande inconnue renvoie le document `404` complet attendu ;
- la promotion change exactement `1780` en `1602` centimes sans modifier la forme de `/v1`.

## Tests verts

La commande doit terminer avec `6 passed`.

![Six tests verts](tests_verts.png)

## Sabotage volontaire

Pour vérifier que le filet peut réellement échouer, la constante
`MAX_ORDER_PAGE_SIZE` de `app/main.py` a été temporairement remplacée par
`100000`. La même commande a alors retourné un test rouge dès la limite `101`,
qui n'était plus refusée. La protection a ensuite été restaurée à `100`.

![Test rouge après sabotage](test_rouge_sabotage.png)
