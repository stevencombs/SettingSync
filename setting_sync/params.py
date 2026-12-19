# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Live FreeCAD parameter access with an offline XML implementation."""

from __future__ import annotations

import os
import tempfile
import xml.etree.ElementTree as ET
from typing import Any, Dict, Iterable, List, Optional, Protocol, Tuple

from setting_sync.atomic import atomic_write_text
from setting_sync.xmlutil import (
    ensure_group,
    find_group,
    local_name,
    parse_xml,
    root_group,
    serialize_xml,
)


class ParameterStore(Protocol):
    def export_group(self, group_path: str) -> str: ...

    def insert_group(self, group_path: str, xml_text: str) -> None: ...

    def save(self) -> None: ...

    def get_string(self, group_path: str, key: str, default: str = "") -> str: ...

    def set_string(self, group_path: str, key: str, value: str) -> None: ...

    def get_bool(self, group_path: str, key: str, default: bool = False) -> bool: ...

    def set_bool(self, group_path: str, key: str, value: bool) -> None: ...

    def list_subgroups(self, group_path: str) -> List[str]: ...


class FreeCADParameterStore:
    """Read and apply preferences through ParamGet Export/Insert.

    This store never opens or overwrites user.cfg on disk. FreeCAD owns the
    lock file (user.cfg.lock); SettingSync only talks to the live parameter
    tree and then asks FreeCAD to persist with saveParameter().
    """

    def __init__(self, freecad_module: Any = None):
        if freecad_module is None:
            import FreeCAD as freecad_module  # type: ignore
        self._fc = freecad_module

    def _group(self, group_path: str):
        path = group_path
        if not path.startswith("User parameter:"):
            path = "User parameter:" + path
        return self._fc.ParamGet(path)

    def export_group(self, group_path: str) -> str:
        handle, tmp_path = tempfile.mkstemp(prefix="settingsync-export-", suffix=".cfg")
        os.close(handle)
        try:
            self._group(group_path).Export(tmp_path)
            with open(tmp_path, "r", encoding="utf-8") as fh:
                return fh.read()
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    def insert_group(self, group_path: str, xml_text: str) -> None:
        handle, tmp_path = tempfile.mkstemp(prefix="settingsync-insert-", suffix=".cfg")
        os.close(handle)
        try:
            with open(tmp_path, "w", encoding="utf-8") as fh:
                fh.write(xml_text)
            self._group(group_path).Insert(tmp_path)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    def save(self) -> None:
        saver = getattr(self._fc, "saveParameter", None)
        if callable(saver):
            saver()

    def get_string(self, group_path: str, key: str, default: str = "") -> str:
        return self._group(group_path).GetString(key, default)

    def set_string(self, group_path: str, key: str, value: str) -> None:
        self._group(group_path).SetString(key, value)

    def get_bool(self, group_path: str, key: str, default: bool = False) -> bool:
        return bool(self._group(group_path).GetBool(key, default))

    def set_bool(self, group_path: str, key: str, value: bool) -> None:
        self._group(group_path).SetBool(key, bool(value))

    def list_subgroups(self, group_path: str) -> List[str]:
        group = self._group(group_path)
        getter = getattr(group, "GetGroups", None)
        if callable(getter):
            return list(getter())
        return []


