# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Startup and packaging constraints that can be checked without FreeCAD."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_init_modules_do_no_heavy_work():
    init_py = (ROOT / "Init.py").read_text(encoding="utf-8")
    init_gui = (ROOT / "InitGui.py").read_text(encoding="utf-8")
    assert "urllib" not in init_py
    assert "requests" not in init_py
    assert "socket" not in init_gui
    assert "push_snapshot" not in init_gui
    assert "SettingSyncWorkbench" in init_gui


def test_no_third_party_imports_in_package():
    banned = ("requests", "numpy", "yaml", "boto3", "dropbox")
    for path in (ROOT / "setting_sync").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for name in banned:
            assert f"import {name}" not in text
            assert f"from {name}" not in text
