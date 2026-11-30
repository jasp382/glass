"""
Overlay Operations using PostGIS
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


def geoms_equal_to_bound(db: str, tbl: str, geomcol: str, tblsrs: int, topleft: tuple[float, float],
                         bottomright: tuple[float, float], epsg: int) -> pd.DataFrame:
    """
    Grid cells whose bounding box corners coincide with a given extent (distance
    below 1e-6).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    tbl : str
        Grid table with ``gid`` and ``cellid``.
    geomcol : str
        Geometry column.
    tblsrs : int
        EPSG code of the table.
    topleft : tuple of float
        (left, top) of the extent.
    bottomright : tuple of float
        (right, bottom) of the extent.
    epsg : int
        EPSG code of the extent.

    Returns
    -------
    pandas.DataFrame
        Matching cells.
    """

    from glass.sql.q import q_to_obj

    left, top = topleft
    right, bottom = bottomright

    q = (
        "SELECT * FROM ("
            "SELECT tgrid.gid, tgrid.cellid, "
            "ST_Distance(ST_SetSRID(ST_MakePoint("
                f"ST_XMin({geomcol}), ST_YMax({geomcol})), {int(tblsrs)}), "
                f"ST_GeomFromText('POINT ({str(left)} {str(top)} 0)', {int(epsg)})"
            ") AS dist_topleft, "
            "ST_Distance(ST_SetSRID(ST_MakePoint("
                f"ST_XMax({geomcol}), ST_YMax({geomcol})), {int(tblsrs)}), "
                f"ST_GeomFromText('POINT ({str(right)} {str(top)} 0)', {int(epsg)})"
            ") AS dist_topright, "
            "ST_Distance(ST_SetSRID(ST_MakePoint("
                f"ST_XMax({geomcol}), ST_YMin({geomcol})), {int(tblsrs)}), "
                f"ST_GeomFromText('POINT ({str(right)} {str(bottom)} 0)', {int(epsg)})"
            ") AS dist_lowright, "
            "ST_Distance(ST_SetSRID(ST_MakePoint("
                f"ST_XMin({geomcol}), ST_YMin({geomcol})), {int(tblsrs)}), "
                f"ST_GeomFromText('POINT ({str(left)} {str(bottom)} 0)', {int(epsg)})"
            ") AS dist_lowleft "
            f"FROM {tbl} AS tgrid"
        ") AS foo "
        "WHERE dist_topleft < 0.000001 AND dist_topright < 0.000001 "
        "AND dist_lowright < 0.000001 AND dist_lowleft < 0.000001"
    )

    df = q_to_obj(db, q)

    return df

