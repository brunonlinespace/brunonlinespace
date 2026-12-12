#!/usr/bin/env python3
"""Independent immutable-profile, brand and package gate; expected digests change only on explicitly authorised edits."""
from pathlib import Path
import hashlib,json,stat,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
# 0.2.9: authorised replacement of public README; release version unchanged.
EXPECTED='b252630524b8fd341fe29ae5eec1220f809593d6e7975f2c8a417c436820266e'
LOGO_EXPECTED='f2c860071a835e41700271bf00ac166442d106e1da8ed5702f5d5b05dc0a896c'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

# The two historical screenshot trees were removed by user instruction in 0.1.9
# and 0.2.2 respectively. Neither may return. Do not remove functional artwork.
REMOVED_SCREENSHOT_TREES = ('linspectacles', 'suite-pythoine')

def check_repository_assets(root=ROOT):
    """Enforce the screenshot-free source release policy."""
    if not __debug__: raise RuntimeError('Release gate must run without optimization')
    for name in REMOVED_SCREENSHOT_TREES:
        removed = root/name
        assert not removed.exists() and not removed.is_symlink(), f'Removed screenshot directory must not return: {name}'
    for p in root.rglob('*'):
        if '__pycache__' in p.relative_to(root).parts: continue
        # Match screenshot names regardless of case or common separator spelling.
        normalized = p.name.casefold().replace('-', '').replace('_', '').replace(' ', '')
        assert 'screenshot' not in normalized, f'Screenshot entry is prohibited: {p.relative_to(root)}'

