"""Linux-only client of Suite's installed desktop control bridge, not an installer."""
from pathlib import Path
import os
import re
import subprocess
import sys
from ..host_environment import host_environment


def bridge_environment():
    env = host_environment()
    # Do not export the identity of this AppImage to the other application.
    for key in ('APPIMAGE', 'APPDIR', 'ARGV0', 'OWD', 'PYTHONHOME', 'PYTHONEXECUTABLE'):
        env.pop(key, None)
    return env


def available_bridge():
    if not sys.platform.startswith('linux'):
        return None
    bridge = Path.home() / '.local/bin/suite-pythoine'
    if not bridge.is_file() or not os.access(bridge, os.X_OK):
        return None
    # Do not fall back to PATH, unrelated launchers or guessed installation roots.
    try:
        # Older Suite versions do not recognise the capability flag and may
        # open the dashboard instead. The established version flag is safe.
        version = subprocess.run([str(bridge), '--version'], env=bridge_environment(),
                                 capture_output=True, text=True, timeout=4, check=False)
        match = re.fullmatch(r'Suite Pythoine (\d+)\.(\d+)\.(\d+)', version.stdout.strip())
        if version.returncode or not match or tuple(map(int, match.groups())) < (1, 3, 1):
            return None
        result = subprocess.run([str(bridge), '--developer-install-protocol-version'],
                                env=bridge_environment(), capture_output=True, text=True,
                                timeout=4, check=False)
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None
    return bridge if result.returncode == 0 and result.stdout.strip() == '1' else None


def handoff_arguments(archive, digest):
    path = Path(archive).resolve(strict=True)
    if not path.is_file() or path.suffix.casefold() != '.zip':
        raise ValueError('A retained source ZIP is required.')
    if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise ValueError('A completed Intake SHA-256 is required.')
    return ['--install-package', str(path), '--source', 'brunonlinespace', '--wizard', '--sha256', digest]
