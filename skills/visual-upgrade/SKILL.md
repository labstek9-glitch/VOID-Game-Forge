---
name: visual-upgrade
description: Improve an existing hand-built or procedural game, room, asset, or scene without replacing its engine or design. Use when fixing graphics regressions, requesting distinct art styles, improving realism or stylization, or optimizing rendering with visual fidelity.
---

# Existing game visual upgrade

1. Read the existing project's source, engine version, platform constraints, asset license and art brief. Locate the actual rendered scene; capture the current scene and a small representative camera route. Keep a frozen baseline and protect working mechanics and original art.
2. Choose a style route from [the existing-game upgrade guide](../../docs/EXISTING-GAME-UPGRADE.md). Photoreal, stylized 3D, low-poly, pixel art and hybrid are separate options, not a quality ladder. If the user wants multiple styles, maintain independent variants with their own palettes, shaders, models and acceptance tests; do not merge unrelated visual identities.
3. Diagnose by asset or subsystem, not just by screenshot: framing, proportion, silhouette, geometry/normals, materials, scale/contact, lighting, animation, import, and runtime bottlenecks. Record evidence and select the smallest change that addresses the observed cause. Rooms and authored layouts don't require terrain generation.
4. Use `python3 tools/doctor.py` to inspect available tools. For relevant GLBs, use `python3 forge.py glb path/to/asset.glb` for container/metadata screening only, then full validation and target-engine reimport. Optional Blood geometry kernels require the pinned preflight and tested reference fallback; do not rewrite art/render systems into Blood just because it is available.
5. Keep source assets and each target-device tier separately. Bring in only reviewed, licensed contributions using [the Claude import workflow](../../docs/CLAUDE-IMPORT.md). Borrow methods and strongest proven components, not entire private projects or incompatible assets.
6. Generate a low-cost proof, compare matching before/after cameras and lights, then inspect macro/close views, normal view, alternate lighting and actual engine motion. Pixel-art checks include filtering, atlas bleed and subpixel jitter. Stylized checks include deliberate silhouette, palette and readability. Photoreal checks include scale, reflectance/roughness, natural variation, contacts and shadows.
7. Profile the actual workload at matching resolution, target settings, camera path and hardware. Record frame-time distribution, draw calls/visible geometry, memory and build/export/render time where measurable. Change one factor at a time where possible. If a candidate regresses visual intent, controls, collision, save state or performance budget, retain baseline and report the failure.
8. Deliver the upgraded version, side-by-side actual captures, reproducible commands, scoped evidence, known limits and rollback. Do not present generated concept images or offline teaser renders as actual engine output.

No new world, engine, asset package, paid service, or heavy render is implied by this workflow.
