import bpy, bmesh, numpy as np, json, math, sys, os
from mathutils import Vector
OUT=os.path.abspath('../RawAssets/Mesh/')+'/'
S=bpy.context.scene
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(n): return bpy.data.materials.get(n) or bpy.data.materials.new(n)
class Part:
    """座標用館體座標 (a 往館內, b 往右, z 高)；Blender 裡 y=-b"""
    def __init__(s,name): s.name=name; s.obs=[]
    def raw(s,V,F,m,bevel=0,seg=2,top=None):
        me=bpy.data.meshes.new('p'); me.from_pydata([(a,-b,z) for a,b,z in V],[],F); me.materials.append(mat(m)); o=bpy.data.objects.new('p',me); bpy.context.scene.collection.objects.link(o)
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
        if bevel:
            mo=o.modifiers.new('b','BEVEL'); mo.width=bevel; mo.segments=seg; mo.limit_method='ANGLE'; mo.angle_limit=.6; mo.harden_normals=True
        o['top']=float(max(v[2] for v in V) if top is None else top); s.obs.append(o); return o
    def box(s,a0,a1,b0,b1,z0,z1,m,bevel=.012,**k):
        a0,a1=sorted((a0,a1));b0,b1=sorted((b0,b1));V=[(a,b,z) for z in(z0,z1) for a,b in((a0,b0),(a1,b0),(a1,b1),(a0,b1))]
        return s.raw(V,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],m,min(bevel,.45*min(a1-a0,b1-b0,z1-z0)),**k)
    def prism(s,P,Q,m,bevel=0,**k):
        n=len(P); return s.raw(list(P)+list(Q),[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],m,bevel,**k)
    def quad(s,V,m,**k): return s.raw(V,[tuple(range(len(V)))],m,0,**k)
    def tube(s,p,q,r,m,n=12):
        p,q=np.array(p,float),np.array(q,float);d=q-p;d/=np.linalg.norm(d);u=np.cross(d,[0,0,1] if abs(d[2])<.9 else [1,0,0]);u/=np.linalg.norm(u);v=np.cross(d,u)
        A=[tuple(p+r*(np.cos(t)*u+np.sin(t)*v)) for t in np.arange(n)/n*2*np.pi];B=[tuple(q+r*(np.cos(t)*u+np.sin(t)*v)) for t in np.arange(n)/n*2*np.pi]
        o=s.prism(A,B,m); o['smooth']=1; return o
    def cut(s,o,a0,a1,b0,b1,z0,z1):
        t=Part('x').box(a0,a1,b0,b1,z0,z1,o.data.materials[0].name,0); mo=o.modifiers.new('c','BOOLEAN'); mo.object=t; mo.operation='DIFFERENCE'; mo.solver='EXACT'; o.modifiers.move(len(o.modifiers)-1,0); o.setdefault('cuts',[]) if False else None; return t
    def finish(s,ub=0,ua=0,vz=0,collide=True):
        dg=bpy.context.evaluated_depsgraph_get(); bms=[]
        VV,FF,MI,U0,U1,SM,NN=[],[],[],[],[],[],[]; mats=[]; off=0
        for o in s.obs:
            ev=o.evaluated_get(dg); me=ev.to_mesh(); co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); mn=o.data.materials[0].name
            if mn not in mats: mats.append(mn)
            top=o['top']; cn=me.corner_normals
            for f in me.polygons:
                n=f.normal; ax=max(range(3),key=lambda i:abs(n[i])); FF.append([off+i for i in f.vertices]); MI.append(mats.index(mn)); SM.append(True)
                for li,vi in zip(f.loop_indices,f.vertices):
                    x,y,z=co[vi]; a,b=x,-y
                    if ax==0: u,v=b-ub,z-vz
                    elif ax==1: u,v=a-ua,z-vz
                    else: u,v=b-ub,a-ua
                    U0.append((u,v)); U1.append((((b if ax==0 else a)+8)/16, 1-min((top-z)/18.5,.99) if ax<2 else .5)); NN.append(tuple(n) if not o.get('smooth') or ax==9 else tuple(cn[li].vector))
            VV.append(co); off+=len(co); 
        V=np.vstack(VV); return emit(s.name,V,FF,mats,MI,U0,U1,NN)
