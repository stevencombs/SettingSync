# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""User macros and BaseApp/Macro command definitions."""

from __future__ import annotations

from typing import Any, Dict

from setting_sync.categories.base import Category, SyncContext, list_file_changes
from setting_sync.categories.files import apply_directory, collect_directory
from setting_sync.constants import CATEGORY_LABELS, CATEGORY_MACROS
from setting_sync.params import diff_preference_xml


class MacrosCategory(Category):
    id = CATEGORY_MACROS
    label = CATEGORY_LABELS[CATEGORY_MACROS]
    group_path = "BaseApp/Macro"

    def collect(self, context: SyncContext) -> Any:
        files = collect_directory(context.paths.user_macro_dir())
        xml_text = context.params.export_group(self.group_path)
        return {"kind": "xml", "xml": xml_text, "files": files}

    def apply(self, context: SyncContext, payload: Any) -> None:
        apply_directory(context.paths.user_macro_dir(), payload.get("files", {}))
        xml_text = payload.get("xml", "")
        if xml_text:
            context.params.insert_group(self.group_path, xml_text)
        context.params.save()

    def preview(self, local_payload: Any, remote_payload: Any) -> Dict[str, Any]:
        details = list_file_changes(local_payload.get("files", {}), remote_payload.get("files", {}))
        diff = diff_preference_xml(local_payload.get("xml", ""), remote_payload.get("xml", ""))
        details.extend(f"macro command {key}" for key in diff["added"] + diff["changed"])
        return {
            "category": self.id,
            "label": self.label,
            "changed": bool(details),
            "details": details,
        }
