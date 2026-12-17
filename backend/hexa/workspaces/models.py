import hashlib
import re
import secrets
import string
import typing
import uuid

import stringcase
from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import RegexValidator, validate_slug
from django.db import models
from django.db.models import Count, Max, Q, Sum
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.regex_helper import _lazy_re_compile
from django.utils.translation import gettext_lazy as _
from django_countries.fields import Country, CountryField
from slugify import slugify

from hexa.core.models import Base, Invitation, InvitationManager
from hexa.core.models.base import BaseQuerySet
from hexa.core.models.cryptography import EncryptedTextField
from hexa.databases.api import (
    create_database,
    get_db_server_credentials,
    load_database_sample_data,
    update_database_password,
)
from hexa.datasets.models import Dataset
from hexa.files import storage
from hexa.security_events.api import record
from hexa.security_events.models import SecurityEventType
from hexa.user_management.models import (
    Organization,
    OrganizationInvitation,
    OrganizationMembershipRole,
    OrganizationSubscription,
    ServicePrincipal,
    User,
    UserInterface,
    is_non_personal_principal,
)


class AlreadyExists(Exception):
    pass


class WorkspacesLimitReached(Exception):
    pass


def make_random_password(
    length=10, allowed_chars="abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
):
    return "".join(secrets.choice(allowed_chars) for i in range(length))


def create_workspace_slug(name):
    suffix = ""
    while True:
        slug = slugify(name[: 63 - len(suffix)] + suffix)
        if not Workspace.objects.filter(slug=slug).exists():
            return slug
        suffix = "-" + secrets.token_hex(3)


def generate_database_name():
    db_name = get_random_string(1, string.ascii_lowercase) + get_random_string(
        15, allowed_chars=string.ascii_lowercase + string.digits
    )

    return db_name


# ease patching
def load_bucket_sample_data(bucket_name):
    storage.load_bucket_sample_data(bucket_name)


validate_workspace_slug = RegexValidator(
    _lazy_re_compile(r"^[-a-z0-9]+\Z"),
    # Translators: "letters" means latin letters: a-z.
    _("Enter a valid “slug” consisting of letters, numbers or hyphens."),
    "invalid",
)


def create_workspace_bucket(workspace_slug: str):
    suffix = ""
    while True:
        try:
            # Bucket names must be unique across all of Google Cloud, so we add a suffix to the workspace slug
            # When separated by a dot, each segment can be up to 63 characters long
            return storage.create_bucket(
                f"{(settings.WORKSPACE_BUCKET_PREFIX + workspace_slug)[: 63 - len(suffix)]}{suffix}",
                labels={"hexa_workspace": workspace_slug},
            )
        except storage.exceptions.AlreadyExists:
            suffix = "-" + get_random_string(
                4, allowed_chars=string.ascii_lowercase + string.digits
            )
            continue


class WorkspaceManager(models.Manager):
    def create_if_has_perm(
        self,
        principal: User,
        name: str,
        organization: Organization,
        description: str | None = None,
        countries: typing.Sequence[Country] | None = None,
        load_sample_data: bool = False,
        configuration: dict | None = None,
    ):
        if not principal.has_perm("user_management.create_workspace", organization):
            raise PermissionDenied

        if organization.is_workspaces_limit_reached():
            raise WorkspacesLimitReached

        slug = create_workspace_slug(name)
        create_kwargs = {
            "name": name,
            "description": description,
            "slug": slug,
            "created_by": principal,
            "organization": organization,
        }
        if countries is not None:
            create_kwargs["countries"] = countries
        if description is None:
            create_kwargs["description"] = DEFAULT_WORKSPACE_DESCRIPTION.format(
                workspace_name=name, workspace_slug=slug
            )
        if configuration is not None:
            create_kwargs["configuration"] = configuration

        db_password = make_random_password(length=16)
        db_ro_password = make_random_password(length=16)
        db_name = generate_database_name()
        create_kwargs["db_password"] = db_password
        create_kwargs["db_ro_password"] = db_ro_password
        create_kwargs["db_name"] = db_name
        create_database(db_name, db_password, db_ro_password)

        bucket_name = create_workspace_bucket(slug)
        create_kwargs["bucket_name"] = bucket_name

        if load_sample_data:
            load_database_sample_data(db_name, db_password)
            load_bucket_sample_data(bucket_name)

        workspace = self.create(**create_kwargs)

        WorkspaceMembership.objects.create(
            user=principal, workspace=workspace, role=WorkspaceMembershipRole.ADMIN
        )

        return workspace


