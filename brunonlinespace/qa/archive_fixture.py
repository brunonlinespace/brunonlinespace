"""Packaging-only QA helper: restore archived adapter package files into temporary test stores."""
import tempfile,zipfile
from pathlib import Path
from brunonlinespace.qa.check_release import ROOT

ADAPTER_ARCHIVES = {('linspectacles-github-release-factory', '0.1.0'): 'brunonlinespace/releases/GitHub-Release/261116_1833_0.1.0/linspectacles-github-release-factory-0.1.0-adapter-from-collection.zip',
 ('linspectacles-github-release-factory', '0.1.1'): 'brunonlinespace/releases/GitHub-Release/261207_1147_0.1.1/linspectacles-github-release-factory-0.1.1-adapter-from-collection.zip',
 ('linspectacles-github-release-factory', '0.1.2'): 'brunonlinespace/releases/GitHub-Release/261216_1727_0.1.2/github-release-factory-0.1.2.zip',
 ('linspectacles-github-release-factory', '0.1.3'): 'brunonlinespace/releases/GitHub-Release/261216_1821_0.1.3/github-release-factory-0.1.3.zip',
 ('linspectacles-hub-goodies-rpm-factory', '0.0.1'): 'brunonlinespace/releases/RPM/261207_1359_Hub-Goodies-0.0.1/LinSpectacles-Hub-Goodies-RPM-Factory-0.0.1-adapter.zip',
 ('linspectacles-hub-goodies-rpm-factory', '0.0.2'): 'brunonlinespace/releases/RPM/261221_0015_Hub-Goodies-0.0.2/LinSpectacles-Hub-Goodies-RPM-Factory-0.0.2-adapter.zip',
 ('linspectacles-module-zip-factory', '0.0.1'): 'brunonlinespace/releases/Assorted/261207_1147_Module-ZIP-0.0.1/linspectacles-module-zip-factory-0.0.1-adapter-from-collection.zip',
 ('linspectacles-readme-checker-factory', '1.1'): 'brunonlinespace/releases/README-Checker/261207_2059_1.1/LinSpectacles-README-Checker-Factory-1.1-adapter.zip',
 ('linspectacles-rpm-factory', '0.0.4'): 'brunonlinespace/releases/RPM/261116_2017_Applets-0.0.4/linspectacles-applets-rpm-factory-0.0.4-adapter-from-collection.zip',
 ('linspectacles-rpm-factory', '5'): 'brunonlinespace/releases/RPM/261223_1654_RPM-5/LinSpectacles-RPM-Factory-5-adapter.zip',
 ('linspectacles-rpm-factory', '6'): 'brunonlinespace/releases/RPM/261226_1728_RPM-6/LinSpectacles-RPM-Factory-6-adapter.zip',
 ('manifest-maker', '1'): 'brunonlinespace/releases/Assorted/261226_1929_Manifest-Maker-1/Manifest-Maker-1-adapter.zip',
 ('pythoine-appimage-factory', '10'): 'brunonlinespace/releases/AppImage/261205_1953_10/Pythoine-Universal-AppImage-Factory-10-adapter-from-collection.zip',
 ('pythoine-appimage-factory', '9'): 'brunonlinespace/releases/AppImage/261129_0042_9/Pythoine-Universal-AppImage-Factory-9-adapter-from-collection.zip',
 ('pythoine-appimage-factory-10x', '10X'): 'brunonlinespace/releases/AppImage-X/261205_2329_10X/Pythoine-Universal-AppImage-Factory-10X-adapter.zip',
 ('pythoine-appimage-factory-10x', '10X-01'): 'brunonlinespace/releases/AppImage-X/261206_0126_10X-01/Pythoine-Universal-AppImage-Factory-10X-01-adapter.zip',
 ('pythoine-appimage-factory-10x', '10X-02'): 'brunonlinespace/releases/AppImage-X/261206_0143_10X-02/Pythoine-Universal-AppImage-Factory-10X-02-adapter.zip',
 ('pythoine-appimage-factory-10x', '10X-03'): 'brunonlinespace/releases/AppImage-X/261208_2208_10X-03/Pythoine-Universal-AppImage-Factory-10X-03-adapter.zip',
 ('pythoine-appimage-factory-10x', '10X-04'): 'brunonlinespace/releases/AppImage-X/261208_2318_10X-04/Pythoine-Universal-AppImage-Factory-10X-04-adapter.zip',
 ('pythoine-appimage-factory-10x', '10X-05'): 'brunonlinespace/releases/AppImage-X/261209_1714_10X-05/Pythoine-Universal-AppImage-Factory-10X-05-adapter.zip',
 ('pythoine-appimage-factory-10x', '10X-06'): 'brunonlinespace/releases/AppImage-X/261211_0116_10X-06/Pythoine-Universal-AppImage-Factory-10X-06-adapter.zip',
 ('pythoine-exe-factory', '8'): 'brunonlinespace/releases/EXE/261129_1519_8/Pythoine-EXE-Factory-8-source-adapter-from-collection.zip',
 ('pythoine-exe-factory-8x', '8X'): 'brunonlinespace/releases/EXE-X/261205_2329_8X/Pythoine-Universal-EXE-Factory-8X-adapter.zip',
 ('pythoine-exe-factory-8x', '8X-01'): 'brunonlinespace/releases/EXE-X/261206_0126_8X-01/Pythoine-Universal-EXE-Factory-8X-01-adapter.zip',
 ('pythoine-exe-factory-8x', '8X-02'): 'brunonlinespace/releases/EXE-X/261206_0143_8X-02/Pythoine-Universal-EXE-Factory-8X-02-adapter.zip',
 ('pythoine-flatpak-factory', '1'): 'brunonlinespace/releases/Flatpak/261205_1613_1/Pythoine-Universal-Flatpak-Factory-1-adapter-from-collection.zip',
 ('pythoine-flatpak-factory', '4'): 'brunonlinespace/releases/Flatpak/261205_1733_4/Pythoine-Universal-Flatpak-Factory-4-adapter.zip',
 ('pythoine-flatpak-factory', '5'): 'brunonlinespace/releases/Flatpak/261205_1957_5/Pythoine-Universal-Flatpak-Factory-5-adapter.zip',
 ('pythoine-flatpak-factory', '6'): 'brunonlinespace/releases/Flatpak/261205_2010_6/Pythoine-Universal-Flatpak-Factory-6-adapter.zip'}
