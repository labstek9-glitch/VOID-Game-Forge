"""Hand-authored room look-development demo, same layout and camera in both tiers.
Blender 4.x; run with -- --out build/room --tier detail [--lighting day|evening].
This demonstrates explicit material/shape/light changes; not an automatic upgrade
of arbitrary user projects. Use the target art style, not necessarily realism.
"""
import argparse, json, math, sys, time
from pathlib import Path
import bpy
from mathutils import Vector

def arguments():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--tier",choices=("basic","detail"),default="detail")
    p.add_argument("--lighting",choices=("day","evening"),default="day")
    p.add_argument("--width",type=int,default=640); p.add_argument("--height",type=int,default=480)
    p.add_argument("--samples",type=int,default=32)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not (64<=a.width<=4096 and 64<=a.height<=4096 and 1<=a.samples<=512): p.error("unreasonable render budget")
    return a

def material(name, color, roughness, detail=False, kind="surface"):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    n=m.node_tree.nodes; l=m.node_tree.links; b=n.get("Principled BSDF")
    b.inputs["Base Color"].default_value=(*color,1); b.inputs["Roughness"].default_value=roughness
    if detail:
        tc=n.new("ShaderNodeTexCoord"); noise=n.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=22 if kind=="wood" else 85 if kind=="cloth" else 45
        noise.inputs["Detail"].default_value=2; noise.inputs["Roughness"].default_value=.65
        l.new(tc.outputs["Object"],noise.inputs["Vector"])
        ramp=n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color=(*(v*.69 for v in color),1)
        ramp.color_ramp.elements[1].color=(*(min(1,v*1.2) for v in color),1)
        l.new(noise.outputs["Fac"],ramp.inputs["Fac"]); l.new(ramp.outputs["Color"],b.inputs["Base Color"])
        bump=n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=.22; bump.inputs["Distance"].default_value=.0016 if kind=="cloth" else .0025
        l.new(noise.outputs["Fac"],bump.inputs["Height"]); l.new(bump.outputs["Normal"],b.inputs["Normal"])
    return m

def cube(name,center,dims,mat,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center); ob=bpy.context.object; ob.name=name; ob.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(mat)
    if bevel:
        mod=ob.modifiers.new("Physical edge radius","BEVEL"); mod.width=bevel; mod.segments=3
        ob.modifiers.new("Corner-weighted normals","WEIGHTED_NORMAL")
    return ob

def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def area(name,location,target,power,size,color):
    l=bpy.data.lights.new(name,"AREA"); l.energy=power; l.shape="DISK"; l.size=size; l.color=color
    o=bpy.data.objects.new(name,l); bpy.context.collection.objects.link(o); o.location=location; aim(o,target)

