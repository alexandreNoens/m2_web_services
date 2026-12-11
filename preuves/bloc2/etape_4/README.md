# Preuves - Bloc 2, étape 4 : autorisation par propriétaire

Les commandes démarrent PostgreSQL et une instance Uvicorn dédiée, puis rejouent
le seed. Elles authentifient le premier client, sans afficher son JWT ni son mot
de passe, et vérifient que les ressources du second restent inaccessibles.

## Commandes

Depuis ce dossier :

```bash
make check
make proof
```

`make check` contrôle que la liste ne contient que les commandes du premier
client, que sa commande est lisible, et que la lecture de la commande, du profil
et le paiement du second client renvoient tous `404 application/problem+json`.
`make proof` produit la sortie ci-dessous à capturer, sans secret.

## Capture

- [Comparaison des deux clients](comparaison_clients.png)

La sortie confirme que la liste ne contient qu'un seul identifiant de client et
que les trois tentatives sur une ressource tierce sont refusées en `404`.
