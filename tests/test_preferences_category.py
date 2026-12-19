# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Preferences category collection, filtering, and live XML apply."""

import os

from setting_sync.categories.preferences import PreferencesCategory
from setting_sync.constants import CATEGORY_PREFERENCES


def test_collect_strips_risky_keys_and_excludes_settingsync(machine_a):
    _tree, context = machine_a
    payload = PreferencesCategory().collect(context)
    xml_text = payload["xml"]
    assert "ShowSplasher" in xml_text
    assert "AntiAliasing" in xml_text
    assert "RecentFiles" not in xml_text
    assert "MainWindowState" not in xml_text
    assert "MacroPath" not in xml_text
    assert "Language" not in xml_text
    assert "SettingSync" not in xml_text
    assert "/Users/steven/Documents" not in xml_text
    assert payload["stripped"]


def test_system_cfg_is_not_collected(machine_a):
    tree, context = machine_a
    payload = PreferencesCategory().collect(context)
    assert "system.cfg" not in payload["xml"]
    assert os.path.isfile(os.path.join(tree["config_dir"], "system.cfg"))


def test_apply_uses_parameter_store_not_user_cfg(machine_a):
    tree, context = machine_a
    category = PreferencesCategory()
    remote = category.collect(context)
    remote["xml"] = remote["xml"].replace(
        'Name="AntiAliasing" Value="2"',
        'Name="AntiAliasing" Value="4"',
    )
    category.apply(context, remote)
    exported = context.params.export_group("BaseApp/Preferences/View")
    assert 'Value="4"' in exported
    # The live store persists through its own XML file in tests; user.cfg is never created.
    assert not os.path.isfile(os.path.join(tree["config_dir"], "user.cfg"))
    assert CATEGORY_PREFERENCES == category.id
