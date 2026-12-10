# Journal de prompts - Groupe : Alexandre Noens

## Etape 0 - Relecture du contrat

**Ce qu'on a demande a l'IA :**
> Lire le sujet dans `exo.md`, puis relire le contrat `openapi.yml` et le
> journal `journal_decisions.md` afin de verifier leur coherence et de proposer
> des corrections adaptees a une petite application scolaire.

**Ce qu'elle a bien fait :**

- Elle a verifie que les cinq besoins du sujet correspondaient bien a cinq routes REST versionnees.
- Elle a controle les codes HTTP, la pagination, les prix en centimes et les dates au format RFC 3339.
- Elle a repere que `cardToken` devait etre obligatoire pour un paiement par carte.
- Elle a precise que les prix et le montant total d'une commande sont calcules par le serveur.
- Elle a aligne les erreurs de validation sur le code `422` utilise par FastAPI.
- Elle a mis a jour le contrat et le journal de decisions ensemble pour eviter qu'ils se contredisent.

**Ce qu'on a du corriger, et pourquoi :**

- L'IA a d'abord propose de supprimer la cle d'idempotence pour simplifier l'exercice. C'etait une erreur, car l'etape 4 du TP impose une cle obligatoire sur les paiements.
- La relecture du cours et du TP en ligne a montre que les erreurs doivent toutes avoir la meme forme. Le contrat utilise donc `application/problem+json`, y compris pour les erreurs de validation.
- Le profil exposait encore l'email et le telephone. Ces champs ont ete retires, car l'etape 5 precise qu'ils doivent rester en base et ne jamais etre renvoyes.

## Etape 0 - Verification avec le cours complet

**Ce qu'on a demande a l'IA :**
> Relire le cours et le TP disponibles en ligne, verifier le contrat par rapport
> a toutes les consignes, puis corriger le fonctionnement de l'idempotence.

**Ce qu'elle a bien fait :**

- Elle a retrouve dans le TP les exigences exactes de l'etape 4.
- Elle a rendu le header `Idempotency-Key` obligatoire et a indique que la cle est generee par le client.
- Elle a defini que la cle est stockee avec le paiement en base pour toute la duree de l'exercice.
- Elle a documente qu'un rejeu avec la meme cle renvoie exactement la meme reponse `201` sans creer un second paiement.
- Elle a prevu un `422` si la cle est absente et un `409` si elle est reutilisee pour une requete differente.
- Elle a verifie la syntaxe YAML et l'absence d'erreurs de formatage dans le diff.

**Ce qu'on a du corriger, et pourquoi :**

- Le contrat disait a la fois qu'une cle differente cree un nouveau paiement et qu'une commande deja payee est dans un etat incompatible. Ces deux regles se contredisaient.
- La regle finale choisie pour suivre le TP est la suivante : meme cle et meme requete, meme reponse sans nouvel effet ; cle differente, nouveau paiement ; commande annulee, erreur `409`.
- Les etapes futures ne sont pas encore ajoutees au contrat : le rate limiting et sa reponse `429` seront ajoutes a l'etape 6, puis le champ facultatif `promoCode` a l'etape 7.

## Etape 1 - Implementation des cinq routes

**Ce qu'on a demande a l'IA :**
> Implementer l'etape 1 en utilisant le contrat `openapi.yml`,
> completer les journaux de decisions et de prompts, et rendre les cinq routes
> testables avec curl. FastAPI doit tourner localement et PostgreSQL dans Docker.

**Ce qu'elle a bien fait :**

- Elle a initialise une application FastAPI et un PostgreSQL Docker sans ajouter d'architecture inutile.
- Elle a implemente les cinq routes sous `/v1` avec les champs et codes HTTP du contrat.
- Elle a ajoute une pagination par curseur, le calcul serveur des prix et l'idempotence des paiements.
- Elle a uniformise les erreurs au format `application/problem+json`, y compris les erreurs `422` generees par FastAPI.
- Elle a cree un seed reproductible contenant 20 restaurants et 5 000 commandes.
- Elle a fourni des UUID stables et les cinq commandes curl necessaires a la demonstration.
- Elle a verifie les routes sur une vraie instance PostgreSQL et controle le nombre de donnees en base.

**Ce qu'on a du corriger, et pourquoi :**

