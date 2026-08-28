# SkyHydrate ✈️💧

A local Windows hydration reminder with a 3D airplane, a trailing reminder banner, gentle sound fades, and a system-tray interface.

**Current documented version: 2.2.0** · Windows x64 · Python + PySide6 / Qt Quick 3D

SkyHydrate reminds you to drink water while you work. Record a drink, snooze a reminder, customise the flight, and view your hydration history without an account or cloud service.

## Download and install

Download **`SkyHydrate-Setup-2.2.0-x64.exe`** from this repository’s **Releases** section when a release has been published. If no installer is attached there yet, build it using the instructions below.

1. Quit any running SkyHydrate copy from its tray menu.
2. Run the setup EXE and follow the installer.
3. Optionally create a desktop shortcut.
4. Open **SkyHydrate** from the Start menu or desktop.

The installer bundles Python and application dependencies. **Normal users do not need Python, pip, Excel, or a terminal.** The installer targets Windows x64; it is not a macOS, Linux, or ARM64-native build.

> The installer is unsigned. Windows may display an unknown-publisher or reputation warning. Only use a download you trust; do not disable Windows security protections.

## Features

- **3D airplane reminders:** entry from either side, varied gentle flight patterns, pauses, and a connected banner.
- **Reminder actions:** **DRANK IT**, or snooze for **5 / 10 / 15 minutes**.
- **Smooth audio:** optional airplane sound with gradual entry and exit fades.
- **Customisation:** reminder interval, snooze preference, top/middle/bottom position, sound, animation, airplane colour, and banner accent colour.
- **Banner accents:** colour changes apply to the **DRANK IT button and vertical stripe**; the banner body remains cream.
- **Desktop interaction:** the visual flight window lets clicks pass through; the separate banner accepts reminder actions.
- **Active-time reminders:** idle detection pauses counting after the configured threshold; returning after a long idle period starts a fresh timer.
- **Fullscreen protection:** optional, best-effort delay during fullscreen applications and presentations.
- **Local history:** recent completions, daily totals and streak information, with Excel and CSV storage/export support.
- **Tray controls:** settings, test flight, pause, quiet mode, history and quit.
- **Optional Windows startup:** starts at sign-in when enabled.

## Repository layout

| Path | Purpose |
| --- | --- |
| [`source/`](source/) | Separate source folder retained in this repository. |
| [`SkyHydrate_V2_2_Installer/`](SkyHydrate_V2_2_Installer/) | Version 2.2 application source, assets, tests and Windows packaging scripts. Use this folder for the instructions below. |
| [`Documents/`](Documents/) | Word and PDF setup, build and troubleshooting guides. |
| `.gitignore` | Excludes local environments, caches, build outputs and logs. |

The installer project contains runnable source code as well as packaging files. You do **not** need to compile an installer just to run or edit it. Keep changes consistent if you also maintain a separate copy under `source/`; building uses the files in `SkyHydrate_V2_2_Installer/`.

## Run from source

For development, use **Python 3.12 x64** on Windows. Open PowerShell in the repository root:

