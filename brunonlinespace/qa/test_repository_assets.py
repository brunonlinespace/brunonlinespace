"""Regression tests for the independently pinned repository artwork."""
from pathlib import Path
import shutil
import tempfile
import unittest
from brunonlinespace.qa.check_release import ROOT, PROTECTED_FILES, check_repository_assets


class ProtectedRepositoryAssets(unittest.TestCase):
    def test_original_inventory(self):
        check_repository_assets(ROOT)

    def test_changes_rejected(self):
        for action in ('modify', 'delete', 'add_file', 'add_dir', 'rename', 'symlink'):
            with self.subTest(action=action), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                for name in ('suite-pythoine',):
                    shutil.copytree(ROOT/name,root/name)
                target=root/next(iter(PROTECTED_FILES))
                if action=='modify': target.write_bytes(target.read_bytes()+b'changed')
                elif action=='delete': target.unlink()
                elif action=='add_file': (target.parent/'unexpected.png').write_bytes(b'x')
                elif action=='add_dir': (target.parent/'unexpected').mkdir()
                elif action=='rename': target.rename(target.with_name('renamed.png'))
                elif action=='symlink':
                    outside=root/'outside.png'
                    outside.write_bytes(target.read_bytes());target.unlink()
                    try: target.symlink_to(outside)
                    except (OSError,NotImplementedError): continue
                with self.assertRaises(AssertionError): check_repository_assets(root)

    def test_removed_tree_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);shutil.copytree(ROOT/'suite-pythoine',root/'suite-pythoine')
            (root/'linspectacles').mkdir()
            with self.assertRaises(AssertionError):check_repository_assets(root)
