# Journal de prompts - Groupe : Alexandre Noens

## Étape 0 - Relecture du contrat

**Ce qu'on a demandé à l’IA :**
> Lire le sujet dans `exo.md`, puis relire le contrat `openapi.yml` et le
> journal `journal_decisions.md` afin de vérifier leur cohérence et de proposer
> des corrections adaptées à une petite application scolaire.

**Ce qu'elle a bien fait :**

- Elle a vérifié que les cinq besoins du sujet correspondaient bien à cinq routes REST versionnées.
- Elle a contrôlé les codes HTTP, la pagination, les prix en centimes et les dates au format RFC 3339.
- Elle a repéré que `cardToken` devait être obligatoire pour un paiement par carte.
- Elle a précisé que les prix et le montant total d'une commande sont calculés par le serveur.
- Elle a aligné les erreurs de validation sur le code `422` utilisé par FastAPI.
- Elle a mis à jour le contrat et le journal de décisions ensemble pour éviter qu'ils se contredisent.

**Ce qu'on a dû corriger, et pourquoi :**

- L'IA a d'abord proposé de supprimer la clé d'idempotence pour simplifier l'exercice. C'était une erreur, car l'étape 4 du TP impose une clé obligatoire sur les paiements.
- La relecture du cours et du TP en ligne a montré que les erreurs doivent toutes avoir la même forme. Le contrat utilise donc `application/problem+json`, y compris pour les erreurs de validation.
- Le profil exposait encore l'email et le téléphone. Ces champs ont été retirés, car l’étape 5 précise qu'ils doivent rester en base et ne jamais être renvoyés.

## Étape 0 - Vérification avec le cours complet

**Ce qu'on a demandé à l’IA :**
> Relire le cours et le TP disponibles en ligne, vérifier le contrat par rapport
> à toutes les consignes, puis corriger le fonctionnement de l'idempotence.

**Ce qu'elle a bien fait :**

- Elle a retrouvé dans le TP les exigences exactes de l'étape 4.
- Elle a rendu le header `Idempotency-Key` obligatoire et a indiqué que la clé est générée par le client.
- Elle a défini que la clé est stockée avec le paiement en base pour toute la durée de l'exercice.
- Elle a documenté qu'un rejeu avec la même clé renvoie exactement la même réponse `201` sans créer un second paiement.
- Elle a prévu un `422` si la clé est absente et un `409` si elle est réutilisée pour une requête différente.
- Elle a vérifié la syntaxe YAML et l'absence d'erreurs de formatage dans le diff.

**Ce qu'on a dû corriger, et pourquoi :**

- Le contrat disait à la fois qu'une clé différente crée un nouveau paiement et qu'une commande déjà payée est dans un état incompatible. Ces deux règles se contredisaient.
- La règle finale choisie pour suivre le TP est la suivante : même clé et même requête, même réponse sans nouvel effet ; clé différente, nouveau paiement ; commande annulée, erreur `409`.
- Les étapes futures ne sont pas encore ajoutées au contrat : le rate limiting et sa réponse `429` seront ajoutés à l’étape 6, puis le champ facultatif `promoCode` à l’étape 7.

## Étape 1 - Implémentation des cinq routes

**Ce qu'on a demandé à l’IA :**
> Implémenter l'étape 1 en utilisant le contrat `openapi.yml`,
> compléter les journaux de décisions et de prompts, et rendre les cinq routes
> testables avec curl. FastAPI doit tourner localement et PostgreSQL dans Docker.

**Ce qu'elle a bien fait :**

- Elle a initialisé une application FastAPI et un PostgreSQL Docker sans ajouter d'architecture inutile.
- Elle a implémenté les cinq routes sous `/v1` avec les champs et codes HTTP du contrat.
- Elle a ajouté une pagination par curseur, le calcul serveur des prix et l'idempotence des paiements.
- Elle a uniformisé les erreurs au format `application/problem+json`, y compris les erreurs `422` générées par FastAPI.
- Elle a créé un seed reproductible contenant 20 restaurants et 5 000 commandes.
- Elle a fourni des UUID stables et les cinq commandes curl nécessaires à la démonstration.
- Elle a vérifié les routes sur une vraie instance PostgreSQL et contrôlé le nombre de données en base.

