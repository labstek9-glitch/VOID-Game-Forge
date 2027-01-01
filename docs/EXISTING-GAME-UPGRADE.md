# Upgrade any existing game's graphics, one part at a time

This route is for a game that already exists: an authored bedroom, tiny level, an open-world map, a hand-drawn 2D game, or a procedural landscape. Keep the engine, gameplay, layout and visual identity unless a requested change explicitly includes them. The included Forge terrain and Godot samples are optional tools, never prerequisites.

## 1. Freeze the baseline

Create an independent review branch or copy. Save the current working source and asset versions, the engine version, platform and quality profile. Record a reproducible camera/character route and a few actual screenshots: normal gameplay view, close detail, a wide view and an alternate light if appropriate. Save the relevant scene/asset IDs, settings, seeds, transforms, and frame times. Preserve the player's controls, collisions, progression, spawn locations, save data and interactions.

If more than one art direction is requested, keep separate variants (e.g. **photoreal A**, **stylized 3D B**, **pixel-art C**), not a blended render or a single forced style.

## 2. Choose the style route

A higher polygon count, more physically realistic materials, and longer render time are not automatically better. Quality means meeting the selected visual and gameplay brief.

| Style | Prioritize | Inspect and test |
|---|---|---|
| Photoreal or realistic | Physical-scale geometry, lifelike proportions, natural imperfections, material maps with measured scale, calibrated exposure and credible contact shadows | Silhouette and close-ups, lighting changes, texture repetition, material seams, floor/object contact, believable motion |
| Stylized 3D / cartoon | Recognizable shapes, deliberate proportion and exaggeration, consistent palette, readable materials and lighting; strong visual hierarchy | Character expressions and silhouettes at gameplay distance, contrast, shader consistency, readability against the background |
| Low-poly / flat-shaded | Deliberate facet shapes and color blocks; intentional mesh density, coherent normals, clear silhouettes | Flat/smooth shading boundaries, camera silhouettes, color distribution, LOD pops and unintended geometry cracks |
| Pixel art / 2D | Deliberate sprite resolution and palette, crisp nearest-neighbor or chosen sampling, atlas padding, tile continuity, consistent animation timing | Integer and intended non-integer scaling, camera jitter, texture bleeding, transparent edges, collision and readable sprite poses |
| Hand-painted / illustrative | Authored brushwork or textures, cohesive palette, prescribed shading/line treatment; consistency between environment and character | Texture/brush density at target size, intentional contrast, outline behavior, consistent asset style; no forced PBR |
| Hybrid / cinematic | Explicit style rules for each layer (e.g. stylized characters in a realistic world), coherent compositing and camera/lighting choices | Cross-layer color, exposure, shadows, scale, depth order, occlusion and consistency |

A pixel-art project may not need 3D tools at all; a photoreal room may not need generation or terrain kernels. Do not apply the wrong lane merely because it exists.

## 3. Diagnose the visible problems

Audit the scene in passes. For every item, log `asset/scene ID → observed defect → likely cause → single candidate fix → comparison → outcome`.

| Layer | Questions |
|---|---|
| Layout and composition | Are entrances, dimensions, props, terrain or framing wrong? Is the intended route still navigable? Preserve authored anchors. |
| Mesh and silhouette | Is shape recognizable from multiple angles? Are normals broken, surface triangles degenerate, proportions off, contacts floating or cut away at LOD? |
| Surface and color | Are textures stretching/repeating? Are maps or palette wrong? Is the material scale believable for its style? Does relief look inflated or too coarse? |
| Lighting and camera | Wrong sun/shadow direction, clipped highlights, light leaks, crushed darks, wrong fog, exposure, angle or camera FOV? Does the actual game camera show the intended detail? |
| Animation and interactions | Foot sliding, clipping, stiff poses, wrong pivots, inconsistent motion, broken collisions or door triggers? Test actual playable state, not a still. |
| Import/export | Missing textures, gamma issues, wrong coordinate handedness, scale/pivot errors, rig clips lost, shader unsupported by runtime? |
| Performance | CPU/GPU bottleneck, fill-rate, shadow costs, draw calls, streaming stutter, shader compilation, oversized textures, memory or payload? Profile before replacing anything. |

### A room upgrade example

Keep the existing room footprint, doors and furniture placements as anchors.

1. Verify dimensions, floor level, doorway, window and furniture proportions in the target engine's units. For authored levels, respect the designed path and interaction clearance.
2. Inspect the wall/floor joins, furniture feet, mattress/cushions, cloth hems and rug strands. Fix a floating mesh or material scale at its source, instead of hiding it behind a camera.
3. For realism, use surfaces with coherent UV scale and believable reflectance. For stylization, preserve deliberate shapes/tones. Do not impose photo-derived maps on a hand-painted bedroom.
4. Check daylight/window direction, indoor fill, emissive fixtures, nighttime lighting and shadow contact. Evaluate a normal gameplay view before spending time on an offline macro render.
5. Verify door interaction, collision, UI and character movement still work. Then profile before and after on the actual target renderer.
6. Preserve the winning fixes in a new version; record rejected candidates. A better bed does not justify replacing the whole room.

## 4. Run only the relevant Forge tools

