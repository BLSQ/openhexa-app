import io
import logging
import math
import secrets
from collections.abc import Callable
from functools import cached_property

import numpy as np
from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import IntegrityError, models, transaction
from django.db.models import JSONField, Prefetch, Q
from django.utils.translation import gettext_lazy as _
from dpq.models import BaseJob
from slugify import slugify

from hexa.core.models.base import Base, BaseQuerySet
from hexa.core.validators import RESERVED_PUBLIC_SLUGS, validate_public_slug
from hexa.datasets.api import generate_upload_url, get_blob
from hexa.files import storage
from hexa.files.utils import is_safe_path
from hexa.metadata.models import MetadataMixin
from hexa.user_management.models import (
    Organization,
    ServicePrincipal,
    User,
    UserInterface,
    is_non_personal_principal,
)

logger = logging.getLogger(__name__)


class FileUploadError(Exception):
    pass


def _unique_slug(name: str, is_taken: Callable[[str], bool]) -> str:
    suffix = ""
    while True:
        slug = slugify(name[: 255 - len(suffix)] + suffix)
        if not is_taken(slug):
            return slug
        suffix = "-" + secrets.token_hex(3)


def create_dataset_slug(name: str, workspace):
    return _unique_slug(
        name,
        lambda slug: Dataset.objects.filter(workspace=workspace, slug=slug).exists(),
    )


def create_dataset_public_slug(slug: str):
    return _unique_slug(
        slug,
        lambda slug: slug in RESERVED_PUBLIC_SLUGS
        or Dataset.objects.filter(public_slug=slug).exists(),
    )


def public_slug_locked_error() -> ValidationError:
    return ValidationError(
        "A dataset public slug cannot be changed once set.", code="PUBLIC_SLUG_LOCKED"
    )


def check_principal_perm(principal, workspace_id, perm: str, obj) -> None:
    """A service principal is confined to its workspaces. One acting for a person
    (MCPUser, AssistantUser, PrivateWebappUser) is also held to that person's role; a
    pipeline run has none.
    """
    if (
        isinstance(principal, ServicePrincipal)
        and workspace_id not in principal.workspace_ids
    ):
        raise PermissionDenied
    if not is_non_personal_principal(principal) and not principal.has_perm(perm, obj):
        raise PermissionDenied


class DatasetVisibility(models.TextChoices):
    WORKSPACE = "WORKSPACE", _("Workspace")
    ORGANIZATION = "ORGANIZATION", _("Organization")
    PUBLIC = "PUBLIC", _("Public")


# A public dataset is still shared with its whole organization, so any organization
# level check must accept both values.
ORGANIZATION_WIDE_VISIBILITIES = [
    DatasetVisibility.ORGANIZATION,
    DatasetVisibility.PUBLIC,
]


class DatasetQuerySet(BaseQuerySet):
    @staticmethod
    def optimize_query(qs: models.QuerySet) -> models.QuerySet:
        return qs.select_related(
            "workspace", "workspace__organization", "created_by"
        ).prefetch_related("versions", "links", "links__workspace")

    def filter_for_user(
        self, user: AnonymousUser | UserInterface, *, include_public: bool = False
    ) -> models.QuerySet:
        """Datasets the user reaches through a workspace or their organization.

        `include_public` adds every public dataset, anonymous users included: only for
        lookups a permalink leads to, never for listings.
        """
        from hexa.workspaces.models import Workspace

        accessible_workspaces = Workspace.objects.filter_for_user(user)
        accessible_organizations = Organization.objects.filter_for_user(
            user, direct_membership_only=True
        )
        query = Q(links__workspace__in=accessible_workspaces) | Q(
            visibility__in=ORGANIZATION_WIDE_VISIBILITIES,
            workspace__organization__in=accessible_organizations,
        )
        if include_public:
            query |= Q(visibility=DatasetVisibility.PUBLIC, workspace__archived=False)
        return self.optimize_query(
            self.filter(query).exclude_ai_blocked(user).distinct()
        )

    def filter_for_workspace_slugs(
        self, user: AnonymousUser | UserInterface, workspace_slugs: list[str]
    ):
        # Datasets auto-link to their primary workspace, so `links__workspace`
        # uniformly covers both primary and shared scopes — no separate
        # primary-workspace clause needed.
        return (
            self.filter_for_user(user)
            .filter(links__workspace__slug__in=workspace_slugs)
            .distinct()
        )


