from django.urls import path, re_path

from . import views

app_name = "workspaces"

urlpatterns = [
    path(
        "<str:workspace_slug>/credentials/", views.credentials, name="credentials_old"
    ),  # This is deprecated and can be removed when the pipeline component is updated
    path("credentials/", views.credentials, name="credentials"),
    re_path(
        r"^connections/(?P<connection_id>[0-9a-f-]{36})/proxy/(?P<path>.*)$",
        views.connection_proxy,
        name="connection_proxy",
    ),
]
