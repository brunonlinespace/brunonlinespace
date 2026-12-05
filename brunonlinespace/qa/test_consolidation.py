import copy, json, os, sys, tempfile, threading, time, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from brunonlinespace.contract import discover, load, stage, digest, validate, execution_environment, relative
from brunonlinespace.execution import run
from brunonlinespace.paths import Settings, locations

class Consolidation(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
        self.roots={k:self.root/k for k in ('config','data','cache','state')}
        self.store=self.roots['data']/'factories'; self.folder=self.store/'test-factory'; self.folder.mkdir(parents=True)
        self.op={'id':'run','label':'Run','runner':'python','entry':'test.py','platforms':[sys.platform],'fields':[],'args':[]}
        self.meta={'schema':1,'id':'test-factory','name':'Test','version':'1','family':'QA','description':'test','adapter_version':'1','payload_root':'','operations':[self.op]}
        self.payload('print("ok")')
    def tearDown(self): self.temp.cleanup()
    def save(self): (self.folder/'factory.json').write_text(json.dumps(self.meta))
    def payload(self,script):
        with zipfile.ZipFile(self.folder/'payload.zip','w') as z:z.writestr('test.py',script)
        self.meta['payload_sha256']=digest(self.folder/'payload.zip'); self.save()
    def run_factory(self,cancel=None,emit=lambda _:None,env=None):
        f=load(self.folder); return run(f,f.meta['operations'][0],{},self.roots,cancel or threading.Event(),emit,lambda *_:None,env)
    def test_malformed_metadata(self):
        for key,value in [('requires','python'),('fields',{}),('args',{}),('platforms',sys.platform),('x64','false'),('confirmation',[]),('env',[])]:
            with self.subTest(key=key):
                original=copy.deepcopy(self.op); self.op[key]=value; self.save(); self.assertEqual(len(discover(self.store)[1]),1); self.op.clear();self.op.update(original)
    def test_bad_flag(self):
        self.op['fields']=[{'id':'flag','label':'Flag','kind':'bool'}];self.op['args']=[{'field':'flag','style':'flag'}];self.save();self.assertEqual(len(discover(self.store)[1]),1)
    def test_missing_root(self): self.assertEqual(discover(self.root/'absent'),([],[]))
    def test_nonportable_paths(self):
        for p in ('foo/CON.txt','foo/a?b','foo/trailing.','foo/a\n','foo/../test','foo//test'):
            with self.subTest(p=p),self.assertRaises(ValueError):relative(p)
    def test_cancel_staging(self):
        d=self.root/'stage';d.mkdir();cancel=threading.Event();cancel.set()
        with self.assertRaises(InterruptedError): stage(load(self.folder),d,cancel)
    def test_inherited_pins_and_cache(self):
        op={'runner':'python','entry':'test.py','args':[],'fields':[{'id':'release','kind':'bool'},{'id':'tool','kind':'sha256'},{'id':'runtime','kind':'sha256'},{'id':'cache','kind':'output'}], 'env':{'PYTHOINE_RELEASE_BUILD':'release','APPIMAGETOOL_SHA256':'tool','APPIMAGE_RUNTIME_SHA256':'runtime','PYTHOINE_FACTORY_CACHE':'cache'}}
        values=dict(release=False,tool='',runtime='',cache='')
        with self.assertRaisesRegex(ValueError,'Pinned release'): execution_environment(op,values,self.roots,{'PYTHOINE_RELEASE_BUILD':'1'})
        env={'PYTHOINE_RELEASE_BUILD':'1','APPIMAGETOOL_SHA256':'a'*64,'APPIMAGE_RUNTIME_SHA256':'b'*64}
        _,mapped=execution_environment(op,values,self.roots,env);self.assertEqual(mapped,env)
        with self.assertRaisesRegex(ValueError,'immutable factory store'):execution_environment(op,values,self.roots,{'PYTHOINE_FACTORY_CACHE':str(self.folder/'cache')})
    def test_frozen_environment(self):
        self.payload('import os; print(os.environ["DP_TEST"])');env=dict(os.environ,DP_TEST='reviewed')
        with patch.dict(os.environ,DP_TEST='changed'):
            r=self.run_factory(env=env)
        self.assertEqual(r[:2],('Completed',0));self.assertIn('reviewed',Path(r[2]).read_text())
    @unittest.skipUnless(sys.platform=='linux','POSIX process groups')
    def test_parent_exit_with_child(self):
        self.payload('import subprocess,sys\nsubprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"])\n')
        start=time.monotonic();r=self.run_factory();self.assertEqual(r[0],'Failed');self.assertLess(time.monotonic()-start,12);self.assertIn('descendant',Path(r[2]).read_text());self.assertEqual(list((self.roots['cache']/'workspaces').iterdir()),[])
    @unittest.skipUnless(sys.platform=='linux','POSIX process groups')
    def test_cancel_child_tree(self):
        self.payload('import subprocess,sys,time\nsubprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"])\nprint("ready",flush=True)\ntime.sleep(60)')
        cancel=threading.Event();r=self.run_factory(cancel,lambda line:cancel.set() if 'ready' in line else None);self.assertEqual(r[0],'Cancelled');self.assertEqual(list((self.roots['cache']/'workspaces').iterdir()),[])
    def test_invalid_saved_settings(self):
        s=Settings(self.roots);s.data={'theme':[], 'output':False,'other':42};s.save();s=Settings(self.roots);self.assertEqual(s.data,{'other':42});self.assertTrue(s.warning)
    def test_xdg_absolute(self):
        if sys.platform=='win32':self.skipTest('XDG only')
        with patch.dict(os.environ,{'XDG_DATA_HOME':str(self.root),'XDG_CONFIG_HOME':'relative'}):
            r=locations();self.assertEqual(r['data'],self.root/'brunonlinespace/brunonlinespace');self.assertTrue(r['config'].is_absolute())

if __name__=='__main__':unittest.main()