BASELINE_VERSIONS = {'linspectacles-github-release-factory': '0.1.1',
 'linspectacles-hub-goodies-rpm-factory': '0.0.1',
 'linspectacles-module-zip-factory': '0.0.1',
 'linspectacles-readme-checker-factory': '1.1',
 'linspectacles-rpm-factory': '0.0.4',
 'manifest-maker': '1',
 'pythoine-appimage-factory': '10',
 'pythoine-appimage-factory-10x': '10X-05',
 'pythoine-exe-factory': '8',
 'pythoine-exe-factory-8x': '8X-02',
 'pythoine-flatpak-factory': '6'}

def extract_adapter(store, factory_id, version=None):
    version = version or BASELINE_VERSIONS[factory_id]
    archive = ROOT/ADAPTER_ARCHIVES[factory_id, version]
    destination = Path(store)/factory_id
    destination.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        descriptor = next(n for n in z.namelist() if n.endswith('/factory.json'))
        prefix = descriptor.rsplit('/',1)[0]+'/'
        for name in z.namelist():
            if not name.startswith(prefix) or name.endswith('/'): continue
            relative = name[len(prefix):]
            assert '/' not in relative and relative not in ('', '.', '..')
            (destination/relative).write_bytes(z.read(name))
    return destination

def archived_factory(test, factory_id, version=None):
    tmp = tempfile.TemporaryDirectory(prefix='archived-adapter-')
    test.addCleanup(tmp.cleanup)
    return extract_adapter(Path(tmp.name), factory_id, version)
