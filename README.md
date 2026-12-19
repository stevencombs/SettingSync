# SettingSync

SettingSync is a FreeCAD workbench add-on that selectively syncs settings across computers through a folder you already sync (iCloud Drive, Google Drive, Dropbox, Syncthing, or any local directory).

Version **0.1.0** is the first publishable release. It is MIT licensed and intended for FreeCAD 1.0 and later on macOS, Linux, and Windows.

## What v1 syncs

Each category can be enabled independently for Push and Pull:

1. **Preferences** — filtered `BaseApp/Preferences` groups, applied live through `ParamGet` (`Export` / `Insert`)
2. **Themes & Stylesheets** — theme tokens, stylesheet selection, and custom QSS files stored in user data
3. **Shortcuts** — `BaseApp/Preferences/Shortcut`
4. **Custom Toolbars** — `BaseApp/Workbench/*/Toolbar`
5. **Macros** — files in the user macro directory plus `BaseApp/Macro` command definitions
6. **Saved Preference Packs** — `SavedPreferencePacks/` (excluding `Backups/`)
7. **Materials** — `Material/` in user app data
8. **Installed Add-ons List** — names, repository URLs, and branch/version. Pull never copies `Mod/` folders; it reports missing add-ons and can open the Addon Manager

## Safety defaults

- Directories always come from FreeCAD APIs (`getUserConfigDir`, `getUserAppDataDir`, `getUserMacroDir(True)`, `Version()`, and `ApplicationDirectories` when present).
- `user.cfg` is never overwritten on disk while FreeCAD is running. Preferences are applied live, then saved with `FreeCAD.saveParameter()`.
- SettingSync's own settings live in `BaseApp/Preferences/Mod/SettingSync` and are excluded from payloads.
- Risky or machine-specific preference keys are stripped by default: recent files, window geometry, `MacroPath`, absolute filesystem paths, `Language`, add-on caches, and `system.cfg`.
- Each computer writes only its own snapshot under `machines/<machine_id>/`, with atomic writes and SHA-256 checksums.
- Every Pull creates a timestamped backup under `<user_app_data>/SettingSync/Backups/<timestamp>/`.
- Cross-version Pulls show a warning before anything is applied.
- The optional startup check is notify-only. It never auto-applies changes, never blocks startup, and never makes network calls.

## Install

### Addon Manager (after indexing)

Once SettingSync is listed in the official Addons index, install it from **Tools → Addon Manager**.

### Manual install

Clone or copy this repository into FreeCAD's user `Mod` directory:

| Platform | Typical Mod directory |
| --- | --- |
| macOS | `~/Library/Application Support/FreeCAD/Mod/SettingSync` |
| Linux | `~/.local/share/FreeCAD/Mod/SettingSync` |
| Windows | `%APPDATA%\FreeCAD\Mod\SettingSync` |

Confirm the live path in FreeCAD's Python console:

```python
import FreeCAD, os
print(os.path.join(FreeCAD.getUserAppDataDir(), "Mod"))
```

Restart FreeCAD and switch to the **SettingSync** workbench.

## Use

1. Choose a synced folder that every computer can see.
2. Give this computer a machine label.
3. Select the categories to sync.
4. On the source computer, click **Manual Push**.
5. On the destination computer, click **Dry-Run Preview**, then **Manual Pull**.
6. If both sides changed the same category, choose **Keep Local**, **Take Remote**, or **Skip**.
7. Use **Restore Backup** if a Pull needs to be undone.

A Git backend is planned for v2. v1 talks to storage only through the `SyncBackend` interface so that addition does not require rewriting category or conflict logic.

## Development

Headless tests do not need FreeCAD or Qt:

```bash
python3 -m pytest tests/ -q
```

The suite covers preference filtering, atomic folder writes, checksum verification, three-way conflicts, version-mismatch detection, backup/restore, dry-run previews, add-on list parsing, `package.xml` validity, and SPDX header consistency.

## Manual FreeCAD Stable testing

These checks need a real FreeCAD 1.0+ GUI session:

1. Install the add-on into the user `Mod` directory and restart FreeCAD.
2. Confirm the **SettingSync** workbench appears and that no SettingSync work runs during startup.
3. Open **SettingSync → Open SettingSync**. Confirm the FreeCAD version badge matches **Help → About FreeCAD**.
4. Choose a temporary local folder as the synced folder and set a machine label.
5. Change a safe preference (for example a display option), enable **Preferences**, and click **Manual Push**. Confirm `manifest.json` and `machines/<machine_id>/snapshot.json` appear in the folder.
6. Click **Dry-Run Preview** and confirm the preview lists categories, preference keys, files, and any missing add-ons.
7. Click **Manual Pull** and confirm a backup directory is created under user app data `SettingSync/Backups/`.
8. Use **Restore Backup** and confirm the previous preference value returns.
9. Enable **Notify on startup**, restart FreeCAD, and confirm the Report View shows a notice only when another machine snapshot exists. Confirm nothing is applied automatically.
10. On a second computer or a second FreeCAD user profile, point at the same folder, Pull, and confirm selected categories arrive while recent files, window geometry, language, and absolute paths stay local.

## Addon Index notes

`package.xml` follows FreeCAD's format 1 manifest:

- repository: `https://github.com/stevencombs/SettingSync` (`main`)
- readme: raw `README.md`
- `freecadmin`: `1.0.0`
- license: MIT

The official index currently requires a public repository that is at least 30 days old before submission.

## License

MIT License. Copyright (c) 2026 Steven Combs. See [LICENSE](LICENSE).
