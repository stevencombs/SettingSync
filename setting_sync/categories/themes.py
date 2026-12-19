# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Themes and stylesheets category."""

from __future__ import annotations

import os
from typing import Any, Dict

from setting_sync.categories.base import Category, SyncContext, list_file_changes
from setting_sync.categories.files import apply_directory, collect_directory
from setting_sync.constants import CATEGORY_LABELS, CATEGORY_THEMES
from setting_sync.params import diff_preference_xml
from setting_sync.xmlutil import serialize_xml, parse_xml, root_group
import xml.etree.ElementTree as ET


THEME_GROUPS = (
    "BaseApp/Preferences/Themes/UserParameters",
    "BaseApp/Preferences/Themes/UserTokens",
)


class ThemesCategory(Category):
    id = CATEGORY_THEMES
    label = CATEGORY_LABELS[CATEGORY_THEMES]

    def collect(self, context: SyncContext) -> Any:
        chunks = []
        for group in THEME_GROUPS:
            chunks.append(f"<!-- {group} -->\n" + context.params.export_group(group))
        main = context.params.export_group("BaseApp/Preferences/MainWindow")
        theme = context.params.get_string("BaseApp/Preferences/MainWindow", "Theme", "")
        stylesheet = context.params.get_string("BaseApp/Preferences/MainWindow", "StyleSheet", "")
        xml_text = _theme_xml(theme, stylesheet, chunks)
        files = {}
        qss_dir = os.path.join(context.paths.user_app_data_dir(), "Gui", "Stylesheets")
        files.update(
            {
                f"Gui/Stylesheets/{name}": data
                for name, data in collect_directory(qss_dir).items()
            }
        )
        if stylesheet and not os.path.isabs(stylesheet):
            candidate = os.path.join(qss_dir, stylesheet)
            if os.path.isfile(candidate) and f"Gui/Stylesheets/{stylesheet}" not in files:
                with open(candidate, "rb") as fh:
                    files[f"Gui/Stylesheets/{stylesheet}"] = fh.read()
        elif stylesheet and os.path.isabs(stylesheet):
            app_data = os.path.abspath(context.paths.user_app_data_dir())
            abs_sheet = os.path.abspath(stylesheet)
            if abs_sheet.startswith(app_data + os.sep) and os.path.isfile(abs_sheet):
                relative = os.path.relpath(abs_sheet, app_data).replace("\\", "/")
                with open(abs_sheet, "rb") as fh:
                    files[relative] = fh.read()
        return {
            "kind": "xml",
            "xml": xml_text,
            "files": files,
            "theme": theme,
            "stylesheet": stylesheet,
            "mainwindow_export": main,
        }

    def apply(self, context: SyncContext, payload: Any) -> None:
        theme = payload.get("theme", "")
        stylesheet = payload.get("stylesheet", "")
        xml_text = payload.get("xml", "")
        if xml_text:
            _apply_theme_groups(context, xml_text)
        if theme:
            context.params.set_string("BaseApp/Preferences/MainWindow", "Theme", theme)
        if stylesheet:
            # Keep only the basename if a machine-specific absolute path arrived.
            value = os.path.basename(stylesheet) if os.path.isabs(stylesheet) else stylesheet
            context.params.set_string("BaseApp/Preferences/MainWindow", "StyleSheet", value)
        files = payload.get("files", {})
        app_data = context.paths.user_app_data_dir()
        relative_files = {}
        for name, data in files.items():
            relative_files[name] = data
        # Files are stored relative to user app data.
        apply_directory(app_data, relative_files)
        context.params.save()

    def preview(self, local_payload: Any, remote_payload: Any) -> Dict[str, Any]:
        details = []
        if local_payload.get("theme") != remote_payload.get("theme"):
            details.append(
                f"theme {local_payload.get('theme')!r} -> {remote_payload.get('theme')!r}"
            )
        if local_payload.get("stylesheet") != remote_payload.get("stylesheet"):
            details.append(
                f"stylesheet {local_payload.get('stylesheet')!r} -> {remote_payload.get('stylesheet')!r}"
            )
        details.extend(
            list_file_changes(local_payload.get("files", {}), remote_payload.get("files", {}))
        )
        xml_diff = diff_preference_xml(local_payload.get("xml", ""), remote_payload.get("xml", ""))
        for key in xml_diff["added"] + xml_diff["changed"]:
            details.append(f"theme parameter {key}")
        return {
            "category": self.id,
            "label": self.label,
            "changed": bool(details),
            "details": details,
        }


def _theme_xml(theme: str, stylesheet: str, chunks) -> str:
    root = ET.Element("FCParameters")
    group = ET.SubElement(root, "FCParamGroup", {"Name": "Root"})
    if theme:
        node = ET.SubElement(group, "FCText", {"Name": "Theme"})
        node.text = theme
    if stylesheet:
        node = ET.SubElement(group, "FCText", {"Name": "StyleSheet"})
        node.text = os.path.basename(stylesheet) if os.path.isabs(stylesheet) else stylesheet
    return serialize_xml(root) + "\n".join(chunks)


def _apply_theme_groups(context: SyncContext, xml_text: str) -> None:
    # Combined payload stores Theme/StyleSheet in the first document; group
    # exports follow as concatenated XML documents. Apply each document.
    parts = xml_text.split("<!-- ")
    first = parts[0].strip()
    if first:
        try:
            root = parse_xml(first)
            group = root_group(root)
            for child in group:
                name = child.get("Name")
                if name in {"Theme", "StyleSheet"} and child.text:
                    context.params.set_string(
                        "BaseApp/Preferences/MainWindow", name, child.text
                    )
        except ET.ParseError:
            pass
    for part in parts[1:]:
        if "-->" not in part:
            continue
        header, body = part.split("-->", 1)
        group_path = header.strip()
        body = body.strip()
        if group_path in THEME_GROUPS and body:
            context.params.insert_group(group_path, body)
