# data_studio — SQL editor

This app owns the Data Studio product surface: saved queries (`models.SavedQuery`), the
query audit log (`models.QueryLog`), and the two ways a user runs SQL — the interactive
`Database.executeSQL` GraphQL field (`schema`, over `query_runner`) and the full-result
CSV download (`views.download_query_csv`).

Talking to a workspace database is *not* this app's job. Connections, introspection and
the execution primitives (`execute_database_query`, `stream_database_query`) live in
`hexa.databases`, which knows nothing about this app: the dependency runs one way,
`data_studio` → `databases`. What lands on which side follows from where `QueryLog` lives
— anything that has to write an audit entry belongs here, so `query_runner` (permission
check → execute → log) sits here while the psycopg2 plumbing it calls stays there. Two
consequences worth knowing:

- `executeSQL` is declared as `extend type Database` in this app's schema, even though
  `Database` itself is defined by `hexa.databases`.
- The permission both paths enforce is `databases.run_query` — whether a user may run SQL
  against a workspace database is a property of the database, not of the Data Studio.

Both paths go through `query_runner`, which is the only module that writes `QueryLog`:
`run_and_log_database_query` for the interactive path, `stream_and_log_database_query` for
the export, and `ensure_can_run_query` for the permission check they share (the export
calls it separately so it can refuse a request before reserving a concurrency slot).

The rest of this file is the design-decision home for the CSV export; the code carries
short "why" comments that point here.

## Public saved queries

A saved query's `visibility` has three values. `PRIVATE` and `WORKSPACE` decide which
members of the workspace see it; `PUBLIC` keeps everything `WORKSPACE` grants and adds a
permalink (`/queries/<slug>` on the frontend) that anyone can open, logged in or not, to see
the query's name and description, run it and export its result. The SQL, the author and the
workspace are not shown there: like a web app, the visitor gets the result, not the query.

- **Being public is the whole authorization.** `ensure_can_run_query` waives
  `databases.run_query` for a public query (and only for one): the SQL was vetted by whoever
  made it public, and the visitor supplies none of their own. The permission still applies to
  everything else, including a member running raw SQL.
- **Who shares publicly** (`permissions.share_saved_query`): the author, a workspace admin or an
  organization admin/owner — the rule shared by every public resource (HEXA-1848). The author
  must also be allowed to share publicly in the workspace at all (`share_saved_queries`:
  editor, admin or organization admin/owner): a viewer may save queries, but must not be able
  to hand what they read to anyone on the internet. The same
  people can take a public query back to `WORKSPACE`; making it `PRIVATE` stays the author's
  call alone, as for any other query.
- **Who changes a public query's SQL.** Since visitors run it on the strength of whoever made
  it public, `update_if_has_perm` also requires `share_saved_query` to change the `content`
  or `parameters` of a query that is public after the edit. Name and description stay open
  to anyone who may edit the query, and an author taking it out of public may change the
  SQL in the same edit.
- **What a visitor reads.** `filter_for_user` keeps public queries to their workspace, like
  any other query, and so does `savedQueryBySlug`. A visitor reads a public query through
  `publicSavedQuery`, whose `PublicSavedQuery` type has no field for the SQL, the author or
  the workspace, and runs it through `executeSavedQuery`, which adds the public queries of
  every workspace on top (`schema._saved_queries_reachable_by_permalink`), for anonymous
  users too. Listings and every other lookup stay within what membership grants. Service
  principals (web apps, pipeline runs, MCP) get neither: they stay confined to their
  workspaces until HEXA-1847 decides otherwise. A caller who runs a query only because it is
  public gets no `errorMessage` when the run fails, since PostgreSQL quotes the failing SQL in it.
- **The audit log tells a permalink run apart.** An interactive run is recorded with origin
  `PUBLIC` when the caller could not have queried the database on their own (a visitor, a
  member of another organization); a member opening the permalink keeps their usual origin. A
  permalink export keeps the `DATA_STUDIO_EXPORT` origin — it is still an uncapped run — and
  is told apart from an editor export by naming the query (`saved_query`), which the editor
  path never does. In both cases a visitor leaves `user` null.

The permalink export (`views.download_saved_query_csv`) is reachable without a session and
therefore CSRF-exempt: it changes nothing and serves only public queries, so a forged
cross-site POST could at most make a browser download public data.

