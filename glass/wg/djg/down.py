"""
Pseudo Views for download
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.http import HttpResponse, StreamingHttpResponse



def down_zip(zipf: str) -> HttpResponse:
    """
    HTTP response to download a zip file.

    Parameters
    ----------
    zipf : str
        Zip file.

    Returns
    -------
    django.http.HttpResponse
        Response.
    """
    
    import os
    from django.http import HttpResponse
    
    with open(zipf, 'rb') as f:
        r = HttpResponse(f.read())
        
        r['content_type'] = 'application/zip'
        r['Content-Disposition'] = 'attachment;filename={}'.format(
            os.path.basename(zipf)
        )
        
        return r


def down_xml(fileXml: str) -> HttpResponse:
    """
    HTTP response to download an XML file.

    Parameters
    ----------
    fileXml : str
        XML file.

    Returns
    -------
    django.http.HttpResponse
        Response.
    """
    
    import os
    from django.http import HttpResponse
    
    with open(fileXml, 'rb') as f:
        r = HttpResponse(f.read())
        
        r['content_type'] = 'text/xml'
        
        r['Content-Disposition'] = 'attachment;filename={}'.format(
            os.path.basename(fileXml)
        )
        
        return r


def down_tiff(tifFile: str) -> HttpResponse:
    """
    HTTP response to download a GeoTIFF.

    Parameters
    ----------
    tifFile : str
        Raster file.

    Returns
    -------
    django.http.HttpResponse
        Response.
    """
    
    import os
    from django.http import HttpResponse
    
    with open(tifFile, mode='rb') as img:
        r = HttpResponse(img.read())
        
        r['content_type'] = 'image/tiff'
        r['Content-Disposition'] = 'attachment;filename={}'.format(
            os.path.basename(tifFile)
        )
        return r

def down_bigzip(bigfile: str) -> StreamingHttpResponse:
    """
    Streaming HTTP response to download a large file in chunks.

    Parameters
    ----------
    bigfile : str
        File.

    Returns
    -------
    django.http.StreamingHttpResponse
        Response.
    """

    import os
    from django.http import StreamingHttpResponse

    response = StreamingHttpResponse(open(bigfile, 'rb'))

    response['content-type'] = 'application/x-gzip'
    response['Content-Disposition'] = 'attachment;filename={}'.format(
        os.path.basename(bigfile)
    )

    return response


def mdl_to_kml(mdl: str, outKml: str, filter: dict | None = None) -> HttpResponse:
    """
    Export the records of a Django model to KML and return it as a download.

    Parameters
    ----------
    mdl : str
        Model as ``'<app>_<model>'``.
    outKml : str
        Output KML file.
    filter : dict, optional
        Field lookups for ``objects.filter``.

    Returns
    -------
    django.http.HttpResponse
        Response.
    """
    
    import os
    from django.http             import HttpResponse
    from glass.pys.oss           import fprop
    from glass.wg.djg.mdl.serial import mdl_serialize_to_json
    from glass.it.shp            import shp_to_shp
    
    # Write data in JSON
    JSON_FILE = os.path.join(
        os.path.dirname(outKml), fprop(outKml, 'fn') + '.json'
    )
    
    mdl_serialize_to_json(mdl, 'geojson', JSON_FILE, filterQ=filter)
    
    # Convert JSON into KML
    shp_to_shp(JSON_FILE, outKml, gapi='ogr')
    
    # Create a valid DOWNLOAD RESPONSE
    with open(outKml, 'rb') as f:
        response = HttpResponse(f.read())
        
        response['content_type'] = 'text/xml'
        response['Content-Disposition'] = 'attachment;filename={}'.format(
            os.path.basename(outKml)
        )
        
        return response
