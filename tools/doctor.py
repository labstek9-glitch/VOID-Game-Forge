"""Report local tool availability; no installs, credentials, or network calls."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

COMMANDS = {
    "python3": ["--version"], "git": ["--version"], "node": ["--version"],
    "blender": ["--version"], "godot": ["--version"], "ffmpeg": ["-version"],
    "blood": ["--version"], "cmake": ["--version"], "ninja": ["--version"],
    "hyperfine": ["--version"], "gcc": ["--version"], "clang": ["--version"],
    "gltfpack": ["-h"], "gltf-validator": ["--version"], "zstd": ["--version"],
    "rg": ["--version"], "ruff": ["--version"],
}
def probe():
    result = {}
    for name, options in COMMANDS.items():
        local = Path(__file__).resolve().parent.parent / ".tools" / "blood" / "0.0.28" / ("blood.exe" if sys.platform == "win32" else "blood")
        exe = str(local) if name == "blood" and local.is_file() else shutil.which(name)
        if not exe:
            result[name]={"status":"missing"}; continue
        try:
            run=subprocess.run([exe,*options],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=5,check=False)
            lines=[line for line in run.stdout.strip().splitlines() if not line.startswith("Fontconfig error:")]; result[name]={"status":"available" if run.returncode==0 else "probe_warning","version":(lines or [""])[0][:160],"returncode":run.returncode}
        except (OSError,subprocess.TimeoutExpired):
            result[name]={"status":"probe_failed"}
    return result
if __name__=="__main__":
    report=probe(); print(json.dumps(report,indent=2))
    sys.exit(0 if report["python3"]["status"]=="available" else 1)
