"""Independent Python oracle and installer guard tests; no compiler/deps needed."""
import importlib.util
from pathlib import Path
import tarfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("blood_preflight", ROOT / "tools" / "blood_preflight.py")
preflight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preflight)


def trunc_free_chunk_index(x: int, size: int) -> int:
    if size < 1 or size > 10**9 or abs(x) > 10**9:
        raise ValueError("out of supported range")
    return -((-x + size - 1) // size) if x < 0 else x // size


def interval_overlap(a: int, b: int, c: int, d: int) -> bool:
    return a < b and c < d and a < d and c < b


def lod_tier(dx: int, dy: int, dz: int, near: int, mid: int) -> int:
    if max(abs(dx), abs(dy), abs(dz)) > 10**9 or not 0 <= near <= mid <= 10**9:
        raise ValueError("out of supported range")
    d2 = dx * dx + dy * dy + dz * dz
    return 0 if d2 <= near * near else 1 if d2 <= mid * mid else 2


class GeometryOracle(unittest.TestCase):
    def test_chunk_exhaustive(self):
        checks = 0
        for size in range(1, 65):
            for x in range(-1024, 1025):
                actual = trunc_free_chunk_index(x, size)
                oracle, local = divmod(x, size)
                self.assertEqual(actual, oracle)
                self.assertEqual(x - actual * size, local)
                checks += 1
        self.assertEqual(checks, 131136)

    def test_interval_oracle(self):
        for a in range(-4, 5):
            for b in range(-4, 5):
                for c in range(-4, 5):
                    for d in range(-4, 5):
                        self.assertEqual(interval_overlap(a, b, c, d),
                                         bool(set(range(a, b)) & set(range(c, d))))

    def test_lod_fixtures(self):
        from math import isqrt
        # Compare squared-distance logic to an exact integer distance ceiling.
        for x in range(-5, 6):
            for y in range(-5, 6):
                for z in range(-5, 6):
                    d2 = x*x + y*y + z*z
                    ceiling = isqrt(d2) + (isqrt(d2) ** 2 != d2)
                    for near, mid in ((0, 0), (2, 4), (3, 6), (5, 5)):
                        expected = 0 if ceiling <= near else 1 if ceiling <= mid else 2
                        self.assertEqual(lod_tier(x,y,z,near,mid), expected)
        self.assertEqual(lod_tier(10**9,-10**9,10**9,1,10**9),2)


class InstallerGuards(unittest.TestCase):
    def test_archive_members(self):
        for name in ("/etc/foo", "../escape", "a/../../b", "C:/foo", "a\\b"):
            self.assertFalse(preflight.approved_member(tarfile.TarInfo(name)), name)
        for typeflag in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.CHRTYPE, tarfile.FIFOTYPE):
            entry = tarfile.TarInfo("bad")
            entry.type = typeflag
            self.assertFalse(preflight.approved_member(entry), typeflag)
        self.assertTrue(preflight.approved_member(tarfile.TarInfo("std-store/sysroot.k2")))

    def test_setuid_rejected(self):
        entry = tarfile.TarInfo("compiler")
        entry.mode = 0o4755
        self.assertFalse(preflight.approved_member(entry))

    def test_version_pin(self):
        self.assertTrue(preflight.version_ok("blood 0.0.28 (#deadbeef)"))
        self.assertFalse(preflight.version_ok("blood 0.0.280"))
        self.assertFalse(preflight.version_ok("blood 0.0.29"))
        self.assertFalse(preflight.version_ok("fake blood 0.0.28"))

    def test_asset_hashes(self):
        for _, sha in preflight.ASSETS.values():
            self.assertEqual(len(sha),64)
            int(sha,16)


if __name__ == "__main__":
    unittest.main(verbosity=2)
