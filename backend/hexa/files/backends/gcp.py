import base64
import fnmatch
import io
import json

import requests
import sentry_sdk
from django.conf import settings
from django.core.exceptions import ValidationError
from google.cloud import storage
from google.cloud.exceptions import Conflict, NotFound
from google.cloud.iam_credentials_v1 import IAMCredentialsClient
from google.cloud.storage.blob import Blob
from google.oauth2 import service_account
from google.protobuf import duration_pb2

from .base import (
    ObjectsPage,
    Storage,
    StorageObject,
    SupportsBucketCors,
    load_bucket_sample_data_with,
)


def get_credentials(service_account_key: str):
    decoded_creds = base64.b64decode(service_account_key)
    json_creds = json.loads(decoded_creds, strict=False)
    return service_account.Credentials.from_service_account_info(json_creds)


def get_storage_client(service_account_key: str):
    credentials = get_credentials(service_account_key)
    return storage.Client(credentials=credentials)


def _is_dir(blob: Blob):
    return blob.size == 0 and blob.name.endswith("/")


def _blob_to_obj(blob: Blob):
    return StorageObject(
        name=blob.name.split("/")[-2] if _is_dir(blob) else blob.name.split("/")[-1],
        key=blob.name,
        path="/".join([blob.bucket.name, blob.name]),
        content_type=blob.content_type,
        updated_at=blob.updated,
        size=blob.size,
        type="directory" if _is_dir(blob) else "file",
    )


def _prefix_to_obj(bucket_name, name: str):
    return StorageObject(
        name=name.split("/")[-2],
        key=name,
        path="/".join([bucket_name, name]),
        type="directory",
    )


LARGE_DIRECTORY_THRESHOLD = 500


def iter_request_results(bucket_name, request, include_directories=False):
    # Consume all pages first so that request.prefixes is fully populated.
    # The GCP client discovers prefixes lazily as pages are iterated, so reading
    # prefixes after only the first page would silently drop later ones.
    blobs = []
    for page in request.pages:
        for blob in page:
            blobs.append(blob)

    # Notify us in case a bucket is very large and this prefix discovery becomes
    # a potential performance issue.
    if len(blobs) > LARGE_DIRECTORY_THRESHOLD:
        sentry_sdk.capture_message(
            f"Large directory listing: bucket '{bucket_name}' returned {len(blobs)} items",
            level="warning",
        )

    for prefix in sorted(request.prefixes):
        yield _prefix_to_obj(bucket_name, prefix)

    for blob in blobs:
        if not _is_dir(blob) or include_directories:
            # We ignore objects that are directories (object with a size = 0 and ending with a /)
            # because they are already listed in the prefixes
            yield _blob_to_obj(blob)


def ensure_is_folder(object_key: str):
    if object_key.endswith("/") is False:
        return object_key + "/"
    return object_key


