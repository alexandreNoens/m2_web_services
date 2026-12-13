# Études de cas, bloc 2 — Groupe : Alexandre Noens

CAS 1

### Le bulletin de Léa

★★★ ⏱ 12 min

Intranet d'une école

Léa, élève de terminale, consulte son bulletin à l'adresse `/v1/bulletins/2087`. Elle est connectée, la route vérifie bien son jeton.

```javascript
app.get('/v1/bulletins/:id', verifierJeton, async (req, res) => {
  const bulletin = await db.bulletins.findById(req.params.id);
  if (!bulletin) return res.status(404).end();
  res.json(bulletin);
});
```

---

🤔 **Votre analyse**

- Que reçoit Léa si elle appelle `/v1/bulletins/2088` ?

Elle reçoit le bulletin 2088 si il existe.

- Qu'est-ce que la route vérifie ? Qu'est-ce qu'elle ne vérifie pas ?

Elle vérifie que Léa est connectée, grâce au jeton. Elle ne vérifie pas que le bulletin demandé lui appartient.

- Combien de temps faut-il pour récupérer les bulletins de toute l'école ?

Pas beaucoup de temps. Les identifiants sont sûrement dans un ordre logique, donc Léa peut faire une boucle sur les id et récupérer tous les bulletins.

- Écrivez la correction. Quel code renvoyez-vous quand le bulletin n'est pas le sien, et pourquoi celui-là ?

```javascript
app.get('/v1/bulletins/:id', verifierJeton, async (req, res) => {
  const bulletin = await db.bulletins.findById(req.params.id);

  if (!bulletin) {
    return res.status(404).end();
  }

  if (bulletin.studentId !== req.user.id) {
    return res.status(403).json({
      error: "Accès interdit"
    });
  }

  res.json(bulletin);
});
```

Je renverrais `403 Forbidden`, parce que Léa est connectée mais elle n'a pas le droit de consulter ce bulletin. On peut aussi renvoyer `404` si on ne veut pas dire que le bulletin existe.

- Quel principe du cours s'applique ?

Être connecté, ce n'est pas avoir tous les droits. Il faut vérifier l'autorisation pour la ressource demandée.


CAS 2

### Deux réponses, une nuit agitée

★★★ ⏱ 12 min

Boutique en ligne

Voici deux échanges avec la route de connexion d'une boutique, et un extrait des journaux du serveur.

```http
POST /v1/login
{ "email": "paul@mail.fr", "password": "azerty" }

HTTP/1.1 401
{ "error": "Mot de passe incorrect pour ce compte" }

POST /v1/login
{ "email": "inconnu@mail.fr", "password": "azerty" }

HTTP/1.1 404
{ "error": "Aucun compte avec cet e-mail" }

# Journaux du serveur, cette nuit :
# 40 000 appels a /v1/login depuis la meme adresse, entre 2 h et 5 h
```

---

🤔 **Votre analyse**

- Que s'est-il passé cette nuit ? Donnez le nom de l'attaque.

Quelqu'un a fait beaucoup de tentatives de connexion. C'est une attaque par force brute.

- Il y a deux problèmes dans cette route. Le second est dans les messages d'erreur : lequel ?

Les messages ne doivent pas dire exactement ce qui ne va pas. Là, on sait si le compte existe ou si seulement le mot de passe est faux.

- Qu'est-ce qu'un attaquant apprend en comparant les deux réponses ?

Il apprend quels comptes existent. Ensuite, il peut seulement essayer les mots de passe sur les adresses qui existent.

- Proposez trois protections, et la réponse HTTP exacte que renvoie la route une fois protégée.

Il faut limiter les tentatives, par compte et aussi par adresse IP. Après plusieurs échecs, on peut ralentir les tentatives. Il faut surtout utiliser le même message pour tous les mauvais identifiants.

```http
HTTP/1.1 401 Unauthorized
Content-Type: application/json

{
  "error": "Identifiants incorrects"
}
```

Si la limite est dépassée, je renvoie `429 Too Many Requests` avec `Retry-After`.


CAS 3

### Qui es-tu ? Je te crois sur parole

★★★ ⏱ 12 min

Appli d'une salle de sport

Cette fonction est appelée au début de chaque route pour savoir qui fait la requête. Les jetons sont émis à la connexion et ne sont jamais renouvelés.

```javascript
function utilisateurCourant(req) {
  const token = req.headers.authorization.split(' ')[1];
  const contenu = JSON.parse(atob(token.split('.')[1]));
  return { id: contenu.sub, role: contenu.role };
}

// Un jeton emis par l'appli, une fois decode :
// { "sub": 318, "role": "membre" }
```

---

🤔 **Votre analyse**

- Que fait exactement cette fonction avec le jeton ? Que ne fait-elle pas ?

