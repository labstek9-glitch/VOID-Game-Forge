# Executed release checks

Reproducible reference measurements on a Linux x86-64 development host, Python 3.12.16, Node v24.24.0, Blender 4.3.2 and Godot 4.8 stable. See actual raw timing samples in terrain-benchmark64.json. Timing includes computing the same complete grid seven times per implementation, interleaved with exact equality checks. Reference median 85.57 ms, cached median 13.99 ms, 6.115x isolated workload speedup for 4,225 vertices. No native-game FPS claim.

- 62/79 Python core tests (terrain/culling/GLB, safe intake, tile plan, scene audit, profile geometry and texture diagnostics).
- 7/7 Python Blood reference tests; 6/6 actual Blood VM tests, compiler check PASS and zero lint findings. Native path blocked by missing supported Clang; see docs/BLOOD.md.
- 60,096 terrain isosurface assertions and 41 CPU rasterizer assertions. Synthetic inputs only; runtime browser/GPU unverified.
- Godot actual headless scene smoke PASS: 204 seam points, 102 actual mesh seam values, negative chunks, teardown/reload; 25 active chunks, 289 vertices and 512 triangles per chunk. No rendered playback/FPS claim.
- Blender actual CPU study: 768×432, 64 samples, 32 mesh objects, 58,736 triangles. Build 0.663 s, render 20.234 s. Exported GLB 1,567,228 bytes and reimported into empty Blender scene, exact object/triangle count. Visual review: readable procedural rock and grass study, basic materials and sparse foliage still need refinement; not photoreal. No baked textures in GLB; runtime PBR parity unverified. Initial OIDN build failed because Blender lacked support; explicit opt-in denoising replaced implicit assumption. No performance comparison provided for the render.
- Authored room basic/detail CPU test, same 640×480 camera and 32 samples: 17→51 mesh objects, 6.910→9.439 seconds render. Detail adds bevels/materials/props/warm light. Combined visual example, no speedup or photoreal claim; standalone demo unrelated to scene audit JSON.
- All scripts and tests author-created or reviewed/generalized from owner-authored game experiments. No upstream binaries or personal assets included.

Raw measurements are illustrative of the tested host only. Reproduce on your hardware with the same inputs and record differences.

## V0.3 historical recovery

79 Python tests pass; the migrated mesh topology audit passes 22 fresh Node assertions, including invalid geometry, orientation and bounded input. The original spatial-pair module passes exact differential tests: sparse 512-box fixture 17.68× median improvement; dense fixture 0.637× (rejected). See [historical performance and raw trial timings](../docs/HISTORY-PERFORMANCE.md) and [scope of archive recovery](../docs/HISTORY-INDEX.md).

## V0.4 pine/detail lane

92 Python core tests, 7 separate Python Blood reference tests, 9 actual Blood VM tests, compiler check and zero lint findings passed. Node regressions also passed. Blender 4.3.2 instantiated six combinations of object/UV bark, twig and needle materials and rejected unsupported coordinate modes. The scope is shader graph construction, not runtime baking. The branch capsule measurements are in pine-branch-audit.json; sparse baseline render timing is in pine-sparse-baseline.json. See [pine proof and limitations](../docs/PINE-LOOKDEV.md).

The dense intermediate candidate and current close-up are recorded in pine-dense-candidate.json and pine-candidate-receipt.json. Current setup 6.404 s, render 65.024 s, 28,720 needles and 871,248 triangles; 960×648 at 40 samples. Photo-level HOLD, no 4K or runtime claim.
