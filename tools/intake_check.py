#!/usr/bin/env python3
"""Preflight a contribution directory or ZIP. Never extracts, executes, or publishes."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import unicodedata
import zipfile

MANIFEST = "CONTRIBUTION_MANIFEST.json"
MAX_FILE = 32 * 1024 * 1024
MAX_TOTAL = 256 * 1024 * 1024
MAX_MEMBERS = 5000
MAX_ARCHIVE = MAX_TOTAL + 16 * 1024 * 1024
PRIVATE_PARTS = {
    ".git", ".hg", ".svn", ".aws", ".ssh", ".gnupg", ".codex", ".claude",
    ".agents", ".venv", "node_modules", "__pycache__", ".cache",
    "chat_history", "chat_exports", "private", "weights", "checkpoints",
}
BLOCKED_NAMES = {
    "credentials", "credentials.json", "secrets.json", "secrets.yaml",
    "secrets.yml", "token.json", "tokens.json", "auth.json", "id_rsa",
    "id_ed25519", "cookies.json", "session.json", "chat.jsonl",
}
BLOCKED_SUFFIXES = {
    ".pem", ".p12", ".pfx", ".key", ".sqlite", ".sqlite3", ".db",
    ".zip", ".tar", ".tar.gz", ".tgz", ".7z", ".rar", ".gz", ".xz",
    ".bz2", ".zst", ".safetensors", ".gguf", ".pt", ".pth", ".ckpt",
}
PATTERNS = {
    "private-key": rb"-----BEGIN (?:[A-Z0-9 ]{0,40})PRIVATE KEY-----",
    "github-token": rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{35,})",
    "aws-key-id": rb"(?:AKIA|ASIA)[A-Z0-9]{16}",
    "slack-token": rb"xox[baprs]-[A-Za-z0-9-]{20,}",
    "api-key-token": rb"(?:sk-(?:proj-)?[A-Za-z0-9_-]{25,}|sk_live_[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_-]{35})",
    "credential-assignment": rb"""(?i)(?:api[_-]?key|secret[_-]?key|access[_-]?token|password|client[_-]?secret)\s*["']?\s*[:=]\s*["'][^"'\r\n]{12,}["']""",
}
HEX = re.compile(r"^[a-f0-9]{64}$")
SPDX_LIKE = re.compile(r"^[A-Za-z0-9().+ -]{1,120}$")


def normalized_path(name: str) -> str:
    """Reject non-portable, traversing, ambiguous, or private paths."""
    if not name or len(name) > 1024 or name.startswith("/") or "\\" in name or "\x00" in name:
        raise ValueError("unsafe absolute or non-portable path")
    if any(unicodedata.category(c) in {"Cc", "Cf"} for c in name):
        raise ValueError("control characters in path")
    if unicodedata.normalize("NFKC", name) != name:
        raise ValueError("non-canonical Unicode path")
    parts = name.split("/")
    if any(p in {"", ".", ".."} or ":" in p or p.endswith((".", " ")) for p in parts):
        raise ValueError("unsafe or ambiguous path component")
    for part in parts:
        folded = part.casefold()
        stem = folded.split(".")[0]
        if stem in {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}:
            raise ValueError("reserved device path")
        if folded in PRIVATE_PARTS or folded.startswith(".env") or folded in BLOCKED_NAMES:
            raise ValueError("private or generated path")
    if any(parts[-1].casefold().endswith(ext) for ext in BLOCKED_SUFFIXES):
        raise ValueError("nested archive, credential, database or model artifact")
    return unicodedata.normalize("NFKC", str(PurePosixPath(*parts))).casefold()


