"""
Pure-Python helpers used across GLASS (lists, shell commands, memory).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from types import ModuleType
    from typing import Any

    import pandas as pd


def pyv() -> str:
    """
    Return the version of the running Python interpreter.

    Returns
    -------
    str
        Version as ``'major.minor'``, e.g. ``'3.12'``.
    """

    import sys

    v = sys.version_info

    return f"{str(v.major)}.{str(v.minor)}"


def obj_to_lst(obj: Any) -> list | None:
    """
    Wrap an object in a list, unless it already is one.

    Used by functions that accept either a single value or a list of values.

    Parameters
    ----------
    obj : Any
        Object to convert.

    Returns
    -------
    list or None
        ``obj`` unchanged if it is a list, ``[obj]`` otherwise, or ``None`` if
        ``obj`` is ``None``.
    """

    return obj if type(obj) == list else [obj] if obj != None else None


def execmd(cmd: str, raiseError: bool = True) -> str | None:
    """
    Run a shell command and return its standard output.

    Parameters
    ----------
    cmd : str
        Command line to run (executed with ``shell=True``).
    raiseError : bool, default True
        If True, raise an exception when the command exits with a non-zero code;
        otherwise print the error and return ``None``.

    Returns
    -------
    str or None
        Decoded standard output, or ``None`` if the command failed and
        ``raiseError`` is False.

    Raises
    ------
    ValueError
        If the command fails and ``raiseError`` is True. The message includes the
        command, its output and its error stream.
    """
    import subprocess
    
    p = subprocess.Popen(cmd, shell=True,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    out, err = p.communicate()
    
    if p.returncode != 0:

        error = (
            'Message: Command execution ended with error\n'
            f'Command was: {cmd}\n'
            f'Output: {out.decode("utf-8")}\n'
            f'Error: {err.decode("utf-8")}'
        )
        if raiseError:
            raise ValueError(error)
        
        else:
            print(error)
            return None
    
    else:
        return out.decode('utf-8')


def __import(full_path: str) -> ModuleType:
    """
    Import a dotted module path and return the last module object.

    Parameters
    ----------
    full_path : str
        Dotted path, e.g. ``'glass.pys.oss'``.

    Returns
    -------
    types.ModuleType
        The module at the end of the path (``oss`` in the example).
    """
    
    components = full_path.split('.')
    mod = __import__(components[0])
    
    for comp in components[1:]:
        mod = getattr(mod, comp)
    
    return mod



def reduce_memory_usage(df: pd.DataFrame, verbose: bool = True) -> pd.DataFrame:
    """
    Downcast numeric columns of a DataFrame to the smallest type that fits.

    Integer columns become ``int8``/``int16``/``int32``/``int64`` and float
    columns ``float16``/``float32``/``float64``, according to their min and max
    values. The DataFrame is changed in place.

    Parameters
    ----------
    df : pandas.DataFrame
        DataFrame to optimise.
    verbose : bool, default True
        If True, print the final memory usage and the reduction achieved.

    Returns
    -------
    pandas.DataFrame
        The same DataFrame, with downcast columns.
    """
    import numpy as np
    
    numerics = ["int8", "int16", "int32", "int64", "float16", "float32", "float64"]
    start_mem = df.memory_usage().sum() / 1024 ** 2
    for col in df.columns:
        col_type = df[col].dtypes
        if col_type in numerics:
            c_min = df[col].min()
            c_max = df[col].max()
            if str(col_type)[:3] == "int":
                if c_min > np.iinfo(np.int8).min and c_max < np.iinfo(np.int8).max:
                    df[col] = df[col].astype(np.int8)
                elif c_min > np.iinfo(np.int16).min and c_max < np.iinfo(np.int16).max:
                    df[col] = df[col].astype(np.int16)
                elif c_min > np.iinfo(np.int32).min and c_max < np.iinfo(np.int32).max:
                    df[col] = df[col].astype(np.int32)
                elif c_min > np.iinfo(np.int64).min and c_max < np.iinfo(np.int64).max:
                    df[col] = df[col].astype(np.int64)
            else:
                if (
                    c_min > np.finfo(np.float16).min
                    and c_max < np.finfo(np.float16).max
                ):
                    df[col] = df[col].astype(np.float16)
                elif (
                    c_min > np.finfo(np.float32).min
                    and c_max < np.finfo(np.float32).max
                ):
                    df[col] = df[col].astype(np.float32)
                else:
                    df[col] = df[col].astype(np.float64)
    end_mem = df.memory_usage().sum() / 1024 ** 2
    if verbose:
        print(
            "Mem. usage decreased to {:.2f} Mb ({:.1f}% reduction)".format(
                end_mem, 100 * (start_mem - end_mem) / start_mem
            )
        )
    return df

