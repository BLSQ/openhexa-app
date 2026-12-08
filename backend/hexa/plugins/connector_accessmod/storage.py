"""
The AccessMod bucket, where each project keeps its files under ``<project id>/``.

File URIs come from the client and the worker writes next to them, so a URI goes through ``get_object_key``
before anything reads, signs or writes it: that keeps a project's files out of other buckets and other projects.
"""

from django.conf import settings

from hexa.plugins.connector_s3.models import Bucket


class InvalidFileUri(ValueError):
    pass


def get_object_key(uri: str, project) -> str:
    """The key of ``uri`` in the AccessMod bucket; raises ``InvalidFileUri`` unless it is in the folder of ``project``."""
    key = uri.removeprefix(f"s3://{_bucket_name()}/")
    project_prefix = f"{project.id}/"
    # Analyses used to build output URIs from ACCESSMOD_BUCKET_NAME as configured, trailing slash included, so
    # their outputs may have a key starting with "/". Empty segments are harmless: S3 keys are not paths. "." and
    # ".." are not either, but a download URL or a local copy could resolve them.
    path = key.lstrip("/")
    if (
        key == uri
        or not path.startswith(project_prefix)
        or path == project_prefix
        or any(segment in (".", "..") for segment in path.split("/"))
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
