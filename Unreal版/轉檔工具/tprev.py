import bpy,numpy as np,json,math,sys
from mathutils import Vector,Matrix
P='/mnt/user-data/uploads/UE5Projects/NanyiRace/probe/Out/'; R='/home/claude/uer/Raw/'; K=sys.argv[2:]; SC=float(sys.argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
def mt(n,img,al,us=1):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; p=t.nodes['Principled BSDF']; i=t.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(img); 
    if al:
        x=t.nodes.new('ShaderNodeMixShader'); d=t.nodes.new('ShaderNodeBsdfTranslucent'); h=t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value=1.6; t.links.new(i.outputs[0],h.inputs['Color']); t.links.new(h.outputs[0],d.inputs['Color']); x.inputs[0].default_value=.35; t.links.new(p.outputs[0],x.inputs[1]); t.links.new(d.outputs[0],x.inputs[2]); t.links.new(x.outputs[0],t.nodes['Material Output'].inputs[0])
    t.links.new(i.outputs[0],p.inputs['Base Color']); p.inputs['Roughness'].default_value=.55 if al else .95; return m
L=mt('L',P+'T_LeafTree_01_Foliage_CA.png',1); Bk=mt('B',P+'T_Bark_01_C.png',0); tw=[]
for i in range(1,6):
    b=set(S.objects); bpy.ops.import_scene.fbx(filepath=P+f'Leaf_Twig_0{i}.fbx'); o=[q for q in set(S.objects)-b if q.type=='MESH'][0]; me=o.data; me.transform(o.matrix_world); me.materials.clear(); me.materials.append(L); me.materials.append(Bk); tw.append(me); bpy.data.objects.remove(o)
T=json.load(open(R+'twigs.json')); r=np.random.default_rng(1); X=0
for n in K:
    b=set(S.objects); bpy.ops.import_scene.fbx(filepath=R+f'Mesh/{n}.fbx'); 
    for o in set(S.objects)-b:
        o.location.x+=X
        for s in o.material_slots: s.material=Bk
    for q in T[n]:
        d=Vector(q[3:6]).normalized(); M=d.to_track_quat('Z','Y').to_matrix().to_4x4()@Matrix.Rotation(math.radians(q[6]),4,'Z')@Matrix.Diagonal((q[7]*SC*q[9],q[7]*SC*q[9],q[7]*SC,1)); o=bpy.data.objects.new('t',tw[int(q[8])]); o.matrix_world=Matrix.Translation((q[0]+X,q[1],q[2]))@M; S.collection.objects.link(o)
    X+=12
bpy.ops.mesh.primitive_plane_add(size=300); m=bpy.data.materials.new('g'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.08,.11,.04,1); bpy.context.object.data.materials.append(m)
W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; W.node_tree.nodes['Background'].inputs[0].default_value=(.45,.62,.95,1); W.node_tree.nodes['Background'].inputs[1].default_value=.9
bpy.ops.object.light_add(type='SUN',rotation=(.9,.2,.7)); bpy.context.object.data.energy=4
c=(X-12)/2; bpy.ops.object.camera_add(location=(c,-26 if X>30 else -20,2)); o=bpy.context.object; o.rotation_euler=(Vector((c,0,4.8))-o.location).to_track_quat('-Z','Y').to_euler(); o.data.lens=24 if X>30 else 30; S.camera=o; S.render.engine='CYCLES'; S.cycles.samples=20; S.cycles.device='CPU'; S.render.resolution_x=1600; S.render.resolution_y=640; S.view_settings.view_transform='AgX'; S.render.filepath='/tmp/tp.png'; bpy.ops.render.render(write_still=True)
