# Blood lane: game geometry and validation

Blood is an experimental native systems language. Game Forge pins **0.0.28** rather than silently adopting the newest compiler. It is optional: game tooling must still work when this compiler or a compatible host is unavailable. Native Blood is not assumed faster merely because it is native.

## Use an existing compiler (no installation)

Python 3.12+ is required for the offline installer. From the repository root:

```sh
python3 tools/blood_preflight.py
python3 tools/blood_preflight.py --blood /path/to/trusted/blood --test vm
python3 tools/blood_preflight.py --blood /path/to/trusted/blood --test native
python3 blood/test_reference.py
```

The preflight checks the exact version and runs commands with a reduced environment that excludes credentials and sets offline flags (not an OS-level network sandbox). On absence it prints FALLBACK (exit 0); `--require`/ `--test` fail closed. An existing caller-selected compiler is not authenticated merely by its version string; obtain it from a reviewed official release.

## Explicit, isolated install from an official release

First print the host-specific filename, immutable upstream URL and SHA-256:

```sh
python3 tools/blood_preflight.py --plan
```

Download **that exact archive** from the official [Blood v0.0.28 release](https://github.com/anomalyco/blood/releases/tag/v0.0.28), after reviewing provenance and terms. Example (Linux x86_64 only):

```sh
curl --proto '=https' --tlsv1.2 --fail --location --max-time 300 \
  --output blood-0.0.28-linux-x86_64.tar.gz \
  https://github.com/anomalyco/blood/releases/download/v0.0.28/blood-0.0.28-linux-x86_64.tar.gz
python3 tools/blood_preflight.py --install blood-0.0.28-linux-x86_64.tar.gz
python3 tools/blood_preflight.py --test vm
python3 tools/blood_preflight.py --test native
```

The installer accepts only a user-supplied local archive. It snapshots and checks against the SHA-256 pin published by the release, rejects unsafe paths and member types, caps expansion, verifies the compiler/sysroot, performs a clean isolated version smoke test, and refuses overwrite. It does not run the upstream shell installer or use administrator privileges. It writes to `.tools/blood/0.0.28`; exclude `.tools/` and downloaded archives from Git. Keep the archive out of public distribution.

Official release pins are confirmed from the [asset list](https://github.com/anomalyco/blood/releases/expanded_assets/v0.0.28). Automatic isolated extraction currently supports Linux x86_64/aarch64 and macOS arm64; other platforms use manual upstream setup only. On Windows obtain the official ZIP and independently verify the published digest `096ab95093b94792736121437f43f5eed7a240d14030196c126db79dd1f6aa0b`; follow the pinned upstream installation guidance, then run preflight with the explicit compiler path. For a trusted Clang installed outside the system command path, add `--clang /absolute/path/to/clang` to the native test command. Native builds need an upstream-supported Clang/LLVM host; Linux x86_64 requires x86-64-v3, glibc 2.27+ and supported Clang (at least version 16 according to the pinned [Blood skill](https://github.com/anomalyco/blood/blob/v0.0.28/skills/blood/SKILL.md)). Some native packages impose additional requirements. VM use is not native-build evidence.

## Geometry example

`blood/geometry.blood` implements:
- floor-based chunk indexing, including negative world coordinates;
- local chunk coordinates (always nonnegative);
- half-open interval and 3D AABB intersection for broad-phase culling;
- squared-distance integer LOD selection, with explicit bounds preventing signed 64-bit overflow.

Coordinates are integer units, not necessarily meters. Engine adapters must define world units and use camera-relative LOD deltas. Edge-touching is intentionally not collision overlap in this primitive; use a separate inclusive-contact solver for physics. Never substitute the LOD tier for an occlusion or visibility proof. Inputs outside the documented bounds must be rejected before calling the native primitive.

## Evidence

Initial build host: Python 3.12.16; Linux x86_64. The installer plan, fallback and required-mode failure were exercised before installation. An explicitly approved, isolated installation then verified the official 149,681,457-byte archive against its pinned SHA-256 and installed 272 MiB of tools locally. The archive contains the MIT License and third-party notices; they remain with the local compiler and are not copied into the public source tree.

Actual compiler: `blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a)`.
- `blood check`: PASS (0.0643 s invocation wall time).
- `blood test --engine vm`: **6/6 PASS** (1.2344 s invocation wall time), including 131,136 signed chunk decomposition cases, 6,561 interval brute-reference cases, and 1,331 LOD radius-reference cases plus edge fixtures.
- `blood lint`: zero findings (0.0939 s invocation wall time).
- Python reference suite: **7/7 PASS**, including 131,136 signed chunk, 6,561 interval, and 5,324 LOD oracle cases plus installer safeguards.
- Native test attempt refused all initial four tests because Clang 16+ was missing. No system dependencies installed. Native compilation and equivalent-work speed remain HOLD, not passed.

The timings are descriptive single invocation times, not benchmarks or measured speedups over another implementation. VM results are genuine Blood execution, but not evidence of native compilation or game FPS improvements.

Do not claim production readiness, native speedups or graphics improvements without independent differential correctness tests and representative measurements. Blood is pre-alpha; upstream explicitly warns its crypto/TLS components are unaudited. This lane uses no crypto/TLS runtime component beyond Python's SHA-256 archive verification.

Upstream:
- [Release notes v0.0.28](https://github.com/anomalyco/blood/releases/tag/v0.0.28)
- [Pinned skill and compiler guidance](https://github.com/anomalyco/blood/blob/v0.0.28/skills/blood/SKILL.md)
- [Source and current upstream licensing terms](https://github.com/anomalyco/blood)
