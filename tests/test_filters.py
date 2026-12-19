# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Risky-key and absolute-path filtering tests."""

from setting_sync.filters import filter_preferences_xml, looks_like_absolute_path
from tests.conftest import SAMPLE_PREFS


def test_absolute_path_heuristic():
    assert looks_like_absolute_path("/Users/steven/Documents")
    assert looks_like_absolute_path("/home/steven/.FreeCAD")
    assert looks_like_absolute_path(r"C:\Users\steven\AppData")
    assert looks_like_absolute_path(r"\\server\share\file")
    assert not looks_like_absolute_path("Classic")
    assert not looks_like_absolute_path("2")


def test_filter_strips_risky_keys_and_groups():
    filtered, stripped = filter_preferences_xml(SAMPLE_PREFS)
    assert "RecentFiles" not in filtered
    assert "MainWindowState" not in filtered
    assert "MacroPath" not in filtered
    assert "Language" not in filtered
    assert "SettingSync" not in filtered
    assert "/Users/steven/Documents" not in filtered
    assert "/home/steven/.config/FreeCAD" not in filtered
    assert r"C:\Users\steven\AppData" not in filtered
    assert "ShowSplasher" in filtered
    assert "AntiAliasing" in filtered
    assert any("RecentFiles" in item for item in stripped)
    assert any("SettingSync" in item for item in stripped)
    # Shortcuts and themes are owned by other categories.
    assert "Std_New" not in filtered
    # Sample prefs nest Theme under MainWindow; Theme itself is not a risky key.
    assert "Classic" in filtered


def test_system_cfg_is_never_part_of_preference_payload():
    filtered, _stripped = filter_preferences_xml(SAMPLE_PREFS)
    assert "system.cfg" not in filtered
