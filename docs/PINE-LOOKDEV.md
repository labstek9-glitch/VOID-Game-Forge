# Reference-led pine prototype (V0.4)

This optional lane creates actual editable meshes and procedural shaders; it is not a photo, AI-image backdrop, scan, or required style. No private reference is redistributed.

```sh
python3 tools/pine_quality.py --out build/pine-branch-audit.json
python3 tools/verify.py --node --blood vm
blender -b --python examples/check_pine_materials.py
blender -b -t 6 --python examples/pine_lookdev.py -- --out build/pine --width 960 --height 648 --samples 48 --save-blend
# Alternate camera; deliberately use a new output directory.
blender -b -t 6 --python examples/pine_lookdev.py -- --out build/pine-alt --width 960 --height 648 --samples 48 --alternate
```

The renderer requires Blender Cycles CPU. OpenImageDenoise is optional, not assumed: the initial render failed on this Blender build when CPU denoising was enabled. The next attempt ran with denoising disabled. Keep the initial assets and receipts as a baseline. The 960×648, 64-sample sparse baseline used 19,000 needles, 590,944 triangles, 4.138 s scene setup and 34.084 s CPU-render wall time. Its visual result was rejected: needles too thin in frame, conspicuous bare rods, flat background and unnatural repeating branch appearance.

## What is reusable

- Deterministic metre-scale parent/secondary shoots, paired curved tapered needle meshes, physically attached roots; configurable LOD.
- Bark, twig and separate needle shaders with longitudinal relief, roughness and approximate thin-leaf translucency. The scene uses local object coordinates, so the needle shader grooves are not aligned separately to every individual strand; UV mapping is a follow-up.
- A separate Blood 0.0.28 VM centerline generator with an independent geometry oracle; not yet wired to this Python mesh generator or proven native.
- Proxy analysis of actual generated needle centerlines, rather than made-up measurements. For the seed-25, 1.4 m test branch and two projections, mid coverage differences were −2.71 and −2.34 percentage points, far −5.08 and −3.86. Maximum relative axis extent differences were 6.18% (mid) and 11.63% (far). All four selected proxy gates passed. These are approximate capsules, not pixel or game-frame measurements.
- An explicit first-pass workflow with a user-facing brief, internal revisions, compatible material/engine choices, comparison views and fail-closed promotion.

This is geometry tooling, not a guarantee of one-shot photo match. Exact species, needle measurements and camera parameters were not known. The current example is an offline proof; target-game exports, actual alternate light/view and runtime budget are separate gates. The optional alternate camera is implemented but should not be reported as independently verified until actually rendered.

## Iteration evidence

A denser close-camera variant used 46,400 needles, 1,403,312 triangles, 48 samples, 10.204 s setup and 84.012 s CPU rendering at the same 960×648 output size. The independent reviewer rejected photo-level quality: dense green clumps were too opaque, foliage lacked distinct highlights, and support branches resembled parallel rungs. This prompted the current variant's irregular branch angles and spacing, reduced density, closer camera, and brighter side and canopy light. No speedup follows from this comparison (scene and samples changed).

The current source produced a 960×648, 40-sample render with 28,720 needles and 871,248 triangles, 6.404 s setup and 65.024 s CPU render wall time. The revised composition has more visible stems, depth and needle separation, but is too bright, noisy and pale, the needles still read partly as hairs, and the bark relief needs work. Photo-level promotion is **HOLD** (known visual defects; alternate light, alternate view and game integration not verified). The current source and report are reusable, but this image is not an approved hero asset. Next: thicker, individually shaded tapered needle profiles and calibrated exposure/backlighting; a supported denoiser or higher sample budget; irregular whorl branch junctions and multi-scale plate bark; independently compare close and alternate views before full-resolution promotion.
