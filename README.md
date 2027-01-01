# VOID Game Forge

Open, portable game-development toolkit: CPU-first procedural worlds, graphics workflows, Blood primitives, asset verification, agent handoffs and evidence-driven improvement.

This is the **V0.5 foundation**, not a complete engine or a photorealistic AAA game. Procedural chunks are an optional lane, never a requirement. Keep hand-authored levels, existing mechanics, engines and chosen art styles unless a change is explicitly requested. It contains working standalone tools and an original Godot playground. The base toolkit uses Python's standard library; optional Node, Blood and Godot lanes execute actual work when installed. Blender is required for production 3D validation, and optional when unrelated to the task.

## Quick start

```sh
git clone https://github.com/labstek9-glitch/VOID-Game-Forge.git
cd VOID-Game-Forge
python3 tools/doctor.py
python3 tools/verify.py
python3 forge.py terrain --seed 42 --cx -2 --cz 0 --cells 32 --output terrain.obj
python3 forge.py seams --seed 42 --cx -2 --cz 0 --cells 32
python3 forge.py benchmark --seed 9 --cx -1 --cz 2 --cells 64 --repeats 7
```

Python 3.12+ recommended. Node 20+ runs the migrated CPU-render/isosurface regression suites. To require them: `python3 tools/verify.py --node`.

| Module | What you can use now |
|---|---|
| `forge.py` | Deterministic terrain grids, adjacent chunk seam tests, OBJ export, conservative plane culling, LOD hysteresis, metadata-only GLB check and exact-output benchmark |
| `legacy/` | Generalized terrain isosurface extraction and reference CPU rasterizer, synthetic tests |
| `blood/` | Blood signed chunk coordinates, interval/AABB checks and distance LOD with independent Python reference |
| `tools/render_tiles.py` | Exact offline tile plans and integer sample budgets |
| `examples/render_study.py` | Original procedural Blender geometry/materials, GLB export and real CPU render |
| `adapters/godot/` | Playable streamed 3D terrain starter, movement/jump/orbit, engine smoke check |
| `tools/scene_audit.py` | Optional hand-authored scene layout/clearance/floor-contact audit using declared metre AABBs |
| `tools/texture_quality.py` | Read-only texture boundary/tiling diagnostics, optional PNG support |
| `tools/prop_geometry.py` | Profile-based prop mesh tool, welded poles, UV seams, OBJ |
| `examples/room_lookdev.py` | Matched-camera authored room basic/detail render study |
| `tools/pine_geometry.py`, `tools/pine_quality.py` | Optional real needle-and-twig geometry, three LODs and approximate two-view quantitative checks |
| `examples/pine_lookdev.py` | Editable Blender CPU pine close-up, layered materials and actual render receipts |
| `tools/blender_gate.py` | Required local proof for 3D production: actual Blender audit and CPU render; optional exact-duplicate cleanup on a copy |
| `tools/animation_track.py` | Seekable scalar animation tracks with exact knots, hold, smooth and settle easing; [validation](docs/HISTORY-ANIMATION.md) |
| `tools/intake_check.py` | Local review of staged contributions and ZIPs, hashes, provenance and common hazard checks |
| `skills/game-forge/`, `AGENTS.md`, `CLAUDE.md` | Agent-compatible reproducible workflow and quality rules |

## Equip any coding agent (including Claude or Codex)

Start with [the universal agent quickstart](docs/AGENT-QUICKSTART.md), [agent bootstrap skill](skills/agent-bootstrap/SKILL.md), and [local Blender gate](docs/BLENDER-LOCAL-GATE.md). For actual 3D production assets/scenes, **local Blender QA, copy-only cleanup when needed, and actual CPU-render evidence are mandatory**. The target game engine does not change.

```sh
python3 tools/blender_gate.py --input path/to/reviewed_asset.glb --out build/blender-gate --samples 16 --width 640 --height 480
```

The Blender gate is a real candidate import/audit/render proof, not a full production, visual, rig, or target-engine certification by itself. Review the receipts and actual image, verify export/reimport separately, and run the actual engine when required. If Blender is not available on the authorized host, follow the approved local installation path in the quickstart or label the 3D gate HOLD. Never run unreviewed imported scripts. For pure 2D/nongeometry tasks Blender can be N/A.

## Blood setup (optional, verified pin)

```sh
python3 tools/blood_preflight.py --plan
# Download the exact reviewed official archive; see docs/BLOOD.md.
python3 tools/blood_preflight.py --install /path/to/the-pinned-archive
python3 tools/verify.py --blood vm --node
```

Blood 0.0.28 was installed locally and its actual VM suite passed 6/6. Native requires a supported Clang/LLVM; the current host lacked it. No claim of native-speed superiority. Use the isolated install instructions in [Blood lane](docs/BLOOD.md).