```powershell
cd .\SkyHydrate_V2_2_Installer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Quit the installed app before running the source copy. SkyHydrate prevents multiple simultaneous instances.

For later sessions, use the existing environment:

```powershell
cd .\SkyHydrate_V2_2_Installer
.\.venv\Scripts\Activate.ps1
python main.py
```

Reinstall requirements when they change. Do not recreate or delete `.venv` after every run. If PowerShell activation is unavailable, use the environment directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### Reset a broken development environment

Quit the source app. From `SkyHydrate_V2_2_Installer`, deactivate the environment if active, then remove **only** `.venv`:

```powershell
deactivate
Remove-Item -Recurse -Force .venv
```

Skip `deactivate` if no environment is active. Check the current folder and target before deleting. This removes the environment and installed packages; repeat the source setup afterwards. Keep `.build-venv` unless specifically troubleshooting that build environment.

## Everyday use

Find SkyHydrate’s water-drop icon near the Windows clock; it may be under the hidden-icons arrow. Right-click for controls.

| Action | Behaviour |
| --- | --- |
| **DRANK IT** | Records a completion and dismisses the reminder. |
| **Snooze** | Delays the reminder without recording a drink. |
| **Quiet mode** | Holds new reminders and automatic sound while the active timer keeps counting; it does not hide a banner already visible. |
| **Pause reminders** | Stops the active reminder timer. |
| Close Settings / History | Closes that dialog; the app continues running. |
| **Quit SkyHydrate** | Stops the process, removes the tray icon and stops reminders. |

After quitting, reopen from the Start menu or desktop shortcut. Quit does not uninstall the app or remove your data. Turn **Test mode off** for normal use.

### Start with Windows

Open **Settings → Launch with Windows → Save settings** from the installed app. It starts at the **next Windows sign-in**, not before login. Quit does not clear this preference.

If Windows has separately disabled SkyHydrate under Startup apps, review that setting too. The app does not override the operating system’s disabled-startup choice.

## History and privacy

Personal data is stored under:

```text
%LOCALAPPDATA%\SkyHydrate
```

The installed application is stored separately under:

```text
%LOCALAPPDATA%\Programs\SkyHydrate
```

- History is local; no account or cloud sync is required.
- CSV can be opened without Excel, including through the app’s Notepad option.
- Pending entries are retained for retry if the workbook cannot be written, for example while locked by another application. Do not delete the pending journal.
- To back up, quit the app and copy the user-data folder.
- Uninstall is designed to preserve hydration data and preferences.
- Never commit personal history, settings, logs or data backups to a public repository.

## Build the Windows installer

Use Windows with **Python 3.12 x64**. Install Inno Setup once:

```powershell
winget install --id JRSoftware.InnoSetup -e -s winget
```

Then open `SkyHydrate_V2_2_Installer` and double-click **`BUILD_INSTALLER.bat`**.

Alternatively, from the repository root, run a build with logging:

```powershell
cd .\SkyHydrate_V2_2_Installer
python tools\build_windows.py 2>&1 | Tee-Object -FilePath build-log.txt
```

Use either route, not both. The builder manages `.build-venv`, installs pinned dependencies, runs tests and source smoke checks, packages the app, checks the packaged build, and invokes Inno Setup.

**Keep the window open until completion.** `Tee-Object` saves output already written; it does not keep a build running after PowerShell closes. Each run overwrites `build-log.txt` unless you save a separate copy first.

Successful version 2.2.0 output:

```text
SkyHydrate_V2_2_Installer\installer-output\SkyHydrate-Setup-2.2.0-x64.exe
```

The full build also creates a SHA-256 sidecar. Direct ISCC compilation does not run that checksum step.

See the [installer README](SkyHydrate_V2_2_Installer/README.md) for patching, script-only compilation and output-folder details.

## Tests and release status

From the installer project folder with `.venv` activated:

```powershell
python -m unittest discover -s tests
python main.py --self-test build/source-smoke.json
```

For the tested 2.2.0 revision, **41 source tests passed**, the Windows packaged smoke report returned `passed: true`, and the Windows installer compiler reported **Successful compile**.

These results do not prove every behaviour on every PC. Before sharing a new build, install it and check reminder buttons, desktop interaction, audible sound fades, CSV/history persistence, quit/restart, startup at sign-in and uninstall/reinstall. If possible, test on another Windows x64 PC without Python or Excel.

### Latest fixes included

- Explicit 3D camera assignment and guarded position projection.
- Readable settings/history text and corrected banner interaction.
- CSV access without Excel and pending-history retry support.
- Smooth sound fades and integer-compatible `QSoundEffect` loop setup.
- Airplane colour and banner button/stripe accent settings.
- Packaged `QQuickWindow` frame capture and explicit 3D asset importer collection.
- Correct Pascal comment syntax in the Inno Setup script.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| No visible app after launch | Look in the tray/hidden-icons area; another copy may already be running. |
| No automatic reminder | Check pause, quiet mode, idle state, interval and fullscreen protection. |
| No sound | Check app sound settings, quiet mode and the Windows volume mixer; test a flight. |
| Workbook is not updating | Open the app’s live history location, not the project’s blank template; close any program locking the workbook. Check CSV and pending entries. |
| Packaged 3D model fails | Keep the complete `dist/SkyHydrate` folder and importer plugins; rebuild from the corrected packaging source. |
| Smoke screenshot has no banner | The PNG captures the visual plane window; the banner is a separate window. |
| Build fails | Keep the log and source/packaged smoke reports; do not bypass failed checks. |

Build diagnostics are in the installer project:

```text
build-log.txt
build\source-smoke.json
build\packaged-smoke.json
```

Installed runtime errors are logged at `%LOCALAPPDATA%\SkyHydrate\SkyHydrate.log`. Review diagnostic files for personal paths before sharing publicly.

## Documentation

- [Complete guide — PDF](Documents/SkyHydrate_Complete_Guide.pdf)
- [Complete guide — Word](Documents/SkyHydrate_Complete_Guide.docx)
- [Update and troubleshooting — PDF](Documents/SkyHydrate_Update_Troubleshooting.pdf)
- [Update and troubleshooting — Word](Documents/SkyHydrate_Update_Troubleshooting.docx)

## Source vs. release downloads

Commit source, assets, tests, requirements, documentation and packaging scripts. Keep `.venv/`, `.build-venv/`, `__pycache__/`, `build/`, `dist/`, `installer-output/`, logs and personal data out of Git.

Attach the compiled setup EXE to **GitHub Releases**. Ignoring `installer-output/` does not delete it or prevent a manual release upload. Friends download the setup EXE; developers use the source.

## Third-party notices

Read [THIRD_PARTY_NOTICES.md](SkyHydrate_V2_2_Installer/THIRD_PARTY_NOTICES.md) before redistribution, and retain applicable notices for dependencies and assets. This README does not grant a software licence or certify redistribution compliance.
