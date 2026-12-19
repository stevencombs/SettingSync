# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Atomic file writes for cloud-synced folders."""

from __future__ import annotations

import os
import tempfile
from typing import Union


def atomic_write_bytes(path: str, data: bytes) -> None:
    """Write *data* to *path* using a same-directory temp file and os.replace."""
    directory = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".settingsync-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def atomic_write_text(path: str, text: str, encoding: str = "utf-8") -> None:
    atomic_write_bytes(path, text.encode(encoding))


def atomic_copy_file(source: str, destination: str) -> None:
    with open(source, "rb") as handle:
        atomic_write_bytes(destination, handle.read())


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


BytesLike = Union[bytes, bytearray]