class WorkspaceQuerySet(BaseQuerySet):
    def filter_for_user(
        self,
        user: AnonymousUser | UserInterface,
        *,
        include_archived: bool = False,
    ) -> models.QuerySet:
        if not user.is_authenticated:
            return self.none()

        # A service principal that also subclasses User (PrivateWebappUser, MCPUser)
        # falls through to the User branch below, where its own workspaces are
        # intersected with the person's memberships: it can narrow their access,
        # never widen it. One that doesn't (PipelineRunUser) replaces it.
        if is_non_personal_principal(user):
            qs = self.filter(pk__in=user.workspace_ids)
        elif isinstance(user, User):
            qs = (
                self.all()
                if user.is_superuser
                else self.filter(
                    Q(workspacemembership__user=user)
                    | Q(
                        organization__organizationmembership__user=user,
                        organization__organizationmembership__role__in=[
                            OrganizationMembershipRole.OWNER,
                            OrganizationMembershipRole.ADMIN,
                        ],
                    )
                ).distinct()
            )
            if isinstance(user, ServicePrincipal):
                qs = qs.filter(pk__in=user.workspace_ids)
        else:
            raise NotImplementedError(
                f"WorkspaceQuerySet.filter_for_user has no dispatch for principal "
                f"type {type(user).__name__}"
            )
        return qs if include_archived else qs.filter(archived=False)

    def filter_by_tags(self, tags) -> models.QuerySet:
        if not tags:
            return self.none()
        return self.filter(tags__in=tags).distinct()

    def filter_by_query(self, query: str) -> models.QuerySet:
        """Match the free-text search against the workspace name and its tag names."""
        if not query:
            return self
        return self.filter(
            Q(name__icontains=query) | Q(tags__name__icontains=query)
        ).distinct()

    def filter_for_workspace_slugs(
        self,
        user: AnonymousUser | UserInterface,
        workspace_slugs: list[str],
    ) -> models.QuerySet:
        if not user.is_authenticated:
            return self.none()

        if user.is_superuser:
            return self.filter(slug__in=workspace_slugs).order_by("name")

        return self.filter(
            Q(workspacemembership__user=user, slug__in=workspace_slugs),
            Q(archived=False),
        ).order_by("name")


