---
name: game-forge
description: Build and validate original games and assets using portable procedural geometry, CPU-first rendering and measurable optimization. Use for world generation, 2D/3D asset production, gameplay prototypes, graphics debugging, and engine-aware performance work.
---

# Game Forge workflow

1. Read repository AGENTS.md and docs/AGENT-QUICKSTART.md, choose target engine and device, record a small playable/visual acceptance test and time/asset budgets. Inspect existing source rather than replacing strong assets. Procedural terrain and Blood are optional capabilities, not mandatory architecture or art style. Local Blender verification and CPU render are mandatory gates for actual 3D production assets/scenes; they do not change the target engine.
2. Preflight tools using python3 tools/doctor.py. Blood is preferred for compatible numerical kernels only after its version and differential/native tests pass; Python/JS remain independent references. Do not force a rewrite.
3. Plan distinct lanes: gameplay, world/geometry, material/lighting, characters/animation, integration, independent critic. Keep one writer per file, one heavy renderer per constrained host, and one frozen baseline.
4. Build original assets at physical scale. Save seed, units, dimensions, triangle count, source/license, target LOD, lighting/camera, and exact file hash. Inspect meshes, normals, tangent/UV seams, texture maps and export/reimport.
5. For procedural chunk work, test deterministic shared borders including negative coordinates. For gameplay or streaming work, choose appropriate fixed-step, bounded catch-up, culling/LOD, spatial-budget and replay checks; do not introduce systems unrelated to the requested game.
6. For 3D, run local Blender on the actual candidate and retain the QA receipt, opt-in copy-only cleanup where needed, and actual CPU render. Follow docs/AGENT-QUICKSTART.md; missing required Blender proof is HOLD. For nongeometry/2D-only work record N/A if appropriate. Render at least close, wide, and alternate light. Compare actual captured frames with fixed settings and references; don't mistake a concept illustration for a game render. Verify all export tiers.
7. Evaluate the real workload against the strongest baseline with warm/cold measurements, equal inputs and outputs, and explicit uncertainty. A local kernel gain is not whole-game FPS. Keep failures and do not promote regressions.
8. Keep a separate review branch or local ZIP for incoming code. Follow docs/CLAUDE-IMPORT.md. Do not share private assets, credentials, user photos or private conversation history. Review upstream licenses and dependency hashes.
9. Publish only approved project-owned source, tests, public documentation and non-sensitive generated examples. Provide a working command, current status, measured result and known limitations.

No paid provider, network setup, computer permissions, or GPU can be assumed. Report unavailable paths and choose honest fallbacks.
