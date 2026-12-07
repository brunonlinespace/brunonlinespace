import json,tempfile,unittest,os
from pathlib import Path
from brunonlinespace.contract import execution_environment,validate
from brunonlinespace.factory_results import read_report,result_lines
class Audit6(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
    def test_output_ancestor_of_store(self):
        roots={'data':self.root/'data'};op=dict(runner='python',entry='test.py',args=[],fields=[dict(id='output',kind='output')])
        with self.assertRaisesRegex(ValueError,'immutable factory store'):execution_environment(op,{'output':str(self.root)},roots)
    @unittest.skipUnless(os.name=='posix','symlink creation requires platform permission')
    def test_linked_output(self):
        p=self.root/'real';p.mkdir();link=self.root/'linked';link.symlink_to(p)
        op=dict(fields=[dict(id='output',kind='output',label='Output')]);
        with self.assertRaisesRegex(ValueError,'Linked output'):validate(op,{'output':str(link)})
    def test_qualified_verification_report(self):
        op={'result_report':{'path':'report.json','stage':'verify'}}
        (self.root/'report.json').write_text(json.dumps({'factory_version':6,'stage':'verify','results':[{'id':'new-pad','status':'verified','runtime_probe_verified':True,'startup_smoke_verified':True,'signature_trust':'embedded-key-only'}]}))
        lines=' '.join(result_lines(read_report(op,str(self.root),'6')))
        self.assertIn('not installed or functional verification',lines);self.assertIn('declared smoke passed',lines);self.assertIn('embedded-key-only',lines)
