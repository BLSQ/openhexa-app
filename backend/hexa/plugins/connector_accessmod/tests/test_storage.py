import uuid

from django.test import override_settings

from hexa.core.test import TestCase
from hexa.plugins.connector_accessmod.models import Project
from hexa.plugins.connector_accessmod.storage import InvalidFileUri, get_object_key


@override_settings(ACCESSMOD_BUCKET_NAME="s3://accessmod/")
class GetObjectKeyTest(TestCase):
    def setUp(self):
        self.project = Project(id=uuid.uuid4())

    def test_key_in_project_folder(self):
        for key in [
            f"{self.project.id}/dem.tif",
            f"{self.project.id}/analysis//dem.tif",
            # Analysis outputs written when ACCESSMOD_BUCKET_NAME ended with a slash
            f"/{self.project.id}/analysis/dem.tif",
        ]:
            with self.subTest(key=key):
                self.assertEqual(
                    get_object_key(f"s3://accessmod/{key}", self.project), key
                )

    def test_rejects_uri_outside_project_folder(self):
        other = uuid.uuid4()
        for uri in [
            f"s3://other-bucket/{self.project.id}/dem.tif",
            f"s3://accessmod/{other}/dem.tif",
            f"s3://accessmod/{self.project.id}/../{other}/dem.tif",
            f"s3://accessmod/{self.project.id}/./dem.tif",
            f"s3://accessmod/{self.project.id}/",
            f"s3://accessmod//{other}/dem.tif",
            f"s3://accessmod/{self.project.id}-x/dem.tif",
            f"s3://accessmod/{self.project.id}",
            f"file:///accessmod/{self.project.id}/dem.tif",
            f"{self.project.id}/dem.tif",
        ]:
            with self.subTest(uri=uri), self.assertRaises(InvalidFileUri):
                get_object_key(uri, self.project)
