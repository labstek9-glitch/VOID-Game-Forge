# Historical engineering lessons: Blood, geometry and rendering

This is a public-facing synthesis of prior engineering records and lessons,
not a release of earlier private projects, assets, code, or raw benchmark
data. Historical measurements below were read in prior toolhouse records;
they have not been independently repeated for this release. Current Forge
tests and benchmarks have their own receipts.

## Separate implementation evidence from ambition

| Historical observation | Scope and limitation |
|---|---|
| Procedural pine generator: 89 layout rows, 534 independently checked fields, and 2/2 native and VM tests | Prior deterministic layout reference; does not establish correct plant anatomy or photorealism for arbitrary species |
| Evaluated pine geometry: 6,076,392 needle blades | Prior evaluated scene count; does not imply a mobile frame rate, memory target, or final visual approval |
| Blood v0.0.28 native and VM modes historically validated for layout and render-budget examples | Requires compatible toolchain and runtime; Blender Cycles, not Blood, produced rendered pixels |
| Prior render workflow included calibrated CPU tiled rendering, assembly, audit, and tube-mesh references | Prior scene-specific recipe; final 4K quality and production runtime remain separate gates |
| Prior development verification package batch passed | Not a substitute for preflight on a new host |

A historical build narrative additionally reported 18/18 native-core tests,
seven browser behavior checks, 65 build stages, and separate albedo, normal,
roughness, depth, and object-ID passes. These were progress reports, not
independently reproduced tests available with this package. The same narrative
reported approximately 1 FPS software rendering and 499k mobile triangles
against a 260k budget. Treat these as reasons to profile and optimize, not as
a successful real-time performance target.

The visual aspiration is physically credible scenes that stand up to close
inspection in multiple views and lights. A 4K image is only a pixel
dimension; photorealism, motion, performance, and size are separate goals.
No universal 10x speedup, film quality, or superiority over another engine
or model is established.

## Lessons from past scoped experiments

Ratios here are historical baseline elapsed time divided by candidate elapsed
time, not current Forge results. Results apply only to the listed workload;
no ratios should be multiplied or added.

| Workload | Historical ratio | Decision |
|---|---:|---|
| Synthetic 21-unit C build, no changes, incremental vs forced full | 92.401x | Scoped pilot; ideal no-op case |
| Same build, one source change | 11.511x | Scoped pilot |
| Same build, subset header change | 4.284x | Scoped pilot |
| Same build, global header change | 1.000x | Hold; no gain |
| Same build, preserved / backdated file timestamps | 0.875x / 0.934x | Reject shortcut; conservative fallback needed |
| Deterministic test-cache cold run (48 tests) | 0.951x | Reject as faster |
| Same test-cache warm run | 28.785x | Demonstration only; dependency correctness matters |
| Header/JSON-only metadata inspection on 25 GLBs vs full read | 1.645x | Scoped pilot; not full asset validation |
| Vector bounds over 52 local accessors, inputs resident | 2.863x | Scoped pilot |
| Same bounds, including read/hash/parse | 1.207x | Scoped pilot; use this more realistic comparator |
| Repeated AST search, 26 staged Python source files | 20.584x | Scoped pilot |
| Cold AST lookup, same file population | 0.968x | Reject as a speedup |
| Packed masks on 4097 bits, one cold query vs boolean masks | 0.083x | Reject |
| Packed masks on 2,097,155 bits, 128 warm queries | 3.743x | Scoped pilot |

These records support careful caching, bounded reads, vectorized math, and
selective data layout. They also show how cache initialization, isolation,
filesystem metadata, and conversion costs can erase a reported gain.
No historical test proves the whole game development workflow is faster.

## Reusable workflow: deterministic source to asset

1. **Intake.** Keep immutable source references, provenance, usage rights,
   source dimensions and scale. Make a derivative, never edit the only
   original. Use synthetic or explicitly licensed material for public demos.
2. **Reference math.** Declare coordinate frame, units, tolerances, seed,
   scale and expected topology. Implement a simple independent reference.
   The fast implementation may use Blood only for stable, deterministic,
   independently tested math; use a fallback otherwise.
