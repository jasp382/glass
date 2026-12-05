GLASS | Setup development environment
================

Steps:

1. Install the system dependencies for your Ubuntu version;
2. Clone the repository;
3. Create the Python virtual environment and install GLASS;
4. Configure connections, environment variables and the OSM configuration;
5. Check the installation.

## 1 - Install system dependencies

* [Ubuntu 26.04 LTS](dep/ub26.md) (Python 3.14, GDAL 3.12);
* [Ubuntu 24.04 LTS](dep/ub24.md) (Python 3.12, GDAL 3.8) - recommended while ub26 is not fully tested;
* [Ubuntu 22.04 LTS](dep/ub22.md) (legacy).

At least: Python + venv, GDAL (with `libgdal-dev`), GRASS and PostgreSQL/PostGIS.
QGIS, SAGA, R, OSM tools and Docker are only needed by the modules that use them.

## 2 - Clone the repository

```Bash
sudo apt install git -y

mkdir -p ~/code && git clone https://github.com/jasp382/glass ~/code/glass
```

## 3 - Python virtual environment

The environment uses `--system-site-packages` so that the GRASS (`grass.script`)
and QGIS (`qgis`, `PyQt`, `processing`) modules installed by apt are visible.
Packages installed with pip inside the environment take precedence over the
system ones.

```Bash
mkvirtualenv gs --system-site-packages
workon gs

pip install --upgrade pip setuptools wheel

# GLASS dependencies
cd ~/code/glass
pip install -r requirements.txt

# Optional dependencies (only for the modules listed in the file)
pip install -r requirements-extra.txt

# GDAL Python bindings, compiled against the system GDAL and the numpy of this environment
pip install --no-cache-dir GDAL=="$(gdal-config --version)"

# GLASS itself, in editable mode (replaces the old glass.pth file)
pip install -e ~/code/glass

# Record the exact versions that worked
pip freeze > ~/code/glass/requirements-lock.txt
```

**Why build GDAL with pip?** On Ubuntu 24.04 the apt package `python3-gdal` is
compiled against numpy 1.x. With numpy 2 in the environment, `osgeo.gdal_array`
fails with *"A module that was compiled using NumPy 1.x cannot be run in NumPy 2.x"*.
Building the bindings inside the environment avoids this. Do not create symbolic
links from `/usr/lib/python3/dist-packages/osgeo*` into the environment.

If `pip install GDAL` fails, check that `libgdal-dev` and `g++` are installed and
that `gdal-config --version` works.

Without virtualenvwrapper, the equivalent is:

```Bash
python3 -m venv ~/.virtualenvs/gs --system-site-packages
source ~/.virtualenvs/gs/bin/activate
```

## 4 - Configuration

### 4.1 - Connection files

The real connection files are not in the repository. Create them from the samples
in `glass/cons/` and fill in your values:

```Bash
cd ~/code/glass/glass/cons

cp con-postgresql_sample.json con-postgresql.json
cp con-geoserver_sample.json  con-geoserver.json   # only if you use GeoServer
cp api-keys-sample.json       api-keys.json        # only if you use external APIs
```

Never commit these files (or `.pgpass`): they contain passwords and API keys.

### 4.2 - PostgreSQL password file

```Bash
# one line per connection: host:port:database:user:password
echo "localhost:5432:*:postgres:YOUR_PASSWORD" >> ~/.pgpass
chmod 600 ~/.pgpass

echo "export PGPASSFILE=$HOME/.pgpass" >> ~/.bashrc
```

### 4.3 - Environment variables

```Bash
cat >> ~/.bashrc <<'EOF'
export GDAL_DATA=$(gdal-config --datadir)
export PROJ_DATA=/usr/share/proj
export OGR_XLSX_HEADERS=FORCE
# GLASS OSM configuration, used by the GDAL OSM driver (ogr2ogr, osgeo.ogr)
export OSM_CONFIG_FILE=$HOME/code/glass/conf/osmconf-gdal.ini
EOF

source ~/.bashrc
```

The `OSM_CONFIG_FILE` variable replaces the old step that overwrote
`/usr/share/gdal/osmconf.ini`. The system file stays untouched and is not
lost when GDAL is updated by apt.

If GDAL was compiled to `/usr/local` (Ubuntu 22.04), use `PROJ_DATA=/usr/local/share/proj`.

## 5 - Check the installation

```Bash
workon gs
python ~/code/glass/conf/check_env.py
```

The script reports the versions of Python, GDAL, PROJ, GEOS, GRASS, QGIS, PostgreSQL
and the main Python packages, and lists the modules that could not be imported.