Elle prend la partie centrale du JWT, la décode en JSON et lit `sub` et `role`. Elle ne vérifie pas la signature du jeton. Elle ne vérifie pas non plus sa date d'expiration.

- Un membre veut devenir `coach`. Décrivez précisément ce qu'il fait, étape par étape.

Il récupère son jeton avec les outils du navigateur. Il décode la partie centrale pour lire le JSON. Il change `"role": "membre"` en `"role": "coach"`, puis envoie sa requête. Avec cette fonction, l'API prendrait ce nouveau rôle.

- Regardez le contenu du jeton : quelle information manque ? Quel est le risque si un jeton est volé ?

Il manque au moins la date d'expiration, l'émetteur, l'audience et un identifiant de jeton. Si un jeton est volé, il reste utilisable longtemps.

- Que doit faire la fonction à la place ? Décrivez les vérifications, dans l'ordre.

```javascript
function utilisateurCourant(req) {
  const token = extraireBearer(req);

  const contenu = verifierSignature(token, CLE_PUBLIQUE, {
    algorithms: ["RS256"],
    issuer: "miamzy",
    audience: "miamzy-api"
  });

  if (!contenu.exp || contenu.exp * 1000 < Date.now()) {
    throw new UnauthorizedError();
  }

  if (estRevoque(contenu.jti)) {
    throw new UnauthorizedError();
  }

  return db.users.findById(contenu.sub);
}
```

Il faut d'abord vérifier la signature, puis les informations importantes comme `exp`, `iss` et `aud`. Ensuite, vérifier que le jeton n'est pas révoqué. Enfin, charger l'utilisateur pour avoir ses droits actuels.


CAS 4

### Le partenaire nutrition

★★★ ⏱ 12 min

La même salle de sport, un an plus tard

La salle signe un partenariat avec NutriApp, une appli de suivi alimentaire. Pour aller vite, on lui donne une clé d'API. Seuls 300 adhérents sur 12 000 utilisent NutriApp.

```http
GET /v1/members/88/health-data
X-Api-Key: partner-nutriapp-7d1f

HTTP/1.1 200 OK
{ "memberId": 88, "weight": 71.5, "heartRate": 64, "injuries": ["genou"] }

GET /v1/members/89/health-data
X-Api-Key: partner-nutriapp-7d1f

HTTP/1.1 200 OK
{ "memberId": 89, ... }
```

---

🤔 **Votre analyse**

- À combien d'adhérents NutriApp a-t-elle accès ? À combien devrait-elle avoir accès ?

Elle peut actuellement accéder aux 12 000 adhérents. Elle devrait avoir accès uniquement aux 300 adhérents qui utilisent NutriApp et qui ont donné leur accord.

- Qui a donné son accord pour que ces données sortent ? Est-ce un problème au regard du RGPD ?

Personne pour chaque adhérent. Une clé globale donnée à l'application ne remplace pas le consentement individuel. C'est un problème RGPD, surtout avec des données de santé.

- NutriApp se fait pirater et sa clé fuit. Que faut-il faire, et quelles sont les conséquences pour les 300 utilisateurs ?

Il faut révoquer la clé tout de suite, créer une nouvelle clé et vérifier les journaux pour voir si les données ont été consultées. Les 300 utilisateurs devront peut-être autoriser de nouveau NutriApp.

- Décrivez le fonctionnement qu'il aurait fallu : qui clique où, et que reçoit NutriApp ?

L'utilisateur ouvre NutriApp, puis il est redirigé vers une page Miamzy du type « Cette application souhaite lire vos données de santé ». Il clique sur autoriser ou refuser. S'il autorise, NutriApp reçoit un jeton limité à cet utilisateur, à `health-data:read` et à une durée limitée.


CAS 5

### Le bouton invisible

★★★ ⏱ 12 min

Logiciel de gestion d'un magasin

Le bouton d'export n'apparaît que pour les administrateurs. L'équipe considère donc que la fonction est protégée.

```javascript
// Dans le front
{user.isAdmin && <button onClick={exporter}>Exporter tous les clients</button>}

// Dans l'API
app.get('/v1/admin/export-clients', verifierJeton, async (req, res) => {
  res.json(await db.clients.findAll());
});
```

---

🤔 **Votre analyse**

- Un vendeur connecté peut-il obtenir l'export ? Comment trouve-t-il l'adresse ?

Oui. Il peut retrouver l'adresse dans le code JavaScript, dans l'onglet réseau des outils du navigateur ou simplement en devinant la route.

- Où se trouve la règle de sécurité aujourd'hui ? Où devrait-elle être ?

Elle est seulement dans le front. Elle devrait être dans l'API. Le bouton peut être caché, mais ça ne protège pas la route.