**Ce qu'on a dû corriger, et pourquoi :**

- La première version du seed ajoutait tous les objets avant un seul commit. Comme certaines clés étrangères étaient renseignées directement sans relation ORM, SQLAlchemy ne garantissait pas l'ordre d'insertion attendu.
- Des `flush` explicites ont été ajoutés après les utilisateurs/restaurants puis après les articles, afin que chaque parent existe avant l'insertion des commandes.
- La vérification a aussi confirmé que le prix d'une commande devait venir de la base et non du corps JSON; le corps de création ne contient donc jamais de prix fourni par le client.

## Étape 2 - Uniformisation et preuves des erreurs

**Ce qu'on a demandé à l’IA :**
> Vérifier que l'implémentation respecte les critères de l'étape 2,
> puis créer `preuves/etape_2` avec un `Makefile` et un `README.md` pour préparer
> les trois captures demandées. Compléter ensuite le README avec les réponses
> curl et corriger le champ `type` lorsqu'il vaut `null`.

**Ce qu'elle a bien fait :**

- Elle a contrôlé les trois cas imposés : commande inexistante en `404`, panier vide en `422` et JSON illisible en `422` plutôt qu'en `500`.
- Elle a vérifié que les réponses utilisent toutes `application/problem+json` avec les champs `type`, `title`, `status`, `detail` et `instance`.
- Elle a ajouté un gestionnaire global pour convertir aussi les erreurs HTTP de FastAPI et Starlette dans ce format unique.
- Elle a créé un `Makefile` permettant d'afficher chaque erreur et une cible `make check` qui contrôle automatiquement les codes, le type de contenu et la forme du JSON.
- Elle a préparé les trois emplacements de captures et documenté dans le README les réponses HTTP complètes obtenues avec curl.
- Elle a ajouté les choix de l'étape 2 au journal de décisions et les commandes de vérification au README principal.

**Ce qu'on a dû corriger, et pourquoi :**

- La première version de `preuves/etape_2/README.md` indiquait seulement les commandes et les emplacements des captures. Les sorties HTTP et JSON ont été ajoutées pour conserver le même niveau de preuve que dans l'étape 1.
- Les erreurs métier sans URI spécifique renvoyaient `"type": null`. La valeur standard RFC `"about:blank"` est maintenant utilisée afin que le champ reste explicite et jamais nul.
- Le contrôle automatique a été renforcé pour échouer si `type` vaut `null`.
- Le serveur de démonstration avait été lancé sans l'option `--reload`; les dernières corrections ont donc été validées sur une nouvelle instance avant de demander un redémarrage pour les captures.

## Étape 3 - Pagination bornée et preuves SQL

**Ce qu'on a demandé à l’IA :**
> Planifier puis implémenter l'étape 3, optimiser la liste des
> commandes pour plusieurs millions de lignes et produire des preuves
> rejouables de la limite et de la page suivante.

**Ce qu'elle a bien fait :**

- Elle a conservé les choix déjà présents et proportionnés au projet : 20 commandes par défaut, 100 maximum et pagination par curseur.
- Elle a remplacé le filtre composé avec `OR` par une comparaison du couple `(created_at, id)` correspondant exactement à l’ordre de tri.
- Elle a ajouté un index composite pour éviter de parcourir les pages précédentes lors d'une pagination profonde.
- Elle a conservé `LIMIT limit + 1` afin de détecter la page suivante sans charger toute la table.
- Elle a aligné le contrat OpenAPI, le journal de décisions et les exemples de curseur.
- Elle a ajouté des contrôles automatiques pour la page par défaut, la page suivante, le maximum et la demande de 100 000 éléments.

**Ce qu'on a dû corriger, et pourquoi :**

- Le modèle possédait seulement un index sur `created_at`, alors que le tri utilise aussi `id`; PostgreSQL devait encore départager ou filtrer certaines lignes.
- Les exemples de curseur documentés ne contenaient pas l'identifiant requis par l'implémentation. Ils ont été remplacés par un curseur complet.
- `create_all` ne crée pas un nouvel index lorsque la table existe déjà. La création idempotente de l'index est donc aussi exécutée au démarrage et avant le seed.

