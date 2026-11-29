"""
Operating system helpers: file properties, listing, creating, deleting,
renaming and copying files and folders.
"""

from __future__ import annotations

import os
import re

from glass.pys import obj_to_lst

def os_name() -> str:
    """
    Return the name of the operating system.

    Returns
    -------
    str
        ``'Linux'``, ``'Windows'`` or ``'Darwin'``.
    """
    import platform
    return str(platform.system())


def cpu_cores(api: str = 'os') -> int:
    """
    Return the number of logical CPU cores.

    Parameters
    ----------
    api : str, default 'os'
        ``'os'`` uses ``os.cpu_count()``; any other value uses
        ``multiprocessing.cpu_count()``.

    Returns
    -------
    int
        Number of logical cores.
    """

    if api == 'os':
        return os.cpu_count()
    else:
        import multiprocessing
        return multiprocessing.cpu_count()


def fprop(__file: str, prop: str | list[str], forceLower: bool | None = None,
          fs_unit: str | None = None) -> str | float | dict[str, str | float]:
    """
    Return properties of a file path: name, extension and/or size.

    Parameters
    ----------
    __file : str
        Path to the file.
    prop : str or list of str
        Properties to return: ``'filename'``/``'fn'`` (name without extension),
        ``'fileformat'``/``'ff'`` (extension with the dot, e.g. ``'.tif'``),
        ``'filesize'``/``'fs'`` (size).
    forceLower : bool, optional
        If True, the file name is returned in lower case.
    fs_unit : str, optional
        Unit of the size: ``'MB'`` (default), ``'KB'``; any other value returns
        bytes.

    Returns
    -------
    str, float or dict
        With a single property, its value. With several, a dict with keys
        ``'filename'``, ``'fileformat'`` and/or ``'filesize'``.

    Examples
    --------
    >>> fprop('/data/dem.tif', 'fn')
    'dem'
    >>> fprop('/data/dem.tif', ['fn', 'ff'])
    {'filename': 'dem', 'fileformat': '.tif'}
    """

    prop = obj_to_lst(prop)

    result = {}

    fn, ff = os.path.splitext(os.path.basename(__file))

    if 'filename' in prop or 'fn' in prop:
        result['filename'] = fn if not forceLower else fn.lower()
    
    if 'fileformat' in prop or 'ff' in prop:
        result['fileformat'] = ff
    
    if 'filesize' in prop or 'fs' in prop:
        fs_unit = 'MB' if not fs_unit else fs_unit

        fs = os.path.getsize(__file)

        if fs_unit == 'MB':
            fs  = (fs / 1024.0) / 1024
        
        elif fs_unit == 'KB':
            fs = fs / 1024.0
        
        result['filesize'] = fs
    
    if len(prop) == 1:
        if prop[0] == 'fn':
            return result['filename']
        elif prop[0] == 'ff':
            return result['fileformat']
        elif prop[0] == 'fs':
            return result['filesize']
        else:
            return result[prop[0]]
    else:
        return result


def lst_ff(w: str, file_format: str | list[str] | None = None,
           filename: str | list[str] | None = None,
           fnpart: str | list[str] | None = None,
           rfilename: bool | None = None) -> list[str]:
    """
    List the files of a folder (not recursive), optionally filtered.

    Parameters
    ----------
    w : str
        Folder to list.
    file_format : str or list of str, optional
        Extensions to keep, with or without the dot (``'tif'`` or ``'.tif'``).
        Matching ignores case.
    filename : str or list of str, optional
        Keep only files whose name without extension is in this list. Ignored
        if ``fnpart`` is given.
    fnpart : str or list of str, optional
        Keep only files whose name contains one of these strings.
    rfilename : bool, optional
        If True, return file names instead of absolute paths.

    Returns
    -------
    list of str
        Paths (or names) of the files found.
    """
    
    filename = None if filename and fnpart else filename
    
    # Prepare file format list
    if file_format:
        formats = obj_to_lst(file_format)

        of = []
        
        for f in range(len(formats)):
            if formats[f][0] != '.':
                formats[f] = f'.{formats[f]}'
            
            # Force UPPER CASE
            if formats[f] == formats[f].lower():
                if formats[f].upper() not in formats:
                    of.append(formats[f].upper())
            
            else:
                if formats[f].lower() not in formats:
                    of.append(formats[f].lower())
        
        formats.extend(of)
    
    # List files
    r = []
    for (d, _d_, f) in os.walk(w):
        r.extend(f)
        break
    
    # Filter files by format or not
    if not file_format:
        if not rfilename:
            t = [os.path.join(w, i) for i in r]
        else:
            t = [i for i in r]
    
    else:
        if not rfilename:
            t = [
                os.path.join(w, i) for i in r
                if os.path.splitext(i)[1] in formats
            ]
        else:
            t = [i for i in r if os.path.splitext(i)[1] in formats]
    
    # Filter by filename
    if not filename and not fnpart: return t
    
    elif filename and not fnpart:
        filename = obj_to_lst(filename)
        
        _t = []
        for i in t:
            fn = fprop(i, 'fn') if not rfilename else i
            if fn in filename:
                _t.append(i)
        
        return _t
    
    elif not filename and fnpart:
        fnp = obj_to_lst(fnpart)
        
        _t = []
        for i in t:
            fn = fprop(i, 'fn') if not rfilename else i
            
            for _f in fnp:
                if _f in fn:
                    _t.append(i)
                    break
        
        return _t


