import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from frozen_smoke import quick_window, importer_inventory
from tools.build_windows import smoke_failure


class PackagedSmokeTests(unittest.TestCase):
    def test_concrete_quick_window_kept(self):
        class QuickWindow:
            pass
        root = QuickWindow()
        get_pointer, wrap = Mock(), Mock()
        self.assertIs(quick_window(root, QuickWindow, get_pointer, wrap), root)
        get_pointer.assert_not_called()
        wrap.assert_not_called()

    def test_base_wrapper_cast_only_when_native_type_matches(self):
        class QuickWindow:
            pass
        root = Mock()
        root.inherits.return_value = True
        concrete = QuickWindow()
        get_pointer, wrap = Mock(return_value=(123,)), Mock(return_value=concrete)
        self.assertIs(quick_window(root, QuickWindow, get_pointer, wrap), concrete)
        root.inherits.assert_called_once_with('QQuickWindow')
        wrap.assert_called_once_with(123, QuickWindow)

    def test_wrong_native_window_type_fails(self):
        root = Mock()
        root.inherits.return_value = False
        wrap = Mock()
        with self.assertRaises(TypeError):
            quick_window(root, type('QuickWindow', (), {}), Mock(), wrap)
        wrap.assert_not_called()

    def test_importer_inventory_checks_actual_plugin_subdirectory(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base/'assetimporters').mkdir()
            plugin = base/'assetimporters'/'assimp.dll'
            plugin.touch()
            (base/'assetimporters'/'README.txt').touch()
            (base/'other.dll').touch()
            self.assertEqual(importer_inventory([temp, temp]), [str(plugin.resolve())])

    def test_both_failure_causes_are_retained(self):
        report = {'passed': False, 'checks': {'qml': True, 'painted_model_loaded': False},
                  'model_error': 'Unsupported: Unknown error',
                  'error': "AttributeError: QWindow has no attribute grabWindow"}
        failure = smoke_failure(report)
        self.assertIn('painted_model_loaded', failure)
        self.assertIn('Unsupported: Unknown error', failure)
        self.assertIn('grabWindow', failure)

    def test_success_flag_cannot_override_failed_checks(self):
        self.assertTrue(smoke_failure({'passed': True, 'checks': {'painted_model_loaded': False}}))
        self.assertTrue(smoke_failure({'passed': True, 'checks': {}}))
        self.assertEqual(smoke_failure({'passed': True, 'checks': {'qml': True}, 'errors': []}), '')

if __name__ == '__main__':
    unittest.main()
