# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Custom toolbar category."""

from __future__ import annotations

from typing import Any, Dict

from setting_sync.categories.base import Category, SyncContext
from setting_sync.constants import CATEGORY_LABELS, CATEGORY_TOOLBARS
from setting_sync.params import diff_preference_xml


class ToolbarsCategory(Category):
    id = CATEGORY_TOOLBARS
    label = CATEGORY_LABELS[CATEGORY_TOOLBARS]
    group_path = "BaseApp/Workbench"

    def collect(self, context: SyncContext) -> Any:
        xml_text = context.params.export_group(self.group_path)
        filtered = _toolbar_only_xml(xml_text)
        return {"kind": "xml", "xml": filtered, "files": {}}

    def apply(self, context: SyncContext, payload: Any) -> None:
        context.params.insert_group(self.group_path, payload.get("xml", ""))
        context.params.save()

    def preview(self, local_payload: Any, remote_payload: Any) -> Dict[str, Any]:
        diff = diff_preference_xml(local_payload.get("xml", ""), remote_payload.get("xml", ""))
        details = [f"toolbar {key}" for key in diff["added"] + diff["changed"]]
        return {
            "category": self.id,
            "label": self.label,
            "changed": bool(details),
            "details": details,
        }


def _toolbar_only_xml(xml_text: str) -> str:
    from setting_sync.xmlutil import local_name, parse_xml, serialize_xml

    root = parse_xml(xml_text)
    _keep_toolbars(root)
    return serialize_xml(root)


def _keep_toolbars(element) -> None:
    from setting_sync.xmlutil import local_name

    for child in list(element):
        if local_name(child.tag) != "FCParamGroup":
            continue
        name = child.get("Name", "")
        if name == "Toolbar":
            continue
        _keep_toolbars(child)
        has_toolbar = any(
            local_name(grand.tag) == "FCParamGroup" and grand.get("Name") == "Toolbar"
            for grand in child
        ) or any(local_name(grand.tag) == "FCParamGroup" for grand in child)
        if name not in {"Root", "Workbench"} and not has_toolbar and name != "Toolbar":
            # Keep workbench groups that still contain nested content.
            if not list(child):
                element.remove(child)
