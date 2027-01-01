# High-quality first-pass 3D asset contract

**One brief, one deliverable package, a controlled internal build-and-review loop.** The goal is to make the strongest possible first delivery without requiring the user to micromanage every part. This is not a promise that any model will match a photo perfectly or that one unreviewed generation will always succeed.

The contract works with hand-authored, procedural, photorealistic, stylized, cartoon, low-poly, or hybrid 3D assets. It does not force a new engine, world generator, or realistic style.

## A. Capture the request once

Copy this brief for an asset, then fill the known fields. Reversible unknowns may be stated as assumptions; genuinely blocking details should be resolved before a costly build.

```yaml
asset: "<what is being made>"
reference: "<authorized private image(s) or original visual description>"
style: "<photoreal | stylized | low-poly | hybrid | other>"
must_preserve: ["<features that must remain recognizable>", "<existing game anchors>"]
must_not: ["<unacceptable visual or functional defects>"]
intended_use: "<hero close-up | scenery | mobile game | offline | other>"
target: "<engine/format/platform or offline renderer>"
units_and_size: "<units, bounds, scale or explicit unknown>"
viewing_conditions: "<camera distance, angles, lights, motion if relevant>"
budget: "<triangles/draw calls/texture size/memory/payload/time when known>"
required_tiers: ["<editable master>", "<runtime near/mid/far if requested>"]
acceptance: ["<specific visual, geometry, material, export and runtime checks>"]
```

If no target budgets are supplied, produce a modest proof and transparently report its actual cost; do not invent performance requirements or claim mobile suitability.

## B. Convert the reference into an engineering contract

Inspect the supplied reference at both ordinary display scale and crop scale. Record features in three columns:

| Type | Examples |
|---|---|
| **Observed** | Silhouette, recurring shape and detail, attachment points, relative proportions, dominant/secondary colors, apparent gloss or roughness, distribution, foreground/background occlusion, selected perspective |
| **Inferred** | Hidden sides and interior structure, approximate depth, material category, likely geometry and texture strategy, plausible absolute scale where no ruler is visible |
| **Unknown** | Exact dimensions/species, true base color independent of lighting, unseen surfaces, rig details, required runtime budget or permitted implementation dependencies |

Do not invent an exact camera lens, physical length, species, or material measurement from a single uncalibrated photo. Establish an explicit working scale if necessary; label it approximate. A photo's exposure and white balance are not directly equivalent to intrinsic material color.

Each critical characteristic needs a corresponding design decision and evidence gate. If exact source rights are uncertain, hold redistribution; retain authorized input privately and release only the reviewed original asset and method where permitted.

## C. Pick the right methods for the asset

| Subject | Build in coherent assemblies | Acceptance focus |
|---|---|---|
| Vegetation, rock, natural scenery | Stem/trunk/branch/support structure, individual leaf/needle/stone surfaces, distributions, materials, variation, ground contact | Silhouette, scale, depth, variation, seams, viewer distance, wind/LOD if required |
| Vehicle, prop, furniture | Main volume, cut-outs and cavities, trim/hardware, separate moving components, correct pivots and surface treatment | Dimensions, visible gaps, true 3D openings, clearance, transform/pivot, correct material at several angles |
| Human or creature | Body and proportions, anatomy/intentional exaggeration, eye/lid/mouth, hair, garments, skeleton and animation if needed | Neutral and alternate views, identity/style only where authorized, clipping/rig deformation and movement |
| Interior or exterior architectural asset | Structural anchors, openings, trims, contacts, scale and materials, independent movable/interactable props | Room layout remains navigable, openings correct, collision and lighting plausible, style retained |
| Stylized/low-poly | Deliberate simplified forms, facet/normal choice, palette and proportions; prioritize design readability | Consistent art direction and silhouette, controlled variation, visual hierarchy, not forced surface realism |

Use appropriate topology rather than arbitrarily maximizing polygons. Authored geometry, procedural code, mesh modeling, material synthesis, instanced components and baked textures can all contribute to a strong asset; none is automatically superior. Use real geometric depth where viewpoints or silhouette require it. Billboard impostors can make sense far away, but must not be accepted as geometrically equivalent close-ups.

## D. Worked example: detailed pine branch

This is an illustrative visual analysis of the requested **pine-like branch** characteristics (thin radial needles, brown stems, varied greens and layered depth). It does not identify a measured botanical species, scale or exact number of needles. No source photo is bundled.

### Feature contract

