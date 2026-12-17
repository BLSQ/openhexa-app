"""Call the API of a custom connection without showing its secret to the caller.

`issue_proxy_token` gives a user a short-lived token for one connection. The caller sends
it as a bearer token to `views.connection_proxy`, which checks it with
`authenticate_proxy_token`, counts the call with `check_rate_limit` and hands the request
to `forward_request`. Only there is the secret read, and it only leaves in the request to
the URL of the connection.

That URL is written by users, so requests go to public addresses only and redirects are
not followed: both could otherwise reach internal services or move the secret elsewhere.
"""

import base64
import secrets
import socket
from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address
from urllib.parse import SplitResult, quote, urlsplit
from uuid import uuid4

import certifi
import urllib3
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import connection as db_connection
from django.http import HttpRequest, JsonResponse, StreamingHttpResponse
from django.http.response import HttpResponseBase

from hexa.user_management.models import User

from .models import (
    Connection,
    ConnectionProxy,
    ConnectionProxyToken,
    ConnectionProxyUsage,
)

PROXIED_METHODS = ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE")
READ_ONLY_METHODS = ("GET", "HEAD")

# Anything else stays here, in particular the cookies and the proxy token.
FORWARDED_REQUEST_HEADERS = (
    "Accept",
    "Accept-Encoding",
    "Accept-Language",
    "Content-Length",
    "Content-Type",
)
# In particular, the API must not set cookies or CORS rules on the OpenHEXA domain.
FORWARDED_RESPONSE_HEADERS = (
    "Content-Disposition",
    "Content-Encoding",
    "Content-Language",
    "Content-Length",
    "Content-Type",
    "Retry-After",
)

# Raised before anything is sent
CONNECT_ERRORS = (
    urllib3.exceptions.NewConnectionError,
    urllib3.exceptions.ConnectTimeoutError,
)
TIMEOUT = urllib3.Timeout(connect=5, read=60)
CHUNK_SIZE = 64 * 1024


class InvalidDestination(Exception):
    """The connection cannot be used to send a request. The message is shown to users."""


def issue_proxy_token(user: User, connection: Connection) -> tuple[str, datetime]:
    """Return a token for `connection` acting as `user`, and when it expires."""
    now = datetime.now(timezone.utc)
    ConnectionProxyToken.objects.filter(expires_at__lte=now).delete()

    raw_token = secrets.token_urlsafe(32)
    expires_at = now + timedelta(seconds=settings.CONNECTION_PROXY_TOKEN_EXPIRE_SECONDS)
    ConnectionProxyToken.objects.create(
        proxy=connection.proxy,
        user=user,
        token_hash=ConnectionProxyToken.hash_token(raw_token),
        expires_at=expires_at,
    )
    return raw_token, expires_at


def authenticate_proxy_token(
    raw_token: str, connection_id
) -> tuple[User, ConnectionProxy] | None:
    """Resolve a token, or return `None` if it does not give access to the connection.

    Access is checked again on each call, so that removing a member does not have to wait
    for the tokens to expire.
    """
    token = (
        ConnectionProxyToken.objects.select_related("user")
        .filter(
            token_hash=ConnectionProxyToken.hash_token(raw_token),
            proxy_id=connection_id,
            expires_at__gt=datetime.now(timezone.utc),
            user__is_active=True,
        )
        .first()
    )
    if token is None:
        return None

    user = token.user
    proxy = (
        ConnectionProxy.objects.select_related("connection__workspace__organization")
        .filter(
            connection__in=Connection.objects.filter_for_user(user),
            connection_id=connection_id,
        )
        .first()
    )
    if proxy is None or not user.has_perm(
        "workspaces.use_connection_proxy", proxy.connection
    ):
        return None
    return user, proxy


