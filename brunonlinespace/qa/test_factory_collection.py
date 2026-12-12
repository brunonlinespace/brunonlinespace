"""Verify repository packages without executing or installing them."""
import shutil,tempfile,unittest,zipfile
from pathlib import Path
from brunonlinespace.contract import discover,discover_stores,digest
from brunonlinespace.paths import factory_stores, application_factory_root
from brunonlinespace.qa.check_release import ROOT,check_factory_collection

EXPECTED = {'linspectacles-github-release-factory': ('0.1.1', 'a5c642a7c49845a92e57c46879bdb5a13e0425fbff6bb1a340f6b40cce711403'),
 'linspectacles-module-zip-factory': ('0.0.1', '58c988beef2c59804cf620c673bdde3a3b373d510b9055e9dcf681831cc36719'),
 'linspectacles-rpm-factory': ('0.0.4', '9c3a3c8fe3d99befdf9991dfb671bca03278d1b9445f3d94a959bfdaf2b1199d'),
 'pythoine-appimage-factory': ('10', '36bd45f2b3b4cfa9575f71a347fd7b128f63a91d5b9af063e89c32a237529c32'),
 'pythoine-exe-factory': ('8', '10dc67ef997dc3ecf23ec7b54b7adab130ac4e398422ae3427a0663e61654d32'),
 'pythoine-flatpak-factory': ('6', 'f32ab929fabc43a956ff0aa2361745623b77d8001a8c030e13a7c74fdbc1f05d'),
 'pythoine-appimage-factory-10x': ('10X-05', '25836deefe362754816b8c503281784f90f8fd25d732fb9006ed5e17a09b70df'),
 'pythoine-exe-factory-8x': ('8X-02', '15afa52998fd137bdbfe083245c0a36300c6349ab6249650b3ab42c1579123c2'),
 'linspectacles-hub-goodies-rpm-factory': ('0.0.1', 'f1820d1c44450c448ae07f20b26756380254405846aadd8ba689cbd6c91e84cc')}

EXPECTED.update({'linspectacles-readme-checker-factory': ('1.1', '54592b03ad94000617f8f3fcc1f8e466cab79d82d501c2a7aead7282192434c0')})

class FactoryCollection(unittest.TestCase):
    def test_discovery_and_payloads(self):
        check_factory_collection(ROOT)
        factories,errors=discover(ROOT/'brunonlinespace/factories')
        self.assertEqual(errors,[])
        self.assertEqual({f.id:(f.meta['version'],digest(f.archive)) for f in factories},EXPECTED)
        for f in factories:
            self.assertEqual(f.meta['payload_sha256'],digest(f.archive))
            with zipfile.ZipFile(f.archive) as z: self.assertIsNone(z.testzip())
            self.assertTrue(f.meta['operations'])

    def test_all_ten_discovered_in_application_only_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            roots={'application_factories': application_factory_root(), 'data': Path(tmp)/'user'}
            factories,errors,shadow=discover_stores(factory_stores(roots,'application'))
            self.assertEqual(errors,[]);self.assertEqual(shadow,[])
            self.assertEqual(len(factories),10)
            self.assertEqual({f.id:(f.meta['version'],digest(f.archive)) for f in factories},EXPECTED)
            self.assertFalse(roots['data'].exists())

    def test_changed_collection_rejected(self):
        for action in ('modify','delete','extra','rename'):
            with self.subTest(action=action),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);shutil.copytree(ROOT/'brunonlinespace/factories',root/'brunonlinespace/factories')
                p=root/'brunonlinespace/factories'/'pythoine-flatpak-factory'/'payload.zip'
                if action=='modify': p.write_bytes(p.read_bytes()+b'x')
                elif action=='delete': p.unlink()
                elif action=='extra': (p.parent/'extra').write_bytes(b'x')
                else: p.rename(p.with_name('renamed.zip'))
                with self.assertRaises(AssertionError): check_factory_collection(root)
