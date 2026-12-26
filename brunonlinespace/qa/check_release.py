#!/usr/bin/env python3
"""Independent immutable-profile, brand and package gate; expected digests change only on explicitly authorised edits."""
from pathlib import Path
import hashlib,json,stat,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
# 1.1.9: supplied profile README with authorised release version; official screenshot-free root.
EXPECTED='8bf7984dc4c42f84086642a11665c4ee34b461e2f53fcb220422b09cb5d1b265'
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

# Pinned original archived factory deliveries and original/derived adapter packages.
RELEASE_FILES = {'brunonlinespace/releases/AppImage-X/261205_2329_10X/Pythoine-Universal-AppImage-Factory-10X-adapter.zip': '48b17a5b358dd8fc2845f39c545c1804975af9becfab914b3eba9670c98b7b11',
 'brunonlinespace/releases/AppImage-X/261205_2329_10X/Pythoine-Universal-AppImage-Factory-10X.zip': '3195b21e3f8b59b789639f5f5cd4cf608331860385b88c29a03784a764d22299',
 'brunonlinespace/releases/AppImage-X/261206_0126_10X-01/Pythoine-Universal-AppImage-Factory-10X-01-adapter.zip': '11e803f027e1befb54b5750d1109189b7844bbf20fec7ee0bf39e107e79db242',
 'brunonlinespace/releases/AppImage-X/261206_0126_10X-01/Pythoine-Universal-AppImage-Factory-10X-01.zip': '160508ae268e574670d7d566afef605808539681b9a6725ef55b0830a310b5e0',
 'brunonlinespace/releases/AppImage-X/261206_0143_10X-02/Pythoine-Universal-AppImage-Factory-10X-02-adapter.zip': '5c27f275f2a4ea0ffaa885302dc2b78f8237e0619a6c4e56bf7aa06f15b1af0a',
 'brunonlinespace/releases/AppImage-X/261206_0143_10X-02/Pythoine-Universal-AppImage-Factory-10X-02.zip': '628c971753487b7038bf894128d1b636e9264b603be02ec1a62eebc39839a5b2',
 'brunonlinespace/releases/AppImage-X/261208_2208_10X-03/Pythoine-Universal-AppImage-Factory-10X-03-adapter.zip': '7f1d8bc211a03e5a50300fc4f2dc0f5edce7176b26fac506335789369f16e7c6',
 'brunonlinespace/releases/AppImage-X/261208_2208_10X-03/Pythoine-Universal-AppImage-Factory-10X-03.zip': '399a478dc326c1306e129827c5f49415e8df20f870414d88ff33fa53b7778c47',
 'brunonlinespace/releases/AppImage-X/261208_2318_10X-04/Pythoine-Universal-AppImage-Factory-10X-04-adapter.zip': '6ca5d99c66136293b9751ef81fb6678a1ad7829802f06eed7c33b2a8031d8da7',
 'brunonlinespace/releases/AppImage-X/261208_2318_10X-04/Pythoine-Universal-AppImage-Factory-10X-04.zip': 'a61e144a556c7a39d6c8802d974936ee0fa598de1224b276cb64bc837f093e62',
 'brunonlinespace/releases/AppImage-X/261209_1714_10X-05/Pythoine-Universal-AppImage-Factory-10X-05-adapter.zip': '73c06fa94c945426b0c91274186ad8055e9d29cb099bff0f1b547a56ca658507',
 'brunonlinespace/releases/AppImage-X/261209_1714_10X-05/Pythoine-Universal-AppImage-Factory-10X-05.zip': '25836deefe362754816b8c503281784f90f8fd25d732fb9006ed5e17a09b70df',
 'brunonlinespace/releases/AppImage-X/261211_0116_10X-06/Pythoine-Universal-AppImage-Factory-10X-06-adapter.zip': 'cf2d842196ae295dce3da2284b2c97884ac77b25ccbc41c8d2cffc6880adfde1',
 'brunonlinespace/releases/AppImage-X/261211_0116_10X-06/Pythoine-Universal-AppImage-Factory-10X-06.zip': 'f02409ea39e13c55c282d6a79be9f2f598bcf1c9d9d49b6fce5dedafa1419698',
 'brunonlinespace/releases/AppImage/261128_1858_0.1.0-prototype/Pythoine-Universal-AppImage-Factory-0.1.0-prototype.zip': 'cffa977c3da7dc452d6f2c06bed8732f2ba117dd41a6d22e6d21579942986f92',
 'brunonlinespace/releases/AppImage/261128_1913_0.1.1-canary/Pythoine-Universal-AppImage-Factory-0.1.1-canary.zip': 'f562c83d16d026f87626c2c6619464b3c84df83b9e624d291aa5e7fb985c36ce',
 'brunonlinespace/releases/AppImage/261128_2031_0.2.0/Pythoine-Universal-AppImage-Factory-0.2.0.zip': 'a2f9d4b2009be1c5a09ea2307665915858041c0c0e3478062caf91937de30b57',
 'brunonlinespace/releases/AppImage/261128_2106_0.3.0/Pythoine-Universal-AppImage-Factory-0.3.0.zip': '76352da2678cb448574311071de9846c58c7e7aa42e0d7b28569f9294c09bff6',
 'brunonlinespace/releases/AppImage/261128_2111_4/Pythoine-Universal-AppImage-Factory-4.zip': 'd24fddf33cbca7221bcf11ca849a476838775336a1dd01eb312ffdd9f35c53dc',
 'brunonlinespace/releases/AppImage/261128_2117_5/Pythoine-Universal-AppImage-Factory-5.zip': '3535d8163b2ee2f0740f5f20b8676f6391b9ebae6191728860d7b6192c48c659',
 'brunonlinespace/releases/AppImage/261128_2124_6/Pythoine-Universal-AppImage-Factory-6.zip': 'cda424c029902ac8ca3d003114b1df33b4b2e94a283cb28ab15e9e1d8606bacd',
 'brunonlinespace/releases/AppImage/261128_2241_7/Pythoine-Universal-AppImage-Factory-7.zip': '210c94967c35e15c23a14582f48942293811efe815120c1baabb271c7b276660',
 'brunonlinespace/releases/AppImage/261128_2337_8/Pythoine-Universal-AppImage-Factory-8.zip': '9335bdb4d0b2e3d05eb83996e9b8c211cb7d4e52698d30f54897c8f6b190388d',
 'brunonlinespace/releases/AppImage/261129_0042_9/Pythoine-Universal-AppImage-Factory-9-adapter-from-collection.zip': '00730e4a1c6b90e701804042e88f62dfb09e3ccdb848f4633e976f9d1fe22609',
 'brunonlinespace/releases/AppImage/261129_0042_9/Pythoine-Universal-AppImage-Factory-9.zip': '34f8316fad119f3cd4a5f00478a64bba1c580441142fa7f29c0858de5cf44251',
 'brunonlinespace/releases/AppImage/261205_1953_10/Pythoine-Universal-AppImage-Factory-10-adapter-from-collection.zip': 'ff01c3a19d727341581866d6afd41c44983f75c4567664feb26c0861883dbc06',
 'brunonlinespace/releases/AppImage/261205_1953_10/Pythoine-Universal-AppImage-Factory-10.zip': '36bd45f2b3b4cfa9575f71a347fd7b128f63a91d5b9af063e89c32a237529c32',
 'brunonlinespace/releases/Assorted/261207_1147_Module-ZIP-0.0.1/linspectacles-module-zip-factory-0.0.1-adapter-from-collection.zip': '165948f2e5b6ab35733a94e6de35c6b490c1d2c4406e656c48c3d288e9806810',
 'brunonlinespace/releases/Assorted/261207_1147_Module-ZIP-0.0.1/linspectacles-module-zip-factory-0.0.1.zip': '58c988beef2c59804cf620c673bdde3a3b373d510b9055e9dcf681831cc36719',
 'brunonlinespace/releases/Assorted/261226_1929_Manifest-Maker-1/Manifest-Maker-1-adapter.zip': '306d8b28fa24ed855df521ea162ff21b73283850e1932dfbcdc01045d96b5895',
 'brunonlinespace/releases/Assorted/261226_1929_Manifest-Maker-1/Manifest-Maker-1.zip': 'ea6f463d1c99f23d7fdb7750ffe2dcf4b3179cfb92f8a60b9bd7e7f818dd8cab',
 'brunonlinespace/releases/EXE-X/261205_2329_8X/Pythoine-Universal-EXE-Factory-8X-adapter.zip': '9904e9c4cefbadb8863d8c8d0e706a87858be56286e2b3d0c97c4b4fc879ce92',
 'brunonlinespace/releases/EXE-X/261205_2329_8X/Pythoine-Universal-EXE-Factory-8X.zip': '6082c108de5f1d5bede1531fd102540b14bb71922ac7fffba17a2a73debf25fb',
 'brunonlinespace/releases/EXE-X/261206_0126_8X-01/Pythoine-Universal-EXE-Factory-8X-01-adapter.zip': '86693d4123e5eb0a066f1e4a8cd69751a31144b7811f6353d4eb23f930d79a1f',
 'brunonlinespace/releases/EXE-X/261206_0126_8X-01/Pythoine-Universal-EXE-Factory-8X-01.zip': 'bf0d144f808160142d0216ef291a3ae3a6fdfdde78bf7be5ef6ceff786e18673',
 'brunonlinespace/releases/EXE-X/261206_0143_8X-02/Pythoine-Universal-EXE-Factory-8X-02-adapter.zip': '18dc4f584d48938596cb6e0bf4b5e2a70477b63a4fca8b320cd2dc9a261653ca',
 'brunonlinespace/releases/EXE-X/261206_0143_8X-02/Pythoine-Universal-EXE-Factory-8X-02.zip': '15afa52998fd137bdbfe083245c0a36300c6349ab6249650b3ab42c1579123c2',
 'brunonlinespace/releases/EXE/261128_1852_0.1/Pythoine-EXE-Factory-0.1-source.zip': '40af8200064a1043ba0cde9b60ade874686cae9e6309c133c229748ab7ab9df0',
 'brunonlinespace/releases/EXE/261129_1036_0.1.1/Pythoine-EXE-Factory-0.1.1-source.zip': '6a7305bc7fe9ea9e1f90f60c3ebb99932d3389c0688ebb5692e2e32982494cb3',
 'brunonlinespace/releases/EXE/261129_1042_0.1.2/Pythoine-EXE-Factory-0.1.2-source.zip': 'e6719c885ec4375ef9727b7cddc5a37c67deefdef3b90c607987ccc108e01ca8',
 'brunonlinespace/releases/EXE/261129_1051_4/Pythoine-EXE-Factory-4-source.zip': 'ae5ec9b062c4654cf76c771fd54a1957b7ec76972cb99236ad42fb94fc91ec10',
 'brunonlinespace/releases/EXE/261129_1139_5/Pythoine-EXE-Factory-5-source.zip': '1a6bb2c9a27010462acf7d663e58965e4c02bc379d43c1ef1d5723674b571fbf',
 'brunonlinespace/releases/EXE/261129_1148_6/Pythoine-EXE-Factory-6-source.zip': '26f5bfaba32f8b91cbc91373510446fb6d75460e3233d306bf79dea1884056c0',
 'brunonlinespace/releases/EXE/261129_1159_7/Pythoine-EXE-Factory-7-source.zip': '63692df7ef3d3a6fa788ec4e687664b39116cd1b7bb7d34ca81736c63380779b',
 'brunonlinespace/releases/EXE/261129_1519_8/Pythoine-EXE-Factory-8-source-adapter-from-collection.zip': 'f57f31637b9e128c3d75cb162def9ee2d380710f5aa1783c60058e77552683aa',
 'brunonlinespace/releases/EXE/261129_1519_8/Pythoine-EXE-Factory-8-source.zip': '10dc67ef997dc3ecf23ec7b54b7adab130ac4e398422ae3427a0663e61654d32',
 'brunonlinespace/releases/Flatpak/261205_1613_1/Pythoine-Universal-Flatpak-Factory-1-adapter-from-collection.zip': '4a0ef7eae3ea89c1ebf2ebeb85c9828c9f99168b4249e27115c66937ff94683a',
 'brunonlinespace/releases/Flatpak/261205_1613_1/Pythoine-Universal-Flatpak-Factory-1.zip': '1f48aca70f3a6d2333d4d4c74ea66b3f366f2ddf341214360f2716af8681cba6',
 'brunonlinespace/releases/Flatpak/261205_1640_2/Pythoine-Universal-Flatpak-Factory-2.zip': '4b1e88b34e70693321875e87451afd6c3f6a0b7e3bfc6b7e8d6b708e41efd721',
 'brunonlinespace/releases/Flatpak/261205_1705_3/Pythoine-Universal-Flatpak-Factory-3.zip': '83fba352cff0557b3d0c1012b64e5b3e89f3027c7218bdb26d156aefef027e88',
 'brunonlinespace/releases/Flatpak/261205_1733_4/Pythoine-Universal-Flatpak-Factory-4-adapter.zip': 'b4834cdfb404b6d07adedd280e2ef38c4dc9d87062aadc53772102124d23c0cc',
 'brunonlinespace/releases/Flatpak/261205_1733_4/Pythoine-Universal-Flatpak-Factory-4.zip': '37c30d05fc158d04cfbe46b5c6dad6fc8f34f19c0d1d228bf14e99bd77a14ce4',
 'brunonlinespace/releases/Flatpak/261205_1957_5/Pythoine-Universal-Flatpak-Factory-5-adapter.zip': '8fd81fa57aea08b079e46fd64be08138521b4a5775e361c5072150cddc782dc7',
 'brunonlinespace/releases/Flatpak/261205_1957_5/Pythoine-Universal-Flatpak-Factory-5.zip': 'dbf45e9d88a7f16af22103d850108d7d8d9a29156bfa6346b50c395d8753d044',
 'brunonlinespace/releases/Flatpak/261205_2010_6/Pythoine-Universal-Flatpak-Factory-6-adapter.zip': '985c29d0a26a3235b3efbcbac2caa077219117794405b776e4944365ddf3491e',
 'brunonlinespace/releases/Flatpak/261205_2010_6/Pythoine-Universal-Flatpak-Factory-6.zip': 'f32ab929fabc43a956ff0aa2361745623b77d8001a8c030e13a7c74fdbc1f05d',
 'brunonlinespace/releases/GitHub-Release/261116_1833_0.1.0/linspectacles-github-release-factory-0.1.0-adapter-from-collection.zip': '98f89427495fa4fc515b5580fbc4d4383e404e8bbebe527661f23cdfa8386f08',
 'brunonlinespace/releases/GitHub-Release/261116_1833_0.1.0/linspectacles-github-release-factory-0.1.0.zip': '54f109a856e15cf25c112491e5fb803c344fdac9d83383f2fcb43e78f7420471',
 'brunonlinespace/releases/GitHub-Release/261207_1147_0.1.1/linspectacles-github-release-factory-0.1.1-adapter-from-collection.zip': '50fefbe978f63b7ddcf95e52ca7860d3b91e04dca8812005fa0c02234a5d22e3',
 'brunonlinespace/releases/GitHub-Release/261207_1147_0.1.1/linspectacles-github-release-factory-0.1.1.zip': 'a5c642a7c49845a92e57c46879bdb5a13e0425fbff6bb1a340f6b40cce711403',
 'brunonlinespace/releases/GitHub-Release/261216_1727_0.1.2/github-release-factory-0.1.2.zip': '43284ec0584ce3308cb1913f546f94b7b188d053baec531aca1bd958db070b81',
 'brunonlinespace/releases/GitHub-Release/261216_1821_0.1.3/github-release-factory-0.1.3.zip': 'addabd9af17a05f2dacb9b27bd345bc75cbb1c3b98f24418c1da942920ce8df5',
 'brunonlinespace/releases/README-Checker/261207_2059_1.1/LinSpectacles-README-Checker-Factory-1.1-adapter.zip': 'e82df84654a0567fef3a00c75678324047f90ced8573592517bde6b8027c2c4d',
 'brunonlinespace/releases/README-Checker/261207_2059_1.1/LinSpectacles-README-Checker-Factory-1.1.zip': '54592b03ad94000617f8f3fcc1f8e466cab79d82d501c2a7aead7282192434c0',
 'brunonlinespace/releases/RPM/261116_1810_Applets-0.0.1/linspectacles-applets-rpm-factory-0.0.1.zip': '23f0557f0c6b518a3bbb48631339cc3c71bd75ec806b2a8313f2525eea0e1f68',
 'brunonlinespace/releases/RPM/261116_1953_Applets-0.0.2/linspectacles-applets-rpm-factory-0.0.2.zip': '407f8bac900a5039cd60bde5beb6da3d30a68e47464773cff4ae436433d3b031',
 'brunonlinespace/releases/RPM/261116_2008_Applets-0.0.3/linspectacles-applets-rpm-factory-0.0.3.zip': '600184313314c8001feadff7c133e8e91d84a4fb919c5e49c21972894bdbe208',
 'brunonlinespace/releases/RPM/261116_2017_Applets-0.0.4/linspectacles-applets-rpm-factory-0.0.4-adapter-from-collection.zip': '021c22d8fc829d8ab356909a2ce513e6690c5d06861a56a960287dc90c54a4ea',
 'brunonlinespace/releases/RPM/261116_2017_Applets-0.0.4/linspectacles-applets-rpm-factory-0.0.4.zip': 'f5ea734d11660a3117153d43027ff1482afe3be350c74c708b3b81ebeca5e689',
 'brunonlinespace/releases/RPM/261116_2158_Applets-0.0.5/linspectacles-applets-rpm-factory-0.0.5.zip': '839db6e978676e7577b37a22b31a9c4824b21255f939b3434d22e3d7b28a217e',
 'brunonlinespace/releases/RPM/261116_2233_Applets-0.0.6/linspectacles-applets-rpm-factory-0.0.6.zip': 'b00327806f0a95789271795ed80212ccf4d482b91f92c059fc3027d871706069',
 'brunonlinespace/releases/RPM/261116_2240_Applets-0.0.7/linspectacles-applets-rpm-factory-0.0.7.zip': '6acfd0ddaca4c0bed6440152d19326f786237513f6999e24dd30a0b7c8b47360',
 'brunonlinespace/releases/RPM/261207_1359_Hub-Goodies-0.0.1/LinSpectacles-Hub-Goodies-RPM-Factory-0.0.1-adapter.zip': '5257e52c08ae8e6628db7779eeeeccc0be3646c9a21ccdd0c374c05e63ca2a3d',
 'brunonlinespace/releases/RPM/261207_1359_Hub-Goodies-0.0.1/LinSpectacles-Hub-Goodies-RPM-Factory-0.0.1.zip': 'f1820d1c44450c448ae07f20b26756380254405846aadd8ba689cbd6c91e84cc',
 'brunonlinespace/releases/RPM/261221_0015_Hub-Goodies-0.0.2/LinSpectacles-Hub-Goodies-RPM-Factory-0.0.2-adapter.zip': '88f23cf643aafca8c125218ae0d05563a8fd972aca2c311243979dab04d286c6',
 'brunonlinespace/releases/RPM/261223_1654_RPM-5/LinSpectacles-RPM-Factory-5-adapter.zip': '32ce3cce97023c3899253336a0f23809a8fbc81ce49fbeba0c0daac838106188',
 'brunonlinespace/releases/RPM/261223_1654_RPM-5/LinSpectacles-RPM-Factory-5.zip': '0efabe601d3b1f766a0542d8b359b90b5b914ac19d8b91e5a8199b85c7532d84',
 'brunonlinespace/releases/RPM/261226_1728_RPM-6/LinSpectacles-RPM-Factory-6-adapter.zip': '97135a9d4c2deefb6dcfe7700952f65f0f2f7572ac66840f4d65573326effd62',
 'brunonlinespace/releases/RPM/261226_1728_RPM-6/LinSpectacles-RPM-Factory-6.zip': '9f2198e8bf6e74fbe3b5c2e50a413bfd5aecd51d1ec05350a31946753fe48650',
 'brunonlinespace/releases/release-register.md': '04bbd790a61b69004abaaeb8168b3ae80a296db4802569469fc8c6c46f0a2082'}
