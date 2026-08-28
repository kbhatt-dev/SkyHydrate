# Installer build fix — packaged model and frame capture

Your supplied Windows log showed that the application EXE was built successfully, but the required packaged check failed before Inno Setup ran. It reported both a missing `QWindow.grabWindow` method and failure to load the painted GLB (`Unsupported: Unknown error`).

This update explicitly imports/wraps `QQuickWindow` before frame capture and explicitly collects the Qt `assetimporters` plugin binaries (including dependency scanning). The latter addresses a likely missing-plugin/dependency cause; the new Windows reports will confirm it. The build check is NOT bypassed.

## Apply this patch

Quit any running SkyHydrate EXE. Copy the contents of this ZIP's `SkyHydrate_V2_2_Installer` folder into your existing project folder, replacing matching files. Keep your `.build-venv`; you do not need to reinstall Inno Setup. Do not put these source files inside `dist` or `build`.

The changed build/runtime source files are:

- `main.py`
- `frozen_smoke.py`
- `packaging/SkyHydrate.spec`
- `tools/build_windows.py`

A regression test and documentation are also included. The normal reminder, sound, colour and history behaviours are unchanged.

Then run from your project folder:

```powershell
python tools\build_windows.py 2>&1 | Tee-Object -FilePath build-log.txt
```

The script now checks the source environment first, then the packaged EXE. Both original and recoloured models must load; missing importers or failed frame captures still block the installer. If another failure occurs, share `build-log.txt`, `build\source-smoke.json` and `build\packaged-smoke.json` (whichever exist). Reports now include Qt plugin paths, importer files, wrapper type and separate failure details.

**Validation:** 41 source tests passed; Python syntax and spec syntax checked. This corrected version has not yet been rebuilt or run on Windows here. No installer EXE is included or claimed complete.

---

# SkyHydrate 2.2 — Windows installer build project

**This download is a build project, not a compiled installer.** The Windows `.exe` must be built on Windows. Compilation, installation, sign-in startup and uninstallation have not been run in the Linux preparation environment.

## Build the installer on your PC

1. Quit all running SkyHydrate copies from the tray. Extract this full ZIP into a new folder. Keep the folder structure intact; do not just copy `main.py`.
2. You already use Python 3.12. Confirm it is x64: `python -c "import sys, sysconfig; print(sys.version, sysconfig.get_platform())"` should show Python 3.12 and `win-amd64`.
3. Install the Inno Setup compiler once from its official distribution:

```powershell
winget install --id JRSoftware.InnoSetup -e -s winget
```

Alternatively install Inno Setup 6 from [the official download page](https://jrsoftware.org/isdl.php).

4. Double-click **BUILD_INSTALLER.bat**. You can also run it from your existing PowerShell window:

```powershell
.\BUILD_INSTALLER.bat
```

The script creates an isolated `.build-venv`, downloads the pinned dependencies, runs tests, packages Python/Qt and all assets, then launches a short silent test flight using temporary data. It compiles the installer only if those checks succeed. Internet access and enough free space for Python/Qt are required for building. No system Python packages are replaced.

After a successful build, the installer will be:

```text
installer-output\SkyHydrate-Setup-2.2.0-x64.exe
```

Double-click that file to install. The installed app needs **no Python, pip or Excel installation**. This build kit targets Windows x64; it is not an ARM64-native build.

## What the installer is configured to do

- Install for the current user in `%LOCALAPPDATA%\Programs\SkyHydrate`.
- Add **Start menu → SkyHydrate** and, if selected, a desktop shortcut.
- Run as a tray app without a terminal window.
- Preserve existing history, CSV exports, colours and preferences.
- Keep sign-in startup **off for new users**, unless enabled in the app. If startup was already enabled in your source version, update its path to the installed EXE.
- Offer uninstall through Windows Installed apps. Uninstall removes this installed copy's startup entry, but intentionally keeps personal hydration data/settings.

## Enable Windows startup

Open SkyHydrate → tray → Settings → check **Launch with Windows** → Save settings.

It starts at your **next Windows sign-in**, not before you log in. Disabling the option removes the app's Run entry. If Windows Settings/Task Manager has separately disabled SkyHydrate in Startup apps, re-enable it there if you want automatic startup; the app does not override that OS choice.

## Quit, hide and restart

| Action | Result |
| --- | --- |
| Close Settings or History | Only that dialog closes; reminders keep running. |
| Click DRANK IT or Snooze | The current banner leaves; the app remains in the tray. |
| Choose Quit SkyHydrate from the tray | The process stops, the icon disappears and reminders stop. Your data/settings remain. |
| Open SkyHydrate from Start menu or desktop | Restarts it immediately. It may be under the hidden-icons arrow near the clock. |
| Sign out/restart Windows with startup enabled | Starts again at the next sign-in. Quit does not clear that preference. |

If already running, opening another copy shows a message pointing you to its tray icon. The app does not automatically relaunch itself immediately after Quit.

## Validation and release status

- Existing feature tests plus six startup tests run in the preparation environment.
- Python syntax, QML lint and installer/source configuration checks are performed here.
- Windows build script verifies PE headers, runs the packaged app against temporary settings/history, loads a recoloured GLB and captures a frame. Results appear in `build\packaged-smoke.json` and `.png` on YOUR PC after the build.
- You still need the install/uninstall, sign-in and audible-sound checks in `WINDOWS_ACCEPTANCE.md`.
- The EXE/installer are **unsigned**. They may show an unknown-publisher or reputation warning. Signing is not included. Do not disable Windows security tools to make a build run.
- Dependency licence/source notices are in `THIRD_PARTY_NOTICES.md`; review these before public distribution. This is a personal installer build kit, not a signed or certified release.

For errors, keep the build window text and `build\packaged-smoke.json`. Installed runtime errors are logged to `%LOCALAPPDATA%\SkyHydrate\SkyHydrate.log`.

## Sources

[PyInstaller platform requirements](https://www.pyinstaller.org/), [Qt deployment with PyInstaller](https://doc.qt.io/qtforpython-6/deployment/deployment-pyinstaller.html), [Inno Setup downloads](https://jrsoftware.org/isdl.php).
