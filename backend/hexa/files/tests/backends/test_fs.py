import os
import shutil
from io import BytesIO
from pathlib import Path
from tempfile import mkdtemp
from types import SimpleNamespace
from unittest.mock import patch

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile

from hexa.core.test import TestCase
from hexa.datasets.api import generate_download_url as generate_dataset_download_url
from hexa.files.backends.fs import FileSystemStorage
from hexa.files.tests.backends.base import StorageTestMixin


class FileSystemStorageTest(StorageTestMixin, TestCase):
    storage = None

    def setUp(self):
        super().setUp()
        self.data_directory = Path(mkdtemp())
        self.storage = FileSystemStorage(
            data_dir=self.data_directory,
        )

    def tearDown(self) -> None:
        super().tearDown()
        shutil.rmtree(self.data_directory)

    def test_suspicious_create_bucket(self):
        for path in ["../test", "/test", "../../test", "dir/subdir"]:
            with self.assertRaises(self.storage.exceptions.SuspiciousFileOperation):
                self.storage.create_bucket(path)

    def test_path(self):
        self.assertEqual(
            self.storage.path("my-dir/my-subdir/my-file.png"),
            self.data_directory / "my-dir/my-subdir/my-file.png",
        )
        self.assertEqual(
            self.storage.path("my-dir/../my-dir/my-subdir/my-file.png"),
            self.data_directory / "my-dir/my-subdir/my-file.png",
        )

        with self.assertRaises(self.storage.exceptions.SuspiciousFileOperation):
            self.storage.path("../my-dir/my-subdir/my-file.png")

    def test_create_bucket_folder_suspicious_path(self):
        self.storage.create_bucket("my-bucket")
        self.storage.create_bucket("my-second-bucket")
        self.storage.create_bucket_folder("my-bucket", "my-dir")

        self.assertTrue(self.storage.exists("my-bucket/my-dir"))
        self.assertTrue(os.path.lexists(self.storage.path("my-bucket/my-dir")))

        self.assertTrue(self.storage.exists("my-second-bucket"))
        self.assertFalse(self.storage.exists("my-second-bucket/my-dir"))

        with self.assertRaises(self.storage.exceptions.SuspiciousFileOperation):
            self.storage.create_bucket_folder(
                "my-bucket", "../my-second-bucket/my-second-dir"
            )
        self.assertFalse(
            os.path.lexists(self.storage.path("my-second-bucket/my-second-dir"))
        )
        self.assertFalse(
            os.path.lexists(self.data_directory / "my-bucket/my-second-dir")
        )

    def test_object_key_cannot_escape_its_bucket(self):
        self.storage.create_bucket("my-bucket")
        self.storage.create_bucket("other-bucket")
        with self.assertRaises(self.storage.exceptions.SuspiciousFileOperation):
            self.storage.save_object("my-bucket", "../other-bucket/x.txt", b"data")
        self.assertFalse((self.data_directory / "other-bucket/x.txt").exists())

    def test_valid_filenames(self):
        self.storage.create_bucket("default-bucket")
        dir_obj = self.storage.create_bucket_folder("default-bucket", "éà_?_d 1")
        self.assertEqual(dir_obj.name, "éà__d_1")

    def test_deep_save_object(self):
        self.storage.create_bucket("default-bucket")
        self.storage.save_object(
            "default-bucket", "dir1/dir2/file.txt", b"Hello, world!"
        )
        self.assertTrue(
            (self.data_directory / "default-bucket/dir1/dir2/file.txt").exists()
        )

        self.storage.save_object("default-bucket", "dir1/file2.txt", b"Hello, world!")
        self.assertTrue(
            (self.data_directory / "default-bucket/dir1/file2.txt").exists()
        )

    def test_list_bucket_objects_with_prefix_and_query(self):
        self.storage.create_bucket("default-bucket")
        self.storage.save_object("default-bucket", "prefix/found.txt", b"Hello, world!")
        self.storage.save_object("default-bucket", "prefix/.found.txt", b"Hidden file")
        self.storage.save_object("default-bucket", "tada/found-2.txt", b"Hello, world!")

        self.assertEqual(
            0,
            len(
                self.storage.list_bucket_objects("default-bucket", query="found").items
            ),
        )

        res = self.storage.list_bucket_objects(
            "default-bucket", prefix="prefix", query="found"
        )
        self.assertEqual(len(res.items), 1)
        self.assertEqual(res.items[0].name, "found.txt")

        res = self.storage.list_bucket_objects(
            "default-bucket", prefix="tada", query="found"
        )
        self.assertEqual(len(res.items), 1)
        self.assertEqual(res.items[0].name, "found-2.txt")

    def test_generate_upload_url(self):
        self.storage.create_bucket("default-bucket")
        url, _ = self.storage.generate_upload_url(
            bucket_name="default-bucket",
            target_key="file.txt",
            content_type="text/plain",
        )
        self.assertTrue(url.startswith("http://localhost:8000/files/up/"))
        token = url.split("/")[-2]

        self.assertEqual(
            self.storage._get_payload_from_token(token),
            {"bucket_name": "default-bucket", "file_path": "file.txt"},
        )

    def test_upload_file(self):
        self.storage.create_bucket("default-bucket")

        file_data = BytesIO(b"This is a test file2.")
        uploaded_file = SimpleUploadedFile(
            "test_file.txt", file_data.getvalue(), content_type="text/plain"
        )

        url, _ = self.storage.generate_upload_url(
            bucket_name="default-bucket",
            target_key="test_file.txt",
            content_type="text/plain",
        )
        with patch("hexa.files.views.storage", self.storage):
            resp = self.client.post(
                url,
                data={"file": uploaded_file},
                format="multipart",
                HTTP_X_METHOD_OVERRIDE="PUT",
            )
        self.assertEqual(resp.status_code, 201)

    def test_upload_file_expired_token(self):
        self.storage.create_bucket("default-bucket")

        file_data = BytesIO(b"This is a test file.")
        uploaded_file = SimpleUploadedFile(
            "test_file.txt", file_data.getvalue(), content_type="text/plain"
        )

        # Expire the token
        self.storage._token_max_age = 0

        url, _ = self.storage.generate_upload_url(
            bucket_name="default-bucket",
            target_key="test_file.txt",
            content_type="text/plain",
        )
        with patch("hexa.files.views.storage", self.storage):
            resp = self.client.post(
                url,
                data={"file": uploaded_file},
                format="multipart",
                HTTP_X_METHOD_OVERRIDE="PUT",
            )
        self.assertEqual(resp.status_code, 400)

        # Put back a greater expiration time
        self.storage._token_max_age = 60 * 60
        with patch("hexa.files.views.storage", self.storage):
            resp = self.client.post(
                url,
                data={"file": uploaded_file},
                format="multipart",
                HTTP_X_METHOD_OVERRIDE="PUT",
            )
        self.assertEqual(resp.status_code, 201)

    def test_download_file_is_sandboxed(self):
        self.storage.create_bucket("default-bucket")
        self.storage.save_object(
            "default-bucket", "evil.html", b"<script>alert(1)</script>"
        )
        url = self.storage.generate_download_url(
            bucket_name="default-bucket", target_key="evil.html"
        )

        with patch("hexa.files.views.storage", self.storage):
            resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Security-Policy"], "sandbox")

    def _download(self, key, content, **headers):
        self.storage.create_bucket("default-bucket")
        self.storage.save_object("default-bucket", key, content)
        url = self.storage.generate_download_url(
            bucket_name="default-bucket", target_key=key
        )
        with patch("hexa.files.views.storage", self.storage):
            return self.client.get(url, headers=headers)

    def test_download_file_advertises_ranges(self):
        resp = self._download("tiles.pmtiles", bytes(range(100)))

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Accept-Ranges"], "bytes")
        self.assertEqual(resp["Content-Length"], "100")
        self.assertEqual(b"".join(resp.streaming_content), bytes(range(100)))

    def test_download_file_range(self):
        resp = self._download("tiles.pmtiles", bytes(range(100)), Range="bytes=10-19")

        self.assertEqual(resp.status_code, 206)
        self.assertEqual(resp["Content-Range"], "bytes 10-19/100")
        self.assertEqual(resp["Content-Length"], "10")
        self.assertEqual(resp["Accept-Ranges"], "bytes")
        self.assertEqual(resp["Content-Security-Policy"], "sandbox")
        self.assertEqual(b"".join(resp.streaming_content), bytes(range(10, 20)))

    def test_download_file_suffix_range(self):
        resp = self._download("tiles.pmtiles", bytes(range(100)), Range="bytes=-5")

        self.assertEqual(resp.status_code, 206)
        self.assertEqual(resp["Content-Range"], "bytes 95-99/100")
        self.assertEqual(b"".join(resp.streaming_content), bytes(range(95, 100)))

    def test_download_file_range_larger_than_a_block(self):
        content = bytes(range(256)) * 100
        resp = self._download("tiles.pmtiles", content, Range="bytes=1000-")

        self.assertEqual(resp.status_code, 206)
        self.assertEqual(resp["Content-Length"], str(len(content) - 1000))
        self.assertEqual(b"".join(resp.streaming_content), content[1000:])

    def test_download_file_range_not_satisfiable(self):
        resp = self._download("tiles.pmtiles", bytes(range(100)), Range="bytes=100-")

        self.assertEqual(resp.status_code, 416)
        self.assertEqual(resp["Content-Range"], "bytes */100")

    def test_download_file_multiple_ranges_served_in_full(self):
        resp = self._download(
            "tiles.pmtiles", bytes(range(100)), Range="bytes=0-9,20-29"
        )

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(b"".join(resp.streaming_content), bytes(range(100)))

    def test_download_file_if_range_served_in_full(self):
        resp = self._download(
            "tiles.pmtiles",
            bytes(range(100)),
            Range="bytes=10-19",
            **{"If-Range": '"old-version"'},
        )

        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("Content-Range", resp)
        self.assertEqual(b"".join(resp.streaming_content), bytes(range(100)))

    def test_head_download_file_ignores_range(self):
        self.storage.create_bucket("default-bucket")
        self.storage.save_object("default-bucket", "tiles.pmtiles", bytes(100))
        url = self.storage.generate_download_url(
            bucket_name="default-bucket", target_key="tiles.pmtiles"
        )
        for header in ["bytes=10-19", "bytes=100-"]:
            with self.subTest(range=header):
                with patch("hexa.files.views.storage", self.storage):
                    resp = self.client.head(url, headers={"Range": header})

                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp["Content-Length"], "100")
                self.assertNotIn("Content-Range", resp)

    def test_download_file_range_keeps_attachment(self):
        self.storage.create_bucket("default-bucket")
        self.storage.save_object("default-bucket", "data.parquet", bytes(100))
        url = self.storage.generate_download_url(
            bucket_name="default-bucket",
            target_key="data.parquet",
            force_attachment=True,
        )
        with patch("hexa.files.views.storage", self.storage):
            resp = self.client.get(url, headers={"Range": "bytes=0-9"})

        self.assertEqual(resp.status_code, 206)
        self.assertIn("attachment", resp["Content-Disposition"])

    def test_download_dataset_file_range(self):
        bucket = settings.WORKSPACE_DATASETS_BUCKET
        self.storage.create_bucket(bucket)
        self.storage.save_object(bucket, "dataset/v1/tiles.pmtiles", bytes(range(100)))
        with patch("hexa.datasets.api.storage", self.storage):
            url = generate_dataset_download_url(
                SimpleNamespace(uri="dataset/v1/tiles.pmtiles")
            )
        with patch("hexa.files.views.storage", self.storage):
            resp = self.client.get(url, headers={"Range": "bytes=0-9"})

        self.assertEqual(resp.status_code, 206)
        self.assertEqual(resp["Content-Range"], "bytes 0-9/100")
        self.assertEqual(b"".join(resp.streaming_content), bytes(range(10)))

    def test_head_download_file(self):
        self.storage.create_bucket("default-bucket")
        self.storage.save_object("default-bucket", "tiles.pmtiles", b"a" * 1000)
        url = self.storage.generate_download_url(
            bucket_name="default-bucket", target_key="tiles.pmtiles"
        )
        with patch("hexa.files.views.storage", self.storage):
            # Browsers always send Accept-Encoding: gzip.
            resp = self.client.head(url, headers={"Accept-Encoding": "gzip"})

        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("Content-Encoding", resp)
        self.assertEqual(resp["Content-Length"], "1000")
        self.assertEqual(resp["Accept-Ranges"], "bytes")

    def test_download_file_is_readable_cross_origin(self):
        resp = self._download(
            "tiles.pmtiles",
            bytes(range(100)),
            Range="bytes=0-9",
            Origin="https://app.webapps.example.com",
        )

        self.assertEqual(resp.status_code, 206)
        self.assertEqual(resp["Access-Control-Allow-Origin"], "*")
        self.assertIn("Content-Range", resp["Access-Control-Expose-Headers"])
        self.assertNotIn("Access-Control-Allow-Credentials", resp)

    def test_download_file_preflight(self):
        resp = self.client.options(
            "/files/dl/some-token/",
            headers={
                "Origin": "https://app.webapps.example.com",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "range",
            },
        )

        self.assertEqual(resp.status_code, 204)
        self.assertEqual(resp["Access-Control-Allow-Origin"], "*")
        self.assertIn("Range", resp["Access-Control-Allow-Headers"])

    def test_download_file_preflight_from_webapp_origin(self):
        # Web app origins are answered by django-cors-headers (see hexa.webapps.apps), and
        # browsers preflight suffix ranges (bytes=-N), so CORS_ALLOW_HEADERS needs "range".
        webapp_origin = f"https://probe-app.{settings.WEBAPPS_DOMAIN_HOST}"
        resp = self.client.options(
            "/files/dl/sometoken/",
            headers={
                "Origin": webapp_origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "range",
            },
        )

        self.assertEqual(resp["Access-Control-Allow-Origin"], webapp_origin)
        self.assertIn("range", resp["Access-Control-Allow-Headers"].lower())

    def test_get_mount_config(self):
        self.assertEqual(
            self.storage.get_bucket_mount_config("my_bucket"),
            {"WORKSPACE_STORAGE_MOUNT_PATH": str(self.data_directory / "my_bucket")},
        )

    def test_delete_bucket(self):
        self.storage.create_bucket("default-bucket")
        self.assertTrue((self.data_directory / "default-bucket").exists())
        self.storage.delete_bucket("default-bucket")
        self.assertFalse(self.storage.exists("default-bucket"))

    def test_delete_bucket_not_empty(self):
        self.storage.create_bucket("default-bucket")
        self.storage.save_object("default-bucket", "file.txt", b"Hello, world!")
        with self.assertRaises(self.storage.exceptions.BadRequest):
            self.storage.delete_bucket("default-bucket")
        self.assertTrue(self.storage.exists("default-bucket"))

        self.storage.delete_bucket("default-bucket", force=True)
        self.assertFalse(self.storage.exists("default-bucket"))