## Étape 4 - Idempotence et preuves des paiements

**Ce qu'on a demandé à l’IA :**
> Implémenter l'étape 4, vérifier l'idempotence déjà presente dans
> la route de paiement et produire des preuves rejouables pour tous les résultats
> attendus.

**Ce qu'elle a bien fait :**

- Elle a vérifié que la clé obligatoire, sa contrainte d'unicité et l'empreinte de la requête couvrent les rejeux et les accès concurrents.
- Elle a créé un contrôle qui envoie trois fois le même paiement et compare strictement les trois corps de réponse.
- Elle a interroge directement PostgreSQL pour prouver qu'une seule ligne correspond à la clé rejouée.
- Elle a contrôlé qu'une autre clé crée un autre paiement et qu'une requête sans clé est refusée en `422` avec le format d'erreur commun.
- Elle a utilisé des clés horodatées afin que les preuves restent rejouables sans supprimer les paiements précédents.

**Ce qu'on a dû corriger, et pourquoi :**

- L'implémentation métier existante couvrait déjà les critères de l'étape; il ne fallait pas la remplacer par une nouvelle abstraction inutile.
- Une clé fixe aurait fait dépendre les démonstrations suivantes de l'état de la base. Les scripts génèrent donc une nouvelle paire de clés à chaque exécution de `make`.
- Comparer seulement les identifiants ne prouvait pas que les réponses étaient identiques. Le contrôle utilise aussi `cmp` sur les corps JSON complets.

## Étape 5 - Profil sans fuite

**Ce qu'on a demandé à l’IA :**
> Implémenter l'étape 5 et produire une validation dans `preuves/` identique aux
> étapes précédentes, en prouvant les champs présents en base et leur absence de
> toutes les réponses publiques.

**Ce qu'elle a bien fait :**

- Elle a vérifié que la table contient bien un e-mail, un téléphone et un mot de passe haché.
- Elle a conservé un schéma public avec une liste explicite de quatre champs autorisés.
- Elle a limite la requête SQL de profil à ces quatre colonnes au lieu de charger l'utilisateur complet.
- Elle a ajouté un contrôle rejouable qui compare les colonnes et un enregistrement en base avec la réponse HTTP.
- Elle a vérifié qu'une commande expose uniquement `userId` et jamais un objet utilisateur ni ses données sensibles.

**Ce qu'on a dû corriger, et pourquoi :**

- Le schéma de réponse FastAPI filtrait déjà les champs sensibles, mais la route chargeait toutes les colonnes du modèle ORM. La sélection explicite réduit les données manipulées et garantit qu'une future colonne ne sortira pas automatiquement.
- Une preuve portant uniquement sur le profil ne couvrait pas la consigne concernant les autres routes. Le contrôle inspecte donc aussi une commande.

## Étape 6 - Limitation du trafic et preuves

**Ce qu'on a demandé à l’IA :**
> Implémenter l'étape 6 et produire dans `preuves/` une validation
> identique aux étapes précédentes, sans réaliser la capture d'ecran.

**Ce qu'elle a bien fait :**

- Elle a placé la limitation dans un middleware exécuté avant les routes et l'accès à PostgreSQL.
- Elle a limite chaque adresse IP à 100 requêtes sur 60 secondes sans bloquer les autres adresses.
- Elle a renvoyé une erreur `429 application/problem+json` avec un header `Retry-After` et un détail indiquant le délai.
- Elle a ajouté la réponse `429` au contrat OpenAPI et documenté le passage à un compteur Redis partagé pour trois serveurs.
- Elle a créé une boucle rejouable de 200 requêtes qui compte automatiquement les réponses `200` et `429`, puis contrôle un second client.
- Elle a validé la nouvelle preuve et rejoué les contrôles des étapes 1 à 4 sans régression.

**Ce qu'on a dû corriger, et pourquoi :**

