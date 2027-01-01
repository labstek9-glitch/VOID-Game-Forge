"""Original Blender CPU study: physically scaled geometry, layered PBR and export.
Run: blender -b -t 4 --python examples/render_study.py -- --out build/study
"""
import argparse
import json
import math
import random
import sys
import time
from pathlib import Path
import bpy
from mathutils import Vector

def cli():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--width",type=int,default=640)
    p.add_argument("--height",type=int,default=360)
    p.add_argument("--samples",type=int,default=12)
    p.add_argument("--seed",type=int,default=26)
    p.add_argument("--lighting",choices=("day","overcast","golden"),default="day")
    p.add_argument("--no-render",action="store_true")
    p.add_argument("--denoise",action="store_true",help="Requires Blender build with OpenImageDenoise")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not (64<=a.width<=4096 and 64<=a.height<=4096 and 1<=a.samples<=1024):
        p.error("dimensions 64–4096; samples 1–1024")
    return a

def material(name, low, high, roughness, scale, relief):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*low,1)
    mat.use_nodes=True
    nt=mat.node_tree; ns=nt.nodes; ls=nt.links
    bs=ns.get("Principled BSDF")
    bs.inputs["Roughness"].default_value=roughness
    coords=ns.new("ShaderNodeTexCoord")
    noise=ns.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value=scale
    noise.inputs["Detail"].default_value=4; noise.inputs["Roughness"].default_value=.68
    ls.new(coords.outputs["Object"],noise.inputs["Vector"])
    ramp=ns.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color=(*low,1); ramp.color_ramp.elements[1].color=(*high,1)
    ls.new(noise.outputs["Fac"],ramp.inputs["Fac"]); ls.new(ramp.outputs["Color"],bs.inputs["Base Color"])
    bump=ns.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=.42; bump.inputs["Distance"].default_value=relief
    ls.new(noise.outputs["Fac"],bump.inputs["Height"]); ls.new(bump.outputs["Normal"],bs.inputs["Normal"])
    return mat

def add_mesh(name,verts,faces,mat):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat); return ob

def elevation(x,y):
    return .14*math.sin(x*.7)*math.cos(y*.52)+.055*math.sin(2.1*x+.7*y)+.041*math.cos(2.6*y)

def terrain(mat):
    n=70; side=16; vs=[]; fs=[]
    for j in range(n+1):
        for i in range(n+1):
            x=side*(i/n-.5); y=side*(j/n-.5); vs.append((x,y,elevation(x,y)))
    for j in range(n):
        for i in range(n):
            a=j*(n+1)+i; fs += [(a,a+1,a+n+2),(a,a+n+2,a+n+1)]
    ob=add_mesh("terrain_metres",vs,fs,mat)
    for p in ob.data.polygons: p.use_smooth=True

def rock(x,y,size,rng,mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1,location=(x,y,elevation(x,y)+size*.21))
    ob=bpy.context.object; ob.name="granite"
    sx,sy,sz=size,size*rng.uniform(.65,1),size*rng.uniform(.48,.72)
    for v in ob.data.vertices:
        p=v.co.copy(); q=1+.105*math.sin(8*p.x+3*p.z)*math.cos(7*p.y-2*p.z)+.06*math.sin(19*p.z+11*p.y)
        v.co=(p.x*sx*q,p.y*sy*q,p.z*sz*q)
    ob.rotation_euler.z=rng.uniform(0,math.tau)
    ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth=True

def grasses(rng,mat):
    vs=[]; fs=[]
    for _ in range(6200):
        x=rng.uniform(-4.7,4.7); y=rng.uniform(-3.8,3.8)
        if (x/1.6)**2+(y/.75)**2<1.0: continue
        if rng.random() > .60+.24*math.sin(x*2.3)*math.cos(y*2.4): continue
        z=elevation(x,y); h=rng.uniform(.09,.28); w=rng.uniform(.009,.022); angle=rng.uniform(0,math.tau)
        dx,dy=math.cos(angle)*w,math.sin(angle)*w
        lean=rng.uniform(-.11,.11); k=len(vs)
        vs.extend([(x-dx,y-dy,z),(x+dx,y+dy,z),(x+lean+dx*.44,y+dy*.44,z+h*.56),(x+lean-dx*.44,y-dy*.44,z+h*.56),(x+lean*1.8,y+.015,z+h)])
        fs.extend([(k,k+1,k+2,k+3),(k+3,k+2,k+4)])
    add_mesh("individual_tapered_grass_blades",vs,fs,mat)

