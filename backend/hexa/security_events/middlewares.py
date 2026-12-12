from django.http import HttpRequest

from .api import current_request


def request_context_middleware(get_response):
    """Expose the request being served to `record`, wherever it is called from."""

    def middleware(request: HttpRequest):
        token = current_request.set(request)
        try:
            return get_response(request)
        finally:
            current_request.reset(token)

    return middleware
