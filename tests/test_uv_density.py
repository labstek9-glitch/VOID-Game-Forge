import math
import unittest
from tools.uv_density import density

class UVDensityTests(unittest.TestCase):
    def test_isotropic_unit_triangle(self):
        d=density([(0,0,0),(1,0,0),(0,1,0)],[(0,0),(1,0),(0,1)],512,512)
        self.assertEqual(d["min_texels_per_m"],512)
        self.assertEqual(d["max_texels_per_m"],512)
        self.assertEqual(d["anisotropy"],1)
    def test_anisotropic_rectangle(self):
        d=density([(0,0,0),(2,0,0),(0,1,0)],[(0,0),(1,0),(0,1)],512,1024)
        self.assertEqual(d["min_texels_per_m"],256)
        self.assertEqual(d["max_texels_per_m"],1024)
        self.assertEqual(d["anisotropy"],4)
        self.assertEqual(d["area_equivalent_texels_per_m"],512)
    def test_nonorthogonal_basis_and_translation(self):
        d=density([(3,4,9),(3,6,9),(3,7,10)],[(0,0),(2,0),(3,1)],128,128)
        self.assertAlmostEqual(d["min_texels_per_m"],128)
        self.assertAlmostEqual(d["max_texels_per_m"],128)
    def test_mirror(self):
        d=density([(0,0,0),(1,0,0),(0,1,0)],[(0,0),(1,0),(0,-1)],128,128)
        self.assertTrue(d["mirrored"])
    def test_degenerate(self):
        with self.assertRaises(ValueError):
            density([(0,0,0),(1,0,0),(2,0,0)],[(0,0),(1,0),(0,1)],512,512)
        with self.assertRaises(ValueError):
            density([(0,0,0),(1,0,0),(0,1,0)],[(0,0),(1,0),(1,0)],512,512)
    def test_bounded_input(self):
        def infinite():
            while True: yield (0,0,0)
        uv=[(0,0),(1,0),(0,1)]
        with self.assertRaises(ValueError): density(infinite(),uv,512,512)
        with self.assertRaises(ValueError): density([(0,0,0),(10**1000,0,0),(0,1,0)],uv,512,512)