RELEASE_DIRS = ('brunonlinespace/releases',
 'brunonlinespace/releases/AppImage',
 'brunonlinespace/releases/AppImage-X',
 'brunonlinespace/releases/AppImage-X/261205_2329_10X',
 'brunonlinespace/releases/AppImage-X/261206_0126_10X-01',
 'brunonlinespace/releases/AppImage-X/261206_0143_10X-02',
 'brunonlinespace/releases/AppImage-X/261208_2208_10X-03',
 'brunonlinespace/releases/AppImage-X/261208_2318_10X-04',
 'brunonlinespace/releases/AppImage-X/261209_1714_10X-05',
 'brunonlinespace/releases/AppImage-X/261211_0116_10X-06',
 'brunonlinespace/releases/AppImage/261128_1858_0.1.0-prototype',
 'brunonlinespace/releases/AppImage/261128_1913_0.1.1-canary',
 'brunonlinespace/releases/AppImage/261128_2031_0.2.0',
 'brunonlinespace/releases/AppImage/261128_2106_0.3.0',
 'brunonlinespace/releases/AppImage/261128_2111_4',
 'brunonlinespace/releases/AppImage/261128_2117_5',
 'brunonlinespace/releases/AppImage/261128_2124_6',
 'brunonlinespace/releases/AppImage/261128_2241_7',
 'brunonlinespace/releases/AppImage/261128_2337_8',
 'brunonlinespace/releases/AppImage/261129_0042_9',
 'brunonlinespace/releases/AppImage/261205_1953_10',
 'brunonlinespace/releases/Assorted',
 'brunonlinespace/releases/Assorted/261207_1147_Module-ZIP-0.0.1',
 'brunonlinespace/releases/Assorted/261226_1929_Manifest-Maker-1',
 'brunonlinespace/releases/EXE',
 'brunonlinespace/releases/EXE-X',
 'brunonlinespace/releases/EXE-X/261205_2329_8X',
 'brunonlinespace/releases/EXE-X/261206_0126_8X-01',
 'brunonlinespace/releases/EXE-X/261206_0143_8X-02',
 'brunonlinespace/releases/EXE/261128_1852_0.1',
 'brunonlinespace/releases/EXE/261129_1036_0.1.1',
 'brunonlinespace/releases/EXE/261129_1042_0.1.2',
 'brunonlinespace/releases/EXE/261129_1051_4',
 'brunonlinespace/releases/EXE/261129_1139_5',
 'brunonlinespace/releases/EXE/261129_1148_6',
 'brunonlinespace/releases/EXE/261129_1159_7',
 'brunonlinespace/releases/EXE/261129_1519_8',
 'brunonlinespace/releases/Flatpak',
 'brunonlinespace/releases/Flatpak/261205_1613_1',
 'brunonlinespace/releases/Flatpak/261205_1640_2',
 'brunonlinespace/releases/Flatpak/261205_1705_3',
 'brunonlinespace/releases/Flatpak/261205_1733_4',
 'brunonlinespace/releases/Flatpak/261205_1957_5',
 'brunonlinespace/releases/Flatpak/261205_2010_6',
 'brunonlinespace/releases/GitHub-Release',
 'brunonlinespace/releases/GitHub-Release/261116_1833_0.1.0',
 'brunonlinespace/releases/GitHub-Release/261207_1147_0.1.1',
 'brunonlinespace/releases/GitHub-Release/261216_1727_0.1.2',
 'brunonlinespace/releases/GitHub-Release/261216_1821_0.1.3',
 'brunonlinespace/releases/README-Checker',
 'brunonlinespace/releases/README-Checker/261207_2059_1.1',
 'brunonlinespace/releases/RPM',
 'brunonlinespace/releases/RPM/261116_1810_Applets-0.0.1',
 'brunonlinespace/releases/RPM/261116_1953_Applets-0.0.2',
 'brunonlinespace/releases/RPM/261116_2008_Applets-0.0.3',
 'brunonlinespace/releases/RPM/261116_2017_Applets-0.0.4',
 'brunonlinespace/releases/RPM/261116_2158_Applets-0.0.5',
 'brunonlinespace/releases/RPM/261116_2233_Applets-0.0.6',
 'brunonlinespace/releases/RPM/261116_2240_Applets-0.0.7',
 'brunonlinespace/releases/RPM/261207_1359_Hub-Goodies-0.0.1',
 'brunonlinespace/releases/RPM/261221_0015_Hub-Goodies-0.0.2',
 'brunonlinespace/releases/RPM/261223_1654_RPM-5',
 'brunonlinespace/releases/RPM/261226_1728_RPM-6')

