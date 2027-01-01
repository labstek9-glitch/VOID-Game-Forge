import math
import random
import unittest
from decimal import Decimal, localcontext
from tools.animation_track import Key, Track


def independent(keys, query):
    # Linear-scan segment selection and high-precision arithmetic, independent
    # of the implementation's bisection, expm1 and weighted float expression.
    d = Decimal
    with localcontext() as ctx:
        ctx.prec = 70
        if query <= keys[0].time:
            return keys[0].value
        for left, right in zip(keys, keys[1:]):
            if query == right.time:
                return right.value
            if query < right.time:
                a, b = d(left.value), d(right.value)
                u = (d(query) - d(left.time)) / (d(right.time) - d(left.time))
                if right.mode == "hold":
                    return left.value
                if right.mode == "smooth":
                    u = 3*u**2 - 2*u**3
                elif right.mode == "settle":
                    u = (1 - (-4*u).exp()) / (1 - d(-4).exp())
                return float(a + (b-a)*u)
        return keys[-1].value


class AnimationTrackTests(unittest.TestCase):
    def test_empty_duplicate_reverse(self):
        for keys in ([], [Key(1,0), Key(1,2)], [Key(2,0), Key(1,2)]):
            with self.assertRaises(ValueError):
                Track(keys)

    def test_invalid(self):
        for x in (float("inf"), float("nan"), -1e13, 1e13, True, "1"):
            for keys in ([Key(x, 0)], [Key(0, x)]):
                with self.assertRaises(ValueError):
                    Track(keys)
            with self.assertRaises(ValueError):
                Track([Key(0,0)]).sample(x)
        with self.assertRaises(ValueError):
            Track([Key(0,0,"unknown")])

    def test_single_and_clamp(self):
        self.assertEqual([Track([Key(3,8)]).sample(x) for x in (-1,3,10)], [8]*3)

    def test_exact_knots_and_hold(self):
        for mode in ("linear", "hold", "smooth", "settle"):
            track = Track([Key(0,0), Key(4,10,mode), Key(8,-2,mode)])
            self.assertEqual([track.sample(x) for x in (-10,0,4,8,10)], [0,0,10,-2,-2])
        self.assertEqual(Track([Key(0,0), Key(4,10,"hold")]).sample(math.nextafter(4, 0)),0)

    def test_duration_normalization_and_monotonicity(self):
        for mode in ("linear", "smooth", "settle"):
            short = Track([Key(0,-3), Key(1,2,mode)])
            long = Track([Key(0,-3), Key(128,2,mode)])
            values = [short.sample(i/128) for i in range(129)]
            self.assertEqual(values, sorted(values))
            self.assertEqual(values, [long.sample(i) for i in range(129)])
            self.assertEqual((values[0],values[-1]),(-3,2))

    def test_differential_and_scrambled_seek(self):
        rng = random.Random(10663)
        for _ in range(160):
            keys = [Key(i*2 + rng.random(), rng.uniform(-10000,10000),
                        rng.choice(("linear","hold","smooth","settle"))) for i in range(15)]
            queries = [rng.uniform(-2,32) for _ in range(60)] + [k.time for k in keys]
            track = Track(keys)
            forward = [track.sample(q) for q in queries]
            for q, actual in zip(queries, forward):
                expected = independent(keys,q)
                self.assertAlmostEqual(actual, expected, delta=1e-10)
            self.assertEqual(forward[::-1], [track.sample(q) for q in reversed(queries)])

    def test_extreme_and_adjacent_values(self):
        for mode in ("linear", "smooth", "settle", "hold"):
            track = Track([Key(-1e12, -1e12), Key(1e12, 1e12, mode)])
            for q in (-1e12, -1, 0, 1, 1e12):
                self.assertAlmostEqual(track.sample(q), independent(
                    [Key(-1e12, -1e12), Key(1e12, 1e12, mode)], q), delta=.001)
            adjacent = math.nextafter(1.,2.)
            tiny = Track([Key(1.,3),Key(adjacent,4,mode)])
            self.assertEqual((tiny.sample(1.),tiny.sample(adjacent)),(3,4))
        with self.assertRaises(ValueError):
            Track([Key(0, 1, [])])

    def test_original_input_independent(self):
        keys = [Key(0,1),Key(1,2)]
        track = Track(keys)
        keys.clear()
        self.assertEqual(track.sample(.5),1.5)


if __name__ == "__main__":
    unittest.main()
