"""Per-user, opt-in Windows sign-in startup; independent of the install directory."""
from pathlib import Path

RUN_KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'
VALUE_NAME = 'SkyHydrate'


def startup_command(executable, script, frozen=False):
    executable = Path(executable)
    if frozen:
        return f'"{executable}"'
    # Source development starts silently when pythonw is available.
    pythonw = executable.with_name('pythonw.exe')
    if pythonw.exists():
        executable = pythonw
    return f'"{executable}" "{Path(script).resolve()}"'


def is_enabled(registry):
    if registry is None:
        return False
    try:
        with registry.OpenKey(registry.HKEY_CURRENT_USER, RUN_KEY, 0, registry.KEY_READ) as key:
            command, _ = registry.QueryValueEx(key, VALUE_NAME)
            return isinstance(command, str) and bool(command.strip())
    except OSError:
        return False


def set_enabled(registry, enabled, command):
    if registry is None:
        if enabled:
            raise OSError('Windows startup is only available on Windows.')
        return
    with registry.CreateKeyEx(registry.HKEY_CURRENT_USER, RUN_KEY, 0, registry.KEY_SET_VALUE) as key:
        if enabled:
            registry.SetValueEx(key, VALUE_NAME, 0, registry.REG_SZ, command)
        else:
            try:
                registry.DeleteValue(key, VALUE_NAME)
            except FileNotFoundError:
                pass
