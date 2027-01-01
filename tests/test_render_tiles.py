import copy, random, unittest
from tools.render_tiles import plan,validate
class TileTests(unittest.TestCase):
    def test_actual_4k(self):
        p=plan(3840,2160,960,540,116)
        self.assertEqual(p["tile_count"],16)
        self.assertEqual(p["total_pixel_samples"],962150400)
        self.assertTrue(validate(p))
    def test_random_small_exact_pixels(self):
        r=random.Random(3)
        for _ in range(150):
            w,h=r.randint(1,27),r.randint(1,30)
            p=plan(w,h,r.randint(1,35),r.randint(1,35),r.randint(1,5))
            seen=set()
            for t in p["tiles"]:
                for y in range(t["y"],t["y"]+t["height"]):
                    for x in range(t["x"],t["x"]+t["width"]):
                        self.assertNotIn((x,y),seen); seen.add((x,y))
            self.assertEqual(seen,{(x,y) for x in range(w) for y in range(h)})
            self.assertEqual(sum(t["pixel_samples"] for t in p["tiles"]),p["total_pixel_samples"])
            self.assertTrue(validate(p))
    def test_invalid(self):
        for args in ((0,2,1,1,1),(True,2,1,1,1),(2,2,0,1,1),(2,2,1,1,0),(16384,16384,1,1,1)):
            with self.assertRaises(ValueError): plan(*args)
    def test_tampering(self):
        p=plan(9,7,4,3,2)
        for key,value in (("x",2),("width",5),("id",True),("pixel_samples",0)):
            bad=copy.deepcopy(p); bad["tiles"][0][key]=value
            with self.assertRaises(ValueError): validate(bad)
        p["tiles"].pop()
        with self.assertRaises(ValueError): validate(p)
if __name__=="__main__": unittest.main()
