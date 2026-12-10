# Preuves - Étape 3

La liste des commandes utilise une pagination par curseur avec 20 éléments par
défaut et un maximum de 100. Une limite supérieure est refusée avec une erreur
`422` afin de ne jamais lancer une lecture non bornée.

## Vérification avec Make

L'API et PostgreSQL doivent être démarrés. Depuis ce dossier :

```bash
make check
make default-page
make next-page
make oversized-page
make explain
```

`make check` contrôle le nombre d'éléments des deux premières pages, l'absence
de doublons entre elles, la limite de 100 et le refus d'une limite de 100 000.

## Capture demandée

Exécuter `make oversized-page` puis capturer le terminal. La réponse attendue
est une erreur `422 application/problem+json` dont le détail indique que
`query.limit` doit être inférieur ou égal à 100. Aucun tableau de commandes
n'est renvoyé.

Sortie obtenue avec `make oversized-page` :

![Lister 100 000 éléments](lister_100_000_elements.png)

```http
HTTP/1.1 422 Unprocessable Entity
content-type: application/problem+json

{
  "type": "https://miamzy.dev/errors/validation",
  "title": "Donnees invalides",
  "status": 422,
  "detail": "query.limit: Input should be less than or equal to 100",
  "instance": "/v1/orders"
}
```

`make next-page` a également renvoyé deux pages distinctes contenant chacune
20 commandes et deux curseurs successifs.

## Requête bornée

Pour une page obtenue après un curseur, SQLAlchemy envoie une requête équivalente
à celle-ci :

```sql
SELECT orders.id, orders.restaurant_id, orders.user_id, orders.status,
       orders.total_amount_cents, orders.currency, orders.created_at,
       orders.updated_at
FROM orders
WHERE (orders.created_at, orders.id) < (:cursor_created_at, :cursor_id)
ORDER BY orders.created_at DESC, orders.id DESC
LIMIT :limit_plus_one;
```

Pour une page de 20 commandes, `limit_plus_one` vaut 21. La ligne supplémentaire
sert uniquement à détecter l'existence de la page suivante; elle n'est jamais
exposée au client.

L’index utilise le même ordre que le filtre et le tri :

```sql
CREATE INDEX ix_orders_created_at_id_desc
ON orders (created_at DESC, id DESC);
```

`make explain` affiche le plan réel de PostgreSQL pour vérifier le `LIMIT` et
l'utilisation de cet index.

Extrait du plan obtenu sur la base contenant plus de 5 000 commandes :

```text
Limit  (actual rows=21 loops=1)
  -> Index Scan using ix_orders_created_at_id_desc on orders
     (actual rows=21 loops=1)
```
