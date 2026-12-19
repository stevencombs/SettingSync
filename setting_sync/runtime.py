# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Build a live SyncEngine from the running FreeCAD session."""

from __future__ import annotations

from setting_sync.backends.folder import FolderSyncBackend
from setting_sync.categories.base import SyncContext
from setting_sync.engine import SyncEngine
from setting_sync.local_config import LocalConfig
from setting_sync.params import FreeCADParameterStore
from setting_sync.paths import FreeCADPathProvider


def build_live_context():
    import FreeCAD  # type: ignore

    paths = FreeCADPathProvider(FreeCAD)
    params = FreeCADParameterStore(FreeCAD)
    config = LocalConfig(params)
    return SyncContext(paths, params, config)


def build_live_engine(sync_folder: str) -> SyncEngine:
    context = build_live_context()
    backend = FolderSyncBackend(sync_folder)
    return SyncEngine(context, backend)
