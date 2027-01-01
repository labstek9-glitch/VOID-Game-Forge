# Lessons from previous game optimization experiments

This is a portable engineering guide extracted from previous owner-authorized
3D development records. It contains **no archived project code, proprietary
assets, service links, or private source identifiers**. Historical observations
below are context, not new reproducible public benchmark claims: the original
games and captured raw data are not included in this repository. The independent
new broad-phase experiment at the end is reproducible with public Forge code.

## Reusable methods, including failures

| Method | Historical observation (scope limited) | Reuse recommendation |
|---|---|---|
| Exact spatial broad phase for static/wildlife obstacle checks | A pair of isolated warm-query comparisons on the same actual game snapshot achieved 6.10× and 5.66× faster query time; roughly 26k ordered decision rows in each run and matched captures. Median actual world update remained 4.85 ms. | Run the equivalent-workload query first; then profile the entire actual scene. Do not extrapolate the query speedup to FPS. Use the public broad-phase fixture below as a candidate, not a guaranteed replacement. |
| GPU instance compaction by frustum | In an earlier source test, one camera's previously submitted grass instances fell from 5,248 to 1,967 (62.5% fewer); exact retained transforms/colors/order and no additional draw calls. Warm CPU packing/restoring ~0.46 ms versus cold ~18.7 ms. Later controlled native test compared 30 actual captures exactly; it verified buffer releases, not full movement/eviction performance. | Reject only instances wholly outside the frustum. Keep source index/transform/color mapping and restore original buffer state. Measure transfer cost and command submission, not just triangles. Do not equate fewer triangles to fragment load or FPS. |
| Streamed asset readiness and matched A/B/A2 routes | Preloading the same signed far-LOD actors before an isolated reverse route eliminated an unexplained resource mismatch due to async arrival; a one-pixel mismatch still held strict exact-image promotion. Overall frame rate did not improve measurably. | Compare the same loaded scene and LOD state before testing rendering changes. Keep startup/preload timings separate. Measure natural asynchronous motion as a separate test; do not force diagnostic synchronization in a player's production path. |
| Geometry tier and grounded collision validation | Earlier asset work used high-detail, real-time and simplified collider tiers with independent scale/mesh and import checks. A technically valid scene could still fail visual acceptance. | Keep source-quality mesh and export platform-specific lower tiers separately. Assess silhouette, textured shading, placement, bounds, contact and reimport. Collision envelopes are not full dynamic simulation. |
| Guided CPU denoising and resumable rendering | A prior supported Open Image Denoise 2.5.0 path measured 0.281–0.809 seconds per actual guided view after verifying binaries and color/albedo/normal inputs. The full subject still failed its visual gate. | Use versioned licensable denoisers when available; preserve guide maps, compare raw and denoised images, and check fine texture/shadows. Checkpoint completed frames/tiles by hash; never assume cached outputs match a changed scene. Denoising is optional and no realism guarantee. |
| Contact-aware animation correction | One smoother transition reduced a peak motion metric while selected foot penetrations increased 1,737→2,258 (+30%). Other corrections reduced penetration but worsened lift or stopped drift; rejected. | Measure foot clearance, penetration, silhouette, clothing deformation and joint behavior together. Include turns, slopes, interrupted stops and different update rates. A smoother joint curve or isolated pose does not prove believable motion. |
| Avoid overstating static diagnostics | The historical team distinguished texture/header-only reads from full mesh validation, geometry submission from raster cost, and selected shoe vertices from continuous whole-mesh collision. | Retain those distinctions for every public tool. A broad phase narrows candidates; it does not prove mesh contact. Native builds and full frame-time percentiles need target-device evidence. |

## Apply to existing 2D or 3D scenes

1. Do not change the art style, authored layout, or gameplay as a prerequisite.
2. Freeze a representative baseline scene/route, camera, resolution, timestep,
   renderer options, input and asset state. Keep an unchanged A2 comparator.
3. Identify the bottleneck by phase: CPU physics or queries, scene graph,
   GPU geometry/draw submissions, shading/overdraw, streaming/I/O, or loading.
4. Choose a specialized optimization only if it targets that phase. For example,
   an AABB sweep may reduce sparse proximity pair checks, while an alpha-heavy
   foliage scene may be fill-rate limited and see little benefit.
5. Check output parity or documented artistic delta first. Time alternating
   matched trials, include setup, and retain rejected cases. On a real game
   route, measure p95 and worst frame time, scene load, memory, draw and triangle
   counts separately. Validate motion, interaction, collision and saves.
6. Apply a successful change in a separate branch; keep a rollback and compare
   a real user-facing view. Do not multiply unrelated speedups.

## New reproducible Forge spatial-query primitive

`tools/spatial_pairs.py` implements an original deterministic sweep over
axis-aligned bounding boxes. It prunes X-separated candidates, then verifies
intersections in all three axes. It yields original array indices without
requiring procedural content or replacement of the current game. Use it with
rotated meshes' conservative world AABBs (not untransformed local bounds).
Bounds are six values `[minX,minY,minZ,maxX,maxY,maxZ]`, units consistent with
the supplied tolerance. Touching faces and per-axis penetration at or below
tolerance are excluded. Result ordering is deterministic but differs from
brute-force order; canonicalize with `sorted()` when order is significant.
Keep intentional pairs and narrow-phase mesh/shape checking separate.

```sh
python3 -m unittest discover -s tests -p test_spatial_pairs.py -v
python3 tools/spatial_pairs.py --benchmark --boxes 512 --seed 17 --repeats 7
python3 tools/spatial_pairs.py --benchmark --boxes 512 --seed 17 --repeats 7 --dense
```

Actual check on Python 3.12.16, Linux x86-64 development host:
8/8 tests passed, including 100 independent randomized integer-cell fixtures,
70 floating differential fixtures, contacts, dense, sparse and invalid input.
Both timings below used seven alternating trials with fresh validation,
pair enumeration, and canonical sorting. Every trial returned exact same
pairs. Synthetic data only, not a whole game:

| Fixture | Exact pairs | Brute-force median | Sweep median | Reference / sweep |
|---|---:|---:|---:|---:|
| Sparse 512 boxes | 761 | 26.692 ms | 1.510 ms | 17.68× |
| Dense 512 boxes | 130,816 | 97.306 ms | 152.789 ms | 0.637× (slower) |

Raw seconds (same trial order, separately listed by implementation):

- Sparse brute-force: 0.025592746, 0.026552518, 0.026602222, 0.026818930,
  0.026691638, 0.027243763, 0.026775695.
- Sparse sweep: 0.001738971, 0.001557425, 0.001503474, 0.001489453,
  0.001509653, 0.001476163, 0.001528643.
- Dense brute-force: 0.099420678, 0.097392429, 0.103883689, 0.097305828,
  0.087483269, 0.095073986, 0.089622047.
- Dense sweep: 0.170393781, 0.170778353, 0.140631038, 0.150652348,
  0.152789146, 0.155494752, 0.144851198.

The candidate is **not universally faster**. Dense worst-case remains
quadratic, and canonical sorting is more expensive in sweep order. For dense
groups use the simpler reference or evaluate a suitable engine-native BVH or
spatial index. This benchmark does not include updating a dynamic tree,
rigid-body collision, rendering, device FPS, peak memory or asset creation.
Large scenes require bounded grouping/streaming; enumerating all dense
intersections still costs proportional to the number of returned pairs.
