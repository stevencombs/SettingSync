# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""User Material library category."""

from __future__ import annotations

import os
from typing import Any, Dict

from setting_sync.categories.base import Category, SyncContext, list_file_changes
from setting_sync.categories.files import apply_directory, collect_directory
from setting_sync.constants import CATEGORY_LABELS, CATEGORY_MATERIALS


class MaterialsCategory(Category):
    id = CATEGORY_MATERIALS
    label = CATEGORY_LABELS[CATEGORY_MATERIALS]

    def _root(self, context: SyncContext) -> str:
        return os.path.join(context.paths.user_app_data_dir(), "Material")

    def collect(self, context: SyncContext) -> Any:
        return {"kind": "files", "files": collect_directory(self._root(context))}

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
