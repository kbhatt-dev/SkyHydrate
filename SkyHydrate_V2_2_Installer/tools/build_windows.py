"""Build and check the Windows app, then compile its per-user Inno installer."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parents[1]


def find_iscc():
    direct = shutil.which('ISCC.exe')
    if direct:
        return Path(direct)
    bases = [os.environ.get('ProgramFiles(x86)'), os.environ.get('ProgramFiles')]
    local = os.environ.get('LOCALAPPDATA')
    if local:
        bases += [str(Path(local) / 'Programs')]
    for base in filter(None, bases):
        for folder in ('Inno Setup 6', 'Inno Setup 7'):
            candidate = Path(base) / folder / 'ISCC.exe'
            if candidate.exists():
                return candidate
    raise RuntimeError('Inno Setup compiler not found. Install it once with:\n'
                       'winget install --id JRSoftware.InnoSetup -e -s winget\n'
                       'Then run BUILD_INSTALLER.bat again.')


def run(args, timeout=None):
    print('Running:', subprocess.list2cmdline([str(arg) for arg in args]), flush=True)
    subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True, timeout=timeout)


def smoke_failure(report):
    checks = report.get('checks', {})
    failed = [name for name, passed in checks.items() if not passed]
    if report.get('passed') and checks and not failed and not report.get('errors') and not report.get('error'):
        return ''
    parts = ['Failed checks: ' + (', '.join(failed) or 'smoke test did not complete')]
    if report.get('model_error'):
        parts.append('Model: ' + str(report['model_error']))
    errors = list(report.get('errors', []))
    if report.get('error'):
        errors.append(report['error'])
    parts.extend(str(error) for error in errors)
    return '\n'.join(parts)


def run_smoke(command, report):
    report.parent.mkdir(parents=True, exist_ok=True)
    report.unlink(missing_ok=True)
    process_error = None
    try:
        run([*command, '--self-test', report], timeout=45)
    except subprocess.CalledProcessError as exc:
        process_error = exc
    if not report.exists():
        raise RuntimeError(f'App check produced no report: {report}. {process_error or ""}')
    failure = smoke_failure(json.loads(report.read_text(encoding='utf-8')))
    if process_error or failure:
        raise RuntimeError(f'App check failed. Report: {report}\n{failure or process_error}')


def verify_windows_exe(path):
    data = Path(path).read_bytes()
    if data[:2] != b'MZ' or len(data) < 64:
        raise RuntimeError(f'Not a Windows executable: {path}')
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    if data[pe:pe+4] != b'PE\x00\x00':
        raise RuntimeError(f'Invalid PE header: {path}')
    return hashlib.sha256(data).hexdigest()


def main():
    if sys.platform != 'win32' or sysconfig.get_platform() != 'win-amd64':
        raise RuntimeError('Build on Windows with 64-bit x64 Python. This is not a cross-compiler.')
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError('Use Python 3.12 x64 for this pinned build. Run: py -3.12 tools\\build_windows.py')
    iscc = find_iscc()  # Fail before downloading anything if the compiler is absent.
    build_python = ROOT / '.build-venv' / 'Scripts' / 'python.exe'
    if not build_python.exists():
        run([sys.executable, '-m', 'venv', ROOT / '.build-venv'])
    run([build_python, '-m', 'pip', 'install', '-r', ROOT / 'requirements-build.txt'])
    run([build_python, '-m', 'unittest', 'discover', '-s', 'tests', '-v'])
    # Check the actual build environment first, isolating wheel vs. packaging failures.
    run_smoke([build_python, ROOT / 'main.py'], ROOT / 'build' / 'source-smoke.json')
    run([build_python, '-m', 'PyInstaller', '--clean', '--noconfirm',
         '--distpath', ROOT / 'dist', '--workpath', ROOT / 'build',
         ROOT / 'packaging' / 'SkyHydrate.spec'])
    executable = ROOT / 'dist' / 'SkyHydrate' / 'SkyHydrate.exe'
    verify_windows_exe(executable)
    run_smoke([executable], ROOT / 'build' / 'packaged-smoke.json')
    run([iscc, ROOT / 'packaging' / 'SkyHydrate.iss'])
    installer = ROOT / 'installer-output' / 'SkyHydrate-Setup-2.2.0-x64.exe'
    digest = verify_windows_exe(installer)
    checksum = installer.with_suffix('.exe.sha256')
    checksum.write_text(f'{digest}  {installer.name}\n', encoding='ascii')
    print(f'\nInstaller built: {installer}\nSHA-256: {digest}\n'
          'Next: install it, test sign-in startup and listen to the sound on Windows.\n'
          'This installer is unsigned; do not disable Windows security protections.')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'\nBUILD FAILED: {exc}', file=sys.stderr)
        sys.exit(1)
