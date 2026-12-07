"""
Check the GLASS development environment.

Run inside the virtual environment:

    python ~/code/glass/conf/check_env.py

Prints the versions of the system tools and Python packages used by GLASS
and lists what is missing. Exit code 1 if a core dependency is missing.
"""

from __future__ import annotations

import importlib
import shutil
import subprocess
import sys

CORE = [
    "numpy", "pandas", "scipy", "shapely", "pyproj", "geopandas", "pyogrio",
    "fiona", "rasterio", "xarray", "dask", "rioxarray", "netCDF4", "psycopg2",
    "sqlalchemy", "geoalchemy2", "sklearn", "skimage", "matplotlib",
    "seaborn", "xlrd", "openpyxl", "requests", "bs4", "django",
    "rest_framework",
]

OPTIONAL = [
    "tweepy", "flickrapi", "pytube", "sentinelsat", "pystac_client",
    "numcodecs", "pysal", "pypdf", "mysql.connector", "polyline", "vincent",
    "rpy2", "qgis.core",
]

TOOLS = {
    "gdal-config": ["gdal-config", "--version"],
    "grass": ["grass", "--version"],
    "psql": ["psql", "--version"],
    "osmium": ["osmium", "--version"],
    "osmosis": ["osmosis", "-v"],
    "saga_cmd": ["saga_cmd", "--version"],
    "R": ["R", "--version"],
    "docker": ["docker", "--version"],
}


def version_of(name: str) -> str | None:
    """Import a module and return its version (None if it cannot be imported)."""
    try:
        mod = importlib.import_module(name)
    except Exception:
        return None
    return str(getattr(mod, "__version__", getattr(mod, "VERSION", "ok")))


def first_line(cmd: list[str]) -> str:
    """First non-empty output line of a command (stdout or stderr)."""
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except Exception as exc:
        return f"error: {exc}"
    out = (res.stdout or res.stderr).strip().splitlines()
    return out[0] if out else "?"


def main() -> int:
    print(f"Python      {sys.version.split()[0]}  ({sys.executable})")

    # GDAL bindings + numpy compatibility (gdal_array is what breaks with numpy 1/2 mismatch)
    try:
        from osgeo import gdal, ogr, osr  # noqa: F401
        from osgeo import gdal_array  # noqa: F401
        print(f"GDAL (py)   {gdal.__version__}  ({gdal.__file__})")
        print(f"PROJ        {osr.GetPROJVersionMajor()}.{osr.GetPROJVersionMinor()}."
              f"{osr.GetPROJVersionMicro()}")
        print(f"OSM config  {gdal.GetConfigOption('OSM_CONFIG_FILE') or '(GDAL default)'}")
    except Exception as exc:
        print(f"GDAL (py)   PROBLEM: {exc}")

    try:
        import shapely
        print(f"GEOS        {shapely.geos_version_string}")
    except Exception:
        pass

    print("\nSystem tools")
    for name, cmd in TOOLS.items():
        status = first_line(cmd) if shutil.which(cmd[0]) else "not found"
        print(f"  {name:<12} {status}")

    print("\nCore Python packages")
    missing = []
    for name in CORE:
        v = version_of(name)
        print(f"  {name:<16} {v or 'MISSING'}")
        if v is None:
            missing.append(name)

    print("\nOptional Python packages")
    for name in OPTIONAL:
        print(f"  {name:<16} {version_of(name) or '-'}")

    try:
        import glass
        print(f"\nglass        {glass.__file__}")
    except Exception as exc:
        print(f"\nglass        NOT IMPORTABLE: {exc}")
        missing.append("glass")

    if missing:
        print(f"\nMissing core dependencies: {', '.join(missing)}")
        return 1
    print("\nAll core dependencies found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
