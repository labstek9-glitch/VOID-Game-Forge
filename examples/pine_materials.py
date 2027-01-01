"""Original Blender 4.x procedural pine bark, twig and needle PBR materials.

Apply object scale. Local object Z follows strand length; UV mode expects an
unwrapped metre-calibrated UV map (U across the strand, V along it).
Materials are reusable; no external images, renderer or scene is created.
Bake maps or otherwise adapt shaders for runtime engines that cannot evaluate
Blender nodes. Translucency is a thin-leaf approximation, not measured optics.
"""
import bpy


def _base(name, coordinate):
    if coordinate not in {"object", "uv"}:
        raise ValueError("coordinate must be object or uv")
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nt=mat.node_tree
    nt.nodes.clear()
    tex=nt.nodes.new("ShaderNodeTexCoord")
    tex.label="Metre-scale local coordinates"
    tex.location=(-1100,0)
    bsdf=nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location=(700,0)
    bsdf.inputs["IOR"].default_value=1.46
    output=nt.nodes.new("ShaderNodeOutputMaterial")
    output.location=(1100,0)
    nt.links.new(bsdf.outputs["BSDF"],output.inputs["Surface"])
    return mat,nt,tex.outputs["Object" if coordinate=="object" else "UV"],bsdf,output


def _mapped(nt,source,frequency,coordinate,location):
    """Frequency in reciprocal metres across, along (and irrelevant UV Z)."""
    cross,along=frequency
    m=nt.nodes.new("ShaderNodeVectorMath")
    m.operation="MULTIPLY"
    m.inputs[1].default_value=(cross,cross,along) if coordinate=="object" else (cross,along,1)
    m.location=location
    m.label=f"{cross:g}/m cross, {along:g}/m length"
    nt.links.new(source,m.inputs[0])
    return m.outputs["Vector"]


def _noise(nt,source,detail,location):
    n=nt.nodes.new("ShaderNodeTexNoise")
    n.noise_dimensions="3D"
    n.inputs["Scale"].default_value=1
    n.inputs["Detail"].default_value=detail
    n.inputs["Roughness"].default_value=.65
    n.location=location
    nt.links.new(source,n.inputs["Vector"])
    return n.outputs["Fac"]


def _ramp(nt,source,stops,location,label):
    n=nt.nodes.new("ShaderNodeValToRGB")
    n.location=location
    n.label=label
    r=n.color_ramp
    r.interpolation="LINEAR"
    for i,(pos,col) in enumerate(stops):
        e=r.elements[i] if i<2 else r.elements.new(pos)
        e.position=pos
        e.color=(*col,1)
    nt.links.new(source,n.inputs["Fac"])
    return n.outputs["Color"]


def _multiply(nt,a,b,location,label):
    n=nt.nodes.new("ShaderNodeMath")
    n.operation="MULTIPLY"
    n.location=location
    n.label=label
    nt.links.new(a,n.inputs[0]); nt.links.new(b,n.inputs[1])
    return n.outputs[0]


def _bump(nt,source,bsdf,distance,strength,location):
    n=nt.nodes.new("ShaderNodeBump")
    n.location=location
    n.inputs["Distance"].default_value=distance
    n.inputs["Strength"].default_value=strength
    nt.links.new(source,n.inputs["Height"])
    nt.links.new(n.outputs["Normal"],bsdf.inputs["Normal"])
    return n.outputs["Normal"]


def _roughness(nt,source,bsdf,minimum,maximum,location):
    n=nt.nodes.new("ShaderNodeMapRange")
    n.clamp=True
    n.location=location
    n.inputs["To Min"].default_value=minimum
    n.inputs["To Max"].default_value=maximum
    nt.links.new(source,n.inputs["Value"])
    nt.links.new(n.outputs["Result"],bsdf.inputs["Roughness"])


