"""Independent layout-audit checks; fixtures are authored, not generated scenes."""
import copy
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import scene_audit as audit


def aabb(lo, hi):
    return {"min": list(lo), "max": list(hi)}


def fixture():
    return {
        "schema_version": 1, "units": "m", "up_axis": "Y",
        "room": {"aabb": aabb((-5, 0, -5), (5, 4, 5))},
        "objects": [
            {"id": "a", "aabb": aabb((-3, 0, -3), (-1, 1, -1)), "floor_contact": True},
            {"id": "b", "aabb": aabb((-1, 0, -3), (1, 1, -1)), "floor_contact": True},
        ],
        "clearances": [{"id": "door", "aabb": aabb((-1, 0, 3), (1, 2, 5))}]
    }


class AuditTests(unittest.TestCase):
    def test_bounded_input(self):
        for field, count in (("objects",513),("clearances",129),("allow_overlaps",8193)):
            d=fixture(); d[field]=[None]*count
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,"limit"):
                audit.audit(d)
        d=fixture(); d["objects"][0]["aabb"]["max"][0]=1e20
        with self.assertRaises(ValueError): audit.audit(d)
    def test_hand_authored_example(self):
        doc = json.loads((ROOT / "examples/room-layout.json").read_text())
        report = audit.audit(doc)
        self.assertTrue(report["passed"])
        self.assertEqual(report["pairs_checked"], 9)
        self.assertEqual(report["floor_checks"], 4)
        self.assertEqual(report["clearance_checks"], 5)
        self.assertEqual(report["intentional_overlap_pairs"], [["rug", "sofa"]])

    def test_contact_and_tolerance(self):
        doc = fixture()
        self.assertTrue(audit.audit(doc)["passed"])
        # exact tolerance using binary-exact 0.125 m
        doc["tolerances"] = {"overlap_m": 0.125}
        doc["objects"][1]["aabb"]["min"][0] = -1.125
        self.assertTrue(audit.audit(doc)["passed"])
        doc["objects"][1]["aabb"]["min"][0] = -1.126
        report = audit.audit(doc)
        self.assertFalse(report["passed"])
        self.assertEqual(report["findings"][0]["kind"], "object_overlap")

    def test_intentional_overlap_explicit_pair(self):
        doc = fixture()
        doc["objects"][1]["aabb"]["min"][0] = -1.25
        doc["allow_overlaps"] = [["b", "a"]]
        report = audit.audit(doc)
        self.assertTrue(report["passed"])
        self.assertEqual(report["pairs_checked"], 0)
        self.assertEqual(report["intentional_overlap_pairs"], [["a", "b"]])

    def test_floor_and_bounds(self):
        doc = fixture()
        doc["objects"][0]["aabb"]["min"][1] = 0.25
        doc["objects"][1]["aabb"]["min"][1] = -0.25
        doc["objects"][1]["aabb"]["max"][0] = 5.5
        report = audit.audit(doc)
        self.assertFalse(report["passed"])
        self.assertEqual({f["kind"] for f in report["findings"]},
                         {"floor_gap", "floor_penetration", "outside_room"})
        outside = next(f for f in report["findings"] if f["kind"] == "outside_room")
        self.assertEqual(outside["faces"], ["x_max", "y_min"])

    def test_floor_contact_opt_in(self):
        doc = fixture()
        doc["objects"][1]["aabb"]["min"][1] = 0.25
        doc["objects"][1]["floor_contact"] = False
        self.assertTrue(audit.audit(doc)["passed"])
        self.assertEqual(audit.audit(doc)["floor_checks"], 1)

    def test_doorway_clearance(self):
        doc = fixture()
        doc["objects"][0]["aabb"] = aabb((-0.25, 0, 3.25), (0.25, 1, 3.75))
        report = audit.audit(doc)
        self.assertEqual(report["findings"], [
            {"kind": "clearance_obstructed", "clearance": "door", "object": "a",
             "intersection_xyz_m": [0.5, 1.0, 0.5]}])
        doc["clearances"][0]["ignore_objects"] = ["a"]
        report = audit.audit(doc)
        self.assertTrue(report["passed"])
        self.assertEqual(report["clearance_checks"], 1)
        self.assertEqual(report["ignored_clearance_tests"], [{"clearance": "door", "object": "a"}])

    def test_clearance_contact_vs_overlap(self):
        doc = fixture()
        doc["objects"][0]["aabb"] = aabb((-2, 0, 3.25), (-1, 1, 3.75))
        self.assertTrue(audit.audit(doc)["passed"])  # touching the clearance zone boundary
        doc["objects"][0]["aabb"]["max"][0] = -0.99
        self.assertFalse(audit.audit(doc)["passed"])

    def test_random_integer_boxes_against_voxel_overlap_reference(self):
        # At exact integer coordinates an overlap of interiors is equivalent
        # to shared unit-grid cells. This reference does not use min/max depths.
        rng = random.Random(156)
        for _ in range(300):
            def generate():
                lo = tuple(rng.randrange(-4, 5) for _ in range(3))
                hi = tuple(k + rng.randrange(1, 4) for k in lo)
                return audit.Box(lo, hi)
            def cells(box):
                return {(x, y, z) for x in range(box.lo[0], box.hi[0])
                        for y in range(box.lo[1], box.hi[1])
                        for z in range(box.lo[2], box.hi[2])}
            a, b = generate(), generate()
            self.assertEqual(audit.penetration(a, b, 0.0) is not None,
                             bool(cells(a) & cells(b)))

    def test_invalid_documents(self):
        mutators = [
            lambda d: d.update(schema_version=True),
            lambda d: d.update(units="cm"),
            lambda d: d.update(up_axis="Z"),
            lambda d: d.update(unknown=123),
            lambda d: d.update(objects="not-list"),
            lambda d: d["objects"].append(copy.deepcopy(d["objects"][0])),
            lambda d: d["objects"][0]["aabb"]["min"].__setitem__(0, math.nan),
            lambda d: d["objects"][0]["aabb"]["min"].__setitem__(0, math.inf),
            lambda d: d["objects"][0]["aabb"]["min"].__setitem__(0, True),
            lambda d: d["objects"][0]["aabb"]["min"].__setitem__(0, 1000),
            lambda d: d["objects"][0].update(floor_contact="no"),
            lambda d: d["objects"][0]["aabb"]["max"].__setitem__(1, 0),
            lambda d: d["room"].update(floor_y=9),
            lambda d: d.update(allow_overlaps=[["a", "a"]]),
            lambda d: d.update(allow_overlaps=[["a", "nonexistent"]]),
            lambda d: d.update(allow_overlaps=[["a", "b"], ["b", "a"]]),
            lambda d: d.update(tolerances={"floor_m": -1}),
            lambda d: d.update(tolerances={"nonsense": 1}),
            lambda d: d["clearances"][0].update(ignore_objects=["missing"]),
            lambda d: d["clearances"].append(copy.deepcopy(d["clearances"][0]))
        ]
        for i, mutate in enumerate(mutators):
            with self.subTest(case=i):
                doc = fixture()
                mutate(doc)
                with self.assertRaises(ValueError):
                    audit.audit(doc)

    def test_input_not_mutated(self):
        d = fixture()
        saved = copy.deepcopy(d)
        audit.audit(d)
        self.assertEqual(d, saved)

    def test_cli_exit_semantics(self):
        script = ROOT / "tools/scene_audit.py"
        with tempfile.TemporaryDirectory() as td:
            scene = Path(td) / "scene.json"
            d = fixture()
            for expected in (0, 1, 2):
                if expected == 1:
                    d["objects"][1]["aabb"]["min"][0] = -1.25
                if expected == 2:
                    d["units"] = "cm"
                scene.write_text(json.dumps(d))
                p = subprocess.run([sys.executable, str(script), str(scene)],
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, expected)
                if expected in (0, 1):
                    self.assertEqual(json.loads(p.stdout)["passed"], expected == 0)
            scene.write_text('{"schema_version":1,"schema_version":2}')
            p = subprocess.run([sys.executable, str(script), str(scene)],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            self.assertIn("duplicate JSON key", p.stderr)


if __name__ == "__main__":
    unittest.main()
