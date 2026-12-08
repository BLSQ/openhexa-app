"""
The only way the AccessMod worker opens uploaded files.

Left to itself, GDAL picks a format by sniffing the content, and formats such as VRT can point at other files or
URLs: an uploaded VRT once made the worker read its own environment, a few bytes at a time (HEXA-1982). Only formats
that cannot reference anything outside the upload are opened, and ``sandboxed_gdal`` limits what GDAL can reach
should one of them ever manage to.
"""

from contextlib import contextmanager

import fiona
import geopandas as gpd
import rasterio
from fiona.errors import DriverError
from rasterio.errors import RasterioIOError

RASTER_DRIVER = "GTiff"
VECTOR_DRIVERS = ["GPKG", "GeoJSON"]

# GDAL_SKIP=VRT would be the natural option, but GDAL only reads it when it registers its drivers, before any of
# this runs: it belongs in the worker's environment.
SANDBOX_OPTIONS = {
    # Every request GDAL makes (/vsicurl/, /vsis3/, /vsigs/, http://...) goes to a closed port, unsigned: the
    # worker's own cloud credentials are never used.
    "GDAL_HTTP_PROXY": "http://127.0.0.1:1",
    "GDAL_HTTPS_PROXY": "http://127.0.0.1:1",
    "AWS_NO_SIGN_REQUEST": "YES",
    "GS_NO_SIGN_REQUEST": "YES",
    # A GPKG is an SQLite database, which could otherwise attach other files
    "OGR_SQLITE_ALLOW_EXTERNAL_ACCESS": "NO",
}


class UnsupportedFormat(Exception):
    pass


@contextmanager
def sandboxed_gdal():
    """Apply ``SANDBOX_OPTIONS`` to the GDAL of both rasterio and fiona, which each ship their own."""
    with rasterio.Env(**SANDBOX_OPTIONS), fiona.Env(**SANDBOX_OPTIONS):
        yield


def open_raster(path: str) -> rasterio.DatasetReader:
    try:
        return rasterio.open(path, driver=RASTER_DRIVER)
    except RasterioIOError as e:
        raise UnsupportedFormat from e


def read_vector(path: str) -> gpd.GeoDataFrame:
    try:
        # pyogrio, the default engine, cannot restrict the drivers it tries
        return gpd.read_file(path, engine="fiona", enabled_drivers=VECTOR_DRIVERS)
    except DriverError as e:
        raise UnsupportedFormat from e
