"""Deterministic metre-scale pine branch mesh (no Blender dependency).

Original analytic botanical approximation; not a species-exact scan.
The branch points along +X, bends moderately toward +Z, and is instanced
by the caller. Output is independent wood and needle triangle meshes.
"""
from __future__ import annotations
import math
import random
try:
    from .path_sweep import sweep, add, sub, scale, dot, cross, unit
except ImportError:
    from path_sweep import sweep, add, sub, scale, dot, cross, unit


def pine_branch(length=1.4, seed=1, lod="hero", fascicles=None):
    """Return wood/needle vertices and triangles, counts and per-needle lengths.

    Inputs: length in metres (0.15–4.0); seed int; LOD 'hero'/'mid'/'far';
    fascicles is total number of paired needles (default depends on LOD).
    All LODs preserve physical needle length; far widens needles explicitly
    for distant pixel coverage and is not intended for close inspection.
    """
    if type(length) not in (float,int) or not 0.15 <= length <= 4 or not math.isfinite(length):
        raise ValueError("length must be 0.15–4 metres")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    config={"hero":(360,8,5,1.0),"mid":(180,6,3,1.35),"far":(84,5,2,2.1)}
    if lod not in config:
        raise ValueError("unknown LOD")
    default,wood_sides,needle_steps,width_factor=config[lod]
    if fascicles is None:
        fascicles=default
    if type(fascicles) is not int or not 0 <= fascicles <= 1200:
        raise ValueError("fascicles must be 0..1200")
    rng=random.Random(seed)
    wv,wt,nv,nt=[],[],[],[]
    lengths=[]
    needle_proxies=[]
    def append(mesh,v,t):
        start=len(v)
        v.extend(mesh.vertices)
        t.extend(tuple(start+k for k in tri) for tri in mesh.triangles)
    def wood(points,radius,end):
        r=[radius*(1-i/(len(points)-1))**1.15+end*i/(len(points)-1) for i in range(len(points))]
        append(sweep(points,r,wood_sides),wv,wt)
    bend_y=rng.uniform(-.09,.09)*length
    bend_z=rng.uniform(.10,.20)*length
    def main(t):
        return (length*t,bend_y*math.sin(t*math.pi/2),bend_z*(.45*t+.55*t*t))
    wood([main(i/12) for i in range(13)],length*.018,max(.0012,length*.0017))
    shoots=[]
    # Main stem's current-year terminal growth.
    shoots.append((main(.75),main(1),max(.0012,length*.0017)))
    for i in range(11):
        t=.33+.6*i/10+rng.uniform(-.025,.025)
        side=1 if i%2==0 else -1
        start=main(t)
        l=length*(.11+.23*math.sin(math.pi*(t-.16)))*rng.uniform(.78,1.12)
        direction=unit((rng.uniform(.38,.75),side*rng.uniform(.75,1),rng.uniform(.12,.44)))
        tip=add(start,scale(direction,l))
        mid=add(add(start,scale(direction,l*.48)),(0,0,-l*.035))
        radius=length*(.0044*(1-t)+.0015)
        end=max(.00075,length*.00063)
        wood([start,mid,tip],radius,end)
        shoots.append((mid,tip,end))
        # Two divergent secondary terminal axes per lateral stem; fan, not balls.
        for j in range(2):
            u=.45+.27*j+rng.uniform(-.035,.035)
            base=add(start,scale(sub(tip,start),u))
            sgn=1 if j==0 else -1
            d=unit((direction[0]+.36, direction[1]+sgn*.33, direction[2]+rng.uniform(.05,.34)))
            extent=l*rng.uniform(.34,.58)
            # Needle origins remain attached to actual tapered wood.
            endpoint=add(base,scale(d,extent))
            wood([base,add(base,scale(d,extent*.48)),endpoint],radius*.47,max(.0007,end*.7))
            shoots.append((add(base,scale(d,extent*.30)),endpoint,max(.0007,end*.7)))
    for k in range(fascicles):
        index=k%len(shoots)
        a,b,radius=shoots[index]
        total=(fascicles-1-index)//len(shoots)+1
        local=k//len(shoots)
        t=(local+.35+rng.uniform(-.14,.14))/total
        tangent=unit(sub(b,a))
        normal=unit(cross(tangent,(0,0,1)))
        binormal=unit(cross(tangent,normal))
        angle=local*2.399963229728653+index*.879+rng.uniform(-.25,.25)
        radial=add(scale(normal,math.cos(angle)),scale(binormal,math.sin(angle)))
        pair_axis=unit(cross(tangent,radial))
        base=add(add(a,scale(sub(b,a),t)),scale(radial,radius*.75))
        # Fascicle mates share sheath base, diverge gently, and curve away
        # from the growth axis; widths are triangular sections, not billboards.
        base_len=rng.uniform(.083,.152)*min(1.0,max(.5,length/.75))
        for sign in (-1,1):
            nlen=base_len*rng.uniform(.92,1.08)
            direction=unit(add(add(scale(tangent,rng.uniform(.45,.90)),
                                   scale(radial,rng.uniform(.45,.85))),
                               scale(pair_axis,sign*rng.uniform(.09,.24))))
            # Arc length close to nlen; use mild endpoint-droop.
            points=[add(add(base,scale(direction,nlen*j/needle_steps)),
                        (0,0,-nlen*.13*(j/needle_steps)**2))
                    for j in range(needle_steps+1)]
            center_r=rng.uniform(.00048,.00072)*width_factor
            radii=[center_r*(1-j/needle_steps)**.7+.00005*(j/needle_steps)
                   for j in range(needle_steps+1)]
            append(sweep(points,radii,3),nv,nt)
            lengths.append(sum(math.dist(p,q) for p,q in zip(points,points[1:])))
            needle_proxies.append({"id":f"needle-{len(needle_proxies):04d}","kind":"needle","start":points[0],"end":points[-1],"radius_m":max(radii)})
    return {"wood_vertices":wv,"wood_triangles":wt,"needle_vertices":nv,
            "needle_triangles":nt,"fascicle_count":fascicles,"needle_count":2*fascicles,
            "shoot_count":len(shoots),"needle_lengths_m":lengths,"needle_proxies":needle_proxies,"lod":lod}