def lst_fld(w: str, name: bool | None = None, namepart: str | list[str] | None = None,
            ignore_gdb: bool | None = None) -> list[str]:
    """
    List the sub-folders of a folder (not recursive).

    Parameters
    ----------
    w : str
        Folder to list.
    name : bool, optional
        If True, return folder names instead of paths.
    namepart : str or list of str, optional
        Keep only folders whose name contains one of these strings.
    ignore_gdb : bool, optional
        If True, skip ESRI File Geodatabases (folders ending in ``.gdb``).

    Returns
    -------
    list of str
        Paths (or names) of the sub-folders.
    """
    
    foldersname = []
    for (dirname, dirsname, filename) in os.walk(w):
        foldersname.extend(dirsname)
        break
    
    if namepart:
        fnp = obj_to_lst(namepart)
        l = []

        for fld in foldersname:
            for _f in fnp:
                if _f in fld:
                    l.append(fld)

                    break
        
    else:
        l = foldersname
    
    if ignore_gdb:
        _l = []

        for f in l:
            if f[-4:] == '.gdb':
                continue
            _l.append(f)
    
    else:
        _l = l
    
    return _l if name else [os.path.join(w, fld) for fld in _l]


def list_folders_files(w: str, name: bool | None = None) -> list[str]:
    """
    List the sub-folders and files of a folder (not recursive).

    Parameters
    ----------
    w : str
        Folder to list.
    name : bool, optional
        If True, return names instead of paths.

    Returns
    -------
    list of str
        Sub-folders followed by files.
    """
    
    fld_file = []
    for (dirname, dirsname, filename) in os.walk(w):
        fld_file.extend(dirsname)
        fld_file.extend(filename)
        break
    
    if name:
        return fld_file
    
    else:
        return [os.path.join(w, f) for f in fld_file]


def lst_folders_subfiles(path: str, filter_folder: str | list[str] | None = None,
                         files_format: str | list[str] | None = None,
                         only_filename: bool | None = None) -> dict[str, list[str]]:
    """
    List the sub-folders of a folder and the files inside each one.

    Parameters
    ----------
    path : str
        Parent folder.
    filter_folder : str or list of str, optional
        Keep only sub-folders whose name contains one of these strings.
    files_format : str or list of str, optional
        Extensions of the files to list.
    only_filename : bool, optional
        If True, list file names instead of paths.

    Returns
    -------
    dict of {str: list of str}
        Sub-folder name -> files in it.
    """
    
    folders_in_path = lst_fld(path, namepart=filter_folder)
    
    out = {}
    for folder in folders_in_path:
        fname = os.path.basename(folder)
        out[fname] = lst_ff(
            folder, file_format=files_format
        )
        
        if only_filename:
            for i in range(len(out[fname])):
                out[fname][i] = os.path.basename(out[fname][i])
    
    return out

"""
Manage folders
"""

