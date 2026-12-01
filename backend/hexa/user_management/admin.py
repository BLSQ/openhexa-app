from datetime import timedelta

from django import forms
from django.contrib import admin, messages
from django.contrib.admin.widgets import FilteredSelectMultiple
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.forms import UserCreationForm as BaseUserCreationForm
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db.models import Count, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Collate
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.safestring import mark_safe

from hexa.assistant.models import Conversation, Message
from hexa.core.admin import GlobalObjectsModelAdmin, country_list
from hexa.utils.format import format_cost

from .models import (
    AiSettings,
    Feature,
    FeatureFlag,
    Membership,
    Organization,
    OrganizationInvitation,
    OrganizationMembership,
    OrganizationSubscription,
    ServiceAccount,
    SignupRequest,
    Team,
    User,
)

# Django groups are not part of OpenHEXA's access model (organizations, workspaces,
# teams): they are only exposed here because django-sql-dashboard relies on them for
# its group-based view/edit policies. We replace the default GroupAdmin with one that
# carries a disclaimer and allows managing members directly (the default group admin
# has no user picker, and our user admin does not expose the groups field).
admin.site.unregister(Group)


class GroupForm(forms.ModelForm):
    users = forms.ModelMultipleChoiceField(
        queryset=User.objects.order_by("email"),
        required=False,
        widget=FilteredSelectMultiple("users", is_stacked=False),
    )

    class Meta:
        model = Group
        fields = ("name", "users")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["users"].initial = self.instance.user_set.all()

    def _save_m2m(self):
        super()._save_m2m()
        self.instance.user_set.set(self.cleaned_data["users"])


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    form = GroupForm
    list_display = ("name", "members_count")
    search_fields = ("name",)

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(_members_count=Count("user", distinct=True))
        )

    @admin.display(description="Members Count", ordering="_members_count")
    def members_count(self, obj):
        return obj._members_count


