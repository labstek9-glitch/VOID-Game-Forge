import collections
import math
import unittest
from tools.path_sweep import sweep, sub, cross, dot


class SweepTests(unittest.TestCase):
    def test_cylinder(self):
        n=12
        mesh=sweep([(0,0,0),(0,0,2)],[1,1],n)
        self.assertEqual(len(mesh.vertices),2*n)
        self.assertEqual(len(mesh.triangles),4*n-4)
        for v in mesh.vertices:
            self.assertAlmostEqual(math.hypot(v[0],v[1]),1)
        volume=sum(dot(mesh.vertices[a],cross(mesh.vertices[b],mesh.vertices[c]))/6
                   for a,b,c in mesh.triangles)
        self.assertAlmostEqual(volume,n*math.sin(math.tau/n))
        self.check_edges(mesh)

    def check_edges(self, mesh):
        edges=collections.Counter()
        directed=collections.Counter()
        for a,b,c in mesh.triangles:
            self.assertGreater(math.hypot(*cross(sub(mesh.vertices[b],mesh.vertices[a]),
                                                  sub(mesh.vertices[c],mesh.vertices[a]))),1e-9)
            for x,y in [(a,b),(b,c),(c,a)]:
                edges[tuple(sorted((x,y)))]+=1
                directed[x,y]+=1
        self.assertTrue(all(v==2 for v in edges.values()))
        self.assertTrue(all(directed[y,x]==v==1 for (x,y),v in directed.items()))

    def test_curved_taper(self):
        points=[(0,0,0),(0,0,2),(2,0,4),(4,1,4)]
        radii=[0.2,0.15,0.12,0.1]
        n=8
        mesh=sweep(points,radii,n)
        self.assertEqual(mesh,sweep(points,radii,n))
        for i,(p,r) in enumerate(zip(points,radii)):
            for v in mesh.vertices[i*n:(i+1)*n]:
                self.assertAlmostEqual(math.dist(v,p),r)
        self.check_edges(mesh)

    def test_invalid(self):
        for p,r,n in [
            ([(0,0,0),(0,0,0)],[1,1],8),
            ([(0,0,0),(0,0,1),(0,0,0)],[1,1,1],8),
            ([(0,0,0),(1,0,0)],[1,0],8),
            ([(0,0,0),(float("nan"),0,0)],[1,1],8),
            ([(0,0,0),(1,0,0)],[1],8),
            ([(0,0,0),(1,0,0)],[1,1],2),
        ]:
            with self.subTest(p=p,r=r,n=n), self.assertRaises(ValueError):
                sweep(p,r,n)
