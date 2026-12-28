from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser, AnonymousUser
from django.contrib.auth.models import UserManager as BaseUserManager
from django.contrib.contenttypes.fields import GenericRelation
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models
from django.db.models import EmailField, Q, Sum
from django.utils import timezone
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _
from django_countries.fields import CountryField
from slugify import slugify

from hexa.core.models import Base, Invitation, InvitationManager
from hexa.core.models.base import BaseQuerySet
from hexa.core.models.cryptography import EncryptedTextField
from hexa.core.models.soft_delete import (
    DefaultSoftDeletedManager,
    IncludeSoftDeletedManager,
    SoftDeletedModel,
    SoftDeleteQuerySet,
)
from hexa.git.forgejo import get_forgejo_client


class UsersLimitReached(Exception):
    pass


class UserManager(BaseUserManager):
    """
    Custom user model manager where email is the unique identifiers
    for authentication instead of usernames.
    """

    def create_user(self, email=None, password=None, **extra_fields):
        """
        Create and save a User with the given email and password.
        """
        if not email or not password:
            raise ValueError(_("Email and password must be set"))

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email=None, password=None, **extra_fields):
        """
        Create and save a SuperUser with the given email and password.
        """
        if not email or not password:
            raise ValueError(_("Email and password must be set"))

        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Superuser must have is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Superuser must have is_superuser=True."))
        return self.create_user(email, password, **extra_fields)


class UserInterface:
    is_staff = False
    is_active = False
    is_superuser = False
    is_anonymous = True

    def has_perm(self, perm, obj=None):
        raise NotImplementedError

    def get_username(self):
        raise NotImplementedError

    @property
    def is_authenticated(self):
        return False


class ServicePrincipal:
    """Marker mixin for principals that impersonate workspaces rather than
    a real user account (PipelineRunUser, PrivateWebappUser, MCPUser, AssistantUser).

    Some of them act for a person (PrivateWebappUser, MCPUser, AssistantUser are also
    Users) and must
    never reach more than that person. A filter_for_user branch that replaces
    the person's access with "everything in my workspaces" is therefore for
    non-personal principals only (see is_non_personal_principal); one acting for
    a person starts from the person's result and only narrows it to its
    workspace_ids. hexa.core.tests.test_access_ceiling checks this for every
    filter_for_user.
    """

    # Whether it also reaches what only its person can see (ex. their private queries)
    reaches_private_content = False

    @property
    def real_user(self) -> User | None:
        raise NotImplementedError

    @property
    def workspace_ids(self) -> list:
        """The workspaces this principal may reach."""
        raise NotImplementedError


class AIPrincipal(ServicePrincipal):
    """Marker mixin for principals through which an AI acts for a person (MCPUser,
    AssistantUser).

    Besides being confined to their workspaces, they never reach content owned by a
    workspace whose admins blocked AI, even when it is shared into one of their
    workspaces: see BaseQuerySet.exclude_ai_blocked.
    """

    reaches_private_content = True


class WorkspaceTokenPrincipal(ServicePrincipal):
    """Marker mixin for the principal behind a workspace token (WorkspaceTokenUser).

    It lets code that cannot import WorkspaceTokenUser recognize one.
    """

    reaches_private_content = True
    workspace = None

    @cached_property
    def refused_objects(self) -> list:
        """What permission checks refused for being outside the token's workspace."""
        return []


def is_non_personal_principal(principal) -> bool:
    """A service principal with no person behind it (ex. PipelineRunUser): it acts
    only within its workspaces and has no role of its own. PrivateWebappUser and MCPUser
    act for a person, so they are Users too.
    """
    return isinstance(principal, ServicePrincipal) and not isinstance(principal, User)


