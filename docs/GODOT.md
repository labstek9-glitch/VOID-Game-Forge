# Godot 4 streamed-terrain starter

A small original, standalone game project with 3D geometry generated from world
coordinates, not a rendered background image. It requires **Godot 4**; the
Python toolkit is optional for this adapter. Start from the repository root:

```sh
godot --path adapters/godot
```

Or import `adapters/godot/project.godot` in Godot's project manager and press F6
to run the main scene or F5 to run the project. The compatibility renderer is
selected for broad desktop support. No paid assets or Godot plug-ins required.

Controls: **WASD** moves the orange character, **Q/E** orbits, **Space** jumps,
and **Esc** exits. The camera follows the character.

## Architecture

* Meter-scale, Y-up procedural terrain, a deterministic integer lattice with
  smoothly interpolated heights, and vertex colors. Height function, normals,
  and colors sample the same world coordinates at neighboring chunk edges.
* Each chunk spans 32 m and contains 16×16 quads (289 vertices/512 triangles).
  The active 5×5 neighborhood is capped at 25 chunks; when the character crosses
  a boundary, newly required chunks are generated and obsolete nodes are freed.
* Negative coordinates use mathematical floor, not integer truncation.
* Basic light, shadows, procedural sky, smooth normals, slope-aware material.
  This is an intentionally small baseline, **not a photoreal game**.
* Player movement follows the sampled height and a basic jump offset; this is
  not a rigid-body controller or mesh collision demo. Streaming is synchronous;
  production integration needs a meshing job queue, frame budgeting, LOD seams,
  collision, physics tests, and GPU/mobile profiling. The GDScript height
  implementation is independent of `forge.py` and does not promise cross-language
  equality.
* To bring the separate Python terrain generator into any Godot project, generate
  an OBJ (`python3 forge.py terrain --output terrain.obj`), place it in the target
  project's directory, let Godot import it, and instantiate as a MeshInstance3D.
  Check scale/collision/materials after import.

## Reproduce the automatic engine check

```sh
godot --headless --path adapters/godot -- --smoke
```

This starts the actual scene with no GPU rendering, checks negative chunk
coordinates, all four sides across three chunk positions (204 seam points),
actual resident mesh vertex/normal/color borders, mesh counts, a remote stream
transition, deletion of evicted nodes after a frame, and return/rebuild.
A failed condition exits nonzero. If running in a restricted Linux environment,
set `XDG_DATA_HOME`, `XDG_CACHE_HOME`, and `XDG_CONFIG_HOME` to writable
directories before launching.

The check passed on Godot 4.8.stable (6b1d9928d) in the development environment.
No graphical playback, hardware frame rate, mobile performance, or production
readiness is inferred from a headless check.