def point_at(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def main():
    a=cli(); a.out.mkdir(parents=True,exist_ok=True); rng=random.Random(a.seed)
    t=time.perf_counter(); bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene; scene.unit_settings.system="METRIC"
    soil=material("layered soil",(.075,.039,.018),(.24,.17,.085),.91,10,.012)
    stone=material("layered granite",(.075,.082,.081),(.37,.36,.33),.77,21,.018)
    grass=material("leaf chlorophyll",(.036,.075,.009),(.22,.35,.064),.69,6,.001)
    terrain(soil)
    for x,y,s in [(-.8,.05,.83),(.45,.34,.62),(1.1,-.22,.35),(-1.6,-.28,.22),(.2,-.64,.17)]+[(rng.uniform(-5,5),rng.uniform(-4,5),rng.uniform(.05,.2)) for _ in range(25)]:
        rock(x,y,s,rng,stone)
    grasses(rng,grass)
    mesh_objects=[o for o in scene.objects if o.type=="MESH"]
    triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in mesh_objects)
    # GLB transfers geometry and basic material values; Blender noise shaders are not baked.
    bpy.ops.export_scene.gltf(filepath=str((a.out/"study.glb").resolve()),export_format="GLB",export_cameras=False,export_lights=False)
    world=bpy.data.worlds.new("sky"); scene.world=world; world.use_nodes=True
    bg=world.node_tree.nodes.get("Background"); sky=world.node_tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type="NISHITA"; sky.sun_disc=False; sky.sun_elevation=math.radians(18 if a.lighting=="golden" else 44); sky.sun_rotation=math.radians(135)
    world.node_tree.links.new(sky.outputs["Color"],bg.inputs["Color"]); bg.inputs["Strength"].default_value=.07 if a.lighting=="overcast" else .1
    if a.lighting=="overcast":
        world.node_tree.links.remove(bg.inputs["Color"].links[0]); bg.inputs["Color"].default_value=(.66,.75,.91,1); bg.inputs["Strength"].default_value=.8
    if a.lighting!="overcast":
        sun=bpy.data.lights.new("sun","SUN"); sun.energy=1.4; sun.angle=math.radians(6 if a.lighting=="golden" else 2.5)
        ob=bpy.data.objects.new("sun",sun); bpy.context.collection.objects.link(ob); ob.rotation_euler=(math.radians(32),math.radians(-23),math.radians(-45))
    cam=bpy.data.cameras.new("camera"); ob=bpy.data.objects.new("camera",cam); bpy.context.collection.objects.link(ob)
    ob.location=(2.75,-4.6,3.15); cam.lens=49; point_at(ob,(0,0,.32)); scene.camera=ob
    scene.render.engine="CYCLES"; scene.cycles.device="CPU"; scene.cycles.samples=a.samples; scene.cycles.use_denoising=a.denoise
    scene.render.resolution_x=a.width; scene.render.resolution_y=a.height; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"
    scene.view_settings.view_transform="AgX"; scene.view_settings.exposure=.1 if a.lighting!="overcast" else -.3
    scene.render.filepath=str((a.out/f"{a.lighting}.png").resolve())
    bpy.ops.wm.save_as_mainfile(filepath=str((a.out/"study.blend").resolve()))
    build=time.perf_counter()-t; t=time.perf_counter()
    if not a.no_render: bpy.ops.render.render(write_still=True)
    receipt={"seed":a.seed,"width":a.width,"height":a.height,"samples":a.samples,"lighting":a.lighting,"mesh_objects":len(mesh_objects),"triangles":triangles,"build_seconds":build,"render_seconds":None if a.no_render else time.perf_counter()-t,"engine":"Cycles CPU","denoise_enabled":a.denoise,"blender_version":bpy.app.version_string,"warning":"GLB geometry and basic material values only; procedural shader baking is a separate gate."}
    (a.out/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(receipt))
if __name__=="__main__": main()
