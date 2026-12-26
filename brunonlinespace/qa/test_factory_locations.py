"""Dual-store discovery, precedence, frozen location resolution and write protection."""
import json, os, shutil, sys, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch
from brunonlinespace.paths import application_factory_root, factory_stores, Settings
from brunonlinespace.contract import discover_stores, inventory_signature, execution_environment
from brunonlinespace.execution import run
from brunonlinespace.qa.check_release import ROOT
from brunonlinespace.qa.archive_fixture import archived_factory

class FactoryLocations(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.roots={k:self.root/k for k in ('config','data','state','cache')}
        self.roots['application_factories']=self.root/'application'/'factories'
        self.local=self.roots['application_factories'];self.user=self.roots['data']/'factories'
        self.package=archived_factory(self, 'linspectacles-module-zip-factory')
    def copy(self,store,version=None):
        store.mkdir(parents=True,exist_ok=True); dest=store/self.package.name
        shutil.copytree(self.package,dest)
        if version:
            file=dest/'factory.json';meta=json.loads(file.read_text());meta['version']=version;file.write_text(json.dumps(meta))
        return dest
    def test_portable_root(self):
        with patch.object(sys,'frozen',False,create=True):
            self.assertEqual(application_factory_root(),ROOT/'brunonlinespace/factories')
    def test_frozen_exe_and_appimage(self):
        exe=self.root/'windows app'/'app.exe';exe.parent.mkdir();exe.touch()
        image=self.root/'linux app'/'app.AppImage';image.parent.mkdir();image.touch()
        with patch.object(sys,'frozen',True,create=True),patch.object(sys,'executable',str(exe)),patch.object(sys,'platform','win32'),patch.dict(os.environ,{'APPIMAGE':str(image)}):
            self.assertEqual(application_factory_root(),exe.parent/'factories')
        with patch.object(sys,'frozen',True,create=True),patch.object(sys,'executable','/tmp/mounted/AppRun'),patch.object(sys,'platform','linux'),patch.dict(os.environ,{'APPIMAGE':str(image)}):
            self.assertEqual(application_factory_root(),image.parent/'factories')
    def test_local_discovery_without_user_directory(self):
        self.copy(self.local)
        valid,errors,shadow=discover_stores(factory_stores(self.roots))
        self.assertEqual([f.folder for f in valid],[self.local/self.package.name]);self.assertFalse(errors or shadow)
        self.assertFalse(self.user.exists())
    def test_priority_and_modes(self):
        self.copy(self.local); self.copy(self.user,'99')
        for mode,store,version in [('both',self.user,'99'),('user',self.user,'99'),('application',self.local,'0.0.1')]:
            valid,errors,shadow=discover_stores(factory_stores(self.roots,mode))
            self.assertEqual([(f.folder.parent,f.meta['version']) for f in valid],[(store,version)])
            self.assertFalse(errors);self.assertEqual(len(shadow),int(mode=='both'))
    def test_invalid_override_blocks_fallback(self):
        self.copy(self.local);p=self.copy(self.user);(p/'factory.json').write_text('invalid')
        valid,errors,shadow=discover_stores(factory_stores(self.roots));self.assertEqual(valid,[]);self.assertEqual(len(errors),1);self.assertEqual(len(shadow),1)
        shutil.rmtree(p);valid,errors,shadow=discover_stores(factory_stores(self.roots));self.assertEqual(len(valid),1);self.assertFalse(errors or shadow)
    def test_refresh_signature_tracks_both_stores(self):
        stores=factory_stores(self.roots);a=inventory_signature(stores);self.assertFalse(self.local.exists() or self.user.exists())
        p=self.copy(self.local);b=inventory_signature(stores);self.assertNotEqual(a,b)
        self.copy(self.user);c=inventory_signature(stores);self.assertNotEqual(b,c)
        (p/'payload.zip').write_bytes(b'changed');d=inventory_signature(stores);self.assertNotEqual(c,d)
        shutil.rmtree(self.local);self.assertNotEqual(d,inventory_signature(stores))
    @unittest.skipUnless(os.name=='posix','symlink privileges')
    def test_linked_store_rejected(self):
        self.copy(self.user);self.local.parent.mkdir();self.local.symlink_to(self.user,target_is_directory=True)
        v,e,s=discover_stores([self.local]);self.assertFalse(v or s);self.assertEqual(len(e),1)
    def test_modes_persist(self):
        s=Settings(self.roots);s.data['factory_mode']='application';s.save();self.assertEqual(Settings(self.roots).data['factory_mode'],'application')
        s.data['factory_mode']='invalid';s.save();s=Settings(self.roots);self.assertNotIn('factory_mode',s.data);self.assertIn('factory location',s.warning)
    def test_write_protection_both_stores_including_inherited_cache(self):
        op={'runner':'python','entry':'test.py','args':[],'fields':[{'id':'output','kind':'output'},{'id':'cache','kind':'output'}],'env':{'GENERIC_CACHE':'cache'}}
        for store in (self.local,self.user):
            for path in (store,store/'inside',store.parent):
                with self.subTest(path=path),self.assertRaisesRegex(ValueError,'immutable factory store'):
                    execution_environment(op,{'output':str(path),'cache':''},self.roots,{})
                with self.assertRaisesRegex(ValueError,'immutable factory store'):
                    execution_environment(op,{'output':str(self.root/'outside'),'cache':''},self.roots,{'GENERIC_CACHE':str(path)})
        execution_environment(op,{'output':str(self.root/'outside'),'cache':''},self.roots,{})
    def test_execute_discovered_local_payload(self):
        p=self.copy(self.local); before={f.name:f.read_bytes() for f in p.iterdir()}
        f=discover_stores(factory_stores(self.roots))[0][0]
        op=next(o for o in f.meta['operations'] if o['id']=='all')
        hub=self.root/'hub';module=hub/'modules'/'demo';module.mkdir(parents=True)
        (module/'module.json').write_text(json.dumps({'id':'demo','name':'Demo','version':'1','entrypoint':'main.py'}));(module/'main.py').write_text('pass\n');(module/'README.md').write_text('Demo')
        out=self.root/'output';result=run(f,op,{'source':str(hub),'output':str(out)},self.roots,threading.Event(),lambda _:None,lambda *_:None)
        self.assertEqual(result[:2],('Completed',0),Path(result[2]).read_text());self.assertTrue((out/'linspectacles-module-demo-1.zip').is_file())
        self.assertEqual(before,{f.name:f.read_bytes() for f in p.iterdir()});self.assertFalse(self.user.exists())
