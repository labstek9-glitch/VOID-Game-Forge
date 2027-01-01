import hashlib
import json
import lzma
from pathlib import Path
import tempfile
import unittest
import zipfile
from tools.claude_restore import restore

class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
    def pack(self, files, *, manifest=None, name='a.zip'):
        p=self.root/name
        actual={k:hashlib.sha256(v).hexdigest() for k,v in files.items()}
        with zipfile.ZipFile(p,'w') as z:
            for k,v in files.items(): z.writestr('VOID_FORGE/'+k,v)
            z.writestr('VOID_FORGE/MANIFEST.json',json.dumps(actual if manifest is None else manifest))
        return p
    def test_assemble(self):
        raw=b'local geometry bytes'*100; encoded=lzma.compress(raw); half=len(encoded)//2
        idx={'world.blend':{'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'parts':['x.1','x.2']}}
        p=self.pack({'big/index.json':json.dumps(idx).encode(),'big/x.1':encoded[:half],'big/x.2':encoded[half:]})
        out=self.root/'out'; got=restore([p],out,True)
        self.assertEqual((out/'world.blend').read_bytes(),raw); self.assertEqual(got['manifest_entries'],3)
    def test_bad_hash(self):
        p=self.pack({'file':b'abc'},manifest={'file':'0'*64}); out=self.root/'out'
        with self.assertRaises(ValueError): restore([p],out)
        self.assertFalse(out.exists())
    def test_traversal(self):
        p=self.pack({'../escape':b'bad'}); out=self.root/'out'
        with self.assertRaises(ValueError): restore([p],out)
        self.assertFalse(out.exists())
    def test_case_ancestor(self):
        p=self.pack({'A/one':b'1','a/two':b'2'})
        with self.assertRaises(ValueError): restore([p],self.root/'out')
    def test_bad_stream(self):
        raw=b'a'; idx={'x':{'size':1,'sha256':hashlib.sha256(raw).hexdigest(),'parts':['p']}}
        p=self.pack({'big/index.json':json.dumps(idx).encode(),'big/p':lzma.compress(raw)+b'extra'})
        with self.assertRaises(ValueError): restore([p],self.root/'out',True)
    def test_no_overwrite(self):
        p=self.pack({'x':b'x'});out=self.root/'out';out.mkdir()
        with self.assertRaises(ValueError):restore([p],out)
    def test_member_collision(self):
        p=self.pack({'a':b'x','A':b'y'})
        with self.assertRaises(ValueError):restore([p],self.root/'out')
if __name__=='__main__': unittest.main()