class XmlParameterStore:
    """File-backed FCParameters tree used by unit tests."""

    def __init__(self, xml_path: str, xml_text: Optional[str] = None):
        self.xml_path = xml_path
        if xml_text is not None:
            self._root = parse_xml(xml_text)
        elif os.path.isfile(xml_path):
            with open(xml_path, "r", encoding="utf-8") as fh:
                self._root = parse_xml(fh.read())
        else:
            self._root = parse_xml(
                '<?xml version="1.0"?><FCParameters><FCParamGroup Name="Root"/></FCParameters>'
            )
        self._dirty = False

    def export_group(self, group_path: str) -> str:
        group = find_group(self._root, _strip_user_prefix(group_path))
        wrapper = ET.Element("FCParameters")
        exported = ET.SubElement(wrapper, "FCParamGroup", {"Name": "Root"})
        if group is not None:
            for child in list(group):
                exported.append(_clone(child))
        return serialize_xml(wrapper)

    def insert_group(self, group_path: str, xml_text: str) -> None:
        target = ensure_group(self._root, _strip_user_prefix(group_path))
        incoming_root = parse_xml(xml_text)
        incoming = root_group(incoming_root)
        _merge_group(target, incoming)
        self._dirty = True

    def save(self) -> None:
        directory = os.path.dirname(self.xml_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        atomic_write_text(self.xml_path, serialize_xml(self._root))
        self._dirty = False

    def get_string(self, group_path: str, key: str, default: str = "") -> str:
        node = self._find_value(group_path, key)
        if node is None:
            return default
        if node.text is not None and node.tag.endswith("FCText"):
            return node.text
        return node.get("Value", default)

    def set_string(self, group_path: str, key: str, value: str) -> None:
        group = ensure_group(self._root, _strip_user_prefix(group_path))
        node = _find_named(group, key)
        if node is None or local_name(node.tag) != "FCText":
            if node is not None:
                group.remove(node)
            node = ET.SubElement(group, "FCText", {"Name": key})
        node.text = value
        self._dirty = True

    def get_bool(self, group_path: str, key: str, default: bool = False) -> bool:
        node = self._find_value(group_path, key)
        if node is None:
            return default
        raw = node.get("Value", "0")
        return raw in {"1", "true", "True"}

    def set_bool(self, group_path: str, key: str, value: bool) -> None:
        group = ensure_group(self._root, _strip_user_prefix(group_path))
        node = _find_named(group, key)
        if node is None or local_name(node.tag) != "FCBool":
            if node is not None:
                group.remove(node)
            node = ET.SubElement(group, "FCBool", {"Name": key})
        node.set("Value", "1" if value else "0")
        self._dirty = True

    def list_subgroups(self, group_path: str) -> List[str]:
        group = find_group(self._root, _strip_user_prefix(group_path))
        if group is None:
            return []
        return [child.get("Name", "") for child in group if local_name(child.tag) == "FCParamGroup"]

    def dump(self) -> str:
        return serialize_xml(self._root)

    def _find_value(self, group_path: str, key: str) -> Optional[ET.Element]:
        group = find_group(self._root, _strip_user_prefix(group_path))
        if group is None:
            return None
        return _find_named(group, key)


def _strip_user_prefix(group_path: str) -> str:
    prefix = "User parameter:"
    if group_path.startswith(prefix):
        return group_path[len(prefix) :]
    return group_path


def _find_named(group: ET.Element, key: str) -> Optional[ET.Element]:
    for child in group:
        if child.get("Name") == key and local_name(child.tag) != "FCParamGroup":
            return child
    return None


def _clone(element: ET.Element) -> ET.Element:
    return ET.fromstring(ET.tostring(element, encoding="utf-8"))


def _merge_group(target: ET.Element, incoming: ET.Element) -> None:
    for child in incoming:
        tag = local_name(child.tag)
        name = child.get("Name", "")
        if tag == "FCParamGroup":
            dest = None
            for existing in target:
                if local_name(existing.tag) == "FCParamGroup" and existing.get("Name") == name:
                    dest = existing
                    break
            if dest is None:
                dest = ET.SubElement(target, "FCParamGroup", {"Name": name})
            _merge_group(dest, child)
            continue
        existing = _find_named(target, name)
        if existing is not None:
            target.remove(existing)
        target.append(_clone(child))


def get_parameter_store(xml_fallback_path: Optional[str] = None) -> ParameterStore:
    try:
        import FreeCAD  # type: ignore

        return FreeCADParameterStore(FreeCAD)
    except ImportError:
        if not xml_fallback_path:
            raise RuntimeError("FreeCAD is not available and no XML parameter file was supplied.")
        return XmlParameterStore(xml_fallback_path)


def diff_preference_xml(local_xml: str, remote_xml: str) -> Dict[str, List[str]]:
    local_map = _flatten_xml(local_xml)
    remote_map = _flatten_xml(remote_xml)
    added = sorted(key for key in remote_map if key not in local_map)
    removed = sorted(key for key in local_map if key not in remote_map)
    changed = sorted(
        key for key in remote_map if key in local_map and local_map[key] != remote_map[key]
    )
    return {"added": added, "removed": removed, "changed": changed}


def _flatten_xml(xml_text: str) -> Dict[str, str]:
    root = parse_xml(xml_text)
    result: Dict[str, str] = {}
    _flatten_element(root_group(root), "", result)
    return result


def _flatten_element(element: ET.Element, path: str, result: Dict[str, str]) -> None:
    for child in element:
        tag = local_name(child.tag)
        name = child.get("Name", "")
        child_path = f"{path}/{name}" if path else name
        if tag == "FCParamGroup":
            _flatten_element(child, child_path, result)
        else:
            value = child.text if child.text not in (None, "") else child.get("Value", "")
            result[child_path] = value or ""
