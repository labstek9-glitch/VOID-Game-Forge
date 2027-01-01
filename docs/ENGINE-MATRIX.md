# Engine and game genre matrix

Core Python and JavaScript tools are deliberately engine-neutral. Blood accelerates suitable kernels when verified. This does not claim all engine/platform integrations have been tested.

| Target | Workflow | Status |
|---|---|---|
| Godot 4 | Import GLB/OBJ, chunk visibility, node scenes, fixed-step physics | See adapters/godot and its local headless receipt |
| Web | JavaScript CPU renderer, terrain/shared-edge tests, WebGL/WebGPU engine integration independently | Portable modules, browser GPU performance untested |
| Roblox | Generate assets offline, inspect sizes, import in Roblox Studio; use Luau for gameplay | Guide only; Studio-native limits/import not tested |
| Unity | Import FBX/GLB via project-supported importer; C# components and addressable assets | Guide only |
| Unreal | FBX/GLB via supported import path, engine LOD/Nanite only when supported, measure packaged device | Guide only |
| Custom C++/Rust/Blood | Port validated pure kernels, reference oracle, profile actual bottleneck | Original examples; no blanket FFI certification |
| 2D/pixel art | Sprite sheets, atlas packing, collision boxes, fixed step, texture filtering | Workflow guidance |
| 3D action/arena | Character grounding/camera, collision, enemy state, latency tests | Workflow guidance |
| Open world/survival/sandbox | Deterministic chunks, inventory conservation, NPC behavior and persistent save roundtrip | Terrain demo + guidance |
| Simulation/strategy | Fixed-tick simulation, deterministic replay, spatial query and state budget | Workflow guidance |
| Mobile/VR | Subset device tiers, fill-rate, memory and pacing limits; verify actual hardware | Workflow guidance, device tests unverified |

References: [Godot](https://docs.godotengine.org/), [Roblox Create](https://create.roblox.com/docs), [Unity Manual](https://docs.unity3d.com/Manual/), [Unreal Engine documentation](https://dev.epicgames.com/documentation/en-us/unreal-engine), [glTF](https://www.khronos.org/gltf/). No engine SDKs are bundled. Respect each vendor's terms.
