# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Three-way conflict detection and resolution."""

from setting_sync.conflict import category_status, detect_conflicts
from setting_sync.constants import (
    CATEGORY_MATERIALS,
    RESOLUTION_KEEP_LOCAL,
    RESOLUTION_SKIP,
    RESOLUTION_TAKE_REMOTE,
    STATUS_CONFLICT,
    STATUS_LOCAL_CHANGES,
    STATUS_REMOTE_NEWER,
    STATUS_UP_TO_DATE,
)


def test_three_way_status_matrix():
    assert category_status("aaa", "aaa", "aaa") == STATUS_UP_TO_DATE
    assert category_status("bbb", "aaa", "aaa") == STATUS_LOCAL_CHANGES
    assert category_status("aaa", "aaa", "ccc") == STATUS_REMOTE_NEWER
    assert category_status("bbb", "aaa", "ccc") == STATUS_CONFLICT
    statuses = detect_conflicts(
        {"preferences": "bbb", "macros": "aaa"},
        {"preferences": "aaa", "macros": "aaa"},
        {"preferences": "ccc", "macros": "aaa"},
    )
    assert statuses["preferences"] == STATUS_CONFLICT
    assert statuses["macros"] == STATUS_UP_TO_DATE


def _write_material(tree, text):
    path = tree["app_data"] + "/Material/Steel.FCMat"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _read_material(tree):
    path = tree["app_data"] + "/Material/Steel.FCMat"
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def test_conflict_keep_local_take_remote_and_skip(two_machines):
    tree_a, _ctx_a, engine_a = two_machines["a"]
    tree_b, _ctx_b, engine_b = two_machines["b"]

    engine_a.push([CATEGORY_MATERIALS])
    engine_b.pull([CATEGORY_MATERIALS])

    _write_material(tree_a, "Name: LocalSteel\n")
    engine_a.push([CATEGORY_MATERIALS])

    _write_material(tree_b, "Name: RemoteSteel\n")
    statuses = engine_b.statuses([CATEGORY_MATERIALS])
    assert statuses[CATEGORY_MATERIALS] == STATUS_CONFLICT

    engine_b.pull([CATEGORY_MATERIALS], resolutions={CATEGORY_MATERIALS: RESOLUTION_KEEP_LOCAL})
    assert _read_material(tree_b) == "Name: RemoteSteel\n"

    # Recreate conflict: B still has RemoteSteel, A pushed LocalSteel, base was updated
    # on keep-local to B's current checksum. Push from A again after B local edit.
    _write_material(tree_b, "Name: AnotherLocal\n")
    statuses = engine_b.statuses([CATEGORY_MATERIALS])
    assert statuses[CATEGORY_MATERIALS] == STATUS_CONFLICT

    engine_b.pull([CATEGORY_MATERIALS], resolutions={CATEGORY_MATERIALS: RESOLUTION_SKIP})
    assert _read_material(tree_b) == "Name: AnotherLocal\n"

    engine_b.pull([CATEGORY_MATERIALS], resolutions={CATEGORY_MATERIALS: RESOLUTION_TAKE_REMOTE})
    assert _read_material(tree_b) == "Name: LocalSteel\n"