- Utiliser `X-Forwarded-For` pour simuler deux clients aurait permis à un appelant de contourner la limite si ce header était accepté sans proxy de confiance. La preuve utilise donc deux adresses loopback sources distinctes.
- Un contrôle placé dans chaque route aurait dupliqué la logique et aurait pu accéder à la base avant le refus. Le middleware retourne directement la réponse sans appeler la route lorsque le quota est atteint.
- Un compteur en mémoire ne serait pas cohérent entre trois instances. Ce choix est conservé pour l'exercice mono-instance, avec Redis documenté comme solution pour un déploiement distribué.

## Étape 7 - Évolution compatible et codes promotionnels

**Ce qu'on a demandé à l’IA :**
> Implémenter l'étape 7, reproduire le rendu des branches précédentes dans
> `preuves/` et mettre à jour les différents fichiers Markdown.

**Ce qu'elle a bien fait :**

- Elle a étudié les branches `step-0` à `step-6` avant de modifier le projet afin de conserver les conventions de preuve et de documentation.
- Elle a ajouté `promoCode` comme propriété facultative sans changer la route `/v1`, les champs obligatoires ni le schéma de réponse.
- Elle a placé les promotions dans une nouvelle table compatible avec l'initialisation existante et ajouté `BIENVENUE10` au seed rejouable.
- Elle a appliqué la remise uniquement avec des entiers en centimes et documenté la règle d'arrondi.
- Elle a créé une preuve automatique qui contrôle les totaux exacts avec et sans promotion, les champs historiques et le format d'erreur d'un code inconnu.
- Elle a aligné le contrat OpenAPI, le README principal, le journal de décisions et les deux captures demandées.

**Ce qu'on a dû corriger, et pourquoi :**

- Ajouter des colonnes de promotion à `orders` aurait exigé une vraie migration, car `create_all` ne modifie pas les tables existantes. Une table de codes séparée et le total final existant suffisent pour cette étape.
- Vérifier seulement que le total promotionnel est inférieur aurait pu laisser passer une remise appliquée deux fois. La preuve attend exactement `1780` puis `1602` centimes.
- Une version 2 aurait dupliqué l'API sans nécessité : l'ajout d'un champ de requête facultatif est compatible avec les clients existants.

## Étape 8 - Filet de sécurité automatisé

**Ce qu'on a demandé à l’IA :**
> Implémenter l'étape 8 de l'exercice avec au moins six tests automatiques et
> les mêmes preuves et mises à jour Markdown que les étapes précédentes.

**Ce qu'elle a bien fait :**

- Elle a sélectionné exactement six scénarios qui couvrent toutes les protections minimales demandées et deux régressions importantes supplémentaires.
- Elle a utilisé la vraie application FastAPI et PostgreSQL au lieu de mocks qui auraient masqué les effets en base.
- Elle a vérifié les corps, les listes de champs, les montants et les lignes SQL plutôt que les seuls statuts HTTP.
- Elle a rendu la suite déterministe en rejouant le seed et en nettoyant les paiements et commandes créés.
- Elle a regroupé le démarrage de PostgreSQL et les six tests derrière une seule commande `make`.
- Elle a produit une preuve verte et une preuve rouge obtenue après le sabotage temporaire de la limite de pagination.

**Ce qu'on a dû corriger, et pourquoi :**

- Tester le double paiement uniquement par l'égalité des réponses ne prouvait pas l'absence d'un second effet. Le test compte aussi les lignes dans `payments`.
- Faire dépendre les tests d'un serveur Uvicorn manuel aurait rendu la suite sensible au code déjà charge et au limiteur en mémoire. `TestClient` crée une application neuve dans le processus de test.
- Le sabotage devait retirer une vraie protection sans affaiblir définitivement le projet. La limite a été portée temporairement à 100 000 pour obtenir le test rouge, puis restaurée à 100.

## Étape 9 - Position du livreur

**Ce qu'on a demandé à l’IA :**
> Implémenter l'étape 9 de `exo.md` avec le même rendu que les branches
> précédentes, sur une branche `step-9`, et préparer la preuve sans capture.

**Ce qu'elle a bien fait :**