def emit(name,V,F,mats,MI,U0,U1=None,NN=None,C=None,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata(V.tolist() if hasattr(V,'tolist') else V,[],F)
    for m in mats: me.materials.append(mat(m))
    me.polygons.foreach_set('material_index',MI); me.polygons.foreach_set('use_smooth',[smooth]*len(F))
    l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.asarray(U0,np.float32).ravel())
    if U1 is not None: l=me.uv_layers.new(name='UV1'); l.data.foreach_set('uv',np.asarray(U1,np.float32).ravel())
    if C is not None: c=me.color_attributes.new('Col','BYTE_COLOR','CORNER'); c.data.foreach_set('color',np.asarray(C,np.float32).ravel())
    me.update()
    if NN is not None: me.normals_split_custom_set(NN)
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def export(o):
    for x in bpy.context.scene.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.export_scene.fbx(filepath=OUT+o.name+'.fbx',use_selection=True,object_types={'MESH'},mesh_smooth_type='FACE',use_tspace=False,axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_UNITS',colors_type='LINEAR',bake_anim=False,add_leaf_bones=False)
    print(o.name,len(o.data.polygons),[m.name for m in o.data.materials],flush=True)
G=2.7; H=16.4
def tower():
    p=Part('SM_Han_Tower'); T=.35
    o=p.box(-7.5,7.5,-7.5,7.5,G,H,'Conc',.018,top=H)
    p.cut(o,-7.5+T,7.5-T,-7.5+T,7.5-T,G+.35,H-.55); p.cut(o,-7.5+T,7.5-T,-7.5+T,7.5-T,H-.4,H+1)
    p.cut(o,-8,-6.9,-1.6,4.72,9.6,15.25)
    for s in(-1,1): p.cut(o,3.5,4.7,s*7.7,s*6.9,9.4,12)
    p.cut(o,-1.4,.2,-7.8,-6.9,8.3,10.6)
    f=p.finish(ub=-7.5,ua=-7.5,vz=H)
    d=Part('SM_Han_Window'); F=-7.5; b0,bm,b1=-1.6,.1,4.72; t0,t1=9.6,15.25; ax,bx=F-1.75,.95
    d.box(F+.12,F+.16,b0+.05,bm-.02,t0+.06,t1-.06,'GlassDark',0)
    for x in(b0,bm-.06): d.box(F+.04,F+.2,x,x+.06,t0,t1,'Frame',.004)
    for z in(t0,t1-.06): d.box(F+.04,F+.2,b0,bm,z,z+.06,'Frame',.004)
    # 凸出來的混凝土片：內側與底面紅色
    W=.16; T0,T1=t0+.22,t1+.3; e=np.array([ax,bx]); r=np.array([F,b1]); u=(r-e)/np.linalg.norm(r-e); nn=np.array([-u[1],u[0]]); nn=nn if nn[0]>0 else -nn
    q=lambda P,z:(P[0],P[1],z)
    d.prism([q(e,T0),q(r,t0),q(r,t1-.02),q(e,T1)],[q(e+nn*W,T0),q(r+nn*W+u*.05,t0),q(r+nn*W+u*.05,t1-.02),q(e+nn*W,T1)],'Conc',.012,top=H)
    E=e+nn*W; k=.02
    d.prism([(F+.02,bm,t0),(E[0],E[1]-.03,T0),(E[0],E[1]-.03,T1-.05),(F+.02,bm,t1-.03)],[(F+.02,bm+.05,t0),(E[0]+.02,E[1]+.03,T0),(E[0]+.02,E[1]+.03,T1-.05),(F+.02,bm+.05,t1-.03)],'RedPaint',.004)
    d.box(e[0]-.0,e[0]+.02,e[1]-.012,e[1]+.0,T0,T1-.02,'RedPaint',0)
    d.prism([(F+.02,bm,t0),(E[0],E[1]-.02,T0),(F+.02,b1-.02,t0)],[(F+.02,bm,t0+.05),(E[0],E[1]-.02,T0+.05),(F+.02,b1-.02,t0+.05)],'RedPaint',.003)
    d.prism([(F+.02,bm,t1-.05),(E[0],E[1],T1-.06),(F+.02,b1-.02,t1-.05)],[(F+.02,bm,t1),(E[0],E[1],T1),(F+.02,b1-.02,t1)],'Conc',.003)
    for s in(-1,1): d.box(3.55,4.65,s*7.36,s*7.32,9.45,11.95,'GlassDark',0); 
    d.box(-1.35,.15,-7.36,-7.32,8.35,10.55,'GlassDark',0)
    d.box(-1.8,3.6,-8.85,-7.5,8.05,8.3,'Conc',.015)
    for a in np.arange(-1.7,3.6,.88): d.tube((a,-8.75,8.3),(a,-8.75,9.35),.018,'Steel')
    for z in(8.55,8.75,8.95,9.15,9.35): d.tube((-1.7,-8.75,z),(3.5,-8.75,z),.012 if z<9.3 else .022,'Steel')
    for z in np.linspace(5.4,7.9,14): d.box(-1.6,-1.2,-8.6,-7.5,z,z+.05,'Steel',.004)
    d.box(-2.6,-1.3,-4.9,-3.5,H-.4,H+.55,'Metal',.02); d.box(-2.6,-1.3,3.4,4.9,H-.4,H+.55,'Metal',.02); d.box(-7.15,7.15,-7.15,7.15,H-.42,H-.4,'Pave',0)
    return [f,d.finish(ub=-7.5,ua=-7.5,vz=H)]
def ground():
    p=Part('SM_Han_Ground'); A=-6.55
    # 一樓：左清水模牆、灰門、五片落地玻璃、右清水模牆
    p.box(A,A+.3,-7.15,-3.62,-.3,G,'Conc'); p.box(A,A+.3,4.62,7.15,-.3,G,'Conc'); p.box(A,A+.3,-3.62,4.62,G-.18,G,'Conc',.004)
    for s in(-1,1): p.box(A+.3,7.1,s*7.15,s*6.85,-.3,G,'Conc')
    p.box(6.8,7.1,-6.85,6.85,-.3,G,'Conc')
    for i in(0,1): p.box(A+.04,A+.1,-3.6+i*1.2,-2.42+i*1.2,.03,G-.2,'DoorGrey',.006)
    p.box(A+.0,A+.04,-2.52,-2.49,1.0,1.35,'Steel',.004); p.box(A+.0,A+.04,-2.3,-2.27,1.0,1.35,'Steel',.004)
    g0,g1=-1.18,4.6; n=6; w=(g1-g0)/n
    for i in range(n+1): p.box(A+.02,A+.12,g0+i*w-.03,g0+i*w+.03,.02,G-.18,'Frame',.004)
    for z in(.02,2.05,G-.24): p.box(A+.03,A+.11,g0,g1,z,z+.05,'Frame',.004)
    for i in range(n): p.box(A+.06,A+.075,g0+i*w+.03,g0+(i+1)*w-.03,.07,G-.24,'GlassClear',0)
    # 室內
    p.box(A+.1,6.8,-6.85,6.85,-.08,.02,'FloorIn',0); p.box(A+.15,6.8,-6.85,6.85,G-.12,G-.08,'White',0); p.box(1.6,1.75,-6.85,6.85,.02,G-.12,'White',0)
    for b in np.arange(-5.2,6,2.1):
        for a in(-5.2,-3.2,-1.2): p.box(a-.6,a+.6,b-.06,b+.06,G-.15,G-.12,'Lamp',.004)
    def table(a,b,l=1.5):
        p.box(a-.38,a+.38,b-l/2,b+l/2,.71,.75,'Wood',.006)
        for x in(-.33,.33):
            for y in(-l/2+.06,l/2-.06): p.box(a+x-.025,a+x+.025,b+y-.025,b+y+.025,.02,.71,'Wood',.004)
    def chair(a,b,s):
        p.box(a-.21,a+.21,b-.21,b+.21,.43,.46,'Wood',.006)
        for x in(-.19,.19):
            for y in(-.19,.19): p.box(a+x-.018,a+x+.018,b+y-.018,b+y+.018,.02,.43 if x*s<0 else .82,'Wood',.004)
        p.box(a+s*.19-.012,a+s*.19+.012,b-.19,b+.19,.6,.82,'Wood',.004)
    for b in(.6,2.5): 
        table(-4.6,b); 
        for y in(-.4,.4): chair(-5.25,b+y,-1); chair(-3.95,b+y,1)
    p.box(-6.0,-5.5,-1.0,-.5,.02,.95,'Wood',.01)
    for z in(.35,.75,1.15,1.55,1.95): p.box(1.25,1.6,-3.2,5.5,z,z+.03,'Wood',.004)
    r=np.random.default_rng(3); cols=['Book0','Book1','Book2','White']
    for z in(.38,.78,1.18,1.58):
        b=-3.1
        while b<5.3:
            w_=r.uniform(.02,.05); 
            if r.random()<.82: p.box(1.32,1.55,b,b+w_*.94,z,z+r.uniform(.2,.31),cols[r.integers(4)],0)
            b+=w_
    # 館名（貼圖薄片）、看板
    p2=Part('SM_Han_Name'); import subprocess; from mathutils import Matrix
    fo=bpy.data.fonts.load(subprocess.run(['fc-match','-f','%{file}','serif:lang=zh-tw'],capture_output=True,text=True).stdout)
    for tx_,b0,z0,sz in[('漢寶德',-6.3,1.62,.40),('紀念館',-5.0,1.88,.15),('HAN PAO-TEH',-5.0,1.76,.085),('MEMORIAL',-5.0,1.65,.085)]:
        cu=bpy.data.curves.new('t','FONT'); cu.body=tx_; cu.font=fo; cu.size=sz; cu.extrude=.006; cu.resolution_u=3; t=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(Matrix(((0,0,-1,A-.012),(-1,0,0,-b0),(0,1,0,z0),(0,0,0,1)))); me.materials.clear(); me.materials.append(mat('Sign')); bpy.data.objects.remove(t)
        o=bpy.data.objects.new('p',me); bpy.context.scene.collection.objects.link(o); o['top']=2.1; p2.obs.append(o)
    o2=p2.finish()
    p.box(-7.3,-7.26,-4.6,-3.95,.35,1.0,'White',.01)
    for b in(-4.55,-4.0): p.tube((-7.28,b,.0),(-7.28,b,1.05),.015,'Steel')
    return [p.finish(ub=-7.5,ua=-7.5,vz=G),o2]
def court():
    p=Part('SM_Han_Court'); c0,c1=-9.3,12.0
    # 前庭分塊澆置，留伸縮縫
    ea=[-21,-17.4,-13.8,-10.2,-6.6]; eb=[c0,-5.0,-.7,3.6,7.9,c1]
    for i in range(4):
        for j in range(5):
            if i in(1,2) and j==3: continue
            p.box(ea[i]+.006,ea[i+1]-.006,eb[j]+.006,eb[j+1]-.006,-1.2,.0,'Pave',.008)
    p.box(-6.6,8,-9.3,-7.15,-1.2,-.005,'Pave',.008); p.box(-7,8,7.15,12,-1.2,-.005,'Pave',.008)
    # 淺水池
    a0,a1,b0,b1=-17.4,-10.2,3.6,7.9
    for q in[(a0,a1,b0,b0+.2),(a0,a1,b1-.2,b1),(a0,a0+.2,b0+.2,b1-.2),(a1-.2,a1,b0+.2,b1-.2)]: p.box(*q,-1.2,.03,'Conc',.01)
    p.box(a0+.2,a1-.2,b0+.2,b1-.2,-1.2,-.3,'Pave',0); p.quad([(a0+.2,b0+.2,-.05),(a1-.2,b0+.2,-.05),(a1-.2,b1-.2,-.05),(a0+.2,b1-.2,-.05)],'Water')
    # 左右矮牆、左邊開門洞的橫牆
    p.box(-23.4,-7,c0-.35,c0,-1.5,.72,'Conc'); p.box(-23.6,1.5,c1,c1+.4,-1.5,.95,'Conc')
    p.box(-7.5,-7.15,-15.5,-10.9,-1,2.3,'Conc'); p.box(-7.5,-7.15,-10.9,-9.7,2.0,2.3,'Conc',.004); p.box(-7.5,-7.15,-9.7,-7.5,-1,2.3,'Conc')
    # 前緣三階、右邊緩坡、粗面石條
    st=.14
    for k in range(3): p.box(-21.5-k*.5,-21.0-k*.5+.0,c0,4.6,-1.2,-st*(k+1),'Pave',.012)
    p.prism([(-21,4.6,0),(-24.2,4.6,-.55),(-24.2,c1,-.55),(-21,c1,0)],[(-21,4.6,-1.2),(-24.2,4.6,-1.2),(-24.2,c1,-1.2),(-21,c1,-1.2)],'Pave',.006)
    p.box(-24.2,-22.52,c0,4.6,-1.2,-.555,'Strip',.006); p.box(-26.0,-24.2,c0-.4,c1+1.4,-1.2,-.56,'Strip',.008); p.box(-26.15,-26.0,c0-.6,c1+1.6,-1.2,-.54,'Conc',.015)
    p.box(-19.4,-18.95,-8.8,-8.35,0,1.12,'DoorGrey',.02); p.box(-19.42,-19.4,-8.75,-8.4,.55,1.05,'White',.002)
    # 右側上二樓平台的梯
    n=21; L0=-8.6; r=.29; h=3.6
    for i in range(n): p.box(L0+i*r,L0+n*r,8.2,10.2,h*i/n,h*(i+1)/n,'Pave',.008)
    e=L0+n*r; p.box(e,6.5,7.5,10.2,h-.25,h,'Conc'); p.box(5.7,6.3,8.5,9.9,-.5,h-.25,'Conc')
    p.prism([(L0-.3,10.2,-.5),(e,10.2,-.5),(e,10.2,h+1.1),(L0-.3,10.2,1.1)],[(L0-.3,10.45,-.5),(e,10.45,-.5),(e,10.45,h+1.1),(L0-.3,10.45,1.1)],'Conc',.012)
    p.tube((e,10.3,h+1.05),(6.4,10.3,h+1.05),.022,'Steel'); p.tube((6.4,10.3,h+1.05),(6.4,7.7,h+1.05),.022,'Steel')
    for z in(.25,.45,.65,.85): p.tube((e,10.3,h+z),(6.4,10.3,h+z),.01,'Steel'); p.tube((6.4,10.3,h+z),(6.4,7.7,h+z),.01,'Steel')
    for x in np.arange(e,6.5,.95): p.tube((x,10.3,h),(x,10.3,h+1.05),.018,'Steel')
    return [p.finish(ub=c0,ua=-21,vz=0)]
D=json.load(open('/home/claude/w/dump_out.json')); HG=np.array(D['H'])-13.28; CG=np.array(D['C'])
from scipy.ndimage import map_coordinates, gaussian_filter
HS=gaussian_filter(HG,.7)
_a=np.arange(HS.shape[0])[:,None]*2.-120; _b=np.arange(HS.shape[1])[None]*2.-125   # 影片：右側草坪是緩坡，不是山坡
_cap=1.0+.055*(_a+15)+.035*(_b-13); _m=np.clip((_b-10)/6,0,1)*np.clip((78-_b)/8,0,1)*np.clip((_a+24)/4,0,1)*np.clip((46-_a)/12,0,1); HS=np.where(HS>_cap,HS*(1-_m)+_cap*_m,HS)
_c2=1.7-.017*_b+.02*(_a-12); _m2=np.clip((_a-4)/4,0,1)*np.clip((32-_a)/9,0,1)*np.clip((44-np.abs(_b))/12,0,1); HS=HS*(1-_m2)+np.minimum(HS,_c2)*_m2
def road_s(a,b):
    """到主車道中線的距離"""
    best=np.full(np.shape(a),1e9)
    for r in D['R']:
        if r['h']!=4.8: continue
        P=np.array(r['p']); P=P[np.r_[True,np.hypot(*np.diff(P,axis=0).T)>.01]]
        for p,q in zip(P[:-1],P[1:]):
            d=q-p;L=d@d;t=np.clip(((a-p[0])*d[0]+(b-p[1])*d[1])/L,0,1);best=np.minimum(best,np.hypot(a-p[0]-t*d[0],b-p[1]-t*d[1]))
    return best
def hgt(a,b,raw=False):
    a=np.asarray(a,float);b=np.asarray(b,float);h=map_coordinates(HS,[(a+120)/2,(b+125)/2],order=1,mode='nearest')
    if raw: return h
    n=np.sin(a*1.7+b*.9)*.02+np.sin(a*.63-b*1.31)*.035+np.sin(a*3.1+b*4.2)*.008
    # 館前平台兩側的草地貼齊矮牆
    return h+n
def inrect(a,b,r,m=0): return (a>r[0]-m)&(a<r[1]+m)&(b>r[2]-m)&(b<r[3]+m)
PADS=[(-26.1,8,-9.6,12.3),(-7.4,7.4,-7.4,7.4)]
ROADZ=-.62; RW=5.4
def terrain():
    ga=np.concatenate([np.arange(-119,-60,2),np.arange(-60,30,.5),np.arange(30,129,2)]); gb=np.concatenate([np.arange(-124,-45,2),np.arange(-45,45,.5),np.arange(45,125,2)])
    A,B=np.meshgrid(ga,gb,indexing='ij'); Z=hgt(A,B); d=road_s(A,B); w=np.clip((RW+3.5-d)/3.5,0,1); w=w*w*(3-2*w); Z=Z*(1-w)+(ROADZ+.02)*w; Z=np.where(d<RW-.3,ROADZ-.25,Z)
    LW=-8.3+(A+6.9)*.18
    # 影片反算的地面高度：館後略高、左側草坡、右側草地
    K=np.array([(8.5,-8,1.85),(8.5,0,1.65),(8.5,8,1.45),(8,13,1.25),(4.5,-9.5,1.35),(0,-9.5,1.15),(-6,-10,1.0),(-6.4,-14.5,1.3),(0,-15,1.5),(-10,-11,.62),(-16,-12.5,.35),(-22,-13.5,-.1),(-22,13,.1),(-15,13,.55),(-8,13,.8),(0,13,1.05),(-16,17,.75),(-6,18,1.15),(4,17,1.3),(15,0,1.75),(14,-16,2.0),(17,17,1.4)])
    W=1/(((A[...,None]-K[:,0])**2+(B[...,None]-K[:,1])**2)+1.2)**1.6; T_=(W*K[:,2]).sum(-1)/W.sum(-1)
    dx=np.maximum(np.maximum(-24-A,A-8),np.maximum(LW-B,B-12.3)).clip(0); near=np.clip(1-(dx-2)/9,0,1); near=near*near*(3-2*near)*np.clip((A+26)/3,0,1)*np.clip((d-RW-.3)/2.5,0,1); T_=np.where(A>8,np.maximum(T_,np.minimum(Z,T_+(A-8)*.25)),T_); Z=Z*(1-near)+T_*near
    pad=((A>-26.1+.35)&(A<4.05)&(B>LW-.15)&(B<12.15)&~((A>-6.3)&(B<-8.5)))|((A>4.0)&(A<7.3)&(np.abs(B)<7.3)); Z=np.where(pad,-1.3,Z)
    np.savez('/tmp/terr.npz',ga=ga,gb=gb,Z=Z)
    na,nb=len(ga),len(gb); V=np.stack([A,-B,Z],-1).reshape(-1,3); I=np.arange(na*nb).reshape(na,nb); f=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4)
    cl=map_coordinates((CG==1).astype(float),[(A+120)/2,(B+125)/2],order=1).ravel(); lake=map_coordinates((CG==4).astype(float),[(A+120)/2,(B+125)/2],order=1).ravel(); hill=np.clip(np.maximum(cl,(A.ravel()-14)/8),0,1); f=f[:,::-1]; lp=f.ravel(); uv=np.zeros((len(lp),2)); col=np.stack([hill,lake,np.zeros_like(hill),np.ones_like(hill)],-1)[lp]
    return [emit('SM_Terrain',V,f.tolist(),['Terrain'],[0]*len(f),uv,uv,None,col)]
