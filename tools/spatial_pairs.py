#!/usr/bin/env python3
"""A deterministic sweep broad phase for existing game geometry AABBs.

Returns exact intersecting *axis-aligned bounding box* pairs, not exact mesh
collisions. No scene generation or art style assumptions.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import time
from collections.abc import Iterable, Iterator, Sequence


Bounds = tuple[float, float, float, float, float, float]
Pair = tuple[int, int]
MAX_BENCH_BOXES = 2048
MAX_BOXES = 100_000


def _number(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("finite numeric coordinate or tolerance required")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError("finite coordinate required") from exc
    if not math.isfinite(result):
        raise ValueError("finite coordinate required")
    return result


def validate(bounds: Iterable[Sequence[float]], tolerance: float) -> tuple[list[Bounds], float]:
    """Admission gate for all geometry, numeric tolerance and bounded input."""
    tolerance = _number(tolerance)
    if tolerance < 0:
        raise ValueError("tolerance cannot be negative")
    boxes: list[Bounds] = []
    for raw in bounds:
        if len(boxes) >= MAX_BOXES:
            raise ValueError(f"too many boxes (maximum {MAX_BOXES})")
        if len(raw) != 6:
            raise ValueError("box must be [minX,minY,minZ,maxX,maxY,maxZ]")
        a, b, c, d, e, f = map(_number, raw)
        if any(not math.isfinite(width) or width <= 0
               for width in (d - a, e - b, f - c)):
            raise ValueError("box extents must be positive and finite")
        boxes.append((a, b, c, d, e, f))
    return boxes, tolerance


def _overlap(a: Bounds, b: Bounds, tol: float) -> bool:
    """Intersection volume exceeding the per-axis entry tolerance."""
    return (min(a[3], b[3]) - max(a[0], b[0]) > tol
            and min(a[4], b[4]) - max(a[1], b[1]) > tol
            and min(a[5], b[5]) - max(a[2], b[2]) > tol)


def brute_pairs(bounds: Iterable[Sequence[float]], tolerance: float = 0.0) -> Iterator[Pair]:
    """Simple quadratic correctness reference."""
    boxes, tol = validate(bounds, tolerance)
    for i, a in enumerate(boxes):
        for j in range(i + 1, len(boxes)):
            if _overlap(a, boxes[j], tol):
                yield (i, j)


def sweep_pairs(bounds: Iterable[Sequence[float]], tolerance: float = 0.0) -> Iterator[Pair]:
    """Sweep X intervals, checking Y/Z for remaining candidates.

    Pairs contain original input indices and each is yielded exactly once.
    Output traversal order is deterministic but differs from brute-force;
    use sorted() when canonical pair order matters. Worst-case remains O(n²).
    """
    boxes, tol = validate(bounds, tolerance)
    # Exclude boxes too thin to overlap by more than the requested tolerance.
    eligible = [i for i, (a, b, c, d, e, f) in enumerate(boxes)
                if d - a > tol and e - b > tol and f - c > tol]
    order = sorted(eligible, key=lambda i: (boxes[i][0], i))
    active: list[int] = []
    for i in order:
        current = boxes[i]
        # If the old maxX does not reach the current minX beyond tolerance,
        # no later interval in sorted order can intersect that old interval.
        active = [j for j in active if boxes[j][3] - current[0] > tol]
        for j in active:
            old = boxes[j]
            # Given input eligibility, active membership and sorted minX,
            # X is guaranteed. Explicit X check makes the condition
            # transparent and exactly the same as the independent reference.
            if _overlap(current, old, tol):
                yield (min(i, j), max(i, j))
        active.append(i)


def synthetic_boxes(count: int, seed: int, dense: bool) -> list[Bounds]:
    """Synthetic benchmark fixture only; use actual scene bounds in production."""
    if not 1 <= count <= MAX_BENCH_BOXES:
        raise ValueError(f"benchmark count must be 1..{MAX_BENCH_BOXES}")
    rng = random.Random(seed)
    boxes: list[Bounds] = []
    for i in range(count):
        x = rng.uniform(-0.5, 0.5) if dense else (i // 4) * 8 + rng.uniform(-1, 1)
        y, z = rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5)
        width, height, depth = (rng.uniform(1.5, 3.0) for _ in range(3))
        boxes.append((x, y, z, x + width, y + height, z + depth))
    rng.shuffle(boxes)
    return boxes


def benchmark(count: int = 512, seed: int = 17, repeats: int = 7,
              dense: bool = False) -> dict:
    if not 1 <= repeats <= 20:
        raise ValueError("repeats must be 1..20")
    boxes = synthetic_boxes(count, seed, dense)
    expected = sorted(brute_pairs(boxes, 0.01))
    if sorted(sweep_pairs(boxes, 0.01)) != expected:
        raise RuntimeError("candidate broad phase disagrees with reference")
    funcs = {"brute_force": brute_pairs, "sweep": sweep_pairs}
    timings: dict[str, list[float]] = {name: [] for name in funcs}
    for i in range(repeats):
        order = tuple(funcs) if i % 2 == 0 else tuple(reversed(funcs))
        for name in order:
            tick = time.perf_counter()
            actual = sorted(funcs[name](boxes, 0.01))
            timings[name].append(time.perf_counter() - tick)
            if actual != expected:
                raise RuntimeError("candidate broad phase disagrees with reference")
    median = {name: statistics.median(samples) for name, samples in timings.items()}
    return {"synthetic": True, "boxes": count, "dense": dense, "seed": seed,
            "pairs": len(expected), "tolerance_m": 0.01, "repeats": repeats,
            "exact_equal_each_trial": True, "median_seconds": median,
            "reference_over_sweep": median["brute_force"] / median["sweep"],
            "raw_seconds": timings,
            "scope": "AABB pair enumeration + validation + canonical sort only; not game FPS"}


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--benchmark", action="store_true", required=True)
    p.add_argument("--boxes", type=int, default=512)
    p.add_argument("--seed", type=int, default=17)
    p.add_argument("--repeats", type=int, default=7)
    p.add_argument("--dense", action="store_true")
    args = p.parse_args(argv)
    try:
        result = benchmark(args.boxes, args.seed, args.repeats, args.dense)
    except (ValueError, RuntimeError) as exc:
        p.exit(2, f"benchmark failed: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