- La premiere version du seed ajoutait tous les objets avant un seul commit. Comme certaines cles etrangeres etaient renseignees directement sans relation ORM, SQLAlchemy ne garantissait pas l'ordre d'insertion attendu.
- Des `flush` explicites ont ete ajoutes apres les utilisateurs/restaurants puis apres les articles, afin que chaque parent existe avant l'insertion des commandes.
- La verification a aussi confirme que le prix d'une commande devait venir de la base et non du corps JSON; le corps de creation ne contient donc jamais de prix fourni par le client.

## Etape 2 - Uniformisation et preuves des erreurs

**Ce qu'on a demande a l'IA :**
> Verifier que l'implementation respecte les criteres de l'etape 2,
> puis creer `preuves/etape_2` avec un `Makefile` et un `README.md` pour preparer
> les trois captures demandees. Completer ensuite le README avec les reponses
> curl et corriger le champ `type` lorsqu'il vaut `null`.

**Ce qu'elle a bien fait :**

- Elle a controle les trois cas imposes : commande inexistante en `404`, panier vide en `422` et JSON illisible en `422` plutot qu'en `500`.
- Elle a verifie que les reponses utilisent toutes `application/problem+json` avec les champs `type`, `title`, `status`, `detail` et `instance`.
- Elle a ajoute un gestionnaire global pour convertir aussi les erreurs HTTP de FastAPI et Starlette dans ce format unique.
- Elle a cree un `Makefile` permettant d'afficher chaque erreur et une cible `make check` qui controle automatiquement les codes, le type de contenu et la forme du JSON.
- Elle a prepare les trois emplacements de captures et documente dans le README les reponses HTTP completes obtenues avec curl.
- Elle a ajoute les choix de l'etape 2 au journal de decisions et les commandes de verification au README principal.

**Ce qu'on a du corriger, et pourquoi :**

- La premiere version de `preuves/etape_2/README.md` indiquait seulement les commandes et les emplacements des captures. Les sorties HTTP et JSON ont ete ajoutees pour conserver le meme niveau de preuve que dans l'etape 1.
- Les erreurs metier sans URI specifique renvoyaient `"type": null`. La valeur standard RFC `"about:blank"` est maintenant utilisee afin que le champ reste explicite et jamais nul.
- Le controle automatique a ete renforce pour echouer si `type` vaut `null`.
- Le serveur de demonstration avait ete lance sans l'option `--reload`; les dernieres corrections ont donc ete validees sur une nouvelle instance avant de demander un redemarrage pour les captures.

## Etape 3 - Pagination bornee et preuves SQL

**Ce qu'on a demande a l'IA :**
> Planifier puis implementer l'etape 3, optimiser la liste des
> commandes pour plusieurs millions de lignes et produire des preuves
> rejouables de la limite et de la page suivante.

**Ce qu'elle a bien fait :**

- Elle a conserve les choix deja presents et proportionnes au projet : 20 commandes par defaut, 100 maximum et pagination par curseur.
- Elle a remplace le filtre compose avec `OR` par une comparaison du couple `(created_at, id)` correspondant exactement a l'ordre de tri.
- Elle a ajoute un index composite pour eviter de parcourir les pages precedentes lors d'une pagination profonde.
- Elle a conserve `LIMIT limit + 1` afin de detecter la page suivante sans charger toute la table.
- Elle a aligne le contrat OpenAPI, le journal de decisions et les exemples de curseur.
- Elle a ajoute des controles automatiques pour la page par defaut, la page suivante, le maximum et la demande de 100 000 elements.

**Ce qu'on a du corriger, et pourquoi :**

- Le modele possedait seulement un index sur `created_at`, alors que le tri utilise aussi `id`; PostgreSQL devait encore departager ou filtrer certaines lignes.
- Les exemples de curseur documentes ne contenaient pas l'identifiant requis par l'implementation. Ils ont ete remplaces par un curseur complet.
- `create_all` ne cree pas un nouvel index lorsque la table existe deja. La creation idempotente de l'index est donc aussi executee au demarrage et avant le seed.

## Etape 4 - Idempotence et preuves des paiements

**Ce qu'on a demande a l'IA :**
> Implementer l'etape 4, verifier l'idempotence deja presente dans
> la route de paiement et produire des preuves rejouables pour tous les resultats
> attendus.

**Ce qu'elle a bien fait :**

