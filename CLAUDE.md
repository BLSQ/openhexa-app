# CLAUDE.md

## Important: Coding Guidelines

Follow these guidelines when writing code:

-   **Comments**: Only add comments when explaining _why_ something is done a certain way, not _what_ it does. Avoid redundant comments that merely restate self-evident code.
-   **Imports**: Place imports at the top of the file. Do not use inline/dynamic imports inside functions or methods unless strictly necessary (e.g., to break a circular import or to defer an optional/expensive dependency).
-   **Django admin**: Put administrator-specific rules in `admin.py` (such as custom forms, `readonly_fields`, or permission methods) rather than placing guards or validation on models whose sole purpose is restricting the admin interface.
-   **Docstrings**: Keep docstrings concise and helpful. Explain the purpose of a function or class, and document non-obvious rules, assumptions, or exceptions.
-   **Documentation**: The docs are maintained in English (`docs/en/`) and French (`docs/fr/`). Any change to a page in one language must be applied to its counterpart in the other in the same change — never update only one side.

### Writing comments

Write comments to help other developers understand the context behind non-obvious code. If someone working on the codebase might wonder why something was written a specific way, or might accidentally break it during a refactor, a brief comment is helpful.

Leave these uncommented:

-   Self-explanatory code, fields, or arguments (e.g., standard model fields or query options).
-   Standard framework or library options doing their normal job (e.g., `encoder=DjangoJSONEncoder`).
-   GraphQL schema definitions where the name already makes the meaning clear (e.g., error codes like `PERMISSION_DENIED` or `INVALID_PARAMETERS`).
-   Broad architecture or product design discussions; link to the relevant ticket or documentation instead.

Aim to keep comments concise and focused.

### Writing docstrings

State clearly what the code does. Add the _why_ or practical usage details when they are not obvious from the signature.

-   **Functions and methods**: A single clear line is often enough. For more complex logic, add a brief description of key arguments, return values, or edge cases that callers need to know about.
-   **Modules**: Provide a high-level summary of the module's role, its main entry points, and an overview of data flow or security boundaries where helpful.

Avoid unnecessary filler:

-   Do not repeat information already apparent from parameter names and types.
-   Avoid redundant descriptions of what the code deliberately does not do unless it directly prevents common pitfalls.

## Common Development Commands

### Backend (Django)

-   **Run backend server**: `docker compose up` (with `docker network create openhexa` first)
-   **Run tests**: `docker compose run app test --settings=config.settings.test`
-   **Run specific test**: `docker compose run app test hexa.core.tests.CoreTest.test_ready_200 --settings=config.settings.test`
-   **Exclude external tests**: `docker compose run app test --exclude-tag=external --settings=config.settings.test`
-   **Run tests faster** (throwaway in-memory DB in its own compose project, ~30% quicker, never touches the dev `db`): `make tb`, or `make tb ARGS="hexa.core.tests"` for a subset. `make tbclean` removes the test database afterwards.
-   **Makefile**: `make` lists every target (backend targets end in `b`, frontend targets in `f`, end-to-end targets in `e2e`).
-   **Run migrations**: `docker compose run app migrate`
-   **Create fixtures**: `docker compose run app fixtures`
-   **Lint code**: `pre-commit run --all` (uses ruff for Python)
-   **Add a Python dependency**: edit `requirements.in` only — never edit `requirements.txt` directly, it is generated. After editing `requirements.in`, run `pip-compile --no-emit-index-url requirements.in` to regenerate it.
-   **Extract translations**: `docker compose run app manage makemessages -l fr`
-   **Compile translations**: `docker compose run app manage compilemessages`

### Frontend (Next.js)

-   **Install dependencies**: `npm install` (from `/frontend` directory)
-   **Development server**: `npm run dev`
-   **Build production**: `npm run build`
-   **Run tests**: `npm run test` (Jest with watch mode)
-   **Lint code**: `npm run lint`
-   **Format code**: `npm run format`
-   **Generate GraphQL types**: `npm run codegen`
-   **Extract i18n strings**: `npm run i18n:extract`
-   **Validate translations**: `npm run i18n:validate`

### Docker Compose Profiles

-   **Backend only**: `docker compose up`
-   **With frontend**: `docker compose --profile frontend up`
-   **With pipelines**: `docker compose --profile pipelines up`
-   **With dataset worker**: `docker compose --profile dataset_worker up`

## Architecture Overview

### Backend (Django) Architecture

OpenHEXA uses a **modular Django architecture** with the following key components:

**Core Apps:**

-   `core/` - Base models, GraphQL infrastructure, search functionality
-   `user_management/` - Authentication, organizations, teams
-   `workspaces/` - Collaborative environments with role-based access
-   `pipelines/` - Data pipeline execution and scheduling
-   `datasets/` - Dataset management with versioning
-   `files/` - Multi-backend file storage (GCP, filesystem)
-   `catalog/` - Search and discovery system

