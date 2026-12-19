# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""SettingSync's own local settings, excluded from synced payloads."""

from __future__ import annotations

import json
import os
import uuid
from typing import Dict, Iterable, List, Optional

from setting_sync.constants import (
    CATEGORY_ORDER,
    DEFAULT_NOTIFY_ON_STARTUP,
    LOCAL_PARAM_GROUP,
)
from setting_sync.params import ParameterStore


class LocalConfig:
    """Read and write SettingSync configuration in BaseApp/Preferences/Mod/SettingSync."""

    def __init__(self, store: ParameterStore):
        self.store = store
        self._ensure_machine_id()

    def _ensure_machine_id(self) -> None:
        current = self.store.get_string(LOCAL_PARAM_GROUP, "MachineId", "")
        if not current:
            self.store.set_string(LOCAL_PARAM_GROUP, "MachineId", uuid.uuid4().hex)
            self.store.save()

    @property
    def machine_id(self) -> str:
        return self.store.get_string(LOCAL_PARAM_GROUP, "MachineId", "")

    @property
    def machine_label(self) -> str:
        label = self.store.get_string(LOCAL_PARAM_GROUP, "MachineLabel", "")
        return label or self.machine_id[:8]

    @machine_label.setter
    def machine_label(self, value: str) -> None:
        self.store.set_string(LOCAL_PARAM_GROUP, "MachineLabel", value.strip())

    @property
    def sync_folder(self) -> str:
        return self.store.get_string(LOCAL_PARAM_GROUP, "SyncFolder", "")

    @sync_folder.setter
    def sync_folder(self, value: str) -> None:
        self.store.set_string(LOCAL_PARAM_GROUP, "SyncFolder", value.strip())

    @property
    def notify_on_startup(self) -> bool:
        return self.store.get_bool(
            LOCAL_PARAM_GROUP, "NotifyOnStartup", DEFAULT_NOTIFY_ON_STARTUP
        )

    @notify_on_startup.setter
    def notify_on_startup(self, value: bool) -> None:
        self.store.set_bool(LOCAL_PARAM_GROUP, "NotifyOnStartup", bool(value))

    def selected_categories(self) -> List[str]:
        raw = self.store.get_string(LOCAL_PARAM_GROUP, "SelectedCategories", "")
        if not raw:
            return list(CATEGORY_ORDER)
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = [item.strip() for item in raw.split(",") if item.strip()]
        return [item for item in CATEGORY_ORDER if item in parsed]

    def set_selected_categories(self, categories: Iterable[str]) -> None:
        selected = [item for item in CATEGORY_ORDER if item in set(categories)]
        self.store.set_string(LOCAL_PARAM_GROUP, "SelectedCategories", json.dumps(selected))

    def save(self) -> None:
        self.store.save()

    def as_dict(self) -> Dict[str, object]:
        return {
            "machine_id": self.machine_id,
            "machine_label": self.machine_label,
            "sync_folder": self.sync_folder,
            "notify_on_startup": self.notify_on_startup,
            "selected_categories": self.selected_categories(),
        }


def settingsync_data_dir(app_data_dir: str) -> str:
    path = os.path.join(app_data_dir, "SettingSync")
    os.makedirs(path, exist_ok=True)
    return path
