# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Safety filters for preference payloads."""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from typing import Iterable, List, Optional, Set, Tuple

from setting_sync.xmlutil import (
    child_groups,
    clone_element,
    find_group,
    local_name,
    parse_xml,
    serialize_xml,
)

RISKY_GROUP_NAMES = {
    "RecentFiles",
    "SettingSync",
}

RISKY_KEY_NAMES = {
    "RecentFiles",
    "MainWindowState",
    "MainWindowGeometry",
    "MainWindowPosition",
    "Geometry",
    "Position",
    "WindowState",
    "MacroPath",
    "Language",
    "UserLanguage",
}

WINDOW_GEOMETRY_KEYS = {
    "MainWindowState",
    "MainWindowGeometry",
    "MainWindowPosition",
    "Geometry",
    "Position",
    "WindowState",
    "Width",
    "Height",
    "X",
    "Y",
    "Maximized",
    "Minimized",
    "FullScreen",
}

KNOWN_PATH_KEYS = {
    "MacroPath",
    "FileOpenSavePath",
    "BackupPolicy",
    "LastModule",
    "SavePath",
    "OpenPath",
    "WorkPath",
    "MaterialPath",
    "LibraryPath",
    "UserAppData",
    "UserHomePath",
    "PythonPath",
    "AdditionalModulePaths",
    "ThemeStyleParametersFile",
}

EXCLUDED_PREFERENCE_GROUPS = {
    "Shortcut",
    "Themes",
    "RecentFiles",
}

ABS_PATH_PATTERNS = (
    re.compile(r"^/Users/"),
    re.compile(r"^/home/"),
    re.compile(r"^/opt/"),
    re.compile(r"^/var/"),
    re.compile(r"^/tmp/"),
    re.compile(r"^/Applications/"),
    re.compile(r"^/Volumes/"),
    re.compile(r"^/mnt/"),
    re.compile(r"^/media/"),
    re.compile(r"^[A-Za-z]:[\\/]"),
    re.compile(r"^\\\\"),
    re.compile(r"^file://", re.IGNORECASE),
)


def looks_like_absolute_path(value: str) -> bool:
    if not value or not isinstance(value, str):
        return False
    text = value.strip()
    if not text:
        return False
    for pattern in ABS_PATH_PATTERNS:
        if pattern.search(text):
            return True
    if os.path.isabs(text) and (os.sep in text or (os.altsep and os.altsep in text)):
        # Treat rooted paths with separators as machine-specific.
        if text.startswith("/") or re.match(r"^[A-Za-z]:", text):
            return True
    return False


def is_risky_key(name: str, value: Optional[str] = None, group_path: str = "") -> bool:
    if name in RISKY_KEY_NAMES or name in WINDOW_GEOMETRY_KEYS:
        if name in {"Width", "Height", "X", "Y", "Maximized", "Minimized", "FullScreen"}:
            return "MainWindow" in group_path or group_path.endswith("MainWindow")
        return True
    if name in KNOWN_PATH_KEYS:
        return True
    if value is not None and looks_like_absolute_path(value):
        return True
    return False


def is_risky_group(name: str, group_path: str = "") -> bool:
    if name in RISKY_GROUP_NAMES:
        return True
    if name == "cache" or name.lower().endswith("cache"):
        return True
    if group_path.endswith("Preferences/Mod") and name == "SettingSync":
        return True
    if "/Mod/SettingSync" in group_path or group_path.endswith("Mod/SettingSync"):
        return True
    return False


def filter_preferences_xml(
    xml_text: str,
    extra_excluded_groups: Optional[Iterable[str]] = None,
) -> Tuple[str, List[str]]:
    """Return filtered preference XML and a list of stripped item descriptions."""
    root = parse_xml(xml_text)
    stripped: List[str] = []
    excluded = set(EXCLUDED_PREFERENCE_GROUPS)
    if extra_excluded_groups:
        excluded.update(extra_excluded_groups)
    _filter_element(root, "", stripped, excluded)
    return serialize_xml(root), stripped


def _filter_element(
    element: ET.Element,
    group_path: str,
    stripped: List[str],
    excluded_groups: Set[str],
) -> None:
    for child in list(element):
        tag = local_name(child.tag)
        name = child.get("Name", "")
        if tag == "FCParamGroup":
            child_path = f"{group_path}/{name}" if group_path else name
            if name in excluded_groups or is_risky_group(name, child_path):
                stripped.append(f"group:{child_path}")
                element.remove(child)
                continue
            _filter_element(child, child_path, stripped, excluded_groups)
            continue
        value = _element_value(child)
        if is_risky_key(name, value, group_path):
            stripped.append(f"key:{group_path}/{name}" if group_path else f"key:{name}")
            element.remove(child)


def _element_value(element: ET.Element) -> Optional[str]:
    if element.text and element.text.strip():
        return element.text
    return element.get("Value")


def strip_settingsync_group(xml_text: str) -> str:
    root = parse_xml(xml_text)
    _remove_named_groups(root, "SettingSync")
    return serialize_xml(root)


def _remove_named_groups(element: ET.Element, name: str) -> None:
    for child in list(element):
        if local_name(child.tag) == "FCParamGroup" and child.get("Name") == name:
            element.remove(child)
        else:
            _remove_named_groups(child, name)


def preference_keys(xml_text: str) -> List[str]:
    root = parse_xml(xml_text)
    keys: List[str] = []
    _collect_keys(root, "", keys)
    return keys


def _collect_keys(element: ET.Element, group_path: str, keys: List[str]) -> None:
    for child in element:
        tag = local_name(child.tag)
        name = child.get("Name", "")
        if tag == "FCParamGroup":
            child_path = f"{group_path}/{name}" if group_path else name
            _collect_keys(child, child_path, keys)
        elif name:
            keys.append(f"{group_path}/{name}" if group_path else name)


# Re-export helpers used by tests and preview.
__all__ = [
    "filter_preferences_xml",
    "looks_like_absolute_path",
    "is_risky_key",
    "preference_keys",
    "strip_settingsync_group",
    "clone_element",
    "find_group",
    "child_groups",
]
