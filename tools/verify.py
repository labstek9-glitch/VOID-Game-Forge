"""Run scoped checks; optional engines require explicit flags. No downloads."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--node",action="store_true",help="require Node.js for legacy tests")
    p.add_argument("--blood",choices=("vm","native"),help="require exact pinned Blood and selected engine")
    p.add_argument("--godot",action="store_true",help="require Godot and execute actual headless scene test")
    a=p.parse_args()
    cmds=[[sys.executable,"-m","unittest","discover","-s","tests","-v"],[sys.executable,"blood/test_reference.py"]]
    if shutil.which("node"): cmds += [["node","legacy/test-isosurface.mjs"],["node","legacy/test-software-renderer.mjs"],["node","legacy/test-mesh-topology.mjs"]]
    elif a.node: p.error("Node.js required but unavailable")
    else: print("SKIP Node.js: not installed",flush=True)
    if a.blood: cmds += [[sys.executable,"tools/blood_preflight.py","--test",a.blood]]
    else: print("SKIP Blood execution: choose --blood vm or native",flush=True)
    if a.godot:
        if not shutil.which("godot"): p.error("Godot required but unavailable")
        cmds += [["godot","--headless","--path","adapters/godot","--","--smoke"]]
    else: print("SKIP Godot engine: choose --godot",flush=True)
    for cmd in cmds:
        print("RUN",*cmd,flush=True)
        try: subprocess.run(cmd,cwd=ROOT,timeout=960 if "tools/blood_preflight.py" in cmd else 180,check=True)
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired,OSError):
            print("FAIL",*cmd,flush=True); return 1
    print("PASS: all selected checks",flush=True); return 0
if __name__=="__main__": raise SystemExit(main())
