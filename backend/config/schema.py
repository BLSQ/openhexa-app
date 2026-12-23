import base64
import pathlib
from uuid import UUID

from ariadne import (
    ScalarType,
    convert_camel_case_to_snake,
    load_schema_from_path,
    make_executable_schema,
)
from django.contrib.contenttypes.models import ContentType

from hexa.assistant.schema import assistant_bindables, assistant_type_defs
from hexa.core.schema import config_bindables, config_type_defs
from hexa.countries.schema import countries_bindables, countries_type_defs
from hexa.data_studio.schema import data_studio_bindables, data_studio_type_defs
from hexa.databases.schema import databases_bindables, databases_types_def
from hexa.datasets.schema import datasets_bindables, datasets_type_defs
from hexa.files.schema import files_bindables, files_type_def
from hexa.mcp.schema import mcp_bindables, mcp_type_defs
from hexa.metadata.schema import metadata_bindables, metadata_type_def
from hexa.notebooks.schema import notebooks_bindables, notebooks_type_defs
from hexa.pipeline_templates.schema import (
    pipeline_templates_bindables,
    pipeline_templates_type_defs,
)
from hexa.pipelines.schema import pipelines_bindables, pipelines_type_defs
from hexa.plugins.connector_airflow.schema import dags_bindables, dags_type_defs
from hexa.plugins.connector_s3.schema import s3_bindables, s3_type_defs
from hexa.search.schema import search_bindables, search_type_defs
from hexa.shortcuts.schema import (
    shortcuts_bindables,
    shortcuts_type_defs,
)
from hexa.tags.schema import tags_bindables, tags_type_defs
from hexa.user_management.schema import (
    identity_bindables,
    identity_directives,
    identity_type_defs,
)
from hexa.user_management.schema.directives import guard_root_fields
from hexa.user_management.schema.types import guard_organization_type
from hexa.webapps.schema import (
    webapps_bindables,
    webapps_type_defs,
)
from hexa.webapps.schema.types import guard_webapp_type
from hexa.workspace_copier.schema import (
    workspace_copier_bindables,
    workspace_copier_type_defs,
)
from hexa.workspaces.schema import workspaces_bindables, workspaces_type_def
from hexa.workspaces.schema.types import guard_workspace_type

uuid_scalar = ScalarType("UUID")
opaque_id_scalar = ScalarType("OpaqueID")


@uuid_scalar.value_parser
def parse_uuid_value(value):
    try:
        UUID(value, version=4)
        return str(value).upper()
    except (ValueError, TypeError):
        raise ValueError(f'"{value}" is not a valid uuid')


@opaque_id_scalar.value_parser
def parse_opaque_id_value(value):
    """Decodes base64 value and returns its object instance

    Raises
    ------
        ObjectDoesNotExist: If the object instance or the content type does not exist
    """
    base64_decoded_id = base64.b64decode(value).decode("utf-8")
    instance_id, content_type_id = base64_decoded_id.split(":")
    content_type = ContentType.objects.get_for_id(content_type_id)
    model_instance = content_type.model_class().objects.get(id=instance_id)
    return model_instance


@opaque_id_scalar.serializer
def serialize_opaque_id(value):
    """Encodes object instance id and content type to base64"""
    content_type = ContentType.objects.get_for_model(value)
    value = f"{value.id}:{content_type.id}"
    return base64.b64encode(value.encode("utf-8")).decode("utf-8")


def convert_schema_name(graphql_name, *_):
    """Keep lowercase names such as ``alpha3`` or ``password1`` unchanged.

    Ariadne 1.x would turn them into ``alpha_3`` and ``password_1``, which no
    longer match the argument and input keys our resolvers read.
    """
    if graphql_name.lower() == graphql_name:
        return graphql_name
    return convert_camel_case_to_snake(graphql_name)


type_defs = load_schema_from_path(
    f"{pathlib.Path(__file__).parent.resolve()}/graphql/schema.graphql"
)
schema = make_executable_schema(
    [
        type_defs,
        identity_type_defs,
        tags_type_defs,
        dags_type_defs,
        *s3_type_defs,
        countries_type_defs,
        notebooks_type_defs,
        pipelines_type_defs,
        pipeline_templates_type_defs,
        webapps_type_defs,
        shortcuts_type_defs,
        search_type_defs,
        workspaces_type_def,
        metadata_type_def,
        databases_types_def,
        data_studio_type_defs,
        files_type_def,
        config_type_defs,
        datasets_type_defs,
        assistant_type_defs,
        mcp_type_defs,
        workspace_copier_type_defs,
    ],
    [
        uuid_scalar,
        opaque_id_scalar,
        *pipelines_bindables,
        *pipeline_templates_bindables,
        *webapps_bindables,
        *shortcuts_bindables,
        *search_bindables,
        *identity_bindables,
        *tags_bindables,
        *dags_bindables,
        *s3_bindables,
        *countries_bindables,
        *notebooks_bindables,
        *workspaces_bindables,
        *metadata_bindables,
        *databases_bindables,
        *data_studio_bindables,
        *files_bindables,
        *datasets_bindables,
        *config_bindables,
        *assistant_bindables,
        *mcp_bindables,
        *workspace_copier_bindables,
    ],
    convert_names_case=convert_schema_name,
    directives=identity_directives,
)
guard_workspace_type(schema)
guard_webapp_type(schema)
guard_organization_type(schema)
guard_root_fields(schema)
