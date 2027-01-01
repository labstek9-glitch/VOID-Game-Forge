# Tool catalog and admission

These are use-case candidates, not an instruction to download or execute every tool. Use the smallest verified set for a job. Version, platform, provenance and licensing must be checked per install; licenses below describe the principal project, not every binary, model or dependency.

| Area | Candidate / upstream | Role |
|---|---|---|
| Language | [Blood](https://github.com/anomalyco/blood) | Experimental native/VM math kernels; repo pins 0.0.28 until newer versions pass tests |
| Reference | [Python](https://www.python.org/) / [Node.js](https://nodejs.org/) | Portable independent tests, tooling and browser math |
| DCC | [Blender](https://www.blender.org/) | Geometry, materials, rigs, animation, cycles, glTF export |
| Runtime | [Godot](https://github.com/godotengine/godot) | Open 2D/3D engine |
| Browser | [Three.js](https://github.com/mrdoob/three.js) | Renderer integration candidate |
| Mesh | [meshoptimizer](https://github.com/zeux/meshoptimizer) | Vertex/index optimization, simplification, glTF packing |
| Validation | [glTF Validator](https://github.com/KhronosGroup/glTF-Validator) | Full format and content checks, separate from metadata audit |
| Textures | [KTX-Software](https://github.com/KhronosGroup/KTX-Software) | Texture container/compression tooling |
| Denoising | [Open Image Denoise](https://github.com/RenderKit/oidn) | Offline image-quality candidate and guided buffers |
| Media | [FFmpeg](https://ffmpeg.org/) | Video encoding and format inspection; separate build-dependent licenses |
| Build | [CMake](https://cmake.org/), [Ninja](https://ninja-build.org/) | Incremental native build lanes |
| Verification | [pytest](https://docs.pytest.org/), [Hypothesis](https://hypothesis.readthedocs.io/), [Ruff](https://docs.astral.sh/ruff/) | Regression/property tests and static checks |
| Measurement | [hyperfine](https://github.com/sharkdp/hyperfine) | Repeatable process benchmarks |
| Source search | [ripgrep](https://github.com/BurntSushi/ripgrep), [ast-grep](https://ast-grep.github.io/) | Selective source navigation; benchmark against available alternatives |
| Compression | [zstd](https://github.com/facebook/zstd) | Exact archive/asset-cache packaging |
| Versioning | [Git](https://git-scm.com/) | Commit/review with provenance |

Use the locally installed tools reported by `python3 tools/doctor.py`. Native/optional tools not present remain unavailable until the user chooses an isolated installation. Installation plans must name exact package/release, checksum, trust source, transitive dependencies, target OS, disk and runtime budgets. Do not use opaque curl-pipe-shell commands. Never bundle closed models, vendor credentials, commercial assets, user reference photographs or SDKs.

Historic measured lessons retained as design guidance: lossless review-export compression settings have improved wall time approximately 2.70–2.72x with a larger PNG, but this is encoding only; metadata-only GLB inspection is cheaper than full verification, which remains required for release; spatial kernels can accelerate isolated workloads without changing FPS. Reproduce independently before relying on any figure.
