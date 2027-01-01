# Profile geometry

A small reusable Z-up, metre-scale mesh builder for manually authored or procedural props. It accepts radius/height profiles instead of requiring a particular world generator, renderer, or art style.

- Closed axisymmetric shells (cups, bowls, columns, pipes, lamps) are possible with suitable profiles.
- Radius-zero endpoint poles are represented by single welded vertices.
- Positive-radius loops reuse the start ring; per-corner UVs preserve the unwrap seam.
- UV V uses profile arc length. This is not a texel-density-aware atlas packer.
- Bounded input validation and deterministic OBJ export. No materials, downloaded meshes, texture file, engine, or model dependencies.

Example:

```sh
printf '[[0,0],[0.25,0],[0.25,0.5],[0,0.5]]\n' > profile.json
python3 tools/prop_geometry.py profile.json --segments 48 --output cylinder.obj
python3 -m unittest discover -s tests -p test_prop_geometry.py
```

Or call `from tools.prop_geometry import lathe` in Python. `mesh.vertices`, `mesh.triangles`, `mesh.uv`, `mesh.bounds()` and `mesh.obj()` are independent of any engine. Output paths are exclusive (an existing file is not silently overwritten).

Traverse an outer wall bottom-to-top and an inner wall top-to-bottom for outward winding. For arbitrary user profiles, review self-intersection, normals, intended topology, material/texture, collisions and final engine scale separately. Neither the generated mesh nor the tests assert visual realism, universal manifoldness, or engine compatibility. The tests use an analytical regular-polygon cylinder volume/surface area, edge incidence/Euler characteristics, UV continuity, determinism and invalid input.
