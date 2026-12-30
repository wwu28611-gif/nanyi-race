import sys; sys.path.insert(0,'/home/claude/ue/Tools')
from mesh import *
import mesh, cv2
R='/home/claude/uer/'; mesh.OUT=R+'Raw/Mesh/'
rng=np.random.default_rng(5)
SL={'Mechanical':'CarBlack','Glass':'CarGlass',None:'CarBlack','Material':'CarBlack','Interior 1':'CarInt','Floormat':'CarInt','Hardware':'CarMetal','Interior 3 Carmine':'CarRed','Interior 2':'CarInt','Dashboard':'CarInt','Paint 2 Carmine':'CarPaint2','Paint 1 Carmine':'CarPaint','Signallight':'CarSignal','Brakelight':'CarBrake','Headlight':'CarHead','Mirror':'CarMirror','Brake':'CarCaliper','Disc':'CarDisc','Tireside':'CarTire','Tiretread':'CarTire','Rim2':'CarRim2','Rim1':'CarRim1','Panel Sides':'CarBlack'}
def car():
    clear(); bpy.ops.import_scene.gltf(filepath='/home/claude/race/car_hi.glb'); dg=bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
    G={'body':[], 'WheelFrontL':[], 'WheelRearL':[], 'WheelFrontR':[], 'WheelRearR':[]}
    def root(o):
        while o:
            if o.name in G: return o.name
            o=o.parent
        return 'body'
    lo=[];hi=[]
    for o in bpy.context.scene.objects:
        if o.type!='MESH': continue
        me=o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); M=np.array(o.matrix_world); co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
        n=np.array([c.vector for c in me.corner_normals])@np.linalg.inv(M[:3,:3]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
        T=np.array([t.loops[:] for t in me.loop_triangles]); li=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',li); uv=np.zeros((len(me.loops),2))
        if me.uv_layers: u=np.empty(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv',u); uv=u.reshape(-1,2)
        mi=np.array([t.material_index for t in me.loop_triangles]); ms=[(s.material.name if s.material else None) for s in o.material_slots] or [None]
        c=co[li[T]][:,:,[1,0,2]]*[-1,1,1]; nn=n[T][:,:,[1,0,2]]*[-1,1,1]
        g=root(o); 
        if g!='body' and any('Brake'==(m or '').split('.')[0] for m in ms): g='body'
        G[g].append((c,nn,uv[T],[SL.get((ms[k] or 'x').split('.')[0],'CarBlack') for k in mi])); lo.append(c.min((0,1)));hi.append(c.max((0,1)))
    lo=np.min(lo,0);hi=np.max(hi,0); k=4.5/(hi[0]-lo[0]); ct=np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]); print('size',hi-lo,k)
    def put(name,L,org,flip=False):
        clear(); P=np.concatenate([(l[0]-ct)*k-org for l in L]);N=np.concatenate([l[1] for l in L]);U=np.concatenate([l[2] for l in L]);S_=sum([l[3] for l in L],[]); names=sorted(set(S_)); m=len(P)
        V,inv=np.unique(np.round(P.reshape(-1,3),5),axis=0,return_inverse=True); F=inv.reshape(-1,3); ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); cr=np.repeat(ok,3)
        export(emit(name,V,F[ok].tolist(),names,[names.index(s) for s,o_ in zip(S_,ok) if o_],U.reshape(-1,2)[cr],None,N.reshape(-1,3)[cr].tolist(),None))
    W=[]; rad=0
    for n in('WheelFrontL','WheelFrontR','WheelRearL','WheelRearR'):
        tr=[l for l in G[n]]; a=np.concatenate([((l[0]-ct)*k).reshape(-1,3) for l in tr]); c=(a.min(0)+a.max(0))/2; W.append((n,c)); rad=(a[:,2].max()-a[:,2].min())/2; print(n,c,rad,a[:,1].max()-a[:,1].min())
    d=dict(W); put('SM_Car_Body',G['body'],np.zeros(3))
    # UE +Y = Blender -Y
    s=lambda f:[n for n in f if d[n][1]<0][0]
    f=s(['WheelFrontL','WheelFrontR']); r=s(['WheelRearL','WheelRearR']); put('SM_Car_WheelF',G[f],d[f]); put('SM_Car_WheelR',G[r],d[r])
    ue=lambda c:[round(c[0]*100,1),round(-c[1]*100,1),round(c[2]*100,1)]; q=[ue(c) for _,c in W]; fr=sorted(q,key=lambda p:-p[0]); L=sorted(fr[:2],key=lambda p:p[1])+sorted(fr[2:],key=lambda p:p[1])
    json.dump({'wheels':L,'order':'FL(-Y),FR(+Y),RL(-Y),RR(+Y)','radius':round(rad*100,2),'wheelMeshSide':'+Y','size':[round(float(v*k*100),1) for v in hi-lo]},open(R+'work/car.json','w')); print(open(R+'work/car.json').read())
