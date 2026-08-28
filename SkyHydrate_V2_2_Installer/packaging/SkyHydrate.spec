# PyInstaller onedir bundle: Qt hooks collect QML plugins and native dependencies.
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, copy_metadata
from PyInstaller.utils.hooks.qt import pyside6_library_info

root = Path(SPECPATH).parent
license_data = collect_data_files('PySide6', includes=['**/LICENSE*', '**/COPYING*'])
for package in ('PySide6', 'PySide6_Addons', 'PySide6_Essentials', 'shiboken6', 'openpyxl', 'et_xmlfile'):
    license_data += copy_metadata(package)
# RuntimeLoader discovers its asset importer dynamically. Explicitly collect it
# as a binary so PyInstaller also scans the plugin's dependent DLLs.
asset_importers = pyside6_library_info.collect_plugins('assetimporters')
if not asset_importers:
    raise RuntimeError('Qt assetimporters plugins are missing from the build environment.')
a = Analysis(
    [str(root / 'main.py')],
    pathex=[str(root)],
    binaries=asset_importers,
    datas=[(str(root / 'Main.qml'), '.'),
           (str(root / 'hydration_history_template.xlsx'), '.'),
           (str(root / 'assets'), 'assets'),
           (str(root / 'THIRD_PARTY_NOTICES.md'), '.'),
           (str(root / 'USER_GUIDE.md'), '.'),
           *license_data],
    hiddenimports=['PySide6.QtQuick', 'PySide6.QtQuick3D', 'PySide6.QtOpenGL',
                   'PySide6.QtQml', 'PySide6.QtMultimedia', 'PySide6.QtNetwork',
                   'frozen_smoke'],
    hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=['PyQt5', 'PyQt6', 'PySide2'],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True,
    name='SkyHydrate', debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False,
    icon=str(root / 'assets' / 'skyhydrate.ico'),
    version=str(root / 'packaging' / 'version_info.txt'),
    contents_directory='_internal',
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='SkyHydrate')
