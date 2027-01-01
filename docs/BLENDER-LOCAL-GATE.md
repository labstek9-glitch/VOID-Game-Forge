# Mandatory local Blender gate for 3D assets

When a task creates or changes a 3D asset, run this gate on the **actual produced asset**, using Blender installed on the machine doing the work (a user's local computer if requested/available). A native cloud-host result is not evidence of a user's phone or PC performance. If the target cannot run Blender, report **HOLD**; do not substitute a raster/mock image or claim a pass. Only reviewed inputs and the two trusted project scripts may be executed. For non-3D jobs, state why this gate is not applicable.

1. Preserve the baseline asset and declare expected world scale, materials, style and engine target. No install is automatic or global.
2. Use the Blender binary already installed; check its version. Build the editable asset with existing engine conventions. Do not optimize by discarding artistic detail silently.
3. Run the gate on an explicitly chosen, reviewed file in a new output directory. GLB must have embedded buffer/image URIs. BLEND may contain references to local assets; accept only trusted inputs and review those dependencies.
4. Inspect the actual render at full image size, compare against reference and baseline with the same camera/lighting when applicable, and check the original geometry remains unchanged. Neutral proof is **not** artistic sign-off or a replacement for comparison renders.
5. Only then integrate the asset or cleaned candidate. Separately validate target runtime, textures, external dependencies, rig/animation, gameplay, LODs, numerical budgets, and export/import fidelity. Do not call a passed render an AAA result.

```sh
blender --version
python3 tools/blender_gate.py --input reviewed/prop.glb --out build/prop-gate \
  --size-min 0.20 --size-max 0.35 --width 640 --height 480 --samples 16
```

Expected size limits are **longest conservative world AABB dimension in metres**; substitute the project's actual limits, not the example's. Omit only if no independent scale specification exists; the report will say size was measured but not compared. The command also accepts `--input reviewed/scene.blend`, `--blender /absolute/path/to/blender`, `--threads 4` and `--timeout 600`. Output directory must not exist. Maximum dimensions 4096 and 1024 samples; choose a bounded proof appropriate to CPU resources. For 4K evidence actually request 3840×2160 and retain the PNG/readback; a small proof cannot establish 4K.

## Opt-in cleanup

```sh
python3 tools/blender_gate.py --input reviewed/prop.glb --out build/prop-clean-candidate \
  --cleanup-exact-duplicates --size-min 0.20 --size-max 0.35
```

The cleanup lane is deliberately **GLB-only**: it considers only overlapping imported static objects sharing the same mesh datablock, exact transform, same collection, matching Blender numeric suffix naming, identical material and visibility properties, and no parents, children, animation, custom properties, constraints, modifiers, shape keys, vertex groups or unrelated object users. Transparent layers are excluded. It does not use approximate geometric merge, remeshing, decimation, topology welding or automatic scene-wide orphan deletion. Each removed object is listed with the retained object and a second structural audit; altered conservative AABB fails the cleanup. A separate `cleaned.blend` is written. Original hashes are verified before and after. This conservative operation still creates a **candidate**: deliberately coincident objects may be meaningful; inspect material/semantic differences and compare against original before using.

A reviewed BLEND input is always audited and rendered read-only; no automatic duplicate cleanup on BLEND.

## Evidence

- `audit.json`: actual Blender version, base/evaluated finite positions and transforms, mesh/polygon/triangle counts, empty and zero-area faces, missing material assignments, packed/missing external image counts and linked-library warning, conservative AABB size, cleanup before/after counts, CPU render timing, non-uniform pixel smoke.
- `proof.png`: real Cycles CPU render, with a neutral verification camera/light rig. This does **not** establish photorealism or artist-facing likeness.
- `cleaned.blend`: optional new candidate.
- `gate_receipt.json`: SHA-256 of input before/after and produced artifacts, dimensions, timings, engine, PASS/HOLD. `blender.log`: full local diagnostic; may include private paths and names, so don't publish by default.

The worker uses factory-startup, disables autoexec and imports only the explicitly reviewed input; it cannot provide a full sandbox for an arbitrary malicious binary. Run untrusted content in an isolated least-privilege VM with no credentials and no unapproved network. No source file is overwritten. The proof is not a complete geometry, UV, topology, texture, performance or engine compatibility audit. No-geometry, nonfinite/degenerate geometry, singular transforms, missing dependencies, size disagreement, missing Blender or renderer failure cannot pass. Missing material assignments are warnings because geometry-only assets may be intentional; an art asset contract may require no warnings.

## Verification

```sh
python3 -m unittest discover -s tests -p test_blender_gate.py -v
FORGE_RUN_BLENDER_GATE_TESTS=1 python3 -m unittest discover -s tests -p test_blender_gate.py -v
```

The second command explicitly requires actual local Blender; it cannot skip due to missing executable. Evidence in the initial implementation: Blender 4.3.2, 9 pure and 4 native tests pass; a two-object cube GLB is actually deduplicated to one object and rendered, the original source stays byte-identical, the same fixture BLEND renders read-only, incorrect scale and BLEND cleanup are rejected; a preexisting 32-mesh Forge terrain/grass/rock study with 58,736 triangles passed an actual 480×320 CPU render. These are tool proofs, not production content ratings.
