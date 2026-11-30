"""
Methods to produce Indicators relating Population and their
accessibility to things
"""

from __future__ import annotations


def arcg_mean_time_WByPop2(netDt: str, rdv: str, infraestruturas: str, unidades: str, conjuntos: str, popf: str, w: str,
                           output: str, oneway: str | None = None) -> object:
    """
    Population-weighted mean time to the nearest facility for each group of
    statistical units (Network Analyst).

    Parameters
    ----------
    netDt : str
        Network dataset.
    rdv : str
        Roads feature class name.
    infraestruturas : str
        Facilities.
    unidades : str
        Statistical units (e.g. census blocks).
    conjuntos : str
        Field with the group of each unit (parish, municipality...).
    popf : str
        Population field.
    w : str
        Workspace.
    output : str
        Output.
    oneway : str, optional
        One-way restriction.

    Returns
    -------
    object
        Units DataFrame with times.
    """
    
    import arcpy
    import os
    from glass.esri.rd.shp       import shp_to_lyr
    from glass.esri.dp.cg  import feat_to_pnt
    from glass.esri.tbl.col   import add_col, cols_calc
    from glass.esri.tbl.joins import join_table
    from glass.esri.gp.gen import dissolve
    from glass.esri.it           import copy_feat
    from glass.esri.mob.na import closest_facility
    from glass.rd import tbl_to_obj
    
    def get_freg_denominator(shp, groups, population, fld_time="Total_Minu"):
        cursor = arcpy.SearchCursor(shp)
        
        groups_sum = {}
        for lnh in cursor:
            group = lnh.getValue(groups)
            nrInd = float(lnh.getValue(population))
            time  = float(lnh.getValue(fld_time))
            
            if group not in groups_sum.keys():
                groups_sum[group] = time * nrInd
            
            else:
                groups_sum[group] += time * nrInd
        
        del cursor, lnh
        
        return groups_sum
    
    if not os.path.exists(w):
        from glass.pys.oss import mkdir
        w = mkdir(w, overwrite=False)
    
    arcpy.env.overwriteOutput = True
    arcpy.env.workspace = w
    
    # Start Procedure #
    # Create copy of statitic unities to preserve the original data
    copy_unities = copy_feat(
        unidades,
        os.path.join(w, os.path.basename(unidades)), gisApi='arcpy'
    )
    
    # Generate centroids of the statistic unities - unidades
    lyr_unidades = shp_to_lyr(copy_unities)
    pnt_unidades = feat_to_pnt(lyr_unidades, 'pnt_unidades.shp')
    
    # Network Processing - Distance between CENTROID and Destiny points
    closest_facility(
        netDt, rdv, infraestruturas, pnt_unidades,
        os.path.join(w, "cls_table.dbf"), oneway_restriction=oneway
    )
    add_col("cls_table.dbf", 'j', "SHORT", "6")
    calc_fld("cls_table.dbf", 'j', "[IncidentID]-1")
    join_table(lyr_unidades, "FID", "cls_table.dbf", "j", "Total_Minu")
    del lyr_unidades
    
    # Calculo dos somatorios por freguesia (conjunto)
    # To GeoDf
    unidadesDf = tbl_to_obj(copy_unities)
    
    """
    groups = get_freg_denominator(lyr_unidades, conjuntos, popf)
    add_col(lyr_unidades, "tm", "FLOAT", "10", "3")
    
    cs = arcpy.UpdateCursor(lyr_unidades)
    linha = cs.next()
    while linha:
        group = linha.getValue(conjuntos)
        t = float(linha.getValue("Total_Minu"))
        p = int(linha.getValue(popf))
        total = groups[group]
        indi = ((t * p) / total) * t
        linha.setValue("tm", indi)
        cs.updateRow(linha)
        linha = cs.next()
    
    return dissolve(lyr_unidades, output, conjuntos, "tm SUM")"""
    return unidadesDf
