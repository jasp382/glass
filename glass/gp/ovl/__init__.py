"""
Overlay operations
"""

from __future__ import annotations

import os

from glass.pys      import execmd, obj_to_lst
from glass.pys.oss  import fprop
from glass.wenv.grs import grass_session

"""
Intersection in the same Feature Class/Table
"""

def line_intersect_to_pnt(inShp: str, outShp: str, db: str | None = None) -> str:
    """
    Points where the lines of a file intersect each other (PostGIS).

    Parameters
    ----------
    inShp : str
        Line file.
    outShp : str
        Output point file.
    db : str, optional
        PostgreSQL database.

    Returns
    -------
    str
        ``outShp``.
    """
    
    from glass.it.shp     import dbtbl_to_shp
    from glass.sql.db     import create_pgdb
    from glass.it.db      import shp_to_psql
    from glass.gp.ovl.sql import line_intersection_pnt
    
    # Create DB if necessary
    if not db:
        db = create_pgdb(fprop(inShp, 'fn', forceLower=True))
    
    else:
        from glass.prop.sql import db_exists
        
        isDb = db_exists(db)
        
        if not isDb:
            create_pgdb(db)
    
    # Send data to DB
    inTbl = shp_to_psql(db, inShp, api="ogr2ogr")
    
    # Get result
    outTbl = line_intersection_pnt(db, inTbl, fprop(
        outShp, 'fn', forceLower=True))
    
    # Export data from DB
    outShp = dbtbl_to_shp(
        db, outTbl, "geom", outShp, inDB='psql',
        tableIsQuery=None, api="pgsql2shp")
    
    return outShp


"""
Union Operations
"""


def union(lyrA: str, lyrB: str, outShp: str, api_gis: str = "grass") -> str:
    """
    Geometric union of two polygon layers (intersection plus symmetric
    difference).

    Parameters
    ----------
    lyrA : str
        Layer A (file or GRASS vector).
    lyrB : str
        Layer B.
    outShp : str
        Output.
    api_gis : str, default "grass"
        ``'saga'``, ``'grass'`` or ``'pygrass'``.

    Returns
    -------
    str
        ``outShp``.

    Raises
    ------
    ValueError
        If ``api_gis`` is unknown.
    """
    
    if api_gis == "saga":
        rcmd = execmd((
            f"saga_cmd shapes_polygons 17 -A {lyrA} "
            f"-B {lyrB} -RESULT {outShp} -SPLIT 1"
        ))
    
    elif api_gis == "pygrass" or api_gis == "grass":
        from glass.prop.prj   import get_epsg
        from glass.gp.ovl.grs import grsunion

        ws = os.path.dirname(outShp)
        refname = fprop(outShp)
        loc = f"loc_{refname}"

        gbase = grass_session(ws, loc=loc, srs=get_epsg(lyrA))

        # Import data
        from glass.it.shp import shp_to_grs, grs_to_shp

        lyr_a = shp_to_grs(lyrA, fprop(lyrA, 'fn'), asCMD=True)
        lyr_b = shp_to_grs(lyrB, fprop(lyrB, 'fn'), asCMD=True)

        shpunion = grsunion(
            lyr_a, lyr_b, refname,
            cmd=True if api_gis == "grass" else None
        )

        # Export data
        grs_to_shp(shpunion, outShp, "area")
    
    else:
        raise ValueError(f"{api_gis} is not available!")
    
    return outShp


def union_all(shp_folder: str, ref: str | int, out: str) -> str:
    """
    Successive union of all shapefiles of a folder (GRASS GIS).

    Parameters
    ----------
    shp_folder : str
        Folder.
    ref : str or int
        Reference (file or EPSG code) for the GRASS location.
    out : str
        Output file.

    Returns
    -------
    str
        ``out``.
    """

    from glass.pys.oss import lst_ff
    from glass.gp.ovl.grs import grsunion

    shps = lst_ff(shp_folder, file_format='.shp')

    # Start GRASS GIS Session
    ws = os.path.dirname(out)
    loc = f'locprod_{fprop(out, "fn")}'

    gb = grass_session(ws, loc=loc, srs=ref)

    from glass.it.shp  import shp_to_grs, grs_to_shp
    from glass.tbl.grs import reset_table
    from glass.gp.gen  import dissolve

    res = None
    for shp in shps:
        # Import shapes into grass
        _shp = shp_to_grs(shp)

        if not res:
            res = _shp
            continue
    
        # Union
        res = grsunion(res, _shp, f'un_{_shp}')
    
        # Reset table
        reset_table(res, {'code' : 'integer'}, {'code' : '1'})
    
        # Dissolve
        res = dissolve(res, f'ds_{_shp}', 'code', api='pygrass')
    
    # Export result
    grs_to_shp(res, out, 'area')

    return out