class User(AbstractUser, UserInterface):
    class Meta:
        db_table = "identity_user"
        ordering = ["last_name"]

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    username = None
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = EmailField(_("email address"), db_collation="case_insensitive", unique=True)
    language = models.CharField(max_length=10, default="en")
    analytics_enabled = models.BooleanField(default=True)

    objects = UserManager()

    @property
    def display_name(self):
        if self.first_name or self.last_name:
            return f"{self.first_name} {self.last_name}".strip()

        return self.email

    @property
    def initials(self):
        if self.first_name != "" and self.last_name != "":
            return f"{self.first_name[0]}{self.last_name[0]}".upper()

        return self.email[:2].upper()

    def has_feature_flag(self, code: str) -> bool:
        return (
            Feature.objects.are_enabled_for_user(user=self).filter(code=code).exists()
        )

    def is_member_of(self, team):
        return self.membership_set.filter(team=team).exists()

    def is_admin_of(self, team):
        return self.membership_set.filter(team=team, role=MembershipRole.ADMIN).exists()

    def is_organization_member(self, organization: Organization | None):
        """Check if user is a member of the organization (any role)"""
        return (
            organization is not None
            and self.organizationmembership_set.filter(
                organization=organization
            ).exists()
        )

    def is_organization_admin_or_owner(self, organization: Organization | None):
        """Check if user has admin or owner privileges in the organization"""
        return (
            organization is not None
            and self.organizationmembership_set.filter(
                organization=organization,
                role__in=[
                    OrganizationMembershipRole.ADMIN,
                    OrganizationMembershipRole.OWNER,
                ],
            ).exists()
        )

    def is_organization_owner(self, organization: Organization | None):
        """Check if user is an owner of the organization"""
        return (
            organization is not None
            and self.organizationmembership_set.filter(
                organization=organization,
                role=OrganizationMembershipRole.OWNER,
            ).exists()
        )

    def __str__(self):
        if self.first_name or self.last_name:
            return f"{self.first_name} {self.last_name}".strip() + f" ({self.email})"

        return self.email


class AiSettings(models.Model):
    class Meta:
        constraints = [
            models.CheckConstraint(
                name="ai_settings_enabled_requires_full_config",
                check=(
                    Q(enabled=False)
                    | Q(provider="managed")
                    | (Q(model__isnull=False) & Q(api_key__isnull=False))
                ),
            )
        ]

    class Provider(models.TextChoices):
        MANAGED = "managed", "Managed"
        ANTHROPIC = "anthropic", "Anthropic"

    class Model(models.TextChoices):
        HAIKU = "haiku", "Claude Haiku 4.5"
        OPUS = "opus", "Claude Opus 4.6"
        SONNET = "sonnet", "Claude Sonnet 4.6"

    organization = models.OneToOneField(
        "Organization",
        primary_key=True,
        null=False,
        blank=False,
        on_delete=models.CASCADE,
        related_name="ai_settings",
    )
    # Conservative defaults: nothing is auto-enabled and no managed provider is
    # assumed. The instance-type-aware defaults (managed -> on/managed) are applied
    # by Organization.ai_settings_safe and the data migration, so a self-hosted
    # instance never silently ends up on the managed provider it cannot use.
    enabled = models.BooleanField(default=False)
    provider = models.CharField(
        max_length=20, choices=Provider.choices, default=Provider.ANTHROPIC
    )
    model = models.CharField(max_length=30, choices=Model.choices, null=True)
    api_key = EncryptedTextField(max_length=255, null=True)

    @property
    def has_api_key(self) -> bool:
        return bool(self.api_key)

    @staticmethod
    def provider_choices() -> list[dict[str, str]]:
        return [
            {"value": choice[0], "label": choice[1]}
            for choice in AiSettings.Provider.choices
        ]

    @staticmethod
    def model_choices() -> list[dict[str, str]]:
        return [
            {"value": choice[0], "label": choice[1]}
            for choice in AiSettings.Model.choices
        ]

    def validate(self):
        if (
            self.enabled
            and self.provider != AiSettings.Provider.MANAGED
            and not (self.model and self.api_key)
        ):
            raise ValidationError("Incomplete config")


