"""
Database Table to HTTP Response
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.http import HttpRequest, HttpResponse



def tbl_to_http(request: HttpRequest, dtype: str, table: str) -> HttpResponse:
    """
    JSON/GeoJSON response with the records of a model filtered by GET
    parameters.

    Parameters
    ----------
    request : django.http.HttpRequest
        Request.
    dtype : str
        ``'json'`` or ``'gjson'``.
    table : str
        Model as ``<app>_<model>``.

    Returns
    -------
    django.http.HttpResponse
        Response.
    """
    
    from django.http import HttpResponse
    from glass.wg.djg.mdl.serial import serialize_by_getParam
    
    data = serialize_by_getParam(request, dtype, table)
    
    return HttpResponse(data, content_type='json')


def tbl_to_http_filter(request: HttpRequest, dtype: str, table: str, field: str, value: str, typevalue: str) -> HttpResponse:
    """
    JSON/GeoJSON response with the records whose field equals a value.

    Parameters
    ----------
    request : django.http.HttpRequest
        Request.
    dtype : str
        ``'json'`` or ``'gjson'``.
    table : str
        Model.
    field : str
        Field.
    value : str
        Value.
    typevalue : str
        ``'str'`` to quote the value.

    Returns
    -------
    django.http.HttpResponse
        Response.
    """
    
    from django.http import HttpResponse
    from glass.wg.djg.mdl.serial import tbl_serialize
    
    __val = "'{}'".format(value) if typevalue == 'str' else value
    """
    data = serialize_by_query(
        table, "SELECT * FROM {} WHERE {}={}".format(
            table, field, __val
        ), dtype
    )"""
    data = tbl_serialize(table, dtype, filterQ={field: value})
    
    return HttpResponse(data, content_type='json')


def tbl_to_http_join(request: HttpRequest, dtype: str, table: str, fid: str, join_table: str, join_fid: str,
                     interest_field: str, value: str) -> HttpResponse:
    """
    JSON/GeoJSON response with the records of a table joined to another and
    filtered by one field.

    Parameters
    ----------
    request : django.http.HttpRequest
        Request.
    dtype : str
        ``'json'`` or ``'gjson'``.
    table : str
        Main table.
    fid : str
        Key of the main table.
    join_table : str
        Joined table.
    join_fid : str
        Foreign key in the joined table.
    interest_field : str
        Field in the WHERE clause.
    value : str
        Value.

    Returns
    -------
    django.http.HttpResponse
        Response.
    """
    
    from django.http import HttpResponse
    from glass.wg.djg.mdl.serial import serialize_by_query
    
    obj_of_int = '\'{}\''.format(str(
        value)) if type(value) == str else str(value)
    
    QUERY = (
        'SELECT * FROM {tbl} INNER JOIN {jntbl} ON '
        '{tbl}.{fld_tbl} = {jntbl}.{fld_jntbl} '
        'WHERE {fld}={val};'
    ).format(
        tbl=table, jntbl=join_table,
        fld_tbl=fid, fld_jntbl=join_fid,
        fld=interest_field, val=obj_of_int
    )
    
    data = serialize_by_query(table, QUERY, dtype)
    
    return HttpResponse(data, content_type='json')


def del_dt_tbl(request: HttpRequest, appname: str, table: str) -> HttpResponse:
    """
    Delete all records of a model.

    Parameters
    ----------
    request : django.http.HttpRequest
        Request.
    appname : str
        App name.
    table : str
        Model name.

    Returns
    -------
    django.http.HttpResponse
        Confirmation message.
    """
    
    from django.http import HttpResponse
    from glass.pys   import __import
    
    mdl = __import('{}.models.{}'.format(appname, table))
    
    mdl.objects.all().delete()
    
    return HttpResponse('{}_{} is now without data!'.format(appname, table))

