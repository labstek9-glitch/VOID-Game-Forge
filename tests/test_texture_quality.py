import math
import unittest
import tempfile
from pathlib import Path

from tools.texture_quality import inspect_file, inspect_pixels


class TextureQualityTests(unittest.TestCase):
    def test_constant(self):
        out = inspect_pixels(bytes([80] * 16), 4, 4, "L")
        for axis in ("horizontal", "vertical"):
            self.assertEqual(out[axis]["wrap_rms"], 0)
            self.assertEqual(out[axis]["interior_rms"], 0)
            self.assertIsNone(out[axis]["wrap_to_interior_rms"])

    def test_horizontal_ramp(self):
        out = inspect_pixels(bytes([0, 20, 40, 60] * 3), 4, 3, "L")
        self.assertEqual(out["horizontal"]["wrap_rms"], 60)
        self.assertEqual(out["horizontal"]["interior_rms"], 20)
        self.assertEqual(out["horizontal"]["wrap_to_interior_rms"], 3)
        self.assertEqual(out["vertical"]["wrap_rms"], 0)
        self.assertEqual(out["horizontal"]["interior_pairs"], 9)
        self.assertEqual(out["vertical"]["interior_pairs"], 8)

    def test_periodic_nonidentical_borders(self):
        out = inspect_pixels(bytes([0, 10, 0, 10] * 2), 4, 2, "L")
        self.assertEqual(out["horizontal"]["wrap_to_interior_rms"], 1)

    def test_rgb_channels(self):
        out = inspect_pixels(bytes([0, 100, 50, 255, 100, 50] * 2), 2, 2, "RGB")
        self.assertEqual(out["horizontal"]["channels"]["R"]["wrap_max"], 255)
        self.assertEqual(out["horizontal"]["channels"]["G"]["wrap_max"], 0)
        self.assertAlmostEqual(out["horizontal"]["wrap_rms"], 255 / math.sqrt(3))

    def test_alpha_separate(self):
        out = inspect_pixels(bytes([10, 255, 10, 0] * 2), 2, 2, "LA")
        self.assertEqual(out["horizontal"]["channels"]["A"]["wrap_max"], 255)
        self.assertEqual(out["horizontal"]["channels"]["L"]["wrap_max"], 0)

    def test_validation(self):
        for args in [(b"", 0, 2, "L"), (b"", 2, 2, "RGB"),
                     (b"", 2, 2, "P"), (b"", 100000, 100000, "L"),
                     (b"", 2.0, 4, "L"), (bytearray(4), 2, 2, "L")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                inspect_pixels(*args)

    def test_png_roundtrip_optional(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.png"
            raw = bytes([0, 50, 100, 255] * 4)
            Image.frombytes("RGBA", (2, 2), raw).save(path)
            self.assertEqual(inspect_file(path), inspect_pixels(raw, 2, 2, "RGBA"))
            Image.new("I;16", (2, 2)).save(path)
            with self.assertRaises(ValueError):
                inspect_file(path)
            Image.new("P", (2, 2)).save(path)
            with self.assertRaises(ValueError):
                inspect_file(path)
            Image.new("RGB", (2, 2)).save(path, transparency=(0, 0, 0))
            with self.assertRaises(ValueError):
                inspect_file(path)


if __name__ == "__main__":
    unittest.main()
