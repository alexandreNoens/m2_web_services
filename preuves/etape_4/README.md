# Preuves - Étape 4

Le client génère une clé pour chaque intention de paiement et l'envoie dans le
header `Idempotency-Key`. Le serveur conserve cette clé avec le paiement. Un
rejeu strictement identique renvoie donc le paiement déjà enregistré avec le
même statut `201`, sans produire un nouvel effet en base.

## Vérification avec Make

L'API et PostgreSQL doivent être démarrés. Depuis ce dossier :

```bash
make check
make replay-payment
make different-key
make missing-key
```

Chaque exécution génère de nouvelles clés horodatées. Les preuves peuvent ainsi
être rejouées sans vider la table `payments`.

`make check` vérifie automatiquement que :

- les trois appels avec la même clé renvoient `201 application/json` ;
- les trois corps de réponse sont strictement identiques ;
- une seule ligne utilise cette clé dans la table `payments` ;
- une autre clé crée un paiement avec un autre identifiant ;
- les deux clés correspondent bien à deux lignes en base ;
- l'absence de clé renvoie `422 application/problem+json` avec un message clair.

## Capture demandée

Exécuter `make replay-payment` puis capturer le terminal. La première partie
affiche les trois réponses sous les noms `reponse1`, `reponse2` et `reponse3`.
Leurs champs, notamment `id` et `paidAt`, sont identiques. La seconde partie
interroge directement PostgreSQL et ne montre qu'une ligne pour la clé utilisée.

![Trois réponses identiques et une seule ligne de paiement](paiement_idempotent_rejoue.png)

La sortie à la forme suivante :

```text
========== TROIS REPONSES ==========
{
  "reponse1": { "id": "...", "status": "succeeded", "paidAt": "..." },
  "reponse2": { "id": "...", "status": "succeeded", "paidAt": "..." },
  "reponse3": { "id": "...", "status": "succeeded", "paidAt": "..." }
}
========== TABLE PAYMENTS ==========
                  id                  | ... |          idempotency_key
--------------------------------------+-----+------------------------------------
 ...                                  | ... | etape-4-replay-...
(1 row)
```

`make different-key` affiche deux paiements possédant des identifiants
différents, puis les deux lignes correspondantes en base. `make missing-key`
affiche le refus de la requête et le détail `header.Idempotency-Key: Field
required`.

## Protection en base

La colonne `payments.idempotency_key` possède une contrainte d'unicité. Elle
garantit qu'une seule requête peut enregistrer une clé, y compris si deux appels
arrivent simultanément. En cas de conflit concurrent, l'API recharge le paiement
déjà validé et renvoie cette même réponse.

Une empreinte SHA-256 de l'identifiant de commande et du corps métier est aussi
conservée. Si un client réutilise une clé pour une requête différente, l'API
renvoie un conflit `409` au lieu de retourner un paiement qui ne correspond pas
à sa demande.
