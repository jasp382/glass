"""
Deal with files
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.core.files.uploadedfile import UploadedFile



def save_file(save_fld: str, _file: UploadedFile) -> str:
    """
    Save an uploaded file to a folder.

    Parameters
    ----------
    save_fld : str
        Destination folder.
    _file : django.core.files.uploadedfile.UploadedFile
        Uploaded file.

    Returns
    -------
    str
        Path of the saved file.
    """
    
    import os
    
    file_out = os.path.join(save_fld, _file.name)
    with open(file_out, 'wb+') as destination:
        for chunk in _file.chunks():
            destination.write(chunk)
    
    return file_out

