Dependencies glass-desktop in Ubuntu 22.04
====================

> **Legacy.** Kept for reference. For new installations use [ub24.md](ub24.md) or [ub26.md](ub26.md) and the requirements files described in [conf_dev.md](../conf_dev.md).

## 1- Install Python, Pip and Virtualenv ##

```Bash
sudo apt update
sudo apt install software-properties-common
sudo apt install python3 python3-pip -y
sudo apt install python3-dev python3-virtualenv python3-venv virtualenvwrapper -y

sudo -H pip3 install --upgrade pip

echo "export VIRTUALENVWRAPPER_PYTHON=/usr/bin/python3" | sudo tee --append ~/.bashrc
echo "export WORKON_HOME=~/.virtualenvs" | sudo tee --append ~/.bashrc
echo "export VIRTUALENVWRAPPER_VIRTUALENV=/usr/bin/virtualenv" | sudo tee --append ~/.bashrc
echo "source /usr/share/virtualenvwrapper/virtualenvwrapper.sh" | sudo tee --append ~/.bashrc

source ~/.bashrc
```


## 2- Setup Docker:

Install Docker

```Bash
sudo apt install apt-transport-https ca-certificates curl software-properties-common -y

curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt update

sudo apt install docker-ce -y
```

Use docker without sudo:

```Bash
sudo usermod -aG docker ${USER}

su - ${USER}

id -nG
```


## 3 - Install GDAL and GRASS GIS: ##

```Bash
# be sure to have an updated system
sudo apt-get update && sudo apt-get upgrade -y

# install PROJ
sudo apt-get install libproj-dev proj-data proj-bin unzip -y

# install GEOS
sudo apt-get install libgeos-dev -y

# install GDAL
sudo apt-get install libgdal-dev python3-gdal gdal-bin -y

# install PDAL (optional)
sudo apt-get install libpdal-dev pdal -y

# Install dependencies:
sudo apt-get install build-essential flex make bison gcc libgcc1 g++ ccache python3 python3-dev python3-opengl python3-wxgtk4.0 python3-dateutil libgsl-dev python3-numpy wx3.0-headers wx-common libwxgtk3.0-gtk3-dev libwxbase3.0-dev libncurses5-dev libbz2-dev zlib1g-dev gettext libtiff5-dev libpnglite-dev libcairo2 libcairo2-dev sqlite3 libsqlite3-dev libpdal-dev libpq-dev libreadline-dev libfreetype6-dev libfftw3-3 libfftw3-dev libboost-thread-dev libboost-program-options-dev  libpdal-dev subversion libzstd-dev checkinstall libglu1-mesa-dev libxmu-dev ghostscript wget -y

sudo apt-get install ffmpeg libavutil-dev ffmpeg2theora libffmpegthumbnailer-dev libavcodec-dev libxmu-dev libavformat-dev libswscale-dev -y

# Download GRASS GIS 7.8:

cd ~ && wget https://github.com/OSGeo/grass/archive/refs/tags/7.8.7.tar.gz && tar -xzvf 7.8.7.tar.gz


# "configure" source code for local machine (checks for CPU type etc):
MYCFLAGS='-O2 -fPIC -fno-common -fexceptions -std=gnu99 -fstack-protector -m64'
#MYCXXFLAGS=''
MYLDFLAGS='-Wl,--no-undefined -Wl,-z,now'


# Compile 7.8

cd ~/grass-7.8.7

LDFLAGS="$MYLDFLAGS" CFLAGS="$MYCFLAGS" CXXFLAGS="$MYCXXFLAGS" ./configure \
  --with-cxx \
  --enable-largefile \
  --with-proj --with-proj-share=/usr/share/proj \
  --with-gdal=/usr/bin/gdal-config \
  --with-python \
  --with-geos \
  --with-sqlite \
  --with-nls \
  --with-zstd \
  --with-pdal \
  --with-cairo --with-cairo-ldflags=-lfontconfig \
  --with-freetype=yes --with-freetype-includes="/usr/include/freetype2/" \
  --with-wxwidgets \
  --with-fftw \
  --with-motif \
  --with-opengl-libs=/usr/include/GL \
  --with-postgres=yes --with-postgres-includes="/usr/include/postgresql" \
  --without-netcdf \
  --without-mysql \
  --without-odbc \
  --without-openmp \
  --without-ffmpeg

make -j4

sudo make install

```

**Set GDALDATA environment variable:**

```Bash
echo "export GDAL_DATA=/usr/share/gdal" | sudo tee --append ~/.bashrc
echo "export PROJ_LIB=/usr/share/proj" | sudo tee --append ~/.bashrc
echo "export OGR_XLSX_HEADERS=FORCE" | sudo tee --append ~/.bashrc
source ~/.bashrc
```


## 4 - Install PostgreSQL and PostGIS ##

```Bash
#Import the repository key from https://www.postgresql.org/media/keys/ACCC4CF8.asc:
sudo apt install curl ca-certificates gnupg
curl https://www.postgresql.org/media/keys/ACCC4CF8.asc | gpg --dearmor | sudo tee /etc/apt/trusted.gpg.d/apt.postgresql.org.gpg >/dev/null

# Create the file repository configuration:
sudo sh -c 'echo "deb http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list'

# Update the package lists:
sudo apt-get update

# Install the latest version of PostgreSQL.
# If you want a specific version, use 'postgresql-15' or similar instead of 'postgresql':
sudo apt install postgresql-client-16 postgis postgresql-common postgresql-16 postgresql-16-postgis-3 netcat postgresql-16-ogr-fdw postgresql-16-postgis-3-scripts postgresql-plpython3-16 postgresql-16-pgrouting postgresql-server-dev-16 postgresql-16-cron -y
```
	
