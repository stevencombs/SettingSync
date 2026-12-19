# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""SPDX license header consistency for every Python source file."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _python_files():
    files = []
    for path in ROOT.rglob("*.py"):
        if any(part in {".git", ".pytest_cache", "__pycache__"} for part in path.parts):
            continue
        files.append(path)
    return files


def test_every_python_file_has_mit_spdx_header():
    missing = []
    for path in _python_files():
        text = path.read_text(encoding="utf-8")
        if "SPDX-License-Identifier: MIT" not in text.splitlines()[0:4].__str__() and not text.startswith(
            "# SPDX-License-Identifier: MIT"
        ):
            missing.append(str(path.relative_to(ROOT)))
            continue
        if "SPDX-FileCopyrightText: 2026 Steven Combs" not in text[:400]:
            missing.append(str(path.relative_to(ROOT)))
    assert missing == []
