import tempfile,unittest,json
from pathlib import Path
from brunonlinespace.contract import load,validate,command,execution_environment
from brunonlinespace.paths import Settings
from brunonlinespace.factory_results import read_report
from brunonlinespace.qa.check_release import ROOT
from brunonlinespace.qa.archive_fixture import archived_factory
class RepositoryAdapter(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='repository integration '); self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.factory=load(archived_factory(self, 'pythoine-flatpak-factory'));self.ops={o['id']:o for o in self.factory.meta['operations']}
        self.roots={k:self.root/k for k in ('config','data','state','cache')}
    def values(self,op):
        src=self.root/'previous run';src.mkdir(exist_ok=True);f=self.root/'selected file';f.touch()
        vals={x['id']:x.get('default',False if x['kind']=='bool' else '') for x in op['fields']}
        vals['output']=str(self.root/'fresh output')
        if 'source' in vals:
            field=next(x for x in op['fields'] if x['id']=='source');vals['source']=str(f if field['kind']=='file' else src)
        if 'deployment' in vals:vals['deployment']=str(self.root/'deployment')
        if 'approve_plan' in vals:vals['approve_plan']='a'*64
        return vals
    def test_six_new_operation_mappings(self):
        stages={'repository':'repository','import_builds':'repository','import_bundle':'repository','publication_plan':'publication-plan','verify_repository':'verify-repository','publish':'publish'}
        self.assertEqual(len(self.ops),15)
        for name,stage in stages.items():
            op=self.ops[name];v=validate(op,self.values(op));argv,_=command(op,v,self.root)
            self.assertEqual(op['result_report']['stage'],stage);self.assertIn(v['source'],argv);self.assertIn(v['output'],argv)
            if name=='publish':self.assertIn('--publish-plan',argv);self.assertIn('--approve-plan',argv);self.assertIn(v['deployment'],argv)
            elif name=='verify_repository':self.assertIn('--verify-repository',argv)
            else:self.assertEqual(argv[argv.index('--through')+1],stage)
    def test_approval_and_deployment_required(self):
        op=self.ops['publish'];v=self.values(op)
        for k in ('approve_plan','deployment'):
            bad=dict(v);bad[k]=''
            with self.assertRaises(ValueError):validate(op,bad)
    def test_publication_approval_not_persisted(self):
        op=self.ops['publish'];v=self.values(op);v['allow_partial']=True
        settings=Settings(self.roots);settings.remember(self.factory,op,v)
        self.assertFalse({'approve_plan','deployment','allow_partial','source'} & set(settings.remembered(self.factory,op)))
        group=settings.data['factory_settings'][self.factory.id]['operations']['publish']
        self.assertNotIn('approve_plan',group);self.assertNotIn('allow_partial',group)
    def test_protected_factory_directory_cannot_be_deployed_to(self):
        op=self.ops['publish'];v=self.values(op);v['deployment']=str(self.roots['data']/'factories'/'bad')
        with self.assertRaises(ValueError):execution_environment(op,validate(op,v),self.roots)
    def test_repository_report_readable(self):
        op=self.ops['publication_plan'];d=self.root/'out';d.mkdir();(d/'report.json').write_text(json.dumps({'factory_version':6,'stage':'publication-plan','results':[{'id':'new-pad','version':'2','status':'update'},{'id':'other','status':'excluded','error':'failed'}]}))
        rows=read_report(op,str(d),'6')['rows'];self.assertEqual([r['status'] for r in rows],['update','excluded'])
if __name__=='__main__':unittest.main()
