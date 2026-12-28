# Metal menu icons. blender -b -P icons.py -- <name> <outdir>
import bpy, sys, math
from mathutils import Vector
name, out = sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
def mat(n,c,metal=1.0,rough=.22,emit=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    if emit: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=emit
    return m
steel=mat('steel',(.62,.60,.57)); dark=mat('dark',(.035,.034,.033),.6,.3); amber=mat('amber',(.9,.27,.03),0,.45,.55)
root=bpy.data.objects.new('root',None); S.collection.objects.link(root)
def fin(o,m,bev=.06):
    o.data.materials.clear(); o.data.materials.append(m); o.parent=root
    if bev:
        b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=5; b.limit_method='ANGLE'
    for p in o.data.polygons: p.use_smooth=True
    w=o.modifiers.new('w','WEIGHTED_NORMAL'); w.keep_sharp=False
    return o
def slab(pts,depth,m,bev=.06,y=0):
    n=len(pts); d=depth/2
    v=[(x,y-d,z) for x,z in pts]+[(x,y+d,z) for x,z in pts]
    f=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    me=bpy.data.meshes.new('m'); me.from_pydata(v,[],f); me.validate(); 
    o=bpy.data.objects.new('o',me); S.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
    return fin(o,m,bev)
def rr(cx,cz,w,h,r,k=10):
    p=[]
    for sx,sz,a in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(k+1):
            t=math.radians(a+90*i/k); p.append((cx+sx*(w/2-r)+r*math.cos(t),cz+sz*(h/2-r)+r*math.sin(t)))
    return p
def circ(cx,cz,r,a=0,b=360,k=72): 
    e=k if b-a>=360 else k+1
    return [(cx+r*math.cos(math.radians(a+(b-a)*i/k)),cz+r*math.sin(math.radians(a+(b-a)*i/k))) for i in range(e)]
def ball(p,r,m,s=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=r,location=p); o=bpy.context.object; o.scale=s; return fin(o,m,0)
rot=(4,0,-24)
if name=='me':
    slab(circ(0,.5,.46),.34,steel,.09); slab(circ(0,-.86,.86,0,180),.34,steel,.09)
elif name=='projects':
    for x in(-.46,.46):
        for z in(-.46,.46): slab(rr(x,z,.8,.8,.2),.34,amber if x>0 and z>0 else steel,.08)
elif name=='videos':
    slab(rr(0,0,2,1.45,.36),.34,steel,.09); slab([(-.24,-.36),(.42,0),(-.24,.36)],.14,amber,.04,y=-.2)
elif name=='contact':
    slab(rr(0,0,2,1.4,.18),.3,steel,.08)
    slab([(-.86,.56),(0,-.16),(.86,.56),(.86,.42),(0,-.32),(-.86,.42)],.1,dark,.02,y=-.15)
elif name=='dice':
    bpy.ops.mesh.primitive_cube_add(size=1.5); fin(bpy.context.object,steel,.2); q=.76; a=.37
    for x,z in((a,a),(-a,-a),(0,0),(a,-a),(-a,a)): ball((x,-q,z),.13,dark,(1,.35,1))
    for y,z in((a,a),(-a,-a),(0,0)): ball((q,y,z),.13,dark,(.35,1,1))
    ball((0,0,q),.17,amber,(1,1,.35)); rot=(24,0,-34)
elif name=='tv':
    slab(rr(0,.14,2.1,1.35,.14),.2,steel,.06); slab(rr(0,.14,1.88,1.13,.07),.06,dark,.02,y=-.1)
    slab([(-.2,-.1),(.22,.14),(-.2,.38)],.05,amber,.015,y=-.15)
    slab(rr(0,-.62,.2,.3,.03),.12,steel,.03); slab(rr(0,-.8,1,.12,.05),.5,steel,.04)
elif name=='dial':
    slab(circ(0,0,1),.3,steel,.09); slab(circ(0,0,.76),.08,dark,.02,y=-.15)
    o=circ(0,0,.62,-40,150,60); i=circ(0,0,.5,-40,150,60)
    slab(o+i[::-1],.05,amber,.015,y=-.2); slab(circ(0,0,.3),.2,steel,.06,y=-.2)
root.rotation_euler=[math.radians(r) for r in rot]
def area(loc,size,e,c=(1,1,1),sy=None):
    l=bpy.data.lights.new('l','AREA'); l.energy=e; l.size=size; l.color=c
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new('l',l); o.location=loc; o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(o)
area((-3.5,-4,4.5),3,420,(1,.95,.88),1.6); area((4.5,-3,1),1,150,(.8,.88,1),4); area((0,3.5,4),4,260); area((-4,-5,-2),3,60,(1,.8,.6))
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear()
tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); cr=nt.nodes.new('ShaderNodeValToRGB'); bg=nt.nodes.new('ShaderNodeBackground'); wo=nt.nodes.new('ShaderNodeOutputWorld'); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=-1
nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs[2],mr.inputs[0]); nt.links.new(mr.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0]); nt.links.new(bg.outputs[0],wo.inputs[0])
e=cr.color_ramp.elements; e[0].position=.35; e[0].color=(.012,.011,.01,1); e[1].position=.95; e[1].color=(.55,.54,.52,1); m=e.new(.55); m.color=(.1,.095,.09,1)
c=bpy.data.cameras.new('c'); c.lens=85; co=bpy.data.objects.new('c',c); co.location=(0,-9,.6); co.rotation_euler=(-Vector(co.location)).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(co); S.camera=co
S.render.engine='CYCLES'; S.cycles.samples=64; S.cycles.use_denoising=True; S.cycles.device='CPU'
S.view_settings.view_transform='Standard'; S.view_settings.exposure=-.35; S.render.film_transparent=True; S.render.resolution_x=S.render.resolution_y=480; S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGBA'
S.render.filepath=f'{out}/{name}.png'; bpy.ops.render.render(write_still=True)
