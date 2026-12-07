#!/usr/bin/env python3
"""Independent immutable-profile, brand and package gate; never updates the expected digest."""
from pathlib import Path
import hashlib,json,stat,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
EXPECTED='8297ec4fb6ac37af5d7130f04b382421b2e4e4ce0daa4367f6ebbc03c8a94951'
LOGO_EXPECTED='f2c860071a835e41700271bf00ac166442d106e1da8ed5702f5d5b05dc0a896c'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

# Locked from user-supplied brunonlinespace.zip (SHA-256 16d65226d3c01ecef570ce01a606435a5bebbb0dacc8d7eac1e53633b2db12f5).
# User authorised deletion of the LinSpectacles screenshot tree in 0.1.9; remaining hashes are unchanged.
# Never regenerate protected hashes from a working source tree.
PROTECTED_DIRECTORIES = ('suite-pythoine',
 'suite-pythoine/screenshots-jsts-pad',
 'suite-pythoine/screenshots-sheepy-pad',
 'suite-pythoine/screenshots-timblee-pad')
PROTECTED_FILES = { 'suite-pythoine/Screenshot_20260918_122645.png': '323b26bf1ae647148023dc6d8f5f44002ad9264ba5a904da7913305260bea205',
 'suite-pythoine/Screenshot_20260918_122649.png': '275d63337ec8527e68eaad24bbd15883a1fababda57598d531f4690ba3243380',
 'suite-pythoine/Screenshot_20260918_122656.png': 'a27f98aee8e1cb813746b050ec0002fb2c3317e0f456438953cfd70c93cabc37',
 'suite-pythoine/Screenshot_20260918_123029.png': 'd27702859fea929899757f8687327cff839f318c3c87aeebc0a5f928561ecd5d',
 'suite-pythoine/Screenshot_20260918_123052.png': '98814ded0c816140e937d7b3cb131819a3363790ec37958ea23741dd58f24ac2',
 'suite-pythoine/Screenshot_20260918_123056.png': '2993ea2af35c5c82eb8e492dc8b953934fa24ad5f43483569ab9861dc61e860d',
 'suite-pythoine/Screenshot_20260918_123124.png': '40e806e454bb26cb5a7e47d1c19c4b6f703f14b58c25be7a434044d1bf055f11',
 'suite-pythoine/Screenshot_20260918_123127.png': '8f03ef697eeb055627e78adb8cc63f4d6a6605e0889031c343687e582006a624',
 'suite-pythoine/screenshots-jsts-pad/screenshot-jsts-editor.png': '1bfeb4c80206c4ebbd528c734937e701148e1e9a888d2b08dbef6ec8c90c28d2',
 'suite-pythoine/screenshots-jsts-pad/screenshot-jsts-launcher.png': '7d02a832b75c7a1129b294f5c3ae2827f6451b04d9c7b0cde5e90e960a7551ab',
 'suite-pythoine/screenshots-sheepy-pad/screenshot-sheepy-editor.png': '679b776725c0b1a9a831d01439aaf37f300426e9d2a7da396102f3a7bbcc9a82',
 'suite-pythoine/screenshots-sheepy-pad/screenshot-sheepy-launcher.png': '65fe957c455f4fee28bcf61f8352c8e01131ce511ea5ed29fdb1bf3bd906d5ab',
 'suite-pythoine/screenshots-timblee-pad/screenshot-timblee-editor.png': '6746d553553e163793da5c00a91f8fbaf60f53f5a1976fac6a03ae372ed13b97',
 'suite-pythoine/screenshots-timblee-pad/screenshot-timblee-launcher.png': 'fbd7c0da304ff80be3d22f3faafb6c0a316ff36d841b4ffc6c5b1a7568daebfe'}

