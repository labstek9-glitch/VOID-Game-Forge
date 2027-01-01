"""Optional reference-led pine close-up; original editable geometry, CPU Cycles.
Run Blender with -- --out build/pine --width 1280 --height 864 --samples 80.
This is an authored asset/scene demonstration, not a claim of photo identity.
"""
import argparse, json, math, random, sys, time
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'examples')]
from tools.pine_geometry import pine_branch
from pine_materials import make_pine_bark, make_pine_needles, make_pine_twig

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--width',type=int,default=1280); p.add_argument('--height',type=int,default=864)
    p.add_argument('--samples',type=int,default=80); p.add_argument('--seed',type=int,default=25)
    p.add_argument('--denoise',action='store_true',help='requires Blender OpenImageDenoise support'); p.add_argument('--alternate',action='store_true'); p.add_argument('--save-blend',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if not (64<=a.width<=4096 and 64<=a.height<=4096 and 1<=a.samples<=512): p.error('unreasonable render budget')
    a.out.mkdir(parents=True,exist_ok=True)
    if any((a.out/n).exists() for n in ('pine.png','pine.blend','receipt.json')): p.error('output exists; use new directory')
    return a

def mesh_obj(name,verts,faces,mat):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);m.materials.append(mat)
    for f in m.polygons: f.use_smooth=True
    return o

def orient(obj,start,axis):
    obj.location=start;obj.rotation_euler=Vector(axis).to_track_quat('X','Z').to_euler()

def limb(name,start,end,seed,tier,twig,needle):
    direction=Vector(end)-Vector(start); length=direction.length
    g=pine_branch(length=length,seed=seed,lod=tier,fascicles=870 if tier=='hero' else 280)
    o=mesh_obj(name+' / wood',g['wood_vertices'],g['wood_triangles'],twig);orient(o,start,direction)
    n=mesh_obj(name+' / needles',g['needle_vertices'],g['needle_triangles'],needle);orient(n,start,direction)
    return {'name':name,'lod':tier,'length_m':length,'fascicles':g['fascicle_count'],'needles':g['needle_count'],'triangles':len(g['wood_triangles'])+len(g['needle_triangles'])}

def trunk(name,base,height,radius,seed,material):
    rng=random.Random(seed);nv=72;nz=32;vs=[];f=[]
    phase=[rng.uniform(0,math.tau) for _ in range(3)]
    for j in range(nz+1):
        t=j/nz;r=radius*(1-.26*t);cx=.035*math.sin(t*4);cy=.025*math.sin(t*5)
        for i in range(nv):
            a=math.tau*i/nv; ridge=.075*math.sin(a*13+phase[0]+.8*t)+.04*math.sin(a*29+phase[1]+2*t)+.028*math.sin(a*5+phase[2]+t)
            rr=r*(1+ridge);vs.append((cx+rr*math.cos(a),cy+rr*math.sin(a),height*t))
    for j in range(nz):
        for i in range(nv):
            a=j*nv+i;b=j*nv+(i+1)%nv;f.extend(((a,b,b+nv),(a,b+nv,a+nv)))
    # Ends close geometry outside hero framing.
    vs.extend([(0,0,0),(.035*math.sin(4),.025*math.sin(5),height)])
    for i in range(nv): f.extend(((len(vs)-2,(i+1)%nv,i),(len(vs)-1,nz*nv+i,nz*nv+(i+1)%nv)))
    o=mesh_obj(name,vs,f,material);o.location=base
    return len(f)

def aim(o,target): o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,loc,at,power,size,color):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
    o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=loc;aim(o,at)

def main():
    a=args();t=time.perf_counter();bpy.ops.wm.read_factory_settings(use_empty=True);rng=random.Random(a.seed)
    bark=make_pine_bark();twig=make_pine_twig();needle=make_pine_needles();receipts=[]
    trunk_tri=trunk('Mature trunk',(.38,.15,-.7),2.5,.095,a.seed,bark)
    trunk_tri+=trunk('Back trunk',(-.55,.72,-.4),2.8,.13,a.seed+1,bark)
    # Close botanical study: several depth layers of densely foliated shoots,
    # with wood anchored to a single trunk and naturally varied spacing.
    for i in range(12):
        z=.60+i*.07+rng.uniform(-.045,.045)
        start=(.36,.15,z)
        end=(rng.uniform(-.40,-.01),rng.uniform(-.35,.18),z+rng.uniform(-.23,.34))
        receipts.append(limb(f'Foreground limb {i+1:02}',start,end,a.seed+37*i,'hero',twig,needle))
    for i in range(14):
        z=.37+i*.086
        start=(-.55,.72,z)
        end=(rng.uniform(-.15,.54),rng.uniform(.36,.68),z+rng.uniform(.04,.25))
        receipts.append(limb(f'Background limb {i+1:02}',start,end,a.seed+1000+i,'mid',twig,needle))
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=a.samples
    sc.cycles.use_denoising=a.denoise;sc.cycles.max_bounces=6;sc.cycles.diffuse_bounces=3;sc.cycles.glossy_bounces=3;sc.cycles.transmission_bounces=3
    sc.render.resolution_x=a.width;sc.render.resolution_y=a.height;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.filepath=str((a.out/'pine.png').resolve())
    w=bpy.data.worlds.new('Muted overcast woodland');w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.09,.14,.085,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55;sc.world=w
    area('Broad canopy light',(-.8,-1.2,2.2),(.2,0,1.2),330,1.7,(.92,.98,1))
    area('Warm sky reflected',(.8,.6,2.3),(0,0,1),180,1.0,(1,.87,.67))
    area('Soft foreground bounce',(1,-1.3,.5),(.0,0,1.1),65,1.5,(.91,1,.86))
    c=bpy.data.cameras.new('Reference-led macro camera');co=bpy.data.objects.new('Macro camera',c);bpy.context.collection.objects.link(co)
    co.location=(.02,-1.37,1.13) if not a.alternate else (-.47,-1.45,1.24);aim(co,(.035,.0,1.05));sc.camera=co;c.lens=69;c.sensor_width=36
    c.dof.use_dof=True;c.dof.focus_distance=(Vector((.03,-.16,1.05))-co.location).length;c.dof.aperture_fstop=5.6
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.8
    setup_s=time.perf_counter()-t
    if a.save_blend: bpy.ops.wm.save_as_mainfile(filepath=str((a.out/'pine.blend').resolve()))
    start=time.perf_counter();bpy.ops.render.render(write_still=True);render_s=time.perf_counter()-start
    receipt={'schema':1,'scope':'original authored pine study; no input photo embedded, no photo identity or game FPS claim','seed':a.seed,'width':a.width,'height':a.height,'samples':a.samples,'device':'CPU','denoise':a.denoise,'alternate':a.alternate,'setup_seconds':setup_s,'render_wall_seconds':render_s,'limbs':receipts,'needles':sum(r['needles'] for r in receipts),'fascicles':sum(r['fascicles'] for r in receipts),'triangles':trunk_tri+sum(r['triangles'] for r in receipts),'blender_version':bpy.app.version_string}
    (a.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PINE_RECEIPT',json.dumps(receipt))
if __name__=='__main__':main()
