# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Installed add-on list category. Never copies binary Mod/ folders."""

from __future__ import annotations

from typing import Any, Dict

from setting_sync.addons import missing_addons, parse_installed_addons
from setting_sync.categories.base import Category, SyncContext
from setting_sync.constants import CATEGORY_ADDONS, CATEGORY_LABELS


class AddonsCategory(Category):
    id = CATEGORY_ADDONS
    label = CATEGORY_LABELS[CATEGORY_ADDONS]

    def collect(self, context: SyncContext) -> Any:
        packages = parse_installed_addons(context.paths.user_app_data_dir())
        return {"kind": "addons", "packages": packages}

    def apply(self, context: SyncContext, payload: Any) -> None:
        # Pull never installs add-ons by copying Mod/. The UI surfaces missing
        # packages and can open FreeCAD's Addon Manager.
        return

    def preview(self, local_payload: Any, remote_payload: Any) -> Dict[str, Any]:
        local_packages = local_payload.get("packages", []) if isinstance(local_payload, dict) else []
        remote_packages = remote_payload.get("packages", []) if isinstance(remote_payload, dict) else []
        missing = missing_addons(remote_packages, local_packages)
        details = [
            f"missing add-on {item.get('name')} ({item.get('repo_url') or 'unknown repo'})"
            for item in missing
        ]
        return {
            "category": self.id,
            "label": self.label,
            "changed": bool(missing),
            "details": details,
            "missing_addons": missing,
        }