Permalink exports draw from their own slot pool (`DATA_STUDIO_PUBLIC_EXPORT_MAX_CONCURRENCY`,
1 per worker by default), so visitors can crowd out each other but never the members'
exports. There is no other throttling of public runs beyond the bounds every query has
(statement timeout, row cap); abuse protection is tracked separately (HEXA-1849).

## Saved query history

A saved query's SQL is versioned in a git repository of its own holding a single
`query.sql`, the mechanism `hexa/git` describes. Only the SQL: renaming a query or
resharing it records nothing.

`content` stays the source of truth — running, exporting, listing a query and serving it to
a web app all read that column, never the git server. A version is committed inside the
same transaction as the row, so a git failure fails the save (`VERSIONING_UNAVAILABLE`)
rather than keeping a change with no history. Deleting is the exception: archiving happens
after the commit and cannot fail the deletion.

There is no published version; the current one runs, so no sha is stored.

### Deleting a query keeps its slug

Deletion is soft, and a deleted query's slug is never handed out again
That is what lets the repository be named `{workspace}-query-{slug}`
and nothing more — see `hexa/git`. The repository is archived, not deleted, so a query that
is ever restored comes back to a read-only history until it is unarchived.

Deleting the *author* of a private query deletes the query the same way, rather than
dropping the row: `saved_queries_on_author_deleted` sets `deleted_at` and nulls
`created_by`, in that order, because `data_studio_private_query_has_author` is a check
constraint and PostgreSQL cannot defer one. The SQL stays in the soft-deleted row — as
`QueryLog` and the git commits already keep it.

### Rolling versioning out over existing queries

`repository` is null until the repository exists, and migration 0010 leaves it null for
every existing query: a migration reaching the git server would fail a deploy wherever it
is not up yet. So the rollout is:

1. **Deploy.** Every pre-existing query has `repository` null; new ones get a repository at
   creation.
2. **`manage.py backfill_saved_query_repositories`** creates the missing ones, committing
   the SQL each query already has as its first version. `--dry-run` first reports what is
   missing, and what has drifted from the version on record. It is idempotent.
3. **Whatever step 2 misses heals itself.** The first edit that changes the SQL calls
   `initialize_repository` *before* applying the change, so the history still starts at the
   query's pre-edit SQL rather than at that edit.

Running the command is therefore an accelerator, not a prerequisite — which is what makes
this safe on self-hosted instances nobody can make run it.

The one branch this leaves in the code is `has_history` (`repository IS NULL`), read in two
places: `get_versions` returns an empty page, and `update_if_has_perm` provisions the
repository. It is not migration-era scaffolding to be removed later — it is also the honest
answer for a query whose repository the git server never accepted.

`content` deliberately stays the source of truth rather than becoming a cache the git server
backs: it is read to run a query, to export it, to list queries and to serve one to a web
app, so reading git first would put an HTTP round trip on all of those, and "fall back to
the database" would silently serve a stale query whenever the two disagree. Git is written
through on save and read only for history.

## Why the export streams (rather than buffers)

The full result is streamed batch by batch (`hexa.core.csv.async_streaming_csv_response`)
off a server-side named cursor, with **no row cap**, so bytes reach the browser as the
query produces them (no full-serialisation delay, no proxy idle-timeout) and peak memory
stays bounded to one `DOWNLOAD_QUERY_BATCH_SIZE` batch whatever the result size.

It is an **async** stream on purpose: under the ASGI worker a sync stream is silently
drained into memory in one go (`StreamingHttpResponse.__aiter__` falls back to
`sync_to_async(list)`), defeating the point — so the blocking psycopg2 fetches are pushed
off the event loop via `sync_to_async(thread_sensitive=False)`.

The query runs and its first batch is fetched **eagerly** (`stream_database_query`), so
the common failures — invalid SQL, permission error, empty statement — surface as a clean
HTTP 400 *before* any byte is sent.

## The streaming trade-off: silent truncation

Once the headers are sent the status is fixed at 200, so a failure *after* the first batch
(a mid-scan timeout, a dropped connection) can't become an error status — the download ends
truncated, opening cleanly but short its trailing rows. These are logged as a WARNING (row
count, workspace, user) in `_tracked_row_batches`.