- Quelle différence avec le cas 1 ? Les deux sont des problèmes d'autorisation, mais pas le même.

Dans le cas 1, l'utilisateur veut consulter une ressource qui appartient à quelqu'un d'autre. Dans le cas 5, il veut utiliser une fonctionnalité réservée à un autre rôle.

- Écrivez la correction, et la réponse HTTP reçue par le vendeur.

```javascript
app.get('/v1/admin/export-clients',
  verifierJeton,
  verifierRole('admin'),
  async (req, res) => {
    res.json(await db.clients.findAll());
  }
);
```

Le vendeur recevrait `403 Forbidden`, parce qu'il est connecté mais qu'il n'a pas le bon rôle. S'il n'est pas connecté, il reçoit `401 Unauthorized`.


CAS 6

### Le tarif qui n'existe pas

★★★ ⏱ 12 min

Billetterie de train

Dans l'appli, le voyageur choisit son tarif dans une liste déroulante. Le prix s'affiche, il valide.

```javascript
// Le formulaire propose une liste : tarif "plein", "jeune" ou "senior".
// Le prix est calcule et affiche par l'appli.

app.post('/v1/billets', verifierJeton, async (req, res) => {
  const billet = await db.billets.insert({ ...req.body, userId: req.user.id });
  res.status(201).json(billet);
});

// Une requete recue hier :
// { "trajet": 12, "tarif": "agent", "prix": 0, "valide": true }
```

---

🤔 **Votre analyse**

- Qu'est-ce que la requête reçue hier contient d'anormal ? Il y a trois choses.

Le tarif `agent` n'est pas dans la liste, le prix est à zéro et le champ `valide` est mis à `true`.

- Pourquoi la liste déroulante n'a-t-elle rien empêché ?

Parce que le front ne peut pas empêcher quelqu'un d'envoyer une requête HTTP directement. La liste est seulement pour faciliter l'utilisation.

- Quels champs le client a-t-il le droit d'envoyer ? Lesquels doivent être calculés par le serveur ?

Le client peut envoyer le trajet et le tarif. Le serveur doit vérifier que le tarif existe, calculer le prix, définir `valide` et prendre l'`userId` dans le jeton.

- Écrivez la correction, et la réponse HTTP pour un tarif inconnu.

```javascript
app.post('/v1/billets', verifierJeton, async (req, res) => {
  const tarif = await db.tarifs.findByName(req.body.tarif);

  if (!tarif) {
    return res.status(422).json({
      error: "Tarif inconnu"
    });
  }

  const prix = calculerPrix(req.body.trajet, tarif);

  const billet = await db.billets.insert({
    trajetId: req.body.trajet,
    tarifId: tarif.id,
    prix,
    valide: false,
    userId: req.user.id
  });

  res.status(201).json(billet);
});
```

Je renverrais `422 Unprocessable Entity` pour un tarif qui n'existe pas. Le prix ne doit pas venir du client.


CAS 7

### La recherche

★★★ ⏱ 12 min

Catalogue d'une bibliothèque

La barre de recherche du site appelle cette route. Elle n'est pas protégée : tout le monde peut chercher un livre.

```javascript
app.get('/v1/livres', async (req, res) => {
  const sql =
    "SELECT * FROM livres WHERE titre LIKE '%" + req.query.q + "%'";
  res.json(await db.query(sql));
});
```

---

🤔 **Votre analyse**

- Écrivez la requête SQL réellement envoyée à la base quand `q` vaut `harry`.

```sql
SELECT * FROM livres WHERE titre LIKE '%harry%'
```

- Écrivez-la quand `q` vaut `%' OR '1'='1`. Que renvoie la base ?

```sql
SELECT * FROM livres WHERE titre LIKE '%%' OR '1'='1%'
```

Cette requête peut renvoyer tous les livres.

- La même base contient une table `adherents`. Est-elle en danger ? Pourquoi ?

Oui. Si le compte utilisé par l'application peut lire cette table, l'attaquant peut essayer des requêtes avec `UNION` ou d'autres injections pour lire les adhérents.

- Écrivez la correction. Si l'équipe utilisait un ORM, serait-elle protégée d'office ?

```javascript
app.get('/v1/livres', async (req, res) => {
  const livres = await db.query(
    "SELECT * FROM livres WHERE titre LIKE $1",
    [`%${req.query.q}%`]
  );

  res.json(livres);
});
```

Avec un ORM, on est souvent protégé si on utilise les paramètres comme prévu. Si on utilise du SQL brut construit avec des chaînes, il faut encore faire attention.


CAS 8

### « C'est bon, je l'ai retirée »

★★★ ⏱ 12 min

Dépôt Git public d'une startup

Un développeur a poussé une clé par erreur, s'en est rendu compte, et l'a retirée dans le commit suivant. Le dépôt est public.

