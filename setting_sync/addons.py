# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Installed add-on list parsing and missing-addon diffs."""

from __future__ import annotations

import json
import os
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional


def mod_dir(app_data_dir: str) -> str:
    return os.path.join(app_data_dir, "Mod")


def parse_installed_addons(app_data_dir: str) -> List[Dict[str, str]]:
    """Read Mod/manifest.json, then fill gaps by scanning Mod/*/package.xml."""
    root = mod_dir(app_data_dir)
    records: Dict[str, Dict[str, str]] = {}
    manifest_path = os.path.join(root, "manifest.json")
    if os.path.isfile(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as fh:
                manifest = json.load(fh)
        except (OSError, json.JSONDecodeError):
            manifest = {}
        if isinstance(manifest, dict):
            for addon_id, info in manifest.items():
                if not isinstance(info, dict):
                    continue
                records[addon_id] = _normalize_record(addon_id, info, root)
    if os.path.isdir(root):
        for name in sorted(os.listdir(root)):
            addon_dir = os.path.join(root, name)
            if not os.path.isdir(addon_dir):
                continue
            package_xml = os.path.join(addon_dir, "package.xml")
            scanned = _from_package_xml(name, package_xml) if os.path.isfile(package_xml) else None
            if name not in records:
                records[name] = scanned or {
                    "name": name,
                    "repo_url": "",
                    "branch": "",
                    "version": "",
                }
            elif scanned:
                merged = dict(scanned)
                merged.update({k: v for k, v in records[name].items() if v})
                records[name] = merged
    return [records[key] for key in sorted(records)]


def missing_addons(
    remote_list: List[Dict[str, str]], local_list: List[Dict[str, str]]
) -> List[Dict[str, str]]:
    local_names = {item.get("name", "").lower() for item in local_list}
    missing = []
    for item in remote_list:
        name = item.get("name", "")
        if name and name.lower() not in local_names:
            missing.append(item)
    return missing


def _normalize_record(addon_id: str, info: Dict[str, Any], mod_root: str) -> Dict[str, str]:
    package_xml = os.path.join(mod_root, addon_id, "package.xml")
    scanned = _from_package_xml(addon_id, package_xml) if os.path.isfile(package_xml) else {}
    return {
        "name": str(info.get("name") or scanned.get("name") or addon_id),
        "repo_url": str(
            info.get("repo_url")
            or info.get("url")
            or scanned.get("repo_url")
            or ""
        ),
        "branch": str(
            info.get("branch")
            or info.get("branch_display_name")
            or scanned.get("branch")
            or ""
        ),
        "version": str(info.get("version") or scanned.get("version") or ""),
    }


def _from_package_xml(addon_id: str, package_xml: str) -> Dict[str, str]:
    try:
        tree = ET.parse(package_xml)
        root = tree.getroot()
    except (ET.ParseError, OSError):
        return {"name": addon_id, "repo_url": "", "branch": "", "version": ""}
    ns = ""
    if root.tag.startswith("{"):
        ns = root.tag.split("}")[0] + "}"

    def find_text(tag: str) -> str:
        node = root.find(f"{ns}{tag}")
        return (node.text or "").strip() if node is not None and node.text else ""

    repo_url = ""
    branch = ""
    for url in root.findall(f"{ns}url"):
        if url.get("type") == "repository":
            repo_url = (url.text or "").strip()
            branch = url.get("branch") or ""
            break
    return {
        "name": find_text("name") or addon_id,
        "repo_url": repo_url,
        "branch": branch,
        "version": find_text("version"),
    }


def open_addon_manager() -> bool:
    """Ask FreeCAD to open the Addon Manager. Never copies Mod/ folders."""
    try:
        import FreeCADGui  # type: ignore

        runner = getattr(FreeCADGui, "runCommand", None)
        if callable(runner):
            runner("Std_AddonMgr")
            return True
    except Exception:
        return False
    return False