class DatasetManager(models.Manager):
    def create_if_has_perm(
        self,
        principal: UserInterface,
        workspace: any,
        *,
        name: str,
        description: str,
        files: list[dict] | None = None,
    ):
        check_principal_perm(
            principal, workspace.pk, "datasets.create_dataset", workspace
        )

        created_by = (
            principal.real_user
            if isinstance(principal, ServicePrincipal)
            else principal
        )

        with transaction.atomic():
            dataset = self.create(
                workspace=workspace,
                slug=create_dataset_slug(name, workspace),
                created_by=created_by,
                name=name,
                description=description,
            )
            # Create the DatasetLink for the workspace
            dataset.link(created_by, workspace)

            if files:
                DatasetVersion.objects.create_if_has_perm(
                    principal=principal,
                    dataset=dataset,
                    name="v1",
                    changelog="",
                    files=files,
                )

        return dataset


class Dataset(MetadataMixin, Base):
    class Meta:
        constraints = [
            models.UniqueConstraint(
                "workspace_id",
                "slug",
                name="unique_dataset_slug_per_workspace",
            )
        ]

    workspace = models.ForeignKey(
        "workspaces.Workspace",
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    name = models.TextField(max_length=64, null=False, blank=False)
    slug = models.TextField(null=False, blank=False, max_length=255)
    public_slug = models.TextField(
        unique=True,
        null=True,
        editable=False,
        max_length=255,
        validators=[validate_public_slug],
    )
    description = models.TextField(blank=True, null=True)
    visibility = models.CharField(
        max_length=20,
        choices=DatasetVisibility.choices,
        default=DatasetVisibility.WORKSPACE,
    )

    objects = DatasetManager.from_queryset(DatasetQuerySet)()

    @classmethod
    def from_db(cls, db, field_names, values):
        instance = super().from_db(db, field_names, values)
        instance._persisted_public_slug = instance.__dict__.get("public_slug")
        return instance

    def save(self, *args, **kwargs):
        persisted = getattr(self, "_persisted_public_slug", None)
        if persisted and self.__dict__.get("public_slug") != persisted:
            raise public_slug_locked_error()
        super().save(*args, **kwargs)
        self._persisted_public_slug = self.__dict__.get("public_slug")

    @property
    def shared_with_organization(self) -> bool:
        return self.visibility in ORGANIZATION_WIDE_VISIBILITIES

    @property
    def is_public(self) -> bool:
        return self.visibility == DatasetVisibility.PUBLIC

    def is_visitor(self, user) -> bool:
        """Whether the user reaches the dataset only because it is public.

        Visitors read its content, but not who made it or which workspaces use it.
        """
        return (
            self.is_public
            and not Dataset.objects.filter_for_user(user).filter(pk=self.pk).exists()
        )

    @property
    def latest_version(self):
        versions = self.get_prefetched("versions")
        if versions is not None:
            return versions[0] if versions else None
        return self.versions.order_by("-created_at").first()

    def update_if_has_perm(self, *, principal: User, **kwargs):
        if not principal.has_perm("datasets.update_dataset", self):
            raise PermissionDenied

        with transaction.atomic():
            # Locked and re-read: the checks below must use the stored visibility and
            # slug, or a stale save could revert a concurrent change to or from PUBLIC.
            self.refresh_from_db(from_queryset=Dataset.objects.select_for_update())
            self._persisted_public_slug = self.public_slug

            visibility = kwargs.get("visibility")
            if (
                visibility is None
                and kwargs.get("shared_with_organization") is not None
            ):
                visibility = self._visibility_from_shared_with_organization(
                    kwargs["shared_with_organization"]
                )

            # Gating only on change: a client echoing back the current values does
            # not need the stricter permission. Claiming the permalink is a
            # call for whoever may share publicly, even ahead of making it public.
            toggles_public = (
                visibility is not None
                and visibility != self.visibility
                and DatasetVisibility.PUBLIC in (visibility, self.visibility)
            )
            public_slug = kwargs.get("public_slug")
            claims_slug = public_slug is not None and public_slug != self.public_slug
            if (toggles_public or claims_slug) and not principal.has_perm(
                "datasets.share_dataset", self
            ):
                raise PermissionDenied

            if claims_slug:
                self.claim_public_slug(public_slug)
            elif toggles_public and visibility == DatasetVisibility.PUBLIC:
                self.ensure_public_slug()

            for key in ["name", "description"]:
                if key in kwargs:
                    setattr(self, key, kwargs[key])
            if visibility is not None:
                self.visibility = visibility

            return self.save()

    def _visibility_from_shared_with_organization(
        self, shared: bool
    ) -> DatasetVisibility:
        """Map the deprecated boolean onto a visibility. Turning it on keeps a public
        dataset public, since public already covers the organization.
        """
        if not shared:
            return DatasetVisibility.WORKSPACE
        if self.shared_with_organization:
            return self.visibility
        return DatasetVisibility.ORGANIZATION

    def claim_public_slug(self, slug: str):
        """Claim a slug chosen by the user, raising a ``ValidationError`` when it is
        invalid, taken, or another slug was already claimed.
        """
        if not self.public_slug:
            validate_public_slug(slug)
            try:
                with transaction.atomic():
                    Dataset.objects.filter(pk=self.pk, public_slug__isnull=True).update(
                        public_slug=slug
                    )
            except IntegrityError:
                raise ValidationError(
                    "This public slug is already taken.", code="PUBLIC_SLUG_TAKEN"
                )
            self.refresh_from_db(fields=["public_slug"])
            self._persisted_public_slug = self.public_slug
        # Also catches a concurrent caller having claimed another slug first.
        if slug != self.public_slug:
            raise public_slug_locked_error()

    def ensure_public_slug(self) -> str:
        """Public slugs are only claimed once needed, then never change. The conditional
        update keeps concurrent callers from overwriting each other's slug.
        """
        while not self.public_slug:
            try:
                with transaction.atomic():
                    Dataset.objects.filter(pk=self.pk, public_slug__isnull=True).update(
                        public_slug=create_dataset_public_slug(self.slug)
                    )
            except IntegrityError:
                continue
            self.refresh_from_db(fields=["public_slug"])
        self._persisted_public_slug = self.public_slug
        return self.public_slug

    def delete_if_has_perm(self, *, principal: User):
        if not principal.has_perm("datasets.delete_dataset", self):
            raise PermissionDenied
        self.delete()

    def create_version(self, *, principal: User, name: str, changelog: str = None):
        return DatasetVersion.objects.create_if_has_perm(
            principal=principal,
            dataset=self,
            name=name,
            changelog=changelog,
        )

    def can_view_metadata(self, user: User):
        if not (self.is_public or user.has_perm("datasets.view_dataset", self)):
            raise PermissionDenied
        return True

    def can_view_metadata_authors(self, user: User):
        return not self.is_visitor(user)

    def can_update_metadata(self, user: User):
        if not user.has_perm("datasets.update_dataset", self):
            raise PermissionDenied
        return True

    def can_delete_metadata(self, user: User):
        if not user.has_perm("datasets.update_dataset", self):
            raise PermissionDenied
        return True

    def link(self, principal: User, workspace: any):
        return DatasetLink.objects.create(
            created_by=principal,
            dataset=self,
            workspace=workspace,
        )


class DatasetVersionQuerySet(BaseQuerySet):
    def filter_for_user(self, user: AnonymousUser | UserInterface):
        # TODO: It should also check workspace where it's added
        return self._filter_for_user_and_query_object(
            user,
            models.Q(dataset__in=Dataset.objects.filter_for_user(user)),
            return_all_if_superuser=False,
        )


class DatasetVersionManager(models.Manager):
    def create_if_has_perm(
        self,
        principal: UserInterface,
        dataset: Dataset,
        *,
        name: str,
        changelog: str,
        files: list[dict] | None = None,
    ):
        check_principal_perm(
            principal, dataset.workspace_id, "datasets.create_dataset_version", dataset
        )
        created_by = (
            principal.real_user
            if isinstance(principal, ServicePrincipal)
            else principal
        )
        pipeline_run = getattr(principal, "pipeline_run", None)

        uploaded_uris = []
        with transaction.atomic():
            version = self.create(
                name=name,
                dataset=dataset,
                created_by=created_by,
                changelog=changelog,
                pipeline_run=pipeline_run,
            )

            if files:
                try:
                    for file_input in files:
                        full_uri = version.get_full_uri(file_input["uri"])
                        file = DatasetVersionFile.objects.create_if_has_perm(
                            principal=principal,
                            dataset_version=version,
                            uri=full_uri,
                            content_type=file_input["content_type"],
                        )

                        content = file_input["content"].encode("utf-8")
                        storage.save_object(
                            settings.WORKSPACE_DATASETS_BUCKET,
                            full_uri,
                            io.BytesIO(content),
                        )
                        uploaded_uris.append(full_uri)

                        file.generate_metadata()
                except Exception as e:
                    logger.warning(
                        "Failed to clean up uploaded file %s", file_input["uri"]
                    )
                    raise FileUploadError(str(e)) from e

        return version


class DatasetVersion(MetadataMixin, Base):
    dataset = models.ForeignKey(
        Dataset,
        null=False,
        blank=False,
        on_delete=models.CASCADE,
        related_name="versions",
    )
    name = models.TextField(null=False, blank=False)
    changelog = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    pipeline_run = models.ForeignKey(
        "pipelines.PipelineRun",
        null=True,
        on_delete=models.SET_NULL,
        related_name="dataset_versions",
    )

    objects = DatasetVersionManager.from_queryset(DatasetVersionQuerySet)()

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("dataset", "name")

    def update_if_has_perm(self, *, principal: User, **kwargs):
        if not principal.has_perm("datasets.update_dataset_version", self):
            raise PermissionDenied

        for key in ["name", "changelog"]:
            if key in kwargs:
                setattr(self, key, kwargs[key])

        return self.save()

    def delete_if_has_perm(self, *, principal: User):
        if not principal.has_perm("datasets.delete_dataset_version", self):
            raise PermissionDenied
        self.delete()

    def can_view_metadata(self, user: User):
        if not (
            self.dataset.is_public
            or user.has_perm("datasets.view_dataset_version", self)
        ):
            raise PermissionDenied
        return True

    def can_view_metadata_authors(self, user: User):
        return not self.dataset.is_visitor(user)

    def can_update_metadata(self, user: User):
        if not user.has_perm("datasets.update_dataset_version", self):
            raise PermissionDenied
        return True

    def can_delete_metadata(self, user: User):
        if not user.has_perm("datasets.delete_dataset_version", self):
            raise PermissionDenied
        return True

    def get_full_uri(self, file_uri):
        relative_uri = file_uri.lstrip("/")
        # "~" is an ordinary character in an object key, and names such as
        # "~$report.xlsx" or "data~backup.csv" were accepted before validation existed.
        if not is_safe_path(relative_uri, allow_tilde=True):
            raise ValidationError(f"Invalid file URI: {file_uri}")
        return f"{self.dataset.id}/{self.id}/{relative_uri}"

    def generate_upload_url_if_has_perm(
        self, *, principal: UserInterface, uri: str, content_type: str
    ) -> tuple[str, dict | None]:
        """Return a signed upload URL and headers for a new file of this version.

        Raises FileExistsError if a file was already uploaded at this URI.
        """
        check_principal_perm(
            principal,
            self.dataset.workspace_id,
            "datasets.create_dataset_version_file",
            self,
        )
        full_uri = self.get_full_uri(uri)
        if get_blob(full_uri) is not None:
            raise FileExistsError(full_uri)
        return generate_upload_url(full_uri, content_type)

    def get_file_by_name(self, name: str):
        return DatasetVersionFile.objects.get(
            dataset_version=self, uri=self.get_full_uri(name)
        )


class DatasetVersionFileQuerySet(BaseQuerySet):
    def filter_for_user(
        self, user: AnonymousUser | UserInterface, *, include_public: bool = False
    ):
        """See `DatasetQuerySet.filter_for_user` for `include_public`."""
        return self.filter(
            dataset_version__dataset__in=Dataset.objects.filter_for_user(
                user, include_public=include_public
            )
        )

    def filter_by_filename(self, filename: str):
        return self.filter(uri__endswith=f"/{filename}")


class DatasetVersionFileManager(models.Manager):
    def create_if_has_perm(
        self,
        principal: UserInterface,
        dataset_version: DatasetVersion,
        *,
        uri: str,
        content_type: str,
    ):
        check_principal_perm(
            principal,
            dataset_version.dataset.workspace_id,
            "datasets.create_dataset_version_file",
            dataset_version,
        )

        created_by = (
            principal.real_user
            if isinstance(principal, ServicePrincipal)
            else principal
        )

        return self.create(
            dataset_version=dataset_version,
            uri=uri,
            content_type=content_type,
            created_by=created_by,
        )


class DatasetVersionFile(MetadataMixin, Base):
    uri = models.TextField(null=False, blank=False, unique=True)
    content_type = models.TextField(null=False, blank=False)
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    properties = JSONField(default=dict)
    rows = models.IntegerField(default=None, null=True)
    dataset_version = models.ForeignKey(
        DatasetVersion,
        null=False,
        blank=False,
        on_delete=models.CASCADE,
        related_name="files",
    )

    objects = DatasetVersionFileManager.from_queryset(DatasetVersionFileQuerySet)()

    def can_view_metadata(self, user: User):
        if not (
            self.dataset_version.dataset.is_public
            or user.has_perm("datasets.view_dataset_version_file", self)
        ):
            raise PermissionDenied
        return True

    def can_view_metadata_authors(self, user: User):
        return not self.dataset_version.dataset.is_visitor(user)

    def can_update_metadata(self, user: User):
        if not user.has_perm("datasets.update_dataset_version_file", self):
            raise PermissionDenied
        return True

    def can_delete_metadata(self, user: User):
        if not user.has_perm("datasets.delete_dataset_version_file", self):
            raise PermissionDenied
        return True

    @property
    def filename(self):
        return self.uri.split("/")[-1]

    @property
    def full_uri(self):
        return self.dataset_version.get_full_uri(self.uri)

    @property
    def column_names(self) -> list[str] | None:
        """Column names in file order.

        `properties` keys columns by md5 hash because the hashes prefix the column
        metadata attribute keys; most callers only need the names.
        """
        columns = self.properties.get("columns") or {}
        if not columns:
            return None
        column_order = self.properties.get("column_order") or []
        names = [columns[key] for key in column_order if key in columns]
        return names or list(columns.values())

    @cached_property
    def size(self):
        blob = get_blob(self.uri)
        if blob is None:
            return 0
        return blob.size

    def generate_metadata(self):
        from hexa.datasets.queue import dataset_file_metadata_queue, is_file_supported

        with transaction.atomic():
            if is_file_supported(self.filename):
                DatasetFileSample.objects.update_or_create(
                    dataset_version_file=self,
                    defaults={
                        "sample": [],
                        "status": DatasetFileSample.STATUS_PROCESSING,
                        "status_reason": None,
                    },
                )

            dataset_file_metadata_queue.enqueue(
                "generate_file_metadata",
                {
                    "file_id": str(self.id),
                },
            )

    class Meta:
        ordering = ["uri"]


class DataframeJsonEncoder(DjangoJSONEncoder):
    def encode(self, obj):
        # Recursively replace NaN with None (since it's a float, it does not call 'default' method)
        def custom_encoding(item):
            SKIPPED_FIELD = "<SKIPPED_BYTES>"

            if isinstance(item, np.ndarray):
                # Parquet list/array columns land here as numpy arrays, which the
                # JSON encoder cannot handle; tolist() also unwraps nested scalars
                return [custom_encoding(element) for element in item.tolist()]
            elif isinstance(item, np.generic):
                return custom_encoding(item.item())
            elif isinstance(item, float) and math.isnan(item):
                return None
            elif isinstance(item, dict):
                return {key: custom_encoding(value) for key, value in item.items()}
            elif isinstance(item, list):
                return [custom_encoding(element) for element in item]
            elif isinstance(item, bytes):
                return SKIPPED_FIELD
            return item

        # Preprocess the object to replace NaN values with None and encode bytes to base64
        obj = custom_encoding(obj)
        # Use the superclass's encode method to serialize the preprocessed object
        return super().encode(obj)


class DatasetFileSample(Base):
    class Meta:
        ordering = ["-created_at"]

    STATUS_PROCESSING = "PROCESSING"
    STATUS_FAILED = "FAILED"
    STATUS_FINISHED = "FINISHED"

    STATUS_CHOICES = [
        (STATUS_PROCESSING, _("Processing")),
        (STATUS_FAILED, _("Failed")),
        (STATUS_FINISHED, _("Finished")),
    ]
    sample = JSONField(
        blank=True,
        default=list,
        null=True,
        encoder=DataframeJsonEncoder,
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_PROCESSING,
    )
    status_reason = models.TextField(blank=True, null=True)
    dataset_version_file = models.OneToOneField(
        DatasetVersionFile,
        null=False,
        blank=False,
        on_delete=models.CASCADE,
        related_name="sample_entry",
    )

    @property
    def ordered_sample(self):
        """Sample rows with their keys in file order.

        jsonb does not preserve key order, so stored rows come back with keys sorted
        by Postgres. Columns the profiling could not handle are kept at the end so
        the sample never loses data.
        """
        columns = self.dataset_version_file.column_names
        if not columns or not isinstance(self.sample, list):
            return self.sample
        return [
            self._order_row(row, columns) if isinstance(row, dict) else row
            for row in self.sample
        ]

    @staticmethod
    def _order_row(row: dict, columns: list[str]) -> dict:
        ordered = {name: row[name] for name in columns if name in row}
        ordered.update({key: value for key, value in row.items() if key not in ordered})
        return ordered


class DatasetLinkQuerySet(BaseQuerySet):
    @staticmethod
    def optimize_query(qs: models.QuerySet) -> models.QuerySet:
        links_prefetch = Prefetch(
            "dataset__links",
            queryset=DatasetLink.objects.select_related(
                "workspace", "workspace__organization"
            ),
        )

        return qs.select_related(
            "dataset",
            "dataset__workspace",
            "dataset__workspace__organization",
            "dataset__created_by",
            "workspace",
        ).prefetch_related("dataset__versions", links_prefetch)

    def filter_for_workspaces(
        self, workspaces, pinned=None, query=None, principal=None
    ):
        """
        Get dataset links for given workspaces.
        Returns one link per dataset.

        Args:
            workspaces: QuerySet or list of Workspace objects
            pinned: Optional boolean to filter by pinned status
            query: Optional search query for dataset name/description/slug
            principal: The caller; when an AI, datasets owned by workspaces that
                block AI are left out even when shared into the given workspaces

        Returns
        -------
            QuerySet of DatasetLink objects
        """
        workspace_ids = [w.id for w in workspaces]

        if not workspace_ids:
            return DatasetLink.objects.none()

        permission_query = Q(workspace__id__in=workspace_ids) | Q(
            dataset__visibility__in=ORGANIZATION_WIDE_VISIBILITIES,
            dataset__workspace__organization__workspaces__id__in=workspace_ids,
        )

        qs = self.filter(permission_query).exclude_ai_blocked(
            principal, "dataset__workspace"
        )

        if query is not None:
            qs = qs.filter(
                Q(dataset__name__icontains=query)
                | Q(dataset__description__icontains=query)
                | Q(dataset__slug__icontains=query)
            )

        if pinned is not None:
            qs = qs.filter(is_pinned=pinned)

        qs = (
            self.optimize_query(qs)
            .order_by("-dataset__updated_at", "dataset_id")
            .distinct("dataset__updated_at", "dataset_id")
        )
        return qs

    def filter_for_user(self, user: AnonymousUser | UserInterface) -> models.QuerySet:
        from hexa.workspaces.models import Workspace

        accessible_workspaces = Workspace.objects.filter_for_user(user)
        accessible_organizations = Organization.objects.filter_for_user(
            user, direct_membership_only=True
        )
        return self.optimize_query(
            self.filter(
                Q(workspace__in=accessible_workspaces)
                | Q(
                    dataset__visibility__in=ORGANIZATION_WIDE_VISIBILITIES,
                    dataset__workspace__organization__in=accessible_organizations,
                )
            )
            .exclude_ai_blocked(user, "dataset__workspace")
            .distinct()
        )


class DatasetLink(Base):
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="links")
    workspace = models.ForeignKey(
        "workspaces.Workspace",
        on_delete=models.CASCADE,
        related_name="+",
    )
    is_pinned = models.BooleanField(default=False, null=False, blank=False)

    objects = DatasetLinkQuerySet.as_manager()

    def delete_if_has_perm(self, *, principal: User):
        if not principal.has_perm("datasets.delete_dataset_link", self):
            raise PermissionDenied
        self.delete()

    class Meta:
        unique_together = ("dataset", "workspace")


class BaseJobWithRetry(BaseJob):
    retry_count = models.IntegerField(default=0)
    max_retries = models.IntegerField(default=10)

    class Meta:
        abstract = True


class DatasetFileMetadataJob(BaseJob):
    class Meta:
        db_table = "datasets_filemetadata_job"
