# Legacy-derived portable graphics kernels

These original numerical routines were extracted from prior owner-authored game development experiments and generalized for reuse. No scene assets, downloaded models, private data, engine vendor code or third-party files are included. These are CPU reference kernels, not a complete engine.

- `isosurface.mjs`: bounded marching tetrahedra, shared lattice diagonals, halo normals, separate geometry budgets. `test-isosurface.mjs` uses synthetic analytic sphere, plane, and tunnel fields, tests seam positions/normals and welded topology, exact repeats, and malformed input. Public adaptation constrains scales, texture phase precision, option types and finite float outputs.
- `software-renderer.mjs`: reference CPU triangle rasterizer with depth/owner buffer, view clipping, tiled binning, texture sampling, directional lighting, fog, and alpha cutoff. `test-software-renderer.mjs` uses synthetic squares and triangles only. Public adaptation adds finite numeric ranges, light/texture/material validation, preparation identity, and invalidates incomplete frames after draw failure.

Run with Node.js 20+ (standard library only):
```sh
node test-isosurface.mjs
node test-software-renderer.mjs
```

The rasterizer API is intended for trusted local game geometry; mesh arrays are borrowed, and must remain unchanged between preparation and frame completion. Never use it directly on arbitrary hostile inputs without a separate validated ingestion boundary. Framebuffer max 2,073,600 pixels; large permitted budgets may still require memory/time beyond small devices. The renderer is deliberately not a replacement for modern GPU PBR engines. Isosurface extraction is geometry only, not collision or terrain editing. The tests do not establish native engine FPS, mobile compatibility, complete visual fidelity or universal workload speedups.

## Mesh topology audit (optional)

`mesh-topology.mjs` adapts a historical owner-authored indexed mesh checker
with bounded input, strict numeric types and duplicate-face rejection. Use
`inspectMesh({positions,indices,normals,uvs,joints,weights,jointCount},
{requireClosed:true,maxTriangles:250000})` on prepared in-memory buffers.
Positions and indices are required; other data may be absent and reported
as UNKNOWN. Checks use an absolute twice-area tolerance of 1e-10 in input
units squared. This is not a full vertex-manifold, self-intersection, rig
motion or perceptual audit, nor a repair tool. Deliberately separate render
seam vertices may appear as open boundaries. Run `node legacy/test-mesh-topology.mjs`.
