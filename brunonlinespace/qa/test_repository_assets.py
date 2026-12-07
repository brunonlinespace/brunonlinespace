"""Regression tests for the permanent screenshot-free repository policy."""
from pathlib import Path
import tempfile
import unittest
from brunonlinespace.qa.check_release import ROOT, REMOVED_SCREENSHOT_TREES, check_repository_assets


class ProtectedRepositoryAssets(unittest.TestCase):
    def test_screenshot_free_release(self):
        check_repository_assets(ROOT)

    def test_removed_trees_rejected(self):
        for name in REMOVED_SCREENSHOT_TREES:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root/name).mkdir()
                with self.assertRaises(AssertionError): check_repository_assets(root)

    def test_screenshot_entries_rejected(self):
        for name in ('screenshots', 'ScreenShots-JSTS', 'Screenshot_20260918.png',
                     'screen-shot.png', 'screen_shot.png', 'demo-screen shot.webp'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                assets = root/'brunonlinespace'/'assets'
                assets.mkdir(parents=True)
                target = assets/name
                if '.' in name: target.write_bytes(b'demo')
                else: target.mkdir()
                with self.assertRaises(AssertionError): check_repository_assets(root)

    def test_removed_tree_dangling_symlink_rejected(self):
        for name in REMOVED_SCREENSHOT_TREES:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                try: (root/name).symlink_to(root/'missing', target_is_directory=True)
                except (OSError, NotImplementedError): self.skipTest('Symlinks unavailable')
                with self.assertRaises(AssertionError): check_repository_assets(root)

    def test_functional_assets_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('brunonlinespace/assets/brunonlinespace.png', 'brunonlinespace/assets/icon.svg', 'brunonlinespace/assets/theme.qss', 'factories/example/payload.zip'):
                target = root/name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b'functional resource')
            check_repository_assets(root)
