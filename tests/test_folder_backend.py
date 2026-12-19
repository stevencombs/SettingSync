# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Atomic folder backend, per-machine snapshots, and checksum verification."""

import json
import os

import pytest

from setting_sync.backends.folder import FolderSyncBackend
from setting_sync.constants import CATEGORY_MATERIALS, CATEGORY_PREFERENCES


def test_atomic_write_and_per_machine_snapshots(two_machines):
    engine_a = two_machines["a"][2]
    engine_b = two_machines["b"][2]
    backend = two_machines["backend"]
    sync_root = two_machines["sync_root"]

    engine_a.push([CATEGORY_PREFERENCES, CATEGORY_MATERIALS])
    engine_b.push([CATEGORY_PREFERENCES, CATEGORY_MATERIALS])

    machine_a_dir = os.path.join(sync_root, "machines", "machine-a")
    machine_b_dir = os.path.join(sync_root, "machines", "machine-b")
    assert os.path.isfile(os.path.join(machine_a_dir, "snapshot.json"))
    assert os.path.isfile(os.path.join(machine_b_dir, "snapshot.json"))
    assert os.path.isfile(os.path.join(sync_root, "manifest.json"))

    snapshots = backend.list_snapshots()
    ids = {item["machine_id"] for item in snapshots}
    assert ids == {"machine-a", "machine-b"}

    loaded = backend.load_snapshot("machine-a")
    assert loaded["checksums"][CATEGORY_MATERIALS]
    assert loaded["payloads"][CATEGORY_MATERIALS]["kind"] == "files"


def test_checksum_mismatch_is_detected(two_machines):
    engine_a = two_machines["a"][2]
    backend = two_machines["backend"]
    engine_a.push([CATEGORY_MATERIALS])
    payload = os.path.join(
        two_machines["sync_root"],
        "machines",
        "machine-a",
        "payloads",
        CATEGORY_MATERIALS,
        "Steel.FCMat",
    )
    with open(payload, "wb") as fh:
        fh.write(b"tampered")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        backend.load_snapshot("machine-a")


def test_manifest_round_trip(tmp_path):
    backend = FolderSyncBackend(str(tmp_path / "sync"))
    backend.write_manifest({"format": 1, "machines": {"abc": {"label": "Desk"}}})
    manifest = backend.read_manifest()
    assert manifest["machines"]["abc"]["label"] == "Desk"
    raw = json.loads((tmp_path / "sync" / "manifest.json").read_text(encoding="utf-8"))
    assert raw["format"] == 1