class Workspace(Base):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.TextField()
    slug = models.CharField(
        max_length=63,
        null=False,
        editable=False,
        validators=[validate_workspace_slug],
        unique=True,
    )
    description = models.TextField(blank=True)
    members = models.ManyToManyField(User, through="WorkspaceMembership")
    countries = CountryField(multiple=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        "user_management.User",
        null=True,
        on_delete=models.SET_NULL,
        related_name="workspace_created_by",
    )

    db_name = models.CharField(null=False, unique=True, max_length=63)
    db_password = EncryptedTextField(null=False)
    db_ro_password = EncryptedTextField(null=False)
    bucket_name = models.TextField(
        null=True,
    )
    archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    docker_image = models.TextField(blank=True, default="")
    datasets = models.ManyToManyField(
        Dataset, through="datasets.DatasetLink", related_name="+"
    )
    organization = models.ForeignKey(
        "user_management.Organization",
        on_delete=models.PROTECT,
        related_name="workspaces",
    )
    configuration = models.JSONField(
        default=dict,
        blank=True,
        help_text="Custom configuration properties for the workspace as key-value pairs",
    )
    tags = models.ManyToManyField("tags.Tag", blank=True, related_name="workspaces")
    public_files_enabled = models.BooleanField(default=False)
    ai_enabled = models.BooleanField(default=True)

    objects = WorkspaceManager.from_queryset(WorkspaceQuerySet)()

    @property
    def db_host(self):
        if settings.OVERRIDE_WORKSPACES_DATABASE_HOST:
            return settings.OVERRIDE_WORKSPACES_DATABASE_HOST

        return f"{self.slug}.{settings.WORKSPACES_DATABASE_PROXY_HOST}"

    @property
    def db_port(self):
        return get_db_server_credentials()["port"]

    @property
    def db_url(self):
        return f"postgresql://{self.db_name}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    @property
    def db_ro_username(self):
        """Read-only database role name (derived from db_name)."""
        return f"{self.db_name}_ro"

    @property
    def db_ro_url(self):
        """Connection URL for read-only access."""
        return f"postgresql://{self.db_ro_username}:{self.db_ro_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    @property
    def current_subscription(self) -> OrganizationSubscription | None:
        return self.organization.current_subscription

    @classmethod
    def preload_memberships(
        cls,
        user: AnonymousUser | UserInterface,
        workspaces: typing.Iterable["Workspace"],
    ) -> None:
        """Load the memberships of a user in several workspaces in a single query.

        `get_membership` reads them back from the workspace instances, so the
        memberships live exactly as long as the workspaces they were loaded with.
        """
        if not isinstance(user, User) or not user.is_authenticated:
            return

        workspaces = list(workspaces)
        memberships = {
            membership.workspace_id: membership
            for membership in WorkspaceMembership.objects.filter(
                user=user, workspace__in=workspaces
            ).defer("access_token")
        }
        for workspace in workspaces:
            workspace._preloaded_membership = (user.pk, memberships.get(workspace.id))

    def get_membership(
        self, user: AnonymousUser | UserInterface
    ) -> "WorkspaceMembership | None":
        """Return the membership of a user in this workspace, or None if they have none.

        None is also the answer for principals that cannot hold a membership at all
        (anonymous users, service principals): their access, when they have any, is
        implicit. `preload_memberships` turns repeated calls over a page of workspaces
        into a single query.
        """
        if not isinstance(user, User) or not user.is_authenticated:
            return None

        preloaded_for_user_id, membership = getattr(
            self, "_preloaded_membership", (None, None)
        )
        if preloaded_for_user_id == user.pk:
            return membership

        return (
            self.workspacemembership_set.filter(user=user)
            # access_token is a secret, only ever read through generateWorkspaceToken
            .defer("access_token")
            .first()
        )

    def update_if_has_perm(self, *, principal: User, **kwargs):
        if not principal.has_perm("workspaces.update_workspace", self):
            raise PermissionDenied

        for key in [
            "name",
            "slug",
            "countries",
            "description",
            "docker_image",
            "configuration",
        ]:
            if key in kwargs:
                setattr(self, key, kwargs[key])

        if "tags" in kwargs:
            if not principal.has_perm("workspaces.manage_tags", self):
                raise PermissionDenied
            self.tags.set(kwargs["tags"])

        # Only an actual change is checked, so that a form sending back the current value
        # can still be saved by members who cannot manage public files.
        if (
            "public_files_enabled" in kwargs
            and kwargs["public_files_enabled"] != self.public_files_enabled
        ):
            if not principal.has_perm("workspaces.manage_public_files", self):
                raise PermissionDenied
            self.public_files_enabled = kwargs["public_files_enabled"]

        if "ai_enabled" in kwargs and kwargs["ai_enabled"] != self.ai_enabled:
            if not principal.has_perm("workspaces.manage_ai", self):
                raise PermissionDenied
            self.ai_enabled = kwargs["ai_enabled"]

        return self.save()

    def delete_if_has_perm(self, *, principal: User):
        if not principal.has_perm("workspaces.delete_workspace", self):
            raise PermissionDenied
        # TODO: clarify workspace deletion workflow - buckets and the database are not deleted for now
        #  until we decide, just rotate passwords to prevent access
        self.generate_new_database_password(principal=principal)
        self.generate_new_database_ro_password(principal=principal)
        self.delete()

    def archive_if_has_perm(self, *, principal: User):
        if not principal.has_perm(
            "user_management.archive_workspace", self.organization
        ):
            raise PermissionDenied
        if not principal.has_perm("workspaces.archive_workspace", self):
            raise PermissionDenied
        self.generate_new_database_password(principal=principal)
        self.generate_new_database_ro_password(principal=principal)
        self.archived = True
        self.archived_at = timezone.now()
        self.save()

    def generate_new_database_password(self, *, principal: User):
        if not principal.has_perm("workspaces.update_workspace", self):
            raise PermissionDenied

        new_password = make_random_password(length=16)
        update_database_password(self.db_name, new_password)

        setattr(self, "db_password", new_password)
        self.save()
        record(SecurityEventType.DATABASE_PASSWORD_ROTATED, workspace=self, role="rw")

    def generate_new_database_ro_password(self, *, principal: User):
        if not principal.has_perm("workspaces.update_workspace", self):
            raise PermissionDenied

        new_password = make_random_password(length=16)
        update_database_password(self.db_ro_username, new_password)

        self.db_ro_password = new_password
        self.save()
        record(SecurityEventType.DATABASE_PASSWORD_ROTATED, workspace=self, role="ro")


