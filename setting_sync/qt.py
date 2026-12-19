# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""PySide import helpers with a headless fallback for unit tests."""

from __future__ import annotations

QT_AVAILABLE = False
QtCore = None
QtGui = None
QtWidgets = None

try:
    from PySide import QtCore as _QtCore
    from PySide import QtGui as _QtGui
    from PySide import QtWidgets as _QtWidgets

    QtCore = _QtCore
    QtGui = _QtGui
    QtWidgets = _QtWidgets
    QT_AVAILABLE = True
except ImportError:
    try:
        from PySide6 import QtCore as _QtCore
        from PySide6 import QtGui as _QtGui
        from PySide6 import QtWidgets as _QtWidgets

        QtCore = _QtCore
        QtGui = _QtGui
        QtWidgets = _QtWidgets
        QT_AVAILABLE = True
    except ImportError:
        try:
            from PySide2 import QtCore as _QtCore
            from PySide2 import QtGui as _QtGui
            from PySide2 import QtWidgets as _QtWidgets

            QtCore = _QtCore
            QtGui = _QtGui
            QtWidgets = _QtWidgets
            QT_AVAILABLE = True
        except ImportError:
            QT_AVAILABLE = False


class _MissingQt:
    """Placeholder used when Qt is unavailable in headless tests."""

    def __getattr__(self, name):
        raise RuntimeError(
            "Qt is not available. SettingSync UI requires FreeCAD's PySide wrappers."
        )


if not QT_AVAILABLE:
    QtCore = _MissingQt()
    QtGui = _MissingQt()
    QtWidgets = _MissingQt()
