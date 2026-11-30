"""
Filter data from Django Models
"""

from __future__ import annotations


def get_model_obj_by_query(model: str, query: str) -> object:
    """
    Model objects returned by a raw SQL query.

    Parameters
    ----------
    model : str
        Model as ``'<app>_<model>'``.
    query : str
        SQL query.

    Returns
    -------
    object
        ``RawQuerySet``.
    """
    
    from glass.pys import __import
    
    # Get Model Object
    app_model = model.split('_')
    modelObj = __import('{}.models.{}'.format(
        app_model[0], '_'.join(app_model[1:])
    ))
    
    out = modelObj.objects.raw(query)
    
    return out

