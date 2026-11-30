"""
Methods for processing xls files
"""

from __future__ import annotations


def create_empty_file(path: str, engine: str = 'xlwt') -> str:
    """
    Create an empty Excel workbook.

    Parameters
    ----------
    path : str
        Output file (``.xls`` for ``xlwt``, ``.xlsx`` for ``openpyxl``).
    engine : str, default 'xlwt'
        ``'xlwt'`` or ``'openpyxl'``.

    Returns
    -------
    str
        ``path``.
    """
    
    if engine == 'xlwt':
        import xlwt
    
        xls = xlwt.Workbook()
    
        sheet = xls.add_sheet("Folha1")
    
        xls.save(path)
    
    elif engine == 'openpyxl':
        import openpyxl
        
        xls = openpyxl.Workbook()
        
        xls.save(path)
    
    return path