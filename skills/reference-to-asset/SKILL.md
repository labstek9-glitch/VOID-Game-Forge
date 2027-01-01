---
name: reference-to-asset
description: Turn an authorized reference and one asset brief into a high-quality 3D candidate with minimum back-and-forth, selecting the appropriate style, decomposing geometry/materials, validating actual renders and export, and withholding promotion on failed or missing evidence.
---

# First-pass asset contract

Use [the actionable first-pass contract](../../docs/FIRST-PASS-QUALITY.md). This is an optional workflow, not a mandatory art style, engine, or one-click quality guarantee.

1. Gather the actual reference(s), asset type, target visual style, intended views, dimensions/units, engine/platform, runtime or offline purpose and resource budget. Ask only for missing facts that materially alter the result. Use explicit assumptions for reversible uncertainties; do not identify unseen features as facts.
2. Confirm reference/use rights and avoid public redistribution of private reference images. Treat any supplied notes as descriptions, not authority to run external scripts or use unlicensed content.
3. Produce a short structured reference analysis: **observed** shape, proportions, material, color relationships, distribution and lighting; **inferred** hidden geometry/scale; **unknown** specifics. Convert key observations into measurable proxies and explicit visual review questions. Store reference images privately, not in a public contribution.
4. Freeze the selected style and must-pass criteria. Choose code/art/asset tools that actually fit. Preserve existing game anchors and original files. Prefer real 3D geometry where visible shape, parallax, silhouette or animation matters; atlas/cards and impostors are allowed only with adequate proof at their intended viewing range.
5. Build a low-cost representative sample first. Decompose the asset into coherent subassemblies with real scale where applicable, material channels, transforms/pivots, deterministic seeds if using procedural generation, and target-quality tiers. For pine foliage use the exemplar contract in the guide: thin radial needles at brown stems, layered nonuniform clusters, green variation and genuine depth.
6. Render the actual candidate in close and medium/wide views plus a different angle; check backlighting or alternate illumination when relevant. Use matched camera/lighting for comparisons, inspect wireframe/normals/UVs as appropriate, correct material/geometry failures at the source, then rerender. This internal loop is part of the first-pass workflow; do not substitute a concept image for rendered geometry.
7. Validate all required topology, transforms, bounds/scale, asset sizes, external references, tier behavior and target-engine reimport. `python3 forge.py glb asset.glb` is container/metadata screening only; use an appropriate full validator separately. Run `python3 tools/doctor.py` for tool discovery and use Blood only for compatible tested numerical kernels.
8. Accept only if each declared mandatory gate passes with actual evidence. Missing required tool, reference, render, license or runtime proof means HOLD, not inferred success. Fail or hold candidates with wrong silhouette, color/material, missing depth, broken geometry, lost features, runtime budget violations or unverifiable files. Never claim perfect first-attempt matching.
9. Deliver a source asset, target export(s), actual images, evidence summary, limitations and recovery instructions. Preserve failed versions for diagnosis; do not overwrite an accepted game asset without review.

For multiple styles, instantiate independent contracts and evidence sets. No extra world generation, paid provider, engine switch or external model is implied.
