"""
Tools for Django
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.core.handlers.wsgi import WSGIHandler


def get_djgprj(path_to_proj: str) -> WSGIHandler:
    """
    Load a Django project so its models can be used from a script.

    Parameters
    ----------
    path_to_proj : str
        Folder of the Django project (with ``settings.py`` in a package of the
        same name).

    Returns
    -------
    django.core.handlers.wsgi.WSGIHandler
        WSGI application.
    """
    
    import os, sys
    
    # This is so Django knows where to find stuff.
    os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE",
        f"{os.path.basename(path_to_proj)}.settings"
    )
    
    sys.path.append(path_to_proj)
    
    # This is so my local_settings.py gets loaded.
    os.chdir(path_to_proj)
    
    # This is so models get loaded.
    from django.core.wsgi import get_wsgi_application
    
    return get_wsgi_application()

