"""Factory 6 adapter integration. Actual CLI preparation; no simulated artifact claims."""
import hashlib,json,os,sys,tempfile,threading,unittest,zipfile,shutil
from pathlib import Path
from unittest.mock import patch
from brunonlinespace.contract import load,stage,validate,command,probe_python,python_runner,fresh_output,digest
from brunonlinespace.execution import run
from brunonlinespace.history import read_history
from brunonlinespace.paths import Settings
from brunonlinespace.factory_results import read_report,result_lines
from brunonlinespace.qa.check_release import ROOT
from brunonlinespace.qa.archive_fixture import archived_factory
try:
    from PIL import Image
    import packaging
except ImportError: Image=None

class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='factory adapter ');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.factory=load(archived_factory(self, 'pythoine-flatpak-factory'));self.ops={o['id']:o for o in self.factory.meta['operations']}
        self.roots={k:self.root/k for k in ('config','data','state','cache')}
        self.source=self.root/'source archive.zip'
        with zipfile.ZipFile(self.source,'w') as z:z.writestr('main.py','')
    def values(self,name,**kw):
        op=self.ops[name];v={f['id']:f.get('default',False if f['kind']=='bool' else '') for f in op['fields']};v.update(kw)
        if 'source' in v:v['source']=str(self.source)
        if 'output' in v:v['output']=str(self.root/('output '+name))
        return v
    def test_all_nine_command_mappings(self):
        old_ops={'discover','validate','assess','prepare','resolve','build','export','verify','cache_info'}
        self.assertTrue(old_ops<=set(self.ops))
        for name in old_ops:
            op=self.ops[name]
            with self.subTest(name=name):
                v=self.values(name)
                if 'only' in v:v['only']='*pad*; *desk*'
                if 'capabilities' in v:v['capabilities']='documents; network'
                if 'cache_dir' in v:v['cache_dir']=str(self.root/'cache dir')
                if name=='verify':v['allow_smoke_test']=True
                args,_=command(op,validate(op,v),self.root)
                if name=='cache_info':self.assertIn('--cache-info',args);self.assertNotIn('--through',args)
                else:
                    self.assertEqual(args[args.index('--through')+1],name)
                    self.assertIn(str(self.source),args);self.assertEqual([args[i+1] for i,x in enumerate(args) if x=='--only'],['*pad*','*desk*'])
                if 'capabilities' in v:self.assertEqual([args[i+1] for i,x in enumerate(args) if x=='--capability'],['documents','network'])
                self.assertEqual('--allow-smoke-test' in args,name=='verify')
    def test_nonempty_and_fresh_output(self):
        op=self.ops['prepare'];v=self.values('prepare');p=Path(v['output']);p.mkdir();(p/'existing').touch()
        with self.assertRaisesRegex(ValueError,'empty'):validate(op,v)
        v['output']=fresh_output(str(p));self.assertFalse(Path(v['output']).exists());validate(op,v)
        self.assertTrue((p/'existing').exists())
    def test_runtime_branch(self):
        v=self.values('prepare',runtime='invalid')
        with self.assertRaisesRegex(ValueError,'runtime branch'):validate(self.ops['prepare'],v)
    def test_frozen_runner_never_self(self):
        with patch.object(sys,'frozen',True,create=True),patch('brunonlinespace.contract.shutil.which',return_value=sys.executable):
            with self.assertRaisesRegex(ValueError,'External Python'):python_runner()
        with patch.object(sys,'frozen',True,create=True),patch('brunonlinespace.contract.shutil.which',return_value=str(self.root/'external python')):
            self.assertEqual(python_runner(),str(self.root/'external python'))
    def test_dependency_failure(self):
        op=dict(self.ops['prepare'],python_modules=['not_a_real_pythoine_dependency_12345'])
        with self.assertRaisesRegex(ValueError,'Install dependencies'):probe_python(op)
    def test_consent_not_remembered(self):
        settings=Settings(self.roots);op=self.ops['verify'];v=self.values('verify',allow_smoke_test=True)
        settings.remember(self.factory,op,v);self.assertNotIn('allow_smoke_test',settings.remembered(self.factory,op))
    def test_payload_integrity_and_cli_version(self):
        self.assertEqual(digest(self.factory.archive),self.factory.meta['payload_sha256']); d=self.root/'stage';d.mkdir();r=stage(self.factory,d)
        import subprocess
        result=subprocess.run([sys.executable,str(r/'factory.py'),'--version'],capture_output=True,text=True)
        if Image is not None:self.assertEqual(result.stdout.strip(),'Pythoine Universal Flatpak Factory 6')
    def test_report_validation(self):
        op=self.ops['export'];d=self.root/'report';d.mkdir();p=d/'report.json'
        data={'factory_version':6,'stage':'export','results':[{'id':'x','version':'1','status':'exported','bundle':{'path':'/untrusted/path.flatpak','sha256':'a'*64}},{'id':'y','status':'error','error':'failure'}]}
        p.write_text(json.dumps(data));r=read_report(op,str(d),'6');self.assertEqual(len(r['rows']),2);self.assertIn('not independently verified',' '.join(result_lines(r)))
        data['stage']='build';p.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'stage mismatch'):read_report(op,str(d),'6')
    @unittest.skipIf(Image is None or sys.platform!='linux','Real factory CLI needs Linux and preparation dependencies')
    def test_real_host_operations_and_mixed_results(self):
        # Unknown app, plus valid but explicitly disabled app. Neither is executed.
        import io
        img=io.BytesIO();Image.new('RGBA',(128,128),'blue').save(img,format='PNG')
        with zipfile.ZipFile(self.source,'w') as z:
            for name,disabled in [('unseen-pad',False),('disabled-pad',True)]:
                d=dict(id=name,version='1',name=name,description='QA unknown app',publisher='brunonlinespace',portable_command=['main.py'],icon='pkg/icon.png',component_kind='editor',extensions=['.txt'],capabilities={'routing':True,'open':True,'create':True},project_license='GPL-3.0-or-later')
                if disabled:d['flatpak']={'enabled':False}
                z.writestr(name+'/suite-pythoine-component.json',json.dumps(d));z.writestr(name+'/main.py','raise RuntimeError("must not execute")');z.writestr(name+'/pkg/icon.png',img.getvalue());z.writestr(name+'/pkg/requirements.txt','PyQt6>=6.7,<7\n')
        original=digest(self.source)
        for name in ('discover','validate','assess','prepare','cache_info'):
            with self.subTest(name=name):
                op=self.ops[name];v=self.values(name)
                status,code,log=run(self.factory,op,v,self.roots,threading.Event(),lambda _:None,lambda *_:None)
                rows,errors=read_history(self.roots['state']);self.assertEqual(errors,0);record=next(r for r in rows if r['log']==log)
                if name=='cache_info':self.assertEqual(code,0);self.assertIsNone(record['factory_report'])
                elif name=='discover':self.assertEqual(code,0);self.assertEqual(len(record['factory_report']['rows']),2)
                else:
                    self.assertEqual(code,1);self.assertEqual(status,'Failed');results={r['id']:r['status'] for r in record['factory_report']['rows']};self.assertEqual(results['disabled-pad'],'unsupported');self.assertEqual(results['unseen-pad'],{'validate':'validated','assess':'assessed','prepare':'prepared'}[name])
        self.assertEqual(digest(self.source),original)
