# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Cross-version mismatch warning detection."""

from setting_sync.constants import CATEGORY_PREFERENCES
from setting_sync.paths import versions_mismatch


def test_versions_mismatch_helper():
    assert versions_mismatch("1.0.2", "1.1.0")
    assert not versions_mismatch("1.0.2", "1.0.2")
    assert versions_mismatch("FreeCAD 1.0.0", "1.1.0")


def test_pull_preview_warns_on_version_mismatch(two_machines):
    engine_a = two_machines["a"][2]
    engine_b = two_machines["b"][2]
    engine_a.push([CATEGORY_PREFERENCES])
    warning = engine_b.version_warning()
    assert warning is not None
    assert "1.0.2" in warning
    assert "1.1.0" in warning
    preview = engine_b.preview_pull([CATEGORY_PREFERENCES])
    assert preview["warning"] == warning
