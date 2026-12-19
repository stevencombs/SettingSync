# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Shared constants for SettingSync."""

ADDON_NAME = "SettingSync"
LOCAL_PARAM_GROUP = "BaseApp/Preferences/Mod/SettingSync"
USER_PARAM_PREFIX = "User parameter:"

CATEGORY_PREFERENCES = "preferences"
CATEGORY_THEMES = "themes"
CATEGORY_SHORTCUTS = "shortcuts"
CATEGORY_TOOLBARS = "toolbars"
CATEGORY_MACROS = "macros"
CATEGORY_PREFERENCE_PACKS = "preference_packs"
CATEGORY_MATERIALS = "materials"
CATEGORY_ADDONS = "addons"

CATEGORY_ORDER = (
    CATEGORY_PREFERENCES,
    CATEGORY_THEMES,
    CATEGORY_SHORTCUTS,
    CATEGORY_TOOLBARS,
    CATEGORY_MACROS,
    CATEGORY_PREFERENCE_PACKS,
    CATEGORY_MATERIALS,
    CATEGORY_ADDONS,
)

CATEGORY_LABELS = {
    CATEGORY_PREFERENCES: "Preferences",
    CATEGORY_THEMES: "Themes & Stylesheets",
    CATEGORY_SHORTCUTS: "Shortcuts",
    CATEGORY_TOOLBARS: "Custom Toolbars",
    CATEGORY_MACROS: "Macros",
    CATEGORY_PREFERENCE_PACKS: "Saved Preference Packs",
    CATEGORY_MATERIALS: "Materials",
    CATEGORY_ADDONS: "Installed Add-ons List",
}

STATUS_UP_TO_DATE = "up_to_date"
STATUS_LOCAL_CHANGES = "local_changes"
STATUS_REMOTE_NEWER = "remote_newer"
STATUS_CONFLICT = "conflict"
STATUS_UNKNOWN = "unknown"

STATUS_LABELS = {
    STATUS_UP_TO_DATE: "Up to date",
    STATUS_LOCAL_CHANGES: "Local changes",
    STATUS_REMOTE_NEWER: "Remote newer",
    STATUS_CONFLICT: "Conflict",
    STATUS_UNKNOWN: "Unknown",
}

RESOLUTION_KEEP_LOCAL = "keep_local"
RESOLUTION_TAKE_REMOTE = "take_remote"
RESOLUTION_SKIP = "skip"

MANIFEST_NAME = "manifest.json"
MACHINES_DIR = "machines"
SNAPSHOT_NAME = "snapshot.json"
PAYLOADS_DIR = "payloads"

BACKUP_DIR_NAME = "SettingSync"
BACKUP_SUBDIR = "Backups"
STATE_FILE_NAME = "sync_state.json"

DEFAULT_NOTIFY_ON_STARTUP = False
