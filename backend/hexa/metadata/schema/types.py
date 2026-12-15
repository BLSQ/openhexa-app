from ariadne import InterfaceType, ObjectType
from django.core.exceptions import PermissionDenied

from hexa.metadata.models import MetadataAttribute

metadata_object = InterfaceType("MetadataObject")
metadata_attribute_object = ObjectType("MetadataAttribute")


@metadata_object.field("attributes")
def resolve_metadata(obj, info):
    user = info.context["request"].user
    try:
        if obj.can_view_metadata(user):
            return obj.attributes.all()
    except PermissionDenied:
        return None


@metadata_object.field("targetId")
def resolve_opaque_id(obj, _):
    return obj


@metadata_attribute_object.field("createdBy")
def resolve_attribute_created_by(obj: MetadataAttribute, info):
    if obj.created_by_id is None or not _can_view_authors(info, obj):
        return None
    return obj.created_by


@metadata_attribute_object.field("updatedBy")
def resolve_attribute_updated_by(obj: MetadataAttribute, info):
    if obj.updated_by_id is None or not _can_view_authors(info, obj):
        return None
    return obj.updated_by


def _can_view_authors(info, attribute: MetadataAttribute) -> bool:
    """Ask the attribute's target once per request, as it is shared by many attributes."""
    target_key = (attribute.object_content_type_id, attribute.object_id)
    allowed = info.context.setdefault("metadata_authors_visible", {})
    if target_key not in allowed:
        allowed[target_key] = attribute.target.can_view_metadata_authors(
            info.context["request"].user
        )
    return allowed[target_key]


bindables = [metadata_object, metadata_attribute_object]
