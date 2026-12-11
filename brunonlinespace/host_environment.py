"""Isolate external factory processes from frozen Linux runtime paths.

Never mutate the GUI process environment. A reviewed child environment can
safely pass through this function again at execution time.
"""
import os
import sys
from pathlib import Path

# Restrict filtering to search paths, not general settings or credentials.
_SEARCH_PATHS = (
    'LD_LIBRARY_PATH', 'PATH', 'PYTHONPATH', 'QT_PLUGIN_PATH',
    'QT_QPA_PLATFORM_PLUGIN_PATH', 'QML_IMPORT_PATH', 'QML2_IMPORT_PATH',
)


def _absolute_path(value):
    if not value or not Path(value).is_absolute():
        return None
    try:
        return Path(value).resolve()
    except (OSError, RuntimeError, ValueError):
        return None


def host_environment(inherited=None):
    """Copy host settings; restore native library lookup on frozen Linux only.

    PyInstaller saves the original LD_LIBRARY_PATH in LD_LIBRARY_PATH_ORIG.
    Its absence in a reviewed snapshot must not erase legitimate host paths.
    Remove bundle-local entries even from the saved original, as a launcher
    can have populated it before the bootloader started.
    """
    env = dict(os.environ if inherited is None else inherited)
    if not (sys.platform.startswith('linux') and getattr(sys, 'frozen', False)):
        return env

    bundle = _absolute_path(getattr(sys, '_MEIPASS', None))
    exe = _absolute_path(sys.executable)
    appdir = _absolute_path(env.get('APPDIR'))
    # Do not trust a stale or unrelated APPDIR inherited from another process.
    if (appdir is None or appdir == Path('/') or
            not any(p is not None and p.is_relative_to(appdir) for p in (bundle, exe))):
        appdir = None
    roots = tuple(p for p in (bundle, appdir) if p is not None and p != Path('/'))

    if 'LD_LIBRARY_PATH_ORIG' in env:
        original = env.pop('LD_LIBRARY_PATH_ORIG')
        if original:
            env['LD_LIBRARY_PATH'] = original
        else:
            env.pop('LD_LIBRARY_PATH', None)

    for key in _SEARCH_PATHS:
        if key not in env:
            continue
        entries = env[key].split(os.pathsep)
        def bundled(entry):
            path = _absolute_path(entry)
            return path is not None and any(path.is_relative_to(root) for root in roots)
        kept = [entry for entry in entries if not bundled(entry)]
        if kept != entries:
            if kept:
                env[key] = os.pathsep.join(kept)
            else:
                env.pop(key, None)
    return env
