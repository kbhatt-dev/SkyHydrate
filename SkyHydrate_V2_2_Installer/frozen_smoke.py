"""Windows packaged-app check using temporary data; never changes real user history."""
import json
import os
import tempfile
import traceback
from pathlib import Path


def quick_window(root, quick_type, get_pointer, wrap):
    """Use a concrete QQuickWindow wrapper, never assume QWindow has grabWindow."""
    if isinstance(root, quick_type):
        return root
    if not root.inherits('QQuickWindow'):
        raise TypeError(f'Expected a QQuickWindow, got {type(root).__name__}')
    result = wrap(get_pointer(root)[0], quick_type)
    if not isinstance(result, quick_type):
        raise TypeError('Could not wrap the QML root as QQuickWindow')
    return result


def importer_inventory(search_paths):
    files = set()
    for base in search_paths:
        directory = Path(base) / 'assetimporters'
        if directory.is_dir():
            files.update(str(p.resolve()) for p in directory.iterdir()
                         if p.is_file() and (p.suffix.lower() in ('.dll', '.dylib', '.so')))
    return sorted(files)


def run_smoke_check(module, report_path):
    from PySide6.QtCore import (QSettings, QTimer, QUrl, qInstallMessageHandler,
                               QCoreApplication, QLibraryInfo, QPluginLoader)
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuick import QQuickWindow  # Import before engine/root construction.
    from PySide6.QtWidgets import QApplication
    from shiboken6 import getCppPointer, wrapInstance
    report_path = Path(report_path).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    result = {'passed': False, 'checks': {}, 'messages': [], 'errors': []}
    old_local = os.environ.get('LOCALAPPDATA')
    controller = None
    app = None
    engine = None
    handler = lambda kind, context, message: result['messages'].append(str(message))
    old_handler = qInstallMessageHandler(handler)
    try:
        with tempfile.TemporaryDirectory(prefix='skyhydrate-smoke-') as temp:
            os.environ['LOCALAPPDATA'] = temp
            QSettings.setDefaultFormat(QSettings.IniFormat)
            QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, temp)
            app = QApplication([])
            app.setQuitOnLastWindowClosed(False)
            plugin_paths = QCoreApplication.libraryPaths()
            plugin_paths.append(QLibraryInfo.path(QLibraryInfo.PluginsPath))
            result['qt_plugin_paths'] = list(dict.fromkeys(plugin_paths))
            result['asset_importer_files'] = importer_inventory(result['qt_plugin_paths'])
            result['checks']['asset_importer_present'] = bool(result['asset_importer_files'])
            root_dir = Path(module.__file__).resolve().parent
            controller = module.Controller(app, root_dir)
            controller.timer.stop()
            controller.history_retry.stop()
            controller.tray.hide()
            controller.sound_enabled = False
            controller._animation_enabled = False
            result['checks']['audio_constructor'] = True
            settings_dialog = module.SettingsDialog(controller)
            history_dialog = module.HistoryDialog(controller)
            result['checks']['settings_and_history_dialogs'] = True
            settings_dialog.close()
            history_dialog.close()
            controller.history.append_completed(45, 0, 'top', 0)
            result['checks']['csv'] = controller.history.csv_path.exists()
            model = module.paint_model(root_dir / 'assets' / 'skyhydrate_plane_v13.glb',
                                       '#2266cc', Path(temp) / 'paint')
            engine = QQmlApplicationEngine()
            engine.rootContext().setContextProperty('controller', controller)
            engine.load(QUrl.fromLocalFile(str(root_dir / 'Main.qml')))
            if not engine.rootObjects():
                raise RuntimeError('QML could not load')
            root_object = engine.rootObjects()[0]
            root = quick_window(root_object, QQuickWindow, getCppPointer, wrapInstance)
            result['root_wrapper'] = type(root).__name__
            result['checks']['qml'] = True
            root_object.showReminder()

            def finish():
                try:
                    result['checks']['painted_model_loaded'] = bool(root_object.property('modelLoaded'))
                    result['model_error'] = str(root_object.property('modelLoadError') or '')
                    # A capture failure must not hide the model/importer diagnostics.
                    try:
                        frame = root.grabWindow()
                        result['checks']['render_frame'] = not frame.isNull()
                        if not frame.isNull():
                            frame.save(str(report_path.with_suffix('.png')))
                    except Exception:
                        result['checks']['render_frame'] = False
                        result['errors'].append(traceback.format_exc())
                    result['audio_status'] = str(controller.plane_audio.effect.status())
                    result['checks']['qml_runtime_errors'] = not any(
                        marker in msg for msg in result['messages']
                        for marker in ('ReferenceError:', 'TypeError:', 'Cannot resolve view position'))
                    if not result['checks']['painted_model_loaded']:
                        diagnostics = []
                        for path in result['asset_importer_files']:
                            plugin = QPluginLoader(path)
                            loaded = plugin.load()
                            diagnostics.append({'path': path, 'loadable': loaded,
                                                'error': plugin.errorString()})
                        result['importer_diagnostics'] = diagnostics
                    result['passed'] = all(result['checks'].values()) and not result['errors']
                except Exception:
                    result['errors'].append(traceback.format_exc())
                finally:
                    root.hide()
                    controller.plane_audio.shutdown()
                    app.quit()

            def check_original_then_paint():
                try:
                    result['checks']['original_model_loaded'] = bool(root_object.property('modelLoaded'))
                    result['original_model_error'] = str(root_object.property('modelLoadError') or '')
                    controller._plane_model_source = QUrl.fromLocalFile(str(model))
                    root_object.showReminder()
                    QTimer.singleShot(2000, finish)
                except Exception:
                    result['errors'].append(traceback.format_exc())
                    finish()

            QTimer.singleShot(2000, check_original_then_paint)
            app.exec()
            controller.plane_audio.shutdown()
            engine.deleteLater()
            app.processEvents()
    except Exception:
        result['errors'].append(traceback.format_exc())
    finally:
        if controller is not None:
            controller.plane_audio.shutdown()
            controller.tray.hide()
        qInstallMessageHandler(old_handler)
        if old_local is None:
            os.environ.pop('LOCALAPPDATA', None)
        else:
            os.environ['LOCALAPPDATA'] = old_local
        report_path.write_text(json.dumps(result, indent=2), encoding='utf-8')
    return 0 if result['passed'] else 1
