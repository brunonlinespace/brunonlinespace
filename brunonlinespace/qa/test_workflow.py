import json, os, tempfile, threading, unittest, zipfile, sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from brunonlinespace.history import snapshot, changes, record, read_history
from brunonlinespace.paths import Settings
from brunonlinespace.contract import load,digest
from brunonlinespace.execution import run

class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.roots={k:self.root/k for k in ('config','data','cache','state')}
        self.output=self.root/'output';self.output.mkdir()
    def tearDown(self):self.tmp.cleanup()
    def test_settings_isolation(self):
        f=SimpleNamespace(id='factory',fingerprint='a');op={'id':'build','fields':[{'id':'output','kind':'output'},{'id':'mode','kind':'choice','choices':['OneFile','OneDir']},{'id':'flag','kind':'bool'},{'id':'source','kind':'zip'},{'id':'token','kind':'text'}]}
        s=Settings(self.roots);s.remember(f,op,{'output':str(self.output),'mode':'OneDir','flag':False,'source':'x.zip','token':'secret'})
        s=Settings(self.roots);self.assertEqual(s.remembered(f,op),{'output':str(self.output),'mode':'OneDir','flag':False})
        self.assertEqual(s.remembered(f,dict(op,id='inspect')),{})
        self.assertEqual(s.remembered(SimpleNamespace(id='other',fingerprint='a'),op),{})
        self.assertEqual(s.remembered(SimpleNamespace(id='factory',fingerprint='b'),op),{})
    def test_malformed_preferences(self):
        f=SimpleNamespace(id='factory',fingerprint='a');op={'id':'build','fields':[{'id':'flag','kind':'bool'},{'id':'mode','kind':'choice','choices':['a']}]};s=Settings(self.roots)
        for invalid in ([],{'factory':[]},{'factory':{'fingerprint':'a','operations':{'build':{'flag':'false','mode':'b'}}}}):
            s.data['factory_settings']=invalid;self.assertEqual(s.remembered(f,op),{})
    def test_inventory(self):
        (self.output/'same').write_text('same');(self.output/'change').write_text('before');(self.output/'delete').write_text('x')
        before,w=snapshot(self.output);self.assertFalse(w)
        (self.output/'change').write_text('different size');(self.output/'delete').unlink();(self.output/'new').mkdir();(self.output/'new'/'file').write_text('new')
        after,w=snapshot(self.output);self.assertFalse(w);self.assertEqual({Path(a['path']).name:a['change'] for a in changes(before,after)},{'change':'Changed','file':'New'})
    @unittest.skipIf(os.name=='nt','Windows symlink privileges')
    def test_symlink_excluded(self):
        (self.root/'outside').write_text('outside');(self.output/'link').symlink_to(self.root/'outside');(self.output/'dirlink').symlink_to(self.root,target_is_directory=True)
        self.assertEqual(snapshot(self.output),({},''));self.assertTrue(snapshot(self.output/'dirlink')[1])
    def test_inventory_limits(self):
        (self.output/'a').touch();(self.output/'b').touch()
        with patch('brunonlinespace.history.LIMIT',1):self.assertTrue(snapshot(self.output)[1])
        event=threading.Event();event.set();self.assertTrue(snapshot(self.output,event)[1])
    def factory_run(self,script,cancel=None,emit=lambda _:None):
        folder=self.root/'test-factory';folder.mkdir(exist_ok=True);archive=folder/'payload.zip'
        with zipfile.ZipFile(archive,'w') as z:z.writestr('test.py',script)
        op={'id':'run','label':'Run','runner':'python','entry':'test.py','platforms':[sys.platform],'fields':[{'id':'output','kind':'output','label':'Output','required':True}],'args':[{'field':'output'}]}
        meta={'schema':1,'id':'test-factory','name':'Test','version':'1','family':'QA','description':'test','adapter_version':'1','payload_root':'','operations':[op],'payload_sha256':digest(archive)}
        (folder/'factory.json').write_text(json.dumps(meta));f=load(folder)
        result=run(f,op,{'output':str(self.output)},self.roots,cancel or threading.Event(),emit,lambda *_:None)
        rows,errors=read_history(self.roots['state']);self.assertEqual(errors,0);row=next(r for r in rows if r['log']==result[2]);self.assertEqual(row['status'],result[0]);return row
    def test_success_and_failure_history(self):
        (self.output/'old').write_text('old')
        script='from pathlib import Path\nimport sys\n(Path(sys.argv[1])/"new").write_text("test")\n'
        a=self.factory_run(script);self.assertEqual(a['status'],'Completed');self.assertEqual([Path(x['path']).name for x in a['artifacts']],['new'])
        b=self.factory_run(script+'raise SystemExit(7)');self.assertEqual(b['status'],'Failed');self.assertEqual(b['exit_code'],7)
        self.assertEqual(len(read_history(self.roots['state'])[0]),2)
    def test_cancelled_history(self):
        event=threading.Event();event.set();r=self.factory_run('raise SystemExit(1)',event);self.assertEqual(r['status'],'Cancelled');self.assertEqual(r['artifacts'],[])
    def test_malformed_history(self):
        d=self.roots['state']/'execution-history';d.mkdir(parents=True);(d/'bad.json').write_text('[]');self.assertEqual(read_history(self.roots['state']),([],1))
    def test_launcher(self):
        p=Path(__file__).resolve().parents[2]/'main.py';self.assertEqual(p.read_bytes().splitlines()[0],b'#!/usr/bin/env python3')
        if os.name!='nt':self.assertTrue(p.stat().st_mode & 0o111)