def union_for_all_pairs(inputList: list[str]) -> list[str]:
    """
    Union (``v.overlay operator=or``) of every pair of GRASS GIS polygon
    vectors, run in parallel.

    Parameters
    ----------
    inputList : list of str
        GRASS vectors.

    Returns
    -------
    list of str
        Output GRASS vectors.

    Notes
    -----
    Example code, not meant for production use.
    """
    
    import copy
    from grass.pygrass.modules import Module, ParallelModuleQueue
    
    op_list = []
    
    unionTool = Module(
        "v.overlay", atype="area", btype="area", operator="or",
        overwrite=True, run_=False, quiet=True
    )
    
    qq = ParallelModuleQueue(nprocs=5)
    outputs = []
    for lyr_a, lyr_b in inputList:
        new_union = copy.deepcopy(unionTool)
        op_list.append(new_union)
        
        un_result = f"{lyr_a}_{lyr_b}"
        nu = new_union(
            ainput=lyr_a, binput=lyr_b,
            ouput=un_result
        )
        
        qq.put(nu)
        outputs.append(un_result)
    
    qq.wait()
    
    return outputs


def optimized_union_anls(lyr_a: str, lyr_b: str, outShp: str, ref_boundary: str, workspace: str | None = None,
                         multiProcess: bool | None = None) -> str:
    """
    Union of two large polygon files done by tiles (grid over a reference
    boundary) and merged at the end, optionally in parallel.

    Parameters
    ----------
    lyr_a : str
        Layer A.
    lyr_b : str
        Layer B.
    outShp : str
        Output file.
    ref_boundary : str
        File/raster whose extent defines the grid.
    workspace : str, optional
        Working folder.
    multiProcess : bool, optional
        Process tiles in parallel.

    Returns
    -------
    str
        ``outShp``.
    """
    
    import multiprocessing as mp

    from glass.pys.oss       import mkdir, fprop, lst_ff, cpu_cores
    from glass.smp.fish      import create_fishnet
    from glass.wenv.grs      import grass_session
    from glass.dtt.split     import eachfeat_to_newshp
    from glass.dtt.mge       import shps_to_shp
    from glass.dtt.rst.torst import shpext_to_rst
    from glass.prop.ext      import get_ext
    
    if workspace:
        if not os.path.exists(workspace):
            mkdir(workspace, overwrite=True)
    
    else:
        workspace = mkdir(os.path.join(
            os.path.dirname(outShp), "union_work"))
    
    # Create Fishnet
    ncpu = cpu_cores()
    if ncpu == 12:
        nrow = 4
        ncol = 3
    elif ncpu == 8:
        nrow = 4
        ncol = 2
    else:
        nrow = 2
        ncol = 2
    
    ext = get_ext(ref_boundary)
    width  = (ext[1] - ext[0]) / ncol
    height = (ext[3] - ext[2]) / nrow
    
    gridShp = create_fishnet(
        ref_boundary, os.path.join(workspace, 'ref_grid.shp'),
        width, height, xy_row_col=None
    )
    
    # Split Fishnet in several files
    cellsShp = eachfeat_to_newshp(gridShp, workspace)
    
    if not multiProcess:
        # INIT GRASS GIS Session
        grsbase = grass_session(workspace, loc="grs_loc", srs=ref_boundary)
        
        # Add data to GRASS GIS
        from glass.it.shp       import shp_to_grs
        from glass.gp.ovl.clipp import grsclip
        from glass.gp.ovl.grs   import grsunion
        
        cellsShp   = [shp_to_grs(
            shp, fprop(shp, 'fn'), asCMD=True
        ) for shp in cellsShp]
        
        LYR_A = shp_to_grs(lyr_a, fprop(lyr_a, 'fn'), asCMD=True)
        LYR_B = shp_to_grs(lyr_b, fprop(lyr_b, 'fn'), asCMD=True)
        
        # Clip Layers A and B for each CELL in fishnet
        LYRS_A = [grsclip(
            LYR_A, cellsShp[x], f'{LYR_A}_{str(x)}', cmd=True
        ) for x in range(len(cellsShp))];
        LYRS_B = [grsclip(
            LYR_B, cellsShp[x], f'{LYR_B}_{str(x)}', cmd=True
        ) for x in range(len(cellsShp))]
        
        # Union SHPS
        UNION_SHP = [grsunion(
            LYRS_A[i], LYRS_B[i], f"un_{str(i)}", cmd=True
        ) for i in range(len(cellsShp))]
        
        # Export Data
        from glass.it.shp import grs_to_shp
        
        _UNION_SHP = [grs_to_shp(
            shp, os.path.join(workspace, f"{shp}.shp"), "area"
        ) for shp in UNION_SHP]
    
    else:
        def clip_and_union(la, lb, cell, work, proc, output):
            ref_rst = shpext_to_rst(cell, os.path.join(
                os.path.dirname(cell), fprop(cell, 'fn') + '.tif'
            ), cellsize=10)

            # Start GRASS GIS Session
            loc = "proc_" + str(proc)
            grsbase = grass_session(work, loc=loc, srs=ref_rst)
            
            # Import GRASS GIS modules
            from glass.it.shp     import shp_to_grs, grs_to_shp
            from glass.prop.shp   import feat_count
            from glass.gp.ovl.grs import grsunion
            
            # Add data to GRASS
            a = shp_to_grs(la, fprop(la, 'fn'), filterByReg=True, asCMD=True)
            b = shp_to_grs(lb, fprop(lb, 'fn'), filterByReg=True, asCMD=True)

            if not feat_count(a, gisApi="grass", work=work, loc=loc):
                return
            
            if not feat_count(b, gisApi="grass", work=work,loc=loc):
                return
            
            # Clip
            a_clip = grsclip(
                a, None, f"{a}_clip", cmd=True,
                clip_by_region=True
            )
            b_clip = grsclip(
                b, None, f"{b}_clip", cmd=True,
                clip_by_region=True
            )
            
            # Union
            u_shp = grsunion(
                a_clip, b_clip,
                f"un_{fprop(cell, 'fn')}", cmd=True)
            
            # Export
            o = grs_to_shp(u_shp, output, "area")
        
        thrds = [mp.Process(
            target=clip_and_union, name=f"th-{i}", args=(
                lyr_a, lyr_b, cellsShp[i],
                os.path.join(workspace, f"th_{i}"), i,
                os.path.join(workspace, f"uniao_{i}.shp")
            )
        ) for i in range(len(cellsShp))]
        
        for t in thrds:
            t.start()
        
        for t in thrds:
            t.join()
        
        ff_shp = lst_ff(workspace, file_format='.shp')
        _UNION_SHP = []
        for i in range(len(cellsShp)):
            p = os.path.join(
                workspace, f"uniao_{i}.shp"
            )

            if p in ff_shp:
                _UNION_SHP.append(p)
            else:
                continue
    
    # Merge all union into the same layer
    MERGED_SHP = shps_to_shp(_UNION_SHP, outShp, api="ogr2ogr")
    
    return MERGED_SHP


