"""Compare actual generated branch needle proxy coverage across authored LODs."""
import argparse,json
from pathlib import Path
try:
    from .pine_geometry import pine_branch
    from .foliage_audit import parse,audit
except ImportError:
    from pine_geometry import pine_branch
    from foliage_audit import parse,audit

def branch_asset(lod,seed,length):
    g=pine_branch(length=length,seed=seed,lod=lod)
    return parse({'schema_version':1,'units':'m','triangles':len(g['wood_triangles'])+len(g['needle_triangles']),'features':[dict(p,start=list(p['start']),end=list(p['end'])) for p in g['needle_proxies']]})

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--seed',type=int,default=25);p.add_argument('--length',type=float,default=1.4);a=p.parse_args()
    if a.out.exists():p.error('output already exists')
    hero=branch_asset('hero',a.seed,a.length); result={'scope':'actual generated needle centreline capsules; not rendered geometry coverage or device FPS','seed':a.seed,'length_m':a.length,'views':{}}
    for axis in ['Y','Z']:
        result['views'][axis]={lod:audit(branch_asset(lod,a.seed,a.length),hero,axis=axis,resolution=64,max_coverage_delta=.15,max_extent_delta=.25) for lod in ['mid','far']}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
