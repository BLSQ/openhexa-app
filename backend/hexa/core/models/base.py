from __future__ import annotations

import typing
import uuid

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.db import models

from hexa.user_management import models as user_management_models


class BaseManager(models.Manager):
    def create_if_has_perm(self, principal, ws, **kwargs):
        if not principal.has_perm(
            f"{self.model._meta.app_label}.create_{self.model._meta.model_name}", ws
        ):
            raise PermissionDenied
        return super().create(**kwargs)

    def update_if_has_perm(self, principal, instance, **kwargs):
        if not principal.has_perm(
            f"{self.model._meta.app_label}.update_{self.model._meta.model_name}",
            instance,
        ):
            raise PermissionDenied
        for attr, value in kwargs.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

    def delete_if_has_perm(self, principal, instance):
        if not principal.has_perm(
            f"{self.model._meta.app_label}.delete_{self.model._meta.model_name}",
            instance,
        ):
            raise PermissionDenied
        instance.delete()


class BaseQuerySet(models.QuerySet):
    def filter_for_user(
        self,
        user: (
            AnonymousUser
            | user_management_models.User
            | user_management_models.UserInterface
        ),
    ) -> models.QuerySet:
        """Most catalog / pipelines models need to implement this method for access control."""
        raise NotImplementedError

    def filter_for_workspace_slugs(
        self,
        user: (
            AnonymousUser
            | user_management_models.User
            | user_management_models.UserInterface
        ),
        workspace_slugs: list[str],
    ) -> models.QuerySet:
        raise NotImplementedError

    def _filter_for_user_and_query_object(
        self,
        user: (
            AnonymousUser
            | user_management_models.User
            | user_management_models.UserInterface
        ),
        query_object: models.Q,
        *,
        return_all_if_superuser: bool = True,
        return_all_if_organization_admin_or_owner: bool = False,
        organization_path: str = "workspace__organization",
    ) -> typing.Self:
        """Helper method useful to keep consistency in access control management within models:

        1. Inactive users (including anonymous users) will get an empty queryset
        2. Superusers will get the full, unfiltered queryset (unless return_all_if_superuser is set to False,
           or they use a workspace token: it stays confined to its workspace)
        3. Organization admins/owners will get assets from their organization (if return_all_if_organization_admin_or_owner is True)
        4. Regular, authenticated users will get the queryset filtered using the query_object argument

        Args:
            return_all_if_organization_admin_or_owner: If True, organization admins/owners get access to all assets in their organization
            organization_path: Path to organization field. Defaults to "workspace__organization".
                             Other examples: "links__workspace__organization"
        """
        if not user.is_authenticated:
            return self.none()
        elif (
            return_all_if_superuser
            and user.is_superuser
            and not isinstance(user, user_management_models.WorkspaceTokenPrincipal)
        ):
            return self.all()

        if return_all_if_organization_admin_or_owner and user.is_authenticated:
            from hexa.user_management.models import OrganizationMembershipRole

            org_admin_query = models.Q(
                **{
                    f"{organization_path}__organizationmembership__user": user,
                    f"{organization_path}__organizationmembership__role__in": [
                        OrganizationMembershipRole.ADMIN,
                        OrganizationMembershipRole.OWNER,
                    ],
                }
            )

            query_object = query_object | org_admin_query

        return self.filter(query_object).distinct()

    def confine_workspace_token(self, principal, workspace_path: str = "workspace"):
        """Keep only what belongs to the token's workspace, when a workspace token asks.

        For querysets that select by person rather than through
        Workspace.objects.filter_for_user, which already confines it.
        """
        if isinstance(principal, user_management_models.WorkspaceTokenPrincipal):
            return self.filter(**{f"{workspace_path}__in": principal.workspace_ids})
        return self

    def exclude_ai_blocked(self, principal, workspace_path: str = "workspace"):
        """Leave out what workspaces whose admins blocked AI own, when an AI asks.

        Confining an AI principal to its workspaces is not enough for content shared
        across workspaces (datasets, pipeline templates): a queryset returning such
        content applies this, `workspace_path` leading to the owning workspace.
        """
        if isinstance(principal, user_management_models.AIPrincipal):
            return self.exclude(**{f"{workspace_path}__ai_enabled": False})
        return self

    def prefetch_indexes(self):
        if not hasattr(self.model, "indexes"):
            raise ValueError(f"Model {self.model} has no indexes")

        return self.prefetch_related("indexes", "indexes__tags")


class Base(models.Model):
    class Meta:
        abstract = True

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = BaseQuerySet.as_manager()

    def get_prefetched(self, relation_name):
        """
        Get prefetched data as a list, or None if not prefetched.

        Prevents N+1 queries by checking Django's prefetch cache first.

        Example:
            versions = self.get_prefetched("versions")
            if versions is not None:
                return versions[0] if versions else None
            return self.versions.order_by("-created_at").first()
        """
        cache = getattr(self, "_prefetched_objects_cache", {})
        if relation_name in cache:
            return list(cache[relation_name])
        return None

    @property
    def display_name(self):
        if hasattr(self, "short_name") and getattr(self, "short_name") != "":
            return self.short_name
        elif hasattr(self, "name") and getattr(self, "name") != "":
            return self.name

        return str(self.id)

    def __str__(self):
        return self.display_name
