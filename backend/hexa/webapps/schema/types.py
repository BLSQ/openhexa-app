from ariadne import ObjectType, UnionType
from graphql import GraphQLSchema

from hexa.core.graphql import guard_type_fields
from hexa.git.exceptions import GitRefNotFound
from hexa.git.forgejo import ForgejoAPIError
from hexa.user_management.utils import is_two_factor_pending
from hexa.utils.base64_image_encode_decode import encode_base64_image
from hexa.webapps.models import GitWebapp, SupersetWebapp, Webapp
from hexa.workspaces.schema.types import can_view_workspace

# What the visitors of a public web app may read: enough to show and embed it.
WEBAPP_OPEN_FIELDS = {
    "id",
    "slug",
    "name",
    "description",
    "icon",
    "type",
    "url",
    "serveUrl",
    "isPublic",
    "showPoweredBy",
    "pointsToOpenhexaWebapp",
    "workspace",
}

webapp_permissions = ObjectType("WebappPermissions")
webapp_object = ObjectType("Webapp")
webapp_source_union = UnionType("WebappSource")


@webapp_object.field("isFavorite")
def resolve_is_favorite(webapp: Webapp, info, **kwargs):
    request = info.context["request"]
    if not request.user.is_authenticated:
        return False
    return webapp.is_favorite(request.user)


@webapp_object.field("isShortcut")
def resolve_is_shortcut(webapp: Webapp, info, **kwargs):
    request = info.context["request"]
    if not request.user.is_authenticated:
        return False
    return webapp.is_shortcut(request.user)


@webapp_object.field("createdBy")
def resolve_created_by(webapp: Webapp, info, **kwargs):
    return webapp.created_by


@webapp_object.field("permissions")
def resolve_webapp_permissions(webapp, info, **kwargs):
    return webapp


@webapp_object.field("workspace")
def resolve_workspace(webapp: Webapp, info, **kwargs):
    return webapp.workspace


@webapp_object.field("url")
def resolve_url(webapp: Webapp, info, **kwargs):
    if webapp.type == Webapp.WebappType.STATIC:
        return webapp.serve_url
    return webapp.url


@webapp_object.field("previewUrl")
def resolve_preview_url(webapp: Webapp, info, **kwargs):
    request = info.context["request"]
    if not request.user.is_authenticated or is_two_factor_pending(request):
        return webapp.serve_url
    from hexa.webapps.middlewares import get_or_create_preview_url

    # The preview URL carries the session key as its first DNS label, so the
    # iframe authenticates without any cookie — sidestepping the third-party
    # cookie block in Safari, incognito, and Firefox strict. An existing valid
    # session is reused when available instead of minting a new one.
    return get_or_create_preview_url(request, webapp, request.user)


@webapp_object.field("icon")
def resolve_icon(webapp: Webapp, info, **kwargs):
    return encode_base64_image(bytes(webapp.icon)) if webapp.icon else None


@webapp_object.field("description")
def resolve_description(webapp: Webapp, info, **kwargs):
    return webapp.description


@webapp_object.field("type")
def resolve_type(webapp: Webapp, info, **kwargs):
    return webapp.type.upper()


@webapp_source_union.type_resolver
def resolve_webapp_source_type(obj, *_):
    if "instance" in obj:
        return "SupersetSource"
    if "repository" in obj:
        return "GitSource"
    return "IframeSource"


@webapp_object.field("source")
def resolve_source(webapp: Webapp, info, **kwargs):
    if webapp.type == Webapp.WebappType.SUPERSET:
        superset_webapp = SupersetWebapp.objects.select_related(
            "superset_dashboard__superset_instance"
        ).get(pk=webapp.pk)
        dashboard = superset_webapp.superset_dashboard
        return {
            "instance": dashboard.superset_instance,
            "dashboard_id": dashboard.external_id,
        }
    if webapp.type == Webapp.WebappType.STATIC:
        git_webapp = GitWebapp.objects.get(pk=webapp.pk)
        return {
            "repository": git_webapp.repository,
            "published_version": git_webapp.published_commit,
            "repository_url": git_webapp.repository_url,
        }
    return {"url": webapp.url}


@webapp_object.field("versions")
def resolve_versions(webapp: Webapp, info, page=None, per_page=None, **kwargs):
    if webapp.type != Webapp.WebappType.STATIC:
        return None
    git_webapp = GitWebapp.objects.get(pk=webapp.pk)
    try:
        return git_webapp.get_versions(page=page, per_page=per_page)
    except ForgejoAPIError:
        return {"items": [], "page": page or 1}


@webapp_object.field("commitDiff")
def resolve_commit_diff(webapp: Webapp, info, ref: str, **kwargs):
    if webapp.type != Webapp.WebappType.STATIC:
        return None
    git_webapp = GitWebapp.objects.get(pk=webapp.pk)
    try:
        return git_webapp.get_commit_diff(ref)
    except (ForgejoAPIError, GitRefNotFound):
        return None


@webapp_object.field("files")
def resolve_files(
    webapp: Webapp, info, ref=None, include_binary_content=True, **kwargs
):
    if webapp.type != Webapp.WebappType.STATIC:
        return None
    git_webapp = GitWebapp.objects.get(pk=webapp.pk)
    try:
        return git_webapp.get_files(
            ref=ref, include_binary_content=include_binary_content
        )
    except (ForgejoAPIError, GitRefNotFound):
        return []


@webapp_permissions.field("update")
def resolve_webapp_permissions_update(obj, info, **kwargs):
    request = info.context["request"]
    return request.user.is_authenticated and request.user.has_perm(
        "webapps.update_webapp", obj
    )


@webapp_permissions.field("delete")
def resolve_webapp_permissions_delete(obj, info, **kwargs):
    request = info.context["request"]
    return request.user.is_authenticated and request.user.has_perm(
        "webapps.delete_webapp", obj
    )


@webapp_permissions.field("share")
def resolve_webapp_permissions_share(obj, info, **kwargs):
    request = info.context["request"]
    return request.user.is_authenticated and request.user.has_perm(
        "webapps.share_webapp", obj
    )


def guard_webapp_type(schema: GraphQLSchema):
    """Close the fields of Webapp to callers who cannot see its workspace.

    The `webapp` query returns public web apps to anyone, signed in or not, while the
    source files, history and author of a web app are for its workspace only.
    """
    guard_type_fields(
        schema,
        "Webapp",
        open_fields=WEBAPP_OPEN_FIELDS,
        can_view=lambda info, webapp: can_view_workspace(
            info.context["request"], webapp.workspace_id
        ),
    )


bindables = [
    webapp_permissions,
    webapp_object,
    webapp_source_union,
]
