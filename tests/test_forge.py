"""Independent reference checks for original game primitives."""
import hashlib
import json
import math
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import forge


class TerrainTests(unittest.TestCase):
    def test_mixer_golden_vectors(self):
        self.assertEqual(forge.mix64(0), 0)
        self.assertEqual(forge.mix64(1), 0x5692161D100B05E5)
        self.assertEqual(forge.mix64(2), 0xDBD238973A2B148A)
        self.assertEqual(forge.mix64(-1), forge.mix64((1 << 64) - 1))

    def test_lattice_and_height_range(self):
        rng = random.Random(9827)
        for _ in range(100):
            x, z = rng.randint(-10000, 10000), rng.randint(-10000, 10000)
            self.assertTrue(-1 <= forge.lattice(9, x, z) < 1)
            self.assertLessEqual(abs(forge.height(9, x, z)), 26.75)

    def test_independent_interpolation(self):
        # Weighted sum reference, using global floor division directly.
        for x in range(-17, 17):
            for z in range(-9, 9):
                p = 8
                gx, gz = math.floor(x / p), math.floor(z / p)
                u, v = x / p - gx, z / p - gz
                u, v = 3*u*u - 2*u*u*u, 3*v*v - 2*v*v*v
                expected = sum(w * forge.lattice(77, gx + i, gz + j)
                               for i, j, w in ((0, 0, (1-u)*(1-v)),
                                               (1, 0, u*(1-v)),
                                               (0, 1, (1-u)*v),
                                               (1, 1, u*v)))
                self.assertAlmostEqual(forge.noise(77, x, z, p), expected, places=14)

    def test_seams(self):
        for seed in (0, 42, -9):
            for cx, cz in ((0, 0), (-1, -2), (7, -3), (1000000, -1000000)):
                for cells, spacing in ((1, 1), (5, 3), (16, 2)):
                    self.assertTrue(all(forge.seam_check(seed, cx, cz, cells, spacing).values()))

    def test_grid_deterministic_and_seed_sensitive(self):
        a = forge.chunk_grid(0, -1, 2, 5)
        self.assertEqual(a, forge.chunk_grid(0, -1, 2, 5))
        self.assertNotEqual(a, forge.chunk_grid(1, -1, 2, 5))
        self.assertEqual([len(row) for row in a], [6]*6)

    def test_cached_grid_equivalent_to_point_reference(self):
        for seed, cx, cz, cells, spacing in ((3, 1, -1, 19, 1),
                                              (-7, -80, 9, 25, 5),
                                              (9, -1, 0, 60, 2)):
            expected = [[forge.height(seed, (cx*cells+x)*spacing,
                                      (cz*cells+z)*spacing)
                         for x in range(cells+1)] for z in range(cells+1)]
            self.assertEqual(forge.chunk_grid(seed, cx, cz, cells, spacing), expected)

    def test_obj_winding_and_bounds(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "terrain.obj"
            self.assertEqual(forge.export_obj(p, 42, -1, 2, 5, 2),
                             {"vertices": 36, "triangles": 50})
            verts, faces = [], []
            for row in p.read_text().splitlines():
                values = row.split()
                if values[0] == "v":
                    verts.append(tuple(map(float, values[1:])))
                elif values[0] == "f":
                    faces.append(tuple(map(int, values[1:])))
            for face in faces:
                self.assertTrue(all(1 <= i <= len(verts) for i in face))
                a, b, c = [verts[i-1] for i in face]
                # Y component of cross(b-a,c-a) is positive.
                y = (b[2]-a[2])*(c[0]-a[0]) - (b[0]-a[0])*(c[2]-a[2])
                self.assertGreater(y, 0)
            self.assertEqual(forge.bounds(verts)["min"][0], -10)
            self.assertEqual(forge.bounds(verts)["max"][2], 30)
            digest = hashlib.sha256(p.read_bytes()).digest()
            forge.export_obj(p, 42, -1, 2, 5, 2)
            self.assertEqual(hashlib.sha256(p.read_bytes()).digest(), digest)

    def test_invalid(self):
        for c, spacing in ((0, 1), (513, 1), (32, 0)):
            with self.assertRaises(ValueError):
                forge.chunk_grid(0, 0, 0, c, spacing)
        with self.assertRaises(ValueError):
            forge.noise(0, 1, 1, 0)


class GeometryTests(unittest.TestCase):
    def test_lod(self):
        thresholds = (10, 20, 30)
        for distance, expected in [(0, 0), (9.99, 0), (10, 1), (20, 2), (999, 3)]:
            self.assertEqual(forge.lod_level(distance, thresholds), expected)
        self.assertEqual(forge.lod_level(10.5, thresholds, 0, 1), 0)
        self.assertEqual(forge.lod_level(11, thresholds, 0, 1), 1)
        self.assertEqual(forge.lod_level(9, thresholds, 1, 1), 1)
        self.assertEqual(forge.lod_level(8.99, thresholds, 1, 1), 0)
        self.assertEqual(forge.lod_level(60, thresholds, 0, 1), 3)

    def test_lod_invalid(self):
        for args in [(-1, [10]), (math.nan, [10]), (3, [10, 10]), (3, [0]),
                     (3, [10], 2), (3, [10], 0, -1)]:
            with self.assertRaises(ValueError):
                forge.lod_level(*args)

    def test_bounds(self):
        self.assertEqual(forge.bounds(iter([(4, 1, -2), (-2, 5, 0), (1, 2, -3)])),
                         {"min": [-2, 1, -3], "max": [4, 5, 0]})
        self.assertEqual(forge.distance((0, 0, 0), (1, 2, 2)), 3)
        for pts in ([], [(1, 2)], [(1, math.inf, 3)]):
            with self.assertRaises(ValueError):
                forge.bounds(pts)

    def test_sphere_clip(self):
        # Cube [-10,10]^3; any axis outside by more than radius is rejected.
        planes = [(1, 0, 0, 10), (-1, 0, 0, 10), (0, 1, 0, 10),
                  (0, -1, 0, 10), (0, 0, 1, 10), (0, 0, -1, 10)]
        rng = random.Random(7)
        for _ in range(400):
            p = tuple(rng.uniform(-20, 20) for _ in range(3))
            radius = rng.uniform(0, 5)
            expected = max(map(abs, p)) <= 10 + radius
            self.assertEqual(forge.sphere_visible(planes, p, radius), expected)
            scaled = [tuple(k*3 for k in plane) for plane in planes]
            self.assertEqual(forge.sphere_visible(scaled, p, radius), expected)
        self.assertTrue(forge.sphere_visible(planes, (12, 0, 0), 2))
        self.assertFalse(forge.sphere_visible(planes, (12.00001, 0, 0), 2))
        with self.assertRaises(ValueError):
            forge.sphere_visible([(0, 0, 0, 1)], (0, 0, 0), 1)


def chunk(kind, data):
    return struct.pack("<I4s", len(data), kind) + data


def glb(*parts, magic=b"glTF", version=2, wrong_size=0):
    body = b"".join(parts)
    return struct.pack("<4sII", magic, version, 12+len(body)+wrong_size) + body


def json_chunk(obj):
    data = json.dumps(obj).encode()
    return chunk(b"JSON", data + b" " * (-len(data) % 4))


class GLBTests(unittest.TestCase):
    def inspect(self, data, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.glb"
            path.write_bytes(data)
            return forge.glb_inspect(path, **kw)

    def test_valid_container(self):
        data = glb(json_chunk({"asset": {"version": "2.0"}, "meshes": [{}, {}],
                               "materials": [{}]}), chunk(b"BIN\0", b"1234"))
        result = self.inspect(data)
        self.assertEqual(result["counts"]["meshes"], 2)
        self.assertEqual(result["counts"]["materials"], 1)
        self.assertEqual(result["file_bytes"], len(data))
        self.assertEqual(len(result["chunks"]), 2)

    def test_unknown_chunk(self):
        j = json_chunk({"asset": {"version": "2.0"}})
        self.assertEqual(len(self.inspect(glb(j, chunk(b"TST0", b"1234")))["chunks"]), 2)

    def test_bad_glb(self):
        j = json_chunk({"asset": {"version": "2.0"}})
        bad = [
            b"short", glb(j, magic=b"oops"), glb(j, version=1),
            glb(j, wrong_size=4), glb(chunk(b"BIN\0", b"1234"), j),
            glb(j, j), glb(j, chunk(b"BIN\0", b"1234"), chunk(b"BIN\0", b"1234")),
            glb(j, chunk(b"TST0", b"123")), glb(chunk(b"JSON", b"bad!")),
            glb(json_chunk({"asset": {"version": "1.0"}})),
            glb(json_chunk({"asset": {"version": "2.0"}, "nodes": {}})),
            glb(j)[:-1], glb(j, struct.pack("<I4s", 200, b"TST0")),
            glb(j, b"1234")
        ]
        for data in bad:
            with self.subTest(data=data[:20]):
                with self.assertRaises(ValueError):
                    self.inspect(data)
        with self.assertRaises(ValueError):
            self.inspect(glb(j), max_json=4)

    def test_cli(self):
        proc = subprocess.run([sys.executable, str(ROOT / "forge.py"), "seams",
                               "--seed", "-8", "--cx", "-2", "--cells", "4"],
                              capture_output=True, check=True, text=True)
        self.assertTrue(all(json.loads(proc.stdout).values()))


if __name__ == "__main__":
    unittest.main()