class OrganizationType(models.TextChoices):
    CORPORATE = "CORPORATE", _("Corporate")
    ACADEMIC = "ACADEMIC", _("Academic")
    GOVERNMENT = "GOVERNMENT", _("Government")
    NGO = "NGO", _("Non-governmental")


ORGANIZATION_SLUG_MAX_LENGTH = 40


def create_organization_slug(name, max_attempts=10):
    """Make a unique slug that is also a valid Forgejo organization name."""
    suffix = ""
    for attempt in range(max_attempts):
        slug = (
            slugify(name, max_length=ORGANIZATION_SLUG_MAX_LENGTH - len(suffix))
            + suffix
        )
        if not Organization.objects.filter(slug=slug).exists():
            return slug
        suffix = "-" + secrets.token_hex(3)
    raise ValueError(f"Could not generate a unique slug for organization '{name}'")


class OrganizationManager(DefaultSoftDeletedManager):
    def create(self, **kwargs):
        org = super().create(**kwargs)
        client = get_forgejo_client()
        client.create_organization(org.slug, org.name)
        return org


class OrganizationQuerySet(BaseQuerySet, SoftDeleteQuerySet):
    def filter_for_user(
        self,
        user: AnonymousUser | UserInterface,
        *,
        direct_membership_only: bool = False,
    ) -> models.QuerySet:
        from hexa.workspaces.models import Workspace

        if not user.is_authenticated:
            return self.none()
        if is_non_personal_principal(user):
            return self.filter(workspaces__in=Workspace.objects.filter_for_user(user))
        if user.is_superuser or user.has_perm(
            "user_management.manage_all_organizations"
        ):
            qs = self.all()
        elif direct_membership_only:
            qs = self.filter(organizationmembership__user=user)
        else:
            qs = self.filter(
                Q(organizationmembership__user=user) | Q(workspaces__members=user)
            )
        if isinstance(user, ServicePrincipal):
            qs = qs.filter(workspaces__in=Workspace.objects.filter_for_user(user))
        return qs.distinct()