def multi_thrd_union(indata: list[tuple[str, str]], epsg: int, outfolder: str) -> str:
    """
    Union of several pairs of files, split by threads (one GRASS location per
    thread).

    Parameters
    ----------
    indata : list of tuple
        (file A, file B) pairs.
    epsg : int
        EPSG code.
    outfolder : str
        Output folder.

    Returns
    -------
    str
        ``outfolder``.
    """

    def multi_run(ti, df, ofolder, _epsg):
        if not df.shape[0]: return
    
        loc_name = f'loc_{str(ti)}'
        grsbase = grass_session(ofolder, loc=loc_name, srs=_epsg)
    
        from glass.it.shp     import shp_to_grs, grs_to_shp
        from glass.gp.ovl.grs import grsunion
    
        for idx, row in df.iterrows():
            # Import data into GRASS GIS
            lyr_a = shp_to_grs(row.shp_a, fprop(row.shp_a, 'fn'), asCMD=True)
            lyr_b = shp_to_grs(row.shp_b, fprop(row.shp_b, 'fn'), asCMD=True)
        
            # Run Union
            shpUnion = grsunion(
                lyr_a, lyr_b, f"{lyr_a[:10]}_{lyr_b[:10]}",
                cmd=True
            )
        
            # Export data
            result = grs_to_shp(shpUnion, os.path.join(ofolder, shpUnion + '.shp'), "area")

    import multiprocessing as mp
    import pandas as pd

    from glass.pys.oss import cpu_cores
    from glass.pd.split import df_split


    ncpu = cpu_cores() / 2

    df_shp = pd.DataFrame(indata, columns=["shp_a", "shp_b"])

    dfs = df_split(df_shp, ncpu)

    thrds = [mp.Process(
        target=multi_run, name=f'th-{str(i+1)}',
        args=(i+1, dfs[i], outfolder, epsg)
    ) for i in range(len(dfs))]

    for t in thrds:
        t.start()
    
    for t in thrds:
        t.stop()
    
    return outfolder


