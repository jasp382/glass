"""
Deal with GeoData inside Django App
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.http import HttpRequest



def save_geodata(request: HttpRequest, field_tag: str, folder: str) -> str | list[str] | None:
    """
    Save the vector files uploaded in a multi-file form field (e.g. the parts of
    a shapefile).

    Parameters
    ----------
    request : django.http.HttpRequest
        Request.
    field_tag : str
        Form field name.
    folder : str
        Destination folder.

    Returns
    -------
    str, list of str or None
        Main vector file(s), or None if nothing was uploaded.
    """
    
    import os
    from glass.wg.djg.ff import save_file
    from glass.prop.df   import vector_formats, raster_formats
    
    files = request.FILES.getlist(field_tag)
    
    # Save all files
    ff = []
    for f in files:
        save_file(folder, f)

        ffmt = os.path.splitext(f)[1]
        if ffmt in vector_formats or ffmt in raster_formats:
            ff.append(os.path.join(folder, f))
    
    return None if not len(ff) else ff[0] if len(ff) == 1 else ff

