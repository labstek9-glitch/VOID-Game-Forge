# Historical geometry techniques and recovery boundary

This report records reusable techniques from the author's prior 3D tool and
scene projects, not a distribution of those private projects. The reviewed
materials cover a source-oriented asset pipeline, a woodland rendering
pipeline, chunk geometry and CPU rendering references, a native UI/asset
toolkit, and a large historical asset inventory. No private paths, archive
contents, personal references, source assets, model weights, or links are
included here.

## Reviewed technical lessons

| Technique | Evidence examined | Safe public route |
| --- | --- | --- |
| Local geometry authoring | Source-level Blender mesh generation, texture packing, UV smart projection and editable master + GLB export; backend has seven primitive recipes, not general neural 3D. Offline tests check planning, source syntax and absent-tool errors, not Blender render correctness. | Keep same scene; preserve the editable master, check UVs, export, import and compare. Do not vendor stylized recipes as mandatory design. |
| Measured scan asset QA | Historical release notes document a rejected waxy roughness/UV pass and a refined LOD. The reported 3,000-triangle LOD had meaningful UV overlap counts reduced from 14 to zero. This is historical documentation, not a new independent benchmark or automatic result on other models. | Check existing silhouettes, map scale, seams, roughness, collision and LOD separately; new assets need their own rights and provenance. |
| Curved mesh sweeps | Reviewed source uses a tangent-following orthogonal ring basis and explicit ring faces for curved branches. Duplicate points and degenerate projected axes were not rigorously guarded in the historical function. | Use the independently tested neutral path-sweep kernel in `tools/path_sweep.py` for user-chosen curves, cables, rails, trim and stylized/realistic geometry. |
| Hierarchical instancing | Historical scene notes rejected sparse repeated silhouettes and switched to a better existing set of linked variants; geometry counts were separately validated. Many millions of instances were measured in an offline scene, not demonstrated interactive frame rates. | Reuse linked meshes, isolate near/far detail, audit repeated patterns, measure runtime frame time separately. |
| Material and texture correction | Earlier documented pipeline distinguished color from non-color maps, inspected map scale and seams, checked drift and texture repetition. | `tools/texture_quality.py`, `tools/uv_density.py`, and explicit source-vs-candidate A/B. |
| Chunk isosurfaces and software rasterization | Original generic modules previously recovered and tested here against synthetic geometry and pixels. | `legacy/isosurface.mjs` and `legacy/software-renderer.mjs`; optional CPU references, not replacement for the game renderer. |
| UI and game asset kits | Historical release notes describe deterministic original textures and exported UV-textured props, but acknowledge their complete implementation is not synced to the reviewed source repository. | Do not claim missing complete code recovered; use verified current modules or explicitly import separately licensed generic files. |

## Archive inventory status

All 31 metadata shards of the historical archive were parsed read-only:
6,122 inventory entries total. A broad filename-and-extension heuristic
identified 68 potential 3D-related entries, including editable scenes,
generative tooling, geometry source packages, and large multipart archives.
This is a metadata search, **not** 68 verified code packages, and it does not
count all useful files. Release metadata verifies that some archives exist;
there was no extraction or validation of the historical binary contents in
this pass. Archive artifacts and sensitive/private provenance remain private.

To recover another historical function, use a local authorized archive copy,
verify recorded digest and size, safely extract into a scratch directory
without executing scripts, inspect actual source and per-file licenses, then
make a narrowly scoped public contribution of original generic code or an
original clean implementation. Test it on synthetic assets. Do not publish
a whole historical archive or assume an old repository description grants
redistribution rights.

No performance multiplier, graphics parity, or cross-engine compatibility
is inferred from these historical records.