| Visible requirement | Design strategy | Pass evidence |
|---|---|---|
| Thin, individually readable needles | Use tapered curves, narrow ribbon meshes or slender multi-sided profile meshes. Build each needle (or shared instance) from a base that contacts an actual shoot. Keep cross-section small relative to length, with a tapered tip; avoid thick rectangular leaf cards near the camera. | Macro view shows narrow tapered points and readable separations; side/backlit view retains silhouette rather than revealing broad rectangles. |
| Needles emerge radially from shoots | Distribute roots on the stem surface or attach at plausible fascicle sites. Orient in local frames along the stem; use controlled azimuth, inclination, bend and length variation rather than uniform radial spokes. | Close/wireframe and at least two actual render angles show rooted needles extending around stems, not floating or all facing camera. |
| Brown woody stems | Build main brown twig and finer branchlets separately, tapered from earlier wood to young shoots, with natural curvature and textured variation that fits intended scale. Preserve visible patches between foliage. | In the tight view, visible connections read as brown stems. There are no green tubes representing wood, or unsupported needle bundles. |
| Several green shades | Use restrained needle-scale/subtle cluster-wise variation, tracking age, curvature or light exposure hypotheses. Keep base colors separate from lighting. Avoid identical fluorescent green, pure flat swatches or random rainbow colors. | Matched exposure and a neutral/desaturated light reveal a cohesive green range; variation corresponds to needle groups rather than obvious repeated noise. |
| Layered depth and dense, nonuniform foliage | Construct multiple physically separated branchlets and overlapping needle bundles with open volumes for depth. Vary density and gaps; aggregate foliage into clusters rather than creating a solid green cone. | Near and oblique views show foreground needles, middle branchlets, recessed/background needles and occlusion. A small camera orbit exhibits parallax; empty gaps and wood remain visible where appropriate. |

### Construct it

1. **Reference profile:** Draw/annotate the visible main twig line, branchlet directions and clusters. Identify the shortest obvious needle-to-twig ratio and longest dominant silhouettes; treat ratios as approximate when perspective is ambiguous. Don't infer exact dimensions from image pixels.
2. **Skeleton:** Build tapering curves and wood mesh with parent-local branch attachments. Define a frame along each curve. Avoid singular frame flips around nearly parallel tangents; test orientation continuity.
3. **Needles:** Start with a few representative slender curve/ribbon/prism templates. Position root points around each shoot, attach them to the surface, then use the local frame to angle out. Introduce deterministic asymmetry in length, sweep and bend, with mixing bounded by the reference's appearance. Add tapered tips without over-thick geometry. If a botanical species is known from independent evidence, follow its actual fascicle anatomy; otherwise retain the generic pine-like profile.
4. **Clusters:** Build a small branchlet prototype, then assemble foreground, middle and background branchlets in 3D volume with variation in rotation, spacing and density. Use signed local coordinates and independent stable random seeds so reruns don't silently change existing placement.
5. **Materials:** Separate wood and needle materials. For a realistic style, use plausible colored base surfaces, roughness, subtle variation and optional controlled transmission; the transmission must not make needles look like luminous plastic. A stylized branch may use simplified shaders with intentional palette while retaining thin shape and layer structure. Bake/transfer only shader channels supported by the target runtime.
6. **Proof:** Render one branchlet and a full branch at modest resolution, with a macro and an oblique angle. Iterate until needle thickness, stem visibility and density read correctly. Render a backlit/alternate-light proof; inspect wireframe and attachment contacts. Then produce final requested resolution and exported tiers, using the same approved geometry/material settings.

An optional asset metadata record should capture stem/needle count, needle length and thickness range, bound dimensions, seed, intended distance, effective triangle/instance count, texture dimensions and output format. These are engineering parameters and recorded results, not facts measured from the example photo.

### Runtime tiers (only if requested)

- **Near/hero:** Real slender 3D needle geometry sufficient for closeups; preserve brown connections and parallax. Keep a high-quality editable master.
- **Mid:** Reduce redundant individual geometry using strand/ribbon instances, preserve cluster silhouette and active depth cues; verify shadow and alpha-overdraw costs.
- **Far:** Use simplified twig clusters or an impostor where appropriate. Validate transitions at the actual game camera distances; the far tier is not a macro-quality asset.
- **Optimization:** Profile actual GPU/CPU frame time, draw calls, alpha sorting/overdraw, memory, cluster visibility and transition popping. Count and cull by suitable batches. Do not assume that fewer triangles guarantees higher FPS: foliage may be fill-rate or shader-bound.

## E. Actual one-shot quality loop

A first-pass delivery may include several private candidate builds and reviews **before** the user sees the final version.

