# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Local last-synced checksums, stored outside the synced folder."""

from __future__ import annotations

import json
import os
from typing import Dict

from setting_sync.atomic import atomic_write_text, ensure_dir
from setting_sync.constants import STATE_FILE_NAME
from setting_sync.local_config import settingsync_data_dir


class SyncState:
    def __init__(self, app_data_dir: str):
        self.path = os.path.join(settingsync_data_dir(app_data_dir), STATE_FILE_NAME)
        self.data = self._load()

    def _load(self) -> Dict:
        if not os.path.isfile(self.path):
            return {"base_checksums": {}, "last_remote_machine": "", "last_sync_at": ""}
        with open(self.path, "r", encoding="utf-8") as fh:
            return json.load(fh)

    @property
    def base_checksums(self) -> Dict[str, str]:
        return dict(self.data.get("base_checksums") or {})

    def update(self, checksums: Dict[str, str], remote_machine: str = "", synced_at: str = "") -> None:
        merged = self.base_checksums
        merged.update(checksums)
        self.data["base_checksums"] = merged
        if remote_machine:
            self.data["last_remote_machine"] = remote_machine
        if synced_at:
            self.data["last_sync_at"] = synced_at
        self.save()

    def save(self) -> None:
        ensure_dir(os.path.dirname(self.path))
        atomic_write_text(self.path, json.dumps(self.data, indent=2, sort_keys=True) + "\n")
