# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Pre-pull backup creation and restore round-trip."""

import os

from setting_sync.backup import create_backup, list_backups, restore_backup
from setting_sync.constants import CATEGORY_MATERIALS, CATEGORY_PREFERENCES


def test_backup_and_restore_round_trip(machine_a):
    tree, context = machine_a
    material = os.path.join(tree["app_data"], "Material", "Steel.FCMat")
    original = open(material, encoding="utf-8").read()
    context.params.set_string("BaseApp/Preferences/View", "Background", "original")
    context.params.save()

    backup_path = create_backup(context, [CATEGORY_MATERIALS, CATEGORY_PREFERENCES])
    assert os.path.isdir(backup_path)
    backups = list_backups(tree["app_data"])
    assert backups

    with open(material, "w", encoding="utf-8") as fh:
        fh.write("Name: Changed\n")
    context.params.set_string("BaseApp/Preferences/View", "Background", "changed")
    context.params.save()

    restore_backup(context, backups[0])
    assert open(material, encoding="utf-8").read() == original
    assert context.params.get_string("BaseApp/Preferences/View", "Background") == "original"


def test_pull_creates_backup(two_machines):
    tree_b, ctx_b, engine_b = two_machines["b"]
    engine_a = two_machines["a"][2]
    engine_a.push([CATEGORY_MATERIALS])
    result = engine_b.pull([CATEGORY_MATERIALS])
    assert result["backup"]
    assert os.path.isdir(result["backup"])
    assert list_backups(tree_b["app_data"])
