# Checks required before calling the installer complete

These Windows checks have NOT been performed in the preparation environment.

1. Build from a folder containing spaces. BUILD_INSTALLER.bat must complete with a real PE installer and passing `build\packaged-smoke.json`.
2. Quit the source app. Install the setup EXE for the current user. Test the Start menu and desktop shortcuts. No PowerShell/console window should stay open.
3. Check the tray icon (including the hidden-icons arrow), settings/history text, chosen plane/accent colours, button clicks and smooth entrance/exit audio. Confirm other applications remain clickable.
4. Click DRANK IT and open CSV in Notepad. Existing history should still exist and the new row should be added once.
5. Enable Launch with Windows in the app and save. Sign out/in or restart Windows; SkyHydrate should appear in the tray once. Confirm the Run entry points to the installed EXE, not the source project. Disable startup and repeat: it must not launch.
6. Quit from the tray. Confirm the icon and process disappear and no reminders occur. Open from Start: the app should return with history/colours intact. Quit while startup is enabled: it should stay closed now but return at the next sign-in.
7. Close only Settings/History: the tray process should remain. Launch the shortcut twice: there must be only one active app instance.
8. Uninstall from Windows Installed apps after quitting. Shortcuts/program files and this installed copy's Run entry should be removed; `%LOCALAPPDATA%\SkyHydrate` should remain. Reinstall and confirm history survives.
9. On another Windows x64 PC without Python/Excel, install and repeat a flight/audio/CSV check before sharing more widely.

Do not treat source tests, an installer file existing, or a successful packaged smoke test as proof that sign-in startup, speakers or uninstall behaviour were tested.
