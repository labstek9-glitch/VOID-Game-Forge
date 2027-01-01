# Graphics quality: production playbook

Use the project’s chosen visual language: realistic, stylized, pixel art, low-poly or another requested style. The quality standard is coherent shape, scale, material and lighting appropriate to that style. Do not replace existing layouts, assets or gameplay simply to use a toolkit feature. More polygons or more render time alone do not improve realism. The following methods are reusable across engines; tool availability and exact validation vary.

| Stage | Technique | Evidence required |
|---|---|---|
| Reference & composition | Multiple views; measure real proportions, metres, camera FOV, exposure and light directions | Reference rights + layout anchors |
| Geometry | Sculpted/fractured rocks, tapered grass blades, asymmetrical tree branches, root contact; do not use a smooth blob where anatomy matters | Close/side/silhouette, mesh bounds, normals, watertightness where needed |
| Materials | Separate base color from illumination, roughness, normal, displacement/AO; seams small relative to interior; avoid repeated crops | PBR channels + repeated-tile closeups, alternate light |
| Ground & water | Continuous world-space height field, deterministic chunks, seam normals, banks, wetted contact, appropriate flow/roughness | Shared border equality; coast/runoff and contact checks |
| Vegetation | Physical trunk/leaf scale, density variation, instanced meshes, visible silhouettes at each LOD | Backlit and cloudy closeups; alpha overdraw and triangle costs |
| Characters | Correct proportions, independent eye/lid/teeth/skin/hair/cloth; rig with grounded feet and motion tests | Turnaround, neutral and expressions, walk/run with foot sliding metric |
| Lighting | Directional sun/sky, indirect lighting, contact shadows, fog and calibrated exposure | Same camera and geometry under three lights |
| Optimization | Frustum culling, chunk streaming, screen-error LOD, instancing, texture compression, persistent asset cache; schedule work off main thread as appropriate | Paired exact/correct output and real frame-time percentiles |
| Export | GLB container check, full validator, reimport in target engine; FBX when target requires it | File hash, textures/materials, transform/rig/clip review |
| Visual gate | Review wide shot, macro detail, alternate light, wireframe; compare with baseline | Actual renders, independent review, reject if quality regresses |

## Required local 3D quality gate

For 3D production work, verify the actual candidate in local Blender with auto-execution disabled, geometry/material/scale inspection, carefully scoped cleanup only on a preserved copy, actual CPU render and export reimport. Follow [the agent quickstart](AGENT-QUICKSTART.md) and retain receipts. This does not mandate Blender as the gameplay engine or prove target-device frame rate, rig correctness or visual fidelity without separate checks.

## Mesh and material handoff

Generate/edit physically scaled meshes and textures in a source layer. Keep original high quality and create game/mobile tiers independently; store decimation/LOD error, silhouette, payload size and texture resolution. Texture bake procedural shaders before GLB export if the destination cannot evaluate them. Verify every tier in the receiving renderer, not simply in Blender. Alpha-heavy foliage can be slower than higher triangle opaque meshes. Measure draw calls, GPU and CPU times, and 95th percentile stalls separately.

## Render budget

Start with a 480p or smaller proof. Tune composition and materials. Increase samples and resolution only after the proof passes. For offline native 4K, use bounded non-overlapping tiles with exact pixel coordinates and seeded sampling; verify tile size and hashes, seam continuity, full resolution and color settings before final assembly. Compare equivalent samples and image quality. A tiled render may use less peak memory but overhead may make it slower. Do not imply tiling improves realism by itself.

## Actual included study

`examples/render_study.py` constructs original geometry, noise-based materials, grass and rocks in Blender, exports a GLB and renders on CPU. It is a small reproducibility demo, not a claim of photographic realism. Blender's procedural materials need baking before runtime GLB use. A build without OpenImageDenoise must render without --denoise. The demo does not depend on downloaded assets.

## Independent acceptance

For each candidate retain before/after captures, physical bounds, triangle count, file SHA256, build/render wall time, peak RSS if measured, and target device profile. Report unsupported GPU/native engine tests as untested. Never merge a prettier screenshot that breaks saved state, movement, input, or frame-time budget.