def mkdir(folder: str, randName: bool | None = None, timerand: bool | None = None,
          overwrite: bool = True) -> str:
    """
    Create a folder, replacing it if it already exists.

    Parameters
    ----------
    folder : str
        Path of the folder to create. With ``randName`` or ``timerand`` it is the
        parent folder.
    randName : bool, optional
        If True, create a sub-folder of ``folder`` with a random 10-character
        name.
    timerand : bool, optional
        If True, create a sub-folder named after the current time
        (:func:`glass.pys.tm.now_as_str`). Takes precedence over ``randName``.
    overwrite : bool, default True
        If True, an existing folder is deleted with all its content; if False,
        an error is raised.

    Returns
    -------
    str
        Path of the created folder.

    Raises
    ------
    ValueError
        If the folder exists and ``overwrite`` is False.
    """
    
    if randName or timerand:
        import random
        from glass.pys.tm import now_as_str

        if timerand:
            folder = os.path.join(folder, now_as_str())
        
        else:
            chars = '0123456789qwertyuiopasdfghjklzxcvbnm'
        
            name = ''
            for i in range(10):
                name+=random.choice(chars)
        
            folder = os.path.join(folder, name)
    
    if os.path.exists(folder):
        if overwrite:
            import shutil
            
            shutil.rmtree(folder)
        else:
            raise ValueError(f"{folder} already exists")
    
    os.mkdir(folder)
    
    return folder


def fld_exists(fld: str) -> int | None:
    """
    Check whether a folder exists.

    Parameters
    ----------
    fld : str
        Path to the folder.

    Returns
    -------
    int or None
        ``1`` if it exists, ``None`` otherwise.
    """

    flds = lst_fld(os.path.dirname(fld), name=True)

    if os.path.basename(fld) in flds:
        return 1
    else:
        return None


"""
Delete things
"""

def del_folder(folder: str) -> None:
    """
    Delete a folder and its content, if it exists.

    Parameters
    ----------
    folder : str
        Path to the folder.
    """
    
    import shutil
    
    if os.path.exists(folder) and os.path.isdir(folder):
        shutil.rmtree(folder)


def del_file(_file: str | list[str]) -> None:
    """
    Delete one or more files, ignoring paths that do not exist.

    Parameters
    ----------
    _file : str or list of str
        Path(s) to delete.
    """
    
    from glass.pys import obj_to_lst
    
    for ff in obj_to_lst(_file):
        if os.path.isfile(ff) and os.path.exists(ff):
            os.remove(ff)



def del_file_folder_tree(fld: str, file_format: str) -> None:
    """
    Delete all files with a given extension in a folder and its sub-folders.

    Parameters
    ----------
    fld : str
        Root folder.
    file_format : str
        Extension, with or without the dot. Matching is case-sensitive.
    """
    
    if file_format[0] != '.':
        file_format = '.' + file_format
    
    for (dirname, sub_dir, filename) in os.walk(fld):
        for f in filename:
            if os.path.splitext(f)[1] == file_format:
                os.remove(os.path.join(dirname, f))


def del_files_by_name(folder: str, names: str | list[str]) -> None:
    """
    Delete the files of a folder whose name (without extension) is in a list.

    All files sharing that name are deleted, whatever their extension (useful
    for Shapefiles, whose parts share the name).

    Parameters
    ----------
    folder : str
        Folder.
    names : str or list of str
        File names without extension.
    """
    
    
    lst_files = lst_ff(folder, filename=names)
    
    for f in lst_files:
        del_file(f)


def del_files_by_partname(folder: str, partname: str) -> None:
    """
    Delete the files of a folder whose name contains a string.

    Parameters
    ----------
    folder : str
        Folder.
    partname : str
        Substring searched in the file names (extension included).
    """
    
    files = lst_ff(folder)
    
    for _file in files:
        if partname in os.path.basename(_file):
            del_file(_file)


"""
Rename things
"""

def rename_files_with_same_name(folder: str, oldName: str, newName: str) -> list[str]:
    """
    Rename all files with a given name, keeping their extensions.

    Useful for multi-file formats such as Shapefiles.

    Parameters
    ----------
    folder : str
        Folder.
    oldName : str
        Current name, without extension.
    newName : str
        New name, without extension.

    Returns
    -------
    list of str
        Paths of the renamed files.
    """
    
    _Files = lst_ff(folder, filename=oldName)
    
    Renamed = []
    for f in _Files:
        newFile = os.path.join(folder, newName + fprop(f, 'ff'))
        os.rename(f, newFile)
        
        Renamed.append(newFile)
    
    return Renamed