```bash
$ git log --oneline
a41c9e2 retire la cle du fichier de config
7be0d13 ajoute l'envoi d'e-mails
3c2f001 premier commit

$ git show 7be0d13:config.js
module.exports = {
  MAIL_API_KEY: "SG.x8Kq2vLm...",
  DB_PASSWORD: "admin123"
};
```

---

🤔 **Votre analyse**

- La clé est-elle encore accessible ? Comment ?

Oui. Git garde tous les commits. On peut faire `git show 7be0d13:config.js` ou récupérer un ancien commit.

- Il y a un second problème dans ce fichier, indépendant de Git. Lequel ?

Le mot de passe de la base est directement dans le code. En plus, `admin123` est facile à deviner.

- Quelle est la première chose à faire, avant même de toucher au dépôt ?

Il faut révoquer la clé et changer le mot de passe de la base. Avant de nettoyer Git, il faut déjà remplacer les secrets compromis.

- Comment l'équipe aurait-elle dû ranger ces deux valeurs ?

Dans des variables d'environnement ou dans un gestionnaire de secrets. Et il ne faut pas les mettre dans un fichier suivi par Git.


CAS 9

### Neuf lignes, combien de failles ?

★★★ ⏱ 25 min

Synthèse

Cette route permet à un utilisateur de modifier son profil. Elle fonctionne : les tests manuels passent. Trouvez au moins cinq failles de sécurité, et deux défauts vus au bloc 1.

```javascript
app.post('/api/updateUser', async (req, res) => {
  const moi = jwt.decode(req.headers.authorization);

  const champs = Object.entries(req.body.fields)
    .map(([nom, valeur]) => nom + "='" + valeur + "'").join(', ');
  await db.query("UPDATE users SET " + champs +
    " WHERE id=" + req.body.id);

  console.log('update par', moi, 'cle =', process.env.JWT_SECRET);
  res.json(await db.query(
    "SELECT * FROM users WHERE id=" + req.body.id
  ));
});
```

---

🤔 **Votre analyse**

- Listez chaque faille : la ligne concernée, la règle du cours, et ce qu'un attaquant peut faire.

Il y a au moins sept problèmes :

- Il n'y a pas de vérification du jeton, donc n'importe qui peut appeler la route.
- `jwt.decode` ne vérifie pas la signature du jeton. Un attaquant peut inventer ou modifier son identité.
- `req.body.id` permet de choisir un autre utilisateur.
- `req.body.fields` permet de modifier n'importe quel champ. On peut essayer de modifier `role`, `isAdmin` ou `passwordHash`.
- Les champs et les valeurs sont concaténés dans une requête SQL. Il y a une injection SQL.
- `JWT_SECRET` est écrit dans les logs. Le secret devient visible à toute personne qui peut lire les journaux.
- `SELECT *` renvoie toutes les colonnes de l'utilisateur. Certaines ne devraient jamais sortir de l'API.

Il y a aussi deux défauts vus au bloc 1 : la route utilise une action comme `/api/updateUser` au lieu d'une vraie ressource REST, et l'`id` vient du corps alors qu'il devrait venir du jeton ou être vérifié côté serveur.

- Laquelle est la plus grave, selon vous ? Justifiez.

Je pense que les problèmes les plus graves sont ensemble : pas de vraie authentification, pas d'autorisation sur l'utilisateur demandé, et injection SQL. Un attaquant peut modifier d'autres comptes et probablement devenir administrateur.

- Réécrivez la route, en pseudo-code ou dans votre langage.

```javascript
app.patch('/v1/users/:id', verifierJeton, async (req, res) => {
  if (req.user.id !== Number(req.params.id) &&
      req.user.role !== 'admin') {
    return res.status(403).json({ error: "Accès interdit" });
  }

  const champsAutorises =
    req.user.role === 'admin'
      ? ['name', 'email', 'role']
      : ['name', 'email'];

  const champs = Object.keys(req.body);
  if (champs.some(champ => !champsAutorises.includes(champ))) {
    return res.status(400).json({ error: "Champ invalide" });
  }

  await db.updateUtilisateurParametre(
    req.params.id,
    req.body,
    champsAutorises
  );

  res.status(200).json(
    await db.findUtilisateurPublic(req.params.id)
  );
});
```

- Quelles consignes auriez-vous données à une IA pour qu'elle ne produise pas ce code ?

Je lui aurais demandé de vérifier réellement le JWT avec sa signature et sa date d'expiration, de protéger la route côté serveur, de vérifier les droits sur l'utilisateur demandé, d'utiliser une liste blanche de champs, des requêtes paramétrées et une réponse limitée aux champs publics. Je lui aurais aussi interdit de mettre le secret dans les logs.