class GoogleCloudStorage(Storage, SupportsBucketCors):
    storage_type = "gcp"
    _client = None

    CORS_RULES = [
        {
            "origin": ["*"],
            "method": ["*"],
            "maxAgeSeconds": 3600,
            "responseHeader": ["*"],
        }
    ]

    def __init__(self, service_account_key: str, region: str, enable_versioning=False):
        super().__init__()
        self._service_account_key = service_account_key
        self.region = region
        self.enable_versioning = enable_versioning

    @property
    def client(self) -> storage.Client:
        if self._client is None:
            self._client = get_storage_client(self._service_account_key)
        return self._client

    def bucket_exists(self, bucket_name: str) -> bool:
        try:
            self.client.get_bucket(bucket_name)
            return True
        except NotFound:
            return False

    def create_bucket(
        self, bucket_name: str, labels: dict | None = None, *args, **kwargs
    ):
        if self.bucket_exists(bucket_name):
            raise self.exceptions.AlreadyExists(
                f"GCS: Bucket {bucket_name} already exists!"
            )
        try:
            bucket = self.client.create_bucket(bucket_name, location=self.region)
            bucket.storage_class = "STANDARD"  # Default storage class

            bucket.versioning_enabled = self.enable_versioning

            # Set lifecycle rules
            # 1. Transition to "Nearline" Storage: Objects that haven't been accessed for 30 days can be moved to "Nearline" storage, which is cost-effective for data accessed less than once a month.
            # 2. Transition to "Coldline" Storage: For objects that are less frequently accessed, moving them to "Coldline" storage after 90 days can further reduce costs. "Coldline" is suitable for accessing data at most once a quarter.
            # 3. Transition to "Archive" Storage: Cost-effective storage class for long-term preservation of data that's accessed less than once a year is Archive. Transition objects to "Archive" storage after 365 days.
            # 4. Version Control: Keep only the 3 most recent versions of each object to prevent unnecessary storage costs while ensuring the availability of previous versions for a limited time.
            # 5. Delete Old Noncurrent Versions: Remove noncurrent versions of objects that are older than 365 days.
            bucket.lifecycle_rules = [
                {
                    "action": {
                        "type": "SetStorageClass",
                        "storageClass": "NEARLINE",
                    },
                    "condition": {"age": 30},
                },
                {
                    "action": {
                        "type": "SetStorageClass",
                        "storageClass": "COLDLINE",
                    },
                    "condition": {"age": 90},
                },
                {
                    "action": {
                        "type": "SetStorageClass",
                        "storageClass": "ARCHIVE",
                    },
                    "condition": {"age": 365},
                },
                {
                    "action": {"type": "Delete"},
                    "condition": {"isLive": False, "numNewerVersions": 3},
                },
            ]

            bucket.labels = labels

            bucket.cors = self.CORS_RULES
            bucket.patch()

            return bucket.name
        except Conflict:
            raise ValidationError(f"GCS: Bucket {bucket_name} already exists!")

    def set_bucket_cors(self, bucket_name: str) -> None:
        bucket = self.client.get_bucket(bucket_name)
        if bucket.cors == self.CORS_RULES:
            return
        bucket.cors = self.CORS_RULES
        bucket.patch()

    def save_object(self, bucket_name: str, file_path: str, file: io.BufferedReader):
        bucket = self.client.bucket(bucket_name)
        blob = bucket.blob(file_path)
        blob.upload_from_file(file)

    def create_bucket_folder(self, bucket_name: str, folder_key: str) -> StorageObject:
        bucket = self.client.get_bucket(bucket_name)
        object = bucket.blob(ensure_is_folder(folder_key))
        object.upload_from_string(
            "", content_type="application/x-www-form-urlencoded;charset=UTF-8"
        )

        return _blob_to_obj(object)

    def generate_download_url(
        self, *, bucket_name: str, target_key: str, force_attachment=False, **kwargs
    ):
        gcs_bucket = self.client.get_bucket(bucket_name)
        blob = gcs_bucket.get_blob(target_key)

        if blob is None:
            raise self.exceptions.NotFound(f"Object {target_key} not found")

        filename = blob.name.split("/")[-1]

        response_disposition = (
            f"attachment;filename={filename}" if force_attachment else None
        )

        return blob.generate_signed_url(
            expiration=600, version="v4", response_disposition=response_disposition
        )

    def generate_upload_url(
        self,
        *,
        bucket_name: str,
        target_key: str,
        content_type: str | None = None,
        raise_if_exists: bool = False,
        **kwargs,
    ):
        gcs_bucket = self.client.get_bucket(bucket_name)
        if raise_if_exists and gcs_bucket.get_blob(target_key) is not None:
            raise self.exceptions.AlreadyExists(target_key)
        blob = gcs_bucket.blob(target_key)
        return blob.generate_signed_url(
            expiration=3600, version="v4", method="PUT", content_type=content_type
        ), None

    def read_object(self, bucket_name: str, file_path: str) -> bytes:
        blob = self.client.bucket(bucket_name).blob(file_path)
        try:
            return blob.download_as_bytes()
        except NotFound:
            raise self.exceptions.NotFound(f"Object {file_path} not found")

    def get_bucket_object(self, bucket_name: str, object_key: str):
        bucket = self.client.get_bucket(bucket_name)
        object = bucket.get_blob(object_key)
        if object is None:
            raise self.exceptions.NotFound("Object not found")

        return _blob_to_obj(object)

    def list_bucket_objects(
        self,
        bucket_name,
        prefix=None,
        match_glob=None,
        page: int = 1,
        per_page=30,
        query=None,
        ignore_hidden_files=True,
    ) -> ObjectsPage:
        """Returns the list of objects in a bucket with pagination support.
        Objects starting with a dot can be ignored using `ignore_hidden_files`.

        Args:
            bucket_name (str): Bucket name
            prefix (str, optional): The prefix the keys of the objects must have to be returned. Defaults to None.
            match_glob (str, optional): The glob pattern to match the keys of the objects. Defaults to None.
            page (int, optional): Page to return. Defaults to 1.
            per_page (int, optional): Items per page. Defaults to 30.
            query (str, optional): Query to filter the objects. Defaults to None.
            ignore_hidden_files (bool, optional): Returns the hidden files and directories if `False`. Defaults to True.

        """
        request = (
            self.client.list_blobs(
                bucket_name,
                prefix=prefix,
                # We take twice the number of items to be sure to have enough
                page_size=per_page * 2,
                delimiter="/",
                include_trailing_delimiter=True,
            )
            if not match_glob
            else self.client.list_blobs(
                bucket_name,
                prefix=prefix,
                match_glob=f"**/*{match_glob}*",
                page_size=per_page * 2,
            )
        )
        max_items = (page * per_page) + 1
        start_offset = (page - 1) * per_page
        end_offset = page * per_page

        objects = []

        lower_match_glob = match_glob.lower() if match_glob else None

        def is_object_match_query(obj):
            lower_name = obj.name.lower()
            if ignore_hidden_files and any(
                part.startswith(".") for part in obj.path.lower().split("/")
            ):
                return False
            if query and query.lower() not in lower_name:
                return False
            if lower_match_glob and not fnmatch.fnmatch(lower_name, lower_match_glob):
                return False
            return True

        iterator = iter_request_results(
            bucket_name, request, include_directories=match_glob
        )
        while True:
            try:
                obj = next(iterator)
                if is_object_match_query(obj):
                    objects.append(obj)

                if len(objects) >= max_items:
                    # We have enough items, let's stop the loop
                    break
            except StopIteration:
                # We reached the end of the list of pages. Let's return what we have and set the
                # has_next_page to false
                return ObjectsPage(
                    items=objects[start_offset:end_offset],
                    page_number=page,
                    has_previous_page=page > 1,
                    has_next_page=False,
                )

        return ObjectsPage(
            items=objects[start_offset:end_offset],
            page_number=page,
            has_previous_page=page > 1,
            has_next_page=len(objects) > page * per_page,
        )

    # TODO handle read-only mode.
    def get_short_lived_downscoped_access_token(self, bucket_name):
        token_lifetime = 3600
        if settings.GCS_TOKEN_LIFETIME is not None:
            token_lifetime = int(settings.GCS_TOKEN_LIFETIME)
        source_credentials = get_credentials(self._service_account_key)

        iam_credentials = IAMCredentialsClient(credentials=source_credentials)
        iam_token = iam_credentials.generate_access_token(
            name=f"projects/-/serviceAccounts/{source_credentials._service_account_email}",
            scope=["https://www.googleapis.com/auth/devstorage.full_control"],
            lifetime=duration_pb2.Duration(seconds=token_lifetime),
        )
        # We call directly the REST API because the Python client library does
        # not support to createe a downscoped token with a extended lifetime
        # (Or we didn't find how...)
        response = requests.post(
            "https://sts.googleapis.com/v1/token",
            data={
                "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
                "subject_token_type": "urn:ietf:params:oauth:token-type:access_token",
                "requested_token_type": "urn:ietf:params:oauth:token-type:access_token",
                "subject_token": iam_token.access_token,
                "options": json.dumps(
                    {
                        "accessBoundary": {
                            "accessBoundaryRules": [
                                {
                                    "availableResource": f"//storage.googleapis.com/projects/_/buckets/{bucket_name}",
                                    "availablePermissions": [
                                        "inRole:roles/storage.objectAdmin"
                                    ],
                                }
                            ]
                        }
                    }
                ),
            },
            timeout=30,
        )
        payload = response.json()
        return payload["access_token"], payload["expires_in"]

    def delete_bucket(self, bucket_name: str, force: bool = False):
        try:
            return self.client.delete_bucket(bucket_name)
        except NotFound:
            raise self.exceptions.NotFound(f"Bucket {bucket_name} not found")

    def delete_object(self, bucket_name: str, file_name: str):
        bucket = self.client.get_bucket(bucket_name)
        blob = bucket.get_blob(file_name)
        if blob is not None and not _is_dir(blob):
            bucket.delete_blob(file_name)
            return

        # Folder case (explicit zero-byte marker) and implicit-folder case
        # (no marker, just a shared prefix among other objects, e.g. when a
        # pipeline writes "foo/bar.csv" without first creating "foo/") are
        # both handled by listing and bulk-deleting under the prefix.
        dir_prefix = file_name if file_name.endswith("/") else file_name + "/"
        blobs = list(bucket.list_blobs(prefix=dir_prefix))
        if not blobs:
            raise self.exceptions.NotFound("Object not found")
        bucket.delete_blobs(blobs)

    def load_bucket_sample_data(self, bucket_name: str):
        return load_bucket_sample_data_with(bucket_name, self)

    def get_bucket_mount_config(self, bucket_name) -> dict:
        token, _ = self.get_short_lived_downscoped_access_token(bucket_name)
        return {
            "WORKSPACE_STORAGE_ENGINE_GCP_BUCKET_NAME": bucket_name,
            "WORKSPACE_STORAGE_ENGINE_GCP_ACCESS_TOKEN": token,
        }
