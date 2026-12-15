from django.contrib import admin
from django.urls import path

from hexa.workspace_copier.admin import copy_lookup_view, copy_workspace_view

from .models import (
    Connection,
    ConnectionField,
    Workspace,
    WorkspaceInvitation,
    WorkspaceMembership,
    WorkspaceTokenUsage,
)


class WorkspaceMembershipInline(admin.TabularInline):
    fields = ("user", "role")
    model = WorkspaceMembership
    extra = 0
    autocomplete_fields = ("user",)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")


class WorkspaceInvitationInline(admin.TabularInline):
    model = WorkspaceInvitation
    extra = 0
    autocomplete_fields = ("invited_by",)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("invited_by")


@admin.register(Workspace)
class WorkspaceAdmin(admin.ModelAdmin):
    list_display = (
        "slug",
        "name",
        "organization",
        "docker_image",
        "db_name",
        "archived",
        "created_at",
        "updated_at",
    )
    list_filter = (
        "archived",
        "organization",
        ("docker_image", admin.EmptyFieldListFilter),
    )
    readonly_fields = ("created_at", "updated_at", "archived_at")
    list_select_related = ("organization",)

    search_fields = (
        "slug",
        "name",
        "db_name",
    )

    inlines = [WorkspaceMembershipInline, WorkspaceInvitationInline]
    change_list_template = "admin/workspaces/workspace/change_list.html"

    def get_urls(self):
        custom = [
            path(
                "copy/",
                self.admin_site.admin_view(copy_workspace_view),
                name="workspaces_workspace_copy",
            ),
            path(
                "copy/lookup/",
                self.admin_site.admin_view(copy_lookup_view),
                name="workspaces_workspace_copy_lookup",
            ),
        ]
        return custom + super().get_urls()


@admin.register(WorkspaceMembership)
class WorkspaceMembershipAdmin(admin.ModelAdmin):
    list_display = (
        "workspace",
        "user",
        "role",
        "created_at",
        "updated_at",
    )
    readonly_fields = ("notebooks_server_hash",)
    list_select_related = ("workspace", "user")
    list_filter = ("role", "workspace__organization")
    search_fields = (
        "user__email",
        "user__first_name",
        "user__last_name",
        "workspace__name",
        "workspace__slug",
    )
    autocomplete_fields = (
        "workspace",
        "user",
    )


class ConnectionFieldInline(admin.StackedInline):
    model = ConnectionField


@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "connection_type",
        "workspace",
        "id",
    )

    list_filter = (
        "workspace",
        "connection_type",
    )
    search_fields = ("name", "workspace__name", "workspace__slug")

    inlines = [ConnectionFieldInline]


@admin.register(ConnectionField)
class ConnectionFieldAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "connection",
        "code",
    )


@admin.register(WorkspaceInvitation)
class WorkspaceInvitationAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "invited_by",
        "workspace",
        "role",
        "status",
        "created_at",
        "updated_at",
    )
    list_select_related = ("workspace", "invited_by")
    list_filter = ("status", "role", "workspace__organization")
    search_fields = (
        "email",
        "invited_by__email",
        "workspace__name",
        "workspace__slug",
    )
    autocomplete_fields = ("workspace", "invited_by")


@admin.register(WorkspaceTokenUsage)
class WorkspaceTokenUsageAdmin(admin.ModelAdmin):
    """Read-only view on the HEXA-1775 workspace-scoped token audit."""

    list_display = (
        "created_at",
        "verdict",
        "token_fingerprint",
        "token_type",
        "user",
        "workspace",
        "client",
    )
    list_filter = ("verdict", "token_type", "workspace__organization")
    search_fields = ("token_fingerprint", "user__email", "workspace__slug")
    date_hierarchy = "created_at"
    change_list_template = "admin/workspaces/workspacetokenusage/change_list.html"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "workspace")

    def changelist_view(self, request, extra_context=None):
        response = super().changelist_view(request, extra_context)
        # Invalid filters redirect instead of rendering, leaving no changelist to summarise.
        if cl := getattr(response, "context_data", {}).get("cl"):
            response.context_data["summary"] = cl.queryset.scope_summary()
        return response

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
