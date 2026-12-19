# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Category registry."""

from __future__ import annotations

from typing import Dict, List

from setting_sync.categories.addons import AddonsCategory
from setting_sync.categories.base import Category
from setting_sync.categories.macros import MacrosCategory
from setting_sync.categories.materials import MaterialsCategory
from setting_sync.categories.preference_packs import PreferencePacksCategory
from setting_sync.categories.preferences import PreferencesCategory
from setting_sync.categories.shortcuts import ShortcutsCategory
from setting_sync.categories.themes import ThemesCategory
from setting_sync.categories.toolbars import ToolbarsCategory
from setting_sync.constants import CATEGORY_ORDER

_CATEGORIES: Dict[str, Category] = {
    category.id: category
    for category in (
        PreferencesCategory(),
        ThemesCategory(),
        ShortcutsCategory(),
        ToolbarsCategory(),
        MacrosCategory(),
        PreferencePacksCategory(),
        MaterialsCategory(),
        AddonsCategory(),
    )
}


def all_categories() -> List[Category]:
    return [_CATEGORIES[key] for key in CATEGORY_ORDER]


def get_category(category_id: str) -> Category:
    return _CATEGORIES[category_id]