def onFolder_rename(fld: str, toBeReplaced: str, replacement: str,
                    only_files: bool = True, only_folders: bool | None = None) -> None:
    """
    Replace a substring in the names of the files and/or folders of a folder.

    Extensions are not changed.

    Parameters
    ----------
    fld : str
        Folder.
    toBeReplaced : str
        Substring to replace.
    replacement : str
        New substring.
    only_files : bool, default True
        Rename only files.
    only_folders : bool, optional
        Rename only sub-folders (use with ``only_files=False``). With both False,
        files and sub-folders are renamed.

    Raises
    ------
    ValueError
        If ``only_files`` and ``only_folders`` are both True.
    """
    

    if not only_files and not only_folders:
        files = list_folders_files(fld)

    elif not only_files and only_folders:
        files = lst_fld(fld)

    elif only_files and not only_folders:
        files = lst_ff(fld)

    else:
        raise ValueError('only_files and only_folders cannot both be True')

    for __file in files:
        if os.path.isfile(__file):
            filename = os.path.splitext(os.path.basename(__file))[0]
        else:
            filename = os.path.basename(__file)

        if toBeReplaced in filename:
            renamed = filename.replace(toBeReplaced, replacement)

            if os.path.isfile(__file):
                renamed = renamed + os.path.splitext(os.path.basename(__file))[1]

            os.rename(
                __file, os.path.join(os.path.dirname(__file), renamed)
            )


def onFolder_rename2(folder: str, newBegin: str, stripStr: str,
                     fileFormats: str | list[str] | None = None) -> None:
    """
    Remove a substring from file names and add a prefix.

    The resulting names are in lower case.

    Parameters
    ----------
    folder : str
        Folder.
    newBegin : str
        Prefix added to every name.
    stripStr : str
        Substring removed from the names.
    fileFormats : str or list of str, optional
        Extensions of the files to rename (all files if omitted).
    """
    
    files = lst_ff(folder, file_format=fileFormats)
    
    for _file in files:
        name = fprop(_file, 'fn', forceLower=True)
        
        new_name = name.replace(stripStr, '')
        new_name = f"{newBegin}{new_name}{fprop(_file, 'ff')}"
        
        os.rename(_file, os.path.join(os.path.dirname(_file), new_name))


def rename_mantainid(folder: str, new_name: str) -> None:
    """
    Rename all files of a folder to ``<new_name>_<number>``, keeping the first
    integer found in each original name.

    Parameters
    ----------
    folder : str
        Folder.
    new_name : str
        New base name.

    Examples
    --------
    With ``new_name='dclv'``, ``filename100_tst.tif`` becomes ``dclv_100.tif``.
    """

    fs = lst_ff(folder, rfilename=True)

    for f in fs:
        fn, fe = os.path.splitext(f)

        int_v = re.search(r'\d+', fn).group()

        nname = f"{new_name}_{int_v}{fe}"

        os.rename(
            os.path.join(folder, f),
            os.path.join(folder, nname)
        )


"""
Copy Things
"""

def copy_file(src: str, dest: str, move: bool | None = None) -> str:
    """
    Copy (or move) a file.

    Parameters
    ----------
    src : str
        Source file.
    dest : str
        Destination path.
    move : bool, optional
        If True, move the file instead of copying it.

    Returns
    -------
    str
        ``dest``.
    """
    
    if not move:
        from shutil import copyfile
    
        copyfile(src, dest)
    
    else:
        from shutil import move as mv

        mv(src, dest)
    
    return dest


"""
Specific Utils to manage data in folders
"""

def identify_groups(folder: str, splitStr: str, groupPos: int, outFolder: str) -> None:
    """
    Copy files into one sub-folder per group, where the group is part of the
    file name.

    Each name is split in two by ``splitStr``; the part at ``groupPos`` is the
    group and the other part becomes the new file name.

    Parameters
    ----------
    folder : str
        Folder with the input files.
    splitStr : str
        Separator between name and group, e.g. ``'_'``.
    groupPos : int
        ``0`` if the group is the first part, ``1`` if it is the second.
    outFolder : str
        Folder where the group sub-folders are created.
    """
    
    files = lst_ff(folder)
    
    # List groups and relate files with groups:
    groups = {}
    for _file in files:
        # Split filename
        filename = os.path.splitext(os.path.basename(_file))[0]
        fileForm = os.path.splitext(os.path.basename(_file))[1]
        group = filename.split(splitStr)[groupPos]
        namePos = 1 if not groupPos else 0
        
        if group not in groups:
            groups[group] = [[filename.split(splitStr)[namePos], fileForm, _file]]
        else:
            groups[group].append([filename.split(splitStr)[namePos], fileForm, _file])
    
    # Create one folder for each group and put there the files related
    # with that group.
    for group in groups:
        group_folder = mkdir(os.path.join(outFolder, group))
            
        for filename in groups[group]:
            copy_file(
                filename[2],
                os.path.join(group_folder, f'{filename[0]}{filename[1]}')
            )