class WorkspaceMembershipQuerySet(BaseQuerySet):
    def filter_for_user(self, user: AnonymousUser | UserInterface) -> models.QuerySet:
        return self.filter(workspace__in=Workspace.objects.filter_for_user(user))


class WorkspaceMembershipRole(models.TextChoices):
    ADMIN = "ADMIN", _("Admin")
    EDITOR = "EDITOR", _("Editor")
    VIEWER = "VIEWER", _("Viewer")


class WorkspaceMembershipManager(models.Manager):
    def create_if_has_perm(
        self,
        principal: User,
        *,
        workspace: Workspace,
        user: User,
        role: WorkspaceMembershipRole,
    ):
        if not principal.has_perm("workspaces.manage_members", workspace):
            raise PermissionDenied

        if WorkspaceMembership.objects.filter(user=user, workspace=workspace).exists():
            raise AlreadyExists(
                f"Already got a membership for user {user.id} and workspace {workspace.name}"
            )

        workspace_membership = self.create(
            user=user,
            workspace=workspace,
            role=role,
        )
        return workspace_membership


def build_notebooks_server_hash(workspace_id, user_id) -> str:
    return hashlib.blake2s(
        f"{workspace_id}_{user_id}".encode(), digest_size=16
    ).hexdigest()


class WorkspaceMembership(models.Model):
    class Meta:
        constraints = [
            models.UniqueConstraint(
                "workspace",
                "user",
                name="workspace_membership_unique_workspace_user",
            )
        ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
    )
    user = models.ForeignKey(
        "user_management.User",
        on_delete=models.CASCADE,
    )
    role = models.CharField(choices=WorkspaceMembershipRole.choices, max_length=50)
    notebooks_server_hash = models.TextField(
        blank=True,
        unique=True,
        help_text="Can be used to identify a notebook server for a given user and workspace (will be generated automatically)",
        editable=False,
    )
    access_token = models.TextField(
        max_length=50,
        blank=True,
        unique=True,
        help_text="Access token that can be used to interact with the OpenHEXA API (will be generated automatically, set to empty to regenerate a new token)",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    objects = WorkspaceMembershipManager.from_queryset(WorkspaceMembershipQuerySet)()

    def save(self, *args, **kwargs):
        if self.notebooks_server_hash == "":
            self.notebooks_server_hash = build_notebooks_server_hash(
                self.workspace_id, self.user_id
            )

        if self.access_token == "":
            self.access_token = str(uuid.uuid4())

        super().save(*args, **kwargs)

    def update_if_has_perm(self, *, principal: User, role: WorkspaceMembershipRole):
        if not principal.has_perm("workspaces.manage_members", self.workspace):
            raise PermissionDenied
        # user cannot update his role
        if principal.id == self.user.id:
            raise PermissionDenied

        self.role = role
        return self.save()

    def delete_if_has_perm(self, *, principal: User):
        if not principal.has_perm("workspaces.manage_members", self.workspace):
            raise PermissionDenied
        # user cannot delete his membership
        if principal.id == self.user.id:
            raise PermissionDenied

        return self.delete()


class WorkspaceInvitationStatus(models.TextChoices):
    PENDING = "PENDING"
    DECLINED = "DECLINED"
    ACCEPTED = "ACCEPTED"


class WorkspaceInvitationQuerySet(BaseQuerySet):
    def filter_for_user(self, user: AnonymousUser | UserInterface) -> models.QuerySet:
        return self.filter(workspace__in=Workspace.objects.filter_for_user(user))


class WorkspaceInvitationManager(InvitationManager):
    def create_if_has_perm(
        self,
        principal: User,
        *,
        workspace: Workspace,
        email: string,
        role: WorkspaceMembershipRole,
        language: str | None = None,
    ):
        if not principal.has_perm("workspaces.manage_members", workspace):
            raise PermissionDenied

        return self.create(
            email=email,
            workspace=workspace,
            role=role,
            language=language or principal.language,
            invited_by=principal,
        )


class WorkspaceInvitation(Invitation):
    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
    )
    invited_by = models.ForeignKey(
        "user_management.User",
        null=True,
        on_delete=models.SET_NULL,
    )
    role = models.CharField(choices=WorkspaceMembershipRole.choices, max_length=50)
    status = models.CharField(
        max_length=50,
        choices=WorkspaceInvitationStatus.choices,
        default=WorkspaceInvitationStatus.PENDING,
    )

    objects = WorkspaceInvitationManager.from_queryset(WorkspaceInvitationQuerySet)()

    def delete_if_has_perm(self, principal: User):
        if not principal.has_perm("workspaces.manage_members", self.workspace):
            raise PermissionDenied

        return self.delete()

    def get_tracking_properties(self) -> dict:
        return {
            "workspace": self.workspace.slug,
            "invitee_email": self.email,
            "invitee_role": self.role,
            "status": self.status,
        }

    def accept(self, user: User):
        """Accept the invitation and create workspace membership."""
        # get_or_create in case the user is already a member
        WorkspaceMembership.objects.get_or_create(
            workspace=self.workspace,
            user=user,
            defaults={"role": self.role},
        )
        self.status = WorkspaceInvitationStatus.ACCEPTED
        self.save()


