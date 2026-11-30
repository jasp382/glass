"""
Information about Django Project
"""

from __future__ import annotations


def list_djg_apps(path_to_django_proj: str) -> list[str]:
    """
    Django apps of a project (folders with an ``apps.py``).

    Parameters
    ----------
    path_to_django_proj : str
        Project folder.

    Returns
    -------
    list of str
        App names.
    """
    
    import os
    from glass.pys.oss import lst_folders_subfiles
    
    # Get project name
    projectName = os.path.basename(path_to_django_proj)
    
    # List folders and files in the folders
    projFolders = lst_folders_subfiles(
        path_to_django_proj, files_format='.py',
        only_filename=True
    )
    
    apps = []
    # Check if the folder is a app
    for folder in projFolders:
        if os.path.basename(folder) == projectName:
            continue
        
        if '__init__.py' in projFolders[folder] or \
           'apps.py' in projFolders[folder]:
            apps.append(os.path.basename(folder))
    
    return apps

