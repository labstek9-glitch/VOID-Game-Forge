"""Run the local, read-only Blender/CPU verification gate on a reviewed 3D asset."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time

GLB_JSON_LIMIT = 64 * 1024 * 1024


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def inspect_glb(path: Path) -> dict:
    """Read only GLB header and JSON; reject externally referenced data."""
    with path.open("rb") as f:
        head = f.read(20)
        if len(head) != 20:
            raise ValueError("truncated GLB header")
        magic, version, total, chunk_size, chunk_type = struct.unpack("<4sIIII", head)
        if magic != b"glTF" or version != 2 or total != path.stat().st_size:
            raise ValueError("invalid GLB v2 header or file length")
        if chunk_type != 0x4E4F534A or not 0 < chunk_size <= GLB_JSON_LIMIT or chunk_size > total - 20:
            raise ValueError("invalid/oversized GLB JSON chunk")
        doc = json.loads(f.read(chunk_size))
        if not isinstance(doc, dict):
            raise ValueError("GLB JSON must be an object")
        for kind in ("images", "buffers"):
            for item in doc.get(kind, []):
                if not isinstance(item, dict):
                    raise ValueError("invalid GLB " + kind)
                if "uri" in item and not str(item["uri"]).startswith("data:"):
                    raise ValueError("GLB must be self-contained; external " + kind + " URI refused")
        return {"json_bytes": chunk_size, "self_contained_core_uris": True}


def png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as f:
        header = f.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError("not a PNG with an IHDR")
    return struct.unpack(">II", header[16:24])


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True, help="Reviewed input, .glb or .blend")
    p.add_argument("--out", type=Path, required=True, help="New output directory; cannot overwrite")
    p.add_argument("--blender", default="blender", help="Installed local Blender executable")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--height", type=int, default=480)
    p.add_argument("--threads", type=int, default=max(1, min(4, os.cpu_count() or 1)))
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--size-min", type=float, help="Smallest acceptable longest world dimension (metres)")
    p.add_argument("--size-max", type=float, help="Largest acceptable longest world dimension (metres)")
    p.add_argument("--cleanup-exact-duplicates", action="store_true",
                   help="GLB only: make a separate cleaned Blender copy; never edit source")
    return p


def run(argv=None) -> int:
    p = parser()
    a = p.parse_args(argv)
    try:
        source = a.input.resolve(strict=True)
        out = a.out.absolute()
        if out.exists() or out.is_symlink():
            raise ValueError("output directory must not already exist")
        if not source.is_file() or source.suffix.lower() not in (".glb", ".blend"):
            raise ValueError("input must be a reviewed local GLB or BLEND file")
        if not (64 <= a.width <= 4096 and 64 <= a.height <= 4096 and
                1 <= a.samples <= 1024 and 1 <= a.threads <= 64 and 1 <= a.timeout <= 7200):
            raise ValueError("resolution 64–4096, samples 1–1024, threads 1–64, timeout 1–7200 seconds")
        for v in (a.size_min, a.size_max):
            if v is not None and (not math.isfinite(v) or v <= 0):
                raise ValueError("size bounds must be positive finite numbers")
        if a.size_min is not None and a.size_max is not None and a.size_min > a.size_max:
            raise ValueError("size bounds reversed")
        if a.cleanup_exact_duplicates and source.suffix.lower() != ".glb":
            raise ValueError("automatic duplicate cleanup is deliberately GLB-only")
        blender = shutil.which(a.blender)
        if not blender:
            raise ValueError("Blender not installed or not on PATH; no renderer substitution")
        preflight = inspect_glb(source) if source.suffix.lower() == ".glb" else {
            "blend_opened_without_python_autoexec": True,
            "notice": "Reviewed Blender file only; may refer to authorized local assets.",
        }
        source_before = sha256(source)
        out.mkdir(parents=True, exist_ok=False)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        p.error(str(exc))
    worker = Path(__file__).resolve().with_name("blender_gate_worker.py")
    cmd = [blender, "--background", "--factory-startup", "--disable-autoexec",
           "--threads", str(a.threads), "--python-exit-code", "1", "--python", str(worker),
           "--", "--input", str(source), "--out", str(out),
           "--width", str(a.width), "--height", str(a.height), "--samples", str(a.samples)]
    for flag, val in (("--size-min", a.size_min), ("--size-max", a.size_max)):
        if val is not None:
            cmd.extend([flag, str(val)])
    if a.cleanup_exact_duplicates:
        cmd.append("--cleanup-exact-duplicates")
    start = time.perf_counter()
    error = None
    returncode = None
    try:
        with (out / "blender.log").open("wb") as log:
            result = subprocess.run(cmd, cwd=out, stdout=log, stderr=subprocess.STDOUT,
                                    timeout=a.timeout, check=False)
            returncode = result.returncode
        if returncode:
            error = "Blender worker returned nonzero"
    except subprocess.TimeoutExpired:
        error = "Blender exceeded bounded timeout"
    except OSError as exc:
        error = str(exc)
    after = sha256(source)
    if after != source_before:
        error = "input hash changed; reject"
    try:
        audit = json.loads((out / "audit.json").read_text())
        if audit.get("status") != "PASS":
            error = error or "geometry/material/scale validation failed"
        if png_dimensions(out / "proof.png") != (a.width, a.height):
            error = error or "render dimensions do not match request"
        if a.cleanup_exact_duplicates and not (out / "cleaned.blend").is_file():
            error = error or "cleaned copy missing"
    except (OSError, ValueError, AttributeError):
        error = error or "required audit or actual PNG proof not readable"
    artifact_names = ("audit.json", "proof.png", "cleaned.blend", "blender.log")
    artifacts = {name: {"bytes": (out / name).stat().st_size, "sha256": sha256(out / name)}
                 for name in artifact_names if (out / name).is_file()}
    receipt = {"status": "PASS" if error is None else "HOLD", "error": error,
               "source_name": source.name, "source_bytes": source.stat().st_size,
               "source_sha256_before": source_before, "source_sha256_after": after,
               "source_unchanged": source_before == after, "preflight": preflight,
               "engine": "Blender Cycles CPU", "wall_seconds": time.perf_counter() - start,
               "requested_resolution": [a.width, a.height], "samples": a.samples,
               "threads": a.threads, "blender_returncode": returncode,
               "artifacts": artifacts,
               "limitations": "Local structural/render proof only; visual likeness, texture fidelity, animation, game-engine runtime and AAA quality require separate evidence."}
    (out / "gate_receipt.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    print(receipt["status"] + ": " + (error or str(out / "gate_receipt.json")))
    return 0 if error is None else 1


if __name__ == "__main__":
    sys.exit(run())
