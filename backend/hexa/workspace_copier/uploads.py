"""Upload to a presigned storage URL, shared by the files and datasets copiers.

``upload_to_storage`` is the entry point. It sends a single PUT whenever the
backend accepts the content that way, and stages it block by block on Azure
Blob Storage when it is larger than a single Put Blob may be.
"""

import base64
import os
import time
from collections.abc import Callable
from typing import IO
from urllib.parse import quote

import httpx

from hexa.workspace_copier.transport import GraphQLError

AZURE_BLOB_TYPE_HEADER = "x-ms-blob-type"
"""Only the Azure backend asks for this header, which is how it is recognised."""
AZURE_MAX_SINGLE_PUT_SIZE = 5000 * 1024 * 1024
"""Azure's Put Blob limit: a larger blob has to be staged block by block."""
AZURE_BLOCK_SIZE = 64 * 1024 * 1024
"""Each block is held in memory while it is sent, so this bounds memory use."""
AZURE_PUT_ATTEMPTS = 5
AZURE_RETRY_BACKOFF = 2
"""Seconds to wait before the first retry of a request; doubled on each retry."""
AZURE_RETRYABLE_STATUS_CODES = frozenset({408, 429, 500, 502, 503, 504})


def takes_block_uploads(headers: dict[str, str]) -> bool:
    """Whether the upload these presigned ``headers`` belong to can be staged by blocks."""
    return AZURE_BLOB_TYPE_HEADER in headers


def upload_to_storage(
    upload_url: str,
    headers: dict[str, str],
    content: IO[bytes],
    http_client: httpx.Client,
    *,
    label: str,
    refresh_url: Callable[[], str],
) -> None:
    """Send ``content``, read from its current position, to a presigned upload URL.

    ``headers`` are the ones handed out with the URL and must carry the
    ``Content-Type`` of the content. ``label`` names the file in error messages.
    ``refresh_url`` returns a new presigned URL for the same object; it is only
    called when a block upload outlives the URL it started with.
    """
    start = content.tell()
    size = content.seek(0, os.SEEK_END) - start
    content.seek(start)

    if takes_block_uploads(headers) and size > AZURE_MAX_SINGLE_PUT_SIZE:
        _azure_upload_by_blocks(
            upload_url,
            headers["Content-Type"],
            content,
            http_client,
            label,
            refresh_url,
        )
        return

    # httpx derives Content-Length from the file object. Without a known length
    # it would fall back to chunked transfer encoding, which presigned PUT
    # endpoints reject.
    response = http_client.put(upload_url, content=content, headers=headers)
    if not response.is_success:
        raise GraphQLError(
            f"upload of '{label}' returned HTTP {response.status_code}: "
            f"{response.text[:500]}"
        )


def _azure_upload_by_blocks(
    upload_url: str,
    content_type: str,
    content: IO[bytes],
    http_client: httpx.Client,
    label: str,
    refresh_url: Callable[[], str],
) -> None:
    """Stage ``content`` on Azure Blob Storage block by block, then commit the blob."""

    def put(query: str, body: bytes, headers: dict[str, str] | None = None) -> None:
        """Send one request, riding out transient failures and URL expiry.

        Staging a block and committing the block list are both idempotent, so a
        request can be replayed: losing one must not cost the blocks already
        staged, which for a multi-gigabyte file is most of the upload.
        """
        nonlocal upload_url
        refreshed = False
        failures = 0
        while True:
            try:
                response = http_client.put(
                    f"{upload_url}&{query}", content=body, headers=headers or {}
                )
            except httpx.TransportError:
                failures += 1
                if failures == AZURE_PUT_ATTEMPTS:
                    raise
            else:
                if response.is_success:
                    return
                if response.status_code in (401, 403) and not refreshed:
                    # Signed URLs expire after an hour, which a multi-gigabyte
                    # upload can outlive. A fresh URL points at the same blob,
                    # so the blocks staged so far stay valid and only this
                    # request has to be replayed.
                    upload_url = refresh_url()
                    refreshed = True
                    continue
                failures += 1
                if (
                    response.status_code not in AZURE_RETRYABLE_STATUS_CODES
                    or failures == AZURE_PUT_ATTEMPTS
                ):
                    raise GraphQLError(
                        f"upload of '{label}' ({query}) returned HTTP "
                        f"{response.status_code}: {response.text[:500]}"
                    )
            time.sleep(AZURE_RETRY_BACKOFF * 2 ** (failures - 1))

    block_ids: list[str] = []
    while block := content.read(AZURE_BLOCK_SIZE):
        # Block ids must be unique within the blob and all decode to the same length.
        block_id = base64.b64encode(f"{len(block_ids):032d}".encode()).decode()
        put(f"comp=block&blockid={quote(block_id, safe='')}", block)
        block_ids.append(block_id)

    blocks = "".join(f"<Latest>{block_id}</Latest>" for block_id in block_ids)
    put(
        "comp=blocklist",
        f'<?xml version="1.0" encoding="utf-8"?><BlockList>{blocks}</BlockList>'.encode(),
        # The content type of the blob itself, not of this request.
        {"x-ms-blob-content-type": content_type},
    )
