# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""FreeCAD FCParameters XML helpers."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Iterable, List, Optional
from xml.dom import minidom


FC_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="no" ?>\n'


def local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[-1]
    return tag


def parse_xml(xml_text: str) -> ET.Element:
    text = xml_text.strip()
    if not text:
        return empty_parameters()
    return ET.fromstring(text)


def empty_parameters(group_name: str = "Root") -> ET.Element:
    root = ET.Element("FCParameters")
    ET.SubElement(root, "FCParamGroup", {"Name": group_name})
    return root


def serialize_xml(root: ET.Element) -> str:
    rough = ET.tostring(root, encoding="utf-8")
    parsed = minidom.parseString(rough)
    pretty = parsed.toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")
    lines = [line for line in pretty.splitlines() if line.strip()]
    if lines and lines[0].startswith("<?xml"):
        lines[0] = '<?xml version="1.0" encoding="UTF-8" standalone="no" ?>'
    return "\n".join(lines) + "\n"


def root_group(root: ET.Element) -> ET.Element:
    if local_name(root.tag) == "FCParamGroup":
        return root
    for child in root:
        if local_name(child.tag) == "FCParamGroup":
            return child
    group = ET.SubElement(root, "FCParamGroup", {"Name": "Root"})
    return group


def child_groups(element: ET.Element) -> List[ET.Element]:
    return [child for child in element if local_name(child.tag) == "FCParamGroup"]


def find_group(root: ET.Element, path: str) -> Optional[ET.Element]:
    current = root_group(root)
    parts = [part for part in path.split("/") if part]
    if parts and current.get("Name") == parts[0]:
        parts = parts[1:]
    for part in parts:
        match = None
        for child in child_groups(current):
            if child.get("Name") == part:
                match = child
                break
        if match is None:
            return None
        current = match
    return current


def ensure_group(root: ET.Element, path: str) -> ET.Element:
    current = root_group(root)
    parts = [part for part in path.split("/") if part]
    if parts and current.get("Name") == parts[0]:
        parts = parts[1:]
    for part in parts:
        match = None
        for child in child_groups(current):
            if child.get("Name") == part:
                match = child
                break
        if match is None:
            match = ET.SubElement(current, "FCParamGroup", {"Name": part})
        current = match
    return current


def clone_element(element: ET.Element) -> ET.Element:
    return parse_xml(ET.tostring(element, encoding="unicode"))


def iter_param_nodes(element: ET.Element) -> Iterable[ET.Element]:
    for child in element:
        if local_name(child.tag) != "FCParamGroup":
            yield child
