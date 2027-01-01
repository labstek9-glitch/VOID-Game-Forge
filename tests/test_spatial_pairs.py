"""Regression tests for broad-phase candidate enumeration."""
import math
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import spatial_pairs as broad


class BroadPhaseTests(unittest.TestCase):
    def assert_exact(self, boxes, tolerance=0.0):
        candidate = list(broad.sweep_pairs(boxes, tolerance))
        self.assertEqual(len(candidate), len(set(candidate)))
        self.assertTrue(all(a < b for a, b in candidate))
        self.assertEqual(sorted(candidate), sorted(broad.brute_pairs(boxes, tolerance)))

    def test_empty(self):
        self.assert_exact([])
        self.assert_exact([(0, 0, 0, 1, 1, 1)])

    def test_contacts(self):
        boxes = [(0, 0, 0, 1, 1, 1), (1, 0, 0, 2, 1, 1),
                 (0.875, 0, 0, 2, 1, 1), (0, 1, 0, 1, 2, 1)]
        self.assert_exact(boxes)
        self.assertEqual(sorted(broad.sweep_pairs(boxes)), [(0, 2), (1, 2)])
        self.assert_exact(boxes, 0.125)
        self.assertEqual(sorted(broad.sweep_pairs(boxes, 0.125)), [(1, 2)])
        self.assert_exact(boxes, 1)

    def test_sparse_and_dense(self):
        for dense in (False, True):
            boxes = broad.synthetic_boxes(96, 17, dense)
            self.assert_exact(boxes, 0.01)

    def test_adversarial_awkward_intervals(self):
        self.assert_exact([(-100, -1, -1, 100, 1, 1), (-3, -4, -2, -1, 5, 2),
                           (-1, -2, -2, 2, 4, 2), (-1, -1, -1, -.8, 1, 1),
                           (-1, -1, -1, 10, 1, 1)], 0.2)
        self.assert_exact([(-1000, -1000, -1000, 1000, 1000, 1000)] * 20)

    def test_independent_random_voxel_pairs(self):
        rng = random.Random(901)
        for _ in range(100):
            boxes = []
            coords = []
            for _ in range(rng.randint(0, 24)):
                a, b, c = (rng.randrange(-8, 9) for _ in range(3))
                x, y, z = (rng.randrange(1, 4) for _ in range(3))
                boxes.append((a, b, c, a+x, b+y, c+z))
                coords.append({(i, j, k) for i in range(a, a+x)
                               for j in range(b, b+y) for k in range(c, c+z)})
            expected = [(i, j) for i in range(len(coords))
                        for j in range(i+1, len(coords)) if coords[i] & coords[j]]
            self.assertEqual(sorted(broad.sweep_pairs(boxes)), expected)
            self.assert_exact(boxes, rng.choice((0, 0.1, 0.5, 1.0, 4.0)))

    def test_random_float_differential(self):
        rng = random.Random(3)
        for _ in range(70):
            boxes = []
            for _ in range(32):
                a, b, c = (rng.uniform(-10, 10) for _ in range(3))
                x, y, z = (rng.uniform(.001, 5.0) for _ in range(3))
                boxes.append((a, b, c, a+x, b+y, c+z))
            self.assert_exact(boxes, rng.uniform(0, 1))

    def test_invalid(self):
        for malformed in ([(0, 0)], [(0, 0, 0, 0, 1, 1)],
                          [(False, 0, 0, 1, 1, 1)], [(0, 0, 0, math.inf, 1, 1)],
                          [(0, 0, 0, math.nan, 1, 1)], [(-1e308, 0, 0, 1e308, 1, 1)]):
            with self.assertRaises(ValueError):
                list(broad.sweep_pairs(malformed))
        for value in (-1, math.nan, math.inf, True):
            with self.assertRaises(ValueError):
                list(broad.sweep_pairs([], value))

    def test_benchmark_exact(self):
        evidence = broad.benchmark(16, repeats=2)
        self.assertTrue(evidence["exact_equal_each_trial"])
        self.assertEqual(len(evidence["raw_seconds"]["sweep"]), 2)


if __name__ == "__main__":
    unittest.main()
