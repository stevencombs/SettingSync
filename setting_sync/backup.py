# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Timestamped local backups created before every Pull."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from setting_sync.atomic import atomic_write_bytes, atomic_write_text, ensure_dir
from setting_sync.categories.base import SyncContext
from setting_sync.categories.registry import all_categories, get_category
from setting_sync.constants import BACKUP_SUBDIR
from setting_sync.local_config import settingsync_data_dir


def backups_root(app_data_dir: str) -> str:
    return ensure_dir(os.path.join(settingsync_data_dir(app_data_dir), BACKUP_SUBDIR))


def create_backup(context: SyncContext, categories: Optional[List[str]] = None) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    root = ensure_dir(os.path.join(backups_root(context.paths.user_app_data_dir()), stamp))
    selected = categories or [category.id for category in all_categories()]
    manifest = {"created_at": stamp, "categories": selected, "payloads": {}}
    for category_id in selected:
        category = get_category(category_id)
        payload = category.collect(context)
        _write_payload(root, category_id, payload)
        manifest["payloads"][category_id] = True
    atomic_write_text(
        os.path.join(root, "backup.json"),
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
    )
    return root


def list_backups(app_data_dir: str) -> List[str]:
    root = backups_root(app_data_dir)
    if not os.path.isdir(root):
        return []
    names = [
        name
        for name in os.listdir(root)
        if os.path.isdir(os.path.join(root, name))
    ]
    return sorted(names, reverse=True)


def restore_backup(context: SyncContext, backup_id: str) -> None:
    root = os.path.join(backups_root(context.paths.user_app_data_dir()), backup_id)
    manifest_path = os.path.join(root, "backup.json")
    if not os.path.isfile(manifest_path):
        raise FileNotFoundError(f"Backup {backup_id} was not found")
    with open(manifest_path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    for category_id in manifest.get("categories", []):
        payload = _read_payload(root, category_id)
        get_category(category_id).apply(context, payload)


def _write_payload(root: str, category_id: str, payload: Any) -> None:
    category_dir = ensure_dir(os.path.join(root, category_id))
    if isinstance(payload, dict) and payload.get("kind") == "files":
        files_dir = ensure_dir(os.path.join(category_dir, "files"))
        index = []
        for relative, content in payload.get("files", {}).items():
            dest = os.path.join(files_dir, relative.replace("/", os.sep))
            ensure_dir(os.path.dirname(dest))
            data = content if isinstance(content, bytes) else str(content).encode("utf-8")
            atomic_write_bytes(dest, data)
            index.append(relative)
        atomic_write_text(
            os.path.join(category_dir, "payload.json"),
            json.dumps({"kind": "files", "files": index}, indent=2) + "\n",
        )
        return
    serializable = _json_safe(payload)
    atomic_write_text(
        os.path.join(category_dir, "payload.json"),
        json.dumps(serializable, indent=2) + "\n",
    )
    if isinstance(payload, dict) and payload.get("files"):
        files_dir = ensure_dir(os.path.join(category_dir, "files"))
        for relative, content in payload.get("files", {}).items():
            dest = os.path.join(files_dir, relative.replace("/", os.sep))
            ensure_dir(os.path.dirname(dest))
            data = content if isinstance(content, bytes) else str(content).encode("utf-8")
            atomic_write_bytes(dest, data)


def _read_payload(root: str, category_id: str) -> Any:
    category_dir = os.path.join(root, category_id)
    payload_path = os.path.join(category_dir, "payload.json")
    with open(payload_path, "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    files_dir = os.path.join(category_dir, "files")
    if payload.get("kind") == "files":
        files = {}
        for relative in payload.get("files", []):
            full = os.path.join(files_dir, relative.replace("/", os.sep))
            with open(full, "rb") as fh:
                files[relative] = fh.read()
        return {"kind": "files", "files": files}
    if isinstance(payload, dict) and payload.get("files") and os.path.isdir(files_dir):
        restored = {}
        file_index = payload.get("files")
        names = file_index if isinstance(file_index, list) else list(file_index)
        # payload.json stored original mapping after _json_safe converted bytes.
        if isinstance(file_index, dict):
            # Reload bytes from disk when present.
            for relative in file_index:
                full = os.path.join(files_dir, relative.replace("/", os.sep))
                if os.path.isfile(full):
                    with open(full, "rb") as fh:
                        restored[relative] = fh.read()
                else:
                    restored[relative] = file_index[relative]
            payload["files"] = restored
        else:
            for relative in names:
                full = os.path.join(files_dir, relative.replace("/", os.sep))
                with open(full, "rb") as fh:
                    restored[relative] = fh.read()
            payload["files"] = restored
    return payload


def _json_safe(payload: Any) -> Any:
    if isinstance(payload, dict):
        result = {}
        for key, value in payload.items():
            if key == "files" and isinstance(value, dict):
                result[key] = {
                    name: (content.decode("utf-8", "replace") if isinstance(content, bytes) else content)
                    for name, content in value.items()
                }
            else:
                result[key] = _json_safe(value)
        return result
    if isinstance(payload, list):
        return [_json_safe(item) for item in payload]
    if isinstance(payload, bytes):
        return payload.decode("utf-8", "replace")
    return payload
