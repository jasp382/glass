"""
Info about Django Models
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.db.models import Model


def get_special_tables() -> dict[str, str]:
    """
    Django built-in tables that need special handling, mapped to their model
    paths.

    Returns
    -------
    dict of {str: str}
        Table -> model path.
    """
    return {
        'auth_user'        : 'django.contrib.auth.models.User',
        'auth_group'       : 'django.contrib.auth.models.Group',
        'auth_user_groups' : ''
    }


def get_ignore_tables() -> list[str]:
    """
    Django built-in tables ignored when exporting/importing data.

    Returns
    -------
    list of str
        Table names.
    """
    return [
        'django_Permission',
        'django_Group',
        'django_LogEntry'
    ]


def list_fieldsName(model_obj: type[Model]) -> list[str]:
    """
    Field names of a model.

    Parameters
    ----------
    model_obj : type
        Model class.

    Returns
    -------
    list of str
        Field names.
    """
    
    fields = model_obj._meta.get_fields()
    
    fld_name = [fld.name for fld in fields]
    
    return fld_name


def get_fieldsTypes(model_obj: type[Model]) -> dict[str, type]:
    """
    Python type of each field of a model (int, str, ...).

    Parameters
    ----------
    model_obj : type
        Model class.

    Returns
    -------
    dict
        Field -> type.
    """
    
    fields = model_obj._meta.get_fields()
    
    flds = {}
    for field in fields:
        t = field.get_internal_type()
        
        if t == 'AutoField' or t == 'IntegerField' or \
            t == 'BigAutoField' or t == 'BigIntegerField':
            flds[field.name] = int
        
        elif t == 'CharField':
            flds[field.name] = str
        
        elif t == 'BooleanField' or t == 'ForeignKey' or \
            t == 'PolygonField' or t == 'DateField':
            continue
        else:
            continue
    
    return flds


def isForeign_key_in_model(mdl: str, exportAllFields: bool | None = None, specialModel: bool | None = None) -> dict | tuple[dict, list]:
    """
    Foreign-key fields of a model.

    Parameters
    ----------
    mdl : str
        Model as ``'<app>_<model>'`` (or a special table with ``specialModel``).
    exportAllFields : bool, optional
        Also return all field names.
    specialModel : bool, optional
        ``mdl`` is a Django built-in table.

    Returns
    -------
    dict or tuple
        Field -> related model, or (that, all fields).

    Raises
    ------
    ValueError
        If the model is invalid.
    """
    
    from django.contrib.gis.db import models
    from glass.pys import __import
    
    # List fields in model
    if mdl and specialModel:
        raise ValueError(
            'Please define modelName/AppName or only specialModel'
        )
    
    if mdl:
        modelObj = __import(mdl)
    
    elif specialModel:
        modelObj = __import(get_special_tables()[specialModel])
    
    else:
        raise ValueError((
            'Nothing to do... '
            'Please define modelName/AppName or only specialModel'
        ))
    
    fields = list_fieldsName(modelObj)
    
    # Check if the field is a foreign key
    fk_fields = []
    for field in fields:
        fieldObj = modelObj._meta.get_field(field)
        if isinstance(fieldObj, models.ForeignKey):
            fk_fields.append(field)
    
    return fk_fields if not exportAllFields else \
           (fk_fields, fields)


def lst_mdl_no_fk(tables: list[str], proj_path: str | None = None) -> list[str]:
    """
    Models of a list that have no foreign keys.

    Parameters
    ----------
    tables : list of str
        Models as ``<app>_<model>``.
    proj_path : str, optional
        Django project to load first.

    Returns
    -------
    list of str
        Models without foreign keys.
    """
    
    if proj_path:
        from glass.wg.djg import get_djgprj
        
        application = get_djgprj(proj_path)
    
    result = []
    for mdl in tables:
        fk_fields = isForeign_key_in_model(mdl)
        
        if fk_fields:
            continue
        else:
            result.append(mdl)
    
    return result


def lst_mdl_proj(path: str, thereIsApp: bool | None = None, returnClassName: bool | None = None) -> list | dict:
    """
    Models of a Django project.

    Parameters
    ----------
    path : str
        Project folder.
    thereIsApp : bool, optional
        The project is already loaded.
    returnClassName : bool, optional
        Return app -> class names instead of table names.

    Returns
    -------
    list or dict
        Models.
    """
    
    if not thereIsApp:
        from glass.wg.djg import get_djgprj
        
        application = get_djgprj(path)
    
    from glass.wg.djg.i import list_djg_apps
    
    lst_apps = list_djg_apps(path)
    
    from django.apps import apps
    
    mdls = [] if not returnClassName else {}
    for __app in lst_apps:
        mdl = apps.get_app_config(__app).models
        
        if not returnClassName:
            mdls += ["{}_{}".format(__app, k) for k in mdl]
        else:
            for k in mdl:
                mdls["{}_{}".format(__app, k)] = mdl[k].__name__
    
    return mdls

