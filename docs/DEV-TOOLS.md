# Optional development verification stack

The Forge uses the Python standard library for its baseline checks. Installing
these additional tools is opt-in, local to the project, and does not require
administrator privileges. Never install tools globally just to equip an agent.

## Version catalog

| Tool | Reviewed version | Purpose | Availability in this build |
|---|---|---|---|
| [Ruff](https://pypi.org/project/ruff/0.17.8/) | 0.17.8 | Python static analysis and formatting | Installed and smoke-tested |
| [coverage.py](https://pypi.org/project/coverage/7.18.1/) | 7.18.1 | Statement and branch coverage | Installed and smoke-tested |
| [CMake](https://pypi.org/project/cmake/4.5.2/) | 4.5.2 | Reproducible native build configuration | Installed and smoke-tested |
| [Ninja](https://pypi.org/project/ninja/1.13.2/) | 1.13.2 | Incremental native build execution | Installed and smoke-tested |
| [pytest](https://pypi.org/project/pytest/9.2.0/) | 9.2.0 | Unit and integration test runner | Candidate; dependency closure pending |
| [Hypothesis](https://pypi.org/project/hypothesis/6.179.0/) | 6.179.0 | Property-based fuzzing | Candidate; dependency closure pending |
| [pytest-benchmark](https://pypi.org/project/pytest-benchmark/5.3.1/) | 5.3.1 | Benchmark fixtures | Candidate; dependency closure pending |
| [mypy](https://pypi.org/project/mypy/2.5.0/) | 2.5.0 | Python static type checking | Candidate; dependency closure pending |
| [hyperfine](https://github.com/sharkdp/hyperfine/releases/tag/v1.19.0) | 1.19.0 | Command-line benchmarks | Optional platform-specific native candidate; not installed |

Version metadata for the eight Python distributions was checked against their
exact upstream PyPI release endpoints. Only the four installed distributions
are covered by the complete hash lock here. The wheel manifest lists source
URLs, exact wheel names, digests, sizes, license metadata, and RECORD counts.
Bundled notices remain in their installed distributions. License metadata is
not a blanket grant of redistribution rights for all downstream assets.

## Install the reviewed core (Linux x86_64, glibc, CPython 3.12)

Inspect the manifest and lock first:
`tools/dev-core-linux-cp312.manifest.json` and
`tools/dev-core-linux-cp312.lock`. The four wheel downloads total 42,360,881
bytes. They are not vendored here. The commands below assume the repository
root, Python 3.12 and curl are available, and the user explicitly approves
the local installation.

1. Download only the exact manifest URLs, verifying each archive without
   executing it. This creates a temporary local wheelhouse.

   ```bash
   WHEELHOUSE="$(mktemp -d)"
   export WHEELHOUSE
   python3 - <<'PY'
   import hashlib
   import json
   import os
   from pathlib import Path
   import subprocess
   from urllib.parse import urlparse

   manifest = json.loads(Path("tools/dev-core-linux-cp312.manifest.json").read_text())
   dest = Path(os.environ["WHEELHOUSE"])
   for item in manifest["wheels"]:
       url = urlparse(item["url"])
       if url.scheme != "https" or url.hostname != "files.pythonhosted.org":
           raise SystemExit("Refusing unexpected source")
       name = item["filename"]
       if Path(name).name != name or not name.endswith(".whl"):
           raise SystemExit("Refusing unexpected file name")
       wheel = dest / name
       subprocess.run(["curl", "--fail", "--silent", "--show-error",
                       "--proto", "=https", "--max-time", "180",
                       "--max-filesize", str(item["size_bytes"]),
                       "--output", str(wheel), item["url"]], check=True)
       with wheel.open("rb") as f:
           digest = hashlib.file_digest(f, "sha256").hexdigest()
       if wheel.stat().st_size != item["size_bytes"] or digest != item["sha256"]:
           wheel.unlink()
           raise SystemExit("Wheel verification failed: " + name)
       print("Verified:", name)
   PY
   ```

2. Create a new local virtual environment and install offline from the verified
   archives. Do not overwrite an existing environment. These exact four
   distributions have no declared dependencies on the reviewed target. The
   coverage wheel has a conditional startup .pth hook; its content was examined
   and its triggering variables are unset for this installation.

   ```bash
   test ! -e .tools/dev-venv &&
   python3 -m venv .tools/dev-venv &&
   env -u COVERAGE_PROCESS_START -u COVERAGE_PROCESS_CONFIG \
     .tools/dev-venv/bin/python -m pip --isolated --disable-pip-version-check \
     install --no-index --no-deps --only-binary=:all: --require-hashes \
     --find-links "$WHEELHOUSE" -r tools/dev-core-linux-cp312.lock
   .tools/dev-venv/bin/python -m pip --isolated check
   ```

3. Run version and smoke checks before assigning tools to agents. Set
   `PATH="$PWD/.tools/dev-venv/bin:$PATH"` only in an authorized agent's working
   shell, or invoke the full local paths. Record the actual executable version,
   test result, and benchmark context. Do not treat a PATH assignment as
   installation proof. Never commit the environment, caches or wheelhouse.

Client platforms other than the tested target (including Windows, macOS,
ARM, musl, and other Python versions) require their own verified wheel set
and hash lock. The lock deliberately rejects alternate artifacts.

## Extend the stack (not a ready-to-install lock)

`requirements-dev.in` is a version input, not a complete transitive lock.
Review the dependency resolution on the intended platform, using download-only
mode with official PyPI binaries if authorized. Before installation, verify
upstream SHA-256 and wheel RECORD entries, dependencies, supported tags,
licenses and startup hooks for every wheel; pin the whole closure with hashes.
Create a distinct environment and repeat offline installation and smoke tests.
Do not infer that pytest, Hypothesis, mypy or pytest-benchmark are installed
from the existence of this input file. Hyperfine's installation and integrity
review are separately platform-specific.

## Measured installation receipt

Linux x86_64 glibc / CPython 3.12, isolated project venv; no system install.
All four official wheels matched release SHA-256 and size. All recorded
archive hashes and lengths checked: Ruff 9 entries, coverage 62, CMake 4,300,
Ninja 12. Offline pip installation exited 0; pip check found no broken
requirements. Executable version checks matched the lock, with Ninja reporting
`1.13.2.git.kitware.jobserver-pipe-1`.

Functional smoke checks:

- Ruff: clean six-statement Python reference script passed.
- coverage.py: six statements and two branches covered, 100% on that script.
- CMake / Ninja: configure and build a minimal compiler-free project succeeded.
- CTest: one test passed out of one (0.01 seconds reported).
- These checks prove the tool launch and smoke workflows, not the game's test
  coverage, availability of a native C/C++ compiler, or a performance gain.
  No speedup is claimed.

## Agent workflow

Use the baseline reproducible Forge tests first; optional tools supplement
them, never replace reference checks. Each worker should own a disjoint
path or experiment, record the exact environment and command, and return
measured before/after results on equivalent workloads. Preserve the fastest
correct implementation, not whichever language or tool is fashionable.