class Organization(Base, SoftDeletedModel):
    class Meta:
        db_table = "identity_organization"
        permissions = [
            (
                "manage_all_organizations",
                "Can manage all organizations (create, update subscriptions)",
            ),
        ]

    organization_type = models.CharField(
        choices=OrganizationType.choices, max_length=100
    )
    name = models.CharField(max_length=200, unique=True)
    slug = models.CharField(max_length=200, unique=True, editable=False)
    short_name = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    countries = CountryField(multiple=True, blank=True)
    url = models.URLField(blank=True)
    contact_info = models.TextField(blank=True)
    logo = models.BinaryField(blank=True, null=True)
    iframe_webapps_use_play_page = models.BooleanField(
        default=False,
        help_text=(
            "Publish iframe web apps on the frontend /play page instead of their "
            "own subdomain (see https://github.com/BLSQ/openhexa-app/pull/1782)."
        ),
    )
    members = models.ManyToManyField(User, through="OrganizationMembership")

    objects = OrganizationManager.from_queryset(OrganizationQuerySet)()
    all_objects = IncludeSoftDeletedManager.from_queryset(OrganizationQuerySet)()

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = create_organization_slug(self.name)
        super().save(*args, **kwargs)

    def delete(self):
        """
        Soft delete the organization, archive the git org and archive all related workspaces.
        """
        super().delete()
        self.workspaces.filter(archived=False).update(
            archived=True, archived_at=timezone.now()
        )
        self._archive_git_org()

    def restore(self):
        """
        Restore the organization, unarchive the git org and unarchive workspaces that were archived
        at the same time as the organization deletion.
        """
        if self.deleted_at:
            time_threshold = self.deleted_at - timedelta(seconds=2)
            self.workspaces.filter(
                archived=True, archived_at__gte=time_threshold
            ).update(archived=False, archived_at=None)
        super().restore()
        self._unarchive_git_org()

    def _archive_git_org(self):
        client = get_forgejo_client()
        for repo in client.list_org_repositories(self.slug):
            client.archive_repository(self.slug, repo["name"])

    def _unarchive_git_org(self):
        client = get_forgejo_client()
        for repo in client.list_org_repositories(self.slug):
            if repo.get("archived"):
                client.unarchive_repository(self.slug, repo["name"])

    @property
    def ai_settings_safe(self) -> AiSettings:
        # Managed (hosted) instances default to the assistant being on with our
        # hosted provider; self-hosted instances start disabled until an admin
        # configures their own provider and API key.
        if settings.ASSISTANT_MANAGED:
            defaults = {"enabled": True, "provider": AiSettings.Provider.MANAGED}
        else:
            defaults = {"enabled": False, "provider": AiSettings.Provider.ANTHROPIC}
        obj, _ = AiSettings.objects.get_or_create(organization=self, defaults=defaults)
        return obj

    def filter_workspaces_for_user(self, user):
        from hexa.workspaces.models import Workspace

        return self.workspaces.filter(pk__in=Workspace.objects.filter_for_user(user))

    @property
    def active_subscription(self):
        """
        Returns the currently active subscription based on today's date.
        Returns None if no subscription exists (self-hosted mode).
        """
        today = timezone.now().date()
        return self.subscriptions.filter(
            start_date__lte=today,
            end_date__gte=today,
        ).first()

    @property
    def current_subscription(self) -> OrganizationSubscription | None:
        """
        Returns the current subscription to display and enforce limits on.
        This is either the active subscription, or the most recently expired one
        if no active subscription exists.
        Returns None if no subscription exists (self-hosted mode).
        """
        active = self.active_subscription
        if active:
            return active
        today = timezone.now().date()
        return (
            self.subscriptions.filter(
                start_date__lte=today,
                end_date__lt=today,
            )
            .order_by("-end_date")
            .first()
        )

    @property
    def upcoming_subscription(self):
        """
        Returns the next upcoming subscription (if any).
        Used for downgrades that take effect at end of billing period.
        """
        today = timezone.now().date()
        return (
            self.subscriptions.filter(start_date__gt=today)
            .order_by("start_date")
            .first()
        )

    def get_users_count(self) -> int:
        """Count organization members."""
        return (
            self.organizationmembership_set.count()
        )  # TODO: this does not consider workspace-only users

    def get_workspaces_count(self) -> int:
        """Count active (non-archived) workspaces."""
        return self.workspaces.filter(archived=False).count()

    def get_monthly_pipeline_runs_count(self) -> int:
        """Count pipeline runs for the current calendar month, excluding skipped runs."""
        from hexa.pipelines.models import PipelineRun, PipelineRunState

        today = timezone.now().date()
        month_start = today.replace(day=1)  # TODO: should we consider start date ?
        return (
            PipelineRun.objects.filter(
                pipeline__workspace__organization=self,
                created_at__date__gte=month_start,
            )
            .exclude(state=PipelineRunState.SKIPPED)
            .count()
        )

    def get_monthly_ai_cost(self) -> float:
        """Sum AI assistant cost (USD) for the current calendar month across the organization's workspaces."""
        from hexa.assistant.models import Message

        today = timezone.now().date()
        month_start = today.replace(day=1)
        total = Message.objects.filter(
            conversation__workspace__organization=self,
            role=Message.Role.ASSISTANT,
            created_at__date__gte=month_start,
        ).aggregate(total=Sum("cost"))["total"]
        return float(round(total or 0, ndigits=2))

    @property
    def is_frozen(self) -> bool:
        subscription = self.current_subscription
        return (
            subscription is not None
            and subscription.is_expired
            and not subscription.is_in_grace_period
        )

    def is_users_limit_reached(self) -> bool:
        subscription = self.current_subscription
        if not subscription:
            return False
        return self.is_frozen or subscription.is_users_limit_reached()

    def is_workspaces_limit_reached(self) -> bool:
        subscription = self.current_subscription
        if not subscription:
            return False
        return self.is_frozen or subscription.is_workspaces_limit_reached()

    def is_pipeline_runs_limit_reached(self) -> bool:
        subscription = self.current_subscription
        if not subscription:
            return False
        return self.is_frozen or subscription.is_pipeline_runs_limit_reached()

    def is_ai_budget_limit_reached(self) -> bool:
        subscription = self.current_subscription
        if not subscription:
            return False
        return self.is_frozen or subscription.is_ai_budget_limit_reached()


