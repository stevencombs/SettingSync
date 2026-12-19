# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""FreeCAD GUI commands for the SettingSync workbench."""

from __future__ import annotations

import os

COMMAND_OPEN = "SettingSync_Open"
COMMAND_IDS = [COMMAND_OPEN]


def _icon_path() -> str:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "Resources", "icons", "SettingSync.svg")


class OpenSettingSyncCommand:
    def GetResources(self):
        return {
            "Pixmap": _icon_path(),
            "MenuText": "Open SettingSync",
            "ToolTip": "Push or pull selected FreeCAD settings through a synced folder",
        }

    def IsActive(self):
        return True

    def Activated(self):
        from setting_sync.ui.dialog import show_dialog

        show_dialog()


def register_commands() -> None:
    import FreeCADGui  # type: ignore

    FreeCADGui.addCommand(COMMAND_OPEN, OpenSettingSyncCommand())
