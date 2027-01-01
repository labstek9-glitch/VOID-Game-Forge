import bpy, sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index("--")+1]).resolve()
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system="METRIC"
bpy.ops.mesh.primitive_cube_add(size=2)
a=bpy.context.object;a.name="Fixture"
mat=bpy.data.materials.new("FixtureMaterial");mat.diffuse_color=(.16,.45,.3,1);a.data.materials.append(mat)
b=a.copy(); b.name="Fixture.001";bpy.context.collection.objects.link(b)
bpy.ops.wm.save_as_mainfile(filepath=str(out/"fixture.blend"))
bpy.ops.export_scene.gltf(filepath=str(out/"fixture.glb"),export_format="GLB", export_cameras=False,export_lights=False)