def digested(path: str, data: bytes, errors: list[str], manual: list[str]) -> str:
    for label, regex in PATTERNS.items():
        if re.search(regex, data):
            errors.append(f"{path}: potential secret ({label}); value withheld")
    try:
        data.decode("utf-8")
        if b"\x00" in data:
            manual.append(f"{path}: binary or null-containing; manually verify provenance and content")
    except UnicodeDecodeError:
        manual.append(f"{path}: binary; manually verify provenance, metadata and content")
    return hashlib.sha256(data).hexdigest()


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def check(source: Path) -> dict:
    errors: list[str] = []
    manual: list[str] = []
    hashes: dict[str, str] = {}
    manifest_data: bytes | None = None
    seen: set[str] = set()
    files: set[str] = set()
    total = 0
    members = 0

    def accept_name(name: str, is_dir: bool = False) -> bool:
        nonlocal members
        members += 1
        if members > MAX_MEMBERS:
            raise ValueError("member limit exceeded")
        try:
            normalized = normalized_path(name)
        except ValueError as err:
            errors.append(f"{name!r}: {err}")
            return False
        if normalized in seen:
            errors.append(f"{name!r}: duplicate or case/Unicode-colliding path")
            return False
        seen.add(normalized)
        ancestors = normalized.split("/")[:-1]
        if any("/".join(ancestors[:i]) in files for i in range(1, len(ancestors) + 1)):
            errors.append(f"{name!r}: parent path is also a file")
            return False
        if not is_dir:
            if any(item.startswith(normalized + "/") for item in seen):
                errors.append(f"{name!r}: file path conflicts with a directory")
                return False
            files.add(normalized)
        return True

    def consume(name: str, size: int, reader) -> None:
        nonlocal total, manifest_data
        if size > MAX_FILE or size < 0:
            errors.append(f"{name}: file-size budget exceeded")
            return
        total += size
        if total > MAX_TOTAL:
            raise ValueError("total uncompressed byte budget exceeded")
        data = reader(MAX_FILE + 1)
        if len(data) != size:
            errors.append(f"{name}: size changed or does not match declaration")
            return
        hashes[name] = digested(name, data, errors, manual)
        if name == MANIFEST:
            manifest_data = data

    try:
        if source.is_symlink():
            raise ValueError("source cannot be a symlink")
        if source.is_dir():
            def walk_error(err):
                raise err
            for root, dirs, names in os.walk(source, followlinks=False, onerror=walk_error):
                dirs.sort()
                names.sort()
                for dirname in list(dirs):
                    item = Path(root, dirname)
                    rel = item.relative_to(source).as_posix()
                    if item.is_symlink():
                        errors.append(f"{rel}: symlink directory")
                        dirs.remove(dirname)
                    elif not accept_name(rel, is_dir=True):
                        dirs.remove(dirname)
                for name in names:
                    item = Path(root, name)
                    rel = item.relative_to(source).as_posix()
                    mode = item.lstat().st_mode
                    if not stat.S_ISREG(mode):
                        errors.append(f"{rel}: symlink or special file")
                        continue
                    if not accept_name(rel):
                        continue
                    # O_NOFOLLOW prevents reading a symlink if swapped after lstat on POSIX.
                    fd = os.open(item, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
                    with os.fdopen(fd, "rb") as stream:
                        current = os.fstat(stream.fileno())
                        if not stat.S_ISREG(current.st_mode):
                            errors.append(f"{rel}: special file")
                            continue
                        if current.st_nlink != 1:
                            errors.append(f"{rel}: hardlinked file; stage a regular independent copy")
                            continue
                        consume(rel, current.st_size, stream.read)
        elif source.is_file() and zipfile.is_zipfile(source):
            if source.stat().st_size > MAX_ARCHIVE:
                raise ValueError("compressed archive byte budget exceeded")
            with zipfile.ZipFile(source) as archive:
                if len(archive.infolist()) > MAX_MEMBERS:
                    raise ValueError("member limit exceeded")
                for info in archive.infolist():
                    directory = info.is_dir()
                    original = info.orig_filename
                    if original != info.filename:
                        errors.append("ZIP filename contains a NUL or truncated name")
                        continue
                    name = original[:-1] if directory else original
                    mode = (info.external_attr >> 16) & 0xFFFF
                    file_type = stat.S_IFMT(mode)
                    if file_type not in {0, stat.S_IFDIR if directory else stat.S_IFREG}:
                        errors.append(f"{name!r}: symlink or special ZIP entry")
                        continue
                    if info.flag_bits & 1:
                        errors.append(f"{name!r}: encrypted ZIP entry")
                        continue
                    if not accept_name(name, is_dir=directory):
                        continue
                    if not directory:
                        if info.file_size > MAX_FILE:
                            errors.append(f"{name}: file-size budget exceeded")
                            continue
                        with archive.open(info) as stream:
                            consume(name, info.file_size, stream.read)
        else:
            raise ValueError("expected an ordinary staged directory or ZIP")
    except (ValueError, OSError, RuntimeError, NotImplementedError, zipfile.BadZipFile) as err:
        errors.append(f"cannot inspect input: {type(err).__name__}: {err}")

    records: dict[str, str] = {}
    if manifest_data is None:
        errors.append(f"missing root {MANIFEST}")
    else:
        try:
            data = json.loads(manifest_data, object_pairs_hook=_unique_object)
            if not isinstance(data, dict) or data.get("format_version") != 1:
                raise ValueError("expected manifest object with format_version 1")
            if not isinstance(data.get("summary"), str) or not data["summary"].strip():
                raise ValueError("summary must be a nonempty string")
            if not isinstance(data.get("files"), list):
                raise ValueError("files must be an array")
            for record in data["files"]:
                if not isinstance(record, dict):
                    raise ValueError("file records must be objects")
                name, sha, origin, license_id = (record.get(k) for k in ("path", "sha256", "origin", "license"))
                if not isinstance(name, str) or name == MANIFEST:
                    raise ValueError("file record needs a path other than the manifest itself")
                normalized_path(name)
                if name in records:
                    raise ValueError("duplicate manifest path")
                if not isinstance(sha, str) or not HEX.fullmatch(sha):
                    raise ValueError("invalid manifest sha256")
                if not isinstance(origin, str) or not origin.strip() or origin.casefold().strip() in {"unknown", "todo", "tbd"}:
                    raise ValueError("each file needs a concrete origin")
                if (not isinstance(license_id, str) or not SPDX_LIKE.fullmatch(license_id)
                        or license_id.casefold().strip() in {"unknown", "todo", "tbd", "none", "unlicensed", "noassertion"}):
                    raise ValueError("each file needs a specific license identifier or reviewed license expression")
                records[name] = sha
            expected = set(hashes) - {MANIFEST}
            for missing in sorted(expected - records.keys()):
                errors.append(f"{missing}: not declared in manifest")
            for missing in sorted(records.keys() - expected):
                errors.append(f"{missing}: declared file missing from inspected contribution")
            for name in sorted(expected & records.keys()):
                if hashes[name] != records[name]:
                    errors.append(f"{name}: SHA-256 mismatch")
        except (ValueError, TypeError, UnicodeError) as err:
            errors.append(f"invalid manifest: {err}")
    return {
        "status": "PASS_PREFLIGHT_ONLY" if not errors else "REJECT",
        "files": len(hashes), "bytes": total, "errors": errors,
        "manual_review": manual,
        "notice": "Not a license, security, privacy, authorship or quality certification. Review all source, binary metadata, authorization and licenses before publishing; do not execute imported files before review.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="staged contribution directory or ZIP")
    args = parser.parse_args()
    report = check(args.source)
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["status"] == "PASS_PREFLIGHT_ONLY" else 1


if __name__ == "__main__":
    sys.exit(main())
