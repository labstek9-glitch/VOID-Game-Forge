# Blood pine shoot primitive

An original procedural needle centreline generator, not a copied legacy
implementation or photorealistic rendering. Historical pine layout work
established the value of deterministic rows, independent checks and physical
geometry; the new primitive targets an engine-neutral, close-view branch.

`blood/pine_layout.blood` produces one needle per requested index in a
local +Z branch frame. Inputs in metres: positive shoot length (up to 10 m),
twig radius smaller than shoot length, positive needle chord length (up to
1 m), integer count 1–100,000 and seed 0–1,000,000,000. Inputs are checked.
Every root lies in its own axial slot on a tapering twig surface. A
golden-angle radial pattern has seeded variation in phase, chord, outward
lean, thickness and tone. The root, bend and tip are metres; radius is metres
and tone is a unitless [0,1) variation signal, not an RGB color. The seed hash
is a visual variation function, not cryptographic.

Use a branch-axis transform to place the shoot on a model. Treat the three
points as a centreline and generate tapered cross-section geometry along it.
At close range, use true physical cross sections with varied material response;
at distance, use separately evaluated cards or instanced mesh LODs.
Map tone to a restrained palette of greens, choose a roughness/transmission
material separately, and model bark on the reddish-brown twig. This primitive
approximates a generic spiral needle distribution, not exact botanical
fascicle structure for any specified species. It does not create branch
junctions, leaves, textures, lighting, depth of field, meshes or a rendition.
Reference imagery is not bundled.

## Verification

Run `python3 tools/blood_preflight.py --test vm` from the repository root.
The three added tests evaluate independent geometric invariants over 1,608
centreline samples, radial coverage and seed variation over 301 samples, and
44 field values across four independent Python math-oracle fixture vectors
(including maximum supported seed and index). Fixture absolute tolerance
is 1e-9. Requiring the exact axial slots and taper equations independently
of the generator helps catch overlap or incorrect branch attachment.

Actual Blood 0.0.28 VM run: 9/9 package tests (3 new, 6 prior), check passed,
lint 0 findings. Full package test invocation took 1.5628 seconds; no native
compiler or renderer performance has been demonstrated. Native remains
unverified on this host. No image quality or performance speedup asserted.
