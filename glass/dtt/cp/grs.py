"""
GRASS Tools
"""

from __future__ import annotations


def copy_insame_vector(inShp: str, colToBePopulated: str, srcColumn: str, destinyLayer: int | str,
                       geomType: str = "point,line,boundary,centroid", asCMD: bool | None = None,
                       query_layer: int = 1) -> None:
    """
    Copy the values of a column of one layer to a column of another layer of the
    same GRASS GIS vector (``v.to.db option=query``).

    Parameters
    ----------
    inShp : str
        GRASS vector.
    colToBePopulated : str
        Destination column.
    srcColumn : str
        Source column.
    destinyLayer : int or str
        Destination layer.
    geomType : str, optional
        Feature types.
    asCMD : bool, optional
        Run as a shell command.
    query_layer : int, default 1
        Source layer.
    """
    
    if not asCMD:
        from grass.pygrass.modules import Module
        
        vtodb = Module(
            "v.to.db", map=inShp, layer=destinyLayer, type=geomType,
            option="query", columns=colToBePopulated,
            query_column=srcColumn, query_layer=query_layer,
            run_=False, quiet=True,
            overwrite=True
        )
    
        vtodb()
    
    else:
        from glass.pys import execmd
        
        rcmd = execmd((
            f"v.to.db map={inShp} layer={destinyLayer} "
            f"type={geomType} option=query columns={colToBePopulated} "
            f"query_column={srcColumn} query_layer={str(query_layer)} "
            "--quiet --overwrite"
        ))