class ExcIntersection:
    """
    Intersection of two or more layers with a specific API.

    APIs available:

    * ``pd`` (GeoPandas);
    * ``saga``;
    * ``pygrass``;
    * ``grass``;
    * ``psql`` (PostGIS; all layers are intersected in a single query).

    With ``pd``, ``saga`` and GRASS, more than two layers are intersected
    pairwise, in the given order; the intermediate results are written next
    to the output (``<output>_s1``, ``<output>_s2``...).
    """

    apis = ["pd", "saga", "pygrass", "grass", "psql"]

    def __init__(self, api: str) -> None:
        """
        Intersection runner for a given API.

        Parameters
        ----------
        api : str
            ``'pd'`` (GeoPandas), ``'saga'``, ``'pygrass'``, ``'grass'`` or
            ``'psql'``.

        Raises
        ------
        ValueError
            If ``api`` is unknown.
        """
        if api not in self.apis:
            raise ValueError(f"API value is not valid - options are: {', '.join(self.apis)}")
        
        self.api = api
    
    def gp_intersection(self, shps: list[str], oshp: str) -> str:
        """
        Intersection with GeoPandas (``geopandas.overlay``, applied in sequence).

        The first layer can be of any geometry type; the others must be
        polygons (a GeoPandas limitation).

        Parameters
        ----------
        shps : list of str
            Input files (two or more).
        oshp : str
            Output file.

        Returns
        -------
        str
            ``oshp``.
        """

        import geopandas
    
        from glass.rd.shp import shp_to_obj
        from glass.wt.shp import df_to_shp
    
        res = shp_to_obj(shps[0])

        for shp in shps[1:]:
            res = geopandas.overlay(res, shp_to_obj(shp), how='intersection')
    
        df_to_shp(res, oshp)

        return oshp
    
    def saga_intersection(self, ishp: str, intshp: str, oshp: str) -> str:
        """
        Intersection of two layers with SAGA GIS.

        Parameters
        ----------
        ishp : str
            Input file.
        intshp : str
            Intersect file.
        oshp : str
            Output file.

        Returns
        -------
        str
            ``oshp``.
        """
        cmdout = execmd((
            f"saga_cmd shapes_polygons 14 -A {ishp} "
            f"-B {intshp} -RESULT {oshp} -SPLIT 1"
        ))

        return oshp
    
    def grs_intersection(self, ishp: str, intshp: str, oshp: str) -> str:
        """
        Intersection of two layers with GRASS GIS (``v.overlay operator=and``).

        Parameters
        ----------
        ishp : str
            Input file.
        intshp : str
            Intersect file.
        oshp : str
            Output file.

        Returns
        -------
        str
            ``oshp``.
        """

        from glass.prop.prj import get_epsg
        from glass.gp.ovl.grs import grsintersection
        from glass.pys.tm import now_as_str

        epsg = get_epsg(ishp)

        w   = os.path.dirname(oshp)
        loc = f"loc_{now_as_str()}"

        grsbase = grass_session(w, loc=loc, srs=epsg)

        from glass.it.shp import shp_to_grs, grs_to_shp

        shpa = shp_to_grs(ishp)
        shpb = shp_to_grs(intshp)

        # Intersection
        resshp = grsintersection(shpa, shpb, fprop(oshp, 'fn'),
            True if self.api == 'grass' else None
        )

        # Export the result (not the intersect layer)
        r = grs_to_shp(resshp, oshp, 'area')

        return r
    
    def psql_intersection(self, shps: list[str], oshp: str) -> str:
        """
        Intersection with PostGIS (a temporary database is created).

        All layers are intersected in a single query; the geometry type of
        the result is detected automatically.

        Parameters
        ----------
        shps : list of str
            Input files (two or more).
        oshp : str
            Output file.

        Returns
        -------
        str
            ``oshp``.
        """

        from glass.sql.db import create_pgdb
        from glass.it.db import shp_to_psql
        from glass.gp.ovl.sql import st_pgintersection

        # Create Database
        db = create_pgdb(fprop(oshp, 'fn'), overwrite=True)

        # Import data (ogr2ogr: geometry column "geom", id column "ogc_fid")
        tbls = shp_to_psql(db, shps, api="ogr2ogr")

        # Run Intersection
        st_pgintersection(
            db, tbls, output=oshp, geoms="geom", pk="ogc_fid",
            outisfile=True
        )

        return oshp
    
    def run_tool(self, shps: list[str], oshp: str) -> str:
        """
        Run the intersection with the selected API.

        Parameters
        ----------
        shps : list of str
            Input files (two or more), in order: the first one is the main
            layer.
        oshp : str
            Output file.

        Returns
        -------
        str
            ``oshp``.

        Raises
        ------
        ValueError
            If fewer than two layers are given.
        """

        shps = obj_to_lst(shps)

        if len(shps) < 2:
            raise ValueError("At least two layers are needed")

        if self.api == 'psql':
            return self.psql_intersection(shps, oshp)
        
        if self.api == 'pd':
            return self.gp_intersection(shps, oshp)

        pairwise = self.saga_intersection if self.api == 'saga' \
            else self.grs_intersection

        # Two or more layers: intersect in sequence
        props  = fprop(oshp, ['fn', 'ff'])
        folder = os.path.dirname(oshp)
        res    = shps[0]

        for k, shp in enumerate(shps[1:], start=1):
            out = oshp if k == len(shps) - 1 else os.path.join(
                folder, f"{props['filename']}_s{k}{props['fileformat']}"
            )
            res = pairwise(res, shp, out)
        
        return res