# Release-specific factory collection, pinned from the original release archives and wrappers.
# Update only for an explicitly authorised factory replacement; never rehash changed payloads.
FACTORY_FILES = {'brunonlinespace/factories/linspectacles-module-zip-factory/payload.zip': '58c988beef2c59804cf620c673bdde3a3b373d510b9055e9dcf681831cc36719',
 'brunonlinespace/factories/linspectacles-module-zip-factory/factory.json': 'c3af51aa5e1f91c020317aa9f5272145c052ac82147471305bd43ec966da929c',
 'brunonlinespace/factories/linspectacles-module-zip-factory/README.md': 'f5daf9380824d7666b42888fc588392c4f09568d519a0f38364b1f7cf2adefef',
 'brunonlinespace/factories/README.md': '59285170ac801a3db51327ded1fcff637cafa9a48281cd0c169cd48ad66f6638',
 'brunonlinespace/factories/linspectacles-github-release-factory/README.md': 'a87056706aa387cc41898de6488c053be88aab80b95c734eb3ff2584221833cd',
 'brunonlinespace/factories/linspectacles-github-release-factory/factory.json': 'b8d5e6b8439c5c596a0f6ebcadfdf03c34c39935418958734e27e95bfa5d615f',
 'brunonlinespace/factories/linspectacles-github-release-factory/payload.zip': 'a5c642a7c49845a92e57c46879bdb5a13e0425fbff6bb1a340f6b40cce711403',
 'brunonlinespace/factories/linspectacles-rpm-factory/README.md': '7c8e57bc08198a7d9d1b783286c60e754c6b610f5b791897165e2f1517536764',
 'brunonlinespace/factories/linspectacles-rpm-factory/factory.json': '7b7686ef34d2a0c9c8a05198ce42fe77204f2bea2d8cc5245491b2b36a9743b4',
 'brunonlinespace/factories/linspectacles-rpm-factory/payload.zip': '9c3a3c8fe3d99befdf9991dfb671bca03278d1b9445f3d94a959bfdaf2b1199d',
 'brunonlinespace/factories/pythoine-appimage-factory/README.md': '08dd4cfa35d8370429f9add1cbc05ab4ad58b049f5d89ad8fbfcd2095bf11804',
 'brunonlinespace/factories/pythoine-appimage-factory/factory.json': '93720aa251d387b8b27acafda63f52cb06a38d223e82e247a28cb80374367b3a',
 'brunonlinespace/factories/pythoine-appimage-factory/payload.zip': '36bd45f2b3b4cfa9575f71a347fd7b128f63a91d5b9af063e89c32a237529c32',
 'brunonlinespace/factories/pythoine-exe-factory/README.md': '6231abea328111a587e9e99e1b81ab453a8e9957215e906e16c6dd9906c33b51',
 'brunonlinespace/factories/pythoine-exe-factory/factory.json': '6c3f1210a7fc61717f7081e782f93a3f0b082327df8baa65109eb3fec6d94ba2',
 'brunonlinespace/factories/pythoine-exe-factory/payload.zip': '10dc67ef997dc3ecf23ec7b54b7adab130ac4e398422ae3427a0663e61654d32',
 'brunonlinespace/factories/pythoine-flatpak-factory/README.md': '872371a39679dbfb89ed0d95e34634f154b5d138d672b91834b9b9c340e06c6d',
 'brunonlinespace/factories/pythoine-flatpak-factory/factory.json': '87c0cf5a22231f2bfc94b12d8bae103120666738e97eec49ae421bda667abf29',
 'brunonlinespace/factories/pythoine-flatpak-factory/payload.zip': 'f32ab929fabc43a956ff0aa2361745623b77d8001a8c030e13a7c74fdbc1f05d',
 'brunonlinespace/factories/pythoine-appimage-factory-10x/README.md': '88746d2b4f1a2c97681ab95215144575650e07e6e6051dde6831c4d21713c66f',
 'brunonlinespace/factories/pythoine-appimage-factory-10x/factory.json': '0ecb8e043aa80f5546932c894329f1e0af78445fae5cd00e23520846caafc634',
 'brunonlinespace/factories/pythoine-appimage-factory-10x/payload.zip': '25836deefe362754816b8c503281784f90f8fd25d732fb9006ed5e17a09b70df',
 'brunonlinespace/factories/pythoine-exe-factory-8x/README.md': 'b77d8ccfba872e5724623b108ac5e30ff0318812b63b340e7720ee8edcf668ac',
 'brunonlinespace/factories/pythoine-exe-factory-8x/factory.json': 'f46b4e3ca3b8fd88faff84cdc430c175d63778ed0dc24f531595a138ba05a01c',
 'brunonlinespace/factories/pythoine-exe-factory-8x/payload.zip': '15afa52998fd137bdbfe083245c0a36300c6349ab6249650b3ab42c1579123c2',
 'brunonlinespace/factories/linspectacles-hub-goodies-rpm-factory/README.md': 'e8cc214b63993215508a2f9e12cb3c4e28b421aef4f21dc1e4129d43a2ee9f4f',
 'brunonlinespace/factories/linspectacles-hub-goodies-rpm-factory/factory.json': '4438cb6eb068e787fe6c4987b13c672d3f362a00d9954c0390e50b6f13b84cbc',
 'brunonlinespace/factories/linspectacles-hub-goodies-rpm-factory/payload.zip': 'f1820d1c44450c448ae07f20b26756380254405846aadd8ba689cbd6c91e84cc'}
FACTORY_FILES.update({'brunonlinespace/factories/linspectacles-readme-checker-factory/README.md': 'e6ea1d61f27fb5d2b4e96140df1f18a7b5626e7ae047412f5f2b19a4cd5c5f74', 'brunonlinespace/factories/linspectacles-readme-checker-factory/factory.json': '605ea389a4f70125e480cee000093f055b0548cd09fbd195e8cb224b5b45558b', 'brunonlinespace/factories/linspectacles-readme-checker-factory/payload.zip': '54592b03ad94000617f8f3fcc1f8e466cab79d82d501c2a7aead7282192434c0'})
FACTORY_FILES['brunonlinespace/factories/README.md'] = '09c67d75f2422aeb7ba28c7ba706841facdcd9a0eb1da550fcdbf791783d5afe'
FACTORY_DIRS = ('brunonlinespace/factories',
 'brunonlinespace/factories/linspectacles-module-zip-factory',
 'brunonlinespace/factories/linspectacles-github-release-factory',
 'brunonlinespace/factories/linspectacles-rpm-factory',
 'brunonlinespace/factories/pythoine-appimage-factory',
 'brunonlinespace/factories/pythoine-exe-factory',
 'brunonlinespace/factories/pythoine-flatpak-factory',
 'brunonlinespace/factories/pythoine-appimage-factory-10x',
 'brunonlinespace/factories/pythoine-exe-factory-8x',
 'brunonlinespace/factories/linspectacles-hub-goodies-rpm-factory',
 'brunonlinespace/factories/linspectacles-readme-checker-factory')

