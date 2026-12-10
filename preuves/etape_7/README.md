# Preuves - Étape 7

La création de commande accepte désormais le champ facultatif `promoCode`.
Le code actif `BIENVENUE10` retire 10 % du sous-total calculé par le serveur.
Une requête qui omet ce nouveau champ conserve le comportement et la forme de
réponse historiques de `/v1`.

## Vérification avec Make

L'API et PostgreSQL doivent être démarrés et le seed rejoué. Depuis ce dossier :

```bash
make check
make without-promo
make with-promo
```

`make check` envoie la même commande dans les deux cas et vérifie que :

- les deux créations renvoient `201 application/json` ;
- le total sans code promo reste égal à `1780` centimes ;
- `BIENVENUE10` applique une seule remise de 10 %, soit un total de `1602` centimes ;
- les champs existants de la réponse sont identiques et aucun n'a été renommé ou supprimé ;
- un code inconnu est refusé en `422 application/problem+json`.

## Captures demandées

Exécuter chaque commande d'affichage puis capturer le terminal. Elles montrent
le même utilisateur, le même restaurant, le même article et la même quantité ;
dans les requêtes, seul `promoCode` diffère. Les réponses possèdent aussi des
identifiants et horodatages distincts générés lors de chaque création.

### Sans code promo

```bash
make without-promo
```

![Commande sans code promo](commande_sans_code_promo.png)

### Avec le code promo

```bash
make with-promo
```

![Commande avec le code promo BIENVENUE10](commande_avec_code_promo.png)

## Compatibilité

L'ajout d'une propriété facultative dans le corps de création est non cassant.
Les applications déjà installées continuent d'envoyer leur corps historique et
reçoivent les mêmes champs. Une version 2 n'est donc pas nécessaire.