def check_rate_limit(user: User, proxy: ConnectionProxy) -> int | None:
    """Count a call, and return in how many seconds to retry if it goes over the limit.

    The limit is per user and connection, in calls per minute. Counted in the database so
    that it holds across servers.
    """
    now = datetime.now(timezone.utc)
    window_start = now.replace(second=0, microsecond=0)
    table = ConnectionProxyUsage._meta.db_table
    with db_connection.cursor() as cursor:
        # A single statement, so that concurrent calls cannot both see the old count
        cursor.execute(
            f"""
            INSERT INTO {table} (id, proxy_id, user_id, window_start, count)
            VALUES (%s, %s, %s, %s, 1)
            ON CONFLICT (proxy_id, user_id) DO UPDATE SET
                count = CASE WHEN {table}.window_start = EXCLUDED.window_start
                    THEN {table}.count + 1 ELSE 1 END,
                window_start = EXCLUDED.window_start
            RETURNING count
            """,
            [uuid4(), proxy.connection_id, user.id, window_start],
        )
        (count,) = cursor.fetchone()

    if count <= settings.CONNECTION_PROXY_RATE_LIMIT_PER_MINUTE:
        return None
    return 60 - now.second


def forward_request(
    request: HttpRequest, proxy: ConnectionProxy, path: str
) -> HttpResponseBase:
    """Send `request` to `path` under the URL of the connection and stream the answer.

    Errors of the API are passed on as they are. Those of the proxy itself are JSON
    objects with an `error` code, so that callers can tell them apart.
    """
    if proxy.read_only and request.method not in READ_ONLY_METHODS:
        return error_response("READ_ONLY", "This connection is read-only.", 403)

    values = {f.code: f.value for f in proxy.connection.fields.all()}
    try:
        base_url = _parse_base_url(values[proxy.url_field])
        upstream = _send(
            request,
            base_url,
            _build_target(base_url, path, request.META.get("QUERY_STRING", "")),
            headers=_forwarded_request_headers(request) | _auth_headers(proxy, values),
        )
    except InvalidDestination as e:
        return error_response("INVALID_DESTINATION", str(e), 502)
    except urllib3.exceptions.ReadTimeoutError:
        return error_response("TIMEOUT", "The API took too long to answer.", 504)
    except urllib3.exceptions.HTTPError:
        return error_response("UNREACHABLE", "The API could not be reached.", 502)

    if upstream.get_redirect_location():
        upstream.close()
        return error_response(
            "REDIRECTED",
            "The API answered with a redirect, which the proxy does not follow. "
            "Use the final URL.",
            502,
        )

    response = StreamingHttpResponse(_UpstreamBody(upstream), status=upstream.status)
    # Django's default type would describe an answer that has none
    del response["Content-Type"]
    for header in FORWARDED_RESPONSE_HEADERS:
        if header in upstream.headers:
            response[header] = upstream.headers[header]
    response["Cache-Control"] = "no-store"
    # A page coming from the API must never run as a page of OpenHEXA
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response


def error_response(code: str, message: str, status: int) -> JsonResponse:
    return JsonResponse({"error": code, "message": message}, status=status)


class _UpstreamBody:
    """The body of an upstream response, read in chunks as the client consumes it.

    Asynchronous because Django loads synchronous iterators in memory under ASGI. Django
    calls `close` when the client leaves, which an async generator alone would miss.
    """

    def __init__(self, upstream: urllib3.BaseHTTPResponse):
        self.upstream = upstream

    async def __aiter__(self) -> AsyncIterator[bytes]:
        read = sync_to_async(self.upstream.read, thread_sensitive=False)
        while chunk := await read(CHUNK_SIZE, decode_content=False):
            yield chunk

    def close(self):
        self.upstream.close()


