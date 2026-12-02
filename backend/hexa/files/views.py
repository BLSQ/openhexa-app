import os

from django.http import (
    FileResponse,
    Http404,
    HttpRequest,
    HttpResponse,
    HttpResponseBadRequest,
    HttpResponseRedirect,
)
from django.views.decorators.clickjacking import xframe_options_exempt
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from hexa.files import storage
from hexa.files.public import find_public_file, public_files_served
from hexa.files.utils import RangeNotSatisfiable, parse_byte_range
from hexa.workspaces.models import Workspace

PUBLIC_FILE_CACHE_MAX_AGE = 300


def _with_open_cors(response: HttpResponse) -> HttpResponse:
    # Public files and download links carry no credentials (a download link is
    # authorized by its token, like a signed cloud storage URL), so any origin is allowed.
    # Range readers learn the file size from Content-Range, which must be exposed.
    response["Access-Control-Allow-Origin"] = "*"
    response["Access-Control-Allow-Methods"] = "GET, HEAD, OPTIONS"
    response["Access-Control-Allow-Headers"] = "Range"
    response[
        "Access-Control-Expose-Headers"
    ] = "Content-Range, Accept-Ranges, Content-Length"
    return response


@xframe_options_exempt
def download_file(request: HttpRequest, token: str) -> HttpResponse:
    if request.method == "OPTIONS":
        return _with_open_cors(HttpResponse(status=204))
    if hasattr(storage, "get_bucket_object_by_token") is False:
        return HttpResponseBadRequest("Storage does not support token-based access")
    object = storage.get_bucket_object_by_token(token)
    full_path = storage.path(object.path)
    as_attachment = request.GET.get("attachment", "false") == "true"
    response = _ranged_file_response(request, full_path, as_attachment)
    response["Content-Security-Policy"] = "sandbox"
    return _with_open_cors(response)


def _read_bytes(filelike, length: int):
    remaining = length
    while remaining > 0:
        chunk = filelike.read(min(FileResponse.block_size, remaining))
        if not chunk:
            break
        remaining -= len(chunk)
        yield chunk


def _ranged_file_response(
    request: HttpRequest, full_path, as_attachment: bool
) -> HttpResponse:
    """Serve a file, or the single byte range asked for, so that cloud-native formats
    (PMTiles, Parquet, COG) can be read in slices like on the cloud storage backends.
    """
    size = os.path.getsize(full_path)
    range_header = request.headers.get("Range")
    # Ranges only apply to GET, and as no validator (ETag, Last-Modified) is sent, an
    # If-Range never matches: both mean serving the whole file (RFC 9110 §14.2, §13.1.5).
    if request.method != "GET" or "If-Range" in request.headers:
        range_header = None
    try:
        byte_range = parse_byte_range(range_header, size)
    except RangeNotSatisfiable:
        response = HttpResponse(status=416)
        response["Content-Range"] = f"bytes */{size}"
        response["Accept-Ranges"] = "bytes"
        return response

    filelike = open(full_path, "rb")
    response = FileResponse(filelike, as_attachment=as_attachment)
    response["Accept-Ranges"] = "bytes"
    if byte_range is None:
        return response

    start, end = byte_range
    length = end - start + 1
    filelike.seek(start)
    # FileResponse would stream up to the end of the file: swap in a bounded stream. The
    # file stays registered for closing by FileResponse.
    response.streaming_content = _read_bytes(filelike, length)
    response.status_code = 206
    response["Content-Length"] = length
    response["Content-Range"] = f"bytes {start}-{end}/{size}"
    return response


@require_http_methods(["POST", "PUT"])
@csrf_exempt
def upload_file(request: HttpRequest, token: str) -> HttpResponse:
    if hasattr(storage, "save_object_by_token") is False:
        return HttpResponseBadRequest("Storage does not support token-based access")
    try:
        storage.save_object_by_token(token, request.body)
        return HttpResponse(status=201)
    except storage.exceptions.AlreadyExists:
        return HttpResponseBadRequest("Object already exists")
    except storage.exceptions.BadRequest:
        return HttpResponseBadRequest("Invalid token")


@require_http_methods(["GET", "HEAD", "OPTIONS"])
def public_file(request: HttpRequest, workspace_slug: str, path: str) -> HttpResponse:
    if request.method == "OPTIONS":
        return _with_open_cors(HttpResponse(status=204))

    workspace = Workspace.objects.filter(slug=workspace_slug).first()
    if workspace is None or not public_files_served(workspace):
        raise Http404
    try:
        key = find_public_file(workspace.bucket_name, path)
    except storage.exceptions.NotFound:
        raise Http404

    # Redirecting avoids streaming through Django and gives range requests for free.
    response = HttpResponseRedirect(
        storage.generate_download_url(
            bucket_name=workspace.bucket_name,
            target_key=key,
            # Never rendered as a page: on the filesystem backend the file is served from
            # the app origin, where an uploaded HTML or SVG file could run scripts with the
            # viewer's session. fetch(), <img> and range reads ignore this header.
            force_attachment=True,
        )
    )
    # Shorter than the lifetime of the shortest signed URL (10 minutes on GCS), so a cached
    # redirect never points to an expired URL, while repeated reads (map tiles) reuse it.
    response["Cache-Control"] = f"public, max-age={PUBLIC_FILE_CACHE_MAX_AGE}"
    response["Referrer-Policy"] = "no-referrer"
    return _with_open_cors(response)