class InvalidConnectionProxy(ValidationError):
    """The proxy settings do not match the fields of their connection."""


class ConnectionQuerySet(BaseQuerySet):
    def filter_for_user(self, user: AnonymousUser | UserInterface) -> models.QuerySet:
        return self.filter(workspace__in=Workspace.objects.filter_for_user(user))


class ConnectionManager(models.Manager):
    def create_if_has_perm(
        self,
        principal: User,
        workspace: Workspace,
        name,
        fields=None,
        slug=None,
        proxy=None,
        **kwargs,
    ):
        if not principal.has_perm("workspaces.create_connection", workspace):
            raise PermissionDenied

        # Check if the slug does not already exist
        if not slug:
            slug = slugify(name)[:40].rstrip("-")

        if self.filter(workspace=workspace, slug=slug).exists():
            # If the slug already exists, we add a random string to it
            slug = f"{slug}-{uuid.uuid4().hex[:4]}"

        connection = Connection(
            workspace=workspace, user=principal, name=name, slug=slug, **kwargs
        )
        connection.full_clean()
        connection.save()
        if fields is not None:
            connection.set_fields(principal, fields)
        if proxy is not None:
            connection.set_proxy(proxy)

        return connection


class ConnectionType(models.TextChoices):
    S3 = "S3", _("S3 Bucket")
    GCS = "GCS", _("GCS Bucket")
    POSTGRESQL = "POSTGRESQL", _("PostgreSQL DB")
    CUSTOM = "CUSTOM", _("Custom")
    DHIS2 = "DHIS2", _("DHIS2 Instance")
    IASO = "IASO", _("IASO Instance")


