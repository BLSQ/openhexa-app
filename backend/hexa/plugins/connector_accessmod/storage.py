"""
The AccessMod bucket, where each project keeps its files under ``<project id>/``.

File URIs come from the client and the worker writes next to them, so a URI goes through ``get_object_key``
before anything reads, signs or writes it: that keeps a project's files out of other buckets and other projects.
"""

import posixpath

from django.conf import settings

from hexa.plugins.connector_s3.models import Bucket


class InvalidFileUri(ValueError):
    pass


def get_object_key(uri: str, project) -> str:
    """The key of ``uri`` in the AccessMod bucket; raises ``InvalidFileUri`` unless it is in the folder of ``project``."""
    key = uri.removeprefix(f"s3://{_bucket_name()}/")
    if (
        key == uri
        or posixpath.normpath(key) != key
        or not key.startswith(f"{project.id}/")
    ):
        raise InvalidFileUri(uri)
    return key


def get_uri(key: str) -> str:
    return f"s3://{_bucket_name()}/{key}"


def get_bucket() -> Bucket:
    return Bucket.objects.get(name=_bucket_name())


def _bucket_name() -> str:
    if not settings.ACCESSMOD_BUCKET_NAME:
        raise ValueError("ACCESSMOD_BUCKET_NAME is not set")
    protocol, name = settings.ACCESSMOD_BUCKET_NAME.split("://", 1)
    if protocol != "s3":
        raise ValueError(f"Protocol {protocol} not supported.")
    return name.rstrip("/")