def check_repository_assets(root=ROOT):
    """Reject any change to the original asset tree, including unexpected directories."""
    if not __debug__: raise RuntimeError('Release gate must run without optimization')
    actual_files={}
    actual_dirs=set()
    removed=root/'linspectacles'
    assert not removed.exists() and not removed.is_symlink(), 'Removed screenshot directory must not return'
    for name in ('suite-pythoine',):
        top=root/name
        assert not top.is_symlink() and top.is_dir(), f'Protected directory missing or invalid: {name}'
        actual_dirs.add(name)
        for p in top.rglob('*'):
            rel=p.relative_to(root).as_posix()
            assert not p.is_symlink(), f'Symlink in protected tree: {rel}'
            if p.is_dir(): actual_dirs.add(rel)
            elif p.is_file(): actual_files[rel]=sha(p)
            else: raise AssertionError(f'Unexpected protected entry: {rel}')
    assert actual_dirs==set(PROTECTED_DIRECTORIES), 'Protected directory inventory mismatch'
    assert actual_files==PROTECTED_FILES, 'Protected asset inventory or SHA-256 mismatch'

# Release-specific factory collection, pinned from the original release archives and wrappers.
# Update only for an explicitly authorised factory replacement; never rehash changed payloads.
FACTORY_FILES = {'factories/linspectacles-module-zip-factory/payload.zip': '58c988beef2c59804cf620c673bdde3a3b373d510b9055e9dcf681831cc36719',
 'factories/linspectacles-module-zip-factory/factory.json': 'c3af51aa5e1f91c020317aa9f5272145c052ac82147471305bd43ec966da929c',
 'factories/linspectacles-module-zip-factory/README.md': 'f5daf9380824d7666b42888fc588392c4f09568d519a0f38364b1f7cf2adefef',
 'factories/README.md': '59285170ac801a3db51327ded1fcff637cafa9a48281cd0c169cd48ad66f6638',
 'factories/linspectacles-github-release-factory/README.md': 'a87056706aa387cc41898de6488c053be88aab80b95c734eb3ff2584221833cd',
 'factories/linspectacles-github-release-factory/factory.json': 'b8d5e6b8439c5c596a0f6ebcadfdf03c34c39935418958734e27e95bfa5d615f',
 'factories/linspectacles-github-release-factory/payload.zip': 'a5c642a7c49845a92e57c46879bdb5a13e0425fbff6bb1a340f6b40cce711403',
 'factories/linspectacles-rpm-factory/README.md': '7c8e57bc08198a7d9d1b783286c60e754c6b610f5b791897165e2f1517536764',
 'factories/linspectacles-rpm-factory/factory.json': '7b7686ef34d2a0c9c8a05198ce42fe77204f2bea2d8cc5245491b2b36a9743b4',
 'factories/linspectacles-rpm-factory/payload.zip': '9c3a3c8fe3d99befdf9991dfb671bca03278d1b9445f3d94a959bfdaf2b1199d',
 'factories/pythoine-appimage-factory/README.md': '08dd4cfa35d8370429f9add1cbc05ab4ad58b049f5d89ad8fbfcd2095bf11804',
 'factories/pythoine-appimage-factory/factory.json': '93720aa251d387b8b27acafda63f52cb06a38d223e82e247a28cb80374367b3a',
 'factories/pythoine-appimage-factory/payload.zip': '36bd45f2b3b4cfa9575f71a347fd7b128f63a91d5b9af063e89c32a237529c32',
 'factories/pythoine-exe-factory/README.md': '6231abea328111a587e9e99e1b81ab453a8e9957215e906e16c6dd9906c33b51',
 'factories/pythoine-exe-factory/factory.json': '6c3f1210a7fc61717f7081e782f93a3f0b082327df8baa65109eb3fec6d94ba2',
 'factories/pythoine-exe-factory/payload.zip': '10dc67ef997dc3ecf23ec7b54b7adab130ac4e398422ae3427a0663e61654d32',
 'factories/pythoine-flatpak-factory/README.md': '872371a39679dbfb89ed0d95e34634f154b5d138d672b91834b9b9c340e06c6d',
 'factories/pythoine-flatpak-factory/factory.json': '87c0cf5a22231f2bfc94b12d8bae103120666738e97eec49ae421bda667abf29',
 'factories/pythoine-flatpak-factory/payload.zip': 'f32ab929fabc43a956ff0aa2361745623b77d8001a8c030e13a7c74fdbc1f05d',
 'factories/pythoine-appimage-factory-10x/README.md': '40f4de2d28547d2fbe8c82844195a73337d68d117a27a79041b49d876c96c34e',
 'factories/pythoine-appimage-factory-10x/factory.json': 'f61b577fb324febaf9654d0c3ba569874ace456bb1b8e9ca1a021d83332d9eae',
 'factories/pythoine-appimage-factory-10x/payload.zip': '628c971753487b7038bf894128d1b636e9264b603be02ec1a62eebc39839a5b2',
 'factories/pythoine-exe-factory-8x/README.md': 'b77d8ccfba872e5724623b108ac5e30ff0318812b63b340e7720ee8edcf668ac',
 'factories/pythoine-exe-factory-8x/factory.json': 'f46b4e3ca3b8fd88faff84cdc430c175d63778ed0dc24f531595a138ba05a01c',
 'factories/pythoine-exe-factory-8x/payload.zip': '15afa52998fd137bdbfe083245c0a36300c6349ab6249650b3ab42c1579123c2',
 'factories/linspectacles-hub-goodies-rpm-factory/README.md': 'e8cc214b63993215508a2f9e12cb3c4e28b421aef4f21dc1e4129d43a2ee9f4f',
 'factories/linspectacles-hub-goodies-rpm-factory/factory.json': '4438cb6eb068e787fe6c4987b13c672d3f362a00d9954c0390e50b6f13b84cbc',
 'factories/linspectacles-hub-goodies-rpm-factory/payload.zip': 'f1820d1c44450c448ae07f20b26756380254405846aadd8ba689cbd6c91e84cc'}