## Real game engine and renderer

```sh
godot --path adapters/godot
godot --headless --path adapters/godot -- --smoke
blender -b -t 4 --python examples/render_study.py -- --out build/study --width 768 --height 432 --samples 64
python3 forge.py glb build/study/study.glb
python3 tools/render_tiles.py --width 3840 --height 2160 --tile-width 960 --tile-height 540
```

WASD movement, Q/E orbit, space jump in Godot terrain demo. The demo deliberately uses simple art and a synchronous streaming baseline, not photorealism or measured device FPS. Blender example uses CPU Cycles; if Blender supports OpenImageDenoise you may choose `--denoise`. Procedural shader baking and full target engine validation remain separate tasks.

## Graphics quality + reusable skills

- [Reference-to-asset first-pass workflow](docs/FIRST-PASS-QUALITY.md) and [agent skill](skills/reference-to-asset/SKILL.md): one brief, internal iteration, independent render checks; no guarantee of photo parity.
- [Pine lookdev](docs/PINE-LOOKDEV.md), [Blood pine layout](docs/BLOOD-PINE.md): optional reusable tree detail lane, not a requirement for any game.

- [Existing-game visual upgrades](docs/EXISTING-GAME-UPGRADE.md): style-neutral asset-by-asset workflow, no forced generation.
- [Visual upgrade skill](skills/visual-upgrade/SKILL.md): opt-in specialist workflow.
- [Texture diagnostics](docs/TEXTURE-QUALITY.md) and [profile geometry](docs/PROP-GEOMETRY.md).
- [Graphics and asset pipeline](docs/GRAPHICS-QUALITY.md): physically scaled shapes, PBR material layers, grass/trees/rocks, character grounding, lighting, LOD, exports, 4K tile budget and visual gates.
- [Engine and genre matrix](docs/ENGINE-MATRIX.md): Godot, Web, Roblox, Unity, Unreal, 2D, mobile and other targets with clear validation boundaries.
- [Tool catalog](docs/TOOL-CATALOG.md): trusted upstream candidates and explicit installation admission.
- [Optional development tools](docs/DEV-TOOLS.md): isolated hash-locked Ruff, coverage, CMake and Ninja; tested setup and additional candidates.
- [Measured evidence](evidence/README.md): exact reference workloads and limitations.
- [Agent skill](skills/game-forge/SKILL.md) and [contributor guide](CONTRIBUTING.md): common workflow across Codex, Claude Code and other coding agents.

## Existing-game look development

![Original authored room basic versus detail study](evidence/room-comparison.jpg)

Same composition and furniture anchors; the detail variant adds edge bevels, textile relief, plank joints, small props, frame and drawer pull geometry and a warm supplemental light. This is a stylized illustrative 3D study, not photoreal or automatic improvement of an arbitrary scene.

## V0.5 verification evidence

The integrated suite passed 112 Python unit tests (plus 7 independent Blood reference cases), 9 Blood VM checks, 60,096 Node isosurface checks, 41 software rasterizer checks and 22 topology checks. The local Blender gate includes actual Cycles CPU renders. The imported compact archive was independently restored and verified (1,680 files, 8 reconstructed large assets), without executing imported scripts. The original archives and private reference assets are not redistributed here. See [intake receipt](evidence/claude-intake-initial.json).

## Earlier baseline evidence

79 core Python tests + 7 Blood Python reference tests, 6 genuine Blood VM tests, 60,096 terrain, 41 CPU rasterizer and 22 mesh topology assertions, Godot headless scene smoke, Blender Cycles CPU render and GLB reimport passed. The 64-cell terrain benchmark measured 6.115× faster median generation on the same exact grid. This is not an overall game FPS multiplier.

## Historical recovery

- [Archive recovery index](docs/HISTORY-INDEX.md): reviewed historical projects, engineering receipts and remaining migration boundaries.
- New generic tools: [path sweep](tools/path_sweep.py), [UV density](tools/uv_density.py), [mesh topology](legacy/mesh-topology.mjs), [spatial pairs](tools/spatial_pairs.py). The spatial sweep measured 17.68× faster on one exact sparse synthetic fixture and slower on the dense fixture; [full results](docs/HISTORY-PERFORMANCE.md).

## Bring in Claude's existing work

Use [Claude Import](docs/CLAUDE-IMPORT.md) to copy a complete export prompt into the active Claude Code project, produce a self-contained ZIP with tests and provenance, and review it with `tools/intake_check.py`. No GitHub connection needed in Claude. A scoped pull request can be made by the maintainer after review. Public project; never include credentials, private models or unlicensed assets.

## License

Original code and documentation deliberately included in this repository are MIT-licensed; see [LICENSE](LICENSE). Third-party tools are external dependencies under their respective licenses and are not bundled. Contributions are reviewed for rights and provenance before publication.