class Connection(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        Workspace, on_delete=models.CASCADE, related_name="connections"
    )
    user = models.ForeignKey(
        "user_management.User",
        on_delete=models.CASCADE,
    )
    name = models.CharField(max_length=255, null=False)
    slug = models.CharField(max_length=100, null=False, validators=[validate_slug])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    description = models.TextField(blank=True)
    connection_type = models.TextField(
        choices=ConnectionType.choices, max_length=32, null=False
    )

    objects = ConnectionManager.from_queryset(ConnectionQuerySet)()

    def __str__(self) -> str:
        return self.slug

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                "workspace",
                "slug",
                name="connection_unique_workspace_connection_slug",
            )
        ]

    def set_fields(self, user: User, fields: list[dict]):
        fields_map = {str(f.code): f for f in self.fields.all()}
        for field in fields:
            if field["code"] not in fields_map:
                # Unknown field -> Create it
                current_field = ConnectionField(connection=self, user=user, **field)
            else:
                # Update existing field
                current_field = fields_map[field["code"]]
                for key in ["value", "secret"]:
                    if field[key] is not None:
                        setattr(current_field, key, field[key])
                del fields_map[field["code"]]
            current_field.full_clean()
            current_field.save()

        # Delete all the fields that were not given by the user
        for field_to_delete in fields_map.values():
            field_to_delete.delete()

        return

    def set_proxy(self, settings: dict | None):
        """Replace the proxy settings, or turn the proxy off with `None`."""
        if settings is None:
            ConnectionProxy.objects.filter(connection=self).delete()
            self.proxy = None
            return

        proxy = ConnectionProxy(
            connection=self, **{k: v for k, v in settings.items() if v is not None}
        )
        self._validate_proxy(proxy)
        proxy.save()

    def _proxy_target(self) -> tuple[dict[str, str], dict | None]:
        """The field values and proxy settings, which decide where proxied requests go and with which secret."""
        return (
            {f.code: f.value for f in self.fields.all()},
            ConnectionProxy.objects.filter(connection_id=self.id).values().first(),
        )

    def _validate_proxy(self, proxy: "ConnectionProxy"):
        try:
            # The connection is the primary key: an existing row is about to be replaced.
            proxy.full_clean(validate_unique=False)
        except ValidationError as e:
            raise InvalidConnectionProxy(e) from e

    def update_if_has_perm(self, principal: User, fields=None, **kwargs):
        """Update the connection. Leaving out `proxy` keeps it, `None` turns it off."""
        if not principal.has_perm("workspaces.update_connection", self):
            raise PermissionDenied

        has_proxy_settings = "proxy" in kwargs
        proxy_settings = kwargs.pop("proxy", None)
        for key in kwargs:
            setattr(self, key, kwargs[key])

        target_before = self._proxy_target()
        if fields is not None:
            self.set_fields(principal, fields)
        if has_proxy_settings:
            self.set_proxy(proxy_settings)
        elif fields is not None and hasattr(self, "proxy"):
            self._validate_proxy(self.proxy)
        # Tokens are issued to reach one API with one secret, so they end when either
        # changes. Saving the same values again, as sync scripts do on every run, keeps them.
        if self._proxy_target() != target_before:
            ConnectionProxyToken.objects.filter(proxy_id=self.id).delete()

        self.full_clean()
        return self.save()

    def delete_if_has_perm(self, principal: User):
        if not principal.has_perm("workspaces.delete_connection", self):
            raise PermissionDenied

        return self.delete()

    @property
    def env_variables(self):
        env = {f.env_key: f.value for f in self.fields.all()}

        if self.connection_type == ConnectionType.IASO:
            fields = {f.code: f.value for f in self.fields.all()}
            env.update(
                {
                    # Add "_API_URL" for backward-compatibility (we now use "_URL" but it used to be _API_URL")
                    stringcase.constcase(f"{self.slug}_api_url".lower()): fields["url"]
                }
            )
        if self.connection_type == ConnectionType.POSTGRESQL:
            fields = {f.code: f.value for f in self.fields.all()}
            env.update(
                {
                    # Add compound database URL for SQLALchemy and the like
                    stringcase.constcase(
                        f"{self.slug}_url".lower()
                    ): f"postgresql://{fields['username']}:{fields['password']}@{fields['host']}:{fields['port']}/{fields['db_name']}",
                    # Add "_DATABASE" for backward-compatibility (we now use "_DB_NAME" but it used to be _DATABASE")
                    stringcase.constcase(f"{self.slug}_database".lower()): fields[
                        "db_name"
                    ],
                }
            )
        elif self.connection_type == ConnectionType.DHIS2:
            fields = {f.code: f.value for f in self.fields.all()}
            env.update(
                {
                    # Add "_API_URL" for backward-compatibility (we now use "_URL" but it used to be _API_URL")
                    stringcase.constcase(f"{self.slug}_api_url".lower()): fields["url"]
                }
            )
        return env


