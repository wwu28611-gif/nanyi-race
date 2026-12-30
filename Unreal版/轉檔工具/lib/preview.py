import bpy,json,math,sys,os,numpy as np
from mathutils import Matrix
R='/home/claude/ue/RawAssets/';bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
TX={'Conc':('Conc',8,6.4),'Pave':('Pave',6,6),'Asphalt':('Asphalt',5,5),'Strip':('Strip',.6,.6),'Terrain':('Lawn',4,4),'Bark':('Bark',1,1),'PalmBark':('PalmBark',1,1),'Tan':('Tan',2,2),'GrassP':('Lawn',4,4)}
CO={'Brown':(.15,.07,.045),'RailGrey':(.42,.44,.46),'Frame2':(.3,.31,.31),'Pebble':(.03,.032,.036),'Frost':(.55,.6,.6),'Screen':(.1,.2,.4),'Sign':(.02,.02,.02),'Seam':(.02,.02,.02),'Culm':(.16,.2,.05),'LeafBam':(.1,.15,.035),'GrassTall':(.2,.21,.07),'LeafDry':(.2,.12,.05),'RedPaint':(.45,.02,.015),'GlassDark':(.02,.03,.035),'GlassClear':None,'Frame':(.12,.12,.12),'DoorGrey':(.27,.28,.28),'Steel':(.45,.45,.45),'Metal':(.4,.4,.4),'White':(.75,.75,.72),'FloorIn':(.3,.27,.23),'Wood':(.42,.24,.1),'Lamp':(1,1,1),'Water':(.02,.05,.055),'Blue':(.03,.18,.45),'RoofRed':(.4,.1,.05),'LeafA':(.07,.13,.025),'LeafB':(.045,.10,.02),'LeafOld':(.10,.14,.04),'LeafPalm':(.08,.13,.03),'Grass':(.13,.19,.045),'GrassDry':(.33,.27,.12),'Book0':(.3,.05,.03),'Book1':(.05,.1,.25),'Book2':(.3,.25,.1),'Name':(.03,.03,.03)}
def fix(m):
    m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');b=n.new('ShaderNodeBsdfPrincipled');l.new(b.outputs[0],o.inputs[0]);k=m.name.split('.')[0]
    if k in TX:
        t,u,v=TX[k];uv=n.new('ShaderNodeUVMap');uv.uv_map='UVMap';mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/u,1/v,1);l.new(uv.outputs[0],mp.inputs[0])
        for f,s in(('BC','Base Color'),('N','Normal')):
            i=n.new('ShaderNodeTexImage');i.image=bpy.data.images.load(R+f'Tex/T_{t}_{f}.png',check_existing=True);l.new(mp.outputs[0],i.inputs[0])
            if f=='N': i.image.colorspace_settings.name='Non-Color';nm=n.new('ShaderNodeNormalMap');nm.convention='DIRECTX';l.new(i.outputs[0],nm.inputs['Color']);l.new(nm.outputs[0],b.inputs['Normal'])
            else: l.new(i.outputs[0],b.inputs[s])
        b.inputs['Roughness'].default_value=.85
    elif k=='GlassClear': g=n.new('ShaderNodeBsdfTransparent');h=n.new('ShaderNodeBsdfGlossy');h.inputs['Roughness'].default_value=.02;x=n.new('ShaderNodeMixShader');x.inputs[0].default_value=.12;l.new(g.outputs[0],x.inputs[1]);l.new(h.outputs[0],x.inputs[2]);l.new(x.outputs[0],o.inputs[0])
    else:
        c=CO.get(k,(.8,0,.8));b.inputs['Base Color'].default_value=(*[min(q,1) for q in c],1);b.inputs['Roughness'].default_value=.08 if k in('GlassDark','Water') else .5
        if k=='Lamp': b.inputs['Emission Color'].default_value=(1,.9,.7,1);b.inputs['Emission Strength'].default_value=6
L=json.load(open(R+'layout.json'));me={}
for f in sorted(os.listdir(R+'Mesh')):
    bpy.ops.import_scene.fbx(filepath=R+'Mesh/'+f);o=bpy.context.selected_objects[0];me[f[:-4]]=o
    if f[:-4] in L:
        base=o.data;mw=o.matrix_world.copy();r=np.random.default_rng(1);P=L[f[:-4]]
        if 'Grass' in f or 'Weed' in f: P=[p for p in P if -3000<p[0]<900 and abs(p[1])<2600][::3]
        for p in P:
            q=bpy.data.objects.new('i',base);q.matrix_world=Matrix.Translation((p[0]/100,-p[1]/100,p[2]/100))@Matrix.Rotation(-math.radians(p[3]),4,'Z')@Matrix.Scale(p[4],4)@mw;S.collection.objects.link(q)
        o.hide_render=True
for m in bpy.data.materials: fix(m)
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.6,.95,1);w.node_tree.nodes['Background'].inputs[1].default_value=.9
s=bpy.data.lights.new('s','SUN');s.energy=4.2;s.angle=.009;s.color=(1,.95,.86);so=bpy.data.objects.new('s',s);S.collection.objects.link(so)
from mathutils import Vector
def look(o,p,t): o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
look(so,(0,0,0),(1,-.75,-.85))
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);S.collection.objects.link(co);S.camera=co
S.render.engine='CYCLES';S.cycles.samples=int(os.environ.get('SPP','20'));S.cycles.use_denoising=True;S.cycles.max_bounces=5;S.render.resolution_x=960;S.render.resolution_y=540;S.view_settings.view_transform='AgX';S.cycles.transparent_max_bounces=8
C={'s1':((-28.4,10.5,1.5),(0,2.2,6.6),88),'s2':((-22,-16.3,1.9),(0,-1.5,8.0),88),'s3':((18.2,17.0,3.0),(0,0,8.0),84),'s4':((14.4,-18.6,3.4),(0,0,7.6),82),'s5':((-20.2,12.5-1.2,1.75),(-3,7.5,1.9),70),'s6':((-3.2,-2.6,1.62),(-4.6,6,1.1),84),'s7':((1.6,5.6,4.6),(-2.2,-7,6.6),92),'s8':((-13.5,-3.2,1.65),(-6,1.8,1.5),66)}
for k in sys.argv[1:] or C:
    p,t,f=C[k];look(co,(p[0],-p[1],p[2]),(t[0],-t[1],t[2]));c.angle=math.radians(f);S.render.filepath=f'/tmp/pv_{k}.png';bpy.ops.render.render(write_still=True)