class UserCreationForm(BaseUserCreationForm):
    """
    A UserCreationForm with optional password inputs.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].required = False
        self.fields["password2"].required = False
        # If one field gets autocompleted but not the other, our 'neither
        # password or both password' validation will be triggered.
        self.fields["password1"].widget.attrs["autocomplete"] = "off"
        self.fields["password2"].widget.attrs["autocomplete"] = "off"

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if bool(password1) ^ bool(password2):
            raise forms.ValidationError("Fill out both fields")
        if password1 and password2 and password1 != password2:
            raise ValidationError(
                self.error_messages["password_mismatch"],
                code="password_mismatch",
            )
        return password2


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0


class FeatureFlagInline(admin.TabularInline):
    model = FeatureFlag
    extra = 0


class AiSettingsAdminForm(forms.ModelForm):
    class Meta:
        model = AiSettings
        fields = "__all__"
        widgets = {
            "api_key": forms.PasswordInput(render_value=True),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["model"].required = False
        self.fields["api_key"].required = False

    def clean(self):
        cleaned_data = super().clean()
        # Normalize empty strings to None so the ai_settings_enabled_requires_full_config
        # check constraint (which uses isnull) behaves as expected.
        for field in ("model", "api_key"):
            cleaned_data[field] = cleaned_data.get(field) or None

        if (
            cleaned_data.get("enabled")
            and cleaned_data.get("provider") != AiSettings.Provider.MANAGED
        ):
            for field in ("model", "api_key"):
                if not cleaned_data.get(field):
                    self.add_error(
                        field,
                        "This field is required when AI is enabled with a non-managed provider.",
                    )
        return cleaned_data


class AiSettingsInline(admin.StackedInline):
    model = AiSettings
    form = AiSettingsAdminForm
    can_delete = False
    extra = 1
    max_num = 1


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        "email",
        "first_name",
        "last_name",
        "last_login",
        "is_staff",
        "is_superuser",
        "is_active",
        "teams",
        "assistant_usage_this_month",
        "assistant_usage",
    )

    list_filter = ("last_login", "is_staff", "is_superuser", "is_active")
    filter_horizontal = ("user_permissions",)
    inlines = [MembershipInline, FeatureFlagInline]
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "email",
                    "first_name",
                    "last_name",
                    "password",
                    "analytics_enabled",
                )
            },
        ),
        ("Permissions", {"fields": ("is_staff", "is_superuser", "is_active")}),
        (
            "Advanced permissions",
            {
                "classes": ("collapse",),
                "fields": ("user_permissions",),
            },
        ),
    )

    add_form = UserCreationForm
    add_fieldsets = (
        (
            None,
            {
                "description": (
                    "Enter the new user's name and email address and click save."
                    " The user will be emailed a link allowing them to login to"
                    " the site and set their password."
                ),
                "fields": (
                    "email",
                    "first_name",
                    "last_name",
                    "is_staff",
                    "is_superuser",
                ),
            },
        ),
        (
            "Password",
            {
                "description": "Optionally, you may set the user's password here.",
                "fields": ("password1", "password2"),
                "classes": ("collapse", "collapse-closed"),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        if not change and (
            not form.cleaned_data["password1"] or not obj.has_usable_password()
        ):
            # Django's PasswordResetForm won't let us reset an unusable
            # password. We set it above super() so we don't have to save twice.
            obj.set_password(get_random_string(length=10))
            reset_password = True
        else:
            reset_password = False

        super(UserAdmin, self).save_model(request, obj, form, change)
        if reset_password:
            reset_form = PasswordResetForm({"email": obj.email})
            assert reset_form.is_valid()
            reset_form.save(
                request=request,
                use_https=request.is_secure(),
                subject_template_name="user_management/account_creation_subject.txt",
                email_template_name="user_management/account_creation_email.html",
            )

    search_fields = ("case_insensitive_email", "first_name", "last_name")
    ordering = None

    def has_delete_permission(self, request, obj=None):
        # Users are never hard deleted: deactivate them with `is_active` instead.
        return False

    @staticmethod
    def teams(user: User):
        first_teams = list(user.team_set.all()[:2])

        if len(first_teams) == 0:
            return "-"

        team_count = user.team_set.count()
        extra = (
            f" (+{team_count - len(first_teams)})"
            if team_count > len(first_teams)
            else ""
        )

        return f"{', '.join([t.name for t in first_teams])}{extra}"

    @staticmethod
    def assistant_usage(user: User):
        return format_cost(user.total_cost or 0)

    @staticmethod
    def assistant_usage_this_month(user: User):
        return format_cost(user.monthly_cost or 0)

    def get_queryset(self, request):
        now = timezone.now()
        start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        start_of_next_month = (start_of_month + timedelta(days=32)).replace(day=1)
        return (
            super()
            .get_queryset(request)
            .annotate(
                case_insensitive_email=Collate("email", "und-x-icu"),
                total_cost=Subquery(
                    Conversation.all_objects.filter(user=OuterRef("pk"))
                    .values("user")
                    .annotate(t=Sum("cost"))
                    .values("t")
                ),
                monthly_cost=Sum(
                    "conversation__messages__cost",
                    filter=Q(
                        conversation__messages__role=Message.Role.ASSISTANT,
                        conversation__messages__created_at__gte=start_of_month,
                        conversation__messages__created_at__lt=start_of_next_month,
                    ),
                ),
            )
        )


@admin.register(AiSettings)
class AiSettingsAdmin(admin.ModelAdmin):
    form = AiSettingsAdminForm
    list_display = (
        "organization",
        "enabled",
        "provider",
        "model",
        "has_api_key",
    )

    list_filter = ("provider", "enabled", "model")
    search_fields = ("organization__name", "organization__slug")

    def has_api_key(self, obj: AiSettings):
        return obj.has_api_key

    has_api_key.boolean = True
    has_api_key.short_description = "API Key Set"


class OrganizationMembershipInline(admin.TabularInline):
    fields = ("user", "role")
    autocomplete_fields = ("user",)
    model = OrganizationMembership
    extra = 0


class OrganizationSubscriptionInline(admin.TabularInline):
    model = OrganizationSubscription
    extra = 0
    fields = (
        "subscription_id",
        "plan_code",
        "start_date",
        "end_date",
        "users_limit",
        "workspaces_limit",
        "pipeline_runs_limit",
        "monthly_ai_budget",
    )


@admin.action(description="Restore selected organizations")
def restore_organizations(_modeladmin, _request, queryset):
    for obj in queryset:
        obj.restore()


@admin.register(Organization)
class OrganizationAdmin(GlobalObjectsModelAdmin):
    list_display = (
        "name",
        "short_name",
        "organization_type",
        "workspace_count",
        "is_active",
        "created_at",
        "updated_at",
        country_list,
    )
    search_fields = ("name", "short_name")
    readonly_fields = ("created_at", "updated_at", "deleted_at")
    ordering = ("-created_at",)
    inlines = [
        OrganizationMembershipInline,
        OrganizationSubscriptionInline,
        AiSettingsInline,
    ]
    actions = [restore_organizations]

    def is_active(self, obj):
        return obj.deleted_at is None

    is_active.boolean = True
    is_active.short_description = "Active"

    def get_search_results(self, request, queryset, search_term):
        queryset, may_have_duplicates = super().get_search_results(
            request, queryset, search_term
        )
        # Pickers on other models validate against `Organization.objects`, which
        # leaves soft-deleted organizations out, so they must not be offered.
        if request.path == reverse("admin:autocomplete"):
            queryset = queryset.filter(deleted_at__isnull=True)
        return queryset, may_have_duplicates

    def workspace_count(self, obj):
        return obj.workspaces.filter(archived=False).count()

    workspace_count.short_description = "Number of Active Workspaces"

    def response_change(self, request, obj):
        if "_restore" in request.POST:
            obj.restore()
            self.message_user(request, f"Organization '{obj.name}' has been restored.")
        return super().response_change(request, obj)


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "members_count")
    search_fields = ("name",)
    inlines = [
        MembershipInline,
    ]

    def members_count(self, obj):
        return obj.members.count()

    members_count.short_description = "Members Count"


@admin.register(Feature)
class FeatureAdmin(admin.ModelAdmin):
    list_display = ("code",)


@admin.register(FeatureFlag)
class FeatureFlagAdmin(admin.ModelAdmin):
    list_display = ("feature", "user")
    list_select_related = ("feature", "user")
    list_filter = ("feature",)
    search_fields = ("user__email", "user__first_name", "user__last_name")
    autocomplete_fields = ("user",)


@admin.register(OrganizationMembership)
class OrganizationMembershipAdmin(admin.ModelAdmin):
    autocomplete_fields = ("organization", "user")
    list_display = (
        "organization",
        "user",
        "role",
        "created_at",
        "updated_at",
    )
    list_select_related = ("organization", "user")
    list_filter = ("role", "organization")
    search_fields = (
        "user__email",
        "user__first_name",
        "user__last_name",
        "organization__name",
        "organization__short_name",
    )


class OrganizationWorkspaceInvitationInline(admin.TabularInline):
    from hexa.workspaces.models import OrganizationWorkspaceInvitation

    model = OrganizationWorkspaceInvitation
    extra = 0
    fields = ("workspace", "role")


@admin.register(OrganizationInvitation)
class OrganizationInvitationAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "invited_by",
        "organization",
        "status",
        "created_at",
        "updated_at",
        "role",
    )
    list_select_related = ("organization", "invited_by")
    list_filter = ("status", "role", "organization")
    search_fields = (
        "email",
        "invited_by__email",
        "organization__name",
        "organization__short_name",
    )
    autocomplete_fields = ("organization", "invited_by")
    inlines = [OrganizationWorkspaceInvitationInline]


@admin.register(OrganizationSubscription)
class OrganizationSubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        "organization",
        "plan_code",
        "start_date",
        "end_date",
        "users_limit",
        "workspaces_limit",
        "pipeline_runs_limit",
        "monthly_ai_budget",
        "max_pipeline_timeout",
        "pipeline_cpu_limit",
        "pipeline_memory_limit",
        "notebook_profile",
        "created_at",
    )
    list_filter = ("plan_code", "start_date", "end_date")
    search_fields = ("organization__name", "plan_code", "subscription_id")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-start_date",)
    autocomplete_fields = ("organization",)
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "organization",
                    "subscription_id",
                    "plan_code",
                )
            },
        ),
        (
            "Dates",
            {
                "fields": (
                    "start_date",
                    "end_date",
                )
            },
        ),
        (
            "Limits",
            {
                "fields": (
                    "users_limit",
                    "workspaces_limit",
                    "pipeline_runs_limit",
                    "monthly_ai_budget",
                )
            },
        ),
        (
            "Resource Limits",
            {
                "fields": (
                    "max_pipeline_timeout",
                    "pipeline_cpu_limit",
                    "pipeline_memory_limit",
                    "notebook_profile",
                )
            },
        ),
        (
            "Metadata",
            {
                "classes": ("collapse",),
                "fields": (
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )


@admin.register(SignupRequest)
class SignupRequestAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "status",
        "created_at",
        "updated_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("email",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)


@admin.register(ServiceAccount)
class ServiceAccountAdmin(admin.ModelAdmin):
    list_display = ("email", "is_active")
    list_filter = ("is_active",)
    search_fields = ("email",)
    filter_horizontal = ("user_permissions",)
    actions = ["rotate_tokens"]

    fieldsets = (
        (None, {"fields": ("email",)}),
        ("Permissions", {"fields": ("is_active", "user_permissions")}),
    )

    def save_model(self, request, obj, form, change):
        if not obj.token_hash:
            raw_token = obj.generate_token()
            obj._raw_token = raw_token
        super().save_model(request, obj, form, change)

    def response_add(self, request, obj, post_url_continue=None):
        if hasattr(obj, "_raw_token"):
            self.message_user(
                request,
                mark_safe(
                    f"Token for {obj.email} (will NOT be shown again): <code>{obj._raw_token}</code>"
                ),
                messages.WARNING,
            )
        return super().response_add(request, obj, post_url_continue)

    @admin.action(description="Rotate tokens (new tokens shown once)")
    def rotate_tokens(self, request, queryset):
        for svc in queryset:
            token = svc.rotate_token()
            self.message_user(
                request,
                mark_safe(
                    f"Token for {svc.email} (will NOT be shown again): <code>{token}</code>"
                ),
                messages.WARNING,
            )