def main():
    a=arguments(); a.out.mkdir(parents=True,exist_ok=True); detail=a.tier=="detail"; t=time.perf_counter()
    # Refuse accidental replacement of previous render evidence; choose a new directory.
    if any((a.out/f"{a.tier}-{a.lighting}.{ext}").exists() for ext in ("blend","png","json")):
        raise FileExistsError("output already exists; choose a new directory")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene; scene.unit_settings.system="METRIC"
    wood=material("oak",(.27,.14,.063),.47,detail,"wood")
    plaster=material("matte plaster",(.61,.56,.48),.87,detail)
    textile=material("slate upholstery",(.042,.107,.123),.84,detail,"cloth")
    pillow=material("rust linen",(.36,.105,.052),.83,detail,"cloth")
    rug=material("beige woven rug",(.34,.25,.15),.91,detail,"cloth")
    iron=material("dark steel",(.035,.04,.043),.36)
    ivory=material("soft ceramic",(.72,.67,.56),.34,detail)
    glass=material("muted blue",(.085,.15,.19),.33)
    # Hand-authored 4.8 x 3.8 x 2.7 metre room; open camera side is intentional.
    cube("floor",(0,0,-.07),(4.8,3.8,.14),wood,0)
    cube("rear wall",(0,1.94,1.35),(4.8,.08,2.7),plaster,0)
    cube("right wall",(2.44,0,1.35),(.08,3.8,2.7),plaster,0)
    if detail:
        # Thin plank joints retain room dimensions; slight offsets are geometry,
        # not a decorative image baked into the frame.
        for i in range(14):
            y=-1.81+i*.27
            cube(f"plank {i}",(0,y,.003),(4.79,.264,.006),wood,.001)
        cube("rear skirting",(0,1.87,.05),(4.79,.05,.10),plaster,.003)
        cube("right skirting",(2.37,0,.05),(.05,3.8,.10),plaster,.003)
    # Furniture anchors/overall layout unchanged between variants.
    r=.035 if detail else 0
    cube("sofa foundation",(-.55,1.12,.29),(2.1,.85,.44),textile,r)
    cube("sofa back",(-.55,1.47,.74),(2.1,.19,.75),textile,r)
    for x in (-1.515,.415): cube("sofa arm",(x,1.13,.57),(.18,.82,.42),textile,r)
    for x in (-1.02,-.08): cube("seat cushion",(x,1.04,.55),(.89,.61,.16),textile,.055 if detail else 0)
    if detail:
        for x in (-1.12,.02):
            ob=cube("scatter cushion",(x,1.31,.87),(.43,.16,.43),pillow,.055)
            ob.rotation_euler.x=math.radians(9)
        for x in (-1.43,.33):
            for y in (.80,1.42): cube("sofa foot",(x,y,.07),(.08,.08,.14),wood,.008)
    cube("rug",(0,-.20,.013),(2.4,1.65,.026),rug,.005 if detail else 0)
    cube("coffee table top",(.12,-.10,.45),(1.25,.62,.065),wood,.02 if detail else 0)
    for x in (-.40,.64):
        for y in (-.31,.11): cube("table leg",(x,y,.22),(.055,.055,.44),iron,.006 if detail else 0)
    if detail:
        cube("book",(-.13,-.12,.503),(.31,.22,.038),glass,.003)
        cube("pages",(-.13,-.12,.523),(.295,.205,.008),ivory,.002)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.08,depth=.13,location=(.36,-.08,.55))
        cup=bpy.context.object; cup.name="ceramic cylinder study"; cup.data.materials.append(ivory)
    cube("side cabinet",(1.56,1.40,.43),(.69,.50,.86),wood,.012 if detail else 0)
    if detail:
        for z in (.25,.6):
            cube("drawer face",(1.56,1.14,z),(.64,.045,.35),wood,.008)
            cube("pull",(1.56,1.109,z),(.15,.025,.025),iron,.006)
    # Rectangular artwork with fitted frame, no external image.
    cube("wall art",(-.52,1.87,1.75),(1.12,.035,.68),glass,.01 if detail else 0)
    if detail:
        for x in (-1.09,.05): cube("frame stile",(x,1.837,1.75),(.035,.045,.72),wood,.003)
        for z in (1.39,2.11): cube("frame rail",(-.52,1.837,z),(1.17,.045,.035),wood,.003)
        cube("art inlay",(-.55,1.845,1.75),(.69,.014,.12),ivory,.002)
    world=bpy.data.worlds.new("soft sky"); world.use_nodes=True; scene.world=world
    bg=world.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value=(.56,.68,.84,1); bg.inputs["Strength"].default_value=.25
    day=a.lighting=="day"
    area("window light",(-2.35,-.3,2.25),(0,.1,.7),450 if day else 100,2.1,(.83,.92,1))
    area("bounce",(.6,-2.4,2.5),(.1,.4,.7),130 if day else 85,2.5,(1,.87,.72))
    if detail or not day: area("warm practical",(1.5,1.1,2.45),(1.0,.7,.2),60 if day else 260,.55,(1,.73,.42))
    cam=bpy.data.cameras.new("camera"); o=bpy.data.objects.new("camera",cam); bpy.context.collection.objects.link(o)
    o.location=(-3.6,-4.2,2.2); cam.lens=43; aim(o,(.02,.75,1.0)); scene.camera=o
    scene.render.engine="CYCLES"; scene.cycles.device="CPU"; scene.cycles.samples=a.samples; scene.cycles.use_denoising=False
    scene.view_settings.view_transform="AgX"; scene.render.resolution_x=a.width; scene.render.resolution_y=a.height; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"
    scene.render.filepath=str((a.out/f"{a.tier}-{a.lighting}.png").resolve())
    bpy.ops.wm.save_as_mainfile(filepath=str((a.out/f"{a.tier}-{a.lighting}.blend").resolve()))
    built=time.perf_counter()-t; t=time.perf_counter(); bpy.ops.render.render(write_still=True)
    report={"tier":a.tier,"lighting":a.lighting,"camera":[-3.6,-4.2,2.2],"room_dimensions_m":[4.8,3.8,2.7],"width":a.width,"height":a.height,"samples":a.samples,"mesh_objects":sum(o.type=="MESH" for o in scene.objects),"build_seconds":built,"render_seconds":time.perf_counter()-t,"blender":bpy.app.version_string,"scope":"original room study; not a quality rating, frame-time test or automated upgrade"}
    (a.out/f"{a.tier}-{a.lighting}.json").write_text(json.dumps(report,indent=2)+"\n"); print(json.dumps(report))
if __name__=="__main__": main()
