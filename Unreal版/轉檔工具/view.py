import bpy,sys,math,json
# view.py out.png  fbx,x,y,z,yaw[,scale] ... -- cam x y z tx ty tz
a=sys.argv[1:]; i=a.index('--'); out=a[0]; items=a[1:i]; c=list(map(float,a[i+1:i+7]))
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.render.engine='CYCLES'; S.cycles.samples=24; S.cycles.device='CPU'; S.cycles.use_denoising=False; S.render.resolution_x=1280; S.render.resolution_y=640
COL={'CarPaint':(.45,.01,.015),'CarPaint2':(.01,.01,.012),'CarGlass':(.02,.03,.03),'CarTire':(.012,)*3,'CarRim1':(.05,)*3,'CarRim2':(.6,)*3,'CarBrake':(.6,.01,.01),'CarHead':(.9,)*3}
for it in items:
    f,x,y,z,w=it.split(',')[:5]; s=float(it.split(',')[5]) if it.count(',')>4 else 1; b=set(S.objects); bpy.ops.import_scene.fbx(filepath=f)
    for o in set(S.objects)-b:
        o.location=(float(x),float(y),float(z)); o.rotation_euler.z+=math.radians(float(w)); o.scale=[v*s for v in o.scale]
        for sl in o.material_slots:
            m=sl.material; m.use_nodes=True; n=m.node_tree; p=n.nodes.get('Principled BSDF'); k=m.name.split('.')[0]
            if k in COL: p.inputs['Base Color'].default_value=(*COL[k],1); p.inputs['Roughness'].default_value=.3; p.inputs['Metallic'].default_value=.8 if 'Rim2' in k else 0
            elif o.data.color_attributes:
                v=n.nodes.new('ShaderNodeVertexColor'); g=n.nodes.new('ShaderNodeVectorMath'); g.operation='MULTIPLY'; h=n.nodes.new('ShaderNodeVectorMath'); h.operation='SCALE'; h.inputs['Scale'].default_value=2.5; n.links.new(v.outputs[0],g.inputs[0]); n.links.new(v.outputs[0],g.inputs[1]); n.links.new(g.outputs[0],h.inputs[0]); n.links.new(h.outputs[0],p.inputs['Base Color']); p.inputs['Roughness'].default_value=.6
bpy.ops.mesh.primitive_plane_add(size=200); m=bpy.data.materials.new('g'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.12,.12,.12,1); bpy.context.object.data.materials.append(m)
W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; W.node_tree.nodes['Background'].inputs[0].default_value=(.5,.65,.9,1); W.node_tree.nodes['Background'].inputs[1].default_value=.8
bpy.ops.object.light_add(type='SUN',rotation=(.8,.3,.6)); bpy.context.object.data.energy=3.5
from mathutils import Vector
bpy.ops.object.camera_add(location=c[:3]); o=bpy.context.object; o.rotation_euler=(Vector(c[3:])-Vector(c[:3])).to_track_quat('-Z','Y').to_euler(); o.data.lens=32; S.camera=o; S.view_settings.view_transform='Standard'; S.render.filepath=out; bpy.ops.render.render(write_still=True)
