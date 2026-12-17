<div class="hero-section">
  <h1><i class="fas fa-hexagon" style="margin-right: 0.5rem;"></i>Connexions</h1>
</div>
</div>

Les connexions sont des sources de données externes que vous utilisez au sein d'un espace de travail. Elles servent deux objectifs dans OpenHEXA :

1. Elles vous permettent de **stocker en toute sécurité les identifiants** pour les systèmes de données externes, afin de pouvoir les réutiliser dans les notebooks et les pipelines de données
2. Elles vous aident à **documenter** quelles sources de données vous utilisez au sein d'un espace de travail et comment vous les utilisez

![Connections](../assets/images/connections/connections.png)

!!! info "Permissions des connexions par rôle"
    - **Viewers** : Peuvent voir la liste des connexions mais ne peuvent pas les utiliser ou les gérer
    - **Editors** : Peuvent voir, utiliser les connexions dans les notebooks et les pipelines, mais ne peuvent pas créer ou supprimer des connexions
    - **Admins** : Peuvent voir, utiliser, créer, modifier et supprimer des connexions

Vous pouvez utiliser les connexions d'espace de travail dans les [notebooks OpenHEXA](notebooks.md) et les [pipelines de données OpenHEXA](pipelines.md).

OpenHEXA prend en charge les types de connexion suivants :

- PostgreSQL
- [DHIS2](https://dhis2.org/)
- [IASO](https://openiaso.com)
- S3 (Amazon Web Services)
- GCS (Google Cloud Platform)
- Personnalisé

## Utiliser les types de connexion intégrés

L'utilisation des types de connexion intégrés (PostgreSQL, DHIS2, S3 ou GCS) est simple. Vous devez simplement remplir le formulaire de création de connexion.

Ces types de connexion intégrés ont deux champs en commun :

- **Nom de connexion** : Le nom qu'OpenHEXA affiche sur l'écran des connexions. Vous pouvez choisir n'importe quel nom.
- **Description** : Optionnel. Utilisez-le pour documenter l'objectif de la source de données dans votre espace de travail.

Un identifiant unique est ajouté à la connexion en fonction du nom de la connexion.

## Utiliser des connexions personnalisées

Les connexions personnalisées sont utiles pour stocker des identifiants pour des systèmes qu'OpenHEXA ne prend pas en charge nativement.

Comme les connexions intégrées, les connexions personnalisées ont un nom et une description optionnelle. Vous pouvez ajouter autant de champs que vous le souhaitez à votre connexion personnalisée et les marquer comme secrets s'ils contiennent des informations sensibles (comme des mots de passe ou des jetons API).

## Appeler une API depuis une application web sans partager son secret

Une page web ne peut pas garder un secret : toute personne qui l'ouvre peut lire ce qu'elle charge. Pour une connexion personnalisée vers une API HTTP, OpenHEXA peut envoyer les requêtes à la place de votre application web et y ajouter lui-même le secret.

Activez d'abord le proxy sur la connexion, via l'[API GraphQL](sdk.md). Indiquez à OpenHEXA quels champs contiennent l'URL et le secret :

```graphql
mutation {
  updateConnection(input: {
    id: "<id de la connexion>"
    proxy: { urlField: "URL", secretField: "API_KEY", authScheme: BEARER }
  }) { success errors }
}
```

- `authScheme` vaut `BEARER`, `BASIC` (indiquez aussi `usernameField`) ou `HEADER` (indiquez aussi `headerName`, par exemple `X-API-Key`).
- Le champ de l'URL ne peut pas être secret, et celui du secret doit l'être.
- Ajoutez `readOnly: true` pour n'autoriser que les requêtes `GET` et `HEAD`.
- Indiquez `proxy: null` pour désactiver le proxy.

Ensuite, dans votre application web, demandez une URL et un jeton, et utilisez-les à la place de ceux de l'API :

```js
const query = `mutation {
  generateConnectionProxyToken(input: {
    workspaceSlug: "mon-espace", connectionSlug: "mon-api"
  }) { success errors url token expiresAt }
}`;
const response = await fetch("https://app.openhexa.org/graphql/", {
  method: "POST",
  credentials: "include",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ query }),
});
const { url, token } = (await response.json()).data.generateConnectionProxyToken;

await fetch(`${url}/items?page=1`, {
  headers: { Authorization: `Bearer ${token}` },
});
```

!!! warning "Qui peut l'utiliser"
    Seuls les éditeurs et les administrateurs peuvent obtenir un jeton, qui leur permet d'envoyer toute requête autorisée par le secret. Le jeton ne fonctionne que pour cet utilisateur et cette connexion, pendant 1 heure par défaut. Il cesse de fonctionner plus tôt si l'utilisateur perd son accès, si vous modifiez les champs ou les réglages du proxy de la connexion, si vous désactivez le proxy ou si vous le révoquez. Enregistrer à nouveau les mêmes valeurs, par exemple depuis un script qui synchronise la connexion, ne les arrête pas.

Lorsque le proxy répond `INVALID_TOKEN`, ou avant `expiresAt`, demandez un nouveau jeton de la même façon.

Pour révoquer les jetons d'une connexion, par exemple après une fuite, utilisez `revokeConnectionProxyTokens`. Ajoutez `userId` pour ne révoquer que ceux d'un utilisateur :

```graphql
mutation {
  revokeConnectionProxyTokens(input: {
    workspaceSlug: "mon-espace", connectionSlug: "mon-api"
  }) { success errors revokedCount }
}
```

Bon à savoir :

- Cette fonction s'adresse aux applications web hébergées sur un domaine que votre instance OpenHEXA autorise à appeler son API. Les applications web hébergées par OpenHEXA ne peuvent pas encore l'utiliser.
- L'URL doit commencer par `https://` et avoir une adresse publique. Les redirections ne sont pas suivies.
- Les cookies et la plupart des en-têtes ne sont pas transmis, dans les deux sens.
- Chaque utilisateur peut envoyer jusqu'à 600 requêtes par minute à une connexion par défaut. Au-delà, le proxy répond `429` avec un en-tête `Retry-After` indiquant le nombre de secondes à attendre.
- Lorsque le proxy refuse lui-même une requête, il répond par un objet JSON avec un code `error`, comme `INVALID_TOKEN`, `RATE_LIMITED` ou `UNREACHABLE`. Les erreurs de l'API sont transmises telles quelles.
