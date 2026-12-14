"""Dependency-free CLI tests and isolated launch dispatch; no live Qt claims."""
import ast
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[2]

class DelegatedIntakeCLI(unittest.TestCase):
    @unittest.skipUnless(sys.platform.startswith('linux'),'Linux-only protocol')
    def test_protocol_without_qt_or_storage(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td); env=dict(os.environ)
            for key in ('HOME','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_CACHE_HOME','XDG_STATE_HOME'):
                env[key]=str(home/key)
            env.pop('DISPLAY',None);env.pop('WAYLAND_DISPLAY',None);env.pop('PYTHONPATH',None)
            result=subprocess.run([sys.executable,'-B','-S',str(ROOT/'main.py'),'--developer-intake-protocol-version'],cwd=home,env=env,capture_output=True,text=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),(0,'1',''))
            self.assertEqual(list(home.iterdir()),[])

    def test_dedicated_and_legacy_dispatch(self):
        fake=types.ModuleType('brunonlinespace.app');fake.main=Mock(return_value=0)
        with tempfile.TemporaryDirectory() as td, patch.dict(sys.modules,{'brunonlinespace.app':fake}),patch('sys.platform','linux'):
            archive=Path(td)/'source with spaces.zip';archive.write_bytes(b'fixture')
            for args, expected, exit_code in [
                (['--developer-intake',str(archive)],{'intake_only':True,'intake_path':archive.resolve()},0),
                (['--developer-intake'],{'intake_only':True,'intake_path':None},0),
                ([str(archive)],{},0),([],{},0),
                (['--developer-intake',str(archive),'extra'],None,2),
                (['--developer-intake',str(archive)+'.absent.zip'],None,2),
                (['--developer-intake-protocol-version','extra'],None,2)]:
                fake.main.reset_mock()
                with patch('sys.argv',[str(ROOT/'main.py'),*args]),self.assertRaises(SystemExit) as outcome:
                    runpy.run_path(str(ROOT/'main.py'),run_name='__main__')
                self.assertEqual(outcome.exception.code,exit_code)
                if expected is None:fake.main.assert_not_called()
                else:fake.main.assert_called_once_with(**expected)

    def test_direct_dialog_reuse_and_cleanup(self):
        tree=ast.parse((ROOT/'brunonlinespace/app.py').read_text())
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run_intake_only')
        dialog=Mock();config=Mock();catalog=Mock();factory=Mock(return_value=dialog)
        scope={'DeveloperIntakeConfig':config,'DeveloperComponentCatalog':catalog,
               'DeveloperIntakeDialog':factory,'open_folder':Mock(),'error':Mock()}
        exec(compile(ast.Module(body=[function],type_ignores=[]),'<isolated Intake launch>', 'exec'),scope)
        roots={'config':Path('/tmp/test-config')}; path=Path('/tmp/file.zip')
        for incoming,prepare,expected_exec in [(None,True,True),(path,True,True),(path,False,False)]:
            dialog.reset_mock();dialog.load_zip.return_value=prepare
            self.assertEqual(scope['run_intake_only'](roots,incoming),0)
            self.assertEqual(dialog.exec.called,expected_exec)
            dialog.cleanup_session_vault.assert_called_once()
        config.assert_called_with(roots['config']/'developer-intake.json')
        catalog.assert_called_with(roots['config']/'developer-components.json',config.return_value)
        factory.assert_called_with(None,config.return_value,catalog.return_value,open_path_callback=scope['open_folder'])

    def test_windows_does_not_enter_delegated_mode(self):
        with patch('sys.platform','win32'),patch('sys.argv',[str(ROOT/'main.py'),'--developer-intake-protocol-version']),self.assertRaises(SystemExit) as result:
            runpy.run_path(str(ROOT/'main.py'),run_name='__main__')
        self.assertEqual(result.exception.code,2)

if __name__=='__main__':unittest.main()
