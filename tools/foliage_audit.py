#!/usr/bin/env python3
"""First-pass geometry-detail audit for foliage or any authored 3D asset.

Inputs are world-space capsule proxies (feature segment + radius), ideally
derived from actual mesh geometry. Projection is orthographic sampled proxy
coverage, never a rendered silhouette, material, perceptual or occlusion test.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import statistics
import sys
from typing import Any, Sequence


MAX_FEATURES = 10_000
MAX_COORD_M = 1_000_000_000.0
MAX_GRID = 256
MAX_SAMPLE_CHECKS = 20_000_000
MAX_JSON_BYTES = 4 * 1024 * 1024
Vec3 = tuple[float, float, float]
Frame = tuple[float, float, float, float]
AXES = {"X": (2, 1), "Y": (0, 2), "Z": (0, 1)}


@dataclass(frozen=True)
class Feature:
    id: str
    kind: str
    start: Vec3
    end: Vec3
    radius: float

    @property
    def length(self) -> float:
        return math.dist(self.start, self.end)


@dataclass(frozen=True)
class Asset:
    features: tuple[Feature, ...]
    triangles: int | None


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label}: finite numeric value required")
    try:
        x = float(value)
    except OverflowError as exc:
        raise ValueError(f"{label}: coordinate outside supported range") from exc
    if not math.isfinite(x) or abs(x) > MAX_COORD_M:
        raise ValueError(f"{label}: finite magnitude <= {MAX_COORD_M:g} required")
    return x


def _record(value: Any, keys: set[str], label: str) -> dict:
    if not isinstance(value, dict) or set(value) - keys:
        raise ValueError(f"{label}: unexpected fields or not an object")
    return value


def _name(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 128:
        raise ValueError(f"{label}: expected nonempty name <=128 characters")
    return value


def _vec(value: Any, label: str) -> Vec3:
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError(f"{label}: XYZ array required")
    return (_number(value[0], label), _number(value[1], label), _number(value[2], label))


def parse(document: Any) -> Asset:
    top = _record(document, {"schema_version", "units", "features", "triangles"}, "asset")
    if type(top.get("schema_version")) is not int or top["schema_version"] != 1 or top.get("units") != "m":
        raise ValueError("schema_version 1 and units 'm' required")
    rows = top.get("features")
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_FEATURES:
        raise ValueError(f"features must contain 1..{MAX_FEATURES} rows")
    triangles = top.get("triangles")
    if triangles is not None and (type(triangles) is not int or not 0 <= triangles <= 2**63 - 1):
        raise ValueError("triangles must be a nonnegative signed-64-bit integer when supplied")
    ids: set[str] = set()
    features = []
    for i, item in enumerate(rows):
        label = f"features[{i}]"
        item = _record(item, {"id", "kind", "start", "end", "radius_m"}, label)
        id_ = _name(item.get("id"), label + ".id")
        if id_ in ids:
            raise ValueError(f"{label}: duplicate feature id")
        ids.add(id_)
        kind = _name(item.get("kind"), label + ".kind")
        radius = _number(item.get("radius_m"), label + ".radius_m")
        if radius <= 0.0:
            raise ValueError(f"{label}: positive proxy radius required")
        features.append(Feature(id_, kind, _vec(item.get("start"), label + ".start"),
                                _vec(item.get("end"), label + ".end"), radius))
    return Asset(tuple(features), triangles)


def bounds(asset: Asset) -> tuple[Vec3, Vec3]:
    lo = tuple(min(min(f.start[i], f.end[i]) - f.radius for f in asset.features)
               for i in range(3))
    hi = tuple(max(max(f.start[i], f.end[i]) + f.radius for f in asset.features)
               for i in range(3))
    return lo, hi  # type: ignore[return-value]


def distribution(values: Sequence[float]) -> dict:
    """Deterministic nearest-rank percentiles plus ordinary median."""
    if not values:
        raise ValueError("distribution requires data")
    v = sorted(values)
    return {"min": v[0], "median": statistics.median(v),
            "p90": v[math.ceil(0.9 * len(v)) - 1],
            "p99": v[math.ceil(0.99 * len(v)) - 1], "max": v[-1]}


def frame_for(asset: Asset, axis: str) -> Frame:
    if axis not in AXES:
        raise ValueError("axis must be X, Y or Z")
    a, b = AXES[axis]
    lo, hi = bounds(asset)
    return lo[a], lo[b], hi[a], hi[b]


def check_frame(frame: Sequence[float]) -> Frame:
    if len(frame) != 4:
        raise ValueError("frame requires minU,minV,maxU,maxV")
    # Capsule bounds may exceed input coordinates by radius, within 2e9.
    result = tuple(float(x) for x in frame)
    if any(not math.isfinite(x) or abs(x) > 2*MAX_COORD_M for x in result):
        raise ValueError("finite projection frame required")
    if result[2] <= result[0] or result[3] <= result[1]:
        raise ValueError("projection frame requires positive extents")
    return result  # type: ignore[return-value]


def _distance_segment_squared(px: float, py: float, ax: float, ay: float,
                              bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    mag = dx*dx + dy*dy
    t = 0.0 if mag == 0.0 else max(0.0, min(1.0, ((px-ax)*dx + (py-ay)*dy) / mag))
    ex, ey = px - (ax + t*dx), py - (ay + t*dy)
    return ex*ex + ey*ey


def projection(asset: Asset, axis: str = "Z", frame: Sequence[float] | None = None,
               resolution: int = 64) -> dict:
    """Evaluate capsule coverage over pixel centers with a fixed work bound."""
    if axis not in AXES:
        raise ValueError("axis must be X, Y or Z")
    if type(resolution) is not int or not 8 <= resolution <= MAX_GRID:
        raise ValueError(f"resolution must be 8..{MAX_GRID}")
    u, v = AXES[axis]
    frame = check_frame(frame_for(asset, axis) if frame is None else frame)
    left, lower, right, upper = frame
    du, dv = (right - left)/resolution, (upper - lower)/resolution
    if du == 0.0 or dv == 0.0:
        raise ValueError("projection spacing underflow")
    layers = [0] * (resolution * resolution)
    clipped: list[str] = []
    checks = 0
    for f in asset.features:
        ax, ay, bx, by = f.start[u], f.start[v], f.end[u], f.end[v]
        r = f.radius
        x0, x1 = min(ax, bx)-r, max(ax, bx)+r
        y0, y1 = min(ay, by)-r, max(ay, by)+r
        if x0 < left or x1 > right or y0 < lower or y1 > upper:
            clipped.append(f.id)
        if x1 < left or x0 > right or y1 < lower or y0 > upper:
            continue
        # Use a conservative pixel rectangle, then exact squared distance in 2D.
        # Clamp world values before division, avoiding enormous offscreen ranges.
        ix0 = max(0, min(resolution-1, math.floor((max(x0, left)-left)/du)))
        ix1 = max(0, min(resolution-1, math.floor((min(x1, right)-left)/du)))
        iy0 = max(0, min(resolution-1, math.floor((max(y0, lower)-lower)/dv)))
        iy1 = max(0, min(resolution-1, math.floor((min(y1, upper)-lower)/dv)))
        checks += (ix1-ix0+1)*(iy1-iy0+1)
        if checks > MAX_SAMPLE_CHECKS:
            raise ValueError("projection work budget exceeded; use fewer features or lower resolution")
        radius2 = r*r
        for iy in range(iy0, iy1+1):
            py = lower + (iy+0.5)*dv
            for ix in range(ix0, ix1+1):
                px = left + (ix+0.5)*du
                if _distance_segment_squared(px, py, ax, ay, bx, by) <= radius2:
                    layers[iy*resolution+ix] += 1
    covered = sum(n > 0 for n in layers)
    multiple = sum(n > 1 for n in layers)
    return {"axis": axis, "frame_uv_m": list(frame), "samples": len(layers),
            "resolution": resolution, "covered_samples": covered,
            "coverage_fraction": covered/len(layers),
            "multi_layer_samples": multiple,
            "multi_layer_fraction_of_covered": multiple/covered if covered else 0.0,
            "max_proxy_layers": max(layers), "sample_checks": checks,
            "clipped_feature_ids": sorted(clipped), "clipped_features": len(clipped)}


def metrics(asset: Asset) -> dict:
    lo, hi = bounds(asset)
    size = [hi[i]-lo[i] for i in range(3)]
    volume = math.prod(size)
    if not math.isfinite(volume) or volume <= 0.0:
        raise ValueError("proxy bounding volume outside numeric range")
    density = len(asset.features)/volume
    if not math.isfinite(density):
        raise ValueError("proxy bounding density outside numeric range")
    kinds: dict[str, list[Feature]] = {}
    for f in asset.features:
        kinds.setdefault(f.kind, []).append(f)
    per_kind = {}
    for kind, features in sorted(kinds.items()):
        per_kind[kind] = {"count": len(features), "length_m": distribution([f.length for f in features]),
                          "radius_m": distribution([f.radius for f in features]),
                          "features_per_asset_proxy_bounds_m3": len(features)/volume}
    return {"proxy_bounds_m": {"min": list(lo), "max": list(hi), "size": size},
            "feature_count": len(asset.features), "reported_triangle_count": asset.triangles,
            "asset_proxy_bounds_volume_m3": volume,
            "features_per_asset_proxy_bounds_m3": density, "by_kind": per_kind}


def audit(asset: Asset, reference: Asset | None = None, *, axis: str = "Z",
          frame: Sequence[float] | None = None, resolution: int = 64,
          max_triangles: int | None = None, min_coverage: float | None = None,
          max_coverage_delta: float | None = None, max_extent_delta: float | None = None,
          require_contained: bool = False) -> dict:
    """Produce metrics; only explicitly requested guards can fail the audit."""
    if max_triangles is not None and (type(max_triangles) is not int or max_triangles < 0):
        raise ValueError("max triangles must be nonnegative integer")
    for name, value in (("min coverage", min_coverage), ("max coverage delta", max_coverage_delta),
                        ("max extent delta", max_extent_delta)):
        if value is not None and (not math.isfinite(value) or value < 0 or
                                  (name != "max extent delta" and value > 1)):
            raise ValueError(f"{name}: invalid threshold")
    if reference is None and (max_coverage_delta is not None or max_extent_delta is not None):
        raise ValueError("reference-dependent guards require a reference")
    if frame is None:
        frame = frame_for(reference if reference is not None else asset, axis)
    current = metrics(asset)
    current_proj = projection(asset, axis, frame, resolution)
    result = {"current": current, "current_projection": current_proj}
    failures: list[dict] = []
    if max_triangles is not None:
        if asset.triangles is None:
            failures.append({"guard": "triangle_budget", "reason": "missing supplied count"})
        elif asset.triangles > max_triangles:
            failures.append({"guard": "triangle_budget", "actual": asset.triangles, "limit": max_triangles})
    if min_coverage is not None and current_proj["coverage_fraction"] < min_coverage:
        failures.append({"guard": "minimum_proxy_coverage", "actual": current_proj["coverage_fraction"], "limit": min_coverage})
    if require_contained and current_proj["clipped_features"]:
        failures.append({"guard": "projection_containment", "clipped_features": current_proj["clipped_features"]})
    if reference is not None:
        ref = metrics(reference)
        ref_proj = projection(reference, axis, frame, resolution)
        delta_cov = current_proj["coverage_fraction"] - ref_proj["coverage_fraction"]
        delta_extent = [abs(a-b)/b for a, b in zip(current["proxy_bounds_m"]["size"], ref["proxy_bounds_m"]["size"])]
        triangle_ratio = (asset.triangles/reference.triangles
                          if asset.triangles is not None and reference.triangles else None)
        result.update({"reference": ref, "reference_projection": ref_proj,
                       "coverage_delta": delta_cov, "absolute_relative_extent_delta_xyz": delta_extent,
                       "feature_count_fraction_of_reference": len(asset.features)/len(reference.features),
                       "reported_triangle_count_fraction_of_reference": triangle_ratio})
        if max_coverage_delta is not None and abs(delta_cov) > max_coverage_delta:
            failures.append({"guard": "coverage_delta", "actual_abs": abs(delta_cov), "limit": max_coverage_delta})
        if max_extent_delta is not None and max(delta_extent) > max_extent_delta:
            failures.append({"guard": "extent_delta", "actual_max": max(delta_extent), "limit": max_extent_delta})
    result["guards_passed"] = not failures
    result["guard_failures"] = failures
    result["scope"] = ("Authored capsule proxy metrics and sampled orthographic coverage only; triangle count is supplied metadata, "
                       "density uses whole proxy AABB (not local density); no actual mesh/render/occlusion/perceptual or FPS guarantee.")
    return result


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: " + key)
        result[key] = value
    return result


def load(path: Path) -> Asset:
    if path.stat().st_size > MAX_JSON_BYTES:
        raise ValueError("asset audit JSON exceeds 4 MiB")
    with path.open("rb") as f:
        data = f.read(MAX_JSON_BYTES + 1)
    if len(data) > MAX_JSON_BYTES:
        raise ValueError("asset audit JSON exceeds 4 MiB")
    return parse(json.loads(data, object_pairs_hook=_unique_keys))


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("asset", type=Path)
    p.add_argument("--reference", type=Path)
    p.add_argument("--axis", choices=tuple(AXES), default="Z")
    p.add_argument("--frame", nargs=4, type=float, metavar=("MIN_U", "MIN_V", "MAX_U", "MAX_V"))
    p.add_argument("--resolution", type=int, default=64)
    p.add_argument("--max-triangles", type=int)
    p.add_argument("--min-coverage", type=float)
    p.add_argument("--max-coverage-delta", type=float)
    p.add_argument("--max-extent-delta", type=float)
    p.add_argument("--require-contained", action="store_true")
    args = p.parse_args(argv)
    try:
        report = audit(load(args.asset), load(args.reference) if args.reference else None,
                       axis=args.axis, frame=args.frame, resolution=args.resolution,
                       max_triangles=args.max_triangles, min_coverage=args.min_coverage,
                       max_coverage_delta=args.max_coverage_delta,
                       max_extent_delta=args.max_extent_delta,
                       require_contained=args.require_contained)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (OSError, TypeError, ValueError, OverflowError) as exc:
        p.exit(2, f"asset audit input error: {exc}\n")
    return 0 if report["guards_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