def _parse_base_url(value: str) -> SplitResult:
    try:
        url = urlsplit(value.strip())
        url.port  # noqa: B018 - parsed lazily, raises when out of range
        hostname = (url.hostname or "").encode("idna").decode()
    except ValueError:
        raise InvalidDestination("The URL of the connection is not valid.")

    schemes = (
        ("https", "http")
        if settings.CONNECTION_PROXY_ALLOW_PRIVATE_ADDRESSES
        else ("https",)
    )
    if url.scheme not in schemes:
        raise InvalidDestination("The URL of the connection must start with https://.")
    if not hostname or "@" in url.netloc or url.query or url.fragment:
        raise InvalidDestination(
            "The URL of the connection must only have a host and a path."
        )
    host = f"[{hostname}]" if ":" in hostname else hostname
    return url._replace(netloc=f"{host}:{url.port}" if url.port else host)


def _build_target(base_url: SplitResult, path: str, query_string: str) -> str:
    if any(segment in (".", "..") for segment in path.split("/")):
        raise InvalidDestination("The path cannot contain '.' or '..' segments.")

    target = base_url.path
    if path:
        # Django decoded the path
        target = f"{target.rstrip('/')}/{quote(path, safe="/:@!$&'()*+,;=~")}"
    target = target or "/"
    return f"{target}?{query_string}" if query_string else target


def _auth_headers(proxy: ConnectionProxy, values: dict[str, str]) -> dict[str, str]:
    secret = values[proxy.secret_field]
    if proxy.auth_scheme == ConnectionProxy.AuthScheme.BASIC:
        credentials = f"{values[proxy.username_field]}:{secret}".encode()
        return {"Authorization": f"Basic {base64.b64encode(credentials).decode()}"}

    # http.client would raise an error that contains the secret
    if not (secret and secret.isascii() and secret.isprintable()):
        raise InvalidDestination(
            "The secret of the connection is empty or has invalid characters."
        )
    if proxy.auth_scheme == ConnectionProxy.AuthScheme.HEADER:
        return {proxy.header_name: secret}
    return {"Authorization": f"Bearer {secret}"}


def _forwarded_request_headers(request: HttpRequest) -> dict[str, str]:
    forwarded = {
        header: request.headers[header]
        for header in FORWARDED_REQUEST_HEADERS
        if request.headers.get(header)
    }
    return {"User-Agent": "OpenHEXA", **forwarded}


def _send(
    request: HttpRequest, base_url: SplitResult, target: str, headers: dict[str, str]
) -> urllib3.BaseHTTPResponse:
    """Open the request on a checked address of the host and return once headers arrive.

    The connection is made to the address itself: resolving the name again could give
    another, unchecked one.
    """
    is_https = base_url.scheme == "https"
    port = base_url.port or (443 if is_https else 80)
    hostname = base_url.hostname
    has_body = "Content-Length" in headers or "Transfer-Encoding" in request.headers

    addresses = _resolve(hostname, port)
    for address in addresses:
        if is_https:
            pool = urllib3.HTTPSConnectionPool(
                address,
                port,
                ca_certs=certifi.where(),
                server_hostname=hostname,
                assert_hostname=hostname,
            )
        else:
            pool = urllib3.HTTPConnectionPool(address, port)
        try:
            return pool.urlopen(
                request.method,
                target,
                # Read from the request rather than `request.body`, which refuses bodies
                # over DATA_UPLOAD_MAX_MEMORY_SIZE
                body=request if has_body else None,
                headers={"Host": base_url.netloc, **headers},
                timeout=TIMEOUT,
                retries=False,
                redirect=False,
                preload_content=False,
                decode_content=False,
            )
        except CONNECT_ERRORS:
            # The next address may work, for example IPv4 after IPv6
            if address == addresses[-1]:
                raise


def _resolve(hostname: str, port: int) -> list[str]:
    try:
        infos = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        raise InvalidDestination("The host of the connection was not found.")

    addresses = list(dict.fromkeys(info[4][0] for info in infos))
    if not settings.CONNECTION_PROXY_ALLOW_PRIVATE_ADDRESSES and not all(
        ip_address(address).is_global for address in addresses
    ):
        raise InvalidDestination("The host of the connection is not a public address.")
    return addresses
