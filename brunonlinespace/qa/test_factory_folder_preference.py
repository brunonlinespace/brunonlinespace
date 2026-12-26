"""Independent factory-folder navigation preference; discovery stays unchanged."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from brunonlinespace import __version__
from brunonlinespace.paths import Settings, factory_stores

try:
    from PyQt6.QtWidgets import QApplication, QComboBox, QDialog, QLabel
except ImportError:
    QApplication = None


class PreferredFolderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.roots = {key: root / key for key in ('config', 'data', 'state', 'cache')}
        self.roots['application_factories'] = root / 'portable' / 'factories'
        self.local = self.roots['application_factories']
        self.user = self.roots['data'] / 'factories'

    def test_existing_settings_and_default(self):
        settings = Settings(self.roots)
        settings.data.update(factory_mode='application', theme='dark', other='keep')
        settings.save()
        saved = Settings(self.roots)
        self.assertEqual(saved.data.get('factory_folder_preference', 'ask'), 'ask')
        self.assertEqual(saved.data, settings.data)
        self.assertEqual(saved.warning, '')

    def test_preferences_persist_independently_of_discovery(self):
        for mode, stores in [('both', [self.user, self.local]), ('application', [self.local]), ('user', [self.user])]:
            for preference in ('application', 'user', 'ask'):
                with self.subTest(mode=mode, preference=preference):
                    settings = Settings(self.roots)
                    settings.data.update(factory_mode=mode, factory_folder_preference=preference)
                    settings.save()
                    saved = Settings(self.roots)
                    self.assertEqual(saved.data, settings.data)
                    self.assertEqual(factory_stores(self.roots, saved.data['factory_mode']), stores)
        self.assertFalse(self.local.exists() or self.user.exists())

    def test_invalid_preferences_revert_to_ask_without_changing_discovery(self):
        for preference in ('invalid', None, {}, [], 5):
            with self.subTest(preference=preference):
                settings = Settings(self.roots)
                settings.data.update(factory_mode='user', factory_folder_preference=preference)
                settings.save()
                saved = Settings(self.roots)
                self.assertEqual(saved.data['factory_mode'], 'user')
                self.assertEqual(saved.data.get('factory_folder_preference', 'ask'), 'ask')
                self.assertIn('Always Ask', saved.warning)


@unittest.skipIf(QApplication is None, 'PyQt6 unavailable')
class LauncherPreferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from brunonlinespace.app import Launcher
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.roots = {key: root / key for key in ('config', 'data', 'state', 'cache')}
        self.local = self.roots['application_factories'] = root / 'portable' / 'factories'
        self.user = self.roots['data'] / 'factories'
        self.settings = Settings(self.roots)
        self.settings.data.update(output=str(root / 'output'), factory_mode='both')
        self.launcher = Launcher(self.roots, self.settings)
        self.addCleanup(self.launcher.close)
        self.addCleanup(self.launcher.timer.stop)

    def test_branding_and_button_targets(self):
        launcher = self.launcher
        labels = launcher.findChildren(QLabel)
        self.assertTrue(any(label.text() == 'brunonlinespace' and label.font().bold() for label in labels))
        self.assertTrue(any(label.text() == f'Version {__version__}' for label in labels))
        self.assertTrue(any(label.pixmap() is not None and not label.pixmap().isNull() for label in labels))
        self.assertIsNotNone(launcher.folder_btn.menu())
        self.assertEqual([a.text() for a in launcher.folder_btn.menu().actions()],
                         ['Application Factories Folder', 'User Factories Folder'])
        with patch('brunonlinespace.app.open_folder') as opened:
            launcher.folder_btn.menu().actions()[0].trigger()
            opened.assert_called_once_with(self.local)
            opened.reset_mock()
            launcher.folder_btn.menu().actions()[1].trigger()
            opened.assert_called_once_with(self.user)
            for preference, target in [('application', self.local), ('user', self.user)]:
                opened.reset_mock()
                self.settings.data['factory_folder_preference'] = preference
                launcher.update_factory_folder_button()
                self.assertIsNone(launcher.folder_btn.menu())
                launcher.folder_btn.click()
                opened.assert_called_once_with(target)
                self.assertEqual(launcher.active_stores(), [self.user, self.local])
            self.settings.data['factory_folder_preference'] = 'ask'
            launcher.update_factory_folder_button()
            self.assertIs(launcher.folder_btn.menu(), launcher.folder_menu)

    def test_configure_save_and_cancel(self):
        launcher = self.launcher
        def choose(dialog, preference, result):
            combo = next(c for c in dialog.findChildren(QComboBox) if c.findData('ask') >= 0)
            self.assertEqual([combo.itemText(i) for i in range(combo.count())],
                             ['Application', 'User', 'Always Ask'])
            combo.setCurrentIndex(combo.findData(preference))
            return result
        with patch('brunonlinespace.app.apply_theme'):
            with patch.object(QDialog, 'exec', lambda d: choose(d, 'user', QDialog.DialogCode.Accepted)):
                launcher.configure()
            self.assertEqual(Settings(self.roots).data['factory_folder_preference'], 'user')
            self.assertIsNone(launcher.folder_btn.menu())
            with patch.object(QDialog, 'exec', lambda d: choose(d, 'application', QDialog.DialogCode.Rejected)):
                launcher.configure()
        self.assertEqual(Settings(self.roots).data['factory_folder_preference'], 'user')
        self.assertEqual(launcher.active_stores(), [self.user, self.local])