def fixuv(o):
    uv=np.empty(len(o.data.loops)*2,np.float32);vi=np.empty(len(o.data.loops),int);o.data.loops.foreach_get('vertex_index',vi);co=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',co);co=co.reshape(-1,3)[vi]; o.data.uv_layers['UVMap'].data.foreach_set('uv',np.stack([-co[:,1],co[:,0]],-1).astype(np.float32).ravel()); o.data.uv_layers['UV1'].data.foreach_set('uv',np.full((len(vi)*2),.5,np.float32)); return o
def roadline(): 
    P=[p for r in D['R'][:2] for p in r['p']]; P=np.array(P); keep=[0]
    for i in range(1,len(P)):
        if np.hypot(*(P[i]-P[keep[-1]]))>3: keep.append(i)
    P=P[keep]; from scipy.interpolate import splprep,splev; tck,u=splprep(P.T,s=6); t=np.linspace(0,1,1400); x,y=splev(t,tck); s=np.concatenate([[0],np.cumsum(np.hypot(np.diff(x),np.diff(y)))]); n=int(s[-1]); q=np.arange(n)*1.; return np.interp(q,s,x),np.interp(q,s,y)
def road():
    x,y=roadline(); n=len(x); tx,ty=np.gradient(x),np.gradient(y); l=np.hypot(tx,ty);tx/=l;ty/=l
    V,F,U,M=[],[],[],[]; off=np.concatenate([np.linspace(-RW,RW,9)]); names=['Asphalt','White','Conc']
    for i in range(n):
        for o in off: V.append((x[i]-ty[i]*o,-(y[i]+tx[i]*o),ROADZ+.05*(1-(o/RW)**2)))
    k=len(off)
    for i in range(n-1):
        for j in range(k-1): F.append((i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1)); M.append(0)
    o=emit('SM_Road',np.array(V),F,names[:1],M,[(0,0)]*(4*len(F)),[(0,0)]*(4*len(F))); bm=bmesh.new();bm.from_mesh(o.data)
    if sum(f.normal.z for f in bm.faces)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    bm.to_mesh(o.data);bm.free();fixuv(o)
    # 緣石、標線、無障礙停車格
    p=Part('SM_RoadDetail')
    for i in range(0,n-1):
        for s in(-1,1):
            a=(x[i]-ty[i]*s*RW,y[i]+tx[i]*s*RW);b=(x[i+1]-ty[i+1]*s*RW,y[i+1]+tx[i+1]*s*RW);c=(x[i+1]-ty[i+1]*s*(RW+.16),y[i+1]+tx[i+1]*s*(RW+.16));d=(x[i]-ty[i]*s*(RW+.16),y[i]+tx[i]*s*(RW+.16))
            if not -60<y[i]<62 or (max(a[0],b[0])>-26.6 and -10.4<y[i]<14.5): continue
            p.prism([(*q,ROADZ-.2) for q in(a,b,c,d)],[(*q,ROADZ+.11) for q in(a,b,c,d)],'Conc',.014)
    zz=ROADZ+.056
    def line(a,b,w,m):
        a,b=np.array(a,float),np.array(b,float);d=(b-a)/np.linalg.norm(b-a);nn=np.array([-d[1],d[0]])*w/2;p.quad([(*(a-nn),zz),(*(b-nn),zz),(*(b+nn),zz),(*(a+nn),zz)],m)
    A0,A1=-29.6,-27.2
    for a,b in[((A0,-19),(A0,-11.6)),((A1,-19),(A1,-11.6)),((A0,-11.6),(A1,-10.2)),((A0,-13.6),(A1,-13.6)),((A0,-19),(A1,-19))]: line(a,b,.12,'Blue')
    for b in np.arange(-13.2,-11.6,.62): line((A0+.15,b),(A1-.15,b+.45),.13,'White')
    line((-28.7,-17.2),(-28.1,-15.6),1.0,'Blue')
    r=np.random.default_rng(77)
    def seam(P,w=.03):
        for q,k in zip(P[:-1],P[1:]): line(q,k,w,'Seam')
    for y0 in(-58,-44,-31,-19.5,-6,6.5,19,31,43,56):  # 照片裡一塊一塊的橫縫（略斜）
        i=int(np.argmin(np.abs(y-y0))); sk=r.uniform(-.12,.12); seam([(x[i]-ty[i]*q0+r.normal(0,.012),y[i]+tx[i]*q0+sk*q0+r.normal(0,.012)) for q0 in np.linspace(-RW+.05,RW-.05,14)],r.uniform(.022,.045))
    for q0 in(-1.6,1.75): seam([(x[i]-ty[i]*(q0+.03*np.sin(i*.05)),y[i]+tx[i]*(q0+.03*np.sin(i*.05))) for i in range(60,n-60,3)],.035)
    p.tube((-26.2,-13.4,-.6),(-26.2,-13.4,1.75),.03,'Steel'); p.box(-26.25,-26.22,-13.72,-13.08,1.1,1.75,'Blue',.004); p.box(-26.255,-26.25,-13.6,-13.2,1.3,1.62,'White',0)
    p.box(-25.4,-24.9,16.6,17.5,-.6,.95,'White',.02)
    p.tube((-23.5,22,-.4),(-23.5,22,4.2),.06,'DoorGrey'); p.box(-23.75,-23.25,21.75,22.25,4.2,4.6,'DoorGrey',.02); p.box(-23.68,-23.32,21.82,22.18,4.02,4.2,'Lamp',.01)
    return [o,p.finish()]