def intersection(inShp: str, intersectShp: str, outShp: str, api: str = 'geopandas') -> str:
    """
    Intersection of two layers.

    Parameters
    ----------
    inShp : str
        Input file or GRASS vector.
    intersectShp : str
        Intersect layer.
    outShp : str
        Output.
    api : str, default 'geopandas'
        ``'geopandas'``, ``'saga'``, ``'pygrass'`` or ``'grass'``.

    Returns
    -------
    str
        ``outShp``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    if api == 'geopandas':
        import geopandas
    
        from glass.rd.shp import shp_to_obj
        from glass.wt.shp import df_to_shp
    
        dfShp       = shp_to_obj(inShp)
        dfIntersect = shp_to_obj(intersectShp)
    
        res_interse = geopandas.overlay(dfShp, dfIntersect, how='intersection')
    
        df_to_shp(res_interse, outShp)
    
    elif api == 'saga':
        cmdout = execmd((
            f"saga_cmd shapes_polygons 14 -A {inShp} "
            f"-B {intersectShp} -RESULT {outShp} -SPLIT 1"
        ))
    
    elif api == 'pygrass' or api == 'grass':
        from glass.prop.prj import get_epsg
        from glass.gp.ovl.grs import grsintersection

        epsg = get_epsg(inShp)

        w   = os.path.dirname(outShp)
        refname = fprop(outShp, 'fn')
        loc = f"loc_{refname}"

        grsbase = grass_session(w, loc=loc, srs=epsg)

        from glass.it.shp import shp_to_grs, grs_to_shp

        shpa = shp_to_grs(inShp, fprop(inShp, 'fn'))
        shpb = shp_to_grs(intersectShp, fprop(intersectShp, 'fn'))

        # Intersection
        intshp = grsintersection(shpa, shpb, refname,
            True if api == 'grass' else None
        )

        # Export
        r = grs_to_shp(intshp, outShp, 'area')
        
    else:
        raise ValueError(f"{api} is not available!")
    
    return outShp


def count_pntinpol(inpnt: str, inpoly: str, cntcol: str, out: str) -> str:
    """
    Count the points inside each polygon.

    Parameters
    ----------
    inpnt : str
        Point file.
    inpoly : str
        Polygon file.
    cntcol : str
        Output count column.
    out : str
        Output polygon file.

    Returns
    -------
    str
        ``out``.
    """

    from glass.gp.ovl.obj import count_pnt_inside_poly
    from glass.rd.shp     import shp_to_obj
    from glass.wt.shp     import obj_to_shp
    from glass.prop.prj   import shp_epsg

    # Open data
    pnt_df = shp_to_obj(inpnt)
    pol_df = shp_to_obj(inpoly)

    # Count points
    pol_df = count_pnt_inside_poly(pnt_df, cntcol, pol_df)

    # Export to file
    obj_to_shp(pol_df, "geometry", shp_epsg(inpoly), out)

    return out


def self_intersection(polygons: str, output: str) -> str:
    """
    Polygons resulting from the overlaps of a polygon layer with itself (SAGA
    ``shapes_polygons 12``).

    Parameters
    ----------
    polygons : str
        Polygon file.
    output : str
        Output file.

    Returns
    -------
    str
        ``output``.
    """
    
    cmd = (
        f'saga_cmd shapes_polygons 12 -POLYGONS '
        f'{polygons} -INTERSECT {output}'
    )
    
    outcmd = execmd(cmd)
    
    return output


def erase(inShp: str, erase_feat: str, out: str, splitMultiPart: bool | None = None, notTbl: bool | None = None,
          api: str = 'pygrass') -> str:
    """
    Remove from a layer the areas covered by another (difference).

    Parameters
    ----------
    inShp : str
        Input (file or GRASS vector).
    erase_feat : str
        Erase layer.
    out : str
        Output.
    splitMultiPart : bool, optional
        Split multipart results (SAGA).
    notTbl : bool, optional
        Do not create an attribute table (GRASS ``-t``).
    api : str, default 'pygrass'
        ``'pygrass'``, ``'grass'`` or ``'saga'``.

    Returns
    -------
    str
        ``out``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    if api == 'saga':
        """
        Using SAGA GIS
        
        It appears to be very slow
        """

        sp = '0' if not splitMultiPart else '1'
    
        cmd = (
            f'saga_cmd shapes_polygons 15 -A {inShp} -B {erase_feat} '
            f'-RESULT {out} -SPLIT {sp}'
        )
    
        outcmd = execmd(cmd)
    
    elif api == 'pygrass':
        """
        Use pygrass
        """
        
        from grass.pygrass.modules import Module
        
        erase = Module(
            "v.overlay", ainput=inShp, atype="area",
            binput=erase_feat, btype="area", operator="not",
            output=out, overwrite=True, run_=False, quiet=True,
            flags='t' if notTbl else ''
        )
    
        erase()
    
    elif api == 'grass':
        """
        Use GRASS GIS tool via command line
        """

        istbl = "" if not notTbl else "-t "
        
        rcmd = execmd((
            f"v.overlay ainput={inShp} atype=area "
            f"binput={erase_feat} btype=area "
            f"operator=not output={out} {istbl}"
            "--overwrite --quiet"
        ))
    
    else:
        raise ValueError(f'API {api} is not available!')
    
    return out