- Elle a comparé les branches précédentes avant de reprendre leurs conventions de code, de documentation et de preuve.
- Elle a modélisé la position courante comme une ressource remplacée avec `PUT` et lue avec `GET`.
- Elle a conservé une seule position par livreur et validé les bornes géographiques dans l'API comme dans PostgreSQL.
- Elle a ajouté un quota glissant indépendant de 30 positions par minute pour chaque livreur.
- Elle a produit une démonstration rejouable avec 50 envois pour un livreur et un second livreur qui reste admis.
- Elle a aligné l'implémentation, le contrat OpenAPI, le README et le journal de décisions.

**Ce qu'on a dû corriger, et pourquoi :**

- Réutiliser uniquement la limite globale par adresse IP aurait ralenti ensemble deux livreurs derrière la même adresse. Un compteur dédié utilise donc `courierId`.
- Conserver toutes les positions aurait ajouté une table d'historique inutile au résultat attendu. La clé primaire `courier_id` garantit une seule position courante.
- Une preuve dépendant d'un compteur déjà utilisé aurait été difficile à rejouer. Le Makefile lance sa propre instance Uvicorn pour repartir avec des compteurs vides.

## Bloc 2 — Étape 2 : Connexion et JWT

**Ce qu'on a demandé à l'IA :**
> Implémente l'étape 2 du bloc 2 : connexion e-mail/mot de passe, vérification
> bcrypt, JWT signé de 15 minutes maximum, erreurs 401 uniformes, protection de
> toutes les routes du TP 1 et preuves rejouables.

**Ce qu'elle a réalisé :**

- Elle a ajouté la route de connexion et vérifie les hachages bcrypt stockés en
  base.
- Elle émet un JWT HS256 de 15 minutes contenant seulement `sub`, `role`, `iat`
  et `exp`, sans donnée sensible.
- Elle a appliqué une dépendance Bearer aux routes métier existantes et retourne
  `401 application/problem+json` sans jeton ou avec un jeton expiré.
- Elle a ajouté des tests d'intégration pour la connexion, les identifiants
  incorrects uniformes, l'absence de jeton et l'expiration.
- Elle a documenté la route et fourni les preuves rejouables demandées.

**Corrections humaines éventuelles :**

- Aucune à ce stade.

## Bloc 2 — Étape 9 : Secrets hors du code

**Ce qu'on a demandé à l'IA :**
> Faire l'étape 9 du bloc 2 : déplacer la clé JWT et les identifiants de base
> dans l'environnement, contrôler Git, produire une preuve rejouable et
> documenter la rotation d'un éventuel secret historique.

**Ce qu'elle a réalisé :**

- Elle a supprimé la clé JWT et l'URL PostgreSQL codées en dur, puis rendu ces
  variables obligatoires au démarrage.
- Elle a ajouté `.env.example`, conservé `.env` dans `.gitignore` et configuré
  Docker Compose avec les variables PostgreSQL.
- Elle a généré une nouvelle clé locale de plus de 32 caractères aléatoires.
- Elle a créé une preuve qui vérifie la configuration courante et audite les
  commits sans afficher de valeur secrète.
- Elle a relevé l'ancienne clé de développement dans l'historique et documenté
  son retrait et sa rotation.

**Corrections humaines éventuelles :**

- Aucune à ce stade.

## Bloc 2 — Étape 3 : Vérification cryptographique du JWT

**Ce qu'on a demandé à l'IA :**
> Faire l'étape 3 : vérifier systématiquement signature, algorithme et
> expiration des JWT, refuser un rôle modifié, un jeton non signé et une autre
> clé, puis produire les tests et preuves rejouables.

**Ce qu'elle a réalisé :**

- Elle a rendu explicites les validations de signature et d'expiration dans la
  dépendance JWT, avec HS256 comme seul algorithme accepté.
- Elle a ajouté un test d'intégration qui modifie le rôle sans recalculer la
  signature, construit un jeton `alg: none` et signe un jeton avec une autre clé.
- Elle a créé une commande de preuve par attaque, des captures sans valeur de
  jeton ou de clé, et la commande globale `make check`.
- Elle a complété le README et le journal de décisions avec le refus `401` et la
  règle interdisant toute authentification sur un payload non vérifié.

