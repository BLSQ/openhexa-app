"""Tripwire for new ways to reach a type whose fields do not check access.

Workspace, Organization and Webapp close their own fields (see `guard_type_fields`).
The types below still trust the resolver that returned them, so each field leading to
one of them is a place where access must be checked.
"""

from graphql import (
    get_named_type,
    is_interface_type,
    is_object_type,
    is_union_type,
)

from config.schema import schema
from hexa.core.test import TestCase

UNGUARDED_TYPES = {
    "Bucket",
    "Connection",
    "Database",
    "DatabaseTable",
    "Dataset",
    "DatasetLink",
    "DatasetVersion",
    "DatasetVersionFile",
    "OrganizationMembership",
    "Pipeline",
    "PipelineRun",
    "PipelineVersion",
    "SavedQuery",
    "WorkspaceMembership",
}

# Every field returning one of the types above, directly or through a page, a union or
# an interface. The list started as the edges of the schema when this test was written,
# not as an audit of each of them. Before adding a line, make sure the resolver only
# returns objects the caller may read: `filter_for_user`, a permission check, or a
# parent that was itself checked and belongs to the same workspace.
KNOWN_EDGES = set(
    """
    AddOrganizationMemberResult.membership
    ConvertExternalCollaboratorToMemberResult.membership
    CreateConnectionResult.connection
    CreateDatasetResult.dataset
    CreateDatasetResult.link
    CreateDatasetVersionFileResult.file
    CreateDatasetVersionResult.version
    CreatePipelineFromTemplateVersionResult.pipeline
    CreatePipelineResult.pipeline
    CreatePipelineResult.pipelineVersion
    CreateSavedQueryResult.savedQuery
    Database.table
    Database.tables
    DatabaseTablePage.items
    DatabaseTableResult.databaseTable
    Dataset.latestVersion
    Dataset.links
    Dataset.version
    Dataset.versions
    DatasetLink.dataset
    DatasetLinkPage.items
    DatasetPage.items
    DatasetResult.dataset
    DatasetVersion.dataset
    DatasetVersion.fileByName
    DatasetVersion.files
    DatasetVersionFilePage.items
    DatasetVersionPage.items
    ExternalCollaborator.workspaceMemberships
    GeneratePipelineWebhookUrlResult.pipeline
    InviteWorkspaceMemberResult.workspaceMembership
    LinkDatasetResult.link
    Organization.datasetLinks
    Organization.datasets
    Organization.members
    OrganizationMember.workspaceMemberships
    OrganizationMembership.workspaceMemberships
    OrganizationMembershipPage.items
    PinDatasetResult.link
    Pipeline.currentVersion
    Pipeline.runs
    Pipeline.scheduledPipelineVersion
    Pipeline.versions
    PipelineRecipient.pipeline
    PipelineResult.pipeline
    PipelineRun.datasetVersions
    PipelineRun.outputs
    PipelineRun.pipeline
    PipelineRun.version
    PipelineRunPage.items
    PipelineTemplate.sourcePipeline
    PipelineTemplateVersion.sourcePipelineVersion
    PipelineVersion.pipeline
    PipelineVersionPage.items
    PipelinesPage.items
    Query.connection
    Query.connectionBySlug
    Query.databaseTable
    Query.dataset
    Query.datasetLink
    Query.datasetLinkBySlug
    Query.datasetVersion
    Query.datasetVersionFile
    Query.datasets
    Query.pipeline
    Query.pipelineByCode
    Query.pipelineRun
    Query.pipelineVersion
    Query.pipelines
    Query.publicDataset
    Query.savedQuery
    Query.savedQueryBySlug
    RunPipelineResult.run
    SavedQueryPage.items
    UpdateConnectionResult.connection
    UpdateDatasetResult.dataset
    UpdateDatasetVersionResult.version
    UpdateOrganizationMemberResult.membership
    UpdatePipelineResult.pipeline
    UpdatePipelineVersionResult.pipelineVersion
    UpdateSavedQueryResult.savedQuery
    UpdateWorkspaceMemberResult.workspaceMembership
    UpgradePipelineVersionFromTemplateResult.pipelineVersion
    UploadPipelineResult.pipelineVersion
    Workspace.bucket
    Workspace.connections
    Workspace.currentMembership
    Workspace.database
    Workspace.datasets
    Workspace.members
    Workspace.savedQueries
    WorkspaceMembership.organizationMembership
    WorkspaceMembershipPage.items
    """.split()
)


def _carriers() -> set[str]:
    """The unguarded types plus the pages, unions and interfaces that hold them."""
    carriers = set(UNGUARDED_TYPES)
    for name, graphql_type in schema.type_map.items():
        if is_union_type(graphql_type):
            members = {member.name for member in graphql_type.types}
        elif is_interface_type(graphql_type):
            members = {
                implementation.name
                for implementation in schema.get_implementations(graphql_type).objects
            }
        elif is_object_type(graphql_type) and name.endswith("Page"):
            items = graphql_type.fields.get("items")
            members = {get_named_type(items.type).name} if items else set()
        else:
            continue
        if members & UNGUARDED_TYPES:
            carriers.add(name)
    # The implementations of an unguarded interface are as unguarded as it is.
    for name in UNGUARDED_TYPES:
        graphql_type = schema.type_map[name]
        if is_interface_type(graphql_type):
            carriers |= {
                implementation.name
                for implementation in schema.get_implementations(graphql_type).objects
            }
    return carriers


def schema_edges() -> set[str]:
    carriers = _carriers()
    return {
        f"{type_name}.{field_name}"
        for type_name, graphql_type in schema.type_map.items()
        if is_object_type(graphql_type) or is_interface_type(graphql_type)
        for field_name, field in graphql_type.fields.items()
        if get_named_type(field.type).name in carriers
    }


class SchemaEdgesTest(TestCase):
    def test_unguarded_types_exist(self):
        self.assertEqual(set(), UNGUARDED_TYPES - schema.type_map.keys())

    def test_no_new_edge_to_an_unguarded_type(self):
        new_edges = schema_edges() - KNOWN_EDGES
        self.assertEqual(
            set(),
            new_edges,
            "These fields return a type whose own fields do not check access. Make "
            "sure their resolver only returns what the caller may read, then add "
            "them to KNOWN_EDGES.",
        )

    def test_no_stale_known_edge(self):
        self.assertEqual(set(), KNOWN_EDGES - schema_edges())
