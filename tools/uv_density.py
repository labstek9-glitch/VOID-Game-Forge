"""Measure affine triangle UV texel density and directional stretch in metres.

This measures a triangle's local Jacobian, not texture quality, UV overlaps,
or physical accuracy of the surface material.
"""
import math

def _points(values, dim):
    if not isinstance(values,(list,tuple)) or len(values) != 3 or any(not isinstance(p,(list,tuple)) or len(p) != dim for p in values):
        raise ValueError("expected three points")
    if any(isinstance(x, bool) or not isinstance(x,(int,float)) or abs(x)>1e9
           or not math.isfinite(x) for p in values for x in p):
        raise ValueError("coordinates must be finite and bounded")
    return tuple(tuple(p) for p in values)

def density(vertices, uv, width, height):
    """World-space XYZ points in metres and per-corner UV, with image dimensions.

    Returns min/max principal texels/metre, area-equivalent density and anisotropy.
    Wraps are supported if UVs are given unwrapped through the triangle.
    """
    p = _points(vertices,3)
    t = _points(uv,2)
    if any(type(x) is not int or not 1 <= x <= 65536 for x in (width,height)):
        raise ValueError("invalid texture dimensions")
    a,b = [tuple(v-u for v,u in zip(q,p[0])) for q in p[1:]]
    n=math.hypot(*a)
    if n==0:
        raise ValueError("degenerate world triangle")
    x=sum(u*v for u,v in zip(a,b))/n
    cross=(a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
    y=math.hypot(*cross)/n
    if n < 1e-12 or not y>max(1e-12,1e-12*max(n,math.hypot(*b))):
        raise ValueError("degenerate world triangle")
    e,f=[((q[0]-t[0][0])*width,(q[1]-t[0][1])*height) for q in t[1:]]
    j00,j10=e[0]/n,e[1]/n
    j01,j11=(f[0]-x*j00)/y,(f[1]-x*j10)/y
    det=j00*j11-j01*j10
    if det==0 or not math.isfinite(det):
        raise ValueError("degenerate UV triangle")
    # Stable 2x2 singular values: largest via hypot combinations, smallest
    # from determinant, avoiding subtraction of two nearly equal roots.
    smax=(math.hypot(j00+j11,j10-j01)+math.hypot(j00-j11,j10+j01))/2
    smin=abs(det)/smax
    if smin <= 0 or not math.isfinite(smax/smin):
        raise ValueError("numerically singular UV triangle")
    return {"min_texels_per_m": smin, "max_texels_per_m": smax,
            "area_equivalent_texels_per_m":math.sqrt(abs(det)),
            "anisotropy":smax/smin, "mirrored":det<0}