def check_shape_diff(SHAPES_TO_COMPARE: dict[str, str], OUT_FOLDER: str, REPORT: str, DB: str,
                     GRASS_REGION_TEMPLATE: str) -> str:
    """
    Compare the class distribution of every pair of polygon files (union + area
    cross-tabulation) and write a report.

    Parameters
    ----------
    SHAPES_TO_COMPARE : dict of {str: str}
        File -> class column.
    OUT_FOLDER : str
        Working folder (must not exist).
    REPORT : str
        Output Excel report.
    DB : str
        PostgreSQL database.
    GRASS_REGION_TEMPLATE : str
        Raster defining the GRASS location/region.

    Returns
    -------
    str
        ``REPORT``.

    Raises
    ------
    ValueError
        If ``OUT_FOLDER`` exists.

    Notes
    -----
    Requires GRASS GIS and PostgreSQL/PostGIS.
    """
    
    import datetime
    import pandas
    from glass.sql.q         import q_to_obj
    from glass.it            import db_to_tbl
    from glass.wt.sql        import df_to_db
    from glass.dtt.rst.toshp import rst_to_polyg
    from glass.it.db         import shp_to_psql
    from glass.dtt.tomtx.sql import tbl_to_area_mtx
    from glass.prop.df       import is_rst
    from glass.sql.db        import create_pgdb
    from glass.sql.tbl       import tbls_to_tbl
    from glass.sql.q         import q_to_ntbl
    
    # Check if folder exists, if not create it
    if not os.path.exists(OUT_FOLDER):
        from glass.pys.oss import mkdir
        mkdir(OUT_FOLDER, overwrite=None)
    else:
        raise ValueError(f'{OUT_FOLDER} already exists!')
        
    gbase = grass_session(
        OUT_FOLDER, loc='shpdif',
        srs=GRASS_REGION_TEMPLATE
    )
        
    from glass.it.shp  import shp_to_grs, grs_to_shp
    from glass.it.rst  import rst_to_grs
    from glass.tbl.col import rn_cols
    
    # Convert to SHAPE if file is Raster
    i = 0
    _SHP_TO_COMPARE = {}
    for s in SHAPES_TO_COMPARE:
        isRaster = is_rst(s)

        ncol = f"lulc_{str(i)}"
    
        if isRaster:
            # To GRASS
            rstName = fprop(s, 'fn')
            inRst   = rst_to_grs(s, f"rst_{rstName}", as_cmd=True)
            # To Vector
            d = rst_to_polyg(
                inRst, rstName,
                rstColumn=ncol, api="grass"
            )
                
            # Export Shapefile
            shp = grs_to_shp(
                d, os.path.join(OUT_FOLDER, f"{d}.shp"), "area")
                
            _SHP_TO_COMPARE[shp] = ncol
    
        else:
            # To GRASS
            grsV = shp_to_grs(s, fprop(s, 'fn'), asCMD=True)
                
            # Change name of column with comparing value
            rn_cols(grsV, {SHAPES_TO_COMPARE[s] : ncol}, api="grass")
                
            # Export
            shp = grs_to_shp(
                grsV, os.path.join(OUT_FOLDER, grsV + '_rn.shp'), "area")
                
            _SHP_TO_COMPARE[shp] = ncol
        
        i += 1
    
    SHAPES_TO_COMPARE   = _SHP_TO_COMPARE
    __SHAPES_TO_COMPARE = SHAPES_TO_COMPARE
    
    # Create database
    create_pgdb(DB)
    
    """ Union SHAPEs """
    
    UNION_SHAPE = {}
    FIX_GEOM = {}
    
    SHPS = list(__SHAPES_TO_COMPARE.keys())
    for i in range(len(SHPS)):
        for e in range(i + 1, len(SHPS)):
            # Optimized Union
            print(f"Union between {SHPS[i]} and {SHPS[e]}")
            time_a = datetime.datetime.now().replace(microsecond=0)
            __unShp = optimized_union_anls(
                SHPS[i], SHPS[e],
                os.path.join(OUT_FOLDER, f"un_{str(i)}_{str(e)}.shp"),
                GRASS_REGION_TEMPLATE,
                os.path.join(OUT_FOLDER, f"work_{str(i)}_{str(e)}"),
                multiProcess=True
            )
            time_b = datetime.datetime.now().replace(microsecond=0)
            print(time_b - time_a)
                
            # Rename cols
            unShp = rn_cols(__unShp, {
                "a_" + __SHAPES_TO_COMPARE[SHPS[i]] : __SHAPES_TO_COMPARE[SHPS[i]],
                "b_" + __SHAPES_TO_COMPARE[SHPS[e]] : __SHAPES_TO_COMPARE[SHPS[e]]
            })
            
            UNION_SHAPE[(SHPS[i], SHPS[e])] = unShp
    
    # Send data to postgresql
    SYNTH_TBL = {}
    
    for uShp in UNION_SHAPE:
        # Send data to PostgreSQL
        union_tbl = shp_to_psql(DB, UNION_SHAPE[uShp], api='ogr2ogr')
        
        # Produce table with % of area equal in both maps
        areaMapTbl = q_to_ntbl(DB, f"{union_tbl}_syn", (
            "SELECT CAST('{lulc_1}' AS text) AS lulc_1, "
            "CAST('{lulc_2}' AS text) AS lulc_2, "
            "round("
                "CAST(SUM(g_area) / 1000000 AS numeric), 4"
            ") AS agree_area, round("
                "CAST((SUM(g_area) / MIN(total_area)) * 100 AS numeric), 4"
            ") AS agree_percentage, "
            "round("
                "CAST(MIN(total_area) / 1000000 AS numeric), 4"
            ") AS total_area FROM ("
                "SELECT {map1_cls}, {map2_cls}, ST_Area(geom) AS g_area, "
                "CASE "
                    "WHEN {map1_cls} = {map2_cls} "
                    "THEN 1 ELSE 0 "
                "END AS isthesame, total_area FROM {tbl}, ("
                    "SELECT SUM(ST_Area(geom)) AS total_area FROM {tbl}"
                ") AS foo2"
            ") AS foo WHERE isthesame = 1 "
            "GROUP BY isthesame"
        ).format(
            lulc_1 = fprop(uShp[0], 'fn'), lulc_2 = fprop(uShp[1], 'fn'),
            map1_cls = __SHAPES_TO_COMPARE[uShp[0]],
            map2_cls = __SHAPES_TO_COMPARE[uShp[1]],
            tbl = union_tbl
        ), api='psql')
        
        # Produce confusion matrix for the pair in comparison
        matrixTbl = tbl_to_area_mtx(
            DB, union_tbl,
            __SHAPES_TO_COMPARE[uShp[0]],
            __SHAPES_TO_COMPARE[uShp[1]],
            union_tbl + '_mtx'
        )
        
        SYNTH_TBL[uShp] = {"TOTAL" : areaMapTbl, "MATRIX" : matrixTbl}
    
    # UNION ALL TOTAL TABLES
    total_table = tbls_to_tbl(
        DB, [SYNTH_TBL[k]["TOTAL"] for k in SYNTH_TBL], 'total_table'
    )
    
    # Create table with % of agreement between each pair of maps
    mapsNames = q_to_obj(DB, (
        "SELECT lulc FROM ("
            f"SELECT lulc_1 AS lulc FROM {total_table} GROUP BY lulc_1 "
            "UNION ALL "
            f"SELECT lulc_2 AS lulc FROM {total_table} GROUP BY lulc_2"
        ") AS lu GROUP BY lulc ORDER BY lulc"
    ), db_api='psql').lulc.tolist()
    
    FLDS_TO_PIVOT = ["agree_percentage", "total_area"]
    
    Q = (
        "SELECT * FROM crosstab('"
            "SELECT CASE "
                "WHEN foo.lulc_1 IS NOT NULL THEN foo.lulc_1 ELSE jtbl.tmp1 "
            "END AS lulc_1, CASE "
                "WHEN foo.lulc_2 IS NOT NULL THEN foo.lulc_2 ELSE jtbl.tmp2 "
            "END AS lulc_2, CASE "
                "WHEN foo.{valCol} IS NOT NULL THEN foo.{valCol} ELSE 0 "
            "END AS agree_percentage FROM ("
                "SELECT lulc_1, lulc_2, {valCol} FROM {tbl} UNION ALL "
                "SELECT lulc_1, lulc_2, {valCol} FROM ("
                    "SELECT lulc_1 AS lulc_2, lulc_2 AS lulc_1, {valCol} "
                    "FROM {tbl}"
                ") AS tst"
            ") AS foo FULL JOIN ("
                "SELECT lulc_1 AS tmp1, lulc_2 AS tmp2 FROM ("
                    "SELECT lulc_1 AS lulc_1 FROM {tbl} GROUP BY lulc_1 "
                    "UNION ALL "
                    "SELECT lulc_2 AS lulc_1 FROM {tbl} GROUP BY lulc_2"
                ") AS tst_1, ("
                    "SELECT lulc_1 AS lulc_2 FROM {tbl} GROUP BY lulc_1 "
                    "UNION ALL "
                    "SELECT lulc_2 AS lulc_2 FROM {tbl} GROUP BY lulc_2"
                ") AS tst_2 WHERE lulc_1 = lulc_2 GROUP BY lulc_1, lulc_2"
            ") AS jtbl ON foo.lulc_1 = jtbl.tmp1 AND foo.lulc_2 = jtbl.tmp2 "
            "ORDER BY lulc_1, lulc_2"
        "') AS ct("
            "lulc_map text, {crossCols}"
        ")"
    )
    
    TOTAL_AGREE_TABLE, TOTAL_AREA_TABLE = None, None
    for f in FLDS_TO_PIVOT:
        if not TOTAL_AGREE_TABLE:
            TOTAL_AGREE_TABLE = q_to_ntbl(DB, "agreement_table", Q.format(
                tbl = total_table, valCol=f,
                crossCols = ", ".join([f"{map_} numeric" for map_ in mapsNames])
            ), api='psql')
        
        else:
            TOTAL_AREA_TABLE = q_to_ntbl(DB, "area_table", Q.format(
                tbl = total_table, valCol=f,
                crossCols = ", ".join([f"{map_} numeric" for map_ in mapsNames])
            ), api='psql')
    
    # Union Mapping
    UNION_MAPPING = pandas.DataFrame([[
        k[0], k[1], fprop(UNION_SHAPE[k], 'fn')] for k in UNION_SHAPE],
        columns=['shp_a', 'shp_b', 'union_shp']
    )
    
    UNION_MAPPING = df_to_db(DB, UNION_MAPPING, 'union_map', api='psql')
    
    # Export Results
    TABLES = [UNION_MAPPING, TOTAL_AGREE_TABLE, TOTAL_AREA_TABLE] + [
        SYNTH_TBL[x]["MATRIX"] for x in SYNTH_TBL
    ]
    
    SHEETS = ["union_map", "agreement_percentage", "area_with_data_km"] + [
        f"{fprop(x[0], 'fn')[:15]}_{fprop(x[1], 'fn')[:15]}" for x in SYNTH_TBL
    ]
    
    db_to_tbl(
        DB, [f"SELECT * FROM {x}" for x in TABLES],
        REPORT, sheetsNames=SHEETS, dbAPI='psql'
    )
    
    return REPORT


