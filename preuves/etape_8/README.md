# Preuves - Etape 8

La suite contient exactement six tests d'integration. Elle utilise FastAPI avec
la vraie base PostgreSQL, sans dependre d'un serveur Uvicorn deja lance. Chaque
execution rejoue le seed et remet donc la base locale dans son etat de
demonstration.

## Verification avec Make

Installer d'abord les dependances du projet, puis lancer une seule commande :

```bash
.venv/bin/pip install -r requirements.txt
make -C preuves/etape_8 check
```

Le `Makefile` demarre PostgreSQL, reinitialise les donnees et execute les six
tests. Ils verifient au-dela des codes HTTP :

- la liste renvoie au maximum 100 commandes et refuse les limites 101 et 100 000 avec le format d'erreur commun ;
- le curseur renvoie une page suivante ordonnee, sans doublon avec la premiere ;
- trois rejeux du meme paiement donnent une reponse identique et une seule ligne en base ;
- les secrets presents dans `users` sont absents du profil et des commandes ;
- une commande inconnue renvoie le document `404` complet attendu ;
- la promotion change exactement `1780` en `1602` centimes sans modifier la forme de `/v1`.

## Tests verts

La commande doit terminer avec `6 passed`.

![Six tests verts](tests_verts.png)

## Sabotage volontaire

Pour verifier que le filet peut reellement echouer, la constante
`MAX_ORDER_PAGE_SIZE` de `app/main.py` a ete temporairement remplacee par
`100000`. La meme commande a alors retourne un test rouge des la limite `101`,
qui n'etait plus refusee. La protection a ensuite ete restauree a `100`.

![Test rouge apres sabotage](test_rouge_sabotage.png)
