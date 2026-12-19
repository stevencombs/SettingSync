# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Dry-run preview diff generation."""

from setting_sync.constants import (
    CATEGORY_MACROS,
    CATEGORY_MATERIALS,
    CATEGORY_PREFERENCES,
)


def test_preview_lists_preference_keys_files_and_categories(two_machines):
    tree_a, ctx_a, engine_a = two_machines["a"]
    tree_b, ctx_b, engine_b = two_machines["b"]

    ctx_a.params.set_string("BaseApp/Preferences/View", "Background", "from-a")
    ctx_a.params.save()
    with open(tree_a["macro_dir"] + "/FromA.FCMacro", "w", encoding="utf-8") as fh:
        fh.write("print('from a')\n")
    with open(tree_a["app_data"] + "/Material/Copper.FCMat", "w", encoding="utf-8") as fh:
        fh.write("Name: Copper\n")

    engine_a.push([CATEGORY_PREFERENCES, CATEGORY_MACROS, CATEGORY_MATERIALS])
    preview = engine_b.preview_pull([CATEGORY_PREFERENCES, CATEGORY_MACROS, CATEGORY_MATERIALS])
    assert preview["empty_remote"] is False
    labels = {item["category"] for item in preview["categories"]}
    assert labels == {CATEGORY_PREFERENCES, CATEGORY_MACROS, CATEGORY_MATERIALS}

    details = []
    for item in preview["categories"]:
        details.extend(item.get("details") or [])
    joined = "\n".join(details)
    assert "Background" in joined or "preference" in joined
    assert "FromA.FCMacro" in joined
    assert "Copper.FCMat" in joined