def V3(c): return (c[0],c[1],c[2])
class B:
    """原點底部中心，前進 +X；有倒角、頂點色、UV=公尺"""
    def __init__(s,name): clear(); s.name=name; s.o=[]
    def add(s,o,slot,col,bev=.01,seg=2,rough=.6,uv='box',us=1):
        o.data.materials.clear(); o.data.materials.append(mat(slot)); o['c']=[*col,rough]; o['uv']=uv; o['us']=us
        if bev: m=o.modifiers.new('b','BEVEL'); m.width=bev; m.segments=seg; m.limit_method='ANGLE'; m.angle_limit=.5; m.harden_normals=False
        s.o.append(o); return o
    def box(s,sz,c,slot,col,rot=(0,0,0),**k): bpy.ops.mesh.primitive_cube_add(size=1,location=c,rotation=rot); o=bpy.context.object; o.scale=sz; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); return s.add(o,slot,col,**k)
    def cyl(s,r0,r1,h,c,slot,col,n=48,rot=(0,0,0),**k): bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r0,radius2=r1,depth=h,location=c,rotation=rot); return s.add(bpy.context.object,slot,col,**k)
    def tor(s,R0,r,c,slot,col,rot=(0,0,0),**k): bpy.ops.mesh.primitive_torus_add(major_radius=R0,minor_radius=r,major_segments=48,minor_segments=18,location=c,rotation=rot); return s.add(bpy.context.object,slot,col,bev=0,**k)
    def done(s):
        dg=bpy.context.evaluated_depsgraph_get(); P=[];N=[];U=[];C=[];M=[]
        for o in s.o:
            me=o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); W=np.array(o.matrix_world); co=np.array([v.co for v in me.vertices]); co2=co@W[:3,:3].T+W[:3,3]; li=np.array([l.vertex_index for l in me.loops]); T_=np.array([t.loops[:] for t in me.loop_triangles]); fn=np.array([t.normal for t in me.loop_triangles]); 
            smooth=o['uv']!='box' ; cn=np.array([c.vector for c in me.corner_normals]); 
            # 角度 40 度內平滑
            p=co2[li[T_]]; n=(fn@W[:3,:3].T); vn={}
            key=li[T_]; acc=np.zeros((len(co),3)); ar=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
            from collections import defaultdict
            d=defaultdict(list)
            for i,t in enumerate(key):
                for v in t: d[v].append(i)
            NN=np.zeros_like(p)
            for i,t in enumerate(key):
                for j,v in enumerate(t):
                    q=[f for f in d[v] if n[f]@n[i]>.72]; w=(n[q]*ar[q,None]).sum(0); NN[i,j]=w/(np.linalg.norm(w)+1e-12)
            if o['uv']=='cyl':
                a=np.arctan2(co[li[T_]][...,1],co[li[T_]][...,0])/(2*np.pi)*o['us']; a[(a.max(1)-a.min(1))>.5*o['us']]=np.where(a[(a.max(1)-a.min(1))>.5*o['us']]<0,a[(a.max(1)-a.min(1))>.5*o['us']]+o['us'],a[(a.max(1)-a.min(1))>.5*o['us']]); z=co[li[T_]][...,2]; uv=np.stack([a,z/max(1e-6,co[:,2].max()-co[:,2].min())+.5],-1)
            else:
                l=co[li[T_]]; ax=np.abs(fn).argmax(1); uv=np.where((ax==0)[:,None,None],l[...,[1,2]],np.where((ax==1)[:,None,None],l[...,[0,2]],l[...,[0,1]]))*o['us']
            P.append(p);N.append(NN);U.append(uv);C.append(np.tile([*np.sqrt(np.clip(np.array(o['c'][:3])/2.5,0,1)),o['c'][3]],(len(p),3,1)));M+=[o.data.materials[0].name]*len(p)
        P=np.concatenate(P);N=np.concatenate(N);U=np.concatenate(U);C=np.concatenate(C); P=P-[.5,0,0] if 'ramp' in s.name else P; clear(); names=sorted(set(M)); V,inv=np.unique(np.round(P.reshape(-1,3),5),axis=0,return_inverse=True); F=inv.reshape(-1,3); ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); cr=np.repeat(ok,3)
        export(emit(s.name,V,F[ok].tolist(),names,[names.index(m) for m,q in zip(M,ok) if q],U.reshape(-1,2)[cr],None,N.reshape(-1,3)[cr].tolist(),C.reshape(-1,4)[cr])); print('   ',V.min(0).round(2),V.max(0).round(2))
