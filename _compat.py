"""
Backward compatibility for module paths changed in the 2026 reorganisation.

Old import paths (e.g. ``glass.fireapi.ctb``) keep working: they resolve to
the new module (``glass.fire.api.ctb``) and emit a ``DeprecationWarning``.
The finder is placed first in ``sys.meta_path`` so that submodules of a moved
package are not loaded twice; it only answers for the names listed in
``ALIASES``.

See ``docs/ARCHITECTURE.md`` for the full old -> new table.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence


import importlib
import importlib.abc
import importlib.util
import sys
import warnings
from types import ModuleType

ALIASES: dict[str, str] = {
    'glass.email': 'glass.pys.email',
    'glass.gobj': 'glass.gp.gobj',
    'glass.pntint': 'glass.gp.ovl.pntint',
    'glass.pys.Xml': 'glass.pys.xmltree',
    'glass.amc.norm': 'glass.stats.norm',
    'glass.amc': 'glass.stats',
    'glass.lyr.fld': 'glass.tbl.lyr',
    'glass.rst.lulc.sep': 'glass.cls.rst.sep',
    'glass.fireapi': 'glass.fire.api',
    'glass.firecons': 'glass.fire.cons',
    'glass.photocls': 'glass.fire.photocls',
    'glass.ete.floc': 'glass.fire.floc',
    'glass.ind.gql.pop': 'glass.ind.pop.sql',
    'glass.ind.thrd.pop': 'glass.ind.pop.thrd',
    'glass.ind.esri.pop': 'glass.esri.ind.pop',
    'glass.web.scrap': 'glass.pys.scrap',
    'glass.it.pht': 'glass.it.img',
    # removed parent packages
    'glass.ind.gql': 'glass.ind.pop',
    'glass.ind.thrd': 'glass.ind.pop',
    'glass.ind.esri': 'glass.esri.ind',
    'glass.web': 'glass.pys',
    'glass.lyr': 'glass.tbl',
    'glass.rst.lulc': 'glass.cls.rst',
}


def resolve(fullname: str) -> str | None:
    """
    Translate an old module path into the new one.

    Parameters
    ----------
    fullname : str
        Fully qualified module name, e.g. ``'glass.fireapi.ctb'``.

    Returns
    -------
    str or None
        New module name, or ``None`` if ``fullname`` was not moved.
    """
    for old in sorted(ALIASES, key=len, reverse=True):
        if fullname == old or fullname.startswith(old + '.'):
            return ALIASES[old] + fullname[len(old):]
    return None


class _AliasLoader(importlib.abc.Loader):
    """Loader that returns the already imported new module."""

    def __init__(self, new_name: str) -> None:
        """
        Loader that returns the module at its new path.

        Parameters
        ----------
        new_name : str
            New dotted module path.
        """
        self.new_name = new_name

    def create_module(self, spec: importlib.machinery.ModuleSpec) -> ModuleType:
        """
        Import and return the module at its new path.

        Parameters
        ----------
        spec : importlib.machinery.ModuleSpec
            Spec of the old module path.

        Returns
        -------
        types.ModuleType
            The new module.
        """
        return importlib.import_module(self.new_name)

    def exec_module(self, module: ModuleType) -> None:
        """
        Do nothing: the module was already executed when imported at its new path.

        Parameters
        ----------
        module : types.ModuleType
            Module.
        """
        return None


class _AliasFinder(importlib.abc.MetaPathFinder):
    """Meta path finder that maps old glass module paths to new ones."""

    def find_spec(self, fullname: str, path: Sequence[str] | None = None, target: ModuleType | None = None) -> importlib.machinery.ModuleSpec | None:
        """
        Return a spec for an old module path, emitting a ``DeprecationWarning``.

        Parameters
        ----------
        fullname : str
            Dotted module path being imported.
        path : sequence of str, optional
            Parent package path (unused).
        target : types.ModuleType, optional
            Module being reloaded (unused).

        Returns
        -------
        importlib.machinery.ModuleSpec or None
            Spec, or None if ``fullname`` is not an old path.
        """
        new_name = resolve(fullname)
        if new_name is None:
            return None
        warnings.warn(
            f"'{fullname}' moved to '{new_name}'; update your imports.",
            DeprecationWarning, stacklevel=3
        )
        return importlib.util.spec_from_loader(fullname, _AliasLoader(new_name))


def install() -> None:
    """Register the alias finder once (called from ``glass/__init__.py``)."""
    if not any(isinstance(f, _AliasFinder) for f in sys.meta_path):
        sys.meta_path.insert(0, _AliasFinder())
