# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Saved preference packs, excluding Backups/."""

from __future__ import annotations

import os
from typing import Any, Dict

from setting_sync.categories.base import Category, SyncContext, list_file_changes
from setting_sync.categories.files import apply_directory, collect_directory
from setting_sync.constants import CATEGORY_LABELS, CATEGORY_PREFERENCE_PACKS


class PreferencePacksCategory(Category):
    id = CATEGORY_PREFERENCE_PACKS
    label = CATEGORY_LABELS[CATEGORY_PREFERENCE_PACKS]

    def _root(self, context: SyncContext) -> str:
        return os.path.join(context.paths.user_app_data_dir(), "SavedPreferencePacks")

    def collect(self, context: SyncContext) -> Any:
        files = collect_directory(self._root(context), exclude_dirs={"Backups"})
        return {"kind": "files", "files": files}

    def apply(self, context: SyncContext, payload: Any) -> None:
        apply_directory(self._root(context), payload.get("files", {}))

    def preview(self, local_payload: Any, remote_payload: Any) -> Dict[str, Any]:
        details = list_file_changes(local_payload.get("files", {}), remote_payload.get("files", {}))
        return {
            "category": self.id,
            "label": self.label,
            "changed": bool(details),
            "details": details,
        }
