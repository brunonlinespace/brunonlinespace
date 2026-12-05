import unittest, tempfile, json, shutil, zipfile, hashlib, threading, sys, os
from pathlib import Path
from brunonlinespace.contract import load, discover, stage, validate, command, digest
from brunonlinespace.execution import run
from brunonlinespace.paths import Settings

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.folder=self.root/'test-factory'; self.folder.mkdir()
        self.meta={'schema':1,'id':'test-factory','name':'Test','version':'1','family':'QA','description':'test','adapter_version':'1','payload_root':'','operations':[{'id':'run','label':'Run','runner':'python','entry':'test.py','platforms':[sys.platform],'fields':[{'id':'text','kind':'text','label':'Text','required':True}],'args':[{'field':'text'}]}]}
        self.payload('test.py','import sys\nprint(sys.argv[1])\n')
    def tearDown(self): self.tmp.cleanup()
    def payload(self,name,contents):
        with zipfile.ZipFile(self.folder/'payload.zip','w') as z:z.writestr(name,contents)
        self.meta['payload_sha256']=digest(self.folder/'payload.zip'); (self.folder/'factory.json').write_text(json.dumps(self.meta))
    def test_discover_and_remove(self):
        self.assertEqual(len(discover(self.root)[0]),1); shutil.rmtree(self.folder); self.assertEqual(discover(self.root),([],[]))
    def test_corrupt_metadata(self):
        (self.folder/'factory.json').write_text('not json'); self.assertEqual(len(discover(self.root)[1]),1)
    def test_integrity(self):
        f=load(self.folder); (self.folder/'payload.zip').write_bytes(b'changed'); d=self.root/'stage';d.mkdir()
        with self.assertRaisesRegex(ValueError,'SHA-256'):stage(f,d)
    def test_traversal(self):
        self.payload('../bad','bad');d=self.root/'stage';d.mkdir()
        with self.assertRaises(ValueError):stage(load(self.folder),d)
        self.assertFalse((self.root/'bad').exists())
    def test_changed_metadata(self):
        f=load(self.folder); self.meta['version']='2';(self.folder/'factory.json').write_text(json.dumps(self.meta));d=self.root/'stage';d.mkdir()
        with self.assertRaisesRegex(ValueError,'metadata changed'):stage(f,d)
    def test_argument_boundary_and_output(self):
        f=load(self.folder);op=f.meta['operations'][0]; value='a b; $(not a shell)';v=validate(op,{'text':value}); self.assertEqual(command(op,v,self.root)[0][-1],value)
        lines=[];roots={'state':self.root/'state','cache':self.root/'cache'}
        result=run(f,op,v,roots,threading.Event(),lines.append,lambda *_:None)
        self.assertEqual(result[:2],('Completed',0));self.assertIn(value,Path(result[2]).read_text());self.assertEqual(digest(f.archive),f.meta['payload_sha256'])
    def test_nonzero(self):
        self.payload('test.py','raise SystemExit(7)');f=load(self.folder);r=run(f,f.meta['operations'][0],{'text':'x'},{'state':self.root/'state','cache':self.root/'cache'},threading.Event(),lambda _:None,lambda *_:None);self.assertEqual(r[:2],('Failed',7))
    def test_cancel(self):
        self.payload('test.py','import time\nprint("started",flush=True)\ntime.sleep(30)'); f=load(self.folder);cancel=threading.Event()
        def output(s):
            if 'started' in s:cancel.set()
        r=run(f,f.meta['operations'][0],{'text':'x'},{'state':self.root/'state','cache':self.root/'cache'},cancel,output,lambda *_:None);self.assertEqual(r[0],'Cancelled')
    def test_preferences(self):
        roots={'config':self.root/'config'};s=Settings(roots);s.data['theme']='dark';s.save();self.assertEqual(Settings(roots).data,{'theme':'dark'})

if __name__=='__main__':unittest.main()