class OrganizationSubscription(Base):
    """
    Stores SaaS subscription information for an organization.
    Created and managed by the Bluesquare Console via GraphQL mutations.

    An organization can have multiple subscriptions (current + pending).
    Use organization.active_subscription to get the currently active one.

    Self-hosted deployments have no subscription (active_subscription returns None).
    """

    # Default monthly AI budget, matching the "OH free trial" (oh_trial) plan.
    # Used as a fallback when no budget is provided by the Bluesquare Console.
    DEFAULT_MONTHLY_AI_BUDGET = 10

    class Meta:
        db_table = "identity_organization_subscription"
        ordering = ["-start_date"]

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    subscription_id = models.UUIDField(
        unique=True
    )  # External subscription ID from the Bluesquare Console
    plan_code = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()

    users_limit = models.PositiveIntegerField()
    workspaces_limit = models.PositiveIntegerField()
    pipeline_runs_limit = models.PositiveIntegerField()
    monthly_ai_budget = models.PositiveIntegerField()

    max_pipeline_timeout = models.PositiveIntegerField(null=True, blank=True)
    pipeline_cpu_limit = models.CharField(max_length=32, blank=True, null=True)
    pipeline_memory_limit = models.CharField(max_length=32, blank=True, null=True)
    notebook_profile = models.CharField(max_length=50, blank=True, null=True)

    @property
    def is_expired(self) -> bool:
        """Check if the subscription has expired."""
        return self.end_date < timezone.now().date()

    @property
    def is_in_grace_period(self) -> bool:
        """Check if the subscription is in the grace period after expiration."""
        if not self.is_expired:
            return False
        today = timezone.now().date()
        grace_end_date = self.end_date + timedelta(
            days=settings.SUBSCRIPTION_GRACE_PERIOD_DAYS
        )
        return today <= grace_end_date

    @property
    def is_expiring_soon(self) -> bool:
        """
        Check if the subscription ends within SUBSCRIPTION_EXPIRING_SOON_DAYS
        and no follow-up subscription has been booked yet.
        """
        if self.is_expired:
            return False
        days_left = (self.end_date - timezone.now().date()).days
        if days_left > settings.SUBSCRIPTION_EXPIRING_SOON_DAYS:
            return False
        # A renewal or plan change booked by the Console starts after this one ends.
        return not self.organization.subscriptions.filter(
            start_date__gt=self.end_date
        ).exists()

    def is_users_limit_reached(self) -> bool:
        """Check if the organization has reached its user limit."""
        return self.organization.get_users_count() >= self.users_limit

    def is_workspaces_limit_reached(self) -> bool:
        """Check if the organization has reached its workspace limit."""
        return self.organization.get_workspaces_count() >= self.workspaces_limit

    def is_pipeline_runs_limit_reached(self) -> bool:
        """Check if the organization has reached its monthly pipeline runs limit."""
        return (
            self.organization.get_monthly_pipeline_runs_count()
            >= self.pipeline_runs_limit
        )

    def is_ai_budget_limit_reached(self) -> bool:
        """Check if the organization has reached its monthly AI budget."""
        return self.organization.get_monthly_ai_cost() >= self.monthly_ai_budget


class OrganizationMembershipRole(models.TextChoices):
    OWNER = "owner", _("Owner")
    ADMIN = "admin", _("Admin")
    MEMBER = "member", _("Member")


