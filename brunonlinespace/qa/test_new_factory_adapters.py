"""Native-host adapter contracts and real subprocess smoke tests (no remote writes)."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile
from brunonlinespace.contract import load,validate,command
from brunonlinespace.execution import run
from brunonlinespace.paths import Settings
from brunonlinespace.qa.check_release import ROOT
from brunonlinespace.qa.archive_fixture import archived_factory

class NewFactoryAdapters(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix='new factories ');self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.roots={k:self.root/k for k in ('config','state','data','cache')}
        self.module=load(archived_factory(self, 'linspectacles-module-zip-factory'))
        self.github=load(archived_factory(self, 'linspectacles-github-release-factory'))
        self.hub=self.root/'hub source'; module=self.hub/'modules'/'one';module.mkdir(parents=True)
        (module/'module.json').write_text(json.dumps({'id':'new-module','name':'New module','version':'1.0.0','entrypoint':'main.py'}));(module/'main.py').write_text('pass\n');(module/'README.md').write_text('Example')
    def operation(self,f,id):return next(x for x in f.meta['operations'] if x['id']==id)
    def execute(self,f,id,values):
        return run(f,self.operation(f,id),values,self.roots,threading.Event(),lambda _:None,lambda *_:None)
    def test_module_operations(self):
        before={p:p.read_bytes() for p in self.hub.rglob('*') if p.is_file()}
        result=self.execute(self.module,'inspect',{'source':str(self.hub)});self.assertEqual(result[:2],('Completed',0));self.assertIn('new-module',Path(result[2]).read_text())
        for opid in ('all','module'):
            output=self.root/opid;result=self.execute(self.module,opid,{'source':str(self.hub),'output':str(output),'module':'new-module'});self.assertEqual(result[:2],('Completed',0));
            with zipfile.ZipFile(output/'linspectacles-module-new-module-1.0.0.zip') as z:self.assertEqual(set(z.namelist()),{'one/main.py','one/module.json','one/README.md'});self.assertIsNone(z.testzip())
        self.assertEqual({p:p.read_bytes() for p in self.hub.rglob('*') if p.is_file()},before)
    def test_publish_arguments_and_consent(self):
        op=self.operation(self.github,'publish'); plan=self.root/'publication-plan.json';plan.write_text('{}')
        vals={'plan':str(plan),'approve_plan':'a'*64,'workers':'5','output':str(self.root/'out'),'allow_partial':True}
        validated=validate(op,vals);argv,_=command(op,validated,self.root)
        self.assertIn('publish',argv);self.assertIn('--approve-plan',argv);self.assertIn('--allow-partial',argv);self.assertTrue(op['confirmation']);self.assertTrue(op['show_details'])
        for field in ('plan','approve_plan'):
            with self.assertRaises(ValueError):validate(op,dict(vals,**{field:''}))
        settings=Settings(self.roots);settings.remember(self.github,op,validated)
        self.assertFalse({'plan','approve_plan','allow_partial'} & set(settings.remembered(self.github,op)))
    @unittest.skipUnless(os.name=='posix','POSIX mock CLI executable')
    def test_actual_host_preview_with_fake_gh(self):
        bin=self.root/'bin';bin.mkdir();gh=bin/'gh';gh.write_text('#!/bin/sh\n[ "$1" = api ] || exit 91\ncase "$*" in *-X*|*--input*) exit 92;; esac\nprintf "[]\\n"\n');gh.chmod(0o755)
        output=self.root/'preview'
        with patch.dict(os.environ,{'PATH':str(bin)+os.pathsep+os.environ.get('PATH','')}):
            result=self.execute(self.github,'preview',{'org':'linspectacles','workers':'5','verbose':True,'output':str(output)})
        self.assertEqual(result[:2],('Completed',0),Path(result[2]).read_text());raw=(output/'publication-plan.json').read_bytes();self.assertEqual(json.loads(raw)['candidates'],[]);self.assertIn(hashlib.sha256(raw).hexdigest(),Path(result[2]).read_text())
    def test_show_details_boolean(self):
        for factory in (self.github,self.module):
            for op in factory.meta['operations']:self.assertIs(op['show_details'],True)
        folder=self.root/self.module.id;folder.mkdir();meta=json.loads((self.module.folder/'factory.json').read_text());meta['operations'][0]['show_details']='yes';(folder/'factory.json').write_text(json.dumps(meta));(folder/'payload.zip').write_bytes(self.module.archive.read_bytes())
        with self.assertRaisesRegex(ValueError,'show_details'):load(folder)
