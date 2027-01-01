# Importing a game-development workflow from Claude Code

The goal is to preserve useful, reproducible engineering work, not entire conversations or service internals. Stage and retain exact authorized archives privately; publish audited rights-cleared reusable subsets only. For production 3D run the actual candidate through local Blender verification and CPU render per [agent quickstart](AGENT-QUICKSTART.md). You do not need to connect Claude to GitHub to contribute.

## Start here

1. Open the public repository. Copy its HTTPS clone URL from GitHub's **Code** button.
2. If your Claude workspace has terminal and network access, run `git clone https://github.com/labstek9-glitch/VOID-Game-Forge.git void-game-forge`. A public clone requires no GitHub account. Read `README.md`, `CONTRIBUTING.md` and this file.
3. In the **existing Claude Code chat/workspace** that contains the previous game and graphics work, paste the prompt below. Ask it to make a standalone export, not change your active game.
4. Download the resulting ZIP from Claude. Upload that ZIP to your coordinator or place it in a local review directory. Do not upload it publicly yet.
5. Run the Forge intake check locally. Once the human review and tests pass, publish selected content through a scoped contribution.

## Copy this prompt into Claude Code

> Prepare a portable contribution for **VOID Game Forge** from the reusable game-development tools and improvements you actually created in this workspace.
>
> Preserve the active project unchanged. First inventory the source, tests, render scripts, asset pipelines, Blood-compatible native primitives, build/QA tools, benchmark harnesses and geometry/math improvements. Prioritize useful original general-purpose tools, not whole project copies.
>
> Stage a new, separate folder. Copy only code and assets I own or have explicit permission to redistribute. Do not include proprietary service/system prompts, unauthorized third-party source, token logs, chat exports, account details, credentials, private paths, raw reference photos, private character likenesses, copyrighted game assets, downloaded weights, or large caches. Keep third-party components as documented upstream dependencies unless redistribution rights are verified. Do not execute unreviewed installer scripts or spend money. If provenance is uncertain, omit the item and document it in a private report, **outside the export**.
>
> Each included subsystem must have a short README, supported platforms, exact dependencies and versions, a reproducible setup recipe, relevant tests and an example. Include measured performance data only alongside the exact workload, environment, old baseline, raw sample timings and correctness gate; clearly label untested claims and hardware-specific results. Include applicable license texts/notices and credit upstream authors. Use Blood for compatible tested primitives, retain portable fallbacks, and do not imply all code must be rewritten in Blood.
>
> Make a root `CONTRIBUTION_MANIFEST.json` with `format_version: 1`, a short summary, and a `files` array listing **every** exported file except that manifest. For each, provide relative POSIX path, lowercase SHA-256 of exact bytes, concrete origin, and applicable SPDX license identifier or reviewed license expression. Include only files you actually inspected. Recompute hashes after the final edits. Do not put placeholders or unverified license assertions in the manifest.
>
> Provide a ZIP with the manifest at its root (not inside another wrapper directory), the files, evidence and tests. Do not publish anything, connect a GitHub account, ask for tokens, or change the original workspace. Give me the export and a concise description of what was included, excluded and still needs testing. Do not claim all prior work was recovered if its source is unavailable.

## Validate before transferring

Use the standard-library-only preflight from the Forge checkout:

```sh
python3 tools/intake_check.py /path/to/claude-export.zip
```

The command reads ZIP entries directly; it never extracts, executes, installs, or publishes them. It rejects unsafe paths, collisions, credential-like signatures, certain private files, nested archives/weights, oversized content, incorrect manifest hashes and missing provenance declarations. It flags binary files for manual review. A pass is a screening result only. Inspect **all** included content and license/ownership claims, including source comments, image metadata, generated code and binary contents. Treat the archive as untrusted. Don't execute imported scripts until independently reviewed.

For exports larger than the preflight limits (32 MiB per file, 256 MiB total uncompressed, 5,000 entries), split into independent contributions rather than bypass the safety check.

## Optional GitHub integration

Only if you personally want Claude to push changes from its host:

- Authenticate GitHub through its official CLI (`gh auth login`) or GitHub Desktop/browser on that host. Follow the official tool's interactive flow; never hand credentials to an AI or paste them into chat, code or a ZIP.
- Confirm `gh auth status` and the intended user/repo. Use a fork or feature branch, not direct changes to the public default branch.
- Create a pull request with scoped changes, manifest, license evidence, test outputs and measured benchmark comparisons; review it before merge. See [GitHub CLI authentication](https://cli.github.com/manual/gh_auth_login) and [creating a pull request](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request).

If Claude cannot access GitHub, use the download/upload workflow above. The coordinator can perform the public-repo contribution after review, while Claude stays disconnected.

## Restore an authorized 13-part compact Forge export

When you already have all parts in a private local directory, the separate
standard-library restore helper reconstructs the compact tree without running the
exported installer, executable, or Python scripts. This is not the public
contribution intake gate.

```sh
python3 tools/claude_restore.py --assemble --out /path/to/new-private-restore /path/to/archives/VOID_FORGE_*of_13.zip
```

The new destination must not exist. All entries and declared manifest hashes are
verified; split XZ worlds are streamed under explicit size and memory ceilings
and verified against their expected byte counts and SHA-256. On failure the
staging directory is discarded. The receipt proves integrity only; private
character, user/reference images, uncertain assets, bundled executables and
scripts still require individual review before public release or execution.
Use the actual local Blender gate on a reviewed output; do not run imported
scripts or blindly merge the restored tree into an existing game repo.

Initial imported compact edition: 13 ZIPs, 1,680 files, 1,679 manifest hashes;
all eight split assets independently reconstructed. The older full-resolution
edition is preserved separately; its older manifest references four files which
were absent. Compact and full-resolution are not interchangeable.
