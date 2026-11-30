"""
Start QGIS Sessions
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from qgis.core import QgsApplication



def get_qgis_app() -> QgsApplication | None:
    """
    Start a headless QGIS application (prefix ``/usr/bin/qgis``).

    Returns
    -------
    qgis.core.QgsApplication or None
        Initialised application, or None if the QGIS Python bindings are not
        available.
    """

    QGIS_PATH = '/usr/bin/qgis'

    try:
        from qgis.core import QgsApplication
    except ImportError:
        return None
    
    QgsApplication.setPrefixPath(QGIS_PATH)

    QGIS_APP = QgsApplication([], False)

    QGIS_APP.initQgis()
    
    return QGIS_APP

