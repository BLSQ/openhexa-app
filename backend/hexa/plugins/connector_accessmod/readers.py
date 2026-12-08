"""
The only way the AccessMod worker opens uploaded files.

Left to itself, GDAL picks a format by sniffing the content, and formats such as VRT can point at other files or
URLs: an uploaded VRT once made the worker read its own environment, a few bytes at a time (HEXA-1982). Only formats
that cannot reference anything outside the upload are opened.
"""

import geopandas as gpd
import rasterio
from fiona.errors import DriverError
from rasterio.errors import RasterioIOError

RASTER_DRIVER = "GTiff"
VECTOR_DRIVERS = ["GPKG", "GeoJSON"]


class UnsupportedFormat(Exception):
    pass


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
