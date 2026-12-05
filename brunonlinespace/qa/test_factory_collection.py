"""Verify repository packages without executing or installing them."""
import shutil,tempfile,unittest,zipfile
from pathlib import Path
from brunonlinespace.contract import discover,digest
from brunonlinespace.qa.check_release import ROOT,check_factory_collection

EXPECTED = {'linspectacles-github-release-factory': ('0.1.0', '54f109a856e15cf25c112491e5fb803c344fdac9d83383f2fcb43e78f7420471'),
 'linspectacles-rpm-factory': ('0.0.4', '9c3a3c8fe3d99befdf9991dfb671bca03278d1b9445f3d94a959bfdaf2b1199d'),
 'pythoine-appimage-factory': ('9', '34f8316fad119f3cd4a5f00478a64bba1c580441142fa7f29c0858de5cf44251'),
 'pythoine-exe-factory': ('8', '10dc67ef997dc3ecf23ec7b54b7adab130ac4e398422ae3427a0663e61654d32'),
 'pythoine-flatpak-factory': ('1', '1f48aca70f3a6d2333d4d4c74ea66b3f366f2ddf341214360f2716af8681cba6')}

class FactoryCollection(unittest.TestCase):
    def test_discovery_and_payloads(self):
        check_factory_collection(ROOT)
        factories,errors=discover(ROOT/'factories')
        self.assertEqual(errors,[])
        self.assertEqual({f.id:(f.meta['version'],digest(f.archive)) for f in factories},EXPECTED)
        for f in factories:
            self.assertEqual(f.meta['payload_sha256'],digest(f.archive))
            with zipfile.ZipFile(f.archive) as z: self.assertIsNone(z.testzip())
            self.assertEqual(not bool(f.meta['operations']),f.id in {'pythoine-flatpak-factory','linspectacles-github-release-factory'})

    def test_changed_collection_rejected(self):
        for action in ('modify','delete','extra','rename'):
            with self.subTest(action=action),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);shutil.copytree(ROOT/'factories',root/'factories')
                p=root/'factories'/'pythoine-flatpak-factory'/'payload.zip'
                if action=='modify': p.write_bytes(p.read_bytes()+b'x')
                elif action=='delete': p.unlink()
                elif action=='extra': (p.parent/'extra').write_bytes(b'x')
                else: p.rename(p.with_name('renamed.zip'))
                with self.assertRaises(AssertionError): check_factory_collection(root)