class OrganizationMembership(Base):
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "user"],
                name="organization_membership_unique_organization_user",
            )
        ]

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
    )
    user = models.ForeignKey(
        "user_management.User",
        on_delete=models.CASCADE,
    )
    role = models.CharField(choices=OrganizationMembershipRole.choices, max_length=50)

    @classmethod
    def create_if_has_perm(
        cls,
        principal: User,
        *,
        organization: Organization,
        user: User,
        role: OrganizationMembershipRole,
    ):
        if not principal.has_perm("user_management.manage_members", organization):
            raise PermissionDenied

        if role == OrganizationMembershipRole.OWNER:
            if not principal.has_perm("user_management.manage_owners", organization):
                raise PermissionDenied

        if organization.is_users_limit_reached():
            raise UsersLimitReached

        return cls.objects.create(
            organization=organization,
            user=user,
            role=role,
        )

    def update_if_has_perm(self, *, principal: User, role: OrganizationMembershipRole):
        if not principal.has_perm("user_management.manage_members", self.organization):
            raise PermissionDenied
        if (
            principal.id == self.user.id
            or self.role == OrganizationMembershipRole.OWNER
        ):
            raise PermissionDenied

        if role == OrganizationMembershipRole.OWNER:
            if not principal.has_perm(
                "user_management.manage_owners", self.organization
            ):
                raise PermissionDenied

        self.role = role
        return self.save()

    def delete_if_has_perm(self, *, principal: User):
        if not principal.has_perm("user_management.manage_members", self.organization):
            raise PermissionDenied
        if principal.id == self.user.id:
            raise PermissionDenied

        if self.role == OrganizationMembershipRole.OWNER:
            if not principal.has_perm(
                "user_management.manage_owners", self.organization
            ):
                raise PermissionDenied

        return self.delete()


class TeamManager(models.Manager):
    def create_if_has_perm(
        self,
        principal: User,
        *,
        name: str,
    ):
        if not principal.has_perm("user_management.create_team"):
            raise PermissionDenied

        team = self.create(name=name)
        Membership.objects.create_if_has_perm(
            principal=principal, user=principal, team=team, role=MembershipRole.ADMIN
        )

        return team


class TeamQuerySet(BaseQuerySet):
    def filter_for_user(self, user: AnonymousUser | UserInterface) -> models.QuerySet:
        if isinstance(user, ServicePrincipal):
            return self.none()
        return self._filter_for_user_and_query_object(user, Q(members=user))


class Team(Base):
    class Meta:
        db_table = "identity_team"
        ordering = ["name"]

    name = models.CharField(max_length=200, unique=True)
    members = models.ManyToManyField("User", through="Membership")

    objects = TeamManager.from_queryset(TeamQuerySet)()

    def update_if_has_perm(self, principal: User, *, name: str):
        if not principal.has_perm("user_management.update_team", self):
            raise PermissionDenied

        self.name = name
        self.save()

    def delete_if_has_perm(self, principal: User):
        if not principal.has_perm("user_management.delete_team", self):
            raise PermissionDenied

        return super().delete()


class MembershipRole(models.TextChoices):
    ADMIN = "ADMIN", _("Admin")
    REGULAR = "REGULAR", _("Regular")


class MembershipError(Exception):
    pass


class AlreadyExists(MembershipError):
    pass


class CannotDowngradeRole(MembershipError):
    pass


class CannotDelete(MembershipError):
    pass


class MembershipManager(models.Manager):
    def create_if_has_perm(
        self,
        principal: User,
        *,
        user: User,
        team: Team,
        role: MembershipRole | None = MembershipRole.REGULAR,
    ):
        if not principal.has_perm("user_management.create_membership", team):
            raise PermissionDenied

        if Membership.objects.filter(user=user, team=team).exists():
            raise AlreadyExists(
                f"Already got a membership for user {user.id} and team {team.name}"
            )

        return self.create(user=user, team=team, role=role)


