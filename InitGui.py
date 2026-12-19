# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""GUI initialization for the SettingSync workbench.

Only the workbench class is registered at import time. Commands, dialogs,
and the optional startup notification are loaded later so FreeCAD startup
stays fast and free of network or sync work.
"""

import os

import FreeCADGui


def _addon_root():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        import FreeCAD

        return os.path.join(FreeCAD.getUserAppDataDir(), "Mod", "SettingSync")


def _icon_path():
    return os.path.join(_addon_root(), "Resources", "icons", "SettingSync.svg")


class SettingSyncWorkbench(FreeCADGui.Workbench):
    """Workbench that owns SettingSync menus and toolbars."""

    MenuText = "SettingSync"
    ToolTip = "Selectively sync FreeCAD settings through a synced folder"
    Icon = _icon_path()

    def Initialize(self):
        from setting_sync.commands import COMMAND_IDS, register_commands

        register_commands()
        self.appendToolbar("SettingSync", COMMAND_IDS)
        self.appendMenu("SettingSync", COMMAND_IDS)
        _schedule_startup_check()

    def Activated(self):
        return

    def Deactivated(self):
        return

    def GetClassName(self):
        return "Gui::PythonWorkbench"


def _schedule_startup_check():
    """Defer the optional notify-only check until after the GUI is idle."""
    try:
        from PySide import QtCore
    except ImportError:
        return

    def _run():
        try:
            from setting_sync.startup import maybe_notify_startup

            maybe_notify_startup()
        except Exception:
            # Startup notification must never interrupt FreeCAD.
            return

    QtCore.QTimer.singleShot(2000, _run)


FreeCADGui.addWorkbench(SettingSyncWorkbench())
