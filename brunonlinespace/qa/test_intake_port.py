"""Standalone intake boundary regressions. Real Qt tests require PyQt6."""
import hashlib, json, os, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from brunonlinespace.install_inspection import inspect_editor_zip
from brunonlinespace.installer import InstallError, validate_zip
from brunonlinespace.developer.developer_intake_vault import DeveloperIntakeSessionVault
from brunonlinespace.paths import migrate_legacy, Settings
from brunonlinespace.history import read_history


def fixture(path, app='ricopad'):
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('sample/main.py','print(1)\n')
        z.writestr('sample/suite-pythoine-component.json',json.dumps({'id':app,'name':app,'version':'2.3.4','portable_command':['main.py']}))

class IntakeBackend(unittest.TestCase):
    def test_inspect(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'source.zip';fixture(p)
            result=inspect_editor_zip(p)
            self.assertEqual(result.editor_id,'ricopad');self.assertEqual(result.version,'2.3.4')
            self.assertEqual(result.archive_sha256,hashlib.sha256(p.read_bytes()).hexdigest())
    def test_self_identity(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'source.zip';fixture(p,'brunonlinespace')
            self.assertEqual(inspect_editor_zip(p).editor_id,'brunonlinespace')
    def test_invalid_zip(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'source.zip'
            with zipfile.ZipFile(p,'w') as z:z.writestr('../bad','unsafe')
            with self.assertRaises(InstallError):validate_zip(p)
    def test_vault(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); p=root/'source.zip';fixture(p)
            v=DeveloperIntakeSessionVault(base=root/'vault');copy=v.stage_exact_copy(p)
            self.assertEqual(copy.read_bytes(),p.read_bytes());p.unlink();self.assertTrue(copy.is_file())
            v.cleanup();self.assertFalse(copy.exists())
    def test_migration(self):
        with tempfile.TemporaryDirectory() as td:
            b=Path(td); roots={k:b/k/'brunonlinespace' for k in ('config','data','state','cache')}
            old=b/'config'/'develop-pythoine';old.mkdir(parents=True);(old/'develop-pythoine.json').write_text('{"theme":"dark"}')
            suite=b/'config'/'suite-pythoine';suite.mkdir();(suite/'developer-intake.json').write_text('{"schema":1,"source_relative":""}')
            f=b/'data'/'develop-pythoine'/'factories'/'f';f.mkdir(parents=True);(f/'payload.zip').write_bytes(b'payload')
            st=b/'state'/'develop-pythoine';(st/'logs').mkdir(parents=True);(st/'execution-history').mkdir();log=st/'logs'/'r.log';log.write_text('old log')
            row={'status':'Completed','started':'2026-01-01','finished':'2026-01-01','factory':'f','operation':'o','log':str(log),'output':'','artifacts':[]}
            (st/'execution-history'/'r.json').write_text(json.dumps(row))
            with patch('brunonlinespace.paths.sys.platform','linux'):migrate_legacy(roots)
            self.assertEqual(Settings(roots).data['theme'],'dark');self.assertTrue((roots['config']/'developer-intake.json').exists())
            dst=roots['data']/'factories'/'f'/'payload.zip';self.assertEqual(dst.read_bytes(),b'payload')
            history,errors=read_history(roots['state']);self.assertEqual(errors,0);self.assertEqual(len(history),1);self.assertEqual(Path(history[0]['log']).read_text(),'old log')
            dst.unlink();dst.parent.rmdir()
            with patch('brunonlinespace.paths.sys.platform','linux'):migrate_legacy(roots)
            self.assertFalse(dst.exists());self.assertTrue((f/'payload.zip').exists());self.assertTrue(log.exists())

try:
    from PyQt6.QtWidgets import QApplication, QMessageBox, QTabWidget, QDialog, QFileDialog
    from brunonlinespace.developer.developer_intake import DeveloperIntakeConfig, DeveloperComponentCatalog, DeveloperIntakeDialog, LocalDeveloperComponent, DeveloperSettingsDialog, LocalComponentEditDialog
except ImportError:
    QApplication=None

@unittest.skipIf(QApplication is None,'PyQt6 unavailable')
class IntakeQt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen');cls.app=QApplication.instance() or QApplication([])
    @patch("brunonlinespace.developer.developer_intake.available_bridge", return_value=None)
    def test_all_intake_modes(self, _bridge):
        for store,delete_original,delete_stored in [(True,False,False),(True,True,True),(False,False,False),(False,True,False),(False,False,True),(False,True,True)]:
            with self.subTest(store=store,delete_original=delete_original,delete_stored=delete_stored),tempfile.TemporaryDirectory() as td:
                b=Path(td);incoming=b/'ricopad-source.zip';fixture(incoming);original=incoming.read_bytes()
                cfg=DeveloperIntakeConfig(b/'config.json');cfg.set_app_root('ricopad',b/'dev');catalog=DeveloperComponentCatalog(b/'components.json',cfg)
                d=DeveloperIntakeDialog(None,cfg,catalog,open_path_callback=lambda p:True)
                try:
                    d.store_only_radio.setChecked(store);d.extract_radio.setChecked(not store);d.delete_original_box.setChecked(delete_original);d.delete_box.setChecked(delete_stored)
                    with patch.object(QMessageBox,'critical',side_effect=AssertionError('Intake unexpectedly failed')):
                        self.assertTrue(d.load_zip(incoming));self.assertFalse((b/'dev').exists());d.notes.setPlainText('Release notes');d._action()
                    self.assertTrue(d.open_button.isEnabled());self.assertFalse(d.install_button.isEnabled());d._request_install_stored();self.assertIsNotNone(d.install_requested_zip);self.assertIsNone(d._handoff_process)
                    prepared=d.prepared;self.assertEqual((prepared.notes_folder/'README.md').read_text(),'Release notes');self.assertEqual(incoming.exists(),not delete_original)
                    if store or not delete_stored:self.assertEqual(prepared.stored_zip.read_bytes(),original)
                    else:self.assertFalse(prepared.stored_zip.exists());self.assertEqual(d.session_vault.archive_path.read_bytes(),original)
                    self.assertEqual((prepared.source_folder/'sample/main.py').exists(),not store)
                finally:d.cleanup_session_vault();d.close()
    @patch("brunonlinespace.developer.developer_intake.available_bridge", return_value=None)
    def test_local_and_flat_layout(self, _bridge):
        with tempfile.TemporaryDirectory() as td:
            b=Path(td);p=b/'experiment.zip';fixture(p,'experiment');cfg=DeveloperIntakeConfig(b/'config.json');cfg.data.update(source_relative='',notes_relative='');cfg.set_app_root('experiment',b/'dev')
            cat=DeveloperComponentCatalog(b/'components.json');cat.save_components([LocalDeveloperComponent('experiment','Experiment')]);d=DeveloperIntakeDialog(None,cfg,cat,open_path_callback=lambda p:True)
            try:
                with patch.object(QMessageBox,'critical',side_effect=AssertionError('Intake unexpectedly failed')):
                    self.assertTrue(d.load_zip(p));self.assertFalse(d.prepared.identity.official);d._action()
                self.assertEqual(d.prepared.source_folder,b/'dev'/'experiment');self.assertFalse(d.install_button.isEnabled());self.assertTrue(d.open_button.isEnabled())
            finally:d.cleanup_session_vault();d.close()

    def test_user_catalogue_roots_dialog(self):
        with tempfile.TemporaryDirectory() as td:
            b=Path(td); cfg=DeveloperIntakeConfig(b/'config.json'); cat=DeveloperComponentCatalog(b/'components.json',cfg)
            cat.save_components([LocalDeveloperComponent('future-app','Future App'),LocalDeveloperComponent('linspectacles-future','Future Applet')])
            cfg.set_app_root('future-app',b/'dev'); cfg.save()
            d=DeveloperSettingsDialog(None,cfg,cat)
            try:
                self.assertFalse(d.findChildren(QTabWidget))
                self.assertEqual([d.local_table.horizontalHeaderItem(i).text() for i in range(3)],['Name','Application ID','App Root'])
                self.assertEqual(d.local_table.item(0,2).text(),str(b/'dev'))
                self.assertEqual(d.local_table.item(1,2).text(),'Not configured')
                self.assertFalse(d.edit_local.isEnabled()); self.assertFalse(d.remove_local.isEnabled())
                d.local_table.selectRow(0)
                self.assertTrue(d.edit_local.isEnabled())
                old_catalogue=cat.path.read_bytes(); old_config=cfg.path.read_bytes()
                def edit(dialog):
                    self.assertTrue(dialog.id_edit.isReadOnly())
                    self.assertEqual(dialog.root_edit.text(),str(b/'dev'))
                    dialog.name_edit.setText('Renamed App')
                    with patch.object(QFileDialog,'getExistingDirectory',return_value=str(b/'new dev')):
                        dialog._browse_root()
                    return QDialog.DialogCode.Accepted
                with patch.object(LocalComponentEditDialog,'exec',edit): d._edit_local()
                self.assertEqual(d._selected_local().name,'Renamed App')
                self.assertEqual(d.app_roots['future-app'],str(b/'new dev'))
                def add(dialog):
                    self.assertFalse(dialog.id_edit.isReadOnly())
                    dialog.name_edit.setText('New App'); dialog.id_edit.setText('new-app')
                    return QDialog.DialogCode.Accepted
                with patch.object(LocalComponentEditDialog,'exec',add): d._add_local()
                self.assertEqual(d._selected_local().component_id,'new-app')
                self.assertEqual(cat.path.read_bytes(),old_catalogue)
                self.assertEqual(cfg.path.read_bytes(),old_config)
                d._validate_and_accept()
                self.assertEqual(d.result(),QDialog.DialogCode.Accepted)
                self.assertEqual(cfg.app_root('future-app'),b/'new dev')
                self.assertIsNone(cfg.app_root('new-app'))
                self.assertFalse((b/'new dev').exists())
                self.assertEqual(len(cat.components),3)
            finally:d.close()
            # Cancel after removing an application must not mutate either file.
            d=DeveloperSettingsDialog(None,cfg,cat)
            try:
                before=(cat.path.read_bytes(),cfg.path.read_bytes())
                d._rebuild_local_table('future-app'); d._remove_local(); d.reject()
                self.assertEqual((cat.path.read_bytes(),cfg.path.read_bytes()),before)
                self.assertEqual(cfg.app_root('future-app'),b/'new dev')
            finally:d.close()
            d=DeveloperSettingsDialog(None,cfg,cat)
            try:
                d._rebuild_local_table('future-app'); d._remove_local(); d._validate_and_accept()
                self.assertIsNone(cfg.app_root('future-app'))
                self.assertEqual({x.component_id for x in cat.components},{'new-app','linspectacles-future'})
            finally:d.close()

    def test_unified_dialog_cancel_and_failed_save(self):
        with tempfile.TemporaryDirectory() as td:
            b=Path(td); cfg=DeveloperIntakeConfig(b/'config.json'); cat=DeveloperComponentCatalog(b/'components.json',cfg)
            cat.save_components([LocalDeveloperComponent('example-app','Example')]); cfg.save()
            d=DeveloperSettingsDialog(None,cfg,cat)
            try:
                before=(cat.path.read_bytes(),cfg.path.read_bytes())
                d._rebuild_local_table('example-app')
                def cancel(dialog):
                    dialog.name_edit.setText('Discard'); dialog.root_edit.setText(str(b/'discard'))
                    return QDialog.DialogCode.Rejected
                with patch.object(LocalComponentEditDialog,'exec',cancel): d._edit_local()
                self.assertEqual(d._selected_local().name,'Example')
                self.assertEqual(d.app_roots['example-app'],'')
                d.app_roots['example-app']=str(b/'new')
                with patch.object(cfg,'save',return_value=False), patch.object(QMessageBox,'critical') as error:
                    d._validate_and_accept()
                    error.assert_called_once()
                self.assertNotEqual(d.result(),QDialog.DialogCode.Accepted)
                self.assertEqual((cat.path.read_bytes(),cfg.path.read_bytes()),before)
                self.assertEqual(d.app_roots['example-app'],str(b/'new'))
                d._validate_and_accept()
                self.assertEqual(cfg.app_root('example-app'),b/'new')
            finally:d.close()
