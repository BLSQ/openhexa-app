from collections.abc import Callable
from functools import wraps

from django.http import HttpRequest

from .api import record
from .models import SecurityEventType


def audit_credentials(
    record_success: Callable[[HttpRequest], bool] = lambda request: True,
):
    """Record what a credentials endpoint handed out or refused.

    Every refusal is recorded. `record_success` can leave out routine successful
    fetches that another table already accounts for.
    """

    def decorator(view):
        @wraps(view)
        def wrapper(request: HttpRequest, *args, **kwargs):
            response = view(request, *args, **kwargs)
            workspace_slug = kwargs.get("workspace_slug") or request.POST.get(
                "workspace"
            )
            details = {"path": request.path, "workspace_slug": workspace_slug}
            if response.status_code >= 400:
                record(
                    SecurityEventType.CREDENTIALS_REFUSED,
                    status=response.status_code,
                    **details,
                )
            elif record_success(request):
                record(SecurityEventType.CREDENTIALS_FETCHED, **details)
            return response

        return wrapper

    return decorator
