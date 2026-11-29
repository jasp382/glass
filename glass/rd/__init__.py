"""
Read tables from files into pandas objects.
"""

from __future__ import annotations

import pandas as pd
from glass.pys.oss import fprop
from glass.pys  import obj_to_lst

def tbl_to_obj(tblFile: str, sheet: str | int | None = None,
              useFirstColAsIndex: bool | None = None,
              _delimiter: str | None = None, encoding_: str = 'utf8', output: str = 'df',
              fields: str | list[str] | None = None, colsAsArray: bool | None = None,
              csvheader: bool = True, fformat: str | None = None) -> pd.DataFrame | dict | list[dict]:
    """
    Read a table file (dBase, ODS, Excel, CSV/TXT) into a DataFrame or dict.

    Parameters
    ----------
    tblFile : str
        Path to the table.
    sheet : str or int, optional
        Sheet name or index for ``.xls``/``.xlsx`` (default: first sheet) and
        ``.ods`` (required).
    useFirstColAsIndex : bool, optional
        Excel only: use the first column as the index.
    _delimiter : str, optional
        Column separator; required for ``.csv`` and ``.txt``.
    encoding_ : str, default 'utf8'
        Text encoding of ``.csv``/``.txt`` files.
    output : str, default 'df'
        ``'df'`` (DataFrame), ``'dict'`` (``DataFrame.to_dict('index')``, or
        ``'list'`` with ``colsAsArray``) or ``'array'`` (list of records, with a
        ``FID`` column holding the index).
    fields : str or list of str, optional
        Columns to keep. For Excel, ``'ALL'`` reads every column.
    colsAsArray : bool, optional
        With ``output='dict'``, return ``{column: [values]}``.
    csvheader : bool, default True
        Whether the first line of a ``.csv``/``.txt`` file is a header.
    fformat : str, optional
        Force the format (e.g. ``'.csv'``) instead of using the extension.

    Returns
    -------
    pandas.DataFrame, dict or list of dict
        Table in the format given by ``output``.

    Raises
    ------
    ValueError
        If the format is not supported, or ``sheet``/``_delimiter`` is missing
        when required.
    """
    
    
    fFormat = fprop(tblFile, 'ff') if not fformat else \
        fformat
    
    if fFormat == '.dbf':
        """
        Convert dBase to Pandas Dataframe
        """
        
        from simpledbf import Dbf5
        
        dbfObj = Dbf5(tblFile)
        
        tableDf = dbfObj.to_dataframe()
    
    elif fFormat == '.ods':
        """
        ODS file to Pandas Dataframe
        """
        
        from pyexcel_ods import get_data
        
        if not sheet:
            raise ValueError("You must specify sheet name when converting ods files")
        
        data = get_data(tblFile)[sheet]
        
        tableDf = pd.DataFrame(data[1:], columns=data[0])
    
    elif fFormat == '.xls' or fFormat == '.xlsx':
        """
        XLS to Pandas Dataframe
        """
        
        from glass.pys import obj_to_lst
        
        sheet = 0 if not sheet else sheet
        
        indexCol = 0 if useFirstColAsIndex else None
        
        tableDf = pd.read_excel(
            tblFile, sheet, index_col=indexCol,
            engine="openpyxl",
            dtype='object',
            usecols=obj_to_lst(fields) if fields != "ALL" else None
        )
    
    elif fFormat == '.txt' or fFormat == '.csv':
        """
        Text file to Pandas Dataframe
        """
        
        if not _delimiter:
            raise ValueError(
                "You must specify _delimiter when converting txt files"
            )
        
        if csvheader:
            tableDf = pd.read_csv(
                tblFile, sep=_delimiter, low_memory=False,
                encoding=encoding_
            )
        else:
            tableDf = pd.read_csv(
                tblFile, sep=_delimiter, low_memory=False,
                encoding=encoding_, header=None
            )
    
    else:
        raise ValueError(f'{fFormat} is not a valid table format!')
    
    if fields:
        
        fields = obj_to_lst(fields)
        if fields:
            delCols = []
            for fld in list(tableDf.columns.values):
                if fld not in fields:
                    delCols.append(fld)
            
            if delCols:
                tableDf.drop(delCols, axis=1, inplace=True)
    
    if output != 'df':
        if output == 'dict':
            orientation = "index" if not colsAsArray else "list"
        
        elif output == 'array':
            tableDf["FID"] = tableDf.index
            
            orientation = "records"
        
        tableDf = tableDf.to_dict(orient=orientation)
    
    return tableDf

