# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Shared fixtures for headless SettingSync tests."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from setting_sync.backends.folder import FolderSyncBackend
from setting_sync.categories.base import SyncContext
from setting_sync.engine import SyncEngine
from setting_sync.local_config import LocalConfig
from setting_sync.params import XmlParameterStore
from setting_sync.paths import StaticPathProvider


SAMPLE_PREFS = """<?xml version="1.0" encoding="UTF-8" standalone="no" ?>
<FCParameters>
  <FCParamGroup Name="Root">
    <FCParamGroup Name="BaseApp">
      <FCParamGroup Name="Preferences">
        <FCParamGroup Name="General">
          <FCBool Name="ShowSplasher" Value="1"/>
          <FCText Name="Language">English</FCText>
          <FCText Name="FileOpenSavePath">/Users/steven/Documents</FCText>
        </FCParamGroup>
        <FCParamGroup Name="MainWindow">
          <FCText Name="MainWindowState">deadbeef</FCText>
          <FCInt Name="Width" Value="1440"/>
          <FCText Name="Theme">Classic</FCText>
          <FCText Name="StyleSheet">custom.qss</FCText>
        </FCParamGroup>
        <FCParamGroup Name="RecentFiles">
          <FCText Name="MRU0">/home/steven/part.FCStd</FCText>
        </FCParamGroup>
        <FCParamGroup Name="Macro">
          <FCText Name="MacroPath">/home/steven/.FreeCAD/Macro</FCText>
        </FCParamGroup>
        <FCParamGroup Name="Shortcut">
          <FCText Name="Std_New">Ctrl+N</FCText>
        </FCParamGroup>
        <FCParamGroup Name="Mod">
          <FCParamGroup Name="SettingSync">
            <FCText Name="SyncFolder">/Users/steven/Library/Cloud</FCText>
          </FCParamGroup>
          <FCParamGroup Name="AddonCache">
            <FCText Name="Index">cached</FCText>
          </FCParamGroup>
        </FCParamGroup>
        <FCParamGroup Name="View">
          <FCInt Name="AntiAliasing" Value="2"/>
          <FCText Name="LinuxPath">/home/steven/.config/FreeCAD</FCText>
          <FCText Name="WindowsPath">C:\\Users\\steven\\AppData</FCText>
        </FCParamGroup>
      </FCParamGroup>
      <FCParamGroup Name="Workbench">
        <FCParamGroup Name="PartWorkbench">
          <FCParamGroup Name="Toolbar">
            <FCText Name="Custom">Part_Box</FCText>
          </FCParamGroup>
        </FCParamGroup>
      </FCParamGroup>
      <FCParamGroup Name="Macro">
        <FCParamGroup Name="Macros">
          <FCText Name="Demo">Demo.FCMacro</FCText>
        </FCParamGroup>
      </FCParamGroup>
    </FCParamGroup>
  </FCParamGroup>
</FCParameters>
"""


def write_sample_tree(base: Path, version=("1", "0", "0", "0")) -> dict:
    config_dir = base / "config"
    app_data = base / "appdata"
    macro_dir = base / "macros"
    config_dir.mkdir(parents=True)
    app_data.mkdir(parents=True)
    macro_dir.mkdir(parents=True)
    (app_data / "Mod").mkdir()
    (app_data / "Material").mkdir()
    (app_data / "SavedPreferencePacks").mkdir()
    (app_data / "SavedPreferencePacks" / "Backups").mkdir()
    (app_data / "Gui" / "Stylesheets").mkdir(parents=True)
    xml_path = config_dir / "user_params.xml"
    xml_path.write_text(SAMPLE_PREFS, encoding="utf-8")
    (macro_dir / "Demo.FCMacro").write_text("print('demo')\n", encoding="utf-8")
    (app_data / "Material" / "Steel.FCMat").write_text("Name: Steel\n", encoding="utf-8")
    (app_data / "SavedPreferencePacks" / "MyPack.cfg").write_text("pack\n", encoding="utf-8")
    (app_data / "SavedPreferencePacks" / "Backups" / "old.cfg").write_text("backup\n", encoding="utf-8")
    (app_data / "Gui" / "Stylesheets" / "custom.qss").write_text("QWidget { color: black; }\n", encoding="utf-8")
    (config_dir / "system.cfg").write_text("system\n", encoding="utf-8")
    return {
        "config_dir": str(config_dir),
        "app_data": str(app_data),
        "macro_dir": str(macro_dir),
        "xml_path": str(xml_path),
        "version": version,
    }


def make_context(tree: dict, machine_id: str = "machine-a", label: str = "MacBook") -> SyncContext:
    paths = StaticPathProvider(
        tree["config_dir"],
        tree["app_data"],
        tree["macro_dir"],
        version=tree["version"],
    )
    params = XmlParameterStore(tree["xml_path"])
    config = LocalConfig(params)
    # Force a stable machine id for tests.
    params.set_string("BaseApp/Preferences/Mod/SettingSync", "MachineId", machine_id)
    config.machine_label = label
    config.save()
    return SyncContext(paths, params, config)


@pytest.fixture
def machine_a(tmp_path):
    tree = write_sample_tree(tmp_path / "a")
    return tree, make_context(tree, "machine-a", "Studio Mac")


@pytest.fixture
def two_machines(tmp_path):
    tree_a = write_sample_tree(tmp_path / "a", version=("1", "0", "2", "0"))
    tree_b = write_sample_tree(tmp_path / "b", version=("1", "1", "0", "0"))
    ctx_a = make_context(tree_a, "machine-a", "Studio Mac")
    ctx_b = make_context(tree_b, "machine-b", "Travel Mac")
    sync_root = tmp_path / "sync"
    sync_root.mkdir()
    backend = FolderSyncBackend(str(sync_root))
    return {
        "a": (tree_a, ctx_a, SyncEngine(ctx_a, backend)),
        "b": (tree_b, ctx_b, SyncEngine(ctx_b, backend)),
        "backend": backend,
        "sync_root": str(sync_root),
    }
