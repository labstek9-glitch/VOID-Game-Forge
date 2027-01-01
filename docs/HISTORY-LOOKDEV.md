# Look-development lessons from prior production experiments

These are reusable engineering notes synthesized from earlier reported game, environment, character, prop, and renderer experiments. They deliberately exclude project source, private assets, conversations, identities and unverified third-party content. The numerical observations below are historical **reported** results, not independently reproduced by this document or a benchmark of Game Forge. Use the current repository's measured evidence for tested claims. A failed visual or runtime gate remains a failure even when a component test passes.

## 1. Build appearance from layers, not one shader

A reference-to-material workflow can produce useful texture candidates:

1. Choose an authorized source image; measure the physical area represented by a crop.
2. Isolate the material; avoid mixed crop contents such as nearby furniture, ceiling, reflections, or rug.
3. Treat super-resolution and estimated depth as hypotheses, not measured surface geometry. Reconstructed relief from a flat crop must not manufacture bulges.
4. Remove baked illumination where possible; keep base color, roughness, normal, displacement and occlusion separate. Use material-dependent relief limits and physical texture scale.
5. Make seamless tiles. Check the pixel-gradient discontinuity at every wrap seam against interior gradients, and inspect repetition across several tiles. A low seam metric alone cannot reveal identical repeated patches.
6. Render under at least two different lights and at normal gameplay distance plus a macro view. Check material colors, reflectance and relief against the original material category, not just the source photo's shadows.
7. Retain provenance, expected units, map channels/color space and exact map hashes. Bake only the supported channels for the target game engine, retaining the editable source.

Earlier attempts reported plausible-looking seams but repeated the same patch, accidentally sampled other materials, and inferred relief from flat areas. Fixing the sampler, crop boundaries and relief logic at the source was more reusable than manually retouching a single tile.

## 2. Environments and rooms: anchor before detail

- **Establish scale and layout.** Use floor level, door/window openings and wall corners as stable anchors. A perspective match from one image is approximate; check several views and measure known dimensions where available.
- **Masonry and flooring.** Lay out actual joints, trim edges and scale UVs in real scene units when the target style calls for realism. Do not deform structural slabs blindly during mobile decimation.
- **Furniture and cloth.** Keep seating and bedding volume intentional. Large-scale relief can make walls look carved or cushions inflated; preserve scale-specific roughness and fabric weave. Inspect garment/furniture intersections, seams, pockets, hems, and thin fabric layers.
- **Lighting.** Check actual sky/sun azimuth, window openings, fill, shadows, color temperature, and floor contact. Correct a mirrored sun, blown-out window or leaking light instead of compensating by repainting all materials.
- **Reuse the same geometry.** A strong test is to relight a scene at another time of day or orbit it without rebuilding the geometry. A single photographic-looking viewpoint is not evidence of an accurate 3D room.

Prior outdoor and interior studies reported that changing perspective, light direction, texture scale, and prop placement mattered more than rendering the first scene longer. They also exposed regressions after polygon reduction and asset reuse, so every export tier needs its own inspection.

## 3. Nature: individual believable shapes, placement and LOD

- Give rocks multi-scale shape variation and faceted or fractured silhouettes where appropriate, with non-repeating materials and measurable dimensions. Check from a low ground-level camera and a close-up, not just from above.
- Build trees from trunk taper, branches, root contact, varied foliage orientation and a recognizable canopy silhouette. Check shared instanced geometry references: attaching leaf objects to a second collection can silently remove instances from the first if ownership is handled incorrectly.
- Use grass blades with coherent scale, taper, bend, spread and density variation. Check close blades for oversized or straw-like artifacts after simplification. At distance, compare alpha-overdraw cost with geometry cost before choosing an impostor.
- For water and shorelines, use world-space heights, banks, wet/dry contacts, local flow and appropriate roughness. Inspect gutter or flood errors, rocks obscuring waterfalls, floating roots, ground cover and believable water reflections.
- Camera visibility matters: trees and tall grass can hide the intended subject; fog may obscure terrain or shift its color. Fix sightlines, atmosphere and contact before increasing sample count.
- On chunked maps use deterministic world coordinates, signed-floor chunk division, shared borders, matching normals/material sampling and bounded resident chunks. Test negative positions, seam normals, recreation and eviction. Geometry generation must not block the frame loop beyond its budget.

A prior forest study reported 2.6 million instances in its offline scene, but that does not prove those instances fit a real-time/mobile target. It required composition changes after initial renders. The transferable lesson is that density alone is not realism, optimization or playability.

## 4. Characters and moving props

### Human or creature

Separate skeleton, surface geometry, eyes/lids, mouth, hair, clothing and accessories. Establish a plausible neutral pose and choose accurate reference proportions or explicitly stylized proportions. Check all components under shared animation rather than assuming the static model will survive motion.