- Elle a verifie que la cle obligatoire, sa contrainte d'unicite et l'empreinte de la requete couvrent les rejeux et les acces concurrents.
- Elle a cree un controle qui envoie trois fois le meme paiement et compare strictement les trois corps de reponse.
- Elle a interroge directement PostgreSQL pour prouver qu'une seule ligne correspond a la cle rejouee.
- Elle a controle qu'une autre cle cree un autre paiement et qu'une requete sans cle est refusee en `422` avec le format d'erreur commun.
- Elle a utilise des cles horodatees afin que les preuves restent rejouables sans supprimer les paiements precedents.

**Ce qu'on a du corriger, et pourquoi :**

- L'implementation metier existante couvrait deja les criteres de l'etape; il ne fallait pas la remplacer par une nouvelle abstraction inutile.
- Une cle fixe aurait fait dependre les demonstrations suivantes de l'etat de la base. Les scripts generent donc une nouvelle paire de cles a chaque execution de `make`.
- Comparer seulement les identifiants ne prouvait pas que les reponses etaient identiques. Le controle utilise aussi `cmp` sur les corps JSON complets.

## Etape 5 - Profil sans fuite

**Ce qu'on a demande a l'IA :**
> Implementer l'etape 5 et produire une validation dans `preuves/` identique aux
> etapes precedentes, en prouvant les champs presents en base et leur absence de
> toutes les reponses publiques.

**Ce qu'elle a bien fait :**

- Elle a verifie que la table contient bien un e-mail, un telephone et un mot de passe hache.
- Elle a conserve un schema public avec une liste explicite de quatre champs autorises.
- Elle a limite la requete SQL de profil a ces quatre colonnes au lieu de charger l'utilisateur complet.
- Elle a ajoute un controle rejouable qui compare les colonnes et un enregistrement en base avec la reponse HTTP.
- Elle a verifie qu'une commande expose uniquement `userId` et jamais un objet utilisateur ni ses donnees sensibles.

**Ce qu'on a du corriger, et pourquoi :**

- Le schema de reponse FastAPI filtrait deja les champs sensibles, mais la route chargeait toutes les colonnes du modele ORM. La selection explicite reduit les donnees manipulees et garantit qu'une future colonne ne sortira pas automatiquement.
- Une preuve portant uniquement sur le profil ne couvrait pas la consigne concernant les autres routes. Le controle inspecte donc aussi une commande.

## Etape 6 - Limitation du trafic et preuves

**Ce qu'on a demande a l'IA :**
> Implementer l'etape 6 et produire dans `preuves/` une validation
> identique aux etapes precedentes, sans realiser la capture d'ecran.

**Ce qu'elle a bien fait :**

- Elle a place la limitation dans un middleware execute avant les routes et l'acces a PostgreSQL.
- Elle a limite chaque adresse IP a 100 requetes sur 60 secondes sans bloquer les autres adresses.
- Elle a renvoye une erreur `429 application/problem+json` avec un header `Retry-After` et un detail indiquant le delai.
- Elle a ajoute la reponse `429` au contrat OpenAPI et documente le passage a un compteur Redis partage pour trois serveurs.
- Elle a cree une boucle rejouable de 200 requetes qui compte automatiquement les reponses `200` et `429`, puis controle un second client.
- Elle a valide la nouvelle preuve et rejoue les controles des etapes 1 a 4 sans regression.

**Ce qu'on a du corriger, et pourquoi :**

- Utiliser `X-Forwarded-For` pour simuler deux clients aurait permis a un appelant de contourner la limite si ce header etait accepte sans proxy de confiance. La preuve utilise donc deux adresses loopback sources distinctes.
- Un controle place dans chaque route aurait duplique la logique et aurait pu acceder a la base avant le refus. Le middleware retourne directement la reponse sans appeler la route lorsque le quota est atteint.
- Un compteur en memoire ne serait pas coherent entre trois instances. Ce choix est conserve pour l'exercice mono-instance, avec Redis documente comme solution pour un deploiement distribue.

## Etape 7 - Evolution compatible et codes promotionnels

**Ce qu'on a demande a l'IA :**
> Implementer l'etape 7, reproduire le rendu des branches precedentes dans
> `preuves/` et mettre a jour les differents fichiers Markdown.

**Ce qu'elle a bien fait :**