**Corrections humaines éventuelles :**

- Aucune à ce stade.

## Bloc 2 — Étape 4 : Autorisation par propriétaire

**Ce qu'on a demandé à l'IA :**
> Implémenter uniquement l'étape 4 du bloc 2 : restreindre les commandes et le
> profil au propriétaire identifié par le JWT vérifié, refuser les ressources
> tierces, créer les tests et preuves rejouables, puis documenter les choix.

**Ce qu'elle a réalisé :**

- Elle a filtré les listes et recherches de commandes avec le `sub` validé du JWT.
- Elle a refusé en `404` la lecture, le paiement et le profil d'un autre client,
  sans modification de la commande visée.
- Elle a conservé `userId` pour la compatibilité du contrat TP 1 tout en ignorant
  sa valeur à la création au profit de l'identité authentifiée.
- Elle a ajouté des tests d'intégration et une preuve Make comparant deux comptes,
  sans afficher de jeton ou de mot de passe.

**Corrections humaines éventuelles :**

- Aucune à ce stade.

## Bloc 2 — Étape 5 : Autorisation par rôle

**Ce qu'on a demandé à l'IA :**
> Faire l'étape 5 du bloc 2 : centraliser l'autorisation par rôle, ajouter une
> liste complète des commandes réservée à l'admin, permettre au seul livreur
> affecté de livrer une commande, puis produire tests, preuves et documentation.

**Ce qu'elle a réalisé :**

- Elle a ajouté une dépendance `require_roles` réutilisable, qui refuse les
  rôles non autorisés par `403` après la vérification JWT existante.
- Elle a créé `GET /v1/admin/orders`, accessible à l'admin, refusé au client et
  protégé par `401` sans jeton.
- Elle a ajouté une affectation nullable de livreur aux commandes et la route
  `PATCH /v1/orders/{orderId}/delivery`, limitée au livreur affecté.
- Elle a ajouté les tests d'intégration, le contrat OpenAPI et une preuve
  rejouable sans afficher de jeton ni de mot de passe.

**Corrections humaines éventuelles :**

- Aucune à ce stade.

## Bloc 2 — Étape 6 : Protection contre le force brute

**Ce qu'on a demandé à l'IA :**
> Faire l'étape 6 du bloc 2 : bloquer un compte après cinq échecs de connexion,
> refuser aussi le bon mot de passe pendant le blocage, journaliser sans le mot
> de passe et fournir les tests, preuves et documentation.

**Ce qu'elle a réalisé :**

- Elle a ajouté un compteur d'échecs et une date de fin de blocage persistants
  pour chaque compte.
- Elle a conservé cinq réponses `401`, puis renvoie `429` et `Retry-After` aux
  appels suivants, y compris avec le bon mot de passe.
- Elle a journalisé l'e-mail du compte et le résultat de la tentative sans
  écrire le mot de passe fourni.
- Elle a ajouté un test d'intégration, le contrat OpenAPI et une preuve
  rejouable de six appels sans afficher de secret.

**Corrections humaines éventuelles :**

- Aucune à ce stade.

## Bloc 2 — Étape 7 : Validation stricte des écritures

**Ce qu'on a demandé à l'IA :**
> Faire l'étape 7 du bloc 2 : appliquer une liste blanche aux écritures,
> contrôler les valeurs, empêcher le client de choisir un statut, un rôle ou un
> prix, puis produire les tests, preuves et documentation.

**Ce qu'elle a réalisé :**

- Elle a conservé le refus des propriétés inconnues dans les schémas Pydantic
  et l'a rendu explicite dans le contrat OpenAPI.
- Elle a borné les quantités et le nombre de lignes d'une commande.
- Elle a vérifié qu'un statut non autorisé est refusé, qu'une quantité négative
  retourne `422` et qu'un prix client ne remplace jamais le prix du menu.
- Elle a ajouté une preuve Make rejouable, le test d'intégration, le journal de
  décisions et la documentation de l'étape.

**Corrections humaines éventuelles :**

- Aucune à ce stade.

## Bloc 2 — Étape 8 : Recherche sans injection SQL