def _bark(name,coordinate,twig):
    mat,nt,source,b,output=_base(name,coordinate)
    freq=(125.,14.) if twig else (46.,4.5)
    major=_mapped(nt,source,freq,coordinate,(-880,230))
    ridge=nt.nodes.new("ShaderNodeTexVoronoi")
    ridge.voronoi_dimensions="3D"
    ridge.feature="DISTANCE_TO_EDGE"
    ridge.inputs["Scale"].default_value=1
    ridge.location=(-650,230)
    ridge.label="Longitudinal fissures"
    nt.links.new(major,ridge.inputs["Vector"])
    edge=ridge.outputs["Distance"]
    fine=_noise(nt,_mapped(nt,source,(350.,90.) if twig else (210.,28.),coordinate,(-880,-120)),2.0,(-650,-120))
    height=_multiply(nt,edge,fine,(-360,-70),"Broken bark plate relief")
    palette=[(0.0,(.025,.012,.005)),(.12,(.065,.036,.015)),(.32,(.19,.098,.040)),(.65,(.29,.17,.076))] if twig else [(0.0,(.018,.009,.004)),(.09,(.044,.022,.011)),(.24,(.12,.066,.030)),(.58,(.23,.125,.052))]
    color=_ramp(nt,height,palette,(-80,270),"Dark cracks to weathered wood")
    nt.links.new(color,b.inputs["Base Color"])
    _roughness(nt,fine,b,.66,.9,(110,-15))
    _bump(nt,height,b,.0002 if twig else .0016,.45 if twig else .62,(350,-180))
    b.inputs["Specular IOR Level"].default_value=.32
    mat.diffuse_color=(*palette[2][1],1)
    return mat


def make_pine_bark(name="Pine Bark",*,coordinate="object"):
    """Weathered trunk/bough bark; metre-scale longitudinal plate fissures."""
    return _bark(name,coordinate,False)


def make_pine_twig(name="Pine Twig",*,coordinate="object"):
    """Finer brown twig surface calibrated separately from mature bark."""
    return _bark(name,coordinate,True)


def make_pine_needles(name="Pine Needles",*,coordinate="object"):
    """Green needle strands with fine grooves and thin-leaf diffuse transmission."""
    mat,nt,source,b,output=_base(name,coordinate)
    fine=_noise(nt,_mapped(nt,source,(2800.,160.),coordinate,(-880,-130)),1.6,(-650,-130))
    broad=_noise(nt,_mapped(nt,source,(320.,24.),coordinate,(-880,220)),2.,(-650,220))
    palette=[(.05,(.012,.036,.010)),(.36,(.029,.080,.019)),(.65,(.073,.151,.037)),(.92,(.13,.23,.062))]
    color=_ramp(nt,broad,palette,(-320,220),"Local chlorophyll colour variation")
    nt.links.new(color,b.inputs["Base Color"])
    _roughness(nt,fine,b,.42,.62,(-40,-20))
    normal=_bump(nt,fine,b,.000035,.24,(280,-220))
    b.inputs["Specular IOR Level"].default_value=.35
    b.inputs["Subsurface Weight"].default_value=.02
    b.inputs["Subsurface Scale"].default_value=.0003
    leaf=nt.nodes.new("ShaderNodeBsdfTranslucent")
    leaf.location=(710,-340)
    leaf.label="Thin needle backscatter"
    nt.links.new(color,leaf.inputs["Color"])
    nt.links.new(normal,leaf.inputs["Normal"])
    mix=nt.nodes.new("ShaderNodeMixShader")
    mix.location=(980,-100)
    mix.inputs[0].default_value=.14
    nt.links.new(b.outputs["BSDF"],mix.inputs[1])
    nt.links.new(leaf.outputs["BSDF"],mix.inputs[2])
    nt.links.new(mix.outputs[0],output.inputs["Surface"])
    output.location=(1190,0)
    mat.diffuse_color=(*palette[2][1],1)
    return mat
