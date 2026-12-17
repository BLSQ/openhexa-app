<div class="hero-section">
  <h1><i class="fas fa-hexagon" style="margin-right: 0.5rem;"></i>Connections</h1>
</div>
</div>

Connections are external data sources that you use within a workspace. They serve two purposes in OpenHEXA:

1. They let you safely **store credentials** for external data systems, so you can reuse them in notebooks and data pipelines
2. They help you **document** which data sources you use within a workspace and how you use them

![Connections](../assets/images/connections/connections.png)

!!! info "Connection permissions by role"
    - **Viewers**: Can view the list of connections but cannot use or manage them
    - **Editors**: Can view, use connections in notebooks and pipelines, but cannot create or delete connections
    - **Admins**: Can view, use, create, edit, and delete connections

You can use workspace connections in [OpenHEXA notebooks](notebooks.md) and [OpenHEXA data pipelines](pipelines.md).

OpenHEXA supports the following connection types:

- PostgreSQL
- [DHIS2](https://dhis2.org/)
- [IASO](https://openiaso.com)
- S3 (Amazon Web Services)
- GCS (Google Cloud Platform)
- Custom

## Use built-in connection types

Using the built-in connection types (PostgreSQL, DHIS2, S3, or GCS) is straightforward. You just need to fill out the connection creation form.

These built-in connection types have two fields in common:

- **Connection name**: The name OpenHEXA displays on the connections screen. You can choose any name you want.
- **Description**: Optional. Use this to document the purpose of the data source within your workspace.

A unique identifier is added to the connection based on the connection's name.

## Use custom connections

Custom connections are useful for storing credentials for systems that OpenHEXA doesn't support natively.

Like built-in connections, custom connections have a name and an optional description. You can add any number of fields to your custom connection and flag them as secret if they contain sensitive information (like passwords or API tokens).

## Call an API from a web app without sharing its secret

A web page cannot keep a secret: anyone who opens it can read what it loads. For a custom connection to an HTTP API, OpenHEXA can send the requests for your web app and add the secret itself.

First, turn the proxy on for the connection, through the [GraphQL API](sdk.md). Tell OpenHEXA which fields hold the URL and the secret:

```graphql
mutation {
  updateConnection(input: {
    id: "<connection id>"
    proxy: { urlField: "URL", secretField: "API_KEY", authScheme: BEARER }
  }) { success errors }
}
```

- `authScheme` is `BEARER`, `BASIC` (also set `usernameField`) or `HEADER` (also set `headerName`, for example `X-API-Key`).
- The URL field cannot be secret, and the secret field must be.
- Add `readOnly: true` to only allow `GET` and `HEAD` requests.
- Set `proxy: null` to turn the proxy off.

Then, in your web app, ask for a URL and a token, and use them in place of those of the API:

```js
const query = `mutation {
  generateConnectionProxyToken(input: {
    workspaceSlug: "my-workspace", connectionSlug: "my-api"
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

!!! warning "Who can use it"
    Only editors and admins can get a token, and it lets them send any request that the secret allows. The token works for that user and connection only, for 1 hour by default. It stops working earlier when the user loses access, when you change the fields or the proxy settings of the connection, when you turn the proxy off, or when you revoke it. Saving the same values again, for example from a script that syncs the connection, keeps them working.

When the proxy answers `INVALID_TOKEN`, or before `expiresAt`, ask for a new token the same way.

To revoke the tokens of a connection, for example after a leak, ask with `revokeConnectionProxyTokens`. Add `userId` to only revoke those of one user:

```graphql
mutation {
  revokeConnectionProxyTokens(input: {
    workspaceSlug: "my-workspace", connectionSlug: "my-api"
  }) { success errors revokedCount }
}
```

Good to know:

- This is for web apps hosted on a domain that your OpenHEXA instance allows to call its API. Web apps hosted by OpenHEXA cannot use it yet.
- The URL must start with `https://` and have a public address. Redirects are not followed.
- Cookies and most headers are not passed on, in either direction.
- Each user can send up to 600 requests per minute to a connection by default. Beyond that, the proxy answers `429` with a `Retry-After` header giving the seconds to wait.
- When the proxy itself refuses a request, it answers with a JSON object with an `error` code, such as `INVALID_TOKEN`, `RATE_LIMITED` or `UNREACHABLE`. Errors of the API are passed on unchanged.
