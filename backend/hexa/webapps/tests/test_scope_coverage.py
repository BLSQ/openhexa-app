from django.test import SimpleTestCase
from graphql import (
    GraphQLInterfaceType,
    GraphQLObjectType,
    GraphQLUnionType,
    get_named_type,
)

from config.schema import schema
from hexa.user_management.schema.directives import get_root_field_access
from hexa.webapps.models import Webapp
from hexa.webapps.scopes import SCOPE_GRANTS, WebappScopePolicy, _merge

# Fields deliberately kept out of every scope, on types a web app can reach. This
# list is never read at runtime (anything outside SCOPE_GRANTS is refused anyway):
# it lets the test below tell a refused field from one nobody has looked at yet.
NEVER_GRANTED = {
    # Edges back up to a workspace or the organization lead out of the web app's
    # workspace, to connections, credentials and other workspaces' data.
    "Dataset": {
        "workspace",
        # Read by the public dataset page; whether web apps get any part in public
        # resources is HEXA-1847's call.
        "workspaceName",
        "organizationName",
    },
    "DatasetLink": {"workspace"},
    "WorkspaceMembership": {"workspace", "organizationMembership", "user"},
    "Organization": {
        "workspaces",
        "datasets",
        "datasetLinks",
        "members",
        "externalCollaborators",
        "invitations",
        "pendingWorkspaceInvitations",
        "permissions",
        "workspaceTags",
        "pipelineTags",
        "pipelineTemplateTags",
        "usage",
        "subscription",
        "aiSettings",
        "aiBudgetLimitReached",
        "contactInfo",
    },
    # Secrets, people and resources with no scope of their own.
    "Workspace": {
        "connections",
        "configuration",
        "database",
        "dockerImage",
        "members",
        "invitations",
        "savedQueries",
        "shortcuts",
        "assistantConversations",
        "pipelineTemplateTags",
        # Web apps fetch public files by URL, they never need the setting itself.
        "publicFiles",
        # Only the duplicate dialog needs it, and no scope grants duplicateWorkspace.
        "databaseInUse",
        # Like the organization's aiSettings, AI settings web apps have no use for.
        "aiEnabled",
        "aiAvailable",
    },
    "Pipeline": {
        "workspace",
        "webhookUrl",
        "recipients",
        "assistantConversations",
        "template",
        "sourceTemplate",
        "newTemplateVersions",
    },
    # Pipeline source code.
    "PipelineVersion": {"zipfile", "files", "dag", "templateVersion"},
    # Profiles name the pipeline's files, functions and lines.
    "PipelineRun": {"profile"},
    # Table content is only readable through DATABASE_READ's saved queries.
    "DatabaseTable": {"rows", "sample"},
    "DatasetVersionFile": {"uri"},
    "User": {"lastLogin", "dateJoined", "analyticsEnabled"},
    "Me": {"hasTwoFactorEnabled", "twoFactorPending"},
    # Whether web apps get any part in public resources is HEXA-1847's call.
    # No scope grants duplicateWorkspace, so a web app must not be told it may.
    "WorkspacePermissions": {
        "shareSavedQuery",
        "managePublicFiles",
        "duplicate",
        "manageAi",
    },
}


def _object_types(graphql_type) -> list[GraphQLObjectType]:
    if isinstance(graphql_type, GraphQLUnionType):
        return list(graphql_type.types)
    if isinstance(graphql_type, GraphQLInterfaceType):
        return list(schema.get_implementations(graphql_type).objects)
    if isinstance(graphql_type, GraphQLObjectType):
        return [graphql_type]
    return []


class ScopeCoverageTest(SimpleTestCase):
    allowed = _merge(*(grant.fields for grant in SCOPE_GRANTS.values()))

    def _reachable_types(self) -> set[str]:
        seen, stack = set(), [schema.query_type, schema.mutation_type]
        while stack:
            graphql_type = stack.pop()
            if graphql_type.name in seen:
                continue
            seen.add(graphql_type.name)
            for field_name in self.allowed.get(graphql_type.name, ()):
                field_type = get_named_type(graphql_type.fields[field_name].type)
                stack.extend(_object_types(field_type))
        return seen - {schema.query_type.name, schema.mutation_type.name}

    def test_every_reachable_field_is_classified(self):
        unclassified = {
            f"{type_name}.{field_name}"
            for type_name in self._reachable_types()
            for field_name in schema.get_type(type_name).fields
            if field_name not in self.allowed.get(type_name, ())
            and field_name not in NEVER_GRANTED.get(type_name, ())
        }
        self.assertEqual(
            unclassified,
            set(),
            "Web apps can reach these fields but they are neither granted in "
            "SCOPE_GRANTS nor listed in NEVER_GRANTED: decide which side they go on.",
        )

    def test_never_granted_fields_are_not_granted(self):
        overlap = {
            f"{type_name}.{field_name}"
            for type_name, fields in NEVER_GRANTED.items()
            for field_name in fields & self.allowed.get(type_name, set())
        }
        self.assertEqual(overlap, set())


# Root fields granted to public web apps that still require login, so visitors are
# refused by the guard. Any other login-only field must go in _REFUSED_TO_PUBLIC_WEBAPPS.
LOGIN_ONLY_FOR_PUBLIC_WEBAPPS = {
    # Until pipelines can be made public (docs: "cannot be made public yet").
    "Query.pipelines",
    "Query.pipeline",
    "Query.pipelineByCode",
    "Query.pipelineVersion",
    "Query.pipelineRun",
    "Query.pipelineParameterChoices",
    "Mutation.runPipeline",
    "Mutation.stopPipeline",
    # Public web apps only read the `public/` folder, through prepareObjectDownload.
    "Query.getFileByPath",
    "Query.readFileContent",
}


class PublicWebappRootFieldsTest(SimpleTestCase):
    def test_public_webapps_are_only_allowed_root_fields_open_to_visitors(self):
        """A login-only root field must be refused at the proxy, by
        `_REFUSED_TO_PUBLIC_WEBAPPS`: the guard's error would void the whole response.
        """
        policy = WebappScopePolicy(Webapp(is_public=True))
        closed = {
            f"{root.name}.{name}"
            for root in (schema.query_type, schema.mutation_type)
            for name, field in root.fields.items()
            if policy.allows(root.name, name)
            and not (access := get_root_field_access(field)).public
            and not access.allow_public_webapp
        }
        self.assertEqual(LOGIN_ONLY_FOR_PUBLIC_WEBAPPS, closed)