It is unlikely by design: the eager first fetch turns front-loaded queries (sorts, hash
aggregates, large joins) into a clean 400, and `statement_timeout` bounds each `FETCH`, not
the whole scan, so a legitimately long export never trips it. The realistic causes are infra
events — the workspace DB connection dropping, or the worker killed mid-stream (deploy, OOM) —
which surface through other signals too. The stream is uncompressed (`SSEAwareGZipMiddleware`
skips async streams: Django 5.2 gzips them one member per chunk, undecodable by browsers;
revisit on Django 6.0), so there is no gzip layer or Content-Length to flag a short body
either. If it ever matters, the fix is to buffer the CSV to a temp spool first (real
Content-Length and error status, at the cost of latency and disk) — deliberately not done.

## Auditing the export

Every export writes a `QueryLog` entry — these are the runs with no row cap, so they are the
ones worth having on record. Two things work differently from the interactive path.

**The entry is written twice.** A streamed export only knows its outcome (row count, duration,
mid-stream failure) long after the response was accepted, and writing the entry that late
would lose the trail exactly when it matters most: a worker killed mid-download. So
`stream_and_log_database_query` writes it as soon as the query has run, at status `STREAMING`,
and `QueryExportAudit` updates it to `SUCCESS`/`ERROR` when the stream ends. An entry left at
`STREAMING` therefore means the end was never observed — a cancelled download, a dropped
connection, a dead worker. A failed *first* write fails the request closed (as the interactive
path does); a failed *final* update is only logged, since the bytes are already on the wire and
the run is already on record.

**The origin is server-set.** `DATA_STUDIO_EXPORT` is applied by the view rather than taken
from a client-supplied argument, and is deliberately absent from the `ExecuteSQLOrigin` GraphQL
enum (`schema` binds only the client-settable subset), so the value always means a real uncapped
export. Beware that `duration_ms` here covers the whole export — which the client paces by
consuming the stream — so it is not comparable to the interactive path's database time.

Requests refused before any SQL reaches the database are logged too: `DENIED` (no permission)
and `REJECTED` (multiple statements, or no free export slot — so a pool running out is visible
in the log). Requests with nothing to audit are not: an unknown workspace, an empty statement.

The frontend's other download path builds its CSV from rows an `executeSQL` already returned,
so it re-runs nothing and stays audited as that `DATA_STUDIO` query; only the uncapped re-run
appears as `DATA_STUDIO_EXPORT`.

## Bounding runaway work

A read-only DB connection is held open for the whole download. Three bounds keep that from
becoming a liability. The first two are set by `hexa.databases.utils.stream_database_query`,
the third by `views`:

- **`statement_timeout`** bounds a runaway per-batch scan.
- **`idle_in_transaction_session_timeout`** bounds a stalled client, so a vanished browser
  can't pin the transaction (and block VACUUM) forever.
- **`_EXPORT_SLOTS`** (a `BoundedSemaphore`, size `DATA_STUDIO_EXPORT_MAX_CONCURRENCY`) bounds
  concurrent exports per worker; excess callers get an immediate **429** rather than queueing.
  Permalink exports use `_PUBLIC_EXPORT_SLOTS` (`DATA_STUDIO_PUBLIC_EXPORT_MAX_CONCURRENCY`)
  instead, see "Public saved queries". It is per process, not a global cap (that is the per-role Postgres `CONNECTION LIMIT`).

## Resource lifecycle

The slot and connection outlive the view call — the response keeps consuming rows after the
view returns — so they are freed when the *stream* ends, via `async_streaming_csv_response`'s
`on_finish` (fires exactly once on completion, mid-stream error, and client disconnect alike).
The disconnect case is subtle: an async generator's `finally` runs only at GC time, so cleanup
hangs off Django's deterministic `response.close()` (`_CleanupStreamingHttpResponse`), with a
once-guard making the two routes to cleanup safe.

## The "download began" signal (cookie handshake)

A successful attachment goes straight to the browser's download manager without navigating the
hidden iframe the frontend posts into, so the page gets no `load` event to confirm the download
started. The backend signals it with a short-lived, JS-readable cookie whose **name** carries
the caller's token (`csvDownloadToken-<token>`), which the frontend polls for; a per-token name
keeps concurrent downloads from clobbering each other. It signals "began", not "completed" — a
mid-stream failure can't retract it.

These cross-tier constants (cookie prefix, POST field names) must agree with no shared code
path, so they live in a contract fixture (`tests/fixtures/download_contract.json`) asserted on
both sides — see `tests/test_views.py` and `DataStudioEditor/downloadQueryCsv.test.ts`.

## Known limitation

Duplicate column names in a result (`SELECT a.id, b.id …`) collapse under `RealDictCursor`, so
the CSV repeats one value. Pre-existing and not export-specific — the interactive path is
affected identically.
