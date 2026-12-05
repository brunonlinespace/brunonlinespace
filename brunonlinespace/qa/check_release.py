#!/usr/bin/env python3
"""Independent immutable-profile, brand and package gate; never updates the expected digest."""
from pathlib import Path
import hashlib,json,stat,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
EXPECTED='8297ec4fb6ac37af5d7130f04b382421b2e4e4ce0daa4367f6ebbc03c8a94951'
LOGO_EXPECTED='f2c860071a835e41700271bf00ac166442d106e1da8ed5702f5d5b05dc0a896c'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

# Locked from user-supplied brunonlinespace.zip (SHA-256 16d65226d3c01ecef570ce01a606435a5bebbb0dacc8d7eac1e53633b2db12f5).
# Never regenerate from a working source tree.
PROTECTED_DIRECTORIES = ('linspectacles',
 'suite-pythoine',
 'suite-pythoine/screenshots-jsts-pad',
 'suite-pythoine/screenshots-sheepy-pad',
 'suite-pythoine/screenshots-timblee-pad')
PROTECTED_FILES = {'linspectacles/autostart-inspector.png': 'dc95a68af18b82d4ded1bf1be0bfe0c69ef10de3f79e696c93d8d20ef44975ed',
 'linspectacles/block-devices.png': 'ce3f20c45b72332d38c57559b016c13ba7ecdc7e94dee42604d89be774584003',
 'linspectacles/boot-loaders.png': '9182da7866bcae667d5144928165d7c40a8798db1201ba1979dc0ed78bf67d80',
 'linspectacles/boot-timing.png': 'f7acc94d1a56e241317e3498e454e282bc22f8dbe20db32b8a7e7c0c4a2ca8c5',
 'linspectacles/cgroups-inspector.png': '3725ba122b180af087d766f933002ab5981c992cf8dbb7065644d4bf784c955a',
 'linspectacles/coredumps-inspector.png': '42cfed5ffdbb9dfc587963752d93aaa9f30cc813c35c2d1b2b120f5e407ac3be',
 'linspectacles/cpu-vulnerabilities.png': '8351e4e5f46e6e56189d51c669fabb5bab2ec3544a574256b57649cc02433e10',
 'linspectacles/crypto-registry.png': 'be2bfbe25f5fea5b191b2307005b9ba3210c1f98a4837955a5c9ce1f6d8243e2',
 'linspectacles/dbus-inspector.png': 'aa17721661164f1183208ade0bb83112b17551c36b74b28342621d7051c578d1',
 'linspectacles/desktop-integration.png': '84eb0dcbedd3bfe00fd72839b5b3262e56c0f966f625a78302d0b8005450c472',
 'linspectacles/display-server.png': '1a1c903c27d948e740c91daa498a5427f469cd950b6fa237084f9856a8ff48dd',
 'linspectacles/environment-variables.png': '450845d147fd15d042e10be9ca44ff27a8e22a2fe11f78c137658b498b45dc1f',
 'linspectacles/file-handles.png': '9a7da5e34531aa74c857341f7ccc83900342abf0841e437ecfc845c997f686a4',
 'linspectacles/filesystem-details.png': '6a05974a37fd2978b8652adbbc5e559fe9f8580bae89a496e7d9a2e4a8d2dec3',
 'linspectacles/firmware-inspector.png': '92a7d5463a0fc86fd6b69073f62e7238e828f78f22a6f455e813f88f6256303f',
 'linspectacles/gpu-inspector.png': '0f974ce44627285d5480ec8a719214d8197e5c1c603a386b6036ef8d525df941',
 'linspectacles/hardware-topology.png': '87636495bef2e700a2c04f389ac426970fc37b1aeaaacb2d3338a386070130f1',
 'linspectacles/initramfs-inspector.png': 'f1a7d54e268b0e4f639f2bd344fe290e61bfb738f1e6163aa483b57b33f15186',
 'linspectacles/input-devices.png': 'ff51d09521ec190653bb3dc12ca8bf4763e6464c7784d1daf2127d07523e341c',
 'linspectacles/installed-software.png': '6e8eccee6281767103876c73c1bc9d0c998a0bb04590ef462069fcb3b03416da',
 'linspectacles/interrupts-inspector.png': '0c00ebf8e3942177d775333bb22f20fa67b79a544b5d6592b0b42e112b371334',
 'linspectacles/ipc-inspector.png': 'c03534f6d795e53d7774631d2637c1da0f8d9954b7bb2bd1b972fd621adb5a0e',
 'linspectacles/journal-inspector.png': 'adcb9fb2c70048678635608e4782ba0aabbca00159b2486d9061322496f3b361',
 'linspectacles/kernel-modules.png': '6988a04fd9ec57b3259f276b0f5b170bf134eb4c571320a360c1d20d73395b62',
 'linspectacles/kernel-pressure.png': '9a7361c4c324fd6ee9f66449ffd94aee6ea33fafcea0dd9d0c28ea4e6ab057d5',
 'linspectacles/kernel-ring-buffer.png': '199df3769e494ae2801828e563667ea3e0a2c1eab8d9e9e5fff95f9d95e5b6b4',
 'linspectacles/kernel-tunables.png': 'cce4e4c59e6fafa83d017132bbc7191fb7ba247c127994ae4abb3a458f46dffa',
 'linspectacles/linspectacles-hub.png': '9a2783924ca68422842a5a4f0a249f97696e1d5c7b8982b8bb526367837f78c5',
 'linspectacles/linux-resmon.png': '0c0d2a56a4914fc0dff017385dc5546962bafc038fd67fe10b2259deef6dfdb2',
 'linspectacles/login-inspector.png': 'c072ec9df6a753a2d5a6eb8cc0fb38959ff9685543ebf41930a8507e06afbedf',
 'linspectacles/mounted-filesystems.png': '137f87a69bd3711be41e2574849433c61139cd43db53bb9cf9d9db2870105178',
 'linspectacles/namespace-inspector.png': 'b5ee388346c303e0f5719533b8014b4eb8b71939c47dd0f3a82fe00aef403679',
 'linspectacles/path-inspector.png': 'ab8b97bd170f102231b5357092c3097bae49013fa92fc4f2e947efb517be849d',
 'linspectacles/power-thermal-inspector.png': '41adbb230d687d62bdb7ba2e0382149fd9da874b4492df4f9d74688320d79090',
 'linspectacles/problem-finder.png': '422f2fd74a646001b16a452c93e0c59e308447b13e1c3217a002d7e10f3315d5',
 'linspectacles/python-packages.png': 'ff012945977c14d8a96ccebfd2ae7ff7868ca6dff278e0b7ebb6591ab67b2eef',
 'linspectacles/resolver-inspector.png': '511864799e03cb7fc33e1f42a1abf0a77a906f42620086b75a122d17c0e5ad4f',
 'linspectacles/scheduler-inspector.png': '41405aa93632fbcc29451b76ab7ee4be230ff57c1b975734ee4d13fb4b43c6fa',
 'linspectacles/selinux-inspector.png': 'b239ba10e9cde9145bb76c2d8d35debc76012a572187cc8d07d7c0902a3623b2',
 'linspectacles/systemd-inspector.png': '8b66b8efc2cf26f0ee861695ee396ce369b2c8dbf00b869cc0dcc89562d2ed6e',
 'linspectacles/timekeeping-inspector.png': '04f83eaf70be7a11cf1b2f086da44b19883d2e0482a0fefca65870cb13a01cb7',
 'linspectacles/tpm-inspector.png': '7cf28b3889ed9886920650370eeafba2b9f88138ed3a43923e2e207002e7786b',
 'linspectacles/tty-inspector.png': '3eb1205bb09a33d6f9735c76c73e58ee2812972ed13db5c0aa9e8ccbe58cfa3b',
 'linspectacles/virtualisation-inspector.png': 'da6e17432a83c3947281da1981f8b685162efd589a1a7ab179e446c0ce1a2731',
 'linspectacles/xdg-portals.png': '07d7ee60726259d7b82d3bedebcd6f5793acf81969bec9d16dab832d61e97847',
 'suite-pythoine/Screenshot_20260918_122645.png': '323b26bf1ae647148023dc6d8f5f44002ad9264ba5a904da7913305260bea205',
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
    for name in ('linspectacles','suite-pythoine'):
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
FACTORY_FILES = {'factories/README.md': '8bf2087c730a123ae354eb99c5695d0ad5601fc3276f1343ec0e76f0bc2a236a',
 'factories/linspectacles-github-release-factory/README.md': '6e8efb49dd97b7ac7bbdaf730a5eaf5f33bca0b6472f9eb9c6a28e780d93e61b',
 'factories/linspectacles-github-release-factory/factory.json': '46d9e5eca4e7a290929cf11a837b409aee8af0242f87760a31171de1cd16f8f0',
 'factories/linspectacles-github-release-factory/payload.zip': '54f109a856e15cf25c112491e5fb803c344fdac9d83383f2fcb43e78f7420471',
 'factories/linspectacles-rpm-factory/README.md': '7c8e57bc08198a7d9d1b783286c60e754c6b610f5b791897165e2f1517536764',
 'factories/linspectacles-rpm-factory/factory.json': '7b7686ef34d2a0c9c8a05198ce42fe77204f2bea2d8cc5245491b2b36a9743b4',
 'factories/linspectacles-rpm-factory/payload.zip': '9c3a3c8fe3d99befdf9991dfb671bca03278d1b9445f3d94a959bfdaf2b1199d',
 'factories/pythoine-appimage-factory/README.md': '2688083987b71223a085f68c1623a7f670a22b20351b961bcd84443ebab98202',
 'factories/pythoine-appimage-factory/factory.json': '1b2a041a5aa241e14f6cb59a6b1357b123f70c43e994ea0fc979268220eae342',
 'factories/pythoine-appimage-factory/payload.zip': '34f8316fad119f3cd4a5f00478a64bba1c580441142fa7f29c0858de5cf44251',
 'factories/pythoine-exe-factory/README.md': '6231abea328111a587e9e99e1b81ab453a8e9957215e906e16c6dd9906c33b51',
 'factories/pythoine-exe-factory/factory.json': '6c3f1210a7fc61717f7081e782f93a3f0b082327df8baa65109eb3fec6d94ba2',
 'factories/pythoine-exe-factory/payload.zip': '10dc67ef997dc3ecf23ec7b54b7adab130ac4e398422ae3427a0663e61654d32',
 'factories/pythoine-flatpak-factory/README.md': '85a3ff980102ff76ff0356653ad32015c811298875408ac5a48fb1d9876283ed',
 'factories/pythoine-flatpak-factory/factory.json': '807098309df280bd911e5d2d88a380f77210de36d73e2ccf60fa0f5ab9613dc3',
 'factories/pythoine-flatpak-factory/payload.zip': '1f48aca70f3a6d2333d4d4c74ea66b3f366f2ddf341214360f2716af8681cba6'}
FACTORY_DIRS = ('factories', 'factories/linspectacles-github-release-factory', 'factories/linspectacles-rpm-factory', 'factories/pythoine-appimage-factory', 'factories/pythoine-exe-factory', 'factories/pythoine-flatpak-factory')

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

def check():
    if not __debug__: raise RuntimeError('Release gate must run without optimization')
    assert sha(ROOT/'README.md')==EXPECTED,'Root profile README changed; release refused'
    assert sha(ROOT/'brunonlinespace/assets/brunonlinespace.png')==LOGO_EXPECTED,'Canonical logo changed'
    check_repository_assets()
    check_factory_collection()
    d=json.loads((ROOT/'suite-pythoine-component.json').read_text());assert d['id']=='brunonlinespace' and d['version']=='0.1.2'
    assert d['desktop_id']=='io.github.brunonlinespace.brunonlinespace' and (ROOT/d['icon']).is_file()
    assets=ROOT/'brunonlinespace/assets';assert (assets/(d['desktop_id']+'.desktop')).is_file()
    assert ET.parse(assets/(d['desktop_id']+'.metainfo.xml')).getroot().findtext('id')==d['desktop_id']
    assert (ROOT/'main.py').read_bytes().startswith(b'#!/usr/bin/env python3\n')
    if sys.platform!='win32':assert (ROOT/'main.py').stat().st_mode & stat.S_IXUSR
    expected={}
    for line in (ROOT/'SOURCE_MANIFEST.sha256').read_text().splitlines():
        digest,name=line.split('  ',1);expected[name]=digest
    files={p.relative_to(ROOT).as_posix():sha(p) for p in ROOT.rglob('*') if p.is_file() and p.name!='SOURCE_MANIFEST.sha256' and '__pycache__' not in p.parts}
    assert files==expected,'Source manifest mismatch'
    print('Release gate passed: immutable README/logo and repository assets, factory collection, desktop identity, launcher, complete source manifest')
if __name__=='__main__':check()
