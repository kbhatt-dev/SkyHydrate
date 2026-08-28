# SkyHydrate 2.2.0 — Windows installer project

This folder contains the **runnable application source and Windows build configuration**. It can be used for source development without creating an EXE, or to package the application for people who do not have Python installed.

For features and everyday use, see the [repository README](../README.md).

## Build status

For the corrected 2.2.0 revision:

- 41 source tests passed.
- The Windows packaged smoke report returned `passed: true`.
- Inno Setup reported **Successful compile** and created `SkyHydrate-Setup-2.2.0-x64.exe` on the maintainer’s PC.

Installer generation is confirmed; installation, audible audio, startup and uninstall behaviour require manual acceptance testing for each release. Do not treat old test results as verification of future changes.

## Requirements

**For development/building:** Windows, Python 3.12 x64, Inno Setup 6 for installer compilation, internet access for dependency installation, and enough free disk space for Python/Qt and generated outputs.

**For installed users:** a compatible Windows x64 PC. Python, pip, Excel and a terminal are not required. This is not a macOS, Linux or ARM64-native build. The installer is unsigned.

## Run source without building

Open PowerShell in this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Quit any running installed/source copy first. For subsequent runs, activate the existing `.venv` and run `python main.py`. Reinstall requirements when they change, not on every launch.

## Create an installer

### First-time preparation

Extract the complete project ZIP, preserving its folder structure. Confirm Python:

```powershell
python -c "import sys, sysconfig; print(sys.version, sysconfig.get_platform())"
```

The build script expects Python 3.12 and `win-amd64`. Install Inno Setup once if necessary:

```powershell
winget install --id JRSoftware.InnoSetup -e -s winget
```

### Build

Quit SkyHydrate and double-click **`BUILD_INSTALLER.bat`**.

Or run from this folder to retain a log:

```powershell
python tools\build_windows.py 2>&1 | Tee-Object -FilePath build-log.txt
```

The builder:

1. Finds the installer compiler and checks the Python platform.
2. Creates/reuses `.build-venv` and installs pinned build requirements.
3. Runs source tests and a source smoke check.
4. Packages the application with PyInstaller, including assets and Qt importer plugins.
5. Runs a packaged smoke check.
6. Compiles the installer and writes a SHA-256 sidecar.

Keep the window open until completion. The log preserves output already written, but does not allow the build to continue after the terminal closes. Copy an existing log before rerunning if you need to retain it.

### Output folders

| Path | Purpose |
| --- | --- |
| `.venv/` | Optional environment for source development. |
| `.build-venv/` | Environment managed by the builder. |
| `build/` | Intermediate build files and smoke-test reports. |
| `dist/SkyHydrate/` | Complete packaged application folder. |
| `installer-output/` | Finished installer and full-build checksum output. |

After success:

```powershell
.\installer-output\SkyHydrate-Setup-2.2.0-x64.exe
```

Do not run build intermediates as the app. For a packaged app test, run `dist\SkyHydrate\SkyHydrate.exe` with its entire folder intact, including `_internal`. Do not distribute that executable alone.

## Apply an application or packaging update

Use a **full rebuild** after changing Python, QML, models, audio, requirements or PyInstaller configuration.

1. Quit all SkyHydrate copies and back up any local source edits.
2. Extract the patch separately.
3. Copy the included project folder’s contents into this folder, replacing matching source files. Do **not** put the patch inside `dist` or `build`.
4. Keep `.build-venv`; the build script manages dependencies.
5. Run the full logged build:

```powershell
python tools\build_windows.py 2>&1 | Tee-Object -FilePath build-log.txt
```

When successful, quit the app, run the new installer, open the installed copy, and test the change. Keep the previous installer until verification is complete.

## Recompile only the installer script

Use this shortcut **only if `packaging/SkyHydrate.iss` changed and `dist/SkyHydrate` already contains the correct tested app**. It does not rebuild application code or assets.

1. Extract the patch ZIP separately.
2. Replace only `packaging/SkyHydrate.iss`.
3. Keep `dist` intact.
4. From this folder, run the compiler:

```powershell
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" ".\packaging\SkyHydrate.iss"
```