FACTORY_DIRS = ('factories',
 'factories/linspectacles-module-zip-factory',
 'factories/linspectacles-github-release-factory',
 'factories/linspectacles-rpm-factory',
 'factories/pythoine-appimage-factory',
 'factories/pythoine-exe-factory',
 'factories/pythoine-flatpak-factory',
 'factories/pythoine-appimage-factory-10x',
 'factories/pythoine-exe-factory-8x',
 'factories/linspectacles-hub-goodies-rpm-factory')

def check_factory_collection(root=ROOT):
    top=root/'factories'
    assert not top.is_symlink() and top.is_dir(), 'Factory collection missing or invalid'
    files={}; dirs={'factories'}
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

def check():
    if not __debug__: raise RuntimeError('Release gate must run without optimization')
    assert sha(ROOT/'README.md')==EXPECTED,'Root profile README changed; release refused'
    assert sha(ROOT/'brunonlinespace/assets/brunonlinespace.png')==LOGO_EXPECTED,'Canonical logo changed'
    check_repository_assets()
    check_factory_collection()
    d=json.loads((ROOT/'suite-pythoine-component.json').read_text());assert d['id']=='brunonlinespace' and d['version']=='0.2.1'
    assert d['desktop_id']=='io.github.brunonlinespace.brunonlinespace' and (ROOT/d['icon']).is_file()
    assets=ROOT/'brunonlinespace/assets';assert (assets/(d['desktop_id']+'.desktop')).is_file()
    assert ET.parse(assets/(d['desktop_id']+'.metainfo.xml')).getroot().findtext('id')==d['desktop_id']
    assert (ROOT/'main.py').read_bytes().startswith(b'#!/usr/bin/env python3\n')
    if sys.platform!='win32':assert (ROOT/'main.py').stat().st_mode & stat.S_IXUSR
    check_source_manifest()
    print('Release gate passed: immutable README/logo and repository assets, factory collection, desktop identity, launcher, complete source manifest')
if __name__=='__main__':check()