- Eye/lid, lip, hair and shallow fabric details should remain consistent with scene scale.
- Use the intended hair/strand gravity and thickness, not just more strands.
- Check garment collisions and maximum vertex displacement. A single escaping cloth vertex can spoil a whole shot. Check skin/cloth poke-through, neckline/shoulder topology and pockets under deformation.
- Compare pose changes, foot plant, stride, stop, turn and transition. An error measurable at a handful of sampled sole vertices is not a proof of continuous full-foot contact or no collision between triangles.
- Synchronize motion and render clocks before applying corrective clamps. Prior smoothing, stance anchoring and acceleration changes produced mixed results: reducing one sliding or penetration metric sometimes worsened transitions or motion appearance. Keep the old version until all important checks pass.

### Vehicle, moving furniture or mechanical prop

Model real geometry where visible: a coherent outer shell, cut-outs instead of solid filled apertures, glazing/cabin, separate rotating/moving components and proper pivots. Inspect wheel/door arch detail, lamp size and gaps from multiple angles, and verify target-engine motion/interaction. The same method applies to an authored toy/cart, stylized car or photoreal prop; geometry density follows target intent.

## 5. Rendering and export: maintain independent proofs

An earlier production workflow reported a pipeline with independent geometry and material generation, layout, simulation, scene instancing, lighting/camera, renderer, exports and verification stages. Its useful structure is a **dependency build graph**, not one huge monolithic generation:

| Stage | Preserve |
|---|---|
| Inputs | License, origin category, source checksum, units, intended style |
| Geometry | Seed, dimensions, topology/normal checks, transform and triangle/LOD record |
| Material | Albedo/base color, normal, roughness, displacement/AO channel conventions and repeat/scale inspection |
| Scene | Instance ownership, object IDs, transforms, camera/light setup |
| Render | Exact sample count, resolution, engine/color settings, start/end time, peak memory where available |
| Export | Game-engine tier, file hash, material/rig/animation support, actual reimport proof |
| Review | Before/after actual captures, known defects, independent acceptance and rollback |

When supported, render object ID, depth, normal, roughness and albedo passes separately or from a verified multilayer format. Validate their units, pixel alignment, channels and source geometry. A pass writer failure in one file reader led to separate pass rendering in a prior experiment; that fallback is practical but should be measured rather than assumed faster.

For long offline 4K jobs, design a bounded tile plan with explicit integer pixel bounds, exact coverage, per-tile hashes, known sampling/color settings and seam review. Check assembled dimensions and look for edge discontinuity. Preserve immutable completed tiles and recover from a known manifest rather than repeating everything. Offline 4K output is independent from real-time 4K FPS.

Prior art workflows used a compact Blood-oriented build graph to schedule steps, test native-compatible primitives, hash inputs and keep per-node logs. An important failure was that apparently successful/fast nodes lacked usable diagnostic output. Preserve child exit codes and stdout/stderr for build failures; cache/checkpoint reuse only after verifying inputs and outputs. Do not replace working engine APIs or video/image inference backends with a systems-language rewrite unless a relevant bounded kernel is independently verified.

## 6. Historical reported results: meaningful scope matters

The following production observations are illustrative. They come from earlier engineering status records, not from executable artifacts included with this document. Their environment and baseline may be unavailable for exact reproduction, so they should not be cited as current toolkit acceptance results.

| Observation | Proper interpretation |
|---|---|
| A high-detail rock study completed a reported 16-of-16-tile native 4K render in around 65 minutes. | Offline completion only. Longer CPU rendering, by itself, proves neither realism nor interactive 4K performance. |
| A separate tree study was checkpointed after 9 of 16 native tiles. | This is partial progress, not a completed render or final visual pass. |
| One defined software-rendering study submitted 78.46% fewer triangles with adaptive visibility than an all-near baseline. | A useful workload reduction in that scenario; not evidence of the same FPS gain on a real GPU, mobile, or another game. |
| A terrain query experiment reported 2.50× isolated speed, and an obstacle-query experiment around 5.66–6.10×. | Isolated source-query throughput improved; actual update median did not. No whole-game acceleration claim is justified. |
| Some near-foliage modes passed substantial geometry checks, yet a visual review found lighting/foliage regressions. | Numerical correctness is necessary but insufficient. Maintain light, silhouette, triangle cost and runtime checks together. |
| Animation corrections often lowered one penetration/drift metric and worsened others, including transition smoothness or stopping drift. | Reject single-metric optimization. Use matched motion fixtures, evaluate full behavior, and confirm visual acceptance. |

## 7. What is—and is not—transferred into Forge

The transferable techniques here are asset-level decomposition, proportion/scale checks, map synthesis and validation, deterministic layout, independent render quality gates, evidence-preserving build graphs, and conservative performance promotion. Historical reports do not grant permission to copy old assets, code, dependencies or model weights, and this note does not assert those components have been migrated.

Use [the existing-game workflow](EXISTING-GAME-UPGRADE.md) to route the appropriate techniques for the actual style and engine; use [the graphics-quality playbook](GRAPHICS-QUALITY.md) for production details and [the Blood lane](BLOOD.md) only for compatible numerical primitives. Review and import authorized implementation files using [the contribution workflow](CLAUDE-IMPORT.md).
