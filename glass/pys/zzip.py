"""
Compress and extract files (zip, tar.gz).
"""

from __future__ import annotations


def tar_compress_folder(tar_fld: str, tar_file: str) -> str:
    """
    Compress a folder into a ``.tar.gz`` file with the ``tar`` command.

    Parameters
    ----------
    tar_fld : str
        Folder to compress.
    tar_file : str
        Output file (relative paths are relative to the parent of ``tar_fld``).

    Returns
    -------
    str
        ``tar_file``.
    """
    
    import os
    from glass.pys  import execmd
    
    cmd = (
        f'cd {str(os.path.dirname(tar_fld))} && tar -czvf '
        f'{tar_file} {str(os.path.basename(tar_fld))}'
    )
    
    execmd(cmd)
    
    return tar_file


def zip_files(lst_files: list[str], zip_file: str) -> str:
    """
    Create a zip archive with a list of files (stored without folders).

    Parameters
    ----------
    lst_files : list of str
        Files to add.
    zip_file : str
        Output archive.

    Returns
    -------
    str
        ``zip_file``.
    """
    
    import zipfile
    import os
    
    __zip = zipfile.ZipFile(zip_file, mode='w')
    
    for f in lst_files:
        __zip.write(f, os.path.relpath(f, os.path.dirname(f)),
                    compress_type=zipfile.ZIP_DEFLATED)
    
    __zip.close()

    return zip_file


def zip_folder(folder: str, zip_file: str) -> None:
    """
    Create a zip archive with the files of a folder (not recursive).

    Parameters
    ----------
    folder : str
        Folder whose files are compressed.
    zip_file : str
        Output archive.
    """
    from glass.pys.oss import lst_ff
    
    files = lst_ff(folder)
    
    zip_files(files, zip_file)



def unzip(zipf: str, destination: str) -> str:
    """
    Extract a zip archive with the ``unzip`` command.

    Parameters
    ----------
    zipf : str
        Zip archive.
    destination : str
        Output folder.

    Returns
    -------
    str
        ``destination``.
    """

    from glass.pys import execmd

    execmd(f"unzip {zipf} -d {destination}")

    return destination



def pyunzip(zipf: str, destination: str) -> list[str]:
    """
    Extract a zip archive with the ``zipfile`` module.

    Parameters
    ----------
    zipf : str
        Zip archive.
    destination : str
        Output folder.

    Returns
    -------
    list of str
        Paths of the extracted files and folders.
    """

    import os
    from zipfile import ZipFile

    ff = []
    with ZipFile(zipf, 'r') as zipo:
        zipff = zipo.namelist()

        for f in zipff:
            zipo.extract(f, destination, pwd=None)

            ff.append(os.path.join(destination, f))

    return ff

