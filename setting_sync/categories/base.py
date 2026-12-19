# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Category protocol used by the sync engine."""

from __future__ import annotations

from typing import Any, Dict, List

from setting_sync.checksums import sha256_json


class SyncContext:
    def __init__(self, paths, params, config):
        self.paths = paths
        self.params = params
        self.config = config


class Category:
    id = ""
    label = ""

    def collect(self, context: SyncContext) -> Any:
        raise NotImplementedError

    def apply(self, context: SyncContext, payload: Any) -> None:
        raise NotImplementedError

    def checksum(self, payload: Any) -> str:
        return sha256_json(_normalize_payload(payload))

    def preview(self, local_payload: Any, remote_payload: Any) -> Dict[str, Any]:
        return {
            "category": self.id,
            "label": self.label,
            "changed": self.checksum(local_payload) != self.checksum(remote_payload),
            "details": [],
        }


def _normalize_payload(payload: Any) -> Any:
    if isinstance(payload, dict) and payload.get("kind") == "files":
        files = payload.get("files", {})
        hashed = {}
        for key, value in files.items():
            if isinstance(value, bytes):
                hashed[key] = value.decode("latin-1")
            else:
                hashed[key] = value
        return {"kind": "files", "files": hashed}
    if isinstance(payload, dict) and payload.get("kind") == "xml":
        files = payload.get("files", {})
        hashed = {}
        for key, value in files.items():
            hashed[key] = value.decode("latin-1") if isinstance(value, bytes) else value
        return {"kind": "xml", "xml": payload.get("xml", ""), "files": hashed}
    return payload


def list_file_changes(local_files: Dict[str, Any], remote_files: Dict[str, Any]) -> List[str]:
    details = []
    local_keys = set(local_files)
    remote_keys = set(remote_files)
    for name in sorted(remote_keys - local_keys):
        details.append(f"add file {name}")
    for name in sorted(local_keys & remote_keys):
        if local_files[name] != remote_files[name]:
            details.append(f"update file {name}")
    return details
