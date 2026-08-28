import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, MagicMock
import startup


class StartupTests(unittest.TestCase):
    def registry(self):
        reg = Mock(HKEY_CURRENT_USER=1, KEY_READ=2, KEY_SET_VALUE=3, REG_SZ=4)
        context = MagicMock()
        context.__enter__.return_value = 'key'
        reg.OpenKey.return_value = context
        reg.CreateKeyEx.return_value = context
        return reg

    def test_installed_command_uses_executable_not_bundle_script(self):
        result = startup.startup_command('C:/My Apps/SkyHydrate.exe', 'ignored.py', True)
        self.assertEqual(result, f'"{Path("C:/My Apps/SkyHydrate.exe")}"')

    def test_source_command_uses_pythonw_when_available(self):
        with tempfile.TemporaryDirectory() as temp:
            executable = Path(temp) / 'python.exe'
            pythonw = Path(temp) / 'pythonw.exe'
            pythonw.touch()
            script = Path(temp) / 'a folder' / 'main.py'
            self.assertEqual(startup.startup_command(executable, script),
                             f'"{pythonw}" "{script.resolve()}"')

    def test_enable_creates_key_and_writes_only_app_value(self):
        reg = self.registry()
        startup.set_enabled(reg, True, '"C:/My Apps/SkyHydrate.exe"')
        reg.CreateKeyEx.assert_called_once_with(1, startup.RUN_KEY, 0, 3)
        reg.SetValueEx.assert_called_once_with('key', 'SkyHydrate', 0, 4,
                                             '"C:/My Apps/SkyHydrate.exe"')

    def test_disable_deletes_only_our_value_and_is_idempotent(self):
        reg = self.registry()
        reg.DeleteValue.side_effect = FileNotFoundError
        startup.set_enabled(reg, False, '')
        reg.DeleteValue.assert_called_once_with('key', 'SkyHydrate')
        reg.SetValueEx.assert_not_called()

    def test_disabled_by_default_and_reads_existing_opt_in(self):
        reg = self.registry()
        reg.OpenKey.side_effect = FileNotFoundError
        self.assertFalse(startup.is_enabled(reg))
        reg.OpenKey.side_effect = None
        reg.QueryValueEx.return_value = ('"C:/SkyHydrate.exe"', 4)
        self.assertTrue(startup.is_enabled(reg))
        reg.QueryValueEx.return_value = ('', 4)
        self.assertFalse(startup.is_enabled(reg))

    def test_registry_failure_is_reported_not_silently_accepted(self):
        reg = self.registry()
        reg.CreateKeyEx.side_effect = PermissionError('blocked')
        with self.assertRaises(PermissionError):
            startup.set_enabled(reg, True, 'SkyHydrate.exe')

if __name__ == '__main__':
    unittest.main()
