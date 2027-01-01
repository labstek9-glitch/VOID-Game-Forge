#!/usr/bin/env python3
"""Portable, deterministic game-development primitives (Python standard library)."""

from __future__ import annotations

import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import struct
import statistics
import time
from typing import Callable, Iterable, Sequence

MASK64 = (1 << 64) - 1
MAX_GRID = 512


def mix64(value: int) -> int:
    """Stateless 64-bit integer mixer with explicit overflow semantics."""
    value &= MASK64
    value = ((value ^ (value >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    value = ((value ^ (value >> 27)) * 0x94D049BB133111EB) & MASK64
    return value ^ (value >> 31)


def lattice(seed: int, x: int, z: int) -> float:
    """Return deterministic lattice value in [-1,1); independent of Python hash."""
    bits = mix64(seed ^ mix64(x + 0x9E3779B97F4A7C15) ^
                 mix64(z + 0xD1B54A32D192ED03))
    return 2.0 * ((bits >> 11) / float(1 << 53)) - 1.0


def smooth(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def _noise(seed: int, x: int, z: int, period: int,
           sample: Callable[[int, int, int], float]) -> float:
    if period < 1:
        raise ValueError("period must be positive")
    gx, rx = divmod(x, period)
    gz, rz = divmod(z, period)
    u, v = smooth(rx / period), smooth(rz / period)
    a = sample(seed, gx, gz)
    b = sample(seed, gx + 1, gz)
    c = sample(seed, gx, gz + 1)
    d = sample(seed, gx + 1, gz + 1)
    low = a + (b - a) * u
    high = c + (d - c) * u
    return low + (high - low) * v


def noise(seed: int, x: int, z: int, period: int) -> float:
    """Sample continuous lattice noise at integer world coordinates."""
    return _noise(seed, x, z, period, lattice)


def _height(seed: int, x: int, z: int,
            sample: Callable[[int, int, int], float]) -> float:
    return sum(weight * _noise(seed + k, x, z, period, sample)
               for k, (period, weight) in enumerate(((128, 20.0), (32, 5.0),
                                                    (8, 1.5), (2, 0.25))))


def height(seed: int, x: int, z: int) -> float:
    """Meters of procedural terrain height; globally sampled, not chunk-local."""
    return _height(seed, x, z, lattice)


def chunk_grid(seed: int, chunk_x: int, chunk_z: int, cells: int = 32,
               spacing: int = 1) -> list[list[float]]:
    """Generate (cells+1)^2 vertices. Rows run along world Z, columns X."""
    if not 1 <= cells <= MAX_GRID or spacing < 1:
        raise ValueError(f"cells must be 1..{MAX_GRID}, spacing >= 1")
    x0, z0 = chunk_x * cells * spacing, chunk_z * cells * spacing
    # Cache is local to this build and bounded: repeated noise lattice points
    # are reused without altering floating-point arithmetic or global state.
    sample = lru_cache(maxsize=8192)(lattice)
    try:
        return [[_height(seed, x0 + x * spacing, z0 + z * spacing, sample)
                 for x in range(cells + 1)] for z in range(cells + 1)]
    finally:
        sample.cache_clear()


def benchmark_terrain(seed: int, cx: int, cz: int, cells: int = 64,
                      spacing: int = 1, repeats: int = 7) -> dict:
    """Compare the bounded-cache grid to direct point calls, with exact checks."""
    if not 1 <= cells <= MAX_GRID or spacing < 1 or not 1 <= repeats <= 30:
        raise ValueError("benchmark grid or repeat count out of range")

    def reference() -> list[list[float]]:
        return [[height(seed, (cx * cells + x) * spacing, (cz * cells + z) * spacing)
                 for x in range(cells + 1)] for z in range(cells + 1)]

    def candidate() -> list[list[float]]:
        return chunk_grid(seed, cx, cz, cells, spacing)

    expected = reference()
    if candidate() != expected:
        raise RuntimeError("terrain reference mismatch")
    methods = {"reference": reference, "cached": candidate}
    timings: dict[str, list[float]] = {key: [] for key in methods}
    for i in range(repeats):
        names = tuple(methods) if i % 2 == 0 else tuple(reversed(methods))
        for name in names:
            start = time.perf_counter()
            result = methods[name]()
            timings[name].append(time.perf_counter() - start)
            if result != expected:
                raise RuntimeError("terrain benchmark result mismatch")
    medians = {key: statistics.median(values) for key, values in timings.items()}
    return {"vertices": (cells + 1) ** 2, "exact_reference_match": True,
            "repeats": repeats, "median_seconds": medians,
            "reference_over_cached": medians["reference"] / medians["cached"],
            "raw_seconds": timings,
            "scope": "same workload, Python process-local cache; not whole-game FPS"}


def seam_check(seed: int, cx: int, cz: int, cells: int = 32,
               spacing: int = 1) -> dict[str, bool]:
    """Compare borders with four neighboring chunks, exactly (same resolution)."""
    g = chunk_grid(seed, cx, cz, cells, spacing)
    neighbors = [chunk_grid(seed, cx + dx, cz + dz, cells, spacing)
                 for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1))]
    west, east, north, south = neighbors
    return {"west": [r[0] for r in g] == [r[-1] for r in west],
            "east": [r[-1] for r in g] == [r[0] for r in east],
            "north": g[0] == north[-1], "south": g[-1] == south[0]}


def export_obj(path: Path, seed: int, cx: int, cz: int, cells: int = 32,
               spacing: int = 1) -> dict[str, int]:
    """Write a Y-up world-space triangular terrain mesh with upward winding."""
    grid = chunk_grid(seed, cx, cz, cells, spacing)
    width = cells + 1
    with path.open("w", encoding="utf-8", newline="\n") as out:
        out.write("# VOID Game Forge deterministic terrain (meters, Y-up)\n")
        for z, row in enumerate(grid):
            for x, y in enumerate(row):
                wx, wz = (cx * cells + x) * spacing, (cz * cells + z) * spacing
                out.write(f"v {wx} {y:.17g} {wz}\n")
        for z in range(cells):
            for x in range(cells):
                a = z * width + x + 1
                b, c, d = a + 1, a + width, a + width + 1
                out.write(f"f {a} {c} {b}\nf {b} {c} {d}\n")
    return {"vertices": width * width, "triangles": 2 * cells * cells}


def finite_vector(v: Sequence[float]) -> tuple[float, float, float]:
    if len(v) != 3 or not all(math.isfinite(x) for x in v):
        raise ValueError("expected three finite coordinates")
    return float(v[0]), float(v[1]), float(v[2])


def distance(a: Sequence[float], b: Sequence[float]) -> float:
    return math.dist(finite_vector(a), finite_vector(b))


def lod_level(distance_m: float, thresholds: Sequence[float],
              previous: int | None = None, hysteresis: float = 0.0) -> int:
    """Level 0 is nearest. Hysteresis in meters prevents threshold thrashing."""
    if not math.isfinite(distance_m) or distance_m < 0:
        raise ValueError("distance must be finite and nonnegative")
    if not math.isfinite(hysteresis) or hysteresis < 0:
        raise ValueError("hysteresis must be finite and nonnegative")
    if any(not math.isfinite(t) or t <= 0 for t in thresholds) or any(
            a >= b for a, b in zip(thresholds, thresholds[1:])):
        raise ValueError("thresholds must be strictly increasing and positive")
    if previous is None:
        return sum(distance_m >= t for t in thresholds)
    if not isinstance(previous, int) or not 0 <= previous <= len(thresholds):
        raise ValueError("previous level out of range")
    level = previous
    while level < len(thresholds) and distance_m >= thresholds[level] + hysteresis:
        level += 1
    while level > 0 and distance_m < thresholds[level - 1] - hysteresis:
        level -= 1
    return level


def bounds(points: Iterable[Sequence[float]]) -> dict[str, list[float]]:
    """Compute an axis-aligned world-space bounding box in one streaming pass."""
    pts = iter(points)
    try:
        first = finite_vector(next(pts))
    except StopIteration as exc:
        raise ValueError("bounds require at least one point") from exc
    lo, hi = list(first), list(first)
    for point in pts:
        for i, value in enumerate(finite_vector(point)):
            lo[i], hi[i] = min(lo[i], value), max(hi[i], value)
    return {"min": lo, "max": hi}


def sphere_visible(planes: Iterable[Sequence[float]], center: Sequence[float],
                   radius: float) -> bool:
    """Conservative sphere/frustum test; planes face inward, inside >= 0.

    Planes need not be normalized. Boundary touch is retained; this is a
    broad-phase test and may conservatively retain some outside spheres.
    """
    point = finite_vector(center)
    if not math.isfinite(radius) or radius < 0:
        raise ValueError("radius must be finite and nonnegative")
    visible = True
    for plane in planes:
        if len(plane) != 4 or not all(math.isfinite(v) for v in plane):
            raise ValueError("expected finite plane coefficients a,b,c,d")
        a, b, c, d = plane
        norm = math.hypot(a, b, c)
        if norm == 0:
            raise ValueError("zero-normal plane")
        if (a / norm * point[0] + b / norm * point[1] +
                c / norm * point[2] + d / norm) < -radius:
            visible = False
    return visible


def glb_inspect(path: Path, max_json: int = 16 * 1024 * 1024) -> dict:
    """Validate GLB 2.0 container and report metadata (not full glTF conformance).

    BIN and unknown extensions are skipped, not loaded or validated; use
    the Khronos glTF validator for semantic validation.
    """
    size = path.stat().st_size
    if size < 20:
        raise ValueError("truncated GLB")
    with path.open("rb") as f:
        magic, version, length = struct.unpack("<4sII", f.read(12))
        if magic != b"glTF" or version != 2 or length != size:
            raise ValueError("invalid GLB 2.0 header or declared length")
        chunks: list[dict] = []
        document = None
        found_bin = False
        while f.tell() < size:
            hdr = f.read(8)
            if len(hdr) != 8:
                raise ValueError("truncated chunk header")
            n, kind = struct.unpack("<I4s", hdr)
            if n % 4 or n > size - f.tell():
                raise ValueError("invalid chunk length")
            if not chunks and kind != b"JSON":
                raise ValueError("first GLB chunk must be JSON")
            if kind == b"JSON":
                if chunks or n > max_json:
                    raise ValueError("unexpected JSON chunk or JSON exceeds limit")
                try:
                    document = json.loads(f.read(n).decode("utf-8"))
                except (UnicodeError, json.JSONDecodeError) as exc:
                    raise ValueError("invalid GLB JSON") from exc
                if not isinstance(document, dict):
                    raise ValueError("GLB JSON must be an object")
                asset = document.get("asset")
                if not isinstance(asset, dict) or asset.get("version") != "2.0":
                    raise ValueError("glTF asset.version must be 2.0")
            else:
                if kind == b"BIN\0":
                    if found_bin or len(chunks) != 1:
                        raise ValueError("BIN chunk must follow JSON and occur once")
                    found_bin = True
                f.seek(n, 1)
            chunks.append({"type": kind.decode("ascii", "replace"), "bytes": n})
    if document is None:
        raise ValueError("missing JSON")
    counts = {}
    for key in ("scenes", "nodes", "meshes", "materials", "textures", "images", "animations"):
        value = document.get(key, [])
        if not isinstance(value, list):
            raise ValueError(f"{key} must be an array")
        counts[key] = len(value)
    return {"container_version": version, "file_bytes": size,
            "chunks": chunks, "counts": counts,
            "scope": "container and metadata only; BIN contents not validated"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("terrain", "seams", "benchmark"):
        p = sub.add_parser(command)
        p.add_argument("--seed", type=int, default=42)
        p.add_argument("--cx", type=int, default=0)
        p.add_argument("--cz", type=int, default=0)
        p.add_argument("--cells", type=int, default=32)
        p.add_argument("--spacing", type=int, default=1)
        if command == "terrain":
            p.add_argument("--output", type=Path, required=True)
        elif command == "benchmark":
            p.add_argument("--repeats", type=int, default=7)
    p = sub.add_parser("glb")
    p.add_argument("file", type=Path)
    p = sub.add_parser("lod")
    p.add_argument("distance", type=float)
    p.add_argument("thresholds", type=float, nargs="+")
    p.add_argument("--previous", type=int)
    p.add_argument("--hysteresis", type=float, default=0.0)
    args = parser.parse_args(argv)
    try:
        if args.command == "terrain":
            result = export_obj(args.output, args.seed, args.cx, args.cz,
                                args.cells, args.spacing)
        elif args.command == "seams":
            result = seam_check(args.seed, args.cx, args.cz, args.cells, args.spacing)
        elif args.command == "benchmark":
            result = benchmark_terrain(args.seed, args.cx, args.cz, args.cells,
                                       args.spacing, args.repeats)
        elif args.command == "glb":
            result = glb_inspect(args.file)
        else:
            result = {"level": lod_level(args.distance, args.thresholds,
                                         args.previous, args.hysteresis)}
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(json.dumps(result, indent=2))
    return int(args.command == "seams" and not all(result.values()))


if __name__ == "__main__":
    raise SystemExit(main())
