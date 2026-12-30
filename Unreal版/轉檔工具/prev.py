import sys; sys.path[:0]=['/home/claude/ue/Tools','/home/claude/uer/xw']
from fr import *
import glob
from mathutils import Vector
s0=[int(a) for a in sys.argv[1].split(',')]; OUT_='/tmp/uprev'; os.makedirs(OUT_,exist_ok=True)
clear(); sc=bpy.context.scene; tr=np.array([TR[s] for s in s0]); rep=json.load(open('rep.json'))
def nearb(lo,hi): return any((lo[0]-60<p[0]<hi[0]+60) and (-hi[1]-60<p[1]<-lo[1]+60) for p in tr)
fs=[]
for f in glob.glob(OUTR+'Mesh/SM_*.fbx'):
    n=os.path.basename(f)[:-4]
    if n in rep: 
        if nearb(rep[n]['lo'],rep[n]['hi']): fs.append(f)
    elif n.startswith(('SM_R_','SM_D_Decor')):
        k=int(n[-2:]); 
        if any(abs(k-s/150-.3)<1.3 for s in s0): fs.append(f)
    elif n.startswith('SM_CG_') and n[6].isdigit():
        i,j=map(int,n.split('_')[2:]); x,z=-690+i*176+88,-710.7+j*176+88
        if any(np.hypot(x-p[0],z-p[1])<210 for p in tr): fs.append(f)
for f in fs: bpy.ops.import_scene.fbx(filepath=f)
im={}
for m in bpy.data.materials:
    n=m.name.split('.')[0]; m.use_nodes=True; nt=m.node_tree; b=nt.nodes.get('Principled BSDF'); m.use_backface_culling=False
    t=None
    if n.startswith(('Sign','Flag')): t='T_S_'+n.split('_',1)[1]
    elif n.startswith('T_'): t='T_W_'+n[2:]
    elif n=='Leaf': t='T_CLeaf'
    vc=nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name='Col'; k=nt.nodes.new('ShaderNodeVectorMath'); k.operation='MULTIPLY'; nt.links.new(vc.outputs[0],k.inputs[0]); nt.links.new(vc.outputs[0],k.inputs[1]); k2=nt.nodes.new('ShaderNodeVectorMath'); k2.operation='SCALE'; k2.inputs[3].default_value=2.5; nt.links.new(k.outputs[0],k2.inputs[0]); out=k2.outputs[0]
    if t:
        q=nt.nodes.new('ShaderNodeTexImage'); q.image=im.setdefault(t,None) or bpy.data.images.load(OUTR+f'Tex/{t}_BC.png'); im[t]=q.image; mu=nt.nodes.new('ShaderNodeVectorMath'); mu.operation='MULTIPLY'; nt.links.new(q.outputs[0],mu.inputs[0])
        if n.startswith('Flag'): mu.inputs[1].default_value=(1,1,1)
        else: nt.links.new(out,mu.inputs[1])
        out=mu.outputs[0]
        if n.startswith('SignA') or n=='Leaf': nt.links.new(q.outputs[1],b.inputs['Alpha'])
    if n in('Road','CGround'): b.inputs['Base Color'].default_value=(.06,.06,.065,1) if n=='Road' else (.10,.16,.04,1)
    else: nt.links.new(out,b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.7
    # 背面塗洋紅，檢查法線
    if len(sys.argv)>2:
        g=nt.nodes.new('ShaderNodeNewGeometry'); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,0,1,1); mx=nt.nodes.new('ShaderNodeMixShader'); nt.links.new(g.outputs['Backfacing'],mx.inputs[0]); nt.links.new(b.outputs[0],mx.inputs[1]); nt.links.new(e.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],nt.nodes['Material Output'].inputs[0])
sun=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); sun.data.energy=3.5; sun.rotation_euler=(.8,.2,.6); sc.collection.objects.link(sun); wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(.45,.62,.9,1); wd.node_tree.nodes['Background'].inputs[1].default_value=.8
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.angle=1.15; cam.data.clip_end=3000; sc.render.engine='CYCLES'; sc.cycles.samples=10; sc.cycles.use_denoising=False; sc.cycles.max_bounces=3; sc.render.resolution_x=760; sc.render.resolution_y=400; sc.view_settings.view_transform='Standard'
for s in s0:
    a=at(float(s),0.); c=at(float(min(s+35,TN-1)),0.); p=Vector((a[0],-a[1],SH[s,10]+2.2)); q=Vector((c[0],-c[1],SH[min(s+35,TN-1),10]+1.4)); cam.location=p; cam.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=f'{OUT_}/{s:04d}.png'; bpy.ops.render.render(write_still=True)
