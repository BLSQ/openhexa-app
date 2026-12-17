import pathlib

from ariadne import load_schema_from_path
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from graphql import GraphQLSchema, default_field_resolver, is_non_null_type


def load_type_defs_from_file(path: str):
    return load_schema_from_path(f"{pathlib.Path.cwd()}/hexa/{path}")


def result_page(queryset, page, per_page=None):
    if per_page is None:
        per_page = settings.GRAPHQL_DEFAULT_PAGE_SIZE
    if per_page > settings.GRAPHQL_MAX_PAGE_SIZE:
        per_page = settings.GRAPHQL_MAX_PAGE_SIZE

    paginator = Paginator(queryset, per_page)

    return {
        "page_number": page,
        "total_pages": paginator.num_pages,
        "total_items": paginator.count,
        "items": paginator.page(page),
    }


def guard_type_fields(
    schema: GraphQLSchema, type_name: str, *, open_fields: set[str], can_view
):
    """Make every field of a type, except `open_fields`, refuse callers failing `can_view`.

    For types that resolvers all over the schema hand out, and whose own fields do not
    check access: one unchecked edge would otherwise expose everything behind the type.
    `can_view(info, obj)` tells whether the caller may read the object. A refused field
    resolves to null, or raises `PermissionDenied` when it is non-null. Fields added to
    the type later are guarded unless they are listed in `open_fields`.
    """
    fields = schema.type_map[type_name].fields
    unknown = open_fields - fields.keys()
    if unknown:
        raise ValueError(f"{type_name} has no field named {sorted(unknown)}")
    for name, field in fields.items():
        if name not in open_fields:
            field.resolve = _guarded_resolver(field, can_view)


def _guarded_resolver(field, can_view):
    resolver = field.resolve or default_field_resolver
    required = is_non_null_type(field.type)

    def resolve(obj, info, **kwargs):
        if can_view(info, obj):
            return resolver(obj, info, **kwargs)
        if required:
            raise PermissionDenied
        return None

    resolve.is_guarded = True
    return resolve


def is_visible_to_request(request, cache_name: str, visible_queryset, pk) -> bool:
    """Whether `pk` is among the objects `visible_queryset()` returns for this request.

    The visible ids are read once per request and kept on it under `cache_name`. An id
    missing from them is looked up once more, as a mutation of the same request may
    have created or joined the object after they were read.
    """
    cache = getattr(request, cache_name, None)
    if cache is None:
        cache = {
            "visible": set(visible_queryset().values_list("pk", flat=True)),
            "rechecked": set(),
        }
        setattr(request, cache_name, cache)
        return pk in cache["visible"]
    if pk not in cache["visible"] and pk not in cache["rechecked"]:
        cache["rechecked"].add(pk)
        if visible_queryset().filter(pk=pk).exists():
            cache["visible"].add(pk)
    return pk in cache["visible"]
