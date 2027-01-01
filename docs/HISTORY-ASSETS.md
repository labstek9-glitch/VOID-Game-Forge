# Reusable asset production lessons

These are generalized techniques distilled from previous modeling iterations. They are recipes, not a redistribution of historical scenes, reference images, character likenesses, prompts, model weights or licensed assets. The techniques are usable for handmade fixed maps, authored levels, procedural worlds **only when requested**, and both stylized and realistic projects. Historical reports are starting hypotheses; only current executable tests and reviewed renders count as verified evidence.

## The room and architecture loop

1. Start with geometry anchors: room width, height, openings, furniture footprints, floor level, camera focal length and horizon. Reconcile more than one view whenever possible. A photograph alone rarely uniquely determines all dimensions or hidden geometry.
2. Build fitted separate components: wall skin, skirting, door frame, leaf, hinges, shelves, legs, cushions and seams. Give edges a plausible radius without inflating the entire silhouette. Favor physically sensible material thickness at exposed edges.
3. Check placement before shading: floor contact, clearance, overlapping furniture, the wall plane, and support of small objects. See `tools/scene_audit.py` for axis-aligned broad-phase checks, not collision or accessibility certification.
4. Fabric should have tailored volume, aligned weave and seams; blanket folds should be localized rather than uniform inflated noise. Use a macro shot to compare weave scale and an alternate view to check silhouettes.
5. Make lighting a movable scene feature: a window has direction, intensity, bounce, occlusion and exposure. Check daytime and alternate illumination without rebuilding the geometry. Keep camera anchors fixed for paired evidence.
6. Maintain the high-quality source model; export game-ready tiers separately. Do not let mesh simplification turn floor slabs into broken geometry or transform a rug's short fibers into long stalks. Render each tier and re-import in the target engine.
   
Run the original room illustration in `examples/room_lookdev.py`; it compares explicitly authored tiers with matching layout and camera. It is a demonstration, not a universal automatic quality upgrader.

## Props and modular geometry

- Design the silhouette before details. Profiles of revolution are ideal for cups, posts, turned objects and wheels. Use a separate sweep/mesh for handles rather than rotating the whole handle with the body. See `tools/prop_geometry.py` for a tested axisymmetric primitive.
- For repeated objects, keep a source prototype and use linked instances in the scene; ownership must not migrate objects out of another collection. Vary material parameters and transformations deliberately. Apply variation to instance data, not by mutating shared meshes unexpectedly.
- Curved panels need opening shapes, thickness, rounded transitions and separate functional surfaces. Model wheel arches before adding tire meshes; select the mesh grid by curvature and clearance, not one arbitrary global subdivision count. Wheels, doors and similar articulated parts get local movement pivots independent of the parent.
- Use per-material contact, roughness and texture scale. Real-world scale matters independently of polygon count (e.g. a ceramic cup versus a wool garment).

## Character production (generic, optional)

No historical person's likeness, body measurements or private references are distributed. Start from a rights-cleared reference or original character sheet, and honor the desired style.

- Inspect front, side, back and three-quarter silhouettes; correct proportions before skin detail. Make eyelids, sclera, iris and wetline separate anatomical surfaces where applicable. Build hair shapes from tapered strands or cards, inspect macro detail and distant silhouette.
- Model garments as layered shells with seam/hem patterns and independently controlled openings. Check shell intersection and exaggerated vertex outliers after fitting and skinning. Rigging, pose and cloth rest-state checks are separate.
- Keep accessories visible and grounded in the intended attachment points. Avoid solving cloth poke-through by indiscriminately shrinking or deleting underlying geometry; use deliberate masks where appropriate and check the boundary all around.
- Validate character scale relative to doors, props and seats; render the same rig with neutral and alternative lighting. Only claim animation quality when actual posed frames and motion tests pass.

## Material forge lessons

1. Select crops by actual material coverage; remove mixed ceiling, rug, wall and object pixels rather than treating the entire image as one texture.
2. Correct broad illumination carefully before estimating base color. Inferred depth is not measured surface geometry: suppress false relief on flat finishes and review relief under grazing light.
3. Avoid repeating the same synthesis patch. Compare tile wrap-boundaries to the texture interior using `tools/texture_quality.py`; also inspect 3×3 repeated tiles by eye.
4. Keep roughness, normal, albedo and height representations separately versioned with an explicit color-space convention. Validate maps individually, then material appearance under relighting.
5. Audit UV mapping in metre units: a weave that is five times too large cannot be repaired merely by increasing render sample count. For a triangle, `tools/uv_density.py` reports the principal texel-per-metre rates and anisotropy, handling both rectangular textures and skewed world-space triangles. Compare against a project-specific density budget and art direction. This tool does **not** detect overlapping UV islands, actual texture content resolution, or visual quality.

```python
from tools.uv_density import density
result = density([(0,0,0),(2,0,0),(0,1,0)], [(0,0),(1,0),(0,1)], 512,1024)
# 256 to 1024 texels per metre, 4:1 anisotropy, 512 area-equivalent texels per metre
```

UV corners must be supplied unwrapped; mirror sign is relative to the ordered geometric face. Degenerate and numerically singular triangles are rejected. Use a proper UV island validator for mesh-wide overlap and seams.

## Outdoor-specific details (not required for all games)

Ground water banks into terrain; reduce scattering where it obscures key landmarks or creates improbable contact. Vary moss, sediment and plant density with environment rather than random placement alone. Avoid floating tree trunks, wrong rock scale, misplaced waterfall obstacles and overdone mist. Inspect shoreline and terrain from alternate viewpoints. Preserve budget by progressively reducing distant complexity without damaging foreground silhouettes.

## Production and review gates

- Separate source, derived meshes, materials, renders and export receipts. A failed build must not silently reuse old images and claim fresh success; compare new hashes and report build failures.
- For a visual review retain fixed-camera macro, normal view, alternate viewpoint and relighting; for material checks include separate albedo, normals, roughness, object IDs and numerical depth as applicable.
- For each release record source rights, tool versions, parameters, hash, dimensions, triangle counts, wall time and known unresolved defects. Test render parity before claiming optimization. Reference material, engine adapters, and optional AI-assisted methods remain interchangeable.
- A more faithful implementation in any language is welcome. Blood integration should be optional where needed, with measured correctness and performance parity; do not require it of downstream artists or force a rendering algorithm solely to use a language.

Verified in this repository: the UV triangle utility has five mathematical unit tests (isotropic, anisotropic, translated skewed basis, orientation, degeneracies); the room example and other tooling carry their own evidence. This document makes no claim that the unshipped historical asset libraries or every listed recipe have been recreated.
