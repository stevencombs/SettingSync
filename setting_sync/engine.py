# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Core push/pull engine independent of any one backend."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from setting_sync.addons import missing_addons
from setting_sync.backup import create_backup
from setting_sync.categories.base import SyncContext
from setting_sync.categories.registry import get_category
from setting_sync.checksums import sha256_json
from setting_sync.conflict import detect_conflicts
from setting_sync.constants import (
    CATEGORY_ADDONS,
    RESOLUTION_KEEP_LOCAL,
    RESOLUTION_SKIP,
    RESOLUTION_TAKE_REMOTE,
    STATUS_CONFLICT,
    STATUS_LABELS,
)
from setting_sync.paths import format_version, versions_mismatch
from setting_sync.state import SyncState
from setting_sync.version import SNAPSHOT_FORMAT


class SyncEngine:
    def __init__(self, context: SyncContext, backend):
        self.context = context
        self.backend = backend
        self.state = SyncState(context.paths.user_app_data_dir())

    def local_payloads(self, categories: List[str]) -> Dict[str, Any]:
        payloads = {}
        for category_id in categories:
            payloads[category_id] = get_category(category_id).collect(self.context)
        return payloads

    def local_checksums(self, categories: List[str]) -> Dict[str, str]:
        checksums = {}
        for category_id, payload in self.local_payloads(categories).items():
            checksums[category_id] = get_category(category_id).checksum(payload)
        return checksums

    def remote_snapshot(self) -> Optional[Dict[str, Any]]:
        loader = getattr(self.backend, "latest_remote_snapshot", None)
        if callable(loader):
            return loader(self.context.config.machine_id)
        snapshots = [
            item
            for item in self.backend.list_snapshots()
            if item.get("machine_id") != self.context.config.machine_id
        ]
        if not snapshots:
            return None
        snapshots.sort(key=lambda item: item.get("updated_at") or "", reverse=True)
        return self.backend.load_snapshot(snapshots[0]["machine_id"])

    def statuses(self, categories: List[str]) -> Dict[str, str]:
        local = self.local_checksums(categories)
        remote_snap = self.remote_snapshot()
        remote = {}
        if remote_snap:
            remote = {
                key: value
                for key, value in (remote_snap.get("checksums") or {}).items()
                if key in categories
            }
        base = {
            key: value
            for key, value in self.state.base_checksums.items()
            if key in categories
        }
        return detect_conflicts(local, base, remote)

    def version_warning(self, remote_snap: Optional[Dict[str, Any]] = None) -> Optional[str]:
        remote_snap = remote_snap if remote_snap is not None else self.remote_snapshot()
        if not remote_snap:
            return None
        local_version = format_version(self.context.paths.freecad_version())
        remote_version = str(remote_snap.get("freecad_version") or "")
        if versions_mismatch(local_version, remote_version):
            return (
                f"This snapshot was created with FreeCAD {remote_version}, "
                f"but this computer is running FreeCAD {local_version}. "
                "Review the dry-run preview before applying the Pull."
            )
        return None

    def preview_pull(self, categories: List[str]) -> Dict[str, Any]:
        remote_snap = self.remote_snapshot()
        local_payloads = self.local_payloads(categories)
        statuses = self.statuses(categories)
        items = []
        missing = []
        if not remote_snap:
            return {
                "warning": None,
                "statuses": statuses,
                "categories": [],
                "missing_addons": [],
                "empty_remote": True,
            }
        remote_payloads = remote_snap.get("payloads") or {}
        for category_id in categories:
            category = get_category(category_id)
            local_payload = local_payloads.get(category_id, {})
            remote_payload = remote_payloads.get(category_id, {})
            preview = category.preview(local_payload, remote_payload)
            preview["status"] = statuses.get(category_id)
            preview["status_label"] = STATUS_LABELS.get(preview["status"], preview["status"])
            items.append(preview)
            if category_id == CATEGORY_ADDONS:
                missing = preview.get("missing_addons") or missing_addons(
                    remote_payload.get("packages", []),
                    local_payload.get("packages", []),
                )
        return {
            "warning": self.version_warning(remote_snap),
            "remote_machine": remote_snap.get("machine_id"),
            "remote_label": remote_snap.get("machine_label"),
            "freecad_version": remote_snap.get("freecad_version"),
            "statuses": statuses,
            "categories": items,
            "missing_addons": missing,
            "empty_remote": False,
        }

    def push(self, categories: List[str]) -> Dict[str, Any]:
        payloads = self.local_payloads(categories)
        checksums = {
            category_id: get_category(category_id).checksum(payload)
            for category_id, payload in payloads.items()
        }
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        snapshot = {
            "format": SNAPSHOT_FORMAT,
            "machine_id": self.context.config.machine_id,
            "machine_label": self.context.config.machine_label,
            "freecad_version": format_version(self.context.paths.freecad_version()),
            "updated_at": now,
            "categories": categories,
        }
        self.backend.push_snapshot(self.context.config.machine_id, snapshot, payloads)
        self.state.update(checksums, synced_at=now)
        return {"checksums": checksums, "updated_at": now}

    def pull(
        self,
        categories: List[str],
        resolutions: Optional[Dict[str, str]] = None,
        create_pre_pull_backup: bool = True,
    ) -> Dict[str, Any]:
        resolutions = resolutions or {}
        remote_snap = self.remote_snapshot()
        if not remote_snap:
            raise RuntimeError("No remote snapshot is available to pull.")
        statuses = self.statuses(categories)
        unresolved = [
            category_id
            for category_id in categories
            if statuses.get(category_id) == STATUS_CONFLICT and category_id not in resolutions
        ]
        if unresolved:
            raise RuntimeError(
                "Conflicts must be resolved before Pull: " + ", ".join(unresolved)
            )
        backup_path = None
        if create_pre_pull_backup:
            backup_path = create_backup(self.context, categories)
        applied = []
        skipped = []
        remote_payloads = remote_snap.get("payloads") or {}
        for category_id in categories:
            status = statuses.get(category_id)
            resolution = resolutions.get(category_id)
            if status == STATUS_CONFLICT:
                if resolution in {RESOLUTION_KEEP_LOCAL, RESOLUTION_SKIP}:
                    skipped.append(category_id)
                    continue
                if resolution != RESOLUTION_TAKE_REMOTE:
                    skipped.append(category_id)
                    continue
            if category_id not in remote_payloads:
                skipped.append(category_id)
                continue
            get_category(category_id).apply(self.context, remote_payloads[category_id])
            applied.append(category_id)
        new_checksums = self.local_checksums(categories)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        # After pull, last-synced base becomes the remote checksums for applied
        # categories and local checksums for kept/skipped ones.
        base_update = {}
        remote_checksums = remote_snap.get("checksums") or {}
        for category_id in categories:
            if category_id in applied:
                base_update[category_id] = remote_checksums.get(
                    category_id, new_checksums.get(category_id, "")
                )
            else:
                base_update[category_id] = new_checksums.get(category_id, "")
        self.state.update(
            base_update,
            remote_machine=remote_snap.get("machine_id") or "",
            synced_at=now,
        )
        preview = self.preview_pull(categories)
        return {
            "applied": applied,
            "skipped": skipped,
            "backup": backup_path,
            "warning": self.version_warning(remote_snap),
            "missing_addons": preview.get("missing_addons", []),
        }


def payload_checksum(payload: Any) -> str:
    return sha256_json(payload)
