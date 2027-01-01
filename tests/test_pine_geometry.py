import math
import unittest
from collections import Counter
from tools.pine_geometry import pine_branch


class PineGeometryTests(unittest.TestCase):
    def test_small_deterministic_geometry(self):
        a=pine_branch(seed=22,fascicles=40)
        self.assertEqual(a,pine_branch(seed=22,fascicles=40))
        self.assertNotEqual(a,pine_branch(seed=23,fascicles=40))
        self.assertEqual(a["needle_count"],80)
        self.assertEqual(a["fascicle_count"],40)
        self.assertEqual(a["shoot_count"],34)
        self.assertTrue(all(.07<d<.19 for d in a["needle_lengths_m"]))
        for part in ("wood","needle"):
            vertices=a[part+"_vertices"]
            faces=a[part+"_triangles"]
            self.assertTrue(all(math.isfinite(d) for v in vertices for d in v))
            self.assertTrue(all(len(set(f))==3 and min(f)>=0 and max(f)<len(vertices) for f in faces))
            edges=Counter(tuple(sorted((x,y))) for i,j,k in faces for x,y in [(i,j),(j,k),(k,i)])
            self.assertTrue(all(n==2 for n in edges.values()))

    def test_lod_budget(self):
        counts=[]
        for lod in ("hero","mid","far"):
            result=pine_branch(seed=4,lod=lod)
            counts.append(len(result["needle_triangles"])+len(result["wood_triangles"]))
        self.assertGreater(counts[0],counts[1])
        self.assertGreater(counts[1],counts[2])
        self.assertLess(counts[2],counts[0]/3)

    def test_invalid(self):
        for kwargs in ({"length":0},{"length":float("inf")},{"fascicles":1201},
                       {"seed":1.0},{"lod":"unknown"}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                pine_branch(**kwargs)

    def test_bare_branch(self):
        result=pine_branch(fascicles=0)
        self.assertEqual(result["needle_count"],0)
        self.assertEqual(result["needle_vertices"],[])
        self.assertGreater(len(result["wood_triangles"]),0)
