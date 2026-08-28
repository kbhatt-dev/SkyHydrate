# SkyHydrate V2.1.8 — banner accent colour only

Quit the app and replace `main.py`, `Main.qml` and `appearance.py` from this archive. No reinstall is required.

In Settings, **Button + stripe colour** now changes only the DRANK IT button background and the vertical stripe at the left of the banner. The banner body always stays cream, its text stays dark, and the snooze buttons keep their existing light-grey design. Button text automatically adjusts for contrast. A pressed outline provides click feedback without making the chosen colour unreadable.

**Flight colour** is unchanged. **Reset colours** restores the red plane and blue accents. Click Save settings; colours apply on the next reminder and persist across restarts. The previous banner-body colour setting is deliberately ignored, so an old cream/body choice does not become the button colour. The new accent choice starts blue.

All other behaviour, including smooth sound, CSV history and mouse handling, is unchanged. Python compilation, QML lint and the existing regression tests were run; Windows rendering still requires a visual check on your PC.

---

# SkyHydrate V2.1.7 — audio startup compatibility fix

Quit the app and replace only `plane_audio.py` with the copy in this archive. This fixes the startup TypeError by passing `QSoundEffect.Loop.Infinite.value` (an integer) to `setLoopCount`, instead of the enum object. No dependency reinstall is needed; colours, sound behaviour, settings and history are unchanged.

The regression test now exercises the audio constructor against a strict integer-only loop-count boundary. It does not substitute for testing the real Windows audio backend.

---

# SkyHydrate V2.1.6 — flight and banner colours

## Update from V2.1.5

Quit SkyHydrate, then copy `main.py`, `Main.qml` and the new `appearance.py` from this archive into your project. All prior sound/CSV fixes are included in this full archive. No new dependencies are needed.

## Choose your colours

1. Open **tray → Settings**.
2. Click **Flight colour** to choose any solid colour in the colour picker.
3. Optionally choose **Banner colour**. Text automatically switches to a readable colour; the existing action-button colours stay unchanged.
4. Click **Save settings**, then **Test flight now**. If a reminder is already visible, the saved colours apply to the next reminder, not the current pass.

Colour buttons show a swatch and hex value. **Reset colours** restores the original red airplane and cream banner; click Save settings to apply. Cancel discards unsaved choices. Both colours are retained after restarting.

Paint changes affect the fuselage, nose, main wings and tail, with lighter/darker shading preserved. Windows, metal trim, white stripes, wheels and propeller are not recoloured. The original asset is never overwritten: custom variants are cached locally under `%LOCALAPPDATA%\SkyHydrate\plane_colours`. If a custom model cannot be generated, a warning is shown instead of pretending the colour was saved.

Flight movement, timing, sounds, buttons and hydration data are unchanged. Six additional tests cover GLB structure, paint-only byte changes, original-asset preservation, caching, colour validation and banner text contrast. Windows colour-picker interaction and rendered paint still need verification on the target PC.

---

# SkyHydrate V2.1.5 — smooth flight audio only

This update changes only audio playback and its synchronization. Flight timings, pauses, controls, settings and CSV/history behaviour are unchanged.

## Update from V2.1.4

Quit the app, then copy these files from this archive into the same locations in your project:

- `main.py`
- `Main.qml`
- `plane_audio.py` (new)
- `assets/propeller_loop.wav` (new)

Run `python main.py` again. Qt Multimedia is included in the existing PySide6 requirement; no extra pip package is required.

## Audio behaviour

Entrance audio begins softly as the plane becomes visible, rather than playing out before it appears. It eases down for the existing quiet flight pauses. Automatic departures and button-triggered exits fade with the aircraft's visible position. Playback uses one reusable looping engine tone and a smooth volume envelope; it does not restart abruptly on dismissal or stop at full volume when the window hides. Quiet mode and sound-off still suppress automatic audio. Explicit Test airplane sound retains its four-second preview with soft attack/release.

The loop has no amplitude discontinuity at its boundary. Volume/envelope behaviour is covered by five additional automated tests. Audible playback and device behaviour still require listening on the Windows PC; they were not verified here.

---

# SkyHydrate V2.1.4 — automatic CSV history

**Excel does not need to be installed.** History remains visible in the app, and CSV files are generated automatically from all existing and new completions.

## Update from V2.1.3

Quit SkyHydrate, replace `main.py` and `history.py` with the versions in this archive, and restart. No new dependencies are needed. Keep your existing `Main.qml`, or use the copy in this full archive (it includes the previous camera and exit-sound fixes).

Open **tray → Hydration history → Open CSV in Notepad**. This explicitly starts Notepad, so it works without a CSV file association. Use **Open history folder** for both exports:

- `%LOCALAPPDATA%\SkyHydrate\SkyHydrate_Hydration_History.csv`: complete log, including date, time, completion count, interval, snooze, position, pattern and notes.
- `%LOCALAPPDATA%\SkyHydrate\SkyHydrate_Daily_Summary.csv`: daily counts and streak markers.

CSV is plain text with comma-separated columns. Each export has one header row. Dates use YYYY-MM-DD. Reopen the file to see new entries; Notepad may continue showing an older snapshot. CSV files are regenerated exports, so edits to them are not imported into history and will be overwritten. Existing workbook history and pending completions are retained. The app still maintains its XLSX backup using Python; this does not require Microsoft Excel.

