# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Steven Combs
"""Console-mode initialization for SettingSync.

FreeCAD imports this module for non-GUI sessions. SettingSync performs no
work here: there are no network calls, no disk scans, and no preference
writes at startup.
"""
