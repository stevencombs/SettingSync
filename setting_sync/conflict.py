# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Three-way per-category conflict detection."""

from __future__ import annotations

from typing import Dict, Optional

from setting_sync.constants import (
    STATUS_CONFLICT,
    STATUS_LOCAL_CHANGES,
    STATUS_REMOTE_NEWER,
    STATUS_UP_TO_DATE,
)


def category_status(
    local_checksum: Optional[str],
    base_checksum: Optional[str],
    remote_checksum: Optional[str],
) -> str:
    local = local_checksum or ""
    remote = remote_checksum or ""
    base = base_checksum or ""

    if not remote and not local:
        return STATUS_UP_TO_DATE
    if local == remote:
        return STATUS_UP_TO_DATE
    if not base:
        if local and remote and local != remote:
            return STATUS_CONFLICT
        if remote and not local:
            return STATUS_REMOTE_NEWER
        return STATUS_LOCAL_CHANGES

    local_changed = local != base
    remote_changed = remote != base
    if local_changed and remote_changed and local != remote:
        return STATUS_CONFLICT
    if remote_changed and not local_changed:
        return STATUS_REMOTE_NEWER
    if local_changed and not remote_changed:
        return STATUS_LOCAL_CHANGES
    if local != remote:
        return STATUS_CONFLICT
    return STATUS_UP_TO_DATE


def detect_conflicts(
    local_checksums: Dict[str, str],
    base_checksums: Dict[str, str],
    remote_checksums: Dict[str, str],
) -> Dict[str, str]:
    categories = set(local_checksums) | set(base_checksums) | set(remote_checksums)
    return {
        category: category_status(
            local_checksums.get(category),
            base_checksums.get(category),
            remote_checksums.get(category),
        )
        for category in sorted(categories)
    }


def is_conflict(status: str) -> bool:
    return status == STATUS_CONFLICT
