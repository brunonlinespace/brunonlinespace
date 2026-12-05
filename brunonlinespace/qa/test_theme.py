"""Real Qt palette tests; skipped explicitly when PyQt6 is not installed."""
import os
import sys
import unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace

try:
    from PyQt6.QtWidgets import QApplication, QPushButton, QLineEdit, QListWidget
    from PyQt6.QtGui import QPalette, QColor
    from brunonlinespace import theme
except ImportError:
    QApplication = None


@unittest.skipIf(QApplication is None, 'PyQt6 unavailable')
class ThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sys.platform.startswith('linux') and not os.environ.get('DISPLAY') and not os.environ.get('WAYLAND_DISPLAY'):
            os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        cls.app = QApplication.instance() or QApplication([])

    def test_windows_explicit_transitions(self):
        with patch.object(theme, 'is_windows', return_value=True):
            button, edit, listing = QPushButton('Refresh'), QLineEdit(), QListWidget()
            for mode, fg, base in [('dark','#F1F3F4','#151719'),('light','#2A2A2A','#F4F4F4'),('dark','#F1F3F4','#151719'),('light','#2A2A2A','#F4F4F4')]:
                theme.apply_theme(self.app, mode)
                self.app.processEvents()
                self.assertEqual(self.app.style().objectName().lower(),'fusion')
                self.assertTrue(theme.theme_palette_matches(self.app, mode))
                for group in (QPalette.ColorGroup.Active,QPalette.ColorGroup.Inactive):
                    self.assertEqual(button.palette().color(group,QPalette.ColorRole.ButtonText),QColor(fg))
                    for widget in (edit,listing):
                        self.assertEqual(widget.palette().color(group,QPalette.ColorRole.Text),QColor(fg))
                        self.assertEqual(widget.palette().color(group,QPalette.ColorRole.Base),QColor(base))
            self.assertEqual(button.palette().color(QPalette.ColorGroup.Disabled,QPalette.ColorRole.ButtonText),QColor('#777777'))

    def test_windows_system_and_guard(self):
        with patch.object(theme,'is_windows',return_value=True), patch.object(theme,'windows_system_theme',return_value='light') as system:
            theme.apply_theme(self.app,'system')
            guard=theme.WindowsAppearanceGuard(self.app,lambda:'system')
            try:
                self.assertTrue(theme.theme_palette_matches(self.app,'system'))
                system.return_value='dark'
                guard.check()
                self.assertTrue(theme.theme_palette_matches(self.app,'system'))
                self.assertEqual(self.app.palette().color(QPalette.ColorRole.ButtonText),QColor('#F1F3F4'))
                damaged=QPalette(self.app.palette());damaged.setColor(QPalette.ColorRole.ButtonText,QColor('#FFFFFF'))
                self.app.setPalette(damaged);guard.check()
                self.assertTrue(theme.theme_palette_matches(self.app,'system'))
                with patch.object(theme,'apply_theme') as apply:
                    guard.check();apply.assert_not_called()
            finally:
                guard.timer.stop();guard.deleteLater()

    def test_registry_application_preference(self):
        key=Mock();key.__enter__=Mock(return_value=key);key.__exit__=Mock(return_value=False)
        winreg=SimpleNamespace(HKEY_CURRENT_USER=1,REG_DWORD=4,OpenKey=Mock(return_value=key),QueryValueEx=Mock())
        with patch.dict(sys.modules,{'winreg':winreg}):
            for value,expected in [(0,'dark'),(1,'light')]:
                winreg.QueryValueEx.return_value=(value,4)
                self.assertEqual(theme.windows_system_theme(self.app),expected)
                self.assertEqual(winreg.QueryValueEx.call_args.args[1],'AppsUseLightTheme')

    def test_linux_system_retains_style(self):
        with patch.object(theme,'is_windows',return_value=False):
            style=self.app.style().objectName()
            theme.apply_theme(self.app,'dark');theme.apply_theme(self.app,'system')
            self.assertEqual(self.app.style().objectName(),style)
            self.assertEqual(self.app.palette().color(QPalette.ColorRole.Window),self.app.style().standardPalette().color(QPalette.ColorRole.Window))
