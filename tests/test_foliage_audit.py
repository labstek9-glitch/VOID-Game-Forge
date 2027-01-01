"""Independent tests for first-pass authored detail metadata metrics."""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import foliage_audit as qa


def row(id_, start, end, radius, kind="needle"):
    return {"id": id_, "kind": kind, "start": list(start), "end": list(end),
            "radius_m": radius}


def doc(features=None, triangles=100):
    return {"schema_version": 1, "units": "m", "triangles": triangles,
            "features": features if features is not None else [
                row("n1", (0, 0, 0), (0.3, 0, 0), 0.01),
                row("n2", (0, 0, 0), (0, 0.1, 0), 0.02),
                row("branch", (0, 0, 0), (0, 0, 1), 0.04, "branch")]}


class DetailTests(unittest.TestCase):
    def test_distribution_and_bounds(self):
        asset = qa.parse(doc())
        m = qa.metrics(asset)
        self.assertEqual(m["feature_count"], 3)
        self.assertEqual(m["reported_triangle_count"], 100)
        self.assertEqual(m["by_kind"]["needle"]["length_m"],
                         {"min": 0.1, "median": 0.2, "p90": 0.3, "p99": 0.3, "max": 0.3})
        self.assertEqual(m["by_kind"]["branch"]["length_m"]["median"], 1)
        self.assertEqual(m["proxy_bounds_m"]["min"], [-0.04]*3)
        self.assertAlmostEqual(m["proxy_bounds_m"]["max"][0], .31)
        self.assertAlmostEqual(m["proxy_bounds_m"]["max"][1], .12)
        self.assertAlmostEqual(m["proxy_bounds_m"]["max"][2], 1.04)
        self.assertAlmostEqual(m["features_per_asset_proxy_bounds_m3"],
                               3 / (.35*.16*1.08))

    def test_circle_analytic_area(self):
        asset = qa.parse(doc([row("s", (0, 0, 0), (0, 0, 0), 0.5, "detail")]))
        p = qa.projection(asset, "Z", (-1, -1, 1, 1), 128)
        self.assertAlmostEqual(p["coverage_fraction"], math.pi*0.25/4, delta=.002)
        self.assertEqual(p["max_proxy_layers"], 1)
        self.assertEqual(p["clipped_features"], 0)

    def test_coverage_union_duplicate_and_clip(self):
        first = row("a", (0, 0, 0), (1, 0, 0), .2)
        second = row("b", (0, 0, 0), (1, 0, 0), .2)
        a = qa.parse(doc([first]))
        b = qa.parse(doc([first, second]))
        frame = (-1, -1, 2, 1)
        p, q = qa.projection(a, "Z", frame), qa.projection(b, "Z", frame)
        self.assertEqual(p["covered_samples"], q["covered_samples"])
        self.assertEqual(q["multi_layer_fraction_of_covered"], 1)
        self.assertEqual(q["max_proxy_layers"], 2)
        p = qa.projection(a, "Z", (0, -.1, .1, .1))
        self.assertEqual(p["clipped_feature_ids"], ["a"])
        self.assertEqual(p["coverage_fraction"], 1)
        p = qa.projection(a, "Z", (5, 5, 6, 6))
        self.assertEqual(p["coverage_fraction"], 0)
        self.assertEqual(p["clipped_features"], 1)

    def test_axes_and_reference_frame(self):
        asset = qa.parse(doc([row("a", (0, 0, 0), (0, 0, 2), .1)]))
        self.assertEqual(qa.frame_for(asset, "Z"), (-.1, -.1, .1, .1))
        self.assertEqual(qa.frame_for(asset, "Y"), (-.1, -.1, .1, 2.1))
        self.assertEqual(qa.frame_for(asset, "X"), (-.1, -.1, 2.1, .1))
        moved = qa.parse(doc([row("a", (0, 0, 2), (0, 0, 4), .1)]))
        out = qa.audit(moved, asset, axis="X", require_contained=True)
        self.assertEqual(out["current_projection"]["frame_uv_m"], out["reference_projection"]["frame_uv_m"])
        self.assertFalse(out["guards_passed"])
        self.assertEqual(out["guard_failures"][0]["guard"], "projection_containment")

    def test_guard_failures_and_opt_in(self):
        ref = qa.parse(doc([row("a", (0, 0, 0), (1, 0, 0), .2)]))
        candidate = qa.parse(doc([row("a", (0, 0, 0), (.1, 0, 0), .02)], 101))
        # Unspecified quality thresholds do not mandate a particular style or detail level.
        self.assertTrue(qa.audit(candidate, ref)["guards_passed"])
        out = qa.audit(candidate, ref, max_triangles=100, min_coverage=.4,
                       max_coverage_delta=.05, max_extent_delta=.1)
        self.assertEqual({x["guard"] for x in out["guard_failures"]},
                         {"triangle_budget", "minimum_proxy_coverage", "coverage_delta", "extent_delta"})
        self.assertTrue(qa.audit(ref, ref, max_triangles=100, max_coverage_delta=0,
                                max_extent_delta=0)["guards_passed"])
        missing = qa.parse(doc(triangles=None))
        self.assertFalse(qa.audit(missing, max_triangles=100)["guards_passed"])
        with self.assertRaises(ValueError):
            qa.audit(ref, max_coverage_delta=.5)

    def test_independent_full_raster_reference(self):
        # Full-frame independent oracle checks every sample; nearest point
        # uses endpoints or perpendicular line distance, not candidate clamp.
        rng = random.Random(1601)
        for _ in range(12):
            rows = [row(str(i), (rng.uniform(-1, 1), rng.uniform(-1, 1), 0),
                        (rng.uniform(-1, 1), rng.uniform(-1, 1), 0), rng.uniform(.01, .5))
                    for i in range(8)]
            size = 24
            expected = []
            for iy in range(size):
                for ix in range(size):
                    px, py = -1+(ix+.5)*2/size, -1+(iy+.5)*2/size
                    count = 0
                    for r in rows:
                        ax, ay, _ = r["start"]
                        bx, by, _ = r["end"]
                        vx, vy = bx-ax, by-ay
                        dot = (px-ax)*vx + (py-ay)*vy
                        if dot <= 0:
                            distance = math.hypot(px-ax, py-ay)
                        elif dot >= vx*vx+vy*vy:
                            distance = math.hypot(px-bx, py-by)
                        else:
                            distance = abs(vx*(py-ay)-vy*(px-ax))/math.hypot(vx, vy)
                        count += distance <= r["radius_m"]
                    expected.append(count)
            result = qa.projection(qa.parse(doc(rows)), "Z", (-1,-1,1,1), size)
            self.assertEqual(result["covered_samples"], sum(x > 0 for x in expected))
            self.assertEqual(result["multi_layer_samples"], sum(x > 1 for x in expected))
            self.assertEqual(result["max_proxy_layers"], max(expected))

    def test_invalid(self):
        variants = [
            lambda d: d.update(schema_version=True),
            lambda d: d.update(units="cm"),
            lambda d: d.update(triangles=True),
            lambda d: d.update(triangles=-1),
            lambda d: d.update(features=[]),
            lambda d: d["features"].append(copy.deepcopy(d["features"][0])),
            lambda d: d["features"][0].update(radius_m=0),
            lambda d: d["features"][0].update(radius_m=math.inf),
            lambda d: d["features"][0].update(radius_m=True),
            lambda d: d["features"][0].update(start=[0,0,math.nan]),
            lambda d: d["features"][0].update(start=[0,0,1e20]),
            lambda d: d["features"][0].update(start=[0,0]),
            lambda d: d["features"][0].update(extra="unexpected")
        ]
        for i, change in enumerate(variants):
            d=doc()
            change(d)
            with self.subTest(case=i):
                with self.assertRaises(ValueError):
                    qa.parse(d)
        asset = qa.parse(doc())
        for kwargs in ({"resolution":7}, {"resolution":257}, {"axis":"Q"},
                       {"frame":[0,0,0,1]}, {"frame":[0,0,1,math.nan]}):
            with self.assertRaises(ValueError):
                qa.projection(asset, **kwargs)

    def test_work_budget(self):
        asset = qa.parse(doc([row("a", (0,0,0), (0,0,0), 1)]))
        with patch.object(qa, "MAX_SAMPLE_CHECKS", 10):
            with self.assertRaisesRegex(ValueError, "work budget"):
                qa.projection(asset)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/"fixture.json"
            path.write_text(json.dumps(doc()))
            command = [sys.executable, str(ROOT/"tools/foliage_audit.py"), str(path)]
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(subprocess.run(command+["--max-triangles","10"], capture_output=True).returncode, 1)
            path.write_text('{"units":"m","units":"m"}')
            proc = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("duplicate JSON key", proc.stderr)


if __name__ == "__main__":
    unittest.main()
