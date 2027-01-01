# Reusable animation-track recovery

A bounded historical review of a saved studio package (937 ZIP members, full
CRC check, 27,024,080 bytes) and an earlier engineering learning log identified
seekable scalar tracks as a useful independent primitive. The old TypeScript
easing and camera evaluator and fixed-point motion schedule were inspected, not
executed or copied. Exact knot behavior, validated inputs, and deterministic
random access are important for timeline scrubbing and offline rendering.
The old numeric step track returned the previous value at an interior knot;
the exponential approach omitted duration normalization, while the fixed-point
schedule had unguarded zero-length cases. These are historical source findings,
not a diagnosis of a current game.

## Original implementation

`tools/animation_track.py` is a new standard-library Python implementation
with strictly ascending keys and four incoming-segment interpolation modes.
It is engine-neutral, and can drive authored prop motion, material parameters,
UI and other scalar channels. It does not replace an animation system.

```python
from tools.animation_track import Key, Track
track = Track([Key(0, 0), Key(2, 1, "smooth"), Key(4, 0, "settle")])
print(track.sample(1))  # 0.5
```

- Integer or floating-point times and values within ±1e12; invalid, nonfinite,
  duplicate and out-of-order values are rejected. Units are caller-defined.
- Exact key values and clamped outside-track behavior; hold switches exactly
  at the arriving key rather than after it.
- Smooth uses a cubic smoothstep; settle uses normalized exponential easing
  (not a dynamics or spring model). Neither overshoots. Values outside the
  range of their endpoints are intentionally not supported.
- Construction is linear in the number of keys, queries use binary search.
  No measured speed multiplier is claimed.
- Results are deterministic for a given runtime and independent of seek order.
  This is not a rotation/quaternion path, camera collision solver, skinning
  solver, visual quality improvement proof, or game performance claim.

## Verification

Run from repository root: `python3 -m unittest discover -s tests -v`.
New tests cover exact knots, hold boundaries, invalid inputs, close timestamp
values, extreme bounded values, monotonic easing, duration normalization,
input aliasing, and 12,000 deterministic sample comparisons against an
independently written 70-digit Decimal linear-scan oracle. Reverse-order
sampling returns identical values. For these synthetic fixtures the oracle
tolerance is 1e-10 absolute (1e-3 for extreme-magnitude cases).
Local Python 3.12.16 integrated run: 120 discovered, 116 passed, 4 explicitly
opt-in native Blender tests skipped; the separate seven-test Blood Python
reference suite passed. The new lane contains no geometry, so a Blender
render/export gate is N/A. The Blood compiler was absent on this host:
no new native or VM implementation tested. No installation performed.

Only new generic source, synthetic tests and technical documentation are
public; the original archive, authored characters, media, private logs and
third-party assets remain outside this repository.
