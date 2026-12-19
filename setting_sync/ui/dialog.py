# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Main SettingSync dialog."""

from __future__ import annotations

import os
from typing import Dict, Optional

from setting_sync.addons import open_addon_manager
from setting_sync.backup import list_backups, restore_backup
from setting_sync.constants import (
    CATEGORY_LABELS,
    CATEGORY_ORDER,
    RESOLUTION_KEEP_LOCAL,
    RESOLUTION_SKIP,
    RESOLUTION_TAKE_REMOTE,
    STATUS_CONFLICT,
    STATUS_LABELS,
)
from setting_sync.paths import format_version
from setting_sync.qt import QT_AVAILABLE, QtCore, QtWidgets
from setting_sync.runtime import build_live_context, build_live_engine


_DIALOG = None


def show_dialog(parent=None):
    global _DIALOG
    if not QT_AVAILABLE:
        raise RuntimeError("SettingSync UI requires FreeCAD's PySide wrappers.")
    if parent is None:
        try:
            import FreeCADGui  # type: ignore

            parent = FreeCADGui.getMainWindow()
        except Exception:
            parent = None
    if _DIALOG is None:
        _DIALOG = SettingSyncDialog(parent)
    _DIALOG.refresh()
    _DIALOG.show()
    _DIALOG.raise_()
    _DIALOG.activateWindow()
    return _DIALOG


class SettingSyncDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SettingSync")
        self.resize(760, 640)
        self._engine = None
        self._context = None
        self._build_ui()

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)

        header = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("SettingSync")
        title.setStyleSheet("font-size: 20px; font-weight: 600;")
        self.version_badge = QtWidgets.QLabel("FreeCAD")
        self.version_badge.setStyleSheet(
            "background:#1f4e79; color:white; padding:4px 10px; border-radius:10px;"
        )
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(self.version_badge)
        layout.addLayout(header)

        form = QtWidgets.QFormLayout()
        folder_row = QtWidgets.QHBoxLayout()
        self.folder_edit = QtWidgets.QLineEdit()
        browse = QtWidgets.QPushButton("Browse…")
        browse.clicked.connect(self._browse_folder)
        folder_row.addWidget(self.folder_edit)
        folder_row.addWidget(browse)
        form.addRow("Synced folder", folder_row)
        self.label_edit = QtWidgets.QLineEdit()
        form.addRow("Machine label", self.label_edit)
        layout.addLayout(form)

        self.startup_check = QtWidgets.QCheckBox(
            "Notify on startup if another computer has a snapshot (never auto-applies)"
        )
        layout.addWidget(self.startup_check)

        self.category_table = QtWidgets.QTableWidget(len(CATEGORY_ORDER), 3)
        self.category_table.setHorizontalHeaderLabels(["Sync", "Category", "Status"])
        self.category_table.verticalHeader().setVisible(False)
        self.category_table.horizontalHeader().setStretchLastSection(True)
        self.category_table.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        self._category_checks = {}
        self._status_items = {}
        for row, category_id in enumerate(CATEGORY_ORDER):
            check = QtWidgets.QCheckBox()
            check.setChecked(True)
            wrapper = QtWidgets.QWidget()
            box = QtWidgets.QHBoxLayout(wrapper)
            box.setContentsMargins(8, 0, 0, 0)
            box.addWidget(check)
            box.addStretch(1)
            self.category_table.setCellWidget(row, 0, wrapper)
            self.category_table.setItem(row, 1, QtWidgets.QTableWidgetItem(CATEGORY_LABELS[category_id]))
            status_item = QtWidgets.QTableWidgetItem("Unknown")
            self.category_table.setItem(row, 2, status_item)
            self._category_checks[category_id] = check
            self._status_items[category_id] = status_item
        layout.addWidget(self.category_table)

        self.preview = QtWidgets.QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setPlaceholderText("Dry-run preview appears here before a Pull is applied.")
        layout.addWidget(self.preview)

        buttons = QtWidgets.QHBoxLayout()
        self.refresh_btn = QtWidgets.QPushButton("Refresh Status")
        self.preview_btn = QtWidgets.QPushButton("Dry-Run Preview")
        self.push_btn = QtWidgets.QPushButton("Manual Push")
        self.pull_btn = QtWidgets.QPushButton("Manual Pull")
        self.restore_btn = QtWidgets.QPushButton("Restore Backup")
        for button in (
            self.refresh_btn,
            self.preview_btn,
            self.push_btn,
            self.pull_btn,
            self.restore_btn,
        ):
            buttons.addWidget(button)
        layout.addLayout(buttons)

        self.refresh_btn.clicked.connect(self.refresh)
        self.preview_btn.clicked.connect(self._dry_run)
        self.push_btn.clicked.connect(self._push)
        self.pull_btn.clicked.connect(self._pull)
        self.restore_btn.clicked.connect(self._restore)
        self.folder_edit.editingFinished.connect(self._save_settings)
        self.label_edit.editingFinished.connect(self._save_settings)
        self.startup_check.toggled.connect(self._save_settings)

    def refresh(self):
        self._context = build_live_context()
        config = self._context.config
        self.folder_edit.setText(config.sync_folder)
        self.label_edit.setText(config.machine_label)
        self.startup_check.setChecked(config.notify_on_startup)
        version = format_version(self._context.paths.freecad_version())
        self.version_badge.setText(f"FreeCAD {version}")
        selected = set(config.selected_categories())
        for category_id, check in self._category_checks.items():
            check.setChecked(category_id in selected)
        engine = self._current_engine()
        if engine is None:
            for item in self._status_items.values():
                item.setText("Choose a synced folder")
            return
        try:
            statuses = engine.statuses(list(CATEGORY_ORDER))
        except Exception as exc:
            self.preview.setPlainText(f"Could not read sync status:\n{exc}")
            return
        for category_id, item in self._status_items.items():
            status = statuses.get(category_id, "unknown")
            item.setText(STATUS_LABELS.get(status, status))

    def _selected_categories(self):
        return [cid for cid, check in self._category_checks.items() if check.isChecked()]

    def _save_settings(self):
        if self._context is None:
            self._context = build_live_context()
        config = self._context.config
        config.sync_folder = self.folder_edit.text()
        config.machine_label = self.label_edit.text()
        config.notify_on_startup = self.startup_check.isChecked()
        config.set_selected_categories(self._selected_categories())
        config.save()
        self._engine = None

    def _browse_folder(self):
        chosen = QtWidgets.QFileDialog.getExistingDirectory(
            self, "Choose synced folder", self.folder_edit.text() or os.path.expanduser("~")
        )
        if chosen:
            self.folder_edit.setText(chosen)
            self._save_settings()
            self.refresh()

    def _current_engine(self):
        folder = self.folder_edit.text().strip()
        if not folder:
            return None
        if self._engine is None:
            self._engine = build_live_engine(folder)
        return self._engine

    def _dry_run(self):
        self._save_settings()
        engine = self._current_engine()
        if engine is None:
            QtWidgets.QMessageBox.warning(self, "SettingSync", "Choose a synced folder first.")
            return
        preview = engine.preview_pull(self._selected_categories())
        self.preview.setPlainText(_format_preview(preview))

    def _push(self):
        self._save_settings()
        engine = self._current_engine()
        if engine is None:
            QtWidgets.QMessageBox.warning(self, "SettingSync", "Choose a synced folder first.")
            return
        result = engine.push(self._selected_categories())
        self.preview.setPlainText(
            "Push complete.\nUpdated: {updated_at}\nCategories: {cats}".format(
                updated_at=result["updated_at"],
                cats=", ".join(self._selected_categories()),
            )
        )
        self.refresh()

    def _pull(self):
        self._save_settings()
        engine = self._current_engine()
        if engine is None:
            QtWidgets.QMessageBox.warning(self, "SettingSync", "Choose a synced folder first.")
            return
        categories = self._selected_categories()
        preview = engine.preview_pull(categories)
        warning = preview.get("warning")
        if warning:
            answer = QtWidgets.QMessageBox.warning(
                self,
                "FreeCAD version mismatch",
                warning + "\n\nContinue with Pull?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            )
            if answer != QtWidgets.QMessageBox.Yes:
                return
        self.preview.setPlainText(_format_preview(preview))
        statuses = preview.get("statuses") or {}
        resolutions = {}
        for category_id in categories:
            if statuses.get(category_id) == STATUS_CONFLICT:
                choice = _ask_conflict(self, CATEGORY_LABELS[category_id])
                if choice is None:
                    return
                resolutions[category_id] = choice
        confirm = QtWidgets.QMessageBox.question(
            self,
            "Apply Pull",
            "A timestamped local backup will be created, then the selected remote categories will be applied.",
        )
        if confirm != QtWidgets.QMessageBox.Yes:
            return
        result = engine.pull(categories, resolutions=resolutions, create_pre_pull_backup=True)
        lines = [
            "Pull complete.",
            "Applied: " + (", ".join(result["applied"]) or "none"),
            "Skipped: " + (", ".join(result["skipped"]) or "none"),
            "Backup: " + str(result.get("backup") or ""),
        ]
        missing = result.get("missing_addons") or []
        if missing:
            lines.append("Missing add-ons:")
            for item in missing:
                lines.append(
                    f"  - {item.get('name')}  {item.get('repo_url', '')}  {item.get('branch', '')}"
                )
            open_mgr = QtWidgets.QMessageBox.question(
                self,
                "Missing add-ons",
                "Some add-ons from the remote list are not installed. Open the Addon Manager to reinstall them?",
            )
            if open_mgr == QtWidgets.QMessageBox.Yes:
                open_addon_manager()
        self.preview.setPlainText("\n".join(lines))
        self.refresh()

    def _restore(self):
        self._context = self._context or build_live_context()
        backups = list_backups(self._context.paths.user_app_data_dir())
        if not backups:
            QtWidgets.QMessageBox.information(self, "Restore Backup", "No SettingSync backups were found.")
            return
        chosen, ok = QtWidgets.QInputDialog.getItem(
            self, "Restore Backup", "Backup timestamp", backups, 0, False
        )
        if not ok or not chosen:
            return
        restore_backup(self._context, chosen)
        QtWidgets.QMessageBox.information(self, "Restore Backup", f"Restored backup {chosen}.")
        self.refresh()


def _ask_conflict(parent, label: str) -> Optional[str]:
    box = QtWidgets.QMessageBox(parent)
    box.setWindowTitle("Sync conflict")
    box.setText(f"{label} changed both locally and on another computer.")
    keep = box.addButton("Keep Local", QtWidgets.QMessageBox.AcceptRole)
    take = box.addButton("Take Remote", QtWidgets.QMessageBox.DestructiveRole)
    skip = box.addButton("Skip", QtWidgets.QMessageBox.RejectRole)
    box.exec()
    clicked = box.clickedButton()
    if clicked == keep:
        return RESOLUTION_KEEP_LOCAL
    if clicked == take:
        return RESOLUTION_TAKE_REMOTE
    if clicked == skip:
        return RESOLUTION_SKIP
    return None


def _format_preview(preview: Dict) -> str:
    if preview.get("empty_remote"):
        return "No remote snapshot was found in the synced folder."
    lines = []
    if preview.get("warning"):
        lines.append("WARNING: " + preview["warning"])
        lines.append("")
    lines.append(
        "Remote machine: {label} ({machine})  FreeCAD {version}".format(
            label=preview.get("remote_label") or "",
            machine=preview.get("remote_machine") or "",
            version=preview.get("freecad_version") or "",
        )
    )
    for item in preview.get("categories") or []:
        lines.append("")
        lines.append(f"{item.get('label')} [{item.get('status_label')}]")
        details = item.get("details") or []
        if not details:
            lines.append("  No changes")
        for detail in details:
            lines.append("  - " + detail)
    missing = preview.get("missing_addons") or []
    if missing:
        lines.append("")
        lines.append("Missing add-ons:")
        for addon in missing:
            lines.append(
                f"  - {addon.get('name')} {addon.get('version', '')} {addon.get('repo_url', '')}"
            )
    return "\n".join(lines)
