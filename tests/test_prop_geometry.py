import collections
import math
import unittest
from tools.prop_geometry import lathe

class GeometryTests(unittest.TestCase):
    def test_capped_cylinder_exact_polygon_oracle(self):
        n,r,h=32,2.,3.
        mesh=lathe([(0.,0.),(r,0.),(r,h),(0.,h)],n)
        self.assertEqual(len(mesh.vertices),2*n+2)
        self.assertEqual(len(mesh.triangles),4*n)
        self.assertEqual(mesh.bounds(),((-r,-r,0.),(r,r,h)))
        vol=0.; area=0.; edges=collections.Counter()
        for a,b,c in mesh.triangles:
            for x,y in ((a,b),(b,c),(c,a)): edges[tuple(sorted((x,y)))]+=1
            v,w,u=[mesh.vertices[i] for i in (a,b,c)]
            cross=lambda x,y:(x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0])
            t=cross(w,u)
            vol+=sum(x*y for x,y in zip(v,t))/6
            area+=math.hypot(*cross(tuple(x-y for x,y in zip(w,v)),tuple(x-y for x,y in zip(u,v))))/2
        self.assertTrue(all(c==2 for c in edges.values()))
        polygon_area=n*r*r*math.sin(math.tau/n)/2
        self.assertAlmostEqual(vol,polygon_area*h,places=10)
        self.assertAlmostEqual(area,2*polygon_area+2*n*r*math.sin(math.pi/n)*h,places=10)
    def test_closed_hollow_profile(self):
        n=16; mesh=lathe([(1.,0.),(2.,0.),(2.,1.),(1.,1.),(1.,0.)],n)
        self.assertEqual(len(mesh.vertices),4*n)
        self.assertEqual(len(mesh.triangles),8*n)
        edges=collections.Counter(tuple(sorted((x,y))) for a,b,c in mesh.triangles for x,y in ((a,b),(b,c),(c,a)))
        self.assertTrue(all(v==2 for v in edges.values()))
        self.assertEqual(len(mesh.vertices)-len(edges)+len(mesh.triangles),0)
    def test_uv_edges_and_determinism(self):
        m=lathe([(1.,0.),(1.,1.)],20)
        self.assertEqual(m,lathe([(1.,0.),(1.,1.)],20))
        self.assertEqual(len(m.uv),len(m.triangles))
        self.assertTrue(all(0<=x<=1 for tri in m.uv for pt in tri for x in pt))
        self.assertTrue(any(u==1. for tri in m.uv for u,_ in tri))
        self.assertTrue(any(u==0. for tri in m.uv for u,_ in tri))
        self.assertTrue(all(max(u for u,_ in tri)-min(u for u,_ in tri)<=.05000000001 for tri in m.uv))
        lines=m.obj().splitlines()
        self.assertEqual(sum(x.startswith("vt ") for x in lines),len(m.triangles)*3)
        self.assertEqual(sum(x.startswith("f ") for x in lines),len(m.triangles))
    def test_open_profile(self):
        m=lathe([(1.,0.),(1.,1.)],16)
        self.assertEqual(len(m.triangles),32)
        self.assertEqual(len(m.vertices),32)
    def test_invalid(self):
        for points in [[(float("nan"),0),(1,1)],[(0,0),(0,1)],[(1,0),(0,1),(1,2)],[(1,0),(1,0)],[(1,0),(2,1),(1,0)],[(True,0),(1,1)],[(1e-10,0),(1,1)]]:
            with self.subTest(points=points),self.assertRaises(ValueError): lathe(points)
        for n in [True,2,513,8.0]:
            with self.assertRaises(ValueError): lathe([(1,0),(1,1)],n)
if __name__=="__main__": unittest.main()
