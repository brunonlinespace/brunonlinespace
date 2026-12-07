"""The packaging version probe must succeed without Qt or application storage."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from brunonlinespace import APP_NAME, __version__

ROOT = Path(__file__).resolve().parents[2]

class VersionCLI(unittest.TestCase):
    def test_version_without_site_or_storage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = os.environ.copy()
            env.pop('PYTHONPATH', None)
            env.update({key: str(root / key) for key in (
                'HOME', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA',
                'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_STATE_HOME', 'XDG_CACHE_HOME')})
            env.pop('DISPLAY', None)
            env.pop('WAYLAND_DISPLAY', None)
            cp = subprocess.run([sys.executable, '-B', '-S', str(ROOT / 'main.py'), '--version'],
                                cwd=root, env=env, capture_output=True, text=True, timeout=10)
            self.assertEqual(cp.returncode, 0, cp.stderr)
            self.assertEqual(cp.stdout.strip(), f'{APP_NAME} {__version__}')
            self.assertEqual(cp.stderr, '')
            self.assertEqual(list(root.iterdir()), [])

    def test_release_identity(self):
        manifest = json.loads((ROOT / 'suite-pythoine-component.json').read_text())
        self.assertEqual(manifest['version'], __version__)
        meta = ROOT / 'brunonlinespace/assets' / (manifest['desktop_id'] + '.metainfo.xml')
        self.assertEqual(ET.parse(meta).getroot().find('releases/release').attrib['version'], __version__)

if __name__ == '__main__':
    unittest.main()