**PostGIS basic configuration:**

```Bash
sudo -u postgres psql -p 5432 -c "ALTER USER postgres PASSWORD 'admin';"
sudo -u postgres psql -p 5432 -c "CREATE USER inescc WITH SUPERUSER PASSWORD 'admin';"
sudo -u postgres psql -p 5432 -c "CREATE USER replicator WITH REPLICATION PASSWORD 'admin';"
sudo -u postgres psql -p 5432 -c "CREATE EXTENSION postgis;"
sudo -u postgres psql -p 5432 -c "CREATE EXTENSION postgis_topology;"
sudo -u postgres createdb -p 5432 postgis_template
sudo -u postgres psql -p 5432 -d postgis_template -c "UPDATE pg_database SET datistemplate=true WHERE datname='postgis_template'"
sudo -u postgres psql -p 5432 -d postgis_template -c "CREATE EXTENSION hstore;"
sudo -u postgres psql -p 5432 -d postgis_template -c "CREATE EXTENSION tablefunc;"
sudo -u postgres psql -p 5432 -d postgis_template -c "CREATE EXTENSION postgis;"
sudo -u postgres psql -p 5432 -d postgis_template -c "CREATE EXTENSION postgis_raster;"
sudo -u postgres psql -p 5432 -d postgis_template -c "CREATE EXTENSION postgis_topology;"
sudo -u postgres psql -p 5432 -d postgis_template -c "CREATE EXTENSION pgrouting;"
```


## 5 - Install GeoServer: ##

**5.1 - Install Apache2:**

```Bash
sudo apt install apache2 libapache2-mod-wsgi-py3
sudo a2enmod rewrite
sudo a2enmod ssl
sudo a2enmod proxy
sudo a2enmod proxy_http
sudo a2enmod proxy_ajp


```

**Change default port to 90 (HTTP) and 943 (HTTPS):**
Edit /etc/apache2/ports.conf and /etc/apache2/sites-available/000-default.conf

**5.2 - Install Tomcat:**

```Bash
# Install Java
sudo apt install default-jdk

# Tomcat 9
sudo apt install tomcat9 tomcat9-admin -y
```

**Add new user to tomcat-users.xml**

Edit /etc/tomcat9/tomcat-users.xml and add the following line:

```
<user username="useriam" password="useriam" roles="manager-gui,admin-gui" />
```

**Change default ports:**

Edit /etc/tomcat9/server.xml


**5.3 - Install GeoServer:**

```Bash
sudo apt install unzip

mkdir ~/geoserver_inst && sudo wget http://sourceforge.net/projects/geoserver/files/GeoServer/2.24.2/geoserver-2.24.2-war.zip -P ~/geoserver_inst/

sudo unzip ~/geoserver_inst/geoserver-2.24.2-war.zip -d ~/geoserver_inst/

sudo mv ~/geoserver_inst/geoserver.war /var/lib/tomcat9/webapps/

sudo service apache2 restart
sudo service tomcat9 restart
```

## 6 - Install GeoNode: ##


```Bash
# Let's create the GeoNode core base folder and clone it
sudo mkdir -p /opt/geonode/
sudo usermod -a -G www-data pwgis
sudo chown -Rf pwgis:www-data /opt/geonode/
sudo chmod -Rf 775 /opt/geonode/

# Clone the GeoNode source code on /opt/geonode
cd /opt && git clone https://github.com/GeoNode/geonode.git
cd /opt/geonode && git checkout 4.2.x

### Prepare .env file

cd /opt/geonode && python3 create-envfile.py

### Build and run
docker compose build
docker compose up -d
```


## 7 - Install GeoMoose: ##

```Bash
sudo add-apt-repository ppa:ubuntugis/ppa

sudo apt update

sudo apt install -y mapserver-bin cgi-mapserver


sudo mkdir /srv/geomoose
sudo chown pwgis:pwgis /srv/geomoose
cd /srv/geomoose

wget https://www.geomoose.org/downloads/gm3-examples-3.10.1.zip
wget https://www.geomoose.org/downloads/gm3-demo-data-3.10.1.zip

unzip gm3-examples-3.10.1.zip
unzip gm3-demo-data-3.10.1.zip

# Make things available in the apache document root

sudo ln -s /srv/geomoose/gm3-examples/htdocs /var/www/html/geomoose
sudo a2enmod cgi
sudo apachectl restart

## Setup config.js ##


Create a new config.js file in /srv/geomoose/gm3-examples/htdocs/desktop. Put the followings into config.js:

```JavaScript
CONFIG = {
    mapserver_url: "/cgi-bin/mapserv",
    mapfile_root: "/srv/geomoose/gm3-demo-data/"
};
```

## 8 - Install NodeJS and Angular: ##

```Bash
wget -qO- https://raw.githubusercontent.com/creationix/nvm/v0.39.2/install.sh | bash

source ~/.profile

nvm install 22.11.0

npm install -g @angular/cli
```