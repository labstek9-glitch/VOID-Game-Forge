# Contributing to VOID Game Forge

Keep contributions isolated and reproducible. This is a reusable game-development toolkit, not a place to dump private projects or unrelated dependencies.

## What we welcome

- Portable world generation, math, asset processing, rendering and simulation tools.
- Tested Blood-compatible CPU kernels with an independent reference or fallback.
- Engine adapters, visual quality checks, profiling tools, shader/texture workflows and original demo assets.
- Fixes with deterministic regression tests and benchmark improvements supported by raw measurements.

## Before submitting

1. Work in a dedicated branch or staged directory. Preserve the original source and stable release.
2. Describe what the contribution does, relevant platform requirements, exact dependency versions, build steps and fallback behavior. Avoid remote scripts that execute without review.
3. Include tests and the commands to reproduce them; for 3D production use the mandatory actual-candidate local Blender CPU verification gate in [AGENT-QUICKSTART.md](docs/AGENT-QUICKSTART.md). Preserve originals, cleanup only reviewed copies, and provide actual images and receipts. For target gameplay, verify its own engine separately. Document failures rather than suppressing them. For visual changes, supply original/licensed before/after renders with consistent camera and lighting.
4. Record benchmarks with source commit, baseline implementation, hardware, OS, compiler/runtime versions, thread count, problem size, repeated timing samples, memory units, correctness oracle and limitations. Never generalize isolated microbenchmarks to whole-game FPS or all computers.
5. Review ownership, redistribution rights and licenses for **all** source and assets. Do not ship private photos/character references, user data, credentials, saved sessions, proprietary prompts, private repository links, model weights, caches, or third-party content without permission. Preserve all required upstream notices. If rights are unknown, do not include the file.
6. Stage a narrow contribution with a root `CONTRIBUTION_MANIFEST.json` covering every staged file except the manifest. The schema is:

```json
{
  "format_version": 1,
  "summary": "A small description of the change",
  "files": [
    {
      "path": "example.py",
      "sha256": "<replace with actual lowercase SHA-256 of exact bytes>",
      "origin": "Contributor-authored original code, or verified upstream URL and revision",
      "license": "MIT"
    }
  ]
}
```

The illustration is not a ready-to-use manifest. Recompute all hashes after edits. Explicitly identify the actual license per file; don't use guessed labels. Use `python3 tools/intake_check.py /path/to/stage` or inspect the ZIP directly. The scanner only screens for common hazards and verifies declared hashes: it does not prove security, ownership, licensing, privacy or quality. Review before executing or publishing.

If you have a clean staged folder, compute hashes using the standard library (this prints paths and hashes, not secrets or file content):

```sh
python3 - /path/to/stage <<'PY'
from pathlib import Path
import hashlib, sys
root = Path(sys.argv[1])
for p in sorted(root.rglob("*")):
    if p.is_file() and not p.is_symlink() and p.name != "CONTRIBUTION_MANIFEST.json":
        print(hashlib.sha256(p.read_bytes()).hexdigest(), p.relative_to(root).as_posix())
PY
```

## Review and merge

- One owner per change. For larger changes, have an independent reviewer reproduce the correctness tests and check the benchmark's scope.
- Submit a scoped PR with source/asset provenance, setup/testing commands, measured evidence, known limits and clear rollback steps. Review all executable code manually before CI or local execution.
- No secret-bearing files, hidden telemetry, unreviewed dependency changes or paid resource usage in CI. No automatic publishing from imported ZIPs.
- Public repositories may be copied indefinitely. Publish only reviewed contributions.
- No direct push to stable branches as part of an import; merge after the relevant maintainer review.
- Contributions from Claude Code, Codex or another assistant are welcome under the same evidence and licensing rules. [Claude import instructions](docs/CLAUDE-IMPORT.md) work even with no GitHub account configured in that workspace.
