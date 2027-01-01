"""Neutral, metre-scale closed ring sweep for an authored polyline."""
from __future__ import annotations
from dataclasses import dataclass
import math

Vec = tuple[float, float, float]


def add(a, b):
    return tuple(x+y for x,y in zip(a,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def scale(a,s):
    return tuple(x*s for x in a)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    x,y,z=a
    p,q,r=b
    return (y*r-z*q,z*p-x*r,x*q-y*p)


def unit(v):
    n=math.hypot(*v)
    if n < 1e-8:
        raise ValueError("degenerate segment or opposing tangents")
    return scale(v,1/n)


@dataclass(frozen=True)
class Sweep:
    vertices: tuple[Vec,...]
    triangles: tuple[tuple[int,int,int],...]


def sweep(points, radii, sides=12):
    """Open polyline, circular cross-sections, positive radii and end caps.

    Transport the frame along average segment tangents; reject near reversals.
    Caller must check self-intersection for tight bends and large radii.
    This is a geometry kernel, not an automatic scene editor.
    """
    if type(sides) is not int or not 3 <= sides <= 128:
        raise ValueError("sides must be 3..128")
    if not isinstance(points,(tuple,list)) or not 2 <= len(points) <= 2048:
        raise ValueError("expected 2..2048 points")
    if not isinstance(radii,(tuple,list)) or len(radii)!=len(points):
        raise ValueError("one radius per point is required")
    def number(x):
        if type(x) not in (int,float) or abs(x)>1e6 or not math.isfinite(x):
            raise ValueError("coordinates must be finite and bounded")
        return float(x)
    p=[]
    for v in points:
        if not isinstance(v,(tuple,list)) or len(v)!=3:
            raise ValueError("each point requires XYZ")
        p.append(tuple(number(x) for x in v))
    radii=[number(r) for r in radii]
    if min(radii)<1e-7:
        raise ValueError("radius too small or negative")
    segments=[unit(sub(b,a)) for a,b in zip(p,p[1:])]
    if any(dot(a,b)<-0.999 for a,b in zip(segments,segments[1:])):
        raise ValueError("near reversal unsupported")
    tangents=[segments[0]]+[unit(add(a,b)) for a,b in zip(segments,segments[1:])]+[segments[-1]]
    t=tangents[0]
    seed=min(((1,0,0),(0,1,0),(0,0,1)),key=lambda a:abs(dot(t,a)))
    axis=unit(cross(seed,t))
    old=t
    vertices=[]
    for center,r,t in zip(p,radii,tangents):
        # Shortest rotation of prior tangent to current tangent via Rodrigues.
        # Nonreversing neighboring segment tangents make denominator safe.
        w=cross(old,t)
        c=dot(old,t)
        if c < -0.999:
            raise ValueError("opposing ring tangent")
        axis=add(add(axis,cross(w,axis)),scale(cross(w,cross(w,axis)),1/(1+c)))
        axis=unit(sub(axis,scale(t,dot(axis,t))))
        other=unit(cross(t,axis))
        for j in range(sides):
            a=math.tau*j/sides
            vertices.append(add(center,scale(add(scale(axis,math.cos(a)),scale(other,math.sin(a))),r)))
        old=t
    triangles=[]
    for i in range(len(p)-1):
        a=i*sides
        b=a+sides
        for j in range(sides):
            k=(j+1)%sides
            triangles.extend(((a+j,a+k,b+k),(a+j,b+k,b+j)))
    last=(len(p)-1)*sides
    for j in range(1,sides-1):
        triangles.extend(((0,j+1,j),(last,last+j,last+j+1)))
    return Sweep(tuple(vertices),tuple(triangles))