class MembershipQuerySet(BaseQuerySet):
    def filter_for_user(self, user: AnonymousUser | UserInterface) -> models.QuerySet:
        if isinstance(user, ServicePrincipal):
            return self.none()
        return self._filter_for_user_and_query_object(user, Q(team__members=user))


class Membership(Base):
    class Meta:
        db_table = "identity_membership"
        ordering = ["team__name", "user__email"]
        constraints = [
            models.UniqueConstraint("user", "team", name="membership_unique_user_team")
        ]

    user = models.ForeignKey("User", on_delete=models.CASCADE)
    team = models.ForeignKey("Team", on_delete=models.CASCADE)
    role = models.CharField(
        max_length=200, choices=MembershipRole.choices, default=MembershipRole.REGULAR
    )

    objects = MembershipManager.from_queryset(MembershipQuerySet)()

    @property
    def display_name(self):
        return f"{self.user.display_name} / {self.team.display_name}"

    def update_if_has_perm(self, principal: User, *, role: MembershipRole):
        if not principal.has_perm("user_management.update_membership", self):
            raise PermissionDenied

        if self.user == principal and self.role == MembershipRole.ADMIN:
            raise CannotDowngradeRole(f"User {principal} cannot downgrade its role")

        self.role = role
        self.save()

    def delete_if_has_perm(self, principal: User):
        if not principal.has_perm("user_management.delete_membership", self):
            raise PermissionDenied

        if self.user == principal:
            raise CannotDelete(f"User {principal.id} cannot delete herself")

        return super().delete()


class FeatureManager(models.Manager):
    def get_by_natural_key(self, code: str):
        return self.get(code=code)

    def are_enabled_for_user(self, user: User) -> list[Feature]:
        return self.filter(
            Q(force_activate=True)
            | Q(code__in=user.featureflag_set.values_list("feature__code", flat=True))
        )


class Feature(Base):
    class Meta:
        db_table = "identity_feature"

    code = models.CharField(max_length=200)
    force_activate = models.BooleanField(default=False)

    def natural_key(self):
        return (self.code,)

    objects = FeatureManager()

    def __str__(self):
        return self.code


class FeatureFlag(Base):
    class Meta:
        db_table = "identity_featureflag"

    feature = models.ForeignKey("Feature", on_delete=models.CASCADE)
    user = models.ForeignKey("User", on_delete=models.CASCADE)
    config = models.JSONField(blank=True, default=dict)

    def __str__(self):
        return f"{self.feature.code} - {self.user.display_name}"


class PermissionMode(models.TextChoices):
    OWNER = "OWNER"
    EDITOR = "EDITOR"
    VIEWER = "VIEWER"


class Permission(Base):
    class Meta:
        abstract = True

    team = models.ForeignKey(
        "user_management.Team", null=True, on_delete=models.CASCADE, blank=True
    )
    user = models.ForeignKey(
        "user_management.User", null=True, on_delete=models.CASCADE, blank=True
    )
    index_permission = GenericRelation(
        "catalog.IndexPermission",
        content_type_field="permission_type_id",
        object_id_field="permission_id",
    )
    mode = models.CharField(
        max_length=200, choices=PermissionMode.choices, default=PermissionMode.EDITOR
    )

    def clean(self):
        if (self.team is None) == (self.user is None):
            raise ValidationError("Only one of team or user should be provided")

    def save(self, *args, **kwargs):
        if (self.team is None) == (self.user is None):
            raise ValueError("Only one of team or user should be provided")

        super().save(*args, **kwargs)
        self.index_object()

    def index_object(self):
        raise NotImplementedError


class OrganizationInvitationStatus(models.TextChoices):
    PENDING = "PENDING"
    DECLINED = "DECLINED"
    ACCEPTED = "ACCEPTED"


