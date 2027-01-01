#!/usr/bin/env python3
"""Version-pinned Blood lane. Default is non-installing; local archive install is explicit."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

VERSION = "0.0.28"
ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    ("Linux", "x86_64"): ("linux-x86_64", "6722f48ec0407017595c0539682077132385607710f1657e3766884a6483365b"),
    ("Linux", "aarch64"): ("linux-arm64", "657610f36a2c0b04148a651f2f1308f58ef304e11f2991a4b7e0ad2207db1bce"),
    ("Darwin", "arm64"): ("macos-arm64", "67037f4b13d6e8eacfd9f320dac2a02f9f6fe393263bed06d02ba281db2d9ee1"),
}
MAX_ARCHIVE = 512 * 1024**2
MAX_EXPANDED = 4 * 1024**3
TOOL_HOME = ROOT / ".tools" / "blood" / VERSION


def host_asset() -> tuple[str, str]:
    key = (platform.system(), platform.machine())
    if key not in ASSETS:
        raise ValueError(f"No automatic package for {key}; see docs/BLOOD.md")
    platform_name, checksum = ASSETS[key]
    return f"blood-{VERSION}-{platform_name}.tar.gz", checksum


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def plan() -> dict:
    name, sha = host_asset()
    return {"version": VERSION, "filename": name, "sha256": sha,
            "url": f"https://github.com/anomalyco/blood/releases/download/v{VERSION}/{name}",
            "offline": True, "install_target": str(TOOL_HOME.relative_to(ROOT)),
            "native_build": "requires supported LLVM/Clang", "system_install": False}


def approved_member(member: tarfile.TarInfo) -> bool:
    name = member.name
    path = PurePosixPath(name)
    if not name or path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name:
        return False
    return bool((member.isfile() or member.isdir()) and member.size >= 0
                and not member.mode & 0o6000)


def version_ok(output: str) -> bool:
    return bool(re.match(rf"^blood {re.escape(VERSION)}(?:\s|$)", output.strip()))


def isolated_env(home: Path) -> dict[str, str]:
    # Explicitly no inherited credentials. Compiler can only find system binaries.
    env = {"PATH": os.defpath, "HOME": str(home), "TMPDIR": str(home),
           "BLOOD_OFFLINE": "1", "BLOOD_TOOLCHAIN": "local",
           "BLOOD_TOOLCHAIN_AUTO": "0", "BLOOD_CALLS": "off"}
    if "SYSTEMROOT" in os.environ:  # Windows manual install support
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    return env


def run_blood(binary: Path, args: list[str], *, cwd: Path, timeout: int, clang: Path | None = None) -> dict:
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="forge-blood-home-") as home:
        env = isolated_env(Path(home))
        if clang is not None:
            env["BLOOD_CC"] = str(clang)
        result = subprocess.run([str(binary.resolve()), *args], cwd=cwd,
                                env=env, capture_output=True,
                                text=True, timeout=timeout, check=False)
    return {"argv": args, "exit": result.returncode, "seconds": round(time.monotonic() - start, 4),
            "stdout": result.stdout[-8000:], "stderr": result.stderr[-8000:]}


def install_local(archive: Path) -> Path:
    info = plan()
    archive = archive.resolve(strict=True)
    if not archive.is_file() or archive.stat().st_size > MAX_ARCHIVE:
        raise ValueError("Archive absent, not regular, or over size limit")
    if TOOL_HOME.exists() or TOOL_HOME.is_symlink():
        raise ValueError("Destination already exists; refusing overwrite")
    for parent in (ROOT / ".tools", TOOL_HOME.parent):
        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise ValueError("Toolchain parent must be a real local directory")
        parent.mkdir(mode=0o700, exist_ok=True)
    # Copy before hash/use, so a concurrent change to the original cannot swap payload.
    with tempfile.TemporaryDirectory(prefix="forge-blood-stage-", dir=TOOL_HOME.parent) as tmp:
        stage = Path(tmp)
        snapshot = stage / "payload.tar.gz"
        with archive.open("rb") as source, snapshot.open("xb") as dest:
            copied = 0
            while block := source.read(1024 * 1024):
                copied += len(block)
                if copied > MAX_ARCHIVE:
                    raise ValueError("Archive grew beyond size limit")
                dest.write(block)
        if digest(snapshot) != info["sha256"]:
            raise ValueError("SHA-256 does not match official immutable release pin")
        tree = stage / "toolchain"
        tree.mkdir(mode=0o700)
        with tarfile.open(snapshot, mode="r:gz") as tar:
            members = []
            total = 0
            seen: set[PurePosixPath] = set()
            for member in tar:
                if not approved_member(member):
                    raise ValueError(f"Unsafe member: {member.name!r}")
                canonical = PurePosixPath(member.name)
                if canonical in seen:
                    raise ValueError(f"Duplicate archive path: {member.name!r}")
                seen.add(canonical)
                total += member.size
                if total > MAX_EXPANDED or len(members) >= 100000:
                    raise ValueError("Archive expands beyond configured limits")
                members.append(member)
            tar.extractall(tree, members=members, filter="data")
        binary = tree / "blood"
        if not binary.is_file() or not (tree / "std-store" / "sysroot.k2").is_file():
            raise ValueError("Expected compiler and sysroot not present")
        binary.chmod(binary.stat().st_mode | 0o100)
        verdict = run_blood(binary, ["--version"], cwd=stage, timeout=45)
        if verdict["exit"] or not version_ok(verdict["stdout"]):
            raise ValueError(f"Compiler version smoke check failed: {verdict}")
        (tree / "forge-release.json").write_text(json.dumps(info, indent=2) + "\n")
        # Exclusive lock avoids two cooperating installers racing publication.
        lock = TOOL_HOME.parent / ".install.lock"
        lock.mkdir()
        try:
            if TOOL_HOME.exists() or TOOL_HOME.is_symlink():
                raise ValueError("Destination appeared; refusing overwrite")
            tree.rename(TOOL_HOME)
        finally:
            lock.rmdir()
    return TOOL_HOME / "blood"


def resolve_blood(explicit: str | None) -> Path | None:
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_file():
            raise ValueError("Specified compiler does not exist")
        return path.resolve()
    local = TOOL_HOME / ("blood.exe" if platform.system() == "Windows" else "blood")
    if local.is_file():
        return local.resolve()
    candidate = shutil.which("blood")
    return Path(candidate).resolve() if candidate else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", action="store_true", help="print upstream asset URL/hash; no download")
    parser.add_argument("--install", type=Path, metavar="ARCHIVE", help="explicit local pinned archive install")
    parser.add_argument("--blood", help="use an existing Blood executable; version checked")
    parser.add_argument("--test", choices=["vm", "native"], help="run compiler check + selected test engine")
    parser.add_argument("--clang", help="explicit trusted local Clang executable for native engine")
    parser.add_argument("--require", action="store_true", help="return nonzero when compiler absent")
    args = parser.parse_args()
    if args.plan and (args.install or args.test or args.blood or args.clang):
        parser.error("--plan is read-only; use it separately")
    if args.install and args.blood:
        parser.error("choose --install or --blood")
    if args.clang and args.test != "native":
        parser.error("--clang is only meaningful with --test native")
    try:
        if args.plan:
            print(json.dumps(plan(), indent=2))
            return 0
        clang = Path(args.clang).expanduser().resolve(strict=True) if args.clang else None
        if clang is not None and (not clang.is_file() or not os.access(clang, os.X_OK)):
            raise ValueError("Explicit Clang executable is not available")
        compiler = install_local(args.install) if args.install else resolve_blood(args.blood)
        if compiler is None:
            print(json.dumps({"status": "FALLBACK", "blood": "not installed",
                              "required": bool(args.require or args.test),
                              "next": "python3 tools/blood_preflight.py --plan"}, indent=2))
            return 1 if args.require or args.test else 0
        verdict = run_blood(compiler, ["--version"], cwd=ROOT, timeout=45)
        if verdict["exit"] or not version_ok(verdict["stdout"]):
            print(json.dumps({"status": "HOLD", "version": verdict}, indent=2))
            return 1
        reports = [verdict]
        if args.test:
            for command in (["check"], ["test", "--engine", args.test], ["lint"]):
                report = run_blood(compiler, command, cwd=ROOT / "blood", timeout=300, clang=clang)
                reports.append(report)
                if report["exit"] != 0:
                    print(json.dumps({"status": "HOLD", "reports": reports}, indent=2))
                    return 1
        print(json.dumps({"status": "PASS_VERSION" if not args.test else "PASS_TESTS",
                          "version": VERSION, "engine": args.test, "reports": reports}, indent=2))
        return 0
    except (OSError, ValueError, tarfile.TarError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "HOLD", "error": str(error)}, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
