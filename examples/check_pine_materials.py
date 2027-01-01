"""Run: blender -b --factory-startup --python-exit-code 1 --python examples/check_pine_materials.py"""
import bpy, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pine_materials as p
for factory in [p.make_pine_bark,p.make_pine_twig,p.make_pine_needles]:
    for mode in ["object","uv"]:
        mat=factory(coordinate=mode)
        nodes=mat.node_tree.nodes
        links=mat.node_tree.links
        assert len(links)>10 and all(l.is_valid for l in links)
        b=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
        for k in ["Base Color","Roughness","Normal"]:
            assert b.inputs[k].is_linked
        o=next(n for n in nodes if n.type=="OUTPUT_MATERIAL")
        assert o.inputs["Surface"].is_linked
        assert any(l.from_socket.name==("Object" if mode=="object" else "UV") for l in links)
        if factory is p.make_pine_needles:
            assert o.inputs["Surface"].links[0].from_node.type=="MIX_SHADER"
            t=next(n for n in nodes if n.type=="BSDF_TRANSLUCENT")
            assert t.inputs["Color"].is_linked and t.inputs["Normal"].is_linked
        else:
            assert o.inputs["Surface"].links[0].from_node==b
        print("PASS",factory.__name__,mode,len(nodes),len(links))
try: p.make_pine_needles(coordinate="invalid")
except ValueError: print("PASS rejects invalid coordinates")
else: raise AssertionError("unexpected accept")