class ConnectionField(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connection = models.ForeignKey(
        Connection, on_delete=models.CASCADE, related_name="fields"
    )
    user = models.ForeignKey(
        "user_management.User", on_delete=models.SET_NULL, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    code = models.CharField(
        max_length=30, blank=False, null=False, validators=[validate_slug]
    )
    value = EncryptedTextField(blank=True)
    secret = models.BooleanField(default=False)

    @property
    def env_key(self):
        return stringcase.constcase(f"{self.connection.slug}_{self.code}".lower())

    class Meta:
        unique_together = [["connection", "code"]]
        ordering = ("created_at",)


class ConnectionProxy(models.Model):
    """How to call the API of a custom connection on behalf of users, see `connection_proxy`.

    A connection has no proxy until an editor says which of its fields hold the URL and
    the secret: custom fields have free names, and guessing could send a secret anywhere.
    """

    class AuthScheme(models.TextChoices):
        BEARER = "BEARER"
        BASIC = "BASIC"
        HEADER = "HEADER"

    connection = models.OneToOneField(
        Connection, on_delete=models.CASCADE, primary_key=True, related_name="proxy"
    )
    url_field = models.CharField(max_length=30)
    secret_field = models.CharField(max_length=30)
    auth_scheme = models.CharField(max_length=10, choices=AuthScheme.choices)
    # Only for BASIC
    username_field = models.CharField(max_length=30, blank=True)
    # Only for HEADER
    header_name = models.CharField(
        max_length=100,
        blank=True,
        validators=[RegexValidator(r"^[A-Za-z0-9-]+\Z")],
    )
    read_only = models.BooleanField(default=False)

    # They decide where the request goes or how it is framed
    FORBIDDEN_HEADERS = {
        "connection",
        "content-length",
        "content-type",
        "cookie",
        "host",
        "te",
        "trailer",
        "transfer-encoding",
        "upgrade",
    }

    def clean(self):
        if self.connection.connection_type != ConnectionType.CUSTOM:
            raise ValidationError("Only custom connections can have a proxy.")

        is_secret = {f.code: f.secret for f in self.connection.fields.all()}
        # Users can read the URL, so they can see where their requests go.
        if is_secret.get(self.url_field) is not False:
            raise ValidationError({"url_field": "It must be a non-secret field."})
        if not is_secret.get(self.secret_field):
            raise ValidationError({"secret_field": "It must be a secret field."})
        if (
            self.auth_scheme == self.AuthScheme.BASIC
            and self.username_field not in is_secret
        ):
            raise ValidationError({"username_field": "It must be an existing field."})
        if self.auth_scheme == self.AuthScheme.HEADER and (
            not self.header_name or self.header_name.lower() in self.FORBIDDEN_HEADERS
        ):
            raise ValidationError({"header_name": "This header cannot be used."})


class ConnectionProxyToken(models.Model):
    """A token to call the proxy of a connection as a user. Only its hash is stored.

    Revoking a token deletes it, and so does turning the proxy off. Expired tokens are
    deleted when new ones are issued.
    """

    class Meta:
        indexes = [models.Index(fields=["expires_at"])]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    proxy = models.ForeignKey(
        ConnectionProxy, on_delete=models.CASCADE, related_name="tokens"
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    @staticmethod
    def hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode()).hexdigest()


class ConnectionProxyUsage(models.Model):
    """The calls a user made through the proxy of a connection in the current minute.

    One row per user and connection, reset when a new minute starts, so the table does
    not grow with the number of calls.
    """

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["proxy", "user"], name="unique_connection_proxy_usage"
            )
        ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    proxy = models.ForeignKey(
        ConnectionProxy, on_delete=models.CASCADE, related_name="usages"
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    window_start = models.DateTimeField()
    count = models.PositiveIntegerField()


DEFAULT_WORKSPACE_DESCRIPTION = """# {workspace_name}

Welcome to your new workspace "{workspace_name}"!

You are currently viewing the homepage of your workspace. This page can be edited by workspace administrators and
editors simply by clicking the **Edit** button on the top-right corner of this screen.

This page must be formatted using [Markdown syntax](https://www.markdownguide.org/cheat-sheet/).

This page is meant to serve as the landing page of your projet. You can use it to document to document your project, by:

- Adding a few words of introduction to **describe the purpose of your workspace**
- Explaining **what data** resides in this workspace and **how this data is being used**
- Documenting the main **data pipelines** of the workspace
- Add **external links** to visualization dashboards related to this workspace

## Where to go from here?

Now that your workspace has been created, you can (depending on your privileges):

- Manage the [workspace files](/workspaces/{workspace_slug}/files)
- Browse the [workspace database](/workspaces/{workspace_slug}/databases)
- Create and run code [notebooks](/workspaces/{workspace_slug}/notebooks)
- Monitor and launch [data pipelines](/workspaces/{workspace_slug}/pipelines)
- Manage users and permissions [notebooks](/workspaces/{workspace_slug}/settings)"""

_DEFAULT_WORKSPACE_DESCRIPTION_RE = re.compile(
    re.escape(DEFAULT_WORKSPACE_DESCRIPTION.strip())
    .replace(re.escape("{workspace_name}"), ".+")
    .replace(re.escape("{workspace_slug}"), ".+")
)


def is_default_workspace_description(description: str | None) -> bool:
    """Whether a description is still the untouched boilerplate created with the workspace.

    The placeholders are matched as wildcards so that a workspace renamed after its
    creation is still recognized, while any edit to the surrounding text makes the
    description count as authored by the workspace admins.
    """
    return bool(
        _DEFAULT_WORKSPACE_DESCRIPTION_RE.fullmatch((description or "").strip())
    )


class OrganizationWorkspaceInvitation(Base):
    """
    Represents a workspace invitation within an organization invitation.
    """

    organization_invitation = models.ForeignKey(
        OrganizationInvitation,
        on_delete=models.CASCADE,
        related_name="workspace_invitations",
    )
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    role = models.CharField(choices=WorkspaceMembershipRole.choices, max_length=50)

    class Meta:
        unique_together = ("organization_invitation", "workspace")

    @classmethod
    def create_invitations_for_organization_invitation(
        cls, organization_invitation, workspace_invitations
    ):
        """
        Creates workspace invitations for an organization invitation.
        """
        for ws_invitation in workspace_invitations:
            try:
                workspace = Workspace.objects.get(
                    slug=ws_invitation["workspace_slug"],
                    organization=organization_invitation.organization,
                    archived=False,
                )
                cls.objects.create(
                    organization_invitation=organization_invitation,
                    workspace=workspace,
                    role=ws_invitation["role"],
                )
            except Workspace.DoesNotExist:
                continue


class TokenScopeVerdict(models.TextChoices):
    """Scope reached by a token-authenticated request.

    ``CROSS_REACHABLE`` is distinct from ``OUT_OF_SCOPE``: an org-shared dataset or
    a dataset link is reachable *through* the token's workspace even if outside it.
    This will keep working once tokens are scoped, but it gives as extra visibility
    on how the tokens are used.
    TODO (HEXA-1775): Remove once the analysis has been done
    """

    IN_SCOPE = "IN_SCOPE", _("In scope")
    CROSS_REACHABLE = "CROSS_REACHABLE", _("Reachable from the token's workspace")
    OUT_OF_SCOPE = "OUT_OF_SCOPE", _("Out of scope")


class WorkspaceTokenUsageQuerySet(models.QuerySet):
    # Identity tokens are minted per notebook session and membership tokens are one per
    # membership, so a token is counted by what it was issued for rather than its fingerprint.
    TOKEN = ("token_type", "user", "workspace")

    def scope_summary(self, top: int = 10) -> dict:
        """Headline numbers and the top breaking tokens of the audit."""
        out_of_scope = Q(verdict=TokenScopeVerdict.OUT_OF_SCOPE)
        tokens = (
            self.order_by()
            .values(*self.TOKEN)
            .annotate(
                request_count=Count("id"),
                out_of_scope_count=Count("id", filter=out_of_scope),
                cross_reachable_count=Count(
                    "id", filter=Q(verdict=TokenScopeVerdict.CROSS_REACHABLE)
                ),
            )
        )
        summary = tokens.aggregate(
            tokens=Count("request_count"),
            breaking=Count("request_count", filter=Q(out_of_scope_count__gt=0)),
            reaching=Count(
                "request_count",
                filter=Q(out_of_scope_count=0, cross_reachable_count__gt=0),
            ),
            requests=Sum("request_count", default=0),
            out_of_scope_requests=Sum("out_of_scope_count", default=0),
        )
        summary["top_breaking"] = (
            self.filter(out_of_scope)
            .values(*self.TOKEN, "user__email", "workspace__slug")
            .annotate(requests=Count("id"), last_seen=Max("created_at"))
            .order_by("-requests")[:top]
        )
        return summary


class WorkspaceTokenUsage(Base):
    """One row per workspace-token GraphQL request.

    Answers: "how many tokens would break if we scoped them?"
    TODO (HEXA-1775): Remove once the analysis has been done
    """

    class Meta:
        indexes = [
            models.Index(fields=["created_at", "verdict"]),
            models.Index(fields=["token_fingerprint"]),
        ]

    token_fingerprint = models.CharField(max_length=32)
    token_type = models.CharField(max_length=20)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="+")
    verdict = models.CharField(max_length=20, choices=TokenScopeVerdict.choices)
    root_fields = models.JSONField(default=list)
    foreign_workspaces = models.JSONField(default=dict)
    client = models.TextField(blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)

    objects = WorkspaceTokenUsageQuerySet.as_manager()

    def __str__(self):
        return f"{self.token_fingerprint} {self.verdict}"
