# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Keyboard shortcuts category."""

from __future__ import annotations

from typing import Any, Dict

from setting_sync.categories.base import Category, SyncContext
from setting_sync.constants import CATEGORY_LABELS, CATEGORY_SHORTCUTS
from setting_sync.params import diff_preference_xml


class ShortcutsCategory(Category):
    id = CATEGORY_SHORTCUTS
    label = CATEGORY_LABELS[CATEGORY_SHORTCUTS]
    group_path = "BaseApp/Preferences/Shortcut"

    def collect(self, context: SyncContext) -> Any:
        return {"kind": "xml", "xml": context.params.export_group(self.group_path), "files": {}}

    def apply(self, context: SyncContext, payload: Any) -> None:
        context.params.insert_group(self.group_path, payload.get("xml", ""))
        context.params.save()

    def preview(self, local_payload: Any, remote_payload: Any) -> Dict[str, Any]:
        diff = diff_preference_xml(local_payload.get("xml", ""), remote_payload.get("xml", ""))
        details = [f"shortcut {key}" for key in diff["added"] + diff["changed"]]
        return {
            "category": self.id,
            "label": self.label,
            "changed": bool(details),
            "details": details,
        }