def shp_diff_fm_ref(refshp: str, refcol: str, shps: dict[str, str], out_folder: str, refrst: str, db: str | None = None) -> str:
    """
    Compare the class distribution of several polygon files with a reference
    file (union + area cross-tabulation).

    Parameters
    ----------
    refshp : str
        Reference file.
    refcol : str
        Class column of the reference.
    shps : dict of {str: str}
        File -> class column.
    out_folder : str
        Output folder.
    refrst : str
        Raster defining the GRASS location/region.
    db : str, optional
        PostgreSQL database (GeoPandas if omitted).

    Returns
    -------
    str
        ``out_folder``.
    """

    from glass.prop.df   import is_rst
    from glass.dtt.tomtx import tbl_to_areamtx

    # Check if folder exists, if not create it
    if not os.path.exists(out_folder):
        from glass.pys.oss import mkdir
        mkdir (out_folder)
    
    # Start GRASS GIS Session
    gbase = grass_session(out_folder, loc='shpdif', srs=refrst)

    from glass.it.shp        import shp_to_grs, grs_to_shp
    from glass.it.rst        import rst_to_grs
    from glass.tbl.col       import rn_cols
    from glass.dtt.rst.toshp import rst_to_polyg

    # Convert to SHAPE if file is Raster
    # Rename interest columns
    i = 0
    lstff = [refshp] + list(shps.keys())
    __shps = {}
    for s in lstff:
        isrst = is_rst(s)

        if isrst:
            # To GRASS
            rname = fprop(s, 'fn')
            inrst = rst_to_grs(s, f"rst_{rname}", as_cmd=True)

            # To vector
            d = rst_to_polyg(
                inrst, rname,
                rstColumn=f"lulc_{str(i)}", api="grass"
            )
        
        else:
            # To GRASS
            d = shp_to_grs(s, fprop(s, 'fn'), asCMD=True)

            # Change name of interest colum
            rn_cols(d, {
                shps[s] if i else refcol : f"lulc_{str(i)}"
            }, api="grass")

        # Export To Shapefile
        if not i:
            refshp = grs_to_shp(d, os.path.join(out_folder, f"{d}.shp"), 'area')
            refcol = f"lulc_{str(i)}"
        
        else:
            shp = grs_to_shp(d, os.path.join(out_folder, f"{d}.shp"), 'area')
            __shps[shp] = f"lulc_{str(i)}"
        
        i += 1
    
    # Union Shapefiles
    union_shape = {}

    for shp in __shps:
        # Optimized Union
        sname = fprop(shp, 'fn')
        union_shape[shp] = optimized_union_anls(
            shp, refshp,
            os.path.join(out_folder, f"{sname}_un.shp"),
            refrst,
            os.path.join(out_folder, f"wk_{sname}"), multiProcess=True
        )
        
        # Produce confusion matrices
        mtxf = tbl_to_areamtx(
            union_shape[shp], f"a_{__shps[shp]}", f'b_{refcol}',
            os.path.join(out_folder, sname + '.xlsx'),
            db=db, with_metrics=True
        )

    return out_folder
