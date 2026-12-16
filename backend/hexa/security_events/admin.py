from django.contrib import admin

from .models import SecurityEvent


@admin.register(SecurityEvent)
class SecurityEventAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "type",
        "actor",
        "workspace_slug",
        "target_type",
        "ip",
    )
    list_filter = ("type",)
    search_fields = ("actor", "workspace_slug", "target_id", "ip")
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    # Events are only removed by the prune_security_events retention job.
    def has_delete_permission(self, request, obj=None):
        return False
