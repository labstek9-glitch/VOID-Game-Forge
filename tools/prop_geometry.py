"""Dependency-free, bounded, metre-scale profile-of-revolution prop geometry.

This original API adapts the general profile-revolution and per-corner UV
approach used in earlier owner-authored asset work. No external assets needed.
"""
from __future__ import annotations
import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path

Vec3 = tuple[float, float, float]
UV = tuple[float, float]

@dataclass(frozen=True)
class Mesh:
    vertices: tuple[Vec3, ...]
    triangles: tuple[tuple[int, int, int], ...]
    uv: tuple[tuple[UV, UV, UV], ...]

    def bounds(self) -> tuple[Vec3, Vec3]:
        return (tuple(min(v[d] for v in self.vertices) for d in range(3)),
                tuple(max(v[d] for v in self.vertices) for d in range(3)))

    def obj(self) -> str:
        """Encode standalone OBJ with per-triangle-corner UVs, including seams."""
        lines = ["# Game Forge profile geometry, Z-up, metre units"]
        lines += ["v " + " ".join(format(x, ".17g") for x in v) for v in self.vertices]
        lines += ["vt " + " ".join(format(x, ".17g") for x in t) for uv in self.uv for t in uv]
        lines += ["f " + " ".join(f"{v+1}/{3*i+j+1}" for j, v in enumerate(face))
                  for i, face in enumerate(self.triangles)]
        return "\n".join(lines) + "\n"


def lathe(profile: list[tuple[float,float]], segments: int = 48) -> Mesh:
    """Rotate radius/height pairs around Z. Traversal determines winding.

    For outward orientation traverse outer wall bottom-to-top and inner wall
    top-to-bottom. Radius-zero endpoints become single poles. Repeating the
    first positive-radius pair as the final pair closes a toroidal profile.
    No automatic lids, collision, profile intersection or manifold guarantees
    for arbitrary caller inputs; test topology for your intended solid.
    """
    if type(segments) is not int or not 3 <= segments <= 512:
        raise ValueError("segments must be an integer from 3 to 512")
    if not isinstance(profile, (list, tuple)) or not 2 <= len(profile) <= 256:
        raise ValueError("profile must contain 2 to 256 radius-height pairs")
    p = []
    for point in profile:
        if (not isinstance(point, (list,tuple)) or len(point) != 2
                or any(type(x) not in (int,float) for x in point)):
            raise ValueError("invalid profile pair")
        try: r,z = map(float, point)
        except OverflowError as exc: raise ValueError("invalid coordinates") from exc
        if not (math.isfinite(r) and math.isfinite(z) and 0 <= r <= 1e6 and abs(z) <= 1e6):
            raise ValueError("profile coordinates must be finite, bounded, radius nonnegative")
        if r and r < 1e-8:
            raise ValueError("positive radius below geometry tolerance")
        p.append((r,z))
    if any(r==0 for r,_ in p[1:-1]):
        raise ValueError("radius-zero points allowed only at endpoints")
    distances=[math.dist(a,b) for a,b in zip(p,p[1:])]
    if any(d < 1e-8 for d in distances) or all(r == 0 for r,_ in p):
        raise ValueError("degenerate profile span")
    closed=p[0]==p[-1] and p[0][0]>0
    if closed and len(p)<4:
        raise ValueError("closed positive-radius profile requires at least three distinct pairs")
    if len(set(p[:-1] if closed else p)) != len(p) - int(closed):
        raise ValueError("repeated profile point")
    vertices=[]; rings=[]
    for i,(r,z) in enumerate(p):
        if closed and i==len(p)-1:
            rings.append(rings[0]); continue
        n=1 if r==0 else segments
        ring=[]
        for j in range(n):
            q=math.tau*j/segments
            ring.append(len(vertices)); vertices.append((r*math.cos(q),r*math.sin(q),z))
        rings.append(ring)
    faces=[]; uvs=[]; total=math.fsum(distances); progress=0.
    def add(indices, coords):
        faces.append(indices); uvs.append(coords)
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        v0=progress/total
        progress += distances[i]
        v1=1. if i==len(distances)-1 else progress/total
        for j in range(segments):
            k=(j+1)%segments; u0=j/segments; u1=(j+1)/segments
            if len(a)==1:
                add((a[0],b[k],b[j]),(((u0+u1)/2,v0),(u1,v1),(u0,v1)))
            elif len(b)==1:
                add((a[j],a[k],b[0]),((u0,v0),(u1,v0),((u0+u1)/2,v1)))
            else:
                add((a[j],a[k],b[k]),((u0,v0),(u1,v0),(u1,v1)))
                add((a[j],b[k],b[j]),((u0,v0),(u1,v1),(u0,v1)))
    return Mesh(tuple(vertices),tuple(faces),tuple(uvs))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile",type=Path,help="JSON radius/height pair array, metres")
    p.add_argument("--segments",type=int,default=48)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if a.profile.stat().st_size>65536: p.error("profile exceeds 64 KiB")
    try:
        mesh=lathe(json.loads(a.profile.read_text()),a.segments)
        # refuse implicit replacement of user/export data
        with a.output.open("x",encoding="utf-8",newline="\n") as f: f.write(mesh.obj())
    except (OSError,ValueError) as exc: p.error(str(exc))
    print(json.dumps({"vertices":len(mesh.vertices),"triangles":len(mesh.triangles),"bounds":mesh.bounds(),"up":"Z","units":"metres"}))
if __name__=="__main__": main()
