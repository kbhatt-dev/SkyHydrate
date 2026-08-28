# Windows acceptance checks

Quit all old SkyHydrate copies first. Start V2.1 and choose Test flight now.

1. **Clicks / focus:** keep Notepad and a browser open. Type before the reminder appears. Continue typing as it enters; click and scroll in other applications, including underneath the plane and rope. Only the small banner should intercept clicks. Try each banner button on separate flights.
2. **Motion:** allow at least three complete passes. Check both directions, two pauses, smooth entrance/departure, and no visible direction reversal. Hover over the banner while moving: it should pause. Click DRANK IT while hovered: it should leave without getting stuck. Try Test flight now during exit: no overlapping flight should start.
3. **Rope:** inspect left and right passes at both pauses. Rope must meet the plane tail and banner edge without a floating gap or clipped middle section. Check at 100%, 125% and 150% Windows display scaling.
4. **Audio:** Settings → Test airplane sound. Expect a four-second engine/propeller effect. Check Windows Volume Mixer, output device and app volume if silent. With automatic sound ON and Quiet mode OFF, test a new flight. With sound OFF or Quiet mode ON, test again: automatic audio should be silent. Explicit Test airplane sound intentionally ignores those toggles.
5. **History:** click DRANK IT once. Tray → Hydration history should increase Today by one. Open the live Excel file from that dialog: both Hydration Log and Daily Summary should increase. The template in the project folder should NOT change.
6. **Excel lock:** leave the live workbook open in Excel. Complete two more reminders. Expect queued-save notification and the history count to include those completions. Close Excel, wait 10 seconds, reopen it: exactly two new rows should appear. Repeat, but quit/restart SkyHydrate before closing Excel; queued records must still sync once.
7. **Snooze:** with Test mode ON, press 5 min. After exit, the test snooze is 15 active seconds; the reminder should return without another 30-second interval. No history entry until DRANK IT. The eventual row should record Snooze Used = 5. In normal mode buttons mean their actual minutes of active time.
8. **Static / positions:** turn animation OFF and trigger a reminder; controls must work without motion. Test Top, Middle and Bottom; try a small display. Return to animation ON.
9. **Existing data / settings:** prior history rows should still exist. Turn Test mode OFF before normal use. Save Settings if startup needs to follow the new folder.

## Automated checks performed during this update

- 7 Excel tests: row/summary append, locked-file recovery after restart, post-save crash deduplication, multiple pending entries, journal-write failure, old eight-column workbook compatibility, corrupt-journal preservation.
- 5 controller-method tests: failed save retains reminder, queued save dismisses once with snooze metadata, correct snooze deadline, idle snooze pause, no new flight during exit.
- Python bytecode compilation.
- QML lint: no syntax/type errors; warnings about the Python-injected context property and outer delegate access.
- WAV header/duration and archive integrity checks.

These checks do not substitute for testing the Windows compositor, mouse routing, graphics driver, speakers or actual Excel file locking on the target PC. They were not available in the build environment.

## V2.1.3 departure sound

With animation and sound ON and Quiet mode OFF, test DRANK IT and each snooze button on separate flights: the same entrance sound should restart as the plane leaves and stop when the exit completes. Let an untouched reminder finish its second pause: the automatic departure should also play the sound. Repeat with sound OFF and Quiet mode ON: no automatic sound should play. With animation OFF, dismissal remains silent. Audible Windows playback of this change requires testing on the target PC.

## V2.1.4 CSV checks

Start with existing history. Open tray → Hydration history → Open CSV in Notepad. All previous completions should appear. Complete one reminder, close/reopen Notepad and confirm one new row. Open history folder and inspect SkyHydrate_Daily_Summary.csv; the daily count should increase once. Verify that normal use needs no Excel installation. CSV exports are read-only snapshots of application history, not editable input files.

## V2.1.5 sound-only acceptance check

Keep the same settings. Test an entrance: audio should be silent while the aircraft is far offscreen, then rise as it appears and gently ease down near its first pause. Let a pass leave automatically and check the soft fade. Repeat using DRANK IT and Snooze during entry and during a pause: there should be no sharp audio restart/cut. Quiet mode and sound-off must remain silent. Check both flight directions. The audio can have a short, quiet release after hiding instead of an abrupt stop. Verify the existing settings/history/flight timing remain unchanged.

## V2.1.6 appearance checks

Choose blue flight paint and a dark banner in Settings, save, then Test flight now. Check the body/wings/tail change colour, while windows, metal trim, wheels and stripes are unchanged. Text must remain readable on dark, white and mid-grey banners. Restart and confirm selections persist. Cancel a new colour selection and confirm the saved colours stay unchanged. Reset colours then Save settings must restore red/cream. Saving during a visible reminder should only change the next reminder. Verify the sound fades, mouse clicks and CSV history continue working as before.

## V2.1.8 accent colour checks (supersedes V2.1.6 banner-body behaviour)

Settings → Button + stripe colour → choose purple → Save settings → Test flight now. Only DRANK IT and the left vertical stripe should be purple. The body must stay cream and snooze buttons grey. Try black, white and yellow accents: DRANK IT text must remain readable, including while pressed. Restart and check the saved accent persists. Reset colours and Save must restore blue accents/red plane. An old banner-body colour must not tint the body or become the new accent automatically.
