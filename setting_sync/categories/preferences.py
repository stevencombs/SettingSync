# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Preferences category: filtered BaseApp/Preferences groups."""

from __future__ import annotations

from typing import Any, Dict

from setting_sync.categories.base import Category, SyncContext
from setting_sync.constants import CATEGORY_PREFERENCES, CATEGORY_LABELS
from setting_sync.filters import filter_preferences_xml, preference_keys
from setting_sync.params import diff_preference_xml


class PreferencesCategory(Category):
    id = CATEGORY_PREFERENCES
    label = CATEGORY_LABELS[CATEGORY_PREFERENCES]
    group_path = "BaseApp/Preferences"

    def collect(self, context: SyncContext) -> Any:
        xml_text = context.params.export_group(self.group_path)
        filtered, stripped = filter_preferences_xml(xml_text)
        return {"kind": "xml", "xml": filtered, "files": {}, "stripped": stripped}

    def apply(self, context: SyncContext, payload: Any) -> None:
        xml_text = payload.get("xml", "") if isinstance(payload, dict) else str(payload)
        filtered, _stripped = filter_preferences_xml(xml_text)
        context.params.insert_group(self.group_path, filtered)
        context.params.save()

    def preview(self, local_payload: Any, remote_payload: Any) -> Dict[str, Any]:
        local_xml = local_payload.get("xml", "") if isinstance(local_payload, dict) else ""
        remote_xml = remote_payload.get("xml", "") if isinstance(remote_payload, dict) else ""
        diff = diff_preference_xml(local_xml, remote_xml)
        details = []
        for key in diff["added"]:
            details.append(f"add preference {key}")
        for key in diff["changed"]:
            details.append(f"change preference {key}")
        return {
            "category": self.id,
            "label": self.label,
            "changed": bool(details),
            "details": details,
            "keys": preference_keys(remote_xml),
            "stripped": remote_payload.get("stripped", []) if isinstance(remote_payload, dict) else [],
        }
