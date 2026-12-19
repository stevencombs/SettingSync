# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""package.xml validity against FreeCAD's manifest requirements."""

import os
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NS = {"fc": "https://wiki.freecad.org/Package_Metadata"}


def test_package_xml_required_fields():
    tree = ET.parse(ROOT / "package.xml")
    root = tree.getroot()
    assert root.tag.endswith("package")
    assert root.get("format") == "1"

    def text(tag):
        node = root.find(f"fc:{tag}", NS)
        assert node is not None, tag
        return (node.text or "").strip()

    assert text("name") == "SettingSync"
    assert text("version") == "0.1.0"
    assert text("date") == "2026-12-19"
    assert text("description")
    maintainer = root.find("fc:maintainer", NS)
    assert maintainer is not None
    assert (maintainer.text or "").strip() == "Steven Combs"
    assert maintainer.get("email") == "steven@retrocombs.com"
    license_node = root.find("fc:license", NS)
    assert license_node is not None
    assert (license_node.text or "").strip() == "MIT"
    assert text("icon") == "Resources/icons/SettingSync.svg"
    assert os.path.isfile(ROOT / "Resources" / "icons" / "SettingSync.svg")
    assert text("freecadmin") == "1.0.0"

    urls = root.findall("fc:url", NS)
    repo = next(node for node in urls if node.get("type") == "repository")
    assert repo.get("branch") == "main"
    assert (repo.text or "").strip() == "https://github.com/stevencombs/SettingSync"
    readme = next(node for node in urls if node.get("type") == "readme")
    assert "README.md" in (readme.text or "")

    workbench = root.find("fc:content/fc:workbench", NS)
    assert workbench is not None
    classname = workbench.find("fc:classname", NS)
    assert classname is not None
    assert (classname.text or "").strip() == "SettingSyncWorkbench"


def test_license_file_is_mit():
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in text
    assert "Copyright (c) 2026 Steven Combs" in text
