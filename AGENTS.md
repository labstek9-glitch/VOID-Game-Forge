# VOID Game Forge agent contract

This is a public, engine-agnostic toolkit; not a finished game engine or proprietary asset pack.

- Read README.md, docs/AGENT-QUICKSTART.md, docs/GRAPHICS-QUALITY.md, docs/BLOOD.md, and skills/game-forge/SKILL.md before changes. For a visual improvement request, read docs/EXISTING-GAME-UPGRADE.md and skills/visual-upgrade/SKILL.md, then choose only the relevant lanes.
- Use one worktree/branch or local staging directory per contributor. Independent reviewers must not modify the implementation they review.
- Preserve existing engine, existing world/gameplay, and the chosen visual style. Do not force procedural generation, photorealism, or Game Forge rendering into the user’s game; use only relevant capabilities. Preserve baseline assets before modifying anything. Do not silently replace quality assets or change gameplay during visual work.
- Prefer deterministic, portable, bounded code; Blood when installed and proven for the kernel; use the fastest correct implementation after measurement. The portable reference stays.
- For actual 3D production assets and scenes, local Blender verification **is mandatory**: preflight Blender on the authorized machine, open/import the actual candidate, audit scale/topology/materials and dependencies, perform only opt-in/diagnosed cleanup on a separate copy, produce a real CPU render, inspect its images and export/reimport. Run the reviewed `tools/blender_gate.py` per docs/AGENT-QUICKSTART.md. Target-engine validation remains separate and required for a gameplay deliverable. Missing required Blender evidence is HOLD; pure 2D/nongeometry tasks may explicitly mark this gate N/A.
- Run `python3 -m unittest discover -s tests -v`, `python3 blood/test_reference.py`, and relevant engine checks from the module docs. Record actual failures and timings.
- Do not install globally without explicit approval. Inspect dependencies and pin releases/hashes. Never commit API tokens, local environment data, private assets, model weights, personal photos, proprietary third-party content or conversation transcripts.
- Keep art proofs separate from actual geometry and game screenshots. Do not claim 4K, photorealism, 60 FPS, universal support, or speed multipliers without actual evidence.
- Use docs/CLAUDE-IMPORT.md to contribute external agent work with provenance and approval. Avoid unnecessary dependencies.

For optional verification tooling, use `docs/DEV-TOOLS.md`; install only the reviewed platform lock with permission, using a project-local environment. The baseline test suite remains required.

For a supplied reference and high first-pass quality, read docs/FIRST-PASS-QUALITY.md and skills/reference-to-asset/SKILL.md. Produce editable assets, preserve physical scale, and run independent visual checks before presenting the result. Report HOLD when the actual render misses the reference.
