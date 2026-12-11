"""Frozen Linux external-process boundary regression tests."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import contextmanager
from unittest.mock import patch
import zipfile

from brunonlinespace.contract import availability, command, digest, execution_environment, load, probe_python
from brunonlinespace.execution import run
from brunonlinespace.host_environment import host_environment


class HostEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='host-env-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.mount = self.root / '.mount_example'
        self.bundle = self.mount / 'usr/lib/example/_internal'
        self.bundle.mkdir(parents=True)
        self.exe = self.bundle.parent / 'example'
        self.host = self.root / 'native-libs'
        self.host.mkdir()
        self.roots = {k:self.root/k for k in ('data','state','cache','config')}
        self.raw = {'APPDIR':str(self.mount), 'APPIMAGE':str(self.root/'example.AppImage'),
                    'PATH':os.environ.get('PATH', os.defpath), 'HOME':str(self.root),
                    'LD_LIBRARY_PATH':str(self.bundle), 'UNRELATED_TEST':'preserve'}

    @contextmanager
    def frozen(self):
        with patch.object(sys,'platform','linux'), patch.object(sys,'frozen',True,create=True), \
                patch.object(sys,'_MEIPASS',str(self.bundle),create=True), patch.object(sys,'executable',str(self.exe)):
            yield

    def test_no_original_removes_bundle_only(self):
        with self.frozen():
            clean = host_environment(self.raw)
            self.assertNotIn('LD_LIBRARY_PATH', clean)
            self.assertEqual(clean['UNRELATED_TEST'],'preserve')
            self.assertIn('LD_LIBRARY_PATH', self.raw)
            self.assertEqual(host_environment(clean),clean)

    def test_original_restored_and_review_idempotent(self):
        raw = dict(self.raw, LD_LIBRARY_PATH_ORIG=os.pathsep.join([str(self.mount/'usr/lib'),str(self.host),'/usr/lib64']))
        with self.frozen():
            clean = host_environment(raw)
            self.assertEqual(clean['LD_LIBRARY_PATH'],os.pathsep.join([str(self.host),'/usr/lib64']))
            self.assertNotIn('LD_LIBRARY_PATH_ORIG',clean)
            self.assertEqual(host_environment(clean),clean)

    def test_empty_original(self):
        with self.frozen():
            self.assertNotIn('LD_LIBRARY_PATH',host_environment(dict(self.raw,LD_LIBRARY_PATH_ORIG='')))

    def test_native_paths_preserved_bundle_paths_filtered(self):
        sibling = str(self.mount)+'-not-a-bundle'
        raw = dict(self.raw, QT_PLUGIN_PATH=os.pathsep.join([str(self.bundle/'PyQt6/Qt6/plugins'),sibling]),
                   QT_QPA_PLATFORM_PLUGIN_PATH=str(self.mount/'usr/plugins'),
                   PYTHONPATH=os.pathsep.join([str(self.bundle),str(self.host)]),
                   PATH=os.pathsep.join([str(self.mount/'usr/bin'),self.raw['PATH']]),
                   QML2_IMPORT_PATH=str(self.bundle/'qml'), QT_QPA_PLATFORM='wayland',
                   PYTHONNOUSERSITE='1', TEST_CACHE=str(self.root/'cache'), DISPLAY=':0')
        with self.frozen():
            clean=host_environment(raw)
        self.assertEqual(clean['QT_PLUGIN_PATH'],sibling)
        self.assertNotIn('QT_QPA_PLATFORM_PLUGIN_PATH',clean)
        self.assertNotIn('QML2_IMPORT_PATH',clean)
        self.assertEqual(clean['PYTHONPATH'],str(self.host))
        self.assertEqual(clean['PATH'],self.raw['PATH'])
        for key in ('QT_QPA_PLATFORM','PYTHONNOUSERSITE','TEST_CACHE','DISPLAY','APPIMAGE','APPDIR'):
            self.assertEqual(clean[key],raw[key])

    def test_unrelated_appdir_is_not_a_bundle(self):
        with self.frozen():
            clean=host_environment(dict(self.raw,APPDIR=str(self.host),QT_PLUGIN_PATH=str(self.host/'plugins')))
        self.assertEqual(clean['QT_PLUGIN_PATH'],str(self.host/'plugins'))

    def test_portable_and_windows_unchanged(self):
        raw=dict(self.raw,LD_LIBRARY_PATH_ORIG='/native',QT_PLUGIN_PATH=str(self.bundle/'plugins'))
        for platform,frozen in [('linux',False),('win32',True),('darwin',True)]:
            with self.subTest(platform=platform,frozen=frozen),patch.object(sys,'platform',platform),patch.object(sys,'frozen',frozen,create=True):
                clean=host_environment(raw)
                self.assertEqual(clean,raw)
                self.assertIsNot(clean,raw)

    def test_review_and_launch_use_same_host_environment(self):
        op={'runner':'python','entry':'factory.py','fields':[{'id':'token','label':'Token','kind':'text'}],
            'args':[],'env':{'TEST_SETTING':'token'}}
        with self.frozen(),patch.dict(os.environ,self.raw,clear=True):
            before=dict(os.environ)
            env,mapped=execution_environment(op,{'token':'mapped'},self.roots)
            self.assertEqual(mapped,{'TEST_SETTING':'mapped'})
            self.assertNotIn('LD_LIBRARY_PATH',env)
            self.assertEqual(dict(os.environ),before)
            self.assertEqual(execution_environment(op,{'token':'mapped'},self.roots,env),(env,mapped))
            with patch('brunonlinespace.contract.subprocess.run') as launch:
                launch.return_value.returncode=0
                probe_python(op)
                self.assertNotIn('LD_LIBRARY_PATH',launch.call_args.kwargs['env'])

    @unittest.skipUnless(sys.platform.startswith('linux') and shutil.which('gcc'), 'Linux C compiler required')
    def test_native_library_conflict_reproduced_and_fixed_through_factory_run(self):
        # A real dynamic loader failure: same soname, incompatible versioned symbols.
        libsource=self.root/'lib.c'; libsource.write_text('int answer(void){return 42;}\n')
        native=self.root/'native.c'; native.write_text('extern int answer(void); int main(void){return answer()==42?0:1;}\n')
        for target,version in ((self.host,'HOST_ABI_2'),(self.bundle,'HOST_ABI_1')):
            versionmap=target/'version.map'; versionmap.write_text(version+' { global: answer; };\n')
            subprocess.run(['gcc','-shared','-fPIC',str(libsource),'-Wl,-soname,libfactoryprobe.so.1',
                            '-Wl,--version-script='+str(versionmap),'-o',str(target/'libfactoryprobe.so.1')],check=True,capture_output=True)
        tool=self.root/'native-tool'
        subprocess.run(['gcc',str(native),'-L'+str(self.host),'-l:libfactoryprobe.so.1','-Wl,-rpath,'+str(self.host),'-o',str(tool)],check=True,capture_output=True)
        raw=dict(os.environ,**self.raw)
        raw.pop('LD_LIBRARY_PATH_ORIG',None)
        failed=subprocess.run([str(tool)],env=raw,capture_output=True,text=True)
        self.assertNotEqual(failed.returncode,0)
        self.assertIn('HOST_ABI_2',failed.stderr)
        # Real host staging, interpreter preflight, factory launch and native grandchild.
        folder=self.roots['data']/'factories'/'test-factory'; folder.mkdir(parents=True)
        op={'id':'run','label':'Run','runner':'python','entry':'factory.py','platforms':['linux'],
            'fields':[],'args':[]}
        with zipfile.ZipFile(folder/'payload.zip','w') as archive:
            archive.writestr('factory.py','import os, subprocess\nassert "LD_LIBRARY_PATH_ORIG" not in os.environ\nsubprocess.run(['+repr(str(tool))+'], check=True)\nprint("native child passed")\n')
        meta={'schema':1,'id':'test-factory','name':'Test','version':'1','family':'QA','description':'test',
              'adapter_version':'1','payload_root':'','operations':[op],'payload_sha256':digest(folder/'payload.zip')}
        (folder/'factory.json').write_text(json.dumps(meta))
        factory=load(folder)
        with self.frozen(),patch.dict(os.environ,raw,clear=True):
            before=dict(os.environ)
            env,_=execution_environment(op,{},self.roots)
            status,code,log=run(factory,op,{},self.roots,threading.Event(),lambda _:None,lambda *_:None,env)
            self.assertEqual(dict(os.environ),before)
        self.assertEqual((status,code),('Completed',0),Path(log).read_text())
        self.assertIn('native child passed',Path(log).read_text())

    @unittest.skipUnless(sys.platform.startswith('linux'),'Linux runner fixture')
    def test_runner_lookup_uses_reviewed_path(self):
        native_bin=self.root/'bin'; native_bin.mkdir()
        bundled_bin=self.mount/'usr/bin'; bundled_bin.mkdir(parents=True)
        for directory in (native_bin,bundled_bin):
            p=directory/'bash'; p.write_text('#!/bin/sh\nexit 0\n');p.chmod(0o755)
        op={'runner':'bash','entry':'build.sh','platforms':['linux'],'fields':[],'args':[],'requires':['bash']}
        raw=dict(self.raw,PATH=os.pathsep.join([str(bundled_bin),str(native_bin)]))
        with self.frozen():
            env,_=execution_environment(op,{},self.roots,raw)
            self.assertEqual(availability(op,env),'')
            self.assertEqual(command(op,{},self.root,env)[0][0],str(native_bin/'bash'))
