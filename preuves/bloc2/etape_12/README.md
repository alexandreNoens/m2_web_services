# Preuves - Bloc 2, étape 12 : écran d'autorisation

Le test rejoue le parcours complet sans afficher de JWT ni de mot de passe : un
client ouvre l'écran, autorise l'application partenaire, contrôle que celle-ci
ne lit que ses commandes, puis révoque l'accès et vérifie le refus immédiat.

## Commandes

Depuis ce dossier :

```bash
make check
make screen
make authorized
make revoked
```

Chaque commande démarre une API isolée, rejoue le seed, masque les jetons et
écrit une sortie capturable : `ecran_autorisation.txt`, `lecture_limitee.txt`
et `revocation.txt`. `make proof` exécute les trois commandes à la suite.

## Captures du parcours

- [Écran Refuser / Autoriser](ecran_autorisation.txt)
- [Lecture limitée aux commandes du client](lecture_limitee.txt)
- [Refus après révocation](revocation.txt)
