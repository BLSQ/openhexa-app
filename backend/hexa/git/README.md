# git — version history on a Forgejo server

This app is the one place that talks to the git server. `GitRepoMixin` gives a model a
repository of its own (create, protect, archive) and `GitClient` / `ForgejoClient` are the
API behind it; `views` proxies git-over-HTTP for the models that expose clone and push.

Repositories are how OpenHEXA versions the things users author, one per artifact.
`webapps.GitWebapp` (a file tree) and `data_studio.SavedQuery` (a single `query.sql`) use
it today. What it buys: an append-only store no bad migration can rewrite, authorship and
commit messages for free, growth kept out of the primary database, and history inspectable
outside the app. The rest of this file is what it costs — and every cost here applies to
any model that joins.

## A commit cannot join a database transaction

There is no two-phase commit between Postgres and the git server, so a write touching both
can only choose which to trust. Both models commit to git first and write the row second,
inside `transaction.atomic()`, so a git failure aborts the change and leaves nothing
behind. Saving therefore fails while the git server is down — deliberately: the
alternative is a change kept with a hole in its history, indistinguishable afterwards from
a change nobody made.

It follows that the database must stay the source of truth for anything on a hot path. A
saved query's SQL is read to run, export and list it, so it lives in the column and git is
written through on save; only history is read back. A model reading its content from git
per request would make the git server a dependency of every page showing it.

`GitWebapp` keeps the sha it published (`published_commit`), because which version is
served is a decision the app makes. A saved query has no such decision — the current
version runs — so it stores no sha: history is read from the git server, and nothing has
to be kept in step with it.

## A model can exist before its repository does

Creating a repository is an HTTP call that can fail, and a migration introducing
versioning cannot make it at all — the git server may not be up wherever the deploy lands.
So a row can exist with no repository, and `repository` is null for exactly as long as
that is true: `has_history` tests it, and the name is assigned only where the repository
is really created. Models created with their repository (`GitWebapp`) keep the mixin's
non-null column and inherit `has_history` returning True.

## A repository is named by slugs, and by nothing else

Both models name a repository after the row's slug and its workspace's
(`{workspace}-webapp-{slug}`, `{workspace}-query-{slug}`), and nothing is mixed in — no
primary key, no counter. The name is therefore something whoever holds the two slugs can
work out, in either direction: from a query in the UI to its history, and from a repository
in the list back to the query it versions. That is worth more than it looks, and it is a
one-way door — repositories cannot be renamed once clients hold their URLs.

What it costs is that **a slug can never be handed to a second row**. Otherwise the new row
lands on the repository the old one left behind, which `create_repo` reports as "already
exists, reusing it" before committing the two histories into one — and where the
predecessor was someone's private query, its SQL becomes readable through the new query's
history. So both models delete softly and generate slugs against `all_objects`: the
deleted row stays, holding its slug. `SavedQuery` goes one step further than `GitWebapp`
and keeps its slug unique *unconditionally* (`unique_saved_query_slug`), so the database
refuses a reuse rather than trusting the generator to have checked.

The one path that still releases a slug is a workspace deletion, which cascades in the
database and reaches no model method. It bites only if that workspace's slug is reused by a
later workspace *and* a same-named row is created in it; both models have it.

Names still have to fit: Forgejo rejects anything over 100 characters. `naming.build_repo_name`
leaves a name that fits untouched — the case that matters, and the common one — and cuts
only an overlong one, replacing what it cut with a digest of the whole name so that two
names cut at the same point cannot collide.

## Commit metadata outlives the account

A commit carries its author's name and email in immutable object metadata. Deleting a user
account removes their rows but cannot rewrite the commits they made, and archiving a
repository does not either. Worth knowing wherever a deletion policy is written
(`data_studio.saved_queries_on_author_deleted`) and wherever account deletion is described
to a user: it removes what the app stores, not what git recorded.

## Nothing reaps an unarchived repository

Each model archives its repository in `delete_if_has_perm`, so history survives an
ordinary deletion. Saved queries archive on `transaction.on_commit` rather than inline,
because archiving is irreversible: inside the transaction, a commit failing afterwards
would leave a read-only repository on a query that still exists, which no later save could
recover from. The price is that archiving is best-effort — a failure is logged and leaves
the repository behind, the query being gone by then.

Two paths leak that way: that logged failure, and a cascading workspace deletion, which
never reaches `delete_if_has_perm` at all. (An author deletion does not: it soft-deletes
the private queries it takes, leaving their repositories live rather than orphaned.)
**Nothing collects them.** The
only backstop is organization deletion, which archives every repository in the org
(`user_management.Organization._archive_git_org`). At current volumes this is accepted
rather than solved; the fix is a sweep command diffing `list_org_repositories` against live
rows, not a `post_delete` signal doing HTTP inside a cascade.

## Authenticate with a token, not the password

Forgejo hashes the password on every basic-auth request: ~0.4 s per API call on a small
instance, against a few ms with an access token. Without `GIT_SERVER_ADMIN_TOKEN` the
client falls back to the admin password, which works but makes every git call, and every
static webapp file served, that much slower. Forgejo generates token values itself, so
create one once per environment, from the Forgejo container (which logs this command at
startup while the token is missing):

```bash
su-exec git forgejo admin user generate-access-token --raw \
    --username "$GIT_SERVER_ADMIN_USERNAME" --token-name openhexa-app \
    --scopes write:admin,write:organization,write:repository,write:user
```

## Read on behalf of users with a read-only token

Reads made on behalf of users (web app files, trees, commits and diffs, saved query
versions, static file serving) go through `get_forgejo_client(read_only=True)`, which
authenticates with `GIT_SERVER_READ_TOKEN`. That token only has the `read:repository`
scope, so if a user ever steers one of these requests again, it cannot reach the admin
API or write anything. Provisioning and writes keep the admin client.

The scope limits what kind of endpoint the token reaches, not which repositories: it still
reads every repository on the server. Until the token is set, reads fall back to the admin
client. Create it once per environment, from the Forgejo container (which logs this
command at startup while the token is missing):

```bash
su-exec git forgejo admin user generate-access-token --raw \
    --username "$GIT_SERVER_ADMIN_USERNAME" --token-name openhexa-app-read \
    --scopes read:repository
```
