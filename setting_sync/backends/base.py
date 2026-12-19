# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Abstract sync backend. v1 ships a folder backend; v2 can add Git."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class SyncBackend(ABC):
    """Pluggable snapshot storage.

    Core sync logic talks only to this interface so a Git backend can be
    added later without rewriting category collection or conflict handling.
    """

    @abstractmethod
    def push_snapshot(self, machine_id: str, snapshot: Dict[str, Any], payloads: Dict[str, Any]) -> None:
        """Write this machine's snapshot metadata and category payloads."""

    @abstractmethod
    def list_snapshots(self) -> List[Dict[str, Any]]:
        """Return snapshot metadata for every machine present on the backend."""

    @abstractmethod
    def load_snapshot(self, machine_id: str) -> Optional[Dict[str, Any]]:
        """Load one machine snapshot, including payloads, or None if missing."""

    @abstractmethod
    def read_manifest(self) -> Dict[str, Any]:
        """Return the backend manifest, or an empty dict if none exists."""

    @abstractmethod
    def write_manifest(self, manifest: Dict[str, Any]) -> None:
        """Persist the backend manifest."""
