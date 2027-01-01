#!/usr/bin/env python3
"""Audit an existing scene's metre-scale, world-space AABB metadata.

This is an engine-neutral broad-phase review, not mesh collision, rendering,
physics, building-code compliance, or accessibility certification.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import itertools
import json
import math
from pathlib import Path
import sys
from typing import Any, Sequence


@dataclass(frozen=True)
class Box:
    lo: tuple[float, float, float]
    hi: tuple[float, float, float]


DEFAULTS = {"overlap_m": 0.005, "floor_m": 0.02,
            "clearance_m": 0.005, "bounds_m": 0.005}


def number(value: Any, where: str) -> float:
    """JSON numeric field, explicitly excluding bool and nonfinite values."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{where}: expected finite number")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError(f"{where}: expected finite number") from exc
    if not math.isfinite(result) or abs(result)>1e9:
        raise ValueError(f"{where}: expected finite number")
    return result


def record(value: Any, allowed: set[str], where: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{where}: expected object")
    unexpected = set(value) - allowed
    if unexpected:
        raise ValueError(f"{where}: unknown fields {sorted(unexpected)}")
    return value


def sequence(value: Any, where: str) -> list:
    if not isinstance(value, list):
        raise ValueError(f"{where}: expected array")
    return value


def identifier(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value)>128:
        raise ValueError(f"{where}: expected nonempty identifier")
    return value


def vec(value: Any, where: str) -> tuple[float, float, float]:
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError(f"{where}: expected three XYZ coordinates")
    return (number(value[0], where + ".x"), number(value[1], where + ".y"),
            number(value[2], where + ".z"))


def box(value: Any, where: str) -> Box:
    data = record(value, {"min", "max"}, where)
    lo = vec(data.get("min"), where + ".min")
    hi = vec(data.get("max"), where + ".max")
    dimensions = tuple(b - a for a, b in zip(lo, hi))
    if any(not math.isfinite(d) or d <= 0 for d in dimensions):
        raise ValueError(f"{where}: box must have finite positive extent on every axis")
    return Box(lo, hi)


def intersections(a: Box, b: Box) -> tuple[float, float, float]:
    """Signed axis intersection depths; <= 0 is separated or touching."""
    return tuple(min(a.hi[i], b.hi[i]) - max(a.lo[i], b.lo[i])
                 for i in range(3))  # type: ignore[return-value]


def penetration(a: Box, b: Box, tolerance: float) -> list[float] | None:
    depth = intersections(a, b)
    # A contact plane or thin permitted numerical overlap isn't a volume hit.
    return list(depth) if all(d > tolerance for d in depth) else None


def outside(inner: Box, outer: Box, tolerance: float) -> list[str]:
    """Return faces crossed more than the designated tolerance."""
    found: list[str] = []
    for axis, label in enumerate("xyz"):
        if outer.lo[axis] - inner.lo[axis] > tolerance:
            found.append(label + "_min")
        if inner.hi[axis] - outer.hi[axis] > tolerance:
            found.append(label + "_max")
    return found


def names(values: Any, valid: set[str], where: str) -> set[str]:
    items = [identifier(v, where) for v in sequence(values, where)]
    if len(set(items)) != len(items) or set(items) - valid:
        raise ValueError(f"{where}: repeated or unknown object identifier")
    return set(items)


def audit(document: Any) -> dict:
    """Audit one explicit scene; unknown or malformed input fails closed."""
    top_fields = {"schema_version", "units", "up_axis", "room", "objects",
                  "clearances", "allow_overlaps", "tolerances"}
    d = record(document, top_fields, "scene")
    if (type(d.get("schema_version")) is not int or d["schema_version"] != 1
            or d.get("units") != "m" or d.get("up_axis") != "Y"):
        raise ValueError("scene: schema_version 1, units 'm', and up_axis 'Y' required")
    room = record(d.get("room"), {"aabb", "floor_y"}, "room")
    room_box = box(room.get("aabb"), "room.aabb")
    floor_y = number(room.get("floor_y", room_box.lo[1]), "room.floor_y")
    if not room_box.lo[1] <= floor_y <= room_box.hi[1]:
        raise ValueError("room.floor_y: outside room")
    tolerances = DEFAULTS.copy()
    for key, value in record(d.get("tolerances", {}), set(DEFAULTS), "tolerances").items():
        tolerances[key] = number(value, "tolerances." + key)
        if tolerances[key] < 0:
            raise ValueError("tolerances must not be negative")

    items=sequence(d.get("objects"),"objects")
    if len(items)>512: raise ValueError("objects: 512-item audit limit; partition larger scenes")
    objects: dict[str, tuple[Box, bool]] = {}
    for i, item in enumerate(items):
        where = f"objects[{i}]"
        item = record(item, {"id", "aabb", "floor_contact"}, where)
        id_ = identifier(item.get("id"), where + ".id")
        if id_ in objects:
            raise ValueError(f"{where}: duplicate id {id_}")
        fc = item.get("floor_contact", False)
        if type(fc) is not bool:
            raise ValueError(f"{where}.floor_contact: expected boolean")
        objects[id_] = (box(item.get("aabb"), where + ".aabb"), fc)

    pairs=sequence(d.get("allow_overlaps",[]),"allow_overlaps")
    if len(pairs)>8192: raise ValueError("allow_overlaps: 8192-pair limit")
    allowed: set[tuple[str, str]] = set()
    for i, item in enumerate(pairs):
        pair = names(item, set(objects), f"allow_overlaps[{i}]")
        if len(pair) != 2:
            raise ValueError("allow_overlaps: each entry must contain two distinct object ids")
        key = tuple(sorted(pair))
        if key in allowed:
            raise ValueError("allow_overlaps: duplicate pair")
        allowed.add(key)  # type: ignore[arg-type]

    zones=sequence(d.get("clearances",[]),"clearances")
    if len(zones)>128: raise ValueError("clearances: 128-zone limit")
    clearances: dict[str, tuple[Box, set[str]]] = {}
    for i, item in enumerate(zones):
        where = f"clearances[{i}]"
        item = record(item, {"id", "aabb", "ignore_objects"}, where)
        id_ = identifier(item.get("id"), where + ".id")
        if id_ in clearances:
            raise ValueError(f"{where}: duplicate clearance id")
        clearances[id_] = (box(item.get("aabb"), where + ".aabb"),
                           names(item.get("ignore_objects", []), set(objects), where + ".ignore_objects"))

    findings: list[dict] = []
    skipped_pairs: list[list[str]] = []
    ignored_clearance_tests: list[dict] = []
    pairs_checked = clearance_checked = floor_checked = 0
    for id_, (bounds, contact) in sorted(objects.items()):
        crossed = outside(bounds, room_box, tolerances["bounds_m"])
        if crossed:
            findings.append({"kind": "outside_room", "object": id_, "faces": crossed})
        if contact:
            floor_checked += 1
            delta = bounds.lo[1] - floor_y
            if abs(delta) > tolerances["floor_m"]:
                findings.append({"kind": "floor_gap" if delta > 0 else "floor_penetration",
                                 "object": id_, "signed_gap_m": delta})
    for a, b in itertools.combinations(sorted(objects), 2):
        if (a, b) in allowed:
            skipped_pairs.append([a, b])
            continue
        pairs_checked += 1
        hit = penetration(objects[a][0], objects[b][0], tolerances["overlap_m"])
        if hit is not None:
            findings.append({"kind": "object_overlap", "objects": [a, b],
                             "intersection_xyz_m": hit})
    for clearance, (zone, ignored) in sorted(clearances.items()):
        for id_, (bounds, _) in sorted(objects.items()):
            if id_ in ignored:
                ignored_clearance_tests.append({"clearance": clearance, "object": id_})
                continue
            clearance_checked += 1
            hit = penetration(bounds, zone, tolerances["clearance_m"])
            if hit is not None:
                findings.append({"kind": "clearance_obstructed", "clearance": clearance,
                                 "object": id_, "intersection_xyz_m": hit})
    return {"schema_version": 1, "passed": not findings, "objects": len(objects),
            "clearance_volumes": len(clearances), "pairs_checked": pairs_checked,
            "clearance_checks": clearance_checked, "floor_checks": floor_checked,
            "tolerances_m": tolerances, "intentional_overlap_pairs": skipped_pairs,
            "ignored_clearance_tests": ignored_clearance_tests, "findings": findings,
            "scope": "world-space AABB broad-phase only; no mesh, animation, navigation, collision or render guarantee"}


def unique_keys(pairs: list[tuple[str, Any]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: " + key)
        result[key] = value
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path, help="scene layout JSON (world-space AABBs in meters)")
    args = parser.parse_args(argv)
    try:
        with args.scene.open("rb") as f: raw=f.read(4*1024*1024+1)
        if len(raw)>4*1024*1024: raise ValueError("scene JSON exceeds 4 MiB limit")
        document = json.loads(raw, object_pairs_hook=unique_keys)
        report = audit(document)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (OSError, ValueError) as exc:
        print(f"scene audit input error: {exc}", file=sys.stderr)
        return 2
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
