"""Pure Python preflight tests plus explicitly requested native Blender fixtures."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from blender_gate import inspect_glb, png_dimensions, sha256


def fake_glb(path, doc):
    raw = json.dumps(doc).encode()
    raw += b" " * ((-len(raw)) % 4)
    path.write_bytes(struct.pack("<4sIIII", b"glTF", 2, len(raw)+20, len(raw), 0x4E4F534A)+raw)


class Preflight(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"fixture.glb"

    def test_embedded_buffers(self):
        fake_glb(self.path, {"asset":{"version":"2.0"},"buffers":[{"byteLength":4}]})
        self.assertTrue(inspect_glb(self.path)["self_contained_core_uris"])

    def test_inline_image(self):
        fake_glb(self.path, {"images":[{"uri":"data:image/png;base64,AAAA"}]})
        self.assertTrue(inspect_glb(self.path)["self_contained_core_uris"])

    def test_external_uri_rejected(self):
        for doc in ({"images":[{"uri":"../private.jpg"}]}, {"buffers":[{"uri":"https://example.test/data.bin"}]}):
            fake_glb(self.path, doc)
            with self.assertRaisesRegex(ValueError,"self-contained"):
                inspect_glb(self.path)

    def test_bad_length_rejected(self):
        fake_glb(self.path,{})
        self.path.write_bytes(self.path.read_bytes()+b"extra")
        with self.assertRaisesRegex(ValueError,"length"):
            inspect_glb(self.path)

    def test_short_header_rejected(self):
        self.path.write_bytes(b"glTF")
        with self.assertRaisesRegex(ValueError,"truncated"):
            inspect_glb(self.path)

    def test_hash(self):
        self.path.write_bytes(b"checked")
        self.assertEqual(sha256(self.path),hashlib.sha256(b"checked").hexdigest())

    def test_png_header(self):
        self.path.write_bytes(b"\x89PNG\r\n\x1a\n"+b"\x00\x00\x00\rIHDR"+struct.pack(">II",320,240))
        self.assertEqual(png_dimensions(self.path),(320,240))
        self.path.write_bytes(b"not PNG")
        with self.assertRaises(ValueError): png_dimensions(self.path)

    def test_existing_output_refused(self):
        fake_glb(self.path,{})
        result = subprocess.run([sys.executable,str(ROOT/"tools/blender_gate.py"),"--input",str(self.path),
                                 "--out",self.tmp.name],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("must not already exist",result.stderr)

    def test_missing_blender_refused(self):
        fake_glb(self.path,{})
        out = Path(self.tmp.name)/"new"
        result = subprocess.run([sys.executable,str(ROOT/"tools/blender_gate.py"),"--input",str(self.path),
                                 "--out",str(out),"--blender","absent-blender-gate-fixture"],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("Blender not installed",result.stderr)
        self.assertFalse(out.exists())


@unittest.skipUnless(os.environ.get("FORGE_RUN_BLENDER_GATE_TESTS")=="1",
                     "set FORGE_RUN_BLENDER_GATE_TESTS=1 to require actual Blender")
class Native(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.base = Path(cls.temp.name)
        blender = shutil.which("blender")
        if not blender:
            raise RuntimeError("native Blender required but unavailable")
        subprocess.run([blender,"-b","--factory-startup","--disable-autoexec","--python-exit-code","1",
                        "--python",str(ROOT/"tests/blender_gate_fixture.py"),"--",str(cls.base)],
                       check=True,capture_output=True,timeout=60)

    def gate(self, source, name, *extra):
        src=self.base/source
        before=sha256(src)
        out=self.base/name
        r=subprocess.run([sys.executable,str(ROOT/"tools/blender_gate.py"),"--input",str(src),"--out",str(out),
                          "--width","320","--height","240","--samples","4","--threads","2",*extra],
                         capture_output=True,text=True,timeout=90)
        self.assertEqual(sha256(src),before)
        return r,out

    def test_glb_cleanup_and_render(self):
        r,out=self.gate("fixture.glb","glb","--cleanup-exact-duplicates","--size-min","1.9","--size-max","2.1")
        self.assertEqual(r.returncode,0,r.stderr+r.stdout)
        audit=json.loads((out/"audit.json").read_text())
        self.assertEqual(audit["status"],"PASS")
        self.assertEqual(len(audit["cleanup"]["removed"]),1)
        self.assertEqual(audit["cleanup"]["post_cleanup"]["counts"]["mesh_objects"],1)
        self.assertTrue((out/"cleaned.blend").exists())
        self.assertEqual(png_dimensions(out/"proof.png"),(320,240))
        self.assertGreater(audit["pixel_smoke"]["mean_rgb_channel_span"],.002)

    def test_blend_and_render(self):
        r,out=self.gate("fixture.blend","blend","--size-min","1.9","--size-max","2.1")
        self.assertEqual(r.returncode,0,r.stderr+r.stdout)
        receipt=json.loads((out/"gate_receipt.json").read_text())
        self.assertTrue(receipt["source_unchanged"])
        self.assertEqual(receipt["status"],"PASS")
        self.assertFalse((out/"cleaned.blend").exists())

    def test_dimension_mismatch_holds(self):
        r,out=self.gate("fixture.glb","bad-scale","--size-max","0.1")
        self.assertNotEqual(r.returncode,0)
        audit=json.loads((out/"audit.json").read_text())
        self.assertEqual(audit["status"],"HOLD")
        self.assertFalse((out/"proof.png").exists())

    def test_blend_cleanup_refuses(self):
        r,out=self.gate("fixture.blend","bad-cleanup","--cleanup-exact-duplicates")
        self.assertNotEqual(r.returncode,0)
        self.assertFalse(out.exists())


if __name__=="__main__":
    unittest.main()