**Ce qu'on a demandé à l'IA :**
> Faire l'étape 8 du bloc 2 : ajouter une recherche de restaurants par nom,
> utiliser uniquement des requêtes paramétrées, vérifier l'injection SQL, puis
> produire les tests, preuves et documentation.

**Ce qu'elle a réalisé :**

- Elle a ajouté `GET /v1/restaurants?q=` avec une recherche SQLAlchemy `ilike`
  paramétrée et une réponse limitée aux champs publics du restaurant.
- Elle a rendu le seed démonstratif avec quatre pizzerias trouvées par `q=piz`.
- Elle a ajouté un test d'intégration qui vérifie la recherche normale et que
  `q=' OR '1'='1` retourne une liste vide.
- Elle a créé une preuve Make rejouable qui affiche les deux résultats et la
  ligne de code SQLAlchemy, puis a documenté la décision et la route.
- Elle a recherché les constructions SQL dans le projet : seules les migrations
  statiques emploient du SQL brut, sans entrée HTTP concaténée.

**Corrections humaines éventuelles :**

- Aucune à ce stade.

## Bloc 2 — Étape 10 : Jeton partenaire limité

**Ce qu'on a demandé à l'IA :**
> Faire l'étape 10 du bloc 2 : émettre un jeton partenaire en lecture seule,
> limité aux commandes d'un restaurant, révocable indépendamment, puis ajouter
> les tests, preuves rejouables et la documentation.

**Ce qu'elle a réalisé :**

- Elle a ajouté un accès partenaire persisté et une émission de JWT réservée à
  l'administrateur, avec le scope `orders:read` et un restaurant unique.
- Elle a ajouté une route de lecture dédiée qui vérifie le scope, le restaurant
  et l'absence de révocation avant de lire les commandes.
- Elle a ajouté une révocation unitaire et un test couvrant lecture autorisée,
  refus d'écriture, refus inter-restaurant et refus après révocation.
- Elle a créé les preuves et documenté la décision de sécurité.

**Corrections humaines éventuelles :**

- Aucune à ce stade.

## Bloc 2 — Étape 11 : Tests de sécurité

**Ce qu'on a demandé à l'IA :**

> Faire l'étape 11 du bloc 2 : ajouter au moins six tests qui rejouent les
> attaques imposées, vérifient les refus et les effets en base, puis fournir une
> commande unique, une preuve rejouable et la documentation associée.

**Ce qu'elle a réalisé :**

- Elle a créé six tests dédiés aux JWT invalides, à l'accès à une commande
  tierce, à l'accès administrateur, au force brute, à l'injection SQL et à
  l'élévation de rôle.
- Elle a vérifié les comptes de ressources avant et après les attaques et le
  statut inchangé de la commande tierce.
- Elle a ajouté `make test` à la racine pour démarrer PostgreSQL, rejouer le
  seed et lancer tous les tests du TP 1 et du bloc 2.
- Elle a créé une preuve dont la sortie est capturable sans afficher de jeton ou
  de secret, et a documenté les comptes de démonstration.

**Corrections humaines éventuelles :**

- Aucune à ce stade.

## Bloc 2 — Étape 12 : Écran d'autorisation partenaire

**Ce qu'on a demandé à l'IA :**

> Faire l'étape 12 bonus du bloc 2 : afficher l'accord explicite du client pour
> une application partenaire, émettre un jeton limité à ses seules commandes,
> permettre la révocation immédiate, puis ajouter test, preuve et documentation.

**Ce qu'elle a réalisé :**

- Elle a ajouté un écran HTML avec les actions Refuser et Autoriser, servi à un
  client déjà authentifié.
- Elle a persisté le consentement séparément de l'accès partenaire et émet un
  JWT au scope `user-orders:read`, limité à un seul identifiant client.
- Elle a ajouté une route partenaire de lecture qui refuse tout autre client et
  une révocation contrôlée par le propriétaire du consentement.
- Elle a ajouté un test du parcours complet, de la page à la révocation, ainsi
  que les commandes de preuve et la documentation.

**Corrections humaines éventuelles :**

- Aucune à ce stade.