def far():
    """音像大樓（右後方土黃色高樓）與紅瓦小屋：只做遠景外觀"""
    p=Part('SM_Far'); a0,a1,b0,b1=42,68,87,107; z=3; h=46
    p.box(a0,a1,b0,b1,z-4,h,'Tan',.03); p.box(a0-1.2,a1+.6,b0-1.2,b1+.6,h,h+.5,'Conc',.03)
    p.box(4,40,87,96,-2,6.2,'Brown',.05); p.box(3.4,40.5,86.4,96.6,6.2,6.6,'Conc',.03)
    for a in np.arange(6,39,3.3): p.box(a,a+1.9,86.95,87.2,3.4,5.0,'GlassDark',0)
    for f in range(11):
        y=z+2.2+f*3.75
        for a in np.arange(a0+3,a1-3,4.2): p.box(a,a+2.2,b0-.06,b0+.3,y,y+1.6,'GlassDark',0); p.box(a-.1,a+2.3,b0-.25,b0,y+1.6,y+1.75,'Conc',.01)
        p.box(a0-.06,a0+.3,b0+15,b0+16.0,y,y+1.6,'GlassDark',0) if f in(1,9) else None; 
    p.box(a0-1.6,a0,b0+1,b0+9,h-6.5,h-6.2,'Conc',.02); p.box(a0-1.6,a0-1.45,b0+1,b0+9,h-6.2,h-5.1,'Tan',.02)
    c=(34,44); y=float(hgt([c[0]],[c[1]],raw=True)[0])-.3; p.box(c[0]-3,c[0]+3,c[1]-4,c[1]+4,y-1,y+2.9,'White',.02); P=[(c[0]-4,c[1]-5,y+2.9),(c[0]+4,c[1]-5,y+2.9),(c[0]+4,c[1]+5,y+2.9),(c[0]-4,c[1]+5,y+2.9)];t=[(c[0],c[1]-1.6,y+4.8),(c[0],c[1]+1.6,y+4.8)]
    p.raw(P+t,[(0,3,2,1),(0,1,4),(1,2,5,4),(2,3,5),(3,0,4,5)],'RoofRed')
    return [p.finish()]
if __name__=='__main__':
    for k in(sys.argv[1:] or ['tower','ground','court','terrain','road','far']):
        clear()
        for o in globals()[k]():
            if o.name=='SM_Terrain': fixuv(o)
            export(o)
    
