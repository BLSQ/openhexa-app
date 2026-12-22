from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from hexa.superset.models import SupersetDashboard
from hexa.webapps.models import Webapp
from hexa.webapps.utils import powered_by_url


def view_superset_dashboard(request: HttpRequest, dashboard_id: str) -> HttpResponse:
    dashboard: SupersetDashboard = get_object_or_404(SupersetDashboard, id=dashboard_id)

    webapp = getattr(dashboard, "webapp", None)
    if webapp is not None and webapp.workspace.archived:
        raise Http404

    if webapp is not None and not webapp.is_public:
        has_access = (
            request.user.is_authenticated
            and Webapp.objects.filter_for_user(request.user)
            .filter(pk=webapp.pk)
            .exists()
        )
        if not has_access:
            return render(request, "superset/no_access.html", status=403)

    client = dashboard.superset_instance.get_client()
    client.authenticate()

    if request.user.is_authenticated:
        user = {
            "username": request.user.email,
            "first_name": request.user.first_name,
            "last_name": request.user.last_name,
        }
    else:
        user = {
            "username": "guest",
            "first_name": "Guest",
            "last_name": "",
        }

    guest_token = client.get_guest_token(
        user=user,
        resources=[{"type": "dashboard", "id": dashboard.external_id}],
    )

    show_powered_by = (
        webapp is not None
        and webapp.is_public
        and webapp.show_powered_by
        and not request.user.is_authenticated
    )
    banner_url = (
        powered_by_url(request, "superset")
        if show_powered_by and webapp is not None
        else None
    )

    return render(
        request,
        "superset/dashboard.html",
        {
            "dashboard": dashboard,
            "guest_token": guest_token,
            "show_powered_by": show_powered_by,
            "powered_by_url": banner_url,
        },
    )
