# Build dependency notices and distribution review

This project bundles dependencies when built; the source ZIP itself contains no packaged Python/Qt runtime. Keep upstream copyright/licence files with any distributed build. PyInstaller metadata collection is enabled, but does not by itself establish that every redistribution obligation is satisfied.

Upstream projects and source/licensing information:

- Python: https://www.python.org/psf/license/ and https://github.com/python/cpython
- PySide6/Shiboken and Qt: https://doc.qt.io/qtforpython-6/licenses.html and https://code.qt.io/
- Qt Multimedia's FFmpeg dependencies: https://ffmpeg.org/legal.html and https://ffmpeg.org/download.html
- openpyxl: https://openpyxl.readthedocs.io/ and https://foss.heptapod.net/openpyxl/openpyxl
- et_xmlfile: https://foss.heptapod.net/openpyxl/et_xmlfile
- PyInstaller runtime/bootloader: https://pyinstaller.org/en/stable/license.html and https://github.com/pyinstaller/pyinstaller
- Inno Setup compiler/installer engine: https://jrsoftware.org/isinfo.php and https://github.com/jrsoftware/issrc

The application uses a folder deployment with replaceable Qt DLLs, not a single self-extracting app executable. Do not remove upstream notices or prevent permitted library replacement. Before public redistribution, review the exact versions and bundled components, their source-provision/licence requirements, and any signing/distribution requirements. This document is an inventory and review reminder, not a licence grant or certification of compliance.
