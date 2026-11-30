"""
Write in Models
"""

from __future__ import annotations

def update_model(model: str, data: list[dict]) -> None:
    """
    Create/update model records from a list of dicts.

    Parameters
    ----------
    model : str
        Dotted path to the model class.
    data : list of dict
        Field -> value per record.
    """
    
    from glass.pys import __import
    
    djangoCls = __import(model)
    __model = djangoCls()
    
    for row in data:
        for k in row:
            setattr(__model, k, row[k])
        __model.save()

