# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Helpers for collecting and applying directory payloads."""

from __future__ import annotations

import os
from typing import Dict, Iterable, Optional, Set

from setting_sync.atomic import atomic_write_bytes, ensure_dir


def collect_directory(
    root: str,
    exclude_dirs: Optional[Iterable[str]] = None,
    exclude_files: Optional[Iterable[str]] = None,
) -> Dict[str, bytes]:
    files: Dict[str, bytes] = {}
    excluded_dirs: Set[str] = set(exclude_dirs or [])
    excluded_files: Set[str] = set(exclude_files or [])
    if not os.path.isdir(root):
        return files
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name not in excluded_dirs]
        for filename in filenames:
            if filename in excluded_files:
                continue
            full = os.path.join(dirpath, filename)
            relative = os.path.relpath(full, root).replace("\\", "/")
            with open(full, "rb") as fh:
                files[relative] = fh.read()
    return files


def apply_directory(root: str, files: Dict[str, bytes]) -> None:
    ensure_dir(root)
    for relative, content in files.items():
        dest = os.path.join(root, relative.replace("/", os.sep))
        ensure_dir(os.path.dirname(dest) or root)
        data = content if isinstance(content, bytes) else str(content).encode("utf-8")
        atomic_write_bytes(dest, data)
