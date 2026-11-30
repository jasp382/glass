"""
Extraction Operations using OSM Data
"""

from __future__ import annotations


def highways_from_osm(inOsm: str, outOsm: str, filter_geom: str | None = None, api: str = 'osmosis') -> str:
    """
    Extract data from an OSM file: highways (``osmosis``) or a bounding box
    (``osmconvert``).

    Parameters
    ----------
    inOsm : str
        Input OSM file.
    outOsm : str
        Output OSM file (``.pbf`` or ``.xml``).
    filter_geom : str, optional
        File whose extent clips the data (``osmconvert``).
    api : str, default 'osmosis'
        ``'osmosis'`` (ways with ``highway=*``) or ``'osmconvert'`` (no tag
        filter).

    Returns
    -------
    str
        ``outOsm``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    import os
    from glass.pys import execmd
    
    if api == 'osmosis':
        outExt = os.path.splitext(outOsm)[1]

        ext = "pbf" if outExt == ".pbf" else "xml"
    
        cmd = (
            f'osmosis --read-xml enableDateParsing=no file={inOsm} '
            '--tf accept-ways '
            f'highway=* --used-node --write-{ext} {outOsm}' 
        )
    
    elif api == 'osmconvert':
        if filter_geom:
            # Get shape extent
            from glass.prop.ext import get_ext

            dataext = get_ext(filter_geom, outEpsg=4326)

            bbox = (
                f" -b={str(dataext[0])},{str(dataext[2])},"
                f"{str(dataext[1])},{str(dataext[3])}"
            )
        
        else:
            bbox = ''
        
        cmd = f"osmconvert {inOsm}{bbox} --complete-ways -o={outOsm}"
    
    else:
        raise ValueError(f"{api} API is not available!")
    
    outcmd = execmd(cmd)
    
    return outOsm
