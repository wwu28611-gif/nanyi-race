"""Blender (bpy) 產生葉叢貼圖：python art/leaf_render.py OUTDIR [名稱...]  全部程式建模，不用外部素材"""
import bpy, numpy as np, math, sys, os
OUT=sys.argv[1]; ONLY=sys.argv[2:]; RES=1024
class M:
    def __init__(s,seed): s.v=[];s.f=[];s.c=[];s.r=np.random.default_rng(seed)
    def blade(s,p,d,n,L,w,col,fold=.35,droop=.25,prof=None,seg=5):
        """一片葉：沿 d 長 L、寬 w，法線 n；中肋摺起、葉尖下垂"""
        d=d/np.linalg.norm(d); n=n-d*(n@d); n/=np.linalg.norm(n)+1e-9; e=np.cross(n,d); o=len(s.v); c=p.copy(); a=0
        for i in range(seg+1):
            t=i/seg; h=(prof or (lambda t:math.sin(math.pi*min(1,t*.96+.03))**.8*(1.15-.45*t)))(t)*w*.5
            for k,u in ((-1,h),(0,0),(1,h)): s.v.append(c+e*k*u+n*(abs(k)*u*fold)); s.c.append(np.r_[col*(1.0 if k else 1.18),1])
            a=droop*(t+.5/seg); c=c+(d*math.cos(a)-n*math.sin(a))*(L/seg)
        for i in range(seg):
            q=o+i*3; s.f+= [(q,q+1,q+4,q+3),(q+1,q+2,q+5,q+4)]
    def tube(s,P,r,col,k=5):
        o=len(s.v); P=[np.array(p,float) for p in P]
        for i,p in enumerate(P):
            d=P[min(i+1,len(P)-1)]-P[max(i-1,0)]; d/=np.linalg.norm(d)+1e-9; a=np.cross(d,[0,0,1.]); a=a/np.linalg.norm(a) if np.linalg.norm(a)>1e-3 else np.array([1.,0,0]); b=np.cross(d,a); R=r*(1-.65*i/max(1,len(P)-1))
            for j in range(k): t=j/k*2*math.pi; s.v.append(p+(a*math.cos(t)+b*math.sin(t))*R); s.c.append(np.r_[col,0])
        for i in range(len(P)-1):
            for j in range(k): s.f.append((o+i*k+j,o+i*k+(j+1)%k,o+(i+1)*k+(j+1)%k,o+(i+1)*k+j))
    def obj(s):
        m=bpy.data.meshes.new('m'); m.from_pydata([tuple(map(float,v)) for v in s.v],[],s.f); a=m.color_attributes.new('C','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.array(s.c,dtype=np.float32).ravel()); m.polygons.foreach_set('use_smooth',[True]*len(m.polygons)); o=bpy.data.objects.new('m',m); bpy.context.scene.collection.objects.link(o); o.data.materials.append(mat()); return o
def mat():
    m=bpy.data.materials.new('leaf'); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; N.clear(); a=N.new('ShaderNodeVertexColor'); a.layer_name='C'
    p=N.new('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value=.55; p.inputs['Specular IOR Level'].default_value=.25; t=N.new('ShaderNodeBsdfTranslucent'); mx=N.new('ShaderNodeMixShader'); k=N.new('ShaderNodeMath'); k.operation='MULTIPLY'; k.inputs[1].default_value=.38
    hs=N.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value=.485; hs.inputs['Value'].default_value=1.5; o=N.new('ShaderNodeOutputMaterial'); L.new(a.outputs['Color'],p.inputs['Base Color']); L.new(a.outputs['Color'],hs.inputs['Color']); L.new(hs.outputs['Color'],t.inputs['Color']); L.new(a.outputs['Alpha'],k.inputs[0]); L.new(k.outputs[0],mx.inputs[0]); L.new(p.outputs[0],mx.inputs[1]); L.new(t.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0]); return m
def scene(half=1.0,cy=0,depth_light=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=24; s.cycles.use_denoising=True; s.cycles.max_bounces=5; s.render.threads_mode='FIXED'; s.render.threads=2
    s.render.film_transparent=True; s.render.resolution_x=s.render.resolution_y=RES; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'; s.render.image_settings.color_depth='16'; s.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.93,1,.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=half*2; co=bpy.data.objects.new('c',c); co.location=(0,cy,10); s.collection.objects.link(co); s.camera=co
    l=bpy.data.lights.new('s','SUN'); l.energy=2.6; l.angle=.5; lo=bpy.data.objects.new('s',l); lo.rotation_euler=(math.radians(-24),math.radians(14),0); s.collection.objects.link(lo); return s
def go(name): bpy.context.scene.render.filepath=os.path.join(OUT,name+'.png'); bpy.ops.render.render(write_still=True); print('done',name,flush=True)
G=lambda *a:np.array(a,float)
WOOD=G(.10,.075,.045)
def rot(d,a): c,s=math.cos(a),math.sin(a); return G(d[0]*c-d[1]*s,d[0]*s+d[1]*c,d[2])
def cluster(seed,L,w,col,mains,lobes=5,R=.98,young=G(.20,.30,.05),flower=0,prof=None,nl=9,tw=5,droop=.35,vary=.22):
    m=M(seed); r=m.r; ph=r.uniform(0,7)
    for i in range(mains):
        a=i*2.39996+r.uniform(-.2,.2); edge=R*(.72+.17*math.sin(a*lobes+ph)+.11*math.sin(a*13+ph*2)); ln=edge*math.sqrt((i+.12)/mains)
        ez=.35*(1-(ln/edge)**2)+r.uniform(-.24,.14); d=G(math.cos(a),math.sin(a),0); P=[d*0.02+G(0,0,-.25)]
        for t in(.35,.7,1.): P.append(d*ln*t*.93+rot(d,1.57)*ln*.12*math.sin(t*3+i)*.6+G(0,0,-.25+(ez+.25)*t**.8))
        m.tube(P,.012,WOOD); tip=P[-1]
        for k in range(tw):  # 末梢小枝
            b=a+(k-(tw-1)/2)*(1.26 if i<4 else .62)+r.uniform(-.25,.25); td=rot(G(1,0,0),b); tl=r.uniform(.16,.27); st=P[2] if k%2 and i>mains*.4 else P[3]; q=st+td*tl+G(0,0,r.uniform(-.03,.08)); 
            if np.hypot(q[0],q[1])>edge+.03: q[:2]*=(edge+.03)/np.hypot(q[0],q[1])
            m.tube([st,(st+q)/2+G(0,0,.015),q],.0055,WOOD*1.3,4); sh=r.uniform(.8,1.2)
            for j in range(nl):
                t=(j+.6)/nl; p=st+(q-st)*t; sd=1 if j%2 else -1; la=b+sd*r.uniform(.5,1.15)*(1-.75*(t>.93)); ld=rot(G(1,0,0),la)+G(0,0,r.uniform(-.35,.25)); n=G(r.normal(0,.36),r.normal(0,.36),1)
                y=max(0,t-.72)*r.uniform(0,1.9); c=(col*(1-y)+young*y)*sh*r.uniform(1-vary,1+vary)*G(r.uniform(.88,1.14),1,r.uniform(.8,1.2)); LL=L*r.uniform(.72,1.15)*(1-.25*max(0,t-.8)*5*.5)
                m.blade(p,ld,n,LL,LL*w,c,droop=droop*r.uniform(.3,1.6),prof=prof)
            if flower and r.random()<flower and ln>.25:
                for z in range(r.integers(1,4)):
                    p=q+G(r.normal(0,.05),r.normal(0,.05),r.uniform(.05,.10)); fr=.052*r.uniform(.8,1.2); nn=G(r.normal(0,.3),r.normal(0,.3),1); a0=r.uniform(0,6); pc=G(.62,.26,.43)*r.uniform(.85,1.2) if z else G(.72,.40,.54)
                    for g in range(5): m.blade(p,rot(G(1,0,0),a0+g*1.2566)+G(0,0,.25),nn,fr,fr*.62,pc,fold=.15,droop=.5,seg=3)
                    m.blade(p+G(0,0,.012),rot(G(1,0,0),a0),nn,fr*.35,fr*.2,G(.55,.12,.28),seg=2)
    return m
def pinnate(m,p,d,L,col,pairs=10,ll=.055,lw=.4,n=None,droop=.4,lift=0):
    """一回羽狀葉"""
    r=m.r; n=G(r.normal(0,.22),r.normal(0,.22),1) if n is None else n; d=d/np.linalg.norm(d); P=[]
    for i in range(pairs+2): t=i/(pairs+1); P.append(p+d*L*t+G(0,0,lift*t-droop*L*t*t*.5))
    m.tube(P[::max(1,pairs//4)]+[P[-1]],.0035,G(.16,.17,.05),3); c0=col*r.uniform(.82,1.2)
    for i in range(1,pairs+2):
        t=i/(pairs+1); s=ll*(math.sin(math.pi*(.16+.70*t))**.7); dd=P[i]-P[i-1]
        for k in((-1,1) if i<=pairs else (0,)): m.blade(P[i],rot(dd/np.linalg.norm(dd),k*1.02)+G(0,0,r.uniform(-.2,.12)),n+G(r.normal(0,.22),r.normal(0,.22),0),s,s*lw,c0*r.uniform(.86,1.15),fold=.2,droop=.2,seg=3,prof=lambda t:min(1,t*5+.25)*min(1,(1-t)*3.2+.18))
def rain():
    m=M(46); r=m.r; col=G(.105,.175,.035)
    for i in range(26):
        a=i*2.39996+r.uniform(-.2,.2); edge=.74+.13*math.sin(a*5+1)+.09*math.sin(a*13); ln=(edge-.16)*math.sqrt((i+.1)/26); d=rot(G(1,0,0),a); z=.28*(1-(ln/edge)**2)+r.uniform(-.2,.14); P=[G(0,0,-.25),d*ln*.5+G(0,0,z*.4-.1),d*ln+G(0,0,z)]; m.tube(P,.012,WOOD)
        for k in range(7):
            b=a+(k-3)*(.9 if i<4 else .5)+r.uniform(-.2,.2); st=P[2]*(1-.07*(k%3))+G(0,0,0); L=r.uniform(.24,.34); e=st+rot(G(1,0,0),b)*L; h=np.hypot(e[0],e[1])
            if h>edge+.06: L*=max(.45,1-(h-edge-.06)/L)
            pinnate(m,st+G(0,0,r.uniform(-.05,.07)),rot(G(1,0,0),b),L,col*r.uniform(.85,1.2)+G(.03,.035,0)*(ln>.6),pairs=9,ll=.082,lw=.44)
    return m
def umb():
    """鳳凰木／雨豆：二回羽狀複葉，一片片放射、邊緣看得到單片輪廓"""
    m=M(313); r=m.r; col=G(.095,.165,.032)
    m.tube([G(0,-.97,-.2),G(.03,-.5,-.18),G(-.02,0,-.16),G(.02,.35,-.14)],.013,WOOD); N=25
    for i in range(N):
        a=i*2.39996+r.uniform(-.2,.2); ln=.40*math.sqrt((i+.05)/N); d=rot(G(1,0,0),a); st=d*ln+G(.05*math.sin(i),.05*math.cos(i*2),r.uniform(-.14,.10)); m.tube([d*ln*.1+G(0,0,-.17),st],.008,WOOD*1.2,4)
        b=a+r.uniform(-.45,.45); L=r.uniform(.36,.60)*(1 if i>4 else .8); dd=rot(G(1,0,0),b); c=(col*r.uniform(.62,1.05)+G(.045,.05,.002)*r.random()*(i>N*.4))*(1.25 if st[2]>0 else .8); np_=8; cv=r.uniform(-.35,.35); q=st.copy(); P=[q.copy()]; dn=dd
        for t in range(np_+1): dn=rot(dn,cv/np_); q=q+dn*L/np_+G(0,0,.006*(4-t)); P.append(q.copy())
        m.tube(P[::3]+[P[-1]],.0045,G(.19,.17,.06),3)
        for t in range(1,np_+2):
            pl=.185*math.sin(math.pi*(.2+.60*t/np_))**.8; dn=P[t]-P[t-1]; dn/=np.linalg.norm(dn)
            for k in((-1,1) if t<=np_ else (0,)): pinnate(m,P[t],rot(dn,k*1.02+r.uniform(-.1,.1)),pl,c,pairs=8,ll=.040,lw=.46,droop=.25)
    return m
ov=lambda t:math.sin(math.pi*min(1,t*.95+.04))**.62*(1.1-.28*t)
bau=lambda t:min(1,t*6+.35)*(1 if t<.8 else .82)
S={ 'broad':lambda:cluster(21,.200,.48,G(.085,.150,.030),25,nl=8),
    'rain':rain,
    'bauh':lambda:cluster(87,.135,.80,G(.080,.140,.030),26,flower=.42,prof=ov,nl=7,vary=.18),
    'bush':lambda:cluster(9,.155,.54,G(.080,.150,.032),30,lobes=7,nl=7,droop=.2,R=1.0),
    'umb':umb }
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    for k,f in S.items():
        if ONLY and k not in ONLY: continue
        scene(); m=f(); print(k,len(m.f)); m.obj(); go(k)
