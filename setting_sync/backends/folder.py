# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Folder backend for iCloud Drive, Dropbox, Syncthing, and similar."""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from setting_sync.atomic import atomic_write_bytes, atomic_write_text, ensure_dir
from setting_sync.backends.base import SyncBackend
from setting_sync.categories.base import Category
from setting_sync.constants import (
    MACHINES_DIR,
    MANIFEST_NAME,
    PAYLOADS_DIR,
    SNAPSHOT_NAME,
)


class FolderSyncBackend(SyncBackend):
    """Per-machine snapshots stored in a user-chosen synced folder."""

    def __init__(self, root: str):
        self.root = os.path.abspath(root)
        ensure_dir(self.root)
        ensure_dir(self._machines_dir())

    def _machines_dir(self) -> str:
        return os.path.join(self.root, MACHINES_DIR)

    def _machine_dir(self, machine_id: str) -> str:
        return os.path.join(self._machines_dir(), machine_id)

    def _manifest_path(self) -> str:
        return os.path.join(self.root, MANIFEST_NAME)

    def push_snapshot(
        self, machine_id: str, snapshot: Dict[str, Any], payloads: Dict[str, Any]
    ) -> None:
        machine_dir = ensure_dir(self._machine_dir(machine_id))
        payload_root = ensure_dir(os.path.join(machine_dir, PAYLOADS_DIR))
        checksums = {}
        for category, payload in payloads.items():
            checksums[category] = self._write_payload(payload_root, category, payload)
        snapshot = dict(snapshot)
        snapshot["checksums"] = checksums
        snapshot["machine_id"] = machine_id
        atomic_write_text(
            os.path.join(machine_dir, SNAPSHOT_NAME),
            json.dumps(snapshot, indent=2, sort_keys=True) + "\n",
        )
        manifest = self.read_manifest()
        machines = manifest.setdefault("machines", {})
        machines[machine_id] = {
            "label": snapshot.get("machine_label", machine_id),
            "updated_at": snapshot.get("updated_at"),
            "freecad_version": snapshot.get("freecad_version"),
            "checksums": checksums,
        }
        manifest["format"] = snapshot.get("format", 1)
        self.write_manifest(manifest)

    def list_snapshots(self) -> List[Dict[str, Any]]:
        snapshots = []
        machines_dir = self._machines_dir()
        if not os.path.isdir(machines_dir):
            return snapshots
        for machine_id in sorted(os.listdir(machines_dir)):
            loaded = self.load_snapshot(machine_id, include_payloads=False)
            if loaded:
                snapshots.append(loaded)
        return snapshots

    def load_snapshot(
        self, machine_id: str, include_payloads: bool = True
    ) -> Optional[Dict[str, Any]]:
        snapshot_path = os.path.join(self._machine_dir(machine_id), SNAPSHOT_NAME)
        if not os.path.isfile(snapshot_path):
            return None
        with open(snapshot_path, "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
        self._verify_checksums(machine_id, snapshot)
        if include_payloads:
            snapshot["payloads"] = self._read_payloads(machine_id, snapshot.get("checksums", {}))
        return snapshot

    def read_manifest(self) -> Dict[str, Any]:
        path = self._manifest_path()
        if not os.path.isfile(path):
            return {"format": 1, "machines": {}}
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def write_manifest(self, manifest: Dict[str, Any]) -> None:
        atomic_write_text(
            self._manifest_path(),
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        )

    def latest_remote_snapshot(self, local_machine_id: str) -> Optional[Dict[str, Any]]:
        remotes = [
            item
            for item in self.list_snapshots()
            if item.get("machine_id") != local_machine_id
        ]
        if not remotes:
            return None
        remotes.sort(key=lambda item: item.get("updated_at") or "", reverse=True)
        machine_id = remotes[0]["machine_id"]
        return self.load_snapshot(machine_id, include_payloads=True)

    def _write_payload(self, payload_root: str, category: str, payload: Any) -> str:
        category_dir = ensure_dir(os.path.join(payload_root, category))
        if isinstance(payload, dict) and payload.get("kind") == "files":
            files = payload.get("files", {})
            index = {"kind": "files", "files": sorted(files)}
            for relative, content in files.items():
                dest = os.path.join(category_dir, relative.replace("/", os.sep))
                ensure_dir(os.path.dirname(dest))
                data = content if isinstance(content, bytes) else str(content).encode("utf-8")
                atomic_write_bytes(dest, data)
            atomic_write_text(
                os.path.join(category_dir, "index.json"),
                json.dumps(index, indent=2, sort_keys=True) + "\n",
            )
            return Category().checksum(payload)
        if isinstance(payload, dict) and payload.get("kind") == "xml":
            xml_text = payload.get("xml", "")
            atomic_write_text(os.path.join(category_dir, "payload.xml"), xml_text)
            extra = payload.get("files", {})
            for relative, content in extra.items():
                dest = os.path.join(category_dir, "files", relative.replace("/", os.sep))
                ensure_dir(os.path.dirname(dest))
                data = content if isinstance(content, bytes) else str(content).encode("utf-8")
                atomic_write_bytes(dest, data)
            atomic_write_text(
                os.path.join(category_dir, "index.json"),
                json.dumps(
                    {"kind": "xml", "files": sorted(extra)},
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
            )
            return Category().checksum(payload)
        atomic_write_text(
            os.path.join(category_dir, "payload.json"),
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
        )
        return Category().checksum(payload)

    def _read_payloads(self, machine_id: str, checksums: Dict[str, str]) -> Dict[str, Any]:
        payload_root = os.path.join(self._machine_dir(machine_id), PAYLOADS_DIR)
        payloads: Dict[str, Any] = {}
        if not os.path.isdir(payload_root):
            return payloads
        for category in sorted(os.listdir(payload_root)):
            category_dir = os.path.join(payload_root, category)
            if not os.path.isdir(category_dir):
                continue
            payloads[category] = self._read_payload(category_dir)
            expected = checksums.get(category)
            actual = self._checksum_loaded(payloads[category])
            if expected and actual != expected:
                raise ValueError(
                    f"Checksum mismatch for {machine_id}/{category}: expected {expected}, got {actual}"
                )
        return payloads

    def _read_payload(self, category_dir: str) -> Any:
        index_path = os.path.join(category_dir, "index.json")
        xml_path = os.path.join(category_dir, "payload.xml")
        json_path = os.path.join(category_dir, "payload.json")
        if os.path.isfile(index_path):
            with open(index_path, "r", encoding="utf-8") as fh:
                index = json.load(fh)
            if index.get("kind") == "files":
                files = {}
                for relative in index.get("files", []):
                    full = os.path.join(category_dir, relative.replace("/", os.sep))
                    with open(full, "rb") as fh:
                        files[relative] = fh.read()
                return {"kind": "files", "files": files}
            xml_text = ""
            if os.path.isfile(xml_path):
                with open(xml_path, "r", encoding="utf-8") as fh:
                    xml_text = fh.read()
            files = {}
            files_root = os.path.join(category_dir, "files")
            for relative in index.get("files", []):
                full = os.path.join(files_root, relative.replace("/", os.sep))
                if os.path.isfile(full):
                    with open(full, "rb") as fh:
                        files[relative] = fh.read()
            return {"kind": "xml", "xml": xml_text, "files": files}
        if os.path.isfile(json_path):
            with open(json_path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        return {}

    def _checksum_loaded(self, payload: Any) -> str:
        return Category().checksum(payload)

    def _verify_checksums(self, machine_id: str, snapshot: Dict[str, Any]) -> None:
        checksums = snapshot.get("checksums") or {}
        if not checksums:
            return
        # Full verification happens when payloads are loaded.
        snapshot_path = os.path.join(self._machine_dir(machine_id), SNAPSHOT_NAME)
        if not os.path.isfile(snapshot_path):
            raise ValueError(f"Missing snapshot for machine {machine_id}")