From the Forge repository root, inspect tool availability before using an optional lane:

```sh
python3 tools/doctor.py
python3 tools/verify.py
```

For a production 3D asset or scene, the mandatory local Blender gate is in [agent quickstart](AGENT-QUICKSTART.md). Audit and carefully clean only a copy, render the actual candidate on CPU, then reimport into the target engine. Maintain authored scale/layout and do not replace the engine. Blender is N/A only for truly inapplicable nongeometry/2D work.

For an existing GLB asset (replace the path with the actual asset):

```sh
python3 forge.py glb path/to/asset.glb
```

That checks container/metadata structure; it is not a full glTF or mesh validator. Independently use a full validator and reimport the result into your game to inspect transforms, materials, rigging and animations.

For a procedural world using the provided Python terrain primitives, run their exactness tests and a paired workload benchmark:

```sh
python3 forge.py seams --seed 42 --cx -2 --cz 0 --cells 32
python3 forge.py benchmark --seed 9 --cx -1 --cz 2 --cells 64 --repeats 7
python3 forge.py lod 18 10 20 40 --previous 1 --hysteresis 2
```

These commands test Forge's own implementation, not unknown project terrain or the game's FPS. Adapt checks to the actual code only if that lane fits. Existing authored rooms or sprite games should skip terrain generation.

For an optional rendering **study**, not a current scene or a target-game patch:

```sh
blender -b -t 4 --python examples/render_study.py -- --out build/visual-proof --width 640 --height 360 --samples 12 --lighting day
python3 forge.py glb build/visual-proof/study.glb
```

The standalone Blender script initializes a new scene. Never run it as a replacement operation against the working project. Procedural material export may need baking; an offline render is not target-runtime evidence.

For offline 4K planning after a smaller proof passes:

```sh
python3 tools/render_tiles.py --width 3840 --height 2160 --tile-width 960 --tile-height 540
```

This prints an exact tile plan, not a render. It does not imply that 4K gameplay is supported. For compatible native numerical work, follow [the Blood lane](BLOOD.md), preserve a tested reference, and only call a candidate faster when equivalent-work measurements support it.

When importing tools or asset pipelines from Claude, use [the Claude import workflow](CLAUDE-IMPORT.md) and [the contribution rules](../CONTRIBUTING.md). Keep provenance, rights, versions, tests and performance evidence; avoid copying entire chats, accounts, private models or project files into the public toolkit.

## 5. Compare quality and speed fairly

Capture the exact same camera path and scene state at the same resolution, render scale, lighting, shadow settings, exposure, quality preset, device and engine version. Compare source asset counts/size and memory/device data separately from FPS. Warm up each version, alternate baseline and candidate runs, record raw timings, and report median plus tail frame time (e.g. p95 or p99) if enough samples exist. Include loading/streaming costs and memory, not just average FPS. If the design change intentionally moves a camera or light, include matched diagnostic captures in addition to new artistic views.

Inspect at least a normal play view and a close view. Evaluate actual game behavior to catch aliasing, LOD transitions, animation jitter, texture shimmer, occlusion, latency and controls. For 2D games, check sampling and zoom transitions. For 3D, inspect a second angle and different lighting where meaningful.

### Release checklist

| Gate | Evidence |
|---|---|
| Style | Actual paired captures meet the selected visual brief; reviewer explains specific improvements and remaining defects |
| Function | Same required interactions, collisions, controls, save/loading and gameplay checks pass |
| Assets | Correct transforms, scale, materials, provenance, license, export/reimport and texture/mesh tier |
| Performance | Measured equivalent-workload budget meets target or documented trade-off is explicitly accepted |
| Rollback | Original version and asset manifests preserved; candidate can be reverted cleanly |

A prettier still with poorer gameplay is a regression; a faster kernel with no visible target-game benefit is only a kernel improvement. Reject or hold a candidate that fails its chosen gate. Deliver the improved scene plus proof and known limitations, not a claim that every possible game has been optimized.

## Optional authored room helpers

The scene audit accepts explicit world-space Y-up metre AABB metadata. Split larger
scenes into bounded review groups (up to 512 objects, 128 clearance zones,
8,192 overlap exemptions, 4 MiB JSON). It is not a navmesh, visual review, mesh
collision or accessibility/code-compliance test.

```sh
python3 tools/scene_audit.py examples/room-layout.json
python3 tools/texture_quality.py path/to/tileable-material.png
```

The separate hand-authored Blender room study creates basic and detailed tiers
at the same camera and room dimensions. Run each command in a **fresh background
Blender process**, never inside an open production scene (the script resets its
own scene). Choose a fresh output directory. It is separate from the JSON
layout audit example, with its own Z-up scene and dimensions. The detail variant
adds material variation, bevels, plank joints, cushions, frames, drawer pulls and
a warm light; this is a combined look-development demonstration, not a matched
single-variable experiment, photo-realism proof, or faster rendering claim.

```sh
blender -b -t 4 --python examples/room_lookdev.py -- --out build/room-study --tier basic
blender -b -t 4 --python examples/room_lookdev.py -- --out build/room-study --tier detail
```

For round props like columns or bowls use [profile geometry](PROP-GEOMETRY.md);
these are optional manually specified profiles, not an imposed generator.
