"""Execute the independent Manifest Maker adapter through the unchanged host."""
import hashlib,tempfile,threading,unittest
from pathlib import Path
from brunonlinespace.contract import load
from brunonlinespace.execution import run
from brunonlinespace.qa.archive_fixture import archived_factory

class ManifestMakerAdapter(unittest.TestCase):
    def test_backend_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/'input directory';source.mkdir()
            (source/'hello.txt').write_bytes(b'hello')
            output=root/'output directory'
            roots={k:root/k for k in ('config','state','data','cache')}
            factory=load(archived_factory(self,'manifest-maker'))
            op=factory.meta['operations'][0]
            def execute(dest,filename='SOURCE_MANIFEST.sha256'):
                return run(factory,op,{'source':str(source),'output':str(dest),'filename':filename},roots,threading.Event(),lambda _:None,lambda *_:None)
            result=execute(output)
            self.assertEqual(result[:2],('Completed',0),Path(result[2]).read_text())
            target=output/'SOURCE_MANIFEST.sha256'
            expected=hashlib.sha256(b'hello').hexdigest()+'  hello.txt\n'
            self.assertEqual(target.read_text(),expected)
            self.assertNotEqual(execute(output)[:2],('Completed',0))
            self.assertEqual(target.read_text(),expected)
            self.assertNotEqual(execute(source/'nested')[:2],('Completed',0))
            self.assertFalse((source/'nested').exists())
            self.assertNotEqual(execute(root/'other','../escape')[:2],('Completed',0))
            self.assertFalse((root/'escape').exists())
