import fiona
import rasterio
from django.test import SimpleTestCase
from fiona.errors import DriverError
from rasterio.errors import RasterioIOError

from hexa.plugins.connector_accessmod.readers import sandboxed_gdal


class SandboxedGdalTest(SimpleTestCase):
    def test_requests_go_to_closed_port(self):
        for path in [
            "/vsicurl/http://example.com/dem.tif",
            "/vsis3/hexa-accessmod/dem.tif",
            "/vsigs/hexa-accessmod/dem.tif",
        ]:
            with (
                self.subTest(path=path),
                sandboxed_gdal(),
                self.assertRaisesRegex(RasterioIOError, "port 1\\b"),
            ):
                rasterio.open(path)

    def test_vector_requests_go_to_closed_port(self):
        # fiona only logs the reason, its exception is generic
        with (
            sandboxed_gdal(),
            self.assertLogs("fiona._err") as logs,
            self.assertRaises(DriverError),
        ):
            fiona.open("/vsis3/hexa-accessmod/clinics.gpkg")
        self.assertRegex("\n".join(logs.output), "port 1\\b")