Exports refresh on startup and after each completed reminder. If an export is locked, the completion remains saved and the export retries every 10 seconds. Pending workbook entries are included in the CSV without duplication. The history dialog shows export errors rather than claiming the CSV is current.

CSV checks cover existing-data export, new completion/summary, pending entries while the workbook is locked, CSV-lock recovery, and quoted notes. Windows Notepad launch must still be checked on the target PC.

---

## Previous updates — V2.1.3 departure sound

V2.1.3 plays the same propeller sound on animated departure after DRANK IT or Snooze, and at the start of each automatic departure. Sound OFF and Quiet mode still suppress it. Static reminders disappear silently because there is no exit animation. To update V2.1.2, quit the app and replace only `Main.qml`.

V2.1.2 assigns explicit text colours to labels, checkbox captions, editable fields, dropdown lists, history cards and the history table, preventing white text on light backgrounds with Windows dark themes. The history table is read-only. To update, quit the app and replace `main.py` and `Main.qml` from this archive.

Quiet mode holds new reminders and automatic audio but keeps counting active time. When switched off, a due reminder can appear on the next timer tick (subject to idle/fullscreen protection). It does not dismiss a banner already visible. Pause reminders stops timer advancement as well.

V2.1.1 explicitly assigns the View3D camera and defers tail projection until the view finishes construction. To update V2.1, quit the app and replace only `Main.qml` with the version in this archive; no dependency or history changes are needed.

Windows 10/11 desktop application. Python 3.12 recommended.

## Start the updated project

1. Quit the OLD SkyHydrate from its system tray menu first. The old version does not participate in the new single-instance lock.
2. Extract this ZIP to a new folder (for example `C:\SkyHydrate_V2_1`). Do not run inside the ZIP.
3. Double-click `install.bat` once, then `run.bat`.
4. Right-click the water-drop tray icon → **Test flight now**.
5. In Settings, use **Test airplane sound**. Sound is enabled once when upgrading to V2.1. Quiet mode still suppresses automatic audio; turn it off to hear flight sounds.
6. Turn **Test mode** OFF for normal reminders. Existing settings/history are retained; a fresh installation defaults to 45 minutes with test mode off.
7. If Launch with Windows was enabled in the old folder, save Settings once to update its startup path to this folder.

## What changed

- **Desktop clicks:** the fullscreen visual window is explicitly input-transparent and cannot take keyboard focus. A separate small window holds the clickable banner. Other applications remain usable outside the banner, including beneath the airplane and rope.
- **Flight:** 8.5-second entrance, 5.5-second pause, 4.5-second gentle movement, 7.5-second pause, 8.5-second departure, then a 1-second offscreen gap. Three mild paths alternate directions only while offscreen. Hovering over the banner pauses motion; completing/snoozing exits in the current direction. Smaller displays scale the assembly down.
- **Buttons:** DRANK IT plus direct **5 min / 10 min / 15 min** snooze buttons. No popup menu to move offscreen or steal clicks. Snooze expiration no longer adds another full reminder interval.
- **Rope:** tail position is projected from the actual 3D model and camera. A continuous tow line splits toward both banner eyelets. Attachment follows pitch, bank, direction and banner movement.
- **Propeller:** fixed model-space position and blade dimensions; the previous added propeller was far outside the airplane.
- **Audio:** bundled four-second synthesized propeller WAV, played asynchronously at entrance and animated departure. No system beep, download, codec or additional package required. Animated dismissal restarts the effect for departure; audio stops when exit finishes, or on quiet mode, sound disable or quit. It is an effect, not a recording of a real aircraft.
- **History:** completion first saves to a local recovery journal, then the Excel workbook. When Excel locks the workbook, pending completions retry every 10 seconds and after restart; event IDs prevent duplicates after a partially completed save. History counts include pending entries. If even the journal cannot save, the reminder remains available and shows an error.
- **Settings / tray:** corrected the settings dialog's missing property references and retained menu ownership so the sound/animation controls remain accessible.
- **Single instance:** prevents two V2.1 copies from writing history at once.

## Which Excel file updates?

The bundled `hydration_history_template.xlsx` is a BLANK TEMPLATE and intentionally stays blank.

Your live workbook is:

`%LOCALAPPDATA%\SkyHydrate\SkyHydrate_Hydration_History.xlsx`

Open the history folder through **tray → Hydration history → Open history folder** to find the workbook and CSV exports. DRANK IT adds a completion; snoozing does not. Daily totals count completed reminders, not measured millilitres.

Close the workbook after viewing it. Excel can prevent writing while it is open. Close it, wait up to 10 seconds, and reopen it to see synced entries. Do not delete the `.pending.json` file if it contains unsynced completions. Existing workbook rows and notes are preserved. There is no SQL database, account or cloud sync.

## Manual setup (alternative)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Verification and limits

Automated Excel recovery and controller-method tests are included:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Python compilation and QML lint were checked. QML lint reports expected context-property warnings for the Python-injected `controller`. Windows desktop clicks, live rendering, scaling and audible playback still require the manual checks in `TEST_GUIDE.md`. The build environment lacked the graphics runtime needed to launch the widget; this is not a Windows-tested binary release.
