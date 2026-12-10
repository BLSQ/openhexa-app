# workspace_copier

Copy an OpenHEXA workspace and its resources from one server to another, or between two workspaces on the same server.

There are three ways to run a copy: the Django admin and the app ("Duplicate workspace") queue it as a background job, the CLI runs it directly.

## What is copied

| Resource    | Notes                                                                                                                                 |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Workspace   | Always copied. An existing target workspace keeps its own metadata.                                                                     |
| Files       | Files already on the target (same path and size) are skipped. Files over 5 GiB are reported as failed and have to be moved by hand.     |
| Database    | Only in a same-server copy. Between servers, see [Copying the database between servers](#copying-the-database-between-servers).         |
| Connections | Secrets included, unless turned off.                                                                                                    |
| Pipelines   | With their versions. Schedules are not copied: check the copied pipeline, then schedule it by hand.                                     |
| Datasets    | Only the datasets owned by the workspace. Only the latest version of each, unless all versions are asked for.                           |
| Web apps    | Static web apps only in a same-server copy. Superset web apps only in a same-server copy within one organization. Iframe web apps always. Subdomains, custom domains and favorites are not copied, so public URLs change. |

A **same-server copy** is a copy between two workspaces of the server the copy runs on: `--same-server` on the CLI, "This server" as both source and target in the admin.

Whatever is skipped or fails is listed in the summary at the end of the run.

## Tokens

Each side needs a ServiceAccount token (Django admin → Service accounts), this server included. The source token must be able to read the source workspace; the target token must be able to create a workspace in the target organization, or edit the existing target workspace.

## CLI: `copy_workspace`

```
# Within this server (no URLs), database and static web apps included
./manage.py copy_workspace --same-server \
	--source-workspace-slug my-workspace \
	--source-token 'source-service-account-token' \
	--target-organization org-uuid \
	--target-workspace-name "My Workspace (copy)" \ # optional, defaults to the source name
	--target-token 'target-service-account-token'

# Production to demo
./manage.py copy_workspace \
	--source-workspace-slug my-workspace \
	--source-url https://api.openhexa.org/graphql/ \
	--source-token 'my-prod-service-account-token' \
	--target-url https://api.demo.openhexa.org/graphql/ \
	--target-organization 002f2f74-7cdb-452c-8ef5-28cc27c04fbe \ # BLSQ org
	--target-token 'my-demo-service-account-token' \
	--all-dataset-versions # optional
```

`./manage.py copy_workspace --help` lists every option. Two are worth knowing:

- `--resources` limits the copy to some resources, e.g. `--resources database`.
- `--disable-ssl-verification` turns off TLS certificate verification for the whole run. Use it only for a server whose certificate is known to be expired or self-signed: tokens and data are then exposed to anyone able to intercept the connection.

### Re-running into an existing workspace

Each run creates a new target workspace by default. To finish an interrupted run, or to add resources later, pass the slug of the workspace to copy into. Everything that already exists there is skipped, so only the missing pieces are copied.

```
./manage.py copy_workspace \
	--source-workspace-slug my-workspace \
	--source-url https://api.openhexa.org/graphql/ \
	--source-token 'my-prod-service-account-token' \
	--target-url https://api.demo.openhexa.org/graphql/ \
	--target-token 'my-demo-service-account-token' \
	--target-workspace-slug my-workspace-ab12 # slug created by the first run
```

`--target-organization` and `--target-workspace-name` are not needed then.

## CLI: `copy_templates`

Pipeline templates belong to a server, not to a workspace, so they have their own command. It copies every template from one server to another and can be re-run: existing templates and versions are skipped.

```
# --source-url defaults to production
./manage.py copy_templates \
	--source-token 'my-prod-service-account-token' \
	--target-url https://api.demo.openhexa.org/graphql/ \
	--target-token 'my-demo-service-account-token' \
	--target-organization 002f2f74-7cdb-452c-8ef5-28cc27c04fbe # BLSQ org
```

`--target-organization` is where the "Template pipelines" workspace holding the copied templates is created when it doesn't exist yet. Official templates arrive as community templates: validate them again on the target.

## Django admin

Both views are for superusers only.

- **Copy workspace**: button on the workspaces list page. Submitting the form queues a run and opens its page (Workspace copier → Workspace copy runs), which shows the logs and summary as the run progresses.
- **Copy pipeline templates**: button on the pipeline templates list page.

A failed or interrupted run is not retried. To finish it, start a new copy into the workspace it created (the run's "Result workspace slug") with "Copy into an existing workspace".

## App: `duplicateWorkspace` mutation

Organization members duplicate a workspace from the organization's workspaces page. The `duplicateWorkspace` mutation (`schema/mutations.py`) calls `duplicate.check_can_duplicate` (the source is visible to the user, `workspaces.duplicate_workspace` allows it — they may create a workspace in the organization *and* edit the source, which organization admins and owners always may, with its connection secrets too — and the organization is under its workspace limit) and that the name is neither blank nor over 255 characters, then queues an async run through `queue.queue_duplicate_workspace`: always a same-server copy into the source's organization, optionally with other countries.

**One active copy per user.** The worker runs one copy at a time for the whole server, so a user queueing several would hold up everyone else's. A partial unique constraint (`workspace_copy_one_active_run_per_requester`) allows each user a single app-requested run that is `QUEUED` or `RUNNING`; a second request gets `COPY_ALREADY_RUNNING`. Being a database constraint, it also holds against two simultaneous requests. Admin copies are not limited.

**Acting as the requester.** There is no ServiceAccount token here: the run is flagged `acts_as_requester`. When the worker starts it, `issue_requester_token` (in `duplicate.py`) runs `check_can_duplicate` again — the requester's rights or the organization's plan may have changed while the run waited — and only then issues an OAuth access token for this run, with the `openhexa:workspace_copy` scope. Issuing it at start means time spent queued neither shortens its lifetime nor leaves a live token in the database. That scope is not in `OAUTH2_PROVIDER["SCOPES"]`, so no OAuth client can request it, and `oauth2_token_authentication_middleware` only accepts it on `/graphql/`. Because the copy acts as the user, the copy cannot reach anything they cannot, and they own every copied resource: the GraphQL-created ones naturally, and static web apps (written with the ORM) through `CopyOptions.created_by_id`. The token is deleted as soon as the run ends (including runs failed as interrupted); `WORKSPACE_COPY_TOKEN_EXPIRE_SECONDS` (default 24 hours) only bounds one whose cleanup never ran.

**Two-factor authentication.** The middleware sets `bypass_two_factor` on requests made with this token, like the workspace and web app tokens do: the copier cannot answer a 2FA challenge, and the user passed 2FA in the session that requested the copy.

**Errors.** A refusal at start (rights or limit changed) is shown with its plain reason. Any other unexpected failure is shown to the requester as a generic message: the exception may name internal hosts or queries, so its details only go to the server log. Admin runs keep the full error, since only superusers see them.

**What the token can do.** It authenticates as the full user on `/graphql/`: it is not limited to the operations the copier needs or to the source and target workspaces, and `django-oauth-toolkit` stores it unencrypted. Restricting it to the copier's operations would mean filtering every GraphQL field the copiers call, and keeping that list in sync with them; that is left for a follow-up. We accept that risk because the token never leaves the server, exists only while its run is running, and grants nothing the user does not already have.

**Following a run.** The dialog asks `activeWorkspaceCopyRun` when it opens, so a copy still going is shown again after closing the dialog or reloading the page. It polls `workspaceCopyRun(id)`, visible to its requester only, while it is open. `logs(offset)` returns only the text after `offset` plus the `nextOffset` to send next, read with `Substr`/`Length` in SQL so a large log is never loaded whole; the dialog keeps the last lines only.

## Copying the database between servers

Not automated: copy it by hand with both workspaces' database credentials, from a machine that can reach both database hosts and has a `pg_dump` at least as recent as the source server.

1. In each workspace, open **Database** and copy the connection URL.
2. Make sure the target database is empty, then run:

   ```
   pg_dump -Fc --no-owner --no-acl "$SOURCE_URL" \
     | pg_restore --no-owner --no-acl -d "$TARGET_URL"
   ```

`pg_restore` may report errors on the `postgis` / `postgis_topology` extensions (e.g. `must be owner of extension`). They are harmless; check that any other error is not a real one. With PostgreSQL 17+ clients, add `--exclude-extension='postgis*'` to `pg_dump` to avoid them.

## Setup and troubleshooting

- **Worker**: copies queued from the admin or the app are run by a dedicated worker. Locally: `docker compose --profile workspace_copy_worker up`.
- **Database copy refused because of open connections**: Postgres cannot copy a database someone is connected to. Close the connections (notebooks, pipelines, BI tools) and re-run into the same target workspace.
- **Database step skipped**: a target database that already holds data is never overwritten.
- **Static web apps fail with a message about `ALLOWED_DOMAINS`**: Forgejo refuses to clone from private addresses, itself included. Add the host of `GIT_SERVER_URL` to its allow-list:

  ```
  [migrations]
  ALLOWED_DOMAINS = <host of GIT_SERVER_URL>   # env: FORGEJO__migrations__ALLOWED_DOMAINS
  ```

- **Not enough disk space for large files**: each file passes through the temporary directory, which needs room for the largest one. Point `TMPDIR` to a bigger disk.

## Design decisions

The code is the reference for how the copier works. These are the choices that are easy to undo by accident:

- **Every server is reached over GraphQL, this one included.** The copy is written once and behaves the same from the CLI and the admin, which are both thin wrappers around `service.run_copy`.
- **A same-server copy is declared, never guessed.** A URL has several valid spellings for the same server, so comparing URLs would be unreliable. The run checks up front that both workspaces really are on this server.
- **The database and static web apps are same-server only** because they need direct access to the server's database and git server, which GraphQL does not give.
- **The database copy is built under a staging name and swapped in on success**, so a failed copy leaves the target untouched.
- **Files are streamed through a temporary file** instead of memory: buffering multi-GB files got the process killed.
- **The job queue is at-most-once.** The job is committed as claimed before the copy starts, which is what makes the logs visible while it runs; an at-least-once queue would hold one transaction for the whole copy. The price is no automatic retry.
- **Only one worker copies at a time**, enforced by a Postgres advisory lock. On startup a worker marks unfinished runs as failed, which is only correct once no other worker is still copying; in a rolling deploy the new worker waits for the old one to exit.
- **Tokens are stored encrypted on the run and erased when it ends**, whatever the outcome.
