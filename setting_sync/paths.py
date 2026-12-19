# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""FreeCAD directory resolution behind a testable adapter."""

from __future__ import annotations

import os
from typing import Any, Optional, Protocol, Sequence


class PathProvider(Protocol):
    def user_config_dir(self) -> str: ...

    def user_app_data_dir(self) -> str: ...

    def user_macro_dir(self) -> str: ...

    def freecad_version(self) -> Sequence[str]: ...

    def application_directories(self) -> Optional[Any]: ...


def _normalize(path: str) -> str:
    return os.path.abspath(os.path.expanduser(path))


class FreeCADPathProvider:
    """Resolve directories through FreeCAD's official path APIs."""

    def __init__(self, freecad_module: Any = None):
        if freecad_module is None:
            import FreeCAD as freecad_module  # type: ignore
        self._fc = freecad_module

    def user_config_dir(self) -> str:
        dirs = self.application_directories()
        if dirs is not None:
            getter = getattr(dirs, "getUserConfigPath", None) or getattr(
                dirs, "user_config_path", None
            )
            if callable(getter):
                return _normalize(str(getter()))
        return _normalize(self._fc.getUserConfigDir())

    def user_app_data_dir(self) -> str:
        dirs = self.application_directories()
        if dirs is not None:
            getter = getattr(dirs, "getUserAppDataDir", None) or getattr(
                dirs, "user_app_data_dir", None
            )
            if callable(getter):
                return _normalize(str(getter()))
        return _normalize(self._fc.getUserAppDataDir())

    def user_macro_dir(self) -> str:
        return _normalize(self._fc.getUserMacroDir(True))

    def freecad_version(self) -> Sequence[str]:
        return tuple(str(part) for part in self._fc.Version())

    def application_directories(self) -> Optional[Any]:
        return getattr(self._fc, "ApplicationDirectories", None)

    def version_string(self) -> str:
        return format_version(self.freecad_version())


class StaticPathProvider:
    """Offline path provider used by unit tests and dry runs."""

    def __init__(
        self,
        config_dir: str,
        app_data_dir: str,
        macro_dir: str,
        version: Sequence[str] = ("1", "0", "0", "0"),
        application_directories: Optional[Any] = None,
    ):
        self._config_dir = _normalize(config_dir)
        self._app_data_dir = _normalize(app_data_dir)
        self._macro_dir = _normalize(macro_dir)
        self._version = tuple(str(part) for part in version)
        self._application_directories = application_directories

    def user_config_dir(self) -> str:
        return self._config_dir

    def user_app_data_dir(self) -> str:
        return self._app_data_dir

    def user_macro_dir(self) -> str:
        return self._macro_dir

    def freecad_version(self) -> Sequence[str]:
        return self._version

    def application_directories(self) -> Optional[Any]:
        return self._application_directories

    def version_string(self) -> str:
        return format_version(self._version)


def format_version(version: Sequence[str]) -> str:
    parts = [str(part) for part in version[:3] if str(part) != ""]
    return ".".join(parts) if parts else "unknown"


def versions_mismatch(local_version: str, remote_version: str) -> bool:
    if not local_version or not remote_version:
        return False
    return _normalize_version(local_version) != _normalize_version(remote_version)


def _normalize_version(value: str) -> str:
    cleaned = value.strip()
    if cleaned.lower().startswith("freecad "):
        cleaned = cleaned[8:]
    tokens = []
    for part in cleaned.replace("-", ".").split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        if digits:
            tokens.append(str(int(digits)))
        if len(tokens) == 3:
            break
    return ".".join(tokens)


def get_path_provider() -> PathProvider:
    try:
        import FreeCAD  # type: ignore

        return FreeCADPathProvider(FreeCAD)
    except ImportError:
        raise RuntimeError(
            "FreeCAD is not available and no offline path provider was supplied."
        )