1. Freeze the brief and list mandatory gates. Record relevant prior asset or reference view.
2. Build a small sample of the most difficult subassembly first.
3. Render its actual geometry, diagnose visible issues and correct the root cause. Avoid spending on final 4K renders before accepting a low-cost proof.
4. Build remaining assemblies and combine them into a coherent source asset. Validate scale, bounds, normals, topology/pivots, material/UV coverage and external file references.
5. Compare actual close, medium/wide and alternate views. When possible, ask an independent reviewer to assess the must-preserve features without mistaking a conceptual image for rendered geometry.
6. Export the requested format and reimport into the target engine/renderer. Compare transforms, materials, geometry, texture channels and animation if applicable. Separate offline proof from engine evidence.
7. Meet the performance and resource budget under a repeatable workload. If a budget cannot be measured, state that and hold the relevant readiness claim. Never hide unacceptable cost by reducing resolution or changing the baseline silently.
8. Package results and report passed/failed/held gates. Retain the last valid asset rather than replacing it with a failed candidate.

### Optional local tools

From the Forge checkout:

```sh
python3 tools/doctor.py
python3 tools/verify.py
# Container/metadata inspection, not full glTF or mesh validation:
python3 forge.py glb path/to/asset.glb
# Optional diagnostics for tileable texture candidates:
python3 tools/texture_quality.py path/to/texture.png
# Offline integer render tile planning only:
python3 tools/render_tiles.py --width 3840 --height 2160 --tile-width 960 --tile-height 540
```

These commands screen or test the included tooling. The texture diagnostic is design-neutral; not every intentional texture should be seamless. Use full validation in the appropriate application and the project's actual renderer. Blood is an optional tested numerics lane; see [Blood setup](BLOOD.md). This contract does not depend on unavailable tools or force a technology choice.

## F. Evidence gate: fail closed

For production 3D, a local Blender open/import, before/after audit with any cleanup on a separate copy, actual CPU render and export/reimport checks are mandatory. See [agent quickstart](AGENT-QUICKSTART.md). A separate independent visual review is required; the Blender receipt cannot alone prove fidelity, rig correctness or target runtime performance.

Resolve every **mandatory** gate. Score each as PASS, FAIL, HOLD (missing/unverified), or N/A (explicitly inapplicable with justification).

| Gate | Mandatory evidence |
|---|---|
| Reference and rights | Reference is accessible and authorized, or asset is explicitly original without a protected reference; intended features documented |
| Shape and scale | Actual candidate source, bounds/units, required proportions and several views; any approximate scale explicitly stated |
| Materials and detail | Actual renders at suitable resolution including requested characteristic details and a different view; alternate lighting as relevant |
| Geometric quality | Valid topology suitable for intended use, no unintended degenerate/inverted/missing surfaces, broken pivots or floating components; appropriate visual tests |
| Target export | Requested format exists, passes appropriate validation and opens/reimports into the nominated target with required materials/animations |
| Runtime when requested | Actual target workload and representative view path, comparable resolution/quality settings, repeated samples, reported cost and budget acceptance |
| Provenance and rollback | Source/version, seed where applicable, license/ownership evidence, output hashes and separate retained original/source |

**Promotion requires every mandatory gate to pass.** N/A is acceptable only for a declared inapplicable requirement (e.g. no runtime target for an offline-only asset). Missing reference, unavailable full validator/renderer, unsupported export, missing ownership or unverified required runtime tests are HOLD, not inferred success. A known visual, geometry, functional or budget defect is FAIL. Resolve it within the agreed resource budget, or deliver a clearly labeled incomplete proof and preserve the last good version.

Do not claim that a single view proves 3D completeness, that offline 4K proves real-time 4K, that concept art is actual asset output, or that longer render time and more polygons automatically meet reference quality. Reference resemblance always has a visual judgment component.

## G. Deliverable package

- Editable original 3D source and required texture/material dependencies.
- Requested runtime export(s), with each tier and supported platform clearly labeled.
- Actual candidate renders: primary, close detail and alternate angle, plus wireframe or relevant inspection passes; target-engine captures when requested.
- Asset metadata: scale/bounds, geometry/instance counts, textures, seed, format, tool/engine versions, wall time, measured runtime cost if available, and exact content hashes.
- A concise evidence checklist, known mismatches/unknowns, reproducible build/validation steps and rollback path.
- Private reference inputs and unlicensed content remain outside any public bundle. Review [contribution requirements](../CONTRIBUTING.md) before sharing.

This method reduces wasted iterations by moving analysis and independent quality review into the build itself. It makes a stronger first **delivery**, not a mathematical guarantee of identical first-generation output.
