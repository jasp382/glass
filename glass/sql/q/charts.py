"""
Filter PostgreSQL Table Data and create charts in XLS File
with that data
"""

from __future__ import annotations


def bar_chart_by_query(db: str, query: str, xaxis_col: str, chart_data_fld_name: str,
                       series: list, outxls: str) -> str:
    """
    Run a query once per series and write a bar chart with the results to an
    Excel file.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    query : str
        Query with a ``{}`` placeholder filled with each series value, e.g.
        ``"SELECT x, n FROM t WHERE s={}"``.
    xaxis_col : str
        Column used as categories (x axis).
    chart_data_fld_name : str
        Column with the values; renamed after each series.
    series : list
        Series values (one bar per series).
    outxls : str
        Output Excel file.

    Returns
    -------
    str
        ``outxls``.
    """
    
    from glass.sql.q      import q_to_obj
    from glass.pd.joins   import combine_dfs
    from glass.tbl.xls.charts import barchart_in_xls_from_df
    
    dataDf = []
    for serie in series:
        data = q_to_obj(db, query.format(serie), db_api='psql')
        data.rename(columns={chart_data_fld_name : serie}, inplace=True)
        
        dataDf.append(data)
    
    main_df = dataDf[0]
    main_df = combine_dfs(main_df, dataDf[1:], xaxis_col)
    
    outxls = barchart_in_xls_from_df(main_df, outxls, series, xaxis_col)
    
    return outxls