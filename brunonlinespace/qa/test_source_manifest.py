"""Regression tests for Factory 10-compatible manifest placement and full coverage."""
import tempfile
import unittest
from pathlib import Path
from brunonlinespace.qa.check_release import ROOT, MANIFEST_REL, check_source_manifest, check_root_layout, sha

class SourceManifestTests(unittest.TestCase):
    def test_exact_release_root(self):
        check_root_layout(ROOT)

    def test_root_layout_rejects_unexpected_missing_and_wrong_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('LICENSE', 'README.md', 'main.py', 'suite-pythoine-component.json'):
                (root/name).touch()
            (root/'brunonlinespace').mkdir()
            check_root_layout(root)
            (root/'factories').mkdir()
            with self.assertRaises(AssertionError): check_root_layout(root)
            (root/'factories').rmdir()
            (root/'LICENSE').unlink()
            with self.assertRaises(AssertionError): check_root_layout(root)
            (root/'LICENSE').mkdir()
            with self.assertRaises(AssertionError): check_root_layout(root)

    def test_actual_release_manifest(self):
        check_source_manifest(ROOT)

    def test_repository_relative_inventory_and_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / MANIFEST_REL
            manifest.parent.mkdir()
            files = [root/'main.py', root/'README.md', manifest.parent/'app.py', manifest.parent/'factories'/'payload.zip']
            for file in files:
                file.parent.mkdir(exist_ok=True)
                file.write_bytes(b'original')
            entries = ''.join(f'{sha(p)}  {p.relative_to(root).as_posix()}\n' for p in files)
            manifest.write_text(entries, encoding='ascii')
            check_source_manifest(root)
            files[-1].write_bytes(b'changed')
            with self.assertRaises(AssertionError): check_source_manifest(root)
            files[-1].write_bytes(b'original')
            manifest.write_text(entries + entries.splitlines()[0] + '\n', encoding='ascii')
            with self.assertRaises(AssertionError): check_source_manifest(root)
            manifest.write_text(entries, encoding='ascii')
            (root/'SOURCE_MANIFEST.sha256').write_text(entries, encoding='ascii')
            with self.assertRaises(AssertionError): check_source_manifest(root)
            (root/'SOURCE_MANIFEST.sha256').unlink()
            files[-1].unlink()
            with self.assertRaises(AssertionError): check_source_manifest(root)