sr=lambda h:[(lambda c:c/12.92 if c<.04045 else ((c+.055)/1.055)**2.4)(((h>>s)&255)/255) for s in(16,8,0)]
def props():
    pi=np.pi
    b=B('SM_O_crate'); wood=[.62,.42,.22]
    for f in range(6):
        for i in range(6):
            y=-.5+i*.2; k=float(rng.uniform(.75,1.1)); c=[v*k for v in wood]
            if f==0: b.box((1.1,.188,.04),(0,y,1.17),'PWood',c,bev=.006,rough=.85)
            if f==1: b.box((1.1,.188,.04),(0,y,.03),'PWood',c,bev=.006,rough=.85)
            if f in(2,3): b.box((.04,1.1,.188),((-1)**f*.57,0,.1+i*.2),'PWood',c,bev=.006,rough=.85)
            if f in(4,5): b.box((1.1,.04,.188),(0,(-1)**f*.57,.1+i*.2),'PWood',c,bev=.006,rough=.85)
    d=[.42,.27,.13]
    for x in(-1,1):
        for y in(-1,1): b.box((.12,.12,1.2),(x*.55,y*.55,.6),'PWood',d,bev=.012,rough=.85)
        for z in(.06,1.14): b.box((1.0,.05,.11),(0,x*.6,z),'PWood',d,bev=.01); b.box((.05,1.0,.11),(x*.6,0,z),'PWood',d,bev=.01)
        b.box((1.36,.045,.11),(0,x*.6,.6),'PWood',d,rot=(0,x*pi/4,0),bev=.01); b.box((.045,1.36,.11),(x*.6,0,.6),'PWood',d,rot=(x*pi/4,0,0),bev=.01)
    b.done()
    b=B('SM_O_cone'); o=sr(0xf0560f); w=[.86,.86,.84]; k=[.02,.02,.022]
    b.box((.42,.42,.045),(0,0,.0225),'PRubber',k,bev=.015,seg=3)
    for z0,z1,r0,r1,c in((.045,.24,.165,.122,o),(.24,.37,.123,.095,w),(.37,.46,.094,.074,o),(.46,.56,.075,.053,w),(.56,.70,.052,.024,o)): b.cyl(r0,r1,z1-z0,(0,0,(z0+z1)/2),'PPlastic',c,n=36,bev=0,rough=.35,uv='cyl')
    b.done()
    b=B('SM_O_tyre'); 
    for i,c in enumerate((0x161617,0xe0ddd4,0x161617,0xc02a1a)):
        c=[max(.012,v) for v in sr(c)]; z=.17+i*.34; b.tor(.47,.165,(0,0,z),'PRubber',c,rough=.8,uv='cyl')
        b.cyl(.655,.655,.17,(0,0,z),'PRubber',c,n=48,bev=.03,seg=3,rough=.8,uv='cyl')
        for t in range(30): a=t/30*2*pi; b.box((.02,.05,.19),(.655*np.cos(a),.655*np.sin(a),z),'PRubber',[v*.8 for v in c],rot=(0,0,a+.0),bev=0,rough=.85)
    b.done()
    b=B('SM_O_bale'); b.cyl(.72,.72,1.25,(0,0,.72),'PHay',[.72,.52,.22],n=64,rot=(pi/2,0,0),bev=.07,seg=4,rough=.95,uv='cyl',us=4)
    for y in(-.4,-.13,.13,.4): b.tor(.722,.008,(0,y,.72),'PPlastic',[.25,.06,.03],rot=(pi/2,0,0),rough=.7)
    b.done()
    b=B('SM_O_bar'); r=sr(0xd8381c); w=[.85,.85,.82]
    for z0,z1,r0,r1,c in((0,.05,.41,.41,k),(.05,.30,.40,.372,r),(.30,.36,.385,.385,r),(.36,.60,.366,.366,w),(.60,.66,.382,.382,r),(.66,.94,.36,.325,r),(.94,1.0,.335,.30,r)): b.cyl(r0,r1,z1-z0,(0,0,(z0+z1)/2),'PPlastic',c,n=48,bev=.012,rough=.4,uv='cyl')
    b.done()
    b=B('SM_O_ramp'); n=10      # 單位 1x1x1：由 0 升到 1
    for i in range(n): f=(i+.5)/n; q=float(rng.uniform(.8,1.1)); b.box((1/n*1.414-.004,.995,.035),(f,0,f-.03),'PWood',[v*q for v in wood],rot=(0,-pi/4,0),bev=0,rough=.8)
    for y in(-.47,-.16,.16,.47):
        V=[(0,y-.02,-.12),(1,y-.02,-.12),(1,y-.02,.94),(0,y-.02,-.06),(0,y+.02,-.12),(1,y+.02,-.12),(1,y+.02,.94),(0,y+.02,-.06)]; me=bpy.data.meshes.new('p'); me.from_pydata(V,[],[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]); o_=bpy.data.objects.new('p',me); bpy.context.scene.collection.objects.link(o_); b.add(o_,'PWood',d,bev=0,rough=.85)
    b.box((.02,.99,.30),(.985,0,.80),'PWood',d,bev=0); 
    for i in range(6): b.box((.09*1.414,.155,.01),(.925,(i-2.5)/6,.925+.004),'PPlastic',[.85,.85,.82] if i%2 else sr(0xc92a18),rot=(0,-pi/4,0),bev=0,rough=.5)
    b.done()
    b=B('SM_O_pad'); b.box((4.4,3.8,.03),(0,0,.015),'PPad',[.02,.03,.05],bev=.012); 
    for i in range(3):
        for y in(-1,1): b.box((.46,1.72,.012),(-1.25+i*1.25,y*.72,.036),'PGlow',[.1,.6,1.0],rot=(0,0,y*.62),bev=0)
    b.done()
    b=B('SM_O_drum'); red=[.42,.035,.02]; b.cyl(1,1,1.36,(0,0,0),'PLacquer',red,n=72,rot=(pi/2,0,0),bev=0,rough=.22,uv='cyl')
    for y in(-1,1):
        b.cyl(1.02,1.02,.10,(0,y*.66,0),'PLacquer',[v*.7 for v in red],n=72,rot=(pi/2,0,0),bev=.02,rough=.25,uv='cyl'); b.cyl(.96,.96,.03,(0,y*.715,0),'PSkin',[.74,.62,.42],n=72,rot=(pi/2,0,0),bev=.01,rough=.7); b.tor(.40,.022,(0,y*.733,0),'PLacquer',[.5,.06,.03],rot=(pi/2,0,0))
        for i in range(36): a=i/36*2*pi; bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.035,location=(1.02*np.cos(a),y*.66,1.02*np.sin(a))); b.add(bpy.context.object,'PBrass',[.83,.6,.24],bev=0,rough=.25)
    b.done()
def fx():
    def quad(name,slot,V,UV,F=((0,1,2,3),)): clear(); V=np.array(V,float); vi=[i for f in F for i in f]; export(emit(name,V,[list(f) for f in F],[slot],[0]*len(F),np.array(UV,float)[vi],None,None,None))
    q=.5; quad('SM_Puff','FPuff',[(-q,-q,0),(q,-q,0),(q,q,0),(-q,q,0)],[(0,0),(1,0),(1,1),(0,1)])
    quad('SM_Skid','FSkid',[(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[(0,0),(1,0),(1,1),(0,1)])
    n,m=16,10; V=[];U=[];F=[]
    for i in range(m+1):
        t=i/m; r=.09*(1-t)**.6*(1+.9*np.sin(min(1,t*3)*np.pi)*.4)+.004
        for j in range(n+1): a=j/n*2*np.pi; V.append((-1.6*t,r*np.cos(a),r*np.sin(a)));U.append((t,j/n))
    for i in range(m):
        for j in range(n): a=i*(n+1)+j; F.append((a,a+n+1,a+n+2,a+1))
    quad('SM_Flame','FFlame',V,U,F)
for f in(sys.argv[1:] or ['car','props','fx']): globals()[f]()