- Elle a etudie les branches `step-0` a `step-6` avant de modifier le projet afin de conserver les conventions de preuve et de documentation.
- Elle a ajoute `promoCode` comme propriete facultative sans changer la route `/v1`, les champs obligatoires ni le schema de reponse.
- Elle a place les promotions dans une nouvelle table compatible avec l'initialisation existante et ajoute `BIENVENUE10` au seed rejouable.
- Elle a applique la remise uniquement avec des entiers en centimes et documente la regle d'arrondi.
- Elle a cree une preuve automatique qui controle les totaux exacts avec et sans promotion, les champs historiques et le format d'erreur d'un code inconnu.
- Elle a aligne le contrat OpenAPI, le README principal, le journal de decisions et les deux captures demandees.

**Ce qu'on a du corriger, et pourquoi :**

- Ajouter des colonnes de promotion a `orders` aurait exige une vraie migration, car `create_all` ne modifie pas les tables existantes. Une table de codes separee et le total final existant suffisent pour cette etape.
- Verifier seulement que le total promotionnel est inferieur aurait pu laisser passer une remise appliquee deux fois. La preuve attend exactement `1780` puis `1602` centimes.
- Une version 2 aurait duplique l'API sans necessite : l'ajout d'un champ de requete facultatif est compatible avec les clients existants.

## Etape 8 - Filet de securite automatise

**Ce qu'on a demande a l'IA :**
> Implementer l'etape 8 de l'exercice avec au moins six tests automatiques et
> les memes preuves et mises a jour Markdown que les etapes precedentes.

**Ce qu'elle a bien fait :**

- Elle a selectionne exactement six scenarios qui couvrent toutes les protections minimales demandees et deux regressions importantes supplementaires.
- Elle a utilise la vraie application FastAPI et PostgreSQL au lieu de mocks qui auraient masque les effets en base.
- Elle a verifie les corps, les listes de champs, les montants et les lignes SQL plutot que les seuls statuts HTTP.
- Elle a rendu la suite deterministe en rejouant le seed et en nettoyant les paiements et commandes crees.
- Elle a regroupe le demarrage de PostgreSQL et les six tests derriere une seule commande `make`.
- Elle a produit une preuve verte et une preuve rouge obtenue apres le sabotage temporaire de la limite de pagination.

**Ce qu'on a du corriger, et pourquoi :**

- Tester le double paiement uniquement par l'egalite des reponses ne prouvait pas l'absence d'un second effet. Le test compte aussi les lignes dans `payments`.
- Faire dependre les tests d'un serveur Uvicorn manuel aurait rendu la suite sensible au code deja charge et au limiteur en memoire. `TestClient` cree une application neuve dans le processus de test.
- Le sabotage devait retirer une vraie protection sans affaiblir definitivement le projet. La limite a ete portee temporairement a 100 000 pour obtenir le test rouge, puis restauree a 100.

## Etape 9 - Position du livreur

**Ce qu'on a demande a l'IA :**
> Implementer l'etape 9 de `exo.md` avec le meme rendu que les branches
> precedentes, sur une branche `step-9`, et preparer la preuve sans capture.

**Ce qu'elle a bien fait :**

- Elle a compare les branches precedentes avant de reprendre leurs conventions de code, de documentation et de preuve.
- Elle a modelise la position courante comme une ressource remplacee avec `PUT` et lue avec `GET`.
- Elle a conserve une seule position par livreur et valide les bornes geographiques dans l'API comme dans PostgreSQL.
- Elle a ajoute un quota glissant independant de 30 positions par minute pour chaque livreur.
- Elle a produit une demonstration rejouable avec 50 envois pour un livreur et un second livreur qui reste admis.
- Elle a aligne l'implementation, le contrat OpenAPI, le README et le journal de decisions.

**Ce qu'on a du corriger, et pourquoi :**

- Reutiliser uniquement la limite globale par adresse IP aurait ralenti ensemble deux livreurs derriere la meme adresse. Un compteur dedie utilise donc `courierId`.
- Conserver toutes les positions aurait ajoute une table d'historique inutile au resultat attendu. La cle primaire `courier_id` garantit une seule position courante.
- Une preuve dependant d'un compteur deja utilise aurait ete difficile a rejouer. Le Makefile lance sa propre instance Uvicorn pour repartir avec des compteurs vides.