This path matches the compiler used successfully on the maintainer’s PC. If installed elsewhere, substitute the actual `ISCC.exe` path.

Wait for **Successful compile**. The version 2.2.0 result is:

```text
installer-output\SkyHydrate-Setup-2.2.0-x64.exe
```

Direct ISCC compilation does not regenerate the full-build checksum sidecar. Do not publish a stale checksum beside a newly compiled installer.

## Installer behaviour

- Installs for the current user under `%LOCALAPPDATA%\Programs\SkyHydrate`.
- Creates a Start menu shortcut and offers an optional desktop shortcut.
- Bundles Python and application dependencies.
- Keeps personal history/preferences under `%LOCALAPPDATA%\SkyHydrate`.
- Leaves startup off for fresh users until they enable **Launch with Windows**.
- Migrates an existing startup opt-in to the installed executable.
- Offers uninstall through Windows Installed apps, while preserving personal data.

Enable startup from the installed app. It takes effect at Windows sign-in. Quit stops reminders and removes the tray icon without clearing the startup preference. Reopen from Start or the desktop shortcut.

## Verify before sharing

From this folder with a development environment active:

```powershell
python -m unittest discover -s tests
python main.py --self-test build/source-smoke.json
```

The full builder performs its own source and packaged checks. Manual checks are still needed:

- Install and launch from the Start menu.
- Check plane/banner rendering, colours and clicks in other applications.
- Test DRANK IT and all snooze buttons.
- Listen to entry and exit sound fades.
- Confirm history and CSV persistence after restart.
- Check startup enabled/disabled across sign-out and sign-in.
- Verify Quit and manual restart.
- Back up data, then test uninstall/reinstall.
- If possible, test on a Windows x64 PC without Python or Excel.

See [WINDOWS_ACCEPTANCE.md](WINDOWS_ACCEPTANCE.md) for the project checklist.

## Troubleshooting

If a build fails, retain its final error lines and whichever reports exist:

```text
build-log.txt
build\source-smoke.json
build\packaged-smoke.json
```

Do not bypass failed checks. Inspect logs for personal information before sharing publicly.

| Symptom | Guidance |
| --- | --- |
| `QWindow` frame-capture error | Use the corrected `main.py` and `frozen_smoke.py`, then rebuild. |
| Packaged model/importer failure | Use the corrected `packaging/SkyHydrate.spec`, which collects `assetimporters`; rebuild the whole app. |
| Plane visible but banner absent in smoke PNG | The capture is of the visual window only. The banner is a separate top-level window. |
| Inno error at the final comment in `[Code]` | Use the corrected ISS: Pascal comments use `//`, not an ordinary ISS semicolon comment. |
| Installer-only build packages old behaviour | Rebuild `dist` using the full builder; ISCC packages existing files. |
| No visible app | Check the system tray and whether another copy is running. |

Runtime log: `%LOCALAPPDATA%\SkyHydrate\SkyHydrate.log`.

## Versioning and distribution

For a future release, update version metadata consistently in `packaging/SkyHydrate.iss`, `packaging/version_info.txt`, and the versioned installer filename expected by `tools/build_windows.py`. Update release documentation too. Rebuild and test the exact source you tag.

Commit the application, assets, tests, requirements and build configuration. Do not commit generated environments, caches, `build`, `dist`, `installer-output`, logs or personal data.

Attach the finished setup EXE to **GitHub Releases**, rather than ordinary Git history. The setup filename above is specific to version 2.2.0; use the corresponding filename for later releases.

## Guides and notices

- [Complete guide — PDF](../Documents/SkyHydrate_Complete_Guide.pdf)
- [Complete guide — Word](../Documents/SkyHydrate_Complete_Guide.docx)
- [Update/troubleshooting — PDF](../Documents/SkyHydrate_Update_Troubleshooting.pdf)
- [Update/troubleshooting — Word](../Documents/SkyHydrate_Update_Troubleshooting.docx)
- [Quick user guide](USER_GUIDE.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)

Retain applicable third-party notices and review dependency/asset redistribution requirements. The build is unsigned; do not disable Windows security tools to run it. No public release upload or installation on a recipient’s PC is implied by a successful compile.