3. **Materials.** Keep original color and derived albedo, tangent-space
   normal, roughness, displacement, and masks distinct. Remove baked
   illumination cautiously: a single photo cannot uniquely establish
   reflectance versus lighting. Create seamless tiling with boundary and
   patch-repetition tests; energy and orientation must remain plausible.
4. **Geometry.** Use physical-scale measurements, correct pivots, coherent
   normals, sensible tessellation, attachment points, and independent
   bounds checks. Rock silhouette, foliage distributions, root contact,
   masonry dimensions, water direction and garment seams are separate
   validation tasks. One good camera view does not prove correct geometry.
5. **Assembly.** Deterministically place assets with stable IDs, world-unit
   transforms, repeatable seed, material assignments and collision
   intent. Inspect occlusion, ground contact, intersection, proportions,
   UV scale, and day/night relighting. For instance sharing, verify that
   changes do not move or remove another asset unintentionally.
6. **Render proof.** Render inexpensive pilots, multi-view turntables and
   multiple lighting conditions before high-cost output. Validate borders,
   aspect ratio, tile overlap and pixel color space; write data passes
   separately if the chosen renderer cannot reliably preserve all layers
   in a multilayer file. Retain actual depth units, not just a normalized
   preview. A final quality gate must inspect the complete assembled image.
7. **Game export.** Author quality tiers independently; reduce geometry
   only while preserving silhouette and seams, keep separate collision
   simplification, and audit semantic names and pivots. Measure memory,
   frame time, draw calls and CPU/GPU bottlenecks on target hardware.
   A slow software-rendered browser is a functional test, not a GPU
   performance benchmark.
8. **Regression.** Compare to previously accepted images and measurements
   rather than replacing all assets at once. Preserve the best accepted
   rock, fire, tree, terrain or material until its candidate replacement
   passes independent review.

## Mathematical reference checks to implement

| Primitive | Independent checks |
|---|---|
| Mesh indices / triangles | Finite positions; integer range checks; intended winding; nonzero area where required; connectedness and edge incidence according to declared topology |
| Bounds and transforms | Compute min/max from all vertices independently; transformed bounds include all transformed corners; compare composition to sequential transforms; test negative scale and identity |
| Procedural seeded layout | Fixed-seed determinism; stable chunk/shared-edge generation; finite coordinates; bounded growth; pairwise clearance via slow reference for small scenes |
| Material map sampling | Constant-input invariance; legal channel ranges; matching edge strips; normals near unit length after decoding; independent linear/sRGB conversions |
| Placement and collision | Nonnegative distance; symmetry where applicable; ground contact within tolerance; edge/corner intersection and separated cases |
| Shallow-water visual simulation | Nonnegative depth, explicit boundary flux accounting; conservation where the model requires it; stable time step checked for the chosen discretization |
| Tiling / compositing | Pixel-equivalence to a small untiled render where deterministic; complete coverage, no hidden overlaps, explicit crop bounds and seam comparisons |

Use random/property inputs but record deterministic failing seeds; include
degenerate, extreme, negative, zero, empty, singleton, boundary and
large-magnitude cases. Float comparisons use justified absolute and relative
tolerance, not visually judged equality. Do not promise that implementing the
test list itself proves correctness.

## Build graph and timing discipline

Use a directed acyclic graph of independently named stages. Fingerprint all
declared source content, inputs, configuration, tool version and relevant
environment. Cache only successful outputs with validated manifests. Reject
stale outputs: compare actual content fingerprints, not simply timestamps
or whether the output path already exists. Require a failed stage to retain
its stderr and return code. A missing log is a workflow defect.

Use isolated workers with disjoint output paths. Record a small baseline and
then compare candidate implementations against identical inputs and quality
requirements. Benchmark cold, warm, changed input and failed-input cases.
Record command, tool version, CPU/GPU and RAM, worker count, median,
dispersion and complete elapsed time including transfer and parse costs.
Require equivalent output before admitting faster candidates. Keep slower
and failed runs for future diagnosis.

Blood should orchestrate or implement native math when supported, not
pretend to replace a tested shader compiler, renderer, image model, asset
importer or runtime engine. Include the simplest independently correct fallback.
See [BLOOD.md](BLOOD.md) and [DEV-TOOLS.md](DEV-TOOLS.md) for the current
reviewed toolchain, and the current repository test receipts for this
release's actual checks.