def check_factory_collection(root=ROOT):
    top=root/'brunonlinespace/factories'
    assert not top.is_symlink() and top.is_dir(), 'Factory collection missing or invalid'
    files={}; dirs={'brunonlinespace/factories'}
    for p in top.rglob('*'):
        rel=p.relative_to(root).as_posix()
        assert not p.is_symlink(), f'Symlink in factory collection: {rel}'
        if p.is_dir(): dirs.add(rel)
        elif p.is_file(): files[rel]=sha(p)
        else: raise AssertionError(f'Unexpected factory entry: {rel}')
    assert dirs==set(FACTORY_DIRS), 'Factory directory inventory mismatch'
    assert files==FACTORY_FILES, 'Factory file inventory or SHA-256 mismatch'

MANIFEST_REL = 'brunonlinespace/SOURCE_MANIFEST.sha256'

def check_source_manifest(root=ROOT):
    """Package-local manifest, repository-relative entries, exact source inventory."""
    if not __debug__: raise RuntimeError('Release gate must run without optimization')
    legacy = root/'SOURCE_MANIFEST.sha256'
    assert not legacy.exists() and not legacy.is_symlink(), 'Obsolete root source manifest present'
    manifest = root/MANIFEST_REL
    assert manifest.is_file() and not manifest.is_symlink(), 'Package source manifest missing or linked'
    expected = {}
    for line in manifest.read_text(encoding='ascii').splitlines():
        digest, name = line.split('  ', 1)
        assert name not in expected, f'Duplicate manifest entry: {name}'
        expected[name] = digest
    files = {}
    for p in root.rglob('*'):
        rel = p.relative_to(root).as_posix()
        if '__pycache__' in p.parts: continue
        assert not p.is_symlink(), f'Linked source entry: {rel}'
        if p.is_file() and rel != MANIFEST_REL:
            files[rel] = sha(p)
    assert files == expected, 'Source manifest mismatch'

def check_root_layout(root=ROOT):
    """Exactly four regular files and one real package directory at source root."""
    expected = {'LICENSE', 'README.md', 'main.py', 'suite-pythoine-component.json', 'brunonlinespace'}
    assert {p.name for p in root.iterdir()} == expected, 'Unexpected or missing source-root entry'
    for name in expected:
        p = root/name
        assert not p.is_symlink(), f'Linked source-root entry: {name}'
        assert p.is_dir() if name == 'brunonlinespace' else p.is_file(), f'Invalid source-root entry: {name}'


def check():
    if not __debug__: raise RuntimeError('Release gate must run without optimization')
    assert sha(ROOT/'README.md')==EXPECTED,'Root profile README changed; release refused'
    assert sha(ROOT/'brunonlinespace/assets/brunonlinespace.png')==LOGO_EXPECTED,'Canonical logo changed'
    check_root_layout()
    check_repository_assets()
    for rel in ('brunonlinespace/components.json', 'brunonlinespace/catalogue'):
        assert not (ROOT/rel).exists() and not (ROOT/rel).is_symlink(), f'Bundled Intake catalogue prohibited: {rel}'
    check_factory_collection()
    d=json.loads((ROOT/'suite-pythoine-component.json').read_text());assert d['id']=='brunonlinespace' and d['version']=='0.2.9'
    assert d['desktop_id']=='io.github.brunonlinespace.brunonlinespace' and (ROOT/d['icon']).is_file()
    assets=ROOT/'brunonlinespace/assets';assert (assets/(d['desktop_id']+'.desktop')).is_file()
    assert ET.parse(assets/(d['desktop_id']+'.metainfo.xml')).getroot().findtext('id')==d['desktop_id']
    assert (ROOT/'main.py').read_bytes().startswith(b'#!/usr/bin/env python3\n')
    if sys.platform!='win32':assert (ROOT/'main.py').stat().st_mode & stat.S_IXUSR
    check_source_manifest()
    print('Release gate passed: immutable README/logo, exact root layout, screenshot-free source, factory collection, desktop identity, launcher, complete source manifest')
if __name__=='__main__':check()