def check_factory_collection(root=ROOT):
    active = root/'brunonlinespace/factories'
    assert active.is_dir() and not active.is_symlink(), 'Live factory directory missing or invalid'
    assert not list(active.iterdir()), 'Live factory directory must be empty in the monorepository release'
    top = root/'brunonlinespace/releases'
    assert top.is_dir() and not top.is_symlink(), 'Factory release archive missing or invalid'
    files={}; dirs={'brunonlinespace/releases'}
    for p in top.rglob('*'):
        rel=p.relative_to(root).as_posix()
        assert not p.is_symlink(), f'Symlink in release collection: {rel}'
        if p.is_dir(): dirs.add(rel)
        elif p.is_file(): files[rel]=sha(p)
        else: raise AssertionError(f'Unexpected release entry: {rel}')
    assert dirs==set(RELEASE_DIRS), 'Release directory inventory mismatch'
    assert files==RELEASE_FILES, 'Release file inventory or SHA-256 mismatch'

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
    d=json.loads((ROOT/'suite-pythoine-component.json').read_text());assert d['id']=='brunonlinespace' and d['version']=='1.1.9'
    assert d['desktop_id']=='io.github.brunonlinespace.brunonlinespace' and (ROOT/d['icon']).is_file()
    assets=ROOT/'brunonlinespace/assets';assert (assets/(d['desktop_id']+'.desktop')).is_file()
    assert ET.parse(assets/(d['desktop_id']+'.metainfo.xml')).getroot().findtext('id')==d['desktop_id']
    assert (ROOT/'main.py').read_bytes().startswith(b'#!/usr/bin/env python3\n')
    if sys.platform!='win32':assert (ROOT/'main.py').stat().st_mode & stat.S_IXUSR
    check_source_manifest()
    print('Release gate passed: immutable README/logo, exact root layout, screenshot-free source, empty live factory store and release collection, desktop identity, launcher, complete source manifest')
if __name__=='__main__':check()
