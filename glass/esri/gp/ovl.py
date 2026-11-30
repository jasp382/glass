"""
Overlay tools
"""

from __future__ import annotations

import arcpy
import os


def clip(inputFeatures: str, clipFeatures: str, outFeatures: str) -> tuple[str, object]:
    """
    Clip features (``Clip``).

    Parameters
    ----------
    inputFeatures : str
        Input.
    clipFeatures : str
        Clip features.
    outFeatures : str
        Output.

    Returns
    -------
    tuple
        (``outFeatures``, ArcPy result).
    """

    clyr = arcpy.analysis.Clip(
        inputFeatures, clipFeatures,
        outFeatures
    )[0]
    
    return outFeatures, clyr


def clip_by_featcls(inShp: str, clipFolder: str, folderOutputs: str, fFormat: str = '.shp') -> None:
    """
    Clip a feature class by each feature class of a folder.

    Parameters
    ----------
    inShp : str
        Input.
    clipFolder : str
        Folder with clip features.
    folderOutputs : str
        Output folder.
    fFormat : str, default '.shp'
        Extension.
    """
    
    from glass.pys.oss import lst_ff, fprop
    
    clip_fc = lst_ff(clipFolder, file_format=fFormat)
    
    for fc in clip_fc:
        clip(inShp, fc, os.path.join(
            folderOutputs,
            f'{fprop(inShp, "fn")}_{os.path.basename(fc)}'
        ))


def clip_by_feat(inshp: str, clipshp: str, out_fld: str, bname: str, clip_feat_id: str = 'FID', saveid: bool | None = None) -> str:
    """
    Clip a feature class by each feature of another.

    Parameters
    ----------
    inshp : str
        Input.
    clipshp : str
        Clip features.
    out_fld : str
        Output folder.
    bname : str
        Prefix of the outputs.
    clip_feat_id : str, default 'FID'
        Id field of the clip features (used in the names).
    saveid : bool, optional
        Add the clip id as a field.

    Returns
    -------
    str
        ``out_fld``.
    """
    
    from glass.pys.oss    import mkdir
    from glass.esri.rd.shp     import shp_to_lyr
    from glass.esri.prop.cols  import type_fields
    from glass.esri.tbl.selection import sel_by_attr
    
    if saveid:
        from glass.esri.tbl.col import cols_calc as calc_fld

        cname = "cid" if clip_feat_id == "FID" else clip_feat_id
    
    clip_feat_id = 'FID' if not clip_feat_id else clip_feat_id
    
    # ########### #
    # Environment #
    # ########### #
    arcpy.env.overwriteOutput = True
    
    # ################ #
    # Now, is for real #
    # ################ #
    ilyr, clyr = shp_to_lyr(inshp), shp_to_lyr(clipshp)
    
    if not os.path.exists(out_fld):
        mkdir(out_fld)
    
    # Get id's field type
    fld_type = type_fields(clyr, field=str(clip_feat_id))
    
    expression = '{}=\'{}\'' if str(fld_type) == 'String' else \
        '{}={}'
    
    c = arcpy.SearchCursor(clyr)
    l = c.next()
    while l:
        fid = str(l.getValue(clip_feat_id))
        
        selection = sel_by_attr(
            clyr,
            expression.format(clip_feat_id, fid)
        )
        
        clip_f = clip(ilyr, selection, os.path.join(
            out_fld, f'{bname}_{fid}.shp'
        ))

        if saveid:
            cliplyr = shp_to_lyr(clip_f)

            calc_fld(cliplyr, cname, f"'{str(fid)}'", {
                "TYPE" : "TEXT", "LENGTH" : "15",
                "PRECISION" : ""
            })

        
        l = c.next()
    
    return out_fld


def intersection(lst_lyr: list[str], outShp: str) -> tuple[str, object]:
    """
    Intersect layers (``Intersect``).

    Parameters
    ----------
    lst_lyr : list of str
        Inputs.
    outShp : str
        Output.

    Returns
    -------
    tuple
        (``outShp``, ArcPy result).
    """

    nlyr = arcpy.analysis.Intersect(
        in_features=lst_lyr,
        out_feature_class=outShp
    )[0]

    return outShp, nlyr


def folderShp_Intersection(inFolder: str, intFeatures: str | list[str], outFolder: str) -> None:
    """
    Intersect every feature class of a folder with other feature classes.

    Parameters
    ----------
    inFolder : str
        Input folder.
    intFeatures : str or list of str
        Features to intersect with.
    outFolder : str
        Output folder.
    """
    
    from glass.pys.oss     import mkdir
    from glass.esri.rd.shp import shp_to_lyr
    
    # Environment
    arcpy.env.overwriteOutput = True
    # Workspace
    arcpy.env.workspace = inFolder
    
    if type(intFeatures) != list:
        intFeatures = [intFeatures]
    
    if not os.path.exists(outFolder):
        mkdir(outFolder)
    
    # List feature classes in inFolder
    fc_infld = arcpy.ListFeatureClasses()
    
    # Create Layer objects
    lyr_infld = [shp_to_lyr(os.path.join(inFolder, str(fc))) for fc in fc_infld]
    lyr_intFeat = [shp_to_lyr(fc) for fc in intFeatures]
    
    # Intersect things
    for i in range(len(lyr_infld)):
        intersection(
            [lyr_infld[i]] + lyr_intFeat,
            os.path.join(outFolder, os.path.basename(str(fc_infld[i])))
        )


def union(lyrs: list[str], oshp: str) -> tuple[str, object]:
    """
    Geometric union of polygon layers (``Union``).

    Parameters
    ----------
    lyrs : list of str
        Inputs.
    oshp : str
        Output.

    Returns
    -------
    tuple
        (``oshp``, ArcPy result).
    """

    lyr = arcpy.analysis.Union(
        lyrs, oshp, "ALL", "", "GAPS"
    )[0]
    
    return oshp, lyr


def erase(inShp: str, erase_feat: str, out: str) -> tuple[str, object]:
    """
    Remove the areas covered by other features (``Erase``).

    Parameters
    ----------
    inShp : str
        Input.
    erase_feat : str
        Erase features.
    out : str
        Output.

    Returns
    -------
    tuple
        (``out``, ArcPy result).
    """
        
    lyr = arcpy.analysis.Erase(
        in_features=inShp, erase_features=erase_feat, 
        out_feature_class=out
    )[0]
    
    return out, lyr

