# Preuves - Etape 7

La creation de commande accepte desormais le champ facultatif `promoCode`.
Le code actif `BIENVENUE10` retire 10 % du sous-total calcule par le serveur.
Une requete qui omet ce nouveau champ conserve le comportement et la forme de
reponse historiques de `/v1`.

## Verification avec Make

L'API et PostgreSQL doivent etre demarres et le seed rejoue. Depuis ce dossier :

```bash
make check
make without-promo
make with-promo
```

`make check` envoie la meme commande dans les deux cas et verifie que :

- les deux creations renvoient `201 application/json` ;
- le total sans code promo reste egal a `1780` centimes ;
- `BIENVENUE10` applique une seule remise de 10 %, soit un total de `1602` centimes ;
- les champs existants de la reponse sont identiques et aucun n'a ete renomme ou supprime ;
- un code inconnu est refuse en `422 application/problem+json`.

## Captures demandees

Executer chaque commande d'affichage puis capturer le terminal. Elles montrent
le meme utilisateur, le meme restaurant, le meme article et la meme quantite ;
dans les requetes, seul `promoCode` differe. Les reponses possedent aussi des
identifiants et horodatages distincts generes lors de chaque creation.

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

## Compatibilite

L'ajout d'une propriete facultative dans le corps de creation est non cassant.
Les applications deja installees continuent d'envoyer leur corps historique et
recoivent les memes champs. Une version 2 n'est donc pas necessaire.