class OrganizationInvitationQuerySet(BaseQuerySet):
    def filter_for_user(self, user: AnonymousUser | UserInterface) -> models.QuerySet:
        return self.filter(
            organization__in=Organization.objects.filter_for_user(
                user, direct_membership_only=True
            )
        )


class OrganizationInvitationManager(InvitationManager):
    def create_if_has_perm(
        self,
        principal: User,
        *,
        organization: Organization,
        email: str,
        role: OrganizationMembershipRole,
        language: str | None = None,
        workspace_invitations: list = None,
    ):
        if not principal.has_perm("user_management.manage_members", organization):
            raise PermissionDenied

        if role == OrganizationMembershipRole.OWNER:
            if not principal.has_perm("user_management.manage_owners", organization):
                raise PermissionDenied

        if organization.is_users_limit_reached():
            raise UsersLimitReached

        invitation = self.create(
            email=email,
            organization=organization,
            role=role,
            language=language or principal.language,
            invited_by=principal,
        )

        if workspace_invitations:
            from hexa.workspaces.models import OrganizationWorkspaceInvitation

            OrganizationWorkspaceInvitation.create_invitations_for_organization_invitation(
                invitation, workspace_invitations
            )

        return invitation


class OrganizationInvitation(Invitation):
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
    )
    invited_by = models.ForeignKey(
        User,
        null=True,
        on_delete=models.SET_NULL,
    )
    role = models.CharField(choices=OrganizationMembershipRole.choices, max_length=50)
    status = models.CharField(
        max_length=50,
        choices=OrganizationInvitationStatus.choices,
        default=OrganizationInvitationStatus.PENDING,
    )

    objects = OrganizationInvitationManager.from_queryset(
        OrganizationInvitationQuerySet
    )()

    def delete_if_has_perm(self, principal: User):
        if not principal.has_perm("user_management.manage_members", self.organization):
            raise PermissionDenied

        return self.delete()

    def get_tracking_properties(self) -> dict:
        return {
            "organization": self.organization.name,
            "invitee_email": self.email,
            "invitee_role": self.role,
            "status": self.status,
        }

    def accept(self, user: User):
        """Accept the invitation and create organization/workspace memberships."""
        from hexa.workspaces.models import WorkspaceMembership

        # get_or_create in case the user is already a member
        OrganizationMembership.objects.get_or_create(
            organization=self.organization,
            user=user,
            defaults={"role": self.role},
        )
        for ws_invitation in self.workspace_invitations.all():
            WorkspaceMembership.objects.get_or_create(
                workspace=ws_invitation.workspace,
                user=user,
                defaults={"role": ws_invitation.role},
            )
        self.status = OrganizationInvitationStatus.ACCEPTED
        self.save()


class SignupRequestStatus(models.TextChoices):
    PENDING = "PENDING", _("Pending")
    ACCEPTED = "ACCEPTED", _("Accepted")


class SignupRequestManager(InvitationManager):
    pass


class SignupRequest(Invitation):
    status = models.CharField(
        max_length=50,
        choices=SignupRequestStatus.choices,
        default=SignupRequestStatus.PENDING,
    )

    objects = SignupRequestManager()

    def get_tracking_properties(self) -> dict:
        return {
            "email": self.email,
        }

    def accept(self, user: User):
        """Accept the signup request."""
        self.status = SignupRequestStatus.ACCEPTED
        self.save()


class ServiceAccount(User):
    class Meta:
        db_table = "identity_service_account"

    token_hash = models.CharField(max_length=64, unique=True, blank=True, default="")

    def generate_token(self):
        """Generate a new secure token. Returns the raw token (one-time only)."""
        raw_token = secrets.token_urlsafe(32)
        self.token_hash = self.hash_token(raw_token)
        return raw_token

    def rotate_token(self):
        """Rotate token and return new raw token (one-time only)."""
        raw_token = self.generate_token()
        self.save(update_fields=["token_hash"])
        return raw_token

    @staticmethod
    def hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode()).hexdigest()
