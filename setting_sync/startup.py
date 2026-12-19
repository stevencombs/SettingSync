# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Optional notify-only startup check. Never applies changes."""

from __future__ import annotations

import json
import os
from typing import Optional

from setting_sync.constants import LOCAL_PARAM_GROUP, MANIFEST_NAME


def maybe_notify_startup() -> Optional[str]:
    """Lightweight local manifest check. No network calls and no auto-apply."""
    try:
        import FreeCAD  # type: ignore
    except ImportError:
        return None

    group = FreeCAD.ParamGet("User parameter:" + LOCAL_PARAM_GROUP)
    if not group.GetBool("NotifyOnStartup", False):
        return None
    folder = group.GetString("SyncFolder", "")
    if not folder or not os.path.isdir(folder):
        return None
    manifest_path = os.path.join(folder, MANIFEST_NAME)
    if not os.path.isfile(manifest_path):
        return None
    try:
        with open(manifest_path, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None

    machine_id = group.GetString("MachineId", "")
    machines = manifest.get("machines") or {}
    remote_newer = False
    for remote_id, info in machines.items():
        if remote_id == machine_id:
            continue
        if info:
            remote_newer = True
            break
    if not remote_newer:
        return None
    message = (
        "SettingSync: another computer has a snapshot in the synced folder. "
        "Open the SettingSync workbench to review a dry-run preview before pulling."
    )
    try:
        FreeCAD.Console.PrintMessage(message + "\n")
    except Exception:
        pass
    return message
