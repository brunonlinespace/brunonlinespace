"""Catalogue and family recognition regressions independent of Qt."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from brunonlinespace.developer.intake_catalog import DeveloperComponentCatalog, DeveloperIntakeConfig, LocalDeveloperComponent, save_application_settings
from brunonlinespace.source_identity import identify_source
from brunonlinespace.installer import InstallError


class CatalogueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = DeveloperIntakeConfig(self.root/'developer-intake.json')
        self.path = self.root/'developer-components.json'

    def archive(self, cid='future-editor', *, manifest='suite-pythoine-component.json', flat=False, data=None, name='misleading-source.zip', extra=()):
        prefix = '' if flat else 'unrelated-directory/'
        if data is None:
            data = {'id':cid, 'name':'Source display name', 'version':'0.3.7', 'portable_command':['main.py']}
            if manifest == 'applet.json':
                data.update(schema=1, organization_id='linspectacles', entrypoint='main.py')
        path = self.root/name
        with zipfile.ZipFile(path,'w') as z:
            z.writestr(prefix+manifest, data if isinstance(data,str) else json.dumps(data))
            z.writestr(prefix+'main.py','raise Exception("never execute source")')
            for n,v in extra: z.writestr(n,v)
        return path

    def test_empty_initial_inventory_and_explicit_registration(self):
        cat = DeveloperComponentCatalog(self.path,self.config)
        self.assertEqual(cat.components,[])
        p = self.archive()
        with self.assertRaisesRegex(InstallError,'ID: future-editor'):cat.identity_for_zip(p)
        cat.save_components([LocalDeveloperComponent('future-editor','My editor')])
        self.config.set_app_root('future-editor',self.root/'editor dev')
        self.config.save()
        self.assertEqual(cat.identity_for_zip(p).component_id,'future-editor')
        self.assertEqual(DeveloperIntakeConfig(self.config.path).app_root('future-editor'),self.root/'editor dev')
        self.assertFalse((self.root/'editor dev').exists())

    def test_two_families_distinct_roots_and_exact_ids(self):
        cat = DeveloperComponentCatalog(self.path,self.config)
        cat.save_components([LocalDeveloperComponent('future-editor','Editor'),LocalDeveloperComponent('linspectacles-future-tool','Tool')])
        self.config.set_app_root('future-editor', self.root/'one')
        self.config.set_app_root('linspectacles-future-tool', self.root/'two')
        for cid, manifest, expected in [('future-editor','suite-pythoine-component.json','one'),('linspectacles-future-tool','applet.json','two')]:
            for flat in (False,True):
                p=self.archive(cid,manifest=manifest,flat=flat)
                identity=cat.identity_for_zip(p)
                self.assertEqual(self.config.app_root(identity.component_id), self.root/expected)
                self.assertFalse(identity.official)

    def test_migration_preserves_destinations_and_old_local_data(self):
        self.config.data.update(source_relative='',notes_relative='Notes',store_zip_only=True)
        self.config.set_app_root('future-editor',self.root/'one')
        self.config.set_app_root('local:future-experiment',self.root/'two')
        self.config.save()
        config_before=self.config.path.read_bytes()
        original=json.dumps({'schema':1,'scope':'developer-only','components':[{'id':'local:future-experiment','name':'Experiment','identity_hints':['old-hint']},{'id':'local:without-root','name':'Without Root','identity_hints':[]}]})
        self.path.write_text(original)
        cfg=DeveloperIntakeConfig(self.config.path)
        cat=DeveloperComponentCatalog(self.path,cfg)
        self.assertFalse(cat.error)
        self.assertEqual({c.component_id for c in cat.components},{'future-editor','future-experiment','without-root'})
        self.assertEqual(cfg.app_root('future-editor'),self.root/'one')
        self.assertEqual(cfg.app_root('future-experiment'),self.root/'two')
        self.assertTrue(cfg.data['store_zip_only']);self.assertEqual(cfg.data['source_relative'],'')
        self.assertEqual(self.config.path.read_bytes(),config_before)
        self.assertEqual(self.path.with_name(self.path.name+'.schema1.bak').read_text(),original)
        self.assertEqual(cat.identity_for_zip(self.archive('future-experiment')).component_id,'future-experiment')
        cat.save_components([])
        self.assertEqual(DeveloperComponentCatalog(self.path,cfg).components,[])

    def test_manual_file_edits_and_removal(self):
        cat=DeveloperComponentCatalog(self.path,self.config)
        self.path.write_text(json.dumps({'schema':2,'scope':'developer-only','components':[{'id':'future-editor','name':'Manually added'}]}))
        p=self.archive();self.assertEqual(cat.identity_for_zip(p).component_id,'future-editor')
        self.path.write_text(json.dumps({'schema':2,'scope':'developer-only','components':[]}))
        with self.assertRaisesRegex(InstallError,'Register this exact ID'):cat.identity_for_zip(p)
        self.assertTrue(p.exists())

    def test_malformed_catalogue_and_concurrent_edit_fail_closed(self):
        cat=DeveloperComponentCatalog(self.path,self.config)
        self.path.write_text('{bad')
        with self.assertRaisesRegex(ValueError,'changed on disk'):cat.save_components([])
        cat.load();self.assertTrue(cat.error)
        with self.assertRaises(InstallError):cat.identity_for_zip(self.archive())
        with self.assertRaises(ValueError):cat.save_components([])
        self.assertEqual(self.path.read_text(),'{bad')

    def test_duplicate_ids_rejected_without_replacement(self):
        cat=DeveloperComponentCatalog(self.path,self.config)
        before=self.path.read_bytes()
        with self.assertRaisesRegex(ValueError,'Duplicate'):cat.save_components([LocalDeveloperComponent('same','A'),LocalDeveloperComponent('same','B')])
        self.assertEqual(self.path.read_bytes(),before)

    def test_conflicting_legacy_roots_not_silently_migrated(self):
        self.config.set_app_root('future-editor',self.root/'one')
        self.config.set_app_root('local:future-editor',self.root/'two')
        self.config.save()
        original=json.dumps({'schema':1,'scope':'developer-only','components':[{'id':'local:future-editor','name':'Editor'}]})
        self.path.write_text(original)
        cat=DeveloperComponentCatalog(self.path,DeveloperIntakeConfig(self.config.path))
        self.assertIn('Conflicting legacy destination',cat.error)
        self.assertEqual(self.path.read_text(),original)

    def test_manifest_id_not_zip_or_folder_name(self):
        cat=DeveloperComponentCatalog(self.path,self.config)
        cat.save_components([LocalDeveloperComponent('future-editor','Editor')])
        p=self.archive('different-app',name='future-editor-1.0.0.zip')
        with self.assertRaisesRegex(InstallError,'ID: different-app'):cat.identity_for_zip(p)
        with zipfile.ZipFile(p,'w') as z:z.writestr('future-editor/main.py','pass')
        with self.assertRaisesRegex(InstallError,'No supported root'):cat.identity_for_zip(p)

    def test_reject_invalid_family_and_ambiguous_identity(self):
        bad=[self.archive('not-an-applet',manifest='applet.json',name='wrong.zip'),
             self.archive('future-editor',manifest='editor.json',name='legacy.zip'),
             self.archive(data={'id':'../bad','name':'bad','version':'1'},name='id.zip'),
             self.archive(data='{"id":"x","id":"y","name":"bad","version":"1"}',name='duplicate.zip'),
             self.archive(name='multiple.zip',extra=[('other/suite-pythoine-component.json','{}')]),
             self.archive(name='conflict.zip',extra=[('unrelated-directory/suite-pythoine-extension.json',json.dumps({'id':'other','name':'Other','version':'1'}))]),
             self.archive(name='traversal.zip',extra=[('../bad','bad')])]
        for path in bad:
            with self.subTest(path=path),self.assertRaises(InstallError):identify_source(path)

    def test_legacy_and_hub_metadata(self):
        for manifest, data, family in [
            ('suite-pythoine-extension.json',{'id':'extension-example','name':'Extension','version':'0.1.0'},'Pythoine'),
            ('suite-pythoine.json',{'id':'legacy-example','name':'Legacy','version':'0.1.0-exp1'},'Pythoine'),
            ('editor.json',{'id':'legacy-example','name':'Legacy','version':'0.1.0','publisher':'brunonlinespace'},'Pythoine'),
            ('suite-pythoine-extension.json',{'id':'example-hub','name':'Hub','version':'0.1.0','organization_id':'linspectacles'},'LinSpectacles')]:
            self.assertEqual(identify_source(self.archive(manifest=manifest,data=data)).family,family)

    def test_embedded_applets_do_not_replace_root_identity(self):
        p=self.archive(flat=True,extra=[('applets/applet.json','{}')])
        self.assertEqual(identify_source(p).component_id,'future-editor')

    def test_migration_old_roots_when_catalogue_absent(self):
        self.config.set_app_root('future-editor',self.root/'one')
        self.config.save()
        cat=DeveloperComponentCatalog(self.path,DeveloperIntakeConfig(self.config.path))
        self.assertEqual([c.component_id for c in cat.components],['future-editor'])
        self.assertEqual(cat.identity_for_zip(self.archive()).component_id,'future-editor')

    def test_historical_ids_not_reserved_in_new_catalogue(self):
        cat=DeveloperComponentCatalog(self.path,self.config)
        cat.save_components([LocalDeveloperComponent('gitten-pad','Exact ID'),LocalDeveloperComponent('psts-pad','Another exact ID')])
        self.config.set_app_root('gitten-pad',self.root/'one')
        self.config.set_app_root('psts-pad',self.root/'two')
        self.config.save()
        cfg=DeveloperIntakeConfig(self.config.path)
        cat=DeveloperComponentCatalog(self.path,cfg)
        self.assertEqual(cfg.app_root(cat.identity_for_zip(self.archive('gitten-pad')).component_id),self.root/'one')
        self.assertEqual(cfg.app_root(cat.identity_for_zip(self.archive('psts-pad')).component_id),self.root/'two')

    def test_invalid_old_config_does_not_publish_empty_catalogue(self):
        self.config.path.write_text('{broken')
        cat=DeveloperComponentCatalog(self.path,DeveloperIntakeConfig(self.config.path))
        self.assertIn('cannot be migrated',cat.error)
        self.assertFalse(self.path.exists())
        cat.load()
        self.assertIn('cannot be migrated',cat.error)
        self.assertFalse(self.path.exists())

    def test_combined_settings_preserve_and_clear_roots(self):
        cfg=self.config; cat=DeveloperComponentCatalog(self.path,cfg)
        original=[LocalDeveloperComponent('keep','Keep'),LocalDeveloperComponent('remove','Remove'),LocalDeveloperComponent('clear','Clear')]
        cat.save_components(original)
        folder=self.root/'existing source'; folder.mkdir(); marker=folder/'source.py'; marker.write_text('pass')
        cfg.set_app_root('remove',folder); cfg.set_app_root('clear',folder)
        cfg.data['app_roots']['keep']='~/unchanged-root'
        cfg.set_app_root('unregistered',folder)
        cfg.data.update(notes_relative='Custom notes',store_zip_only=True); cfg.save()
        entries=[LocalDeveloperComponent('keep','Renamed'),LocalDeveloperComponent('clear','Clear'),LocalDeveloperComponent('new-app','New')]
        save_application_settings(cfg,cat,entries,{'keep':'~/unchanged-root','clear':'','new-app':str(self.root/'new folder')},{x.component_id for x in original})
        reloaded=DeveloperIntakeConfig(cfg.path)
        self.assertEqual(DeveloperComponentCatalog(self.path).components,entries)
        self.assertEqual(reloaded.data['app_roots']['keep'],'~/unchanged-root')
        self.assertIsNone(reloaded.app_root('remove')); self.assertIsNone(reloaded.app_root('clear'))
        self.assertEqual(reloaded.app_root('new-app'),self.root/'new folder')
        self.assertEqual(reloaded.app_root('unregistered'),folder)
        self.assertEqual(reloaded.data['notes_relative'],'Custom notes'); self.assertTrue(reloaded.data['store_zip_only'])
        self.assertEqual(marker.read_text(),'pass'); self.assertFalse((self.root/'new folder').exists())

    def test_combined_settings_second_write_failure_rolls_back(self):
        cfg=self.config; cat=DeveloperComponentCatalog(self.path,cfg)
        entries=[LocalDeveloperComponent('old-app','Old')]; cat.save_components(entries)
        cfg.set_app_root('old-app',self.root/'old'); cfg.save()
        before=(cat.path.read_bytes(),cfg.path.read_bytes())
        for failure in ({'return_value':False},{'side_effect':OSError('write refused')}):
            with self.subTest(failure=failure),patch.object(cfg,'save',**failure),self.assertRaises(OSError):
                save_application_settings(cfg,cat,[LocalDeveloperComponent('new-app','New')],{'new-app':str(self.root/'new')},{'old-app'})
            self.assertEqual((cat.path.read_bytes(),cfg.path.read_bytes()),before)
            self.assertEqual(cat.components,entries); self.assertEqual(cfg.app_root('old-app'),self.root/'old')
            self.assertIsNone(cfg.app_root('new-app'))
        # A retry after rollback is allowed without a reload.
        save_application_settings(cfg,cat,[],{}, {'old-app'})
        self.assertEqual(cat.components,[]); self.assertIsNone(cfg.app_root('old-app'))

    def test_combined_settings_validation_and_stale_catalogue(self):
        cfg=self.config; cat=DeveloperComponentCatalog(self.path,cfg); cfg.save()
        before=(cat.path.read_bytes(),cfg.path.read_bytes())
        with self.assertRaises(ValueError):
            save_application_settings(cfg,cat,[LocalDeveloperComponent('dup','One'),LocalDeveloperComponent('dup','Two')],{},set())
        self.assertEqual((cat.path.read_bytes(),cfg.path.read_bytes()),before)
        cat.path.write_text('{external edit}')
        with self.assertRaisesRegex(ValueError,'changed on disk'):
            save_application_settings(cfg,cat,[LocalDeveloperComponent('new-app','New')],{},set())
        self.assertEqual(cat.path.read_text(),'{external edit}'); self.assertEqual(cfg.path.read_bytes(),before[1])

    def test_combined_settings_absent_catalogue_rollback(self):
        cfg=self.config; cat=DeveloperComponentCatalog(self.path)
        self.assertFalse(cat.path.exists()); self.assertFalse(cfg.path.exists())
        with patch.object(cfg,'save',return_value=False),self.assertRaises(OSError):
            save_application_settings(cfg,cat,[LocalDeveloperComponent('new-app','New')],{},set())
        self.assertFalse(cat.path.exists()); self.assertFalse(cfg.path.exists()); self.assertEqual(cat.components,[])

    def test_combined_settings_failed_rollback_is_reported(self):
        cfg=self.config; cat=DeveloperComponentCatalog(self.path,cfg); cfg.save()
        def failed_save():
            cat.path.write_text('{external edit during save}')
            return False
        with patch.object(cfg,'save',side_effect=failed_save),self.assertRaisesRegex(OSError,'rollback failed'):
            save_application_settings(cfg,cat,[LocalDeveloperComponent('new-app','New')],{},set())
        self.assertEqual(cat.path.read_text(),'{external edit during save}')
        self.assertTrue(cat.error)

if __name__=='__main__': unittest.main()