**Connector Plugins:**

-   Plugin architecture for external integrations (DHIS2, S3, PostgreSQL, etc.)
-   Each connector follows `ConnectorAppConfig` pattern

**Key Patterns:**

-   **Permission-first**: All queries filtered by user permissions using `filter_for_user()` methods
-   **Workspace-centric**: All data assets belong to workspaces
-   **Soft delete**: Most models support soft deletion
-   **Full-text search**: PostgreSQL with trigram similarity and GIN indexes
-   **GraphQL API**: Uses Ariadne with modular schema definitions

**Authentication Model:**

-   Custom User model with email as username
-   Multi-level permissions: Organization → Workspace → Resource
-   Roles: OWNER, ADMIN, EDITOR, MEMBER, VIEWER
-   Pipeline run authentication for automated access

### Frontend (Next.js) Architecture

The frontend uses **domain-driven architecture** with TypeScript:

**Structure:**

-   `core/` - Shared components, hooks, layouts
-   Domain modules: `datasets/`, `pipelines/`, `workspaces/`, etc.
-   Each domain has: `features/`, `graphql/`, `helpers/`, `hooks/`, `layouts/`

**Key Technologies:**

-   **Apollo Client** for GraphQL with sophisticated caching
-   **GraphQL Code Generator** for type-safe operations
-   **Server-side rendering** with Next.js
-   **Tailwind CSS** for styling
-   **React Context** for cross-cutting state
-   **Jest** for testing

**State Management:**

-   Apollo Client cache as primary state store
-   React Context for global state (user auth, layout)
-   Local hooks for component state

## Development Workflow

### Setting Up Environment

1. Copy `.env.dist` to `.env` and configure environment variables
2. Create Docker network: `docker network create openhexa`
3. Build and start services: `docker compose build && docker compose up`
4. Load fixtures: `docker compose run app fixtures`
5. Access at http://localhost:8000 (backend) and http://localhost:3000 (frontend)
6. Default login: `root@openhexa.org` / `root`

### Code Quality Tooling

-   **Python**: Uses `ruff` for linting, formatting, and import sorting (targets Python 3.13)
-   **JavaScript/TypeScript**: Uses `eslint` and `prettier` via Next.js
-   **Pre-commit hooks**: Automatically lint code before commits
-   **Tests**: Comprehensive test suites for both backend and frontend

### GraphQL Development

-   Backend GraphQL schemas in `{app}/graphql/schema.graphql`
-   Frontend queries in `{domain}/graphql/*.graphql`, these are picked up by codegen to auto-generate Typescripts typed queries
-   Schema combines all Django app schemas into unified API
-   **Login by default**: every field of `Query` and `Mutation` requires a logged-in user (`guard_root_fields` in `backend/hexa/user_management/schema/directives.py`). A user who has set up two-factor authentication, or must (like superusers), must also have entered their code. To open a field to anonymous callers, mark it `@public` and add it to `OpenRootFieldsTest` (`hexa/user_management/tests/test_directives.py`); its resolver must then decide what an anonymous caller gets.
-   **Web app scopes**: web apps reach GraphQL through a proxy that only allows the fields listed in `SCOPE_GRANTS` (`backend/hexa/webapps/scopes.py`). If web apps need a new field, add it there and cover it with a test that goes through the proxy (see `hexa/webapps/tests/test_graphql_proxy.py`).
-   Use fragments to reuse parts of a query.

Example fragment in `frontend/src/core/features/User/User.tsx`:

```ts
User.fragments = {
    user: gql`
        fragment User_user on User {
            id
            email
            displayName
            ...UserAvatar_user
        }
        ${UserAvatar.fragments.user}
    `,
};
```

### Database & Models

-   **PostgreSQL** with full-text search capabilities
-   **Base model pattern**: All models inherit from `Base` (UUID, timestamps)
-   **Permission filtering**: Always use `filter_for_user()` methods
-   **Migrations**: Standard Django migrations workflow
-   **Soft delete**: Use `objects` manager for active, `all_objects` for all records

### File Structure Conventions

-   **Backend**: Follow Django app structure with `models.py`, `schema.py`, `permissions.py`
-   **Frontend**: Domain-driven with consistent `features/`, `graphql/`, `hooks/` structure
-   **Tests**: Co-located with source code in `tests/` directories
-   **GraphQL**: Keep `.graphql` files next to their generated `.generated.tsx` counterparts

### Pipeline Development

-   Use OpenHEXA SDK for pipeline development
-   Configure SDK: `openhexa config set_url http://localhost:8000`
-   Pipelines support versioning, scheduling, and parameter passing
-   Container resources and timeouts configurable per pipeline

### Internationalization

-   **Backend**: Django i18n with message extraction and compilation
-   **Frontend**: i18next with automated extraction and DeepL translation
-   Supported languages: English (default), French
-   Translation files in `hexa/locale/` (backend) and `frontend/public/locales/` (frontend)
