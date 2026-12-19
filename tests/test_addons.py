# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Add-on list parsing and missing-addon diffs."""

import json
import os

from setting_sync.addons import missing_addons, parse_installed_addons
from setting_sync.constants import CATEGORY_ADDONS


PACKAGE_XML = """<?xml version="1.0" encoding="UTF-8" standalone="no" ?>
<package format="1" xmlns="https://wiki.freecad.org/Package_Metadata">
  <name>Curves</name>
  <version>0.6.0</version>
  <url type="repository" branch="master">https://github.com/example/Curves</url>
</package>
"""


def test_parse_manifest_and_package_xml_fallback(tmp_path):
    app_data = tmp_path / "app"
    mod = app_data / "Mod"
    curves = mod / "Curves"
    sheet = mod / "SheetMetal"
    curves.mkdir(parents=True)
    sheet.mkdir(parents=True)
    (curves / "package.xml").write_text(PACKAGE_XML, encoding="utf-8")
    (mod / "manifest.json").write_text(
        json.dumps(
            {
                "Curves": {
                    "addon_id": "Curves",
                    "branch_display_name": "master",
                    "freecad_version": ["1", "0", "0"],
                }
            }
        ),
        encoding="utf-8",
    )
    (sheet / "package.xml").write_text(
        PACKAGE_XML.replace("Curves", "SheetMetal").replace("0.6.0", "0.4.0"),
        encoding="utf-8",
    )

    packages = parse_installed_addons(str(app_data))
    names = {item["name"] for item in packages}
    assert "Curves" in names
    assert "SheetMetal" in names
    curves_rec = next(item for item in packages if item["name"] == "Curves")
    assert curves_rec["repo_url"] == "https://github.com/example/Curves"
    assert curves_rec["branch"] == "master"
    sheet_rec = next(item for item in packages if item["name"] == "SheetMetal")
    assert sheet_rec["version"] == "0.4.0"


def test_missing_addon_diff():
    remote = [
        {"name": "Curves", "repo_url": "https://github.com/example/Curves", "branch": "master", "version": "0.6.0"},
        {"name": "A2plus", "repo_url": "https://github.com/example/A2plus", "branch": "main", "version": "0.4.0"},
    ]
    local = [
        {"name": "Curves", "repo_url": "https://github.com/example/Curves", "branch": "master", "version": "0.6.0"},
    ]
    missing = missing_addons(remote, local)
    assert [item["name"] for item in missing] == ["A2plus"]


def test_pull_preview_reports_missing_addons(two_machines):
    tree_a, _ctx_a, engine_a = two_machines["a"]
    tree_b, _ctx_b, engine_b = two_machines["b"]
    curves = os.path.join(tree_a["app_data"], "Mod", "Curves")
    os.makedirs(curves)
    with open(os.path.join(curves, "package.xml"), "w", encoding="utf-8") as fh:
        fh.write(PACKAGE_XML)
    engine_a.push([CATEGORY_ADDONS])
    preview = engine_b.preview_pull([CATEGORY_ADDONS])
    missing_names = [item["name"] for item in preview["missing_addons"]]
    assert "Curves" in missing_names
