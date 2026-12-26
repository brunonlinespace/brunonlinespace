"""Real host subprocess checks of the new read-only factory adapter."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
import zipfile
from brunonlinespace.contract import load, command, validate, digest
from brunonlinespace.execution import run
from brunonlinespace.qa.check_release import ROOT
from brunonlinespace.qa.archive_fixture import archived_factory


class ReadmeCheckerAdapter(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='readme checker ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.catalogue = self.root / 'catalogue files'
        self.ref = self.catalogue / 'demo' / 'README.md'
        self.ref.parent.mkdir(parents=True)
        self.baseline = 'Repository: <https://github.com/linspectacles/demo>\nCurrent release: **1.0.0**\n\nDemo.\n'
        self.ref.write_bytes(self.baseline.encode())
        self.batch = self.root / 'batch sources'; self.batch.mkdir()
        self.roots = {k:self.root/k for k in ('config','state','data','cache')}
        self.factory = load(archived_factory(self, 'linspectacles-readme-checker-factory'))
        self.source = self.batch/'demo.zip'
        self.make(self.source)

    def make(self, path, version='1.0.0', extra='', entry_version=None):
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path,'w') as z:
            z.writestr('demo/applet.json',json.dumps({'id':'linspectacles-demo','repository':'https://github.com/linspectacles/demo','version':version,'entrypoint':'main.py'}))
            z.writestr('demo/main.py',f'APPLET_VERSION = {entry_version or version!r}\nraise RuntimeError("must never execute applet")\n')
            z.writestr('demo/README.md',self.baseline.replace('1.0.0',version)+extra)

    def execute(self, opid='check', source=None, **kwargs):
        op = next(o for o in self.factory.meta['operations'] if o['id']==opid)
        vals = {'catalogue':str(self.catalogue),'source':str(source or self.source),'no_recursive':False,**kwargs}
        result = run(self.factory,op,vals,self.roots,threading.Event(),lambda _:None,lambda *_:None)
        return result[:2],Path(result[2]).read_text(encoding='utf-8')

    def test_exact_and_release_only_and_read_only(self):
        for ver,status in [('1.0.0','[PASS]'),('1.0.1','[PASS (RELEASE ONLY)]')]:
            self.make(self.source,ver)
            before = (digest(self.source),digest(self.ref),digest(self.factory.archive))
            result,log = self.execute()
            self.assertEqual(result,('Completed',0),log);self.assertIn(status,log)
            self.assertEqual(before,(digest(self.source),digest(self.ref),digest(self.factory.archive)))

    def test_failure_report_saved_and_no_overwrite(self):
        self.make(self.source,extra='Unauthorised content.\n')
        output = self.root/'reports'; output.mkdir(); (output/'existing.txt').write_text('keep')
        for count in (1,2):
            result,log = self.execute('report',output=str(output))
            self.assertEqual(result,('Failed',1),log);self.assertIn('[FAIL]',log);self.assertIn('Saved audit report:',log)
            reports = list(output.glob('readme-audit-*.txt'));self.assertEqual(len(reports),count)
            self.assertTrue(all('Unauthorised README difference' in p.read_text(encoding='utf-8') for p in reports))
        self.assertEqual((output/'existing.txt').read_text(),'keep')

    def test_batch_recursive_and_immediate(self):
        self.make(self.batch/'nested'/'bad.zip',entry_version='9.9.9')
        result,log=self.execute(source=self.batch)
        self.assertEqual(result,('Failed',2),log);self.assertIn('2 checked',log);self.assertIn('[ERROR]',log)
        result,log=self.execute(source=self.batch,no_recursive=True)
        self.assertEqual(result,('Completed',0),log);self.assertIn('1 checked',log)

    def test_output_inside_inputs_rejected(self):
        for path in (self.catalogue/'reports',self.batch/'reports'):
            result,log=self.execute('report',source=self.batch,output=str(path))
            self.assertEqual(result,('Failed',2),log);self.assertIn('must be outside',log);self.assertFalse(path.exists())

    def test_arguments_and_gui_contract(self):
        for op in self.factory.meta['operations']:
            self.assertTrue(op['show_details']);self.assertEqual(op['platforms'],['linux','win32'])
            vals=validate(op,{'source':str(self.source),'catalogue':str(self.catalogue),'no_recursive':True,'output':str(self.root/'reports')})
            argv,_=command(op,vals,self.root)
            self.assertIn(str(self.source),argv);self.assertIn(str(self.catalogue),argv);self.assertIn('--no-recursive',argv)
            self.assertEqual('--output' in argv,op['id']=='report')
