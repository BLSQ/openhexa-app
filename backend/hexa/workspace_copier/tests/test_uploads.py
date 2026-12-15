import base64
import io
from unittest.mock import MagicMock, call, patch
from urllib.parse import quote

import httpx
from django.test import SimpleTestCase

from hexa.workspace_copier.transport import GraphQLError
from hexa.workspace_copier.uploads import (
    AZURE_PUT_ATTEMPTS,
    takes_block_uploads,
    upload_to_storage,
)

UPLOAD_URL = "https://account.blob.core.windows.net/hexa-datasets/td-1/tv-1/data.csv?sig=signature"
REFRESHED_URL = UPLOAD_URL.replace("signature", "refreshed")
AZURE_HEADERS = {"x-ms-blob-type": "BlockBlob", "Content-Type": "text/csv"}


def _block_id(index):
    return base64.b64encode(f"{index:032d}".encode()).decode()


def _block_url(index, upload_url=UPLOAD_URL):
    return f"{upload_url}&comp=block&blockid={quote(_block_id(index), safe='')}"


def _response(status_code=201, text=""):
    return MagicMock(status_code=status_code, is_success=status_code < 400, text=text)


class UploadTestCase(SimpleTestCase):
    def setUp(self):
        self.http_client = MagicMock()
        self.http_client.put.return_value = _response()
        self.refresh_url = MagicMock(return_value=REFRESHED_URL)
        sleep_patcher = patch("hexa.workspace_copier.uploads.time.sleep")
        self.mock_sleep = sleep_patcher.start()
        self.addCleanup(sleep_patcher.stop)

    def _upload(self, payload, headers=AZURE_HEADERS):
        content = payload if hasattr(payload, "read") else io.BytesIO(payload)
        upload_to_storage(
            UPLOAD_URL,
            headers,
            content,
            self.http_client,
            label="data.csv",
            refresh_url=self.refresh_url,
        )

    def _put_urls(self):
        return [c.args[0] for c in self.http_client.put.call_args_list]


class SinglePutTest(UploadTestCase):
    def test_content_that_fits_uses_a_single_put(self):
        self._upload(b"0123456789")

        self.assertEqual(self._put_urls(), [UPLOAD_URL])
        self.assertEqual(
            self.http_client.put.call_args.kwargs["headers"], AZURE_HEADERS
        )

    @patch("hexa.workspace_copier.uploads.AZURE_MAX_SINGLE_PUT_SIZE", 4)
    def test_large_content_on_a_non_azure_backend_still_uses_a_single_put(self):
        self._upload(b"0123456789", headers={"Content-Type": "text/csv"})

        self.assertEqual(self._put_urls(), [UPLOAD_URL])

    @patch("hexa.workspace_copier.uploads.AZURE_MAX_SINGLE_PUT_SIZE", 4)
    def test_size_is_counted_from_the_current_position(self):
        content = io.BytesIO(b"0123456789")
        content.seek(7)

        self._upload(content)

        self.assertEqual(self._put_urls(), [UPLOAD_URL])
        self.assertEqual(content.tell(), 7)

    def test_a_failed_put_raises_with_the_response_body(self):
        self.http_client.put.return_value = _response(403, text="AccessDenied")

        with self.assertRaises(GraphQLError) as ctx:
            self._upload(b"0123")

        self.assertIn("data.csv", str(ctx.exception))
        self.assertIn("AccessDenied", str(ctx.exception))
        self.refresh_url.assert_not_called()

    def test_only_azure_headers_take_block_uploads(self):
        self.assertTrue(takes_block_uploads(AZURE_HEADERS))
        self.assertFalse(takes_block_uploads({"Content-Type": "text/csv"}))


@patch("hexa.workspace_copier.uploads.AZURE_MAX_SINGLE_PUT_SIZE", 3)
@patch("hexa.workspace_copier.uploads.AZURE_BLOCK_SIZE", 4)
class UploadByBlocksTest(UploadTestCase):
    def test_blocks_are_staged_then_committed(self):
        self._upload(b"0123456789")

        calls = self.http_client.put.call_args_list
        self.assertEqual(
            self._put_urls(),
            [*(_block_url(i) for i in range(3)), f"{UPLOAD_URL}&comp=blocklist"],
        )
        self.assertEqual(
            [c.kwargs["content"] for c in calls[:3]],
            [b"0123", b"4567", b"89"],
        )
        # A block request must not claim to be a whole blob; the blob's content
        # type is set on the commit instead.
        self.assertEqual([c.kwargs["headers"] for c in calls[:3]], [{}] * 3)
        commit = calls[-1]
        self.assertEqual(
            commit.kwargs["headers"], {"x-ms-blob-content-type": "text/csv"}
        )
        self.assertEqual(
            commit.kwargs["content"],
            '<?xml version="1.0" encoding="utf-8"?><BlockList>'
            f"<Latest>{_block_id(0)}</Latest><Latest>{_block_id(1)}</Latest>"
            f"<Latest>{_block_id(2)}</Latest>"
            "</BlockList>".encode(),
        )

    def test_expired_signed_url_is_refreshed_mid_upload(self):
        self.http_client.put.side_effect = [_response(403), _response(), _response()]

        self._upload(b"0123")

        self.assertEqual(
            self._put_urls(),
            [
                _block_url(0),
                _block_url(0, REFRESHED_URL),
                # The remaining requests keep using the refreshed URL.
                f"{REFRESHED_URL}&comp=blocklist",
            ],
        )
        self.mock_sleep.assert_not_called()

    def test_a_rejected_block_raises_without_retrying(self):
        self.http_client.put.return_value = _response(400, text="boom")

        with self.assertRaises(GraphQLError) as ctx:
            self._upload(b"0123")

        self.assertIn("data.csv", str(ctx.exception))
        self.assertIn("boom", str(ctx.exception))
        self.http_client.put.assert_called_once()
        self.mock_sleep.assert_not_called()

    def test_a_transient_failure_is_retried_with_backoff(self):
        self.http_client.put.side_effect = [
            _response(503),
            httpx.ReadError("connection reset"),
            _response(),
            _response(),
        ]

        self._upload(b"0123")

        self.assertEqual(
            self._put_urls(),
            [_block_url(0)] * 3 + [f"{UPLOAD_URL}&comp=blocklist"],
        )
        self.assertEqual(self.mock_sleep.call_args_list, [call(2), call(4)])

    def test_a_block_that_keeps_failing_raises_once_attempts_run_out(self):
        self.http_client.put.return_value = _response(503, text="ServerBusy")

        with self.assertRaises(GraphQLError) as ctx:
            self._upload(b"0123")

        self.assertIn("ServerBusy", str(ctx.exception))
        self.assertEqual(self.http_client.put.call_count, AZURE_PUT_ATTEMPTS)

    def test_a_connection_that_keeps_failing_raises_the_transport_error(self):
        self.http_client.put.side_effect = httpx.ConnectError("unreachable")

        with self.assertRaises(httpx.ConnectError):
            self._upload(b"0123")

        self.assertEqual(self.http_client.put.call_count, AZURE_PUT_ATTEMPTS)
