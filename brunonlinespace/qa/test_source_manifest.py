"""Regression tests for Factory 10-compatible manifest placement and full coverage."""
import tempfile
import unittest
from pathlib import Path
from brunonlinespace.qa.check_release import ROOT, MANIFEST_REL, check_source_manifest, sha

class SourceManifestTests(unittest.TestCase):
    def test_actual_release_manifest(self):
        check_source_manifest(ROOT)

    def test_repository_relative_inventory_and_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / MANIFEST_REL
            manifest.parent.mkdir()
            files = [root/'main.py', root/'README.md', manifest.parent/'app.py', root/'factories'/'payload.zip']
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
