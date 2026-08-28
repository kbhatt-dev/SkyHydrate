"""Exercise the actual controller method bodies without a Windows/Qt GUI runtime."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

source = ast.parse((Path(__file__).resolve().parents[1] / 'main.py').read_text())
controller = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == 'Controller')
names = {'tick', 'show_reminder', 'drankIt', 'snoozeFor', 'flightFinished'}
methods = [n for n in controller.body if isinstance(n, ast.FunctionDef) and n.name in names]
for method in methods:
    method.decorator_list = []
cls = ast.ClassDef(name='Logic', bases=[], keywords=[], body=methods, decorator_list=[])
module = ast.fix_missing_locations(ast.Module(body=[cls], type_ignores=[]))
env = dict(get_idle_seconds=lambda: 0, is_foreground_fullscreen=lambda: False,
           QSystemTrayIcon=SimpleNamespace(Warning=1, Information=2), APP_NAME='SkyHydrate')
exec(compile(module, '<controller method bodies>', 'exec'), env)

class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.c = env['Logic']()
        self.c.__dict__.update(paused=False, flight_active=False, reminder_visible=True,
            snooze_remaining=0, active_seconds=0, idle_mode=False, idle_session_max=0,
            quiet_mode=False, fullscreen_protection=True, interval_minutes=45,
            last_snooze_used=10, _reminder_position='top', flight_pattern=2,
            test_mode=False, default_snooze_minutes=10, tray=Mock(), history=Mock(),
            showReminderSignal=Mock(), hideReminderSignal=Mock(), stopPlaneSound=Mock(),
            update_status=Mock(), target_seconds=lambda:2700, idle_threshold=lambda:300,
            long_idle_reset_threshold=lambda:1350)
        env['get_idle_seconds'] = lambda: 0

    def test_failed_save_keeps_reminder_and_counter(self):
        self.c.history.append_completed.side_effect = PermissionError('disk denied')
        self.c.drankIt()
        self.assertTrue(self.c.reminder_visible)
        self.c.hideReminderSignal.emit.assert_not_called()

    def test_pending_save_dismisses_once_and_keeps_snooze_metadata(self):
        self.c.history.append_completed.return_value = False
        self.c.drankIt()
        self.c.drankIt()
        self.c.history.append_completed.assert_called_once_with(interval=45, snooze_used=10,
                                                                position='top', pattern=2)
        self.c.hideReminderSignal.emit.assert_called_once()

    def test_snooze_deadline_shows_without_extra_interval(self):
        self.c.snoozeFor(5)
        self.assertEqual(self.c.snooze_remaining, 300)
        self.c.snooze_remaining = 1
        self.c.tick()
        self.c.showReminderSignal.emit.assert_called_once()

    def test_idle_does_not_count_toward_snooze(self):
        self.c.snooze_remaining = 20
        env['get_idle_seconds'] = lambda: 600
        self.c.tick()
        self.assertEqual(self.c.snooze_remaining, 20)

    def test_new_flight_blocked_until_exit_finishes(self):
        self.c.reminder_visible = False
        self.c.flight_active = True
        self.c.show_reminder()
        self.c.showReminderSignal.emit.assert_not_called()
        self.c.flightFinished()
        self.c.show_reminder()
        self.c.showReminderSignal.emit.assert_called_once()

if __name__ == '__main__':
    unittest.main()
